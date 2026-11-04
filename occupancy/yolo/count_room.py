#!/usr/bin/env python3
"""Count the people in the room at one moment: each person once, even when several views see them.

Every view is detected on its own (count_people.py). The calibration (calibrate_views.py) says
where each pixel of one view lands in the others. A person is counted by the most zoomed-in view
that actually detected them at that spot; the other views skip them.

Usage:
    python -X utf8 occupancy/yolo/calibrate_views.py     # once, or after a preset changes
    python -X utf8 occupancy/yolo/count_room.py           # every run in docs/imgs/
    python -X utf8 occupancy/yolo/count_room.py docs/imgs/20261022_194351

Output: results/yolo/room_counts.csv (one row per run), results/yolo/<run>/room.json (every detection
and which view counts it, read by viewer.py) and results/yolo/<run>/room_COUNT_X.jpg, where
green = counted here, grey = already counted by another view (git-ignored).
"""
import argparse
import csv
import json
import re
import sys
from collections import deque
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

from count_people import DEFAULT_IMAGES_ROOT, DEFAULT_MODEL, DEFAULT_OUTPUT_ROOT, count_view

CALIBRATION_FILE = Path(__file__).resolve().parent / "calibration.json"
SHOULDERS = (5, 6)
MIN_KEYPOINT_CONFIDENCE = 0.5
# A view only "owns" people well inside its frame; someone cut by the border is left to a view
# that sees them whole.
BORDER_MARGIN_PX = 40
# Same person in two views: the projected point lands within half a body width of the other detection.
SAME_PERSON_RADIUS_IN_WIDTHS = 0.5


def load_calibration():
    if not CALIBRATION_FILE.exists():
        sys.exit(f"{CALIBRATION_FILE} not found. Run calibrate_views.py first.")
    return json.loads(CALIBRATION_FILE.read_text())


def all_homographies(calibration):
    """Matrix from every view to every other, chaining calibrated pairs (A->I->J when A-J is missing).

    Breadth-first from each view, so the chain is always the shortest one available.
    """
    neighbours = {view: {} for view in calibration["views"]}
    for pair in calibration["pairs"]:
        forward = np.array(pair["homography"])
        neighbours[pair["a"]][pair["b"]] = forward
        neighbours[pair["b"]][pair["a"]] = np.linalg.inv(forward)
    matrices = {}
    for start in calibration["views"]:
        reached = {start: np.eye(3)}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for following, step in neighbours[current].items():
                if following not in reached:
                    reached[following] = step @ reached[current]
                    queue.append(following)
        for target, matrix in reached.items():
            matrices[start, target] = matrix
    return matrices


def project(matrix, point):
    """Map one pixel through a homography; None when the spot is behind the other view's camera."""
    x, y, w = matrix @ np.array([point[0], point[1], 1.0])
    return None if w <= 1e-9 else np.array([x / w, y / w])


def inside(point, width, height, margin=0):
    return point is not None and margin <= point[0] < width - margin and margin <= point[1] < height - margin


def anchor(person):
    """One body point that is the same 3D spot in every view: between the shoulders, else upper chest."""
    keypoints = person.keypoints
    if min(keypoints[s, 2] for s in SHOULDERS) >= MIN_KEYPOINT_CONFIDENCE:
        return keypoints[list(SHOULDERS), :2].mean(axis=0)
    x1, y1, x2, y2 = person.box
    return np.array([(x1 + x2) / 2, y1 + 0.25 * (y2 - y1)])


def detection_at(people, point):
    """Index of the detection sitting at this point (within half its own width), or None."""
    best_index, best_distance = None, float("inf")
    for index, person in enumerate(people):
        distance = np.linalg.norm(anchor(person) - point)
        if distance <= SAME_PERSON_RADIUS_IN_WIDTHS * (person.box[2] - person.box[0]) and distance < best_distance:
            best_index, best_distance = index, distance
    return best_index


def owner_of(view, index, detections, matrices, zoom, size, priority_sign=1):
    """(view, detection index) that counts this person: the most zoomed-in view that detected them here.

    Views that see the spot well inside their frame win over views that see it at the border.
    priority_sign=-1 flips the preference to the least zoomed-in view (used as a cross-check).
    """
    width, height = size
    point = anchor(detections[view][index])
    well_inside, at_border = [], []
    for other, people in detections.items():
        seen_at = project(matrices[view, other], point) if (view, other) in matrices else None
        if not inside(seen_at, width, height):
            continue
        match = index if other == view else detection_at(people, seen_at)
        if match is None:
            continue  # that view looks at this spot but missed the person (occluded, too small)
        (well_inside if inside(seen_at, width, height, BORDER_MARGIN_PX) else at_border).append((other, match))
    candidates = well_inside or at_border or [(view, index)]
    return max(candidates, key=lambda candidate: (priority_sign * zoom[candidate[0]], candidate[0]))


