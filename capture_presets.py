#!/usr/bin/env python3
"""Recall every COUNT_<letter> preset on the auditorium PTZ camera and save a snapshot of each.

Presets are looked up by name on every run (their IDs are not contiguous), so adding or
re-saving a COUNT_ preset on the camera needs no change here. Each preset is recalled twice
(the repeat makes the camera refocus) and each snapshot is taken only once the image holds
steady, i.e. the move and the autofocus have finished.

Usage:
    python3 capture_presets.py                         # every COUNT_<letter> preset, A to Z
    python3 capture_presets.py COUNT_A COUNT_F         # only these
    python3 capture_presets.py --return-to Palcogeral  # park the camera on the stage afterwards

Snapshots land in snapshots/<timestamp>/COUNT_X.jpg, next to a manifest.json.
Credentials default to admin/admin; override with CAMERA_USER / CAMERA_PASSWORD.
"""
import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

# Single-letter names only, so any other preset that merely starts with COUNT_ stays out.
COUNT_NAME = re.compile(r"^COUNT_[A-Z]$")


class CameraError(Exception):
    """The camera answered but refused the command (non-zero nResult). Not worth retrying."""


def b64(text):
    return base64.b64encode(text.encode()).decode()


def with_retries(action, what, attempts=4, delay=5):
    """The camera's HTTP server stalls for ~30s under load, so back off instead of failing fast."""
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as err:
            if attempt == attempts:
                raise RuntimeError(f"{what} failed after {attempts} attempts: {err}") from err
            wait = delay * attempt
            print(f"  {what}: {err} - retrying in {wait}s", file=sys.stderr)
            time.sleep(wait)


