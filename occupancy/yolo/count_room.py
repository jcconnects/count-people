#!/usr/bin/env python3
"""Count the people in the room at one moment: each person once, even when several views see them.

Every view is detected on its own (count_people.py) and written as detections.csv, the format every
method shares. The deduplication itself is occupancy/dedup.py, the same for every method: the
calibration (calibrate_views.py) says where each pixel of one view lands in the others, and a
person is counted by the most zoomed-in view that actually detected them at that spot.

Usage:
    python -X utf8 occupancy/yolo/calibrate_views.py     # once, or after a preset changes
    python -X utf8 occupancy/yolo/count_room.py           # every run in snapshots/
    python -X utf8 occupancy/yolo/count_room.py snapshots/20261022_194351

Output: results/yolo/room_counts.csv (one row per run), results/yolo/<run>/detections.csv,
results/yolo/<run>/room.json (every detection
and which view counts it, read by viewer.py) and results/yolo/<run>/room_COUNT_X.jpg, where
green = counted here, grey = already counted by another view (git-ignored).
"""
import argparse
import csv
import json
import re
import time
from pathlib import Path

import cv2
import torch
from ultralytics import YOLO

from count_people import DEFAULT_IMAGES_ROOT, DEFAULT_MODEL, DEFAULT_OUTPUT_ROOT, count_view, to_detection
from dedup import (DETECTIONS_FILE, all_homographies, count, load_calibration, owners, read_detections,
                   write_detections)


def count_room(model, run_dir, calibration, matrices, output_root):
    """Detect every view of one run, then keep each person only in their owner view."""
    width, height = calibration["image_size"]
    images = {view: cv2.imread(str(run_dir / f"{view}.jpg")) for view in calibration["views"]}
    images = {view: image for view, image in images.items() if image is not None}
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    detections = {view: count_view(model, image, use_tiles=True, view=view) for view, image in images.items()}
    cost = {"seconds": round(time.perf_counter() - started, 2),
            "vram_peak_mb": round(torch.cuda.max_memory_allocated() / 2**20) if torch.cuda.is_available() else None}

    output_dir = output_root / run_dir.name
    write_detections(output_dir / DETECTIONS_FILE, {view: [to_detection(view, person) for person in found]
                                                    for view, found in detections.items()})
    # Deduplicate what was written, rounding included, so dedup.py and evaluate.py get this same count.
    people = {view: [] for view in detections} | read_detections(output_dir / DETECTIONS_FILE)
    owned = owners(people, calibration, matrices)
    counted = {view: [person for index, person in enumerate(found) if owned[view, index][0] == view]
               for view, found in detections.items()}

    (output_dir / "cost.json").write_text(json.dumps(cost), encoding="utf-8")  # read by evaluation/evaluate.py
    for view, image in images.items():
        canvas = image.copy()
        for person in detections[view]:
            kept = any(person is p for p in counted[view])
            x1, y1, x2, y2 = person.box.astype(int)
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (60, 200, 60) if kept else (150, 150, 150), 2 if kept else 1)
        cv2.imwrite(str(output_dir / f"room_{view}.jpg"), canvas)

    room = [person for found in counted.values() for person in found]
    deduplicated = count(people, calibration, matrices)
    totals = {
        "run": run_dir.name,
        "views": len(images),
        "people": deduplicated.pop("people"),
        "seated": sum(p.seated for p in room),
        "standing": sum(not p.seated for p in room),
        **deduplicated,
    }
    write_room_json(output_dir / "room.json", run_dir.name, (width, height), calibration["zoom"],
                    detections, owned, totals)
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
    summary = args.out / "room_counts.csv"
    if summary.exists():  # keep the runs not counted this time
        counted = {row["run"] for row in rows}
        with open(summary, newline="", encoding="utf-8") as file:
            rows += [row for row in csv.DictReader(file) if row["run"] not in counted]
    rows.sort(key=lambda row: row["run"])
    fields = list(dict.fromkeys(key for row in rows for key in row))  # partial runs lack some views
    with open(summary, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\npeople = each person once; all views = plain sum; reverse = same rule, least zoomed view first")
    print(f"CSV: {summary}")


if __name__ == "__main__":
    main()
