#!/usr/bin/env python3
"""Local tool to label the ground truth: one point on the head of every person, linked across views.

Each person gets an ID and a head point in every view where they appear. People already marked in
another view show up projected (by the calibration homographies) as hollow "ghosts"; clicking a
ghost, or clicking close to one, links the new point to that person. The page saves on its own.

Serves only on 127.0.0.1 and loads nothing from outside: the images never leave this machine (LGPD).
Standard library only.

Usage:
    python -X utf8 evaluation/annotate.py --annotator francisco                  # first free port from 8790
    python -X utf8 evaluation/annotate.py --annotator ana --prefill none         # label from scratch
    python -X utf8 evaluation/annotate.py --annotator ana --images snapshots --port 8800 --no-browser

Output: evaluation/groundtruth/<run>/<annotator>.json. It holds coordinates only, so it can be
committed; the images stay out of git. With --prefill yolo (the default), a run with no file yet
starts from results/yolo/<run>/detections.csv, every point marked "source": "yolo".
"""
import argparse
import json
import os
import re
import socket
import sys
import tempfile
import threading
import urllib.request
import webbrowser
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "occupancy"))
from dedup import (CALIBRATION_FILE, DETECTIONS_FILE, all_homographies, load_calibration, owners,  # noqa: E402
                   read_detections)

STATIC_DIR = Path(__file__).resolve().parent / "annotate"
GROUNDTRUTH_ROOT = REPO_ROOT / "evaluation" / "groundtruth"
DEFAULT_IMAGES_ROOT = REPO_ROOT / "snapshots"
DEFAULT_PREFILL_ROOT = REPO_ROOT / "results" / "yolo"
LOCALHOST = "127.0.0.1"  # never 0.0.0.0: the images show identifiable people
DEFAULT_PORT = 8790      # the viewer (occupancy/yolo/viewer.py) starts at 8780
PORTS_TO_TRY = 20
SIGNATURE_HEADER = "X-Count-People-Annotate"
RUN_NAME = re.compile(r"^\d{8}_\d{6}$")  # also blocks ../ in URLs
VIEW_NAME = re.compile(r"^COUNT_[A-Z]$")
ANNOTATOR_NAME = re.compile(r"^[a-z0-9_-]{1,32}$")
FORMAT_VERSION = 1
# A YOLO box's head: the top centre, a little down from the edge (the box includes some hair margin).
HEAD_FROM_BOX_TOP = 0.08
MAX_BODY_BYTES = 5 * 2**20
STATIC_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                ".js": "text/javascript; charset=utf-8"}


def head_of(detection):
    """Where a detection's head is likely to be: top centre of its box, or its point."""
    if detection.box is None:
        return detection.point
    x1, y1, x2, y2 = detection.box
    return (x1 + x2) / 2, y1 + HEAD_FROM_BOX_TOP * (y2 - y1)


def prefill_people(detections_path, calibration):
    """One person per person the method counted, with a point in every view that detected them."""
    detections = read_detections(detections_path)
    groups = {}
    for (view, index), owner in owners(detections, calibration).items():
        groups.setdefault(owner, []).append((view, index))
    people = []
    for members in sorted(groups.values(), key=lambda m: sorted(m)):
        points = {}
        for view, index in sorted(members):
            if view in points:
                continue  # two detections of one view landed on the same owner: keep the first
            x, y = head_of(detections[view][index])
            points[view] = {"x": round(x, 1), "y": round(y, 1), "source": "yolo"}
        people.append({"id": len(people) + 1, "standing": False, "uncertain": False, "points": points})
    return people


def new_groundtruth(run, annotator, calibration, prefill_root):
    detections_path = prefill_root / run / DETECTIONS_FILE if prefill_root else None
    use_prefill = detections_path is not None and detections_path.is_file()
    return {"format": FORMAT_VERSION, "run": run, "annotator": annotator,
            "image_size": calibration["image_size"], "prefill": "yolo" if use_prefill else None,
            "views_done": [],
            "people": prefill_people(detections_path, calibration) if use_prefill else []}