def count_room(model, run_dir, calibration, matrices, output_root):
    """Detect every view of one run, then keep each person only in their owner view."""
    width, height = calibration["image_size"]
    images = {view: cv2.imread(str(run_dir / f"{view}.jpg")) for view in calibration["views"]}
    images = {view: image for view, image in images.items() if image is not None}
    detections = {view: count_view(model, image, use_tiles=True) for view, image in images.items()}

    zoom, size = calibration["zoom"], (width, height)
    counted = {view: [] for view in detections}
    owners = {}        # (view, index) -> (owner view, owner index), saved for the viewer
    reverse_total = 0  # same rule with the opposite priority: should land close if deduplication works
    for view, people in detections.items():
        for index, person in enumerate(people):
            owners[view, index] = owner_of(view, index, detections, matrices, zoom, size)
            if owners[view, index][0] == view:
                counted[view].append(person)
            if owner_of(view, index, detections, matrices, zoom, size, -1)[0] == view:
                reverse_total += 1

    output_dir = output_root / run_dir.name
    output_dir.mkdir(parents=True, exist_ok=True)
    for view, image in images.items():
        canvas = image.copy()
        for person in detections[view]:
            kept = any(person is p for p in counted[view])
            x1, y1, x2, y2 = person.box.astype(int)
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (60, 200, 60) if kept else (150, 150, 150), 2 if kept else 1)
        cv2.imwrite(str(output_dir / f"room_{view}.jpg"), canvas)

    people_seen = sum(len(p) for p in detections.values())
    room = [p for people in counted.values() for p in people]
    totals = {
        "run": run_dir.name,
        "views": len(images),
        "people": len(room),
        "seated": sum(p.seated for p in room),
        "standing": sum(not p.seated for p in room),
        "detections_all_views": people_seen,
        "busiest_single_view": max(len(p) for p in detections.values()),
        "people_reverse_priority": reverse_total,
        **{f"counted_in_{view}": len(counted[view]) for view in counted},
    }
    write_room_json(output_dir / "room.json", run_dir.name, size, zoom, detections, owners, totals)
    return totals


def write_room_json(path, run_name, size, zoom, detections, owners, totals):
    """Every detection with its box and the (view, index) that counts it: all the viewer needs."""
    stamp = re.fullmatch(r"(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})", run_name)
    views = []
    for view, people in detections.items():
        views.append({"view": view, "zoom": zoom[view], "people": [{
            "id": index,
            "box": [round(float(value), 1) for value in person.box],
            "confidence": round(person.confidence, 2),
            "seated": bool(person.seated),
            "from_tile": bool(person.from_tile),
            "counted": owners[view, index][0] == view,
            "owner": {"view": owners[view, index][0], "id": int(owners[view, index][1])},
        } for index, person in enumerate(people)]})
    path.write_text(json.dumps({
        "run": run_name,
        "captured_at": "{}-{}-{}T{}:{}:{}".format(*stamp.groups()) if stamp else None,
        "image_size": list(size),
        "totals": totals,
        "views": views,
    }, indent=1), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Count the people in the room, each person once.")
    parser.add_argument("runs", nargs="*", type=Path,
                        help=f"capture run folders (default: every folder in {DEFAULT_IMAGES_ROOT})")
    parser.add_argument("--model", default=str(DEFAULT_MODEL), help="YOLO pose weights")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT_ROOT, help="output root")
    args = parser.parse_args()

    calibration = load_calibration()
    matrices = all_homographies(calibration)
    runs = args.runs or sorted(p for p in DEFAULT_IMAGES_ROOT.glob("*") if p.is_dir())
    model = YOLO(args.model)

    rows = []
    print(f"{'run':<16} {'views':>5} {'people':>6} {'seated':>6} {'standing':>8} "
          f"{'all views':>9} {'busiest':>7} {'reverse':>7}")
    for run_dir in runs:
        row = count_room(model, run_dir, calibration, matrices, args.out)
        rows.append(row)
        print(f"{row['run']:<16} {row['views']:>5} {row['people']:>6} {row['seated']:>6} {row['standing']:>8} "
              f"{row['detections_all_views']:>9} {row['busiest_single_view']:>7} {row['people_reverse_priority']:>7}")

    args.out.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(key for row in rows for key in row))  # partial runs lack some views
    with open(args.out / "room_counts.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\npeople = each person once; all views = plain sum; reverse = same rule, least zoomed view first")
    print(f"CSV: {args.out / 'room_counts.csv'}")


if __name__ == "__main__":
    main()