class Camera:
    def __init__(self, host, user, password, timeout=10):
        self.control_url = f"http://{host}/cmdparse"
        self.snapshot_url = f"http://{host}:2000/snapshot/PROFILE_000"
        self.credentials = f"ReqUserName={b64(user)}&ReqUserPwd={b64(password)}"
        self.timeout = timeout

    def command(self, cmd, content):
        """POST one command to /cmdparse and return the reply's Content block."""
        payload = urllib.parse.quote(json.dumps({"Cmd": cmd, "Content": content}))
        request = urllib.request.Request(
            self.control_url,
            data=f"{self.credentials}&CmdData={payload}".encode(),
            headers={"Content-Type": "application/x-www-form-urlencoded;charset=utf-8"},
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            body = response.read().decode(errors="replace")
        reply = json.loads(body)  # a stalled server answers 200 with an empty body -> ValueError -> retried
        content = reply.get("Content", {})
        if content.get("nResult") != 0:
            raise CameraError(f"{cmd} returned nResult={content.get('nResult')}")
        return content

    def presets(self):
        return self.command("ReqGetPreset", {}).get("PresetInfo", [])

    def goto(self, preset):
        self.command("ReqPresetCtrl", {"PresetCmd": "Call", "PresetID": preset["PresetID"], "PresetName": ""})

    def snapshot(self):
        with urllib.request.urlopen(self.snapshot_url, timeout=self.timeout) as response:
            image = response.read()
        if not image.startswith(b"\xff\xd8"):
            raise ValueError(f"snapshot is not a JPEG ({len(image)} bytes)")
        return image


def steady_snapshot(camera, name, min_wait, max_wait, window=3, tolerance=0.02, interval=0.2):
    """Wait out the move and the autofocus, then return (jpeg, settled).

    After a recall the frame blurs (pan/zoom), then autofocus sharpens it. JPEG size tracks that
    detail: it dips, climbs, then holds flat once the image is steady -- which takes anywhere from
    ~3s to over 5s, so a fixed delay is not enough. Accept the frame once `window` snapshots in a
    row agree within `tolerance`; at `max_wait` give up and return the last one, marked unsettled.
    A snapshot takes ~0.4 s to fetch, so polling every 0.2 s stays under the two per second known to be safe.
    """
    time.sleep(min_wait)
    deadline = time.monotonic() + max_wait - min_wait
    sizes = []
    while True:
        image = with_retries(camera.snapshot, f"snapshot {name}")
        sizes = (sizes + [len(image)])[-window:]
        if len(sizes) == window and max(sizes) - min(sizes) <= tolerance * max(sizes):
            return image, True
        if time.monotonic() >= deadline:
            return image, False
        time.sleep(interval)


def recall(camera, preset, recalls, move_wait, min_wait, max_wait):
    """Recall a preset until it is in place and in focus; return the steady (jpeg, settled) after the last call.

    Recalling again once the camera is in position makes it refocus; the first recall alone can leave
    the frame soft. Before that repeat the camera only has to stop moving, so the wait is shorter and two
    matching snapshots are enough (0.2 s with a 5% match, tried on 2026-11-26, refocused too early and
    left two close-ups soft); the last recall waits for the autofocus too.
    """
    name = preset["PresetName"]
    for _ in range(recalls - 1):
        with_retries(lambda: camera.goto(preset), f"recall {name}")
        steady_snapshot(camera, name, move_wait, max_wait, window=2)
    with_retries(lambda: camera.goto(preset), f"recall {name}")
    return steady_snapshot(camera, name, min_wait, max_wait)


def main():
    parser = argparse.ArgumentParser(description="Snapshot every COUNT_<letter> preset on the auditorium camera.")
    parser.add_argument("names", nargs="*", help="only these presets, e.g. COUNT_A COUNT_F (default: all COUNT_<letter>)")
    parser.add_argument("--host", default="192.168.50.205")
    parser.add_argument("--user", default=os.environ.get("CAMERA_USER", "admin"))
    parser.add_argument("--password", default=os.environ.get("CAMERA_PASSWORD", "admin"))
    parser.add_argument("--move-wait", type=float, default=0.5,
                        help="seconds after a recall before checking that the move ended, before the refocus recall (default: 0.5)")
    parser.add_argument("--min-wait", type=float, default=1.0,
                        help="seconds after the last recall before checking for a steady, focused image (default: 1)")
    parser.add_argument("--max-wait", type=float, default=20.0,
                        help="give up waiting for a steady image after this many seconds (default: 20)")
    parser.add_argument("--recalls", type=int, default=2,
                        help="times to recall each preset before the snapshot; repeats refocus the camera (default: 2)")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "snapshots",
                        help="output root (default: ./snapshots)")
    parser.add_argument("--return-to", metavar="PRESET", help="preset to recall when done, e.g. Palcogeral")
    args = parser.parse_args()
    if args.recalls < 1:
        parser.error("--recalls must be at least 1")

    camera = Camera(args.host, args.user, args.password)
    available = with_retries(camera.presets, "list presets")
    by_name = {preset["PresetName"]: preset for preset in available}

    if args.names:
        missing = [name for name in args.names if name not in by_name]
        if missing:
            sys.exit(f"Unknown preset(s): {', '.join(missing)}")
        targets = [by_name[name] for name in args.names]
    else:
        targets = sorted((p for p in available if COUNT_NAME.match(p["PresetName"])), key=lambda p: p["PresetName"])
    if not targets:
        sys.exit("No COUNT_<letter> presets found on the camera.")

    home = None
    if args.return_to:  # validate before anything moves
        home = by_name.get(args.return_to)
        if home is None:
            sys.exit(f"Unknown --return-to preset: {args.return_to}")

    run_dir = args.out / datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    print(f"{len(targets)} presets -> {run_dir}")

    frames, failed = [], []
    for preset in targets:
        name = preset["PresetName"]
        started = time.monotonic()
        try:
            image, settled = recall(camera, preset, args.recalls, args.move_wait, args.min_wait, args.max_wait)
        except (RuntimeError, CameraError) as err:
            print(f"  {name:<8} FAILED  {err}", file=sys.stderr)
            failed.append(name)
            continue
        waited = round(time.monotonic() - started, 1)
        path = run_dir / f"{name}.jpg"
        path.write_bytes(image)
        frames.append({
            "preset_id": preset["PresetID"],
            "name": name,
            "file": path.name,
            "bytes": len(image),
            "settled": settled,
            "wait_seconds": waited,
            "captured_at": datetime.now().isoformat(timespec="seconds"),
        })
        note = "" if settled else "  (not steady - may be soft)"
        print(f"  {name:<8} id={preset['PresetID']:<3} {len(image):>7} bytes  {waited:>4}s{note}")

    unsettled = [frame["name"] for frame in frames if not frame["settled"]]
    manifest = {"host": args.host, "recalls": args.recalls, "frames": frames, "failed": failed, "unsettled": unsettled}
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Saved {len(frames)}/{len(targets)} snapshots."
          + (f" Not steady: {', '.join(unsettled)}." if unsettled else ""))

    if home:
        try:
            with_retries(lambda: camera.goto(home), f"return to {home['PresetName']}")
            print(f"Camera parked on {home['PresetName']}.")
        except (RuntimeError, CameraError) as err:
            print(f"Could not return to {home['PresetName']}: {err}", file=sys.stderr)
            return 1

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