def validate(data, run, annotator, calibration):
    """The saved file must keep the format evaluate.py reads; anything else is refused."""
    views = set(calibration["views"])
    if data.get("format") != FORMAT_VERSION or data.get("run") != run or data.get("annotator") != annotator:
        raise ValueError("format, run or annotator does not match")
    if not set(data.get("views_done", [])) <= views:
        raise ValueError("unknown view in views_done")
    ids = set()
    for person in data.get("people", []):
        if not isinstance(person.get("id"), int) or person["id"] in ids:
            raise ValueError("person ids must be unique integers")
        ids.add(person["id"])
        for view, point in person.get("points", {}).items():
            if view not in views or not all(isinstance(point.get(k), (int, float)) for k in ("x", "y")):
                raise ValueError(f"bad point for person {person['id']} in {view}")
            if point.get("source") not in ("yolo", "manual"):
                raise ValueError("point source must be yolo or manual")


def write_atomically(path, text):
    """Write to a temporary file and rename, so a crash mid-save never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        file.write(text)
    os.replace(temporary, path)


class AnnotateHandler(BaseHTTPRequestHandler):
    """Routes: the page, the runs, one run (views, homographies, labels), its images, and saving."""

    def __init__(self, *args, settings, **kwargs):
        self.settings = settings
        super().__init__(*args, **kwargs)

    # --- GET ---

    def do_GET(self):
        parts = [part for part in self.path.split("?")[0].split("/") if part]
        if not parts:
            return self.send_file(STATIC_DIR / "index.html")
        if parts[0] == "static" and len(parts) == 2 and parts[1] in {p.name for p in STATIC_DIR.iterdir()}:
            return self.send_file(STATIC_DIR / parts[1])
        if parts == ["api", "runs"]:
            return self.send_json(self.list_runs())
        if len(parts) == 3 and parts[:2] == ["api", "runs"] and RUN_NAME.match(parts[2]):
            return self.send_run(parts[2])
        if len(parts) == 3 and parts[0] == "images" and RUN_NAME.match(parts[1]) \
                and VIEW_NAME.match(parts[2].removesuffix(".jpg")):
            return self.send_file(self.settings["images"] / parts[1] / parts[2])
        self.send_error(HTTPStatus.NOT_FOUND)

    def list_runs(self):
        s = self.settings
        runs = []
        for folder in sorted(p for p in s["images"].iterdir() if p.is_dir() and RUN_NAME.match(p.name)):
            views = [v for v in s["calibration"]["views"] if (folder / f"{v}.jpg").is_file()]
            if not views:
                continue
            saved = self.groundtruth_path(folder.name)
            done = json.loads(saved.read_text(encoding="utf-8"))["views_done"] if saved.exists() else []
            runs.append({"run": folder.name, "views": views, "views_done": len(done), "started": saved.exists()})
        return runs

    def groundtruth_path(self, run):
        return self.settings["groundtruth"] / run / f"{self.settings['annotator']}.json"

    def send_run(self, run):
        s = self.settings
        folder = s["images"] / run
        views = [v for v in s["calibration"]["views"] if (folder / f"{v}.jpg").is_file()]
        if not views:
            return self.send_error(HTTPStatus.NOT_FOUND, f"No COUNT_X.jpg in {folder}")
        saved = self.groundtruth_path(run)
        groundtruth = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() \
            else new_groundtruth(run, s["annotator"], s["calibration"], s["prefill"])
        self.send_json({
            "run": run, "views": views, "image_size": s["calibration"]["image_size"],
            "zoom": s["calibration"]["zoom"],
            # matrices[a][b] takes a pixel of view a to view b
            "homographies": {a: {b: m for (a2, b), m in s["matrices"].items() if a2 == a} for a in views},
            "groundtruth": groundtruth, "saved": saved.exists(),
        })

    # --- PUT: save one run's labels ---

    def do_PUT(self):
        parts = [part for part in self.path.split("?")[0].split("/") if part]
        if not (len(parts) == 3 and parts[:2] == ["api", "runs"] and RUN_NAME.match(parts[2])):
            return self.send_error(HTTPStatus.NOT_FOUND)
        if self.headers.get("Origin") not in (None, f"http://{self.headers.get('Host')}"):
            return self.send_error(HTTPStatus.FORBIDDEN, "other sites may not write here")
        length = int(self.headers.get("Content-Length", 0))
        if not 0 < length <= MAX_BODY_BYTES:
            return self.send_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        try:
            data = json.loads(self.rfile.read(length))
            validate(data, parts[2], self.settings["annotator"], self.settings["calibration"])
        except (ValueError, AttributeError, TypeError) as error:
            return self.send_error(HTTPStatus.BAD_REQUEST, str(error))
        write_atomically(self.groundtruth_path(parts[2]), json.dumps(data, indent=1, ensure_ascii=False))
        self.send_json({"saved": True, "people": len(data["people"])})

    # --- plumbing ---

    def send_json(self, data):
        self.send_bytes(json.dumps(data).encode(), "application/json; charset=utf-8")

    def send_file(self, path):
        if not path.is_file():
            return self.send_error(HTTPStatus.NOT_FOUND)
        self.send_bytes(path.read_bytes(), STATIC_TYPES.get(path.suffix, "image/jpeg"))

    def send_bytes(self, body, content_type):
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(SIGNATURE_HEADER, "1")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class ExclusiveServer(ThreadingHTTPServer):
    """Refuses a port another program already uses (on Windows, SO_REUSEADDR would let two share it)."""
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def someone_listens_on(port):
    try:
        with socket.create_connection((LOCALHOST, port), timeout=0.3):
            return True
    except OSError:
        return False


def start_server(handler, first_port, try_next):
    last_port = first_port + (PORTS_TO_TRY if try_next else 1)
    for port in range(first_port, last_port):
        if not someone_listens_on(port):
            try:
                return ExclusiveServer((LOCALHOST, port), handler), port
            except OSError:
                pass
        print(f"Port {port} is in use by another program.", flush=True)
    sys.exit(f"No free port between {first_port} and {last_port - 1}. Pass a free one with --port.")


def main():
    parser = argparse.ArgumentParser(description="Label head points, linked across views.")
    parser.add_argument("--annotator", required=True, help="your name in lower case, e.g. francisco")
    parser.add_argument("--images", type=Path, default=DEFAULT_IMAGES_ROOT, help="capture run folders")
    parser.add_argument("--prefill", default="yolo", choices=["yolo", "none"],
                        help="start new runs from a method's detections (default) or empty")
    parser.add_argument("--prefill-from", type=Path, default=DEFAULT_PREFILL_ROOT,
                        help="method folder holding <run>/detections.csv (default: results/yolo)")
    parser.add_argument("--groundtruth", type=Path, default=GROUNDTRUTH_ROOT, help="where labels are saved")
    parser.add_argument("--calibration", type=Path, default=CALIBRATION_FILE)
    parser.add_argument("--port", type=int, help=f"port (default: first free from {DEFAULT_PORT})")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not ANNOTATOR_NAME.match(args.annotator):
        sys.exit("--annotator: lower-case letters, digits, - and _ only (it becomes the file name).")
    if not args.images.is_dir():
        sys.exit(f"{args.images} not found. Pass the capture folders with --images.")

    calibration = load_calibration(args.calibration)
    settings = {"annotator": args.annotator, "images": args.images.resolve(), "calibration": calibration,
                "groundtruth": args.groundtruth.resolve(),
                "matrices": all_homographies(calibration),
                "prefill": args.prefill_from if args.prefill == "yolo" else None}
    server, port = start_server(partial(AnnotateHandler, settings=settings), args.port or DEFAULT_PORT,
                                try_next=args.port is None)
    url = f"http://{LOCALHOST}:{port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with urllib.request.urlopen(f"{url}/api/runs", timeout=3) as response:
            if response.headers.get(SIGNATURE_HEADER) != "1":
                raise OSError
    except OSError:
        server.shutdown()
        sys.exit(f"Something else answers at {url}. Pass another port with --port.")
    print(f"Annotation tool on {url} (only this machine), labelling as {args.annotator}. Ctrl+C to stop.",
          flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        server.shutdown()
        print("\nStopped.")


if __name__ == "__main__":
    main()
