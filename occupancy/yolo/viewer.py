#!/usr/bin/env python3
"""Local web viewer for the room count: browse runs, views and see which view counts each person.

Serves only on 127.0.0.1, with no external requests: meeting images never leave this machine (LGPD).
Run count_room.py first; the viewer reads its room.json files and draws the boxes in the browser.

Usage:
    python -X utf8 occupancy/yolo/viewer.py            # first free port from 8780, opens the browser
    python -X utf8 occupancy/yolo/viewer.py --port 9000 --no-browser
"""
import argparse
import json
import re
import socket
import sys
import threading
import urllib.request
import webbrowser
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2

from count_people import DEFAULT_IMAGES_ROOT, DEFAULT_OUTPUT_ROOT

STATIC_DIR = Path(__file__).resolve().parent / "viewer"
LOCALHOST = "127.0.0.1"  # never 0.0.0.0: the images show identifiable people
DEFAULT_PORT = 8780  # 8765 is taken in this browser by another app's service worker, which hijacks the page
PORTS_TO_TRY = 20         # 8765 busy (another local app)? try 8766, 8767, ...
SIGNATURE_HEADER = "X-Count-People-Viewer"  # proves the page at the URL is this viewer, not another app
RUN_NAME = re.compile(r"^\d{8}_\d{6}$")    # e.g. 20261022_194351; also blocks ../ in URLs
VIEW_NAME = re.compile(r"^COUNT_[A-Z]$")
THUMBNAIL_WIDTH_PX = 480  # 12 full 1920 px frames as thumbnails exhaust a phone's image memory
STATIC_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml"}


class ViewerHandler(BaseHTTPRequestHandler):
    """Routes: the page, the list of runs, one run's detections, one camera image or its thumbnail."""

    thumbnail_cache = {}  # (run, view file) -> JPEG bytes, shared by all requests

    def __init__(self, *args, images_root, results_root, **kwargs):
        self.images_root, self.results_root = images_root, results_root
        super().__init__(*args, **kwargs)

    def do_GET(self):
        parts = [part for part in self.path.split("?")[0].split("/") if part]
        if not parts:
            return self.send_file(STATIC_DIR / "index.html")
        if parts[0] == "static" and len(parts) == 2 and parts[1] in {p.name for p in STATIC_DIR.iterdir()}:
            return self.send_file(STATIC_DIR / parts[1])
        if parts == ["api", "runs"]:
            return self.send_json(self.list_runs())
        if len(parts) == 3 and parts[:2] == ["api", "runs"] and RUN_NAME.match(parts[2]):
            return self.send_room(parts[2])
        if len(parts) == 3 and parts[0] in ("images", "thumbs") and RUN_NAME.match(parts[1]) \
                and VIEW_NAME.match(parts[2].removesuffix(".jpg")):
            path = self.images_root / parts[1] / parts[2]
            return self.send_file(path) if parts[0] == "images" else self.send_thumbnail(path)
        self.send_error(HTTPStatus.NOT_FOUND)

    def send_thumbnail(self, path):
        """The same photo THUMBNAIL_WIDTH_PX wide, resized once and kept in memory."""
        key = (path.parent.name, path.name)
        if key not in self.thumbnail_cache:
            image = cv2.imread(str(path)) if path.is_file() else None
            if image is None:
                return self.send_error(HTTPStatus.NOT_FOUND)
            height = round(image.shape[0] * THUMBNAIL_WIDTH_PX / image.shape[1])
            small = cv2.resize(image, (THUMBNAIL_WIDTH_PX, height), interpolation=cv2.INTER_AREA)
            self.thumbnail_cache[key] = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 82])[1].tobytes()
        self.send_bytes(self.thumbnail_cache[key], "image/jpeg")

    def list_runs(self):
        """Summary of every run that count_room.py has processed, oldest first."""
        runs = []
        for room_file in sorted(self.results_root.glob("*/room.json")):
            room = json.loads(room_file.read_text(encoding="utf-8"))
            runs.append({"run": room["run"], "captured_at": room["captured_at"], "totals": room["totals"]})
        return runs

    def send_room(self, run):
        room_file = self.results_root / run / "room.json"
        if not room_file.exists():
            return self.send_error(HTTPStatus.NOT_FOUND, f"No room.json for {run}: run count_room.py")
        self.send_bytes(room_file.read_bytes(), "application/json; charset=utf-8")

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
        self.send_header("Cache-Control", "no-store")  # always show the latest count_room.py output
        self.send_header(SIGNATURE_HEADER, "1")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # keep the terminal quiet; errors still reach the browser


class ExclusiveServer(ThreadingHTTPServer):
    """A server that refuses a port another program already uses.

    Python's HTTPServer turns on SO_REUSEADDR, and on Windows that lets two programs listen on the
    same port: the browser then lands on whichever one Windows picks (it picked a farm game).
    """
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # Windows only
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def someone_listens_on(port):
    """True if a program already accepts connections on this port.

    Needed on top of the exclusive bind: Windows still lets us bind 127.0.0.1:port when another
    program listens on 0.0.0.0:port, and then we would steal its local address.
    """
    try:
        with socket.create_connection((LOCALHOST, port), timeout=0.3):
            return True
    except OSError:
        return False


def start_server(handler, first_port, try_next):
    """Bind the first free port from first_port on; with --port given, only that one."""
    last_port = first_port + (PORTS_TO_TRY if try_next else 1)
    for port in range(first_port, last_port):
        if not someone_listens_on(port):
            try:
                return ExclusiveServer((LOCALHOST, port), handler), port
            except OSError:
                pass
        print(f"Port {port} is in use by another program.", flush=True)
    sys.exit(f"No free port between {first_port} and {last_port - 1}. Pass a free one with --port.")


def answers_as_viewer(url):
    """True if the page at url is this viewer (another app might still answer there)."""
    try:
        with urllib.request.urlopen(f"{url}/api/runs", timeout=3) as response:
            return response.headers.get(SIGNATURE_HEADER) == "1"
    except OSError:
        return False


def main():
    parser = argparse.ArgumentParser(description="Local viewer for the room count.")
    parser.add_argument("--port", type=int, help=f"port to use (default: first free from {DEFAULT_PORT})")
    parser.add_argument("--images", type=Path, default=DEFAULT_IMAGES_ROOT, help="capture run folders")
    parser.add_argument("--results", type=Path, default=DEFAULT_OUTPUT_ROOT, help="count_room.py output")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args()

    handler = partial(ViewerHandler, images_root=args.images.resolve(), results_root=args.results.resolve())
    server, port = start_server(handler, args.port or DEFAULT_PORT, try_next=args.port is None)
    url = f"http://{LOCALHOST}:{port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()

    if not answers_as_viewer(url):
        server.shutdown()
        sys.exit(f"Something else answers at {url}. Close it or pass another port with --port.")
    print(f"Viewer on {url} (only this machine). Ctrl+C to stop.", flush=True)
    if not any(args.results.glob("*/room.json")):
        print(f"No room.json in {args.results} yet: run occupancy/yolo/count_room.py first.", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        threading.Event().wait()  # the server runs in its thread; wait here for Ctrl+C
    except KeyboardInterrupt:
        server.shutdown()
        print("\nStopped.")


if __name__ == "__main__":
    main()
