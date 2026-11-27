#!/usr/bin/env python3
"""Count the people in each camera view of the auditorium with a YOLO pose model (issue #30).

Needs no chair map: it finds people, tells seated from standing by their body keypoints, and
writes one CSV row per view plus an annotated copy of each image for a human to check.

Usage:
    python occupancy/yolo/count_people.py                      # every run folder under snapshots/
    python occupancy/yolo/count_people.py snapshots/20261022_194351
    python occupancy/yolo/count_people.py --no-tiles           # one pass per image, for comparison

Output: results/yolo/<run>/counts.csv, results/yolo/<run>/detections.csv (the format every method
writes, read by occupancy/dedup.py and evaluation/evaluate.py) and results/yolo/<run>/COUNT_X.jpg
(annotated, git-ignored).
"""
import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO, settings

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # occupancy/, for dedup.py
from dedup import DETECTIONS_FILE, Detection, write_detections  # noqa: E402

# Ultralytics sends usage analytics by default; nothing about these runs leaves the machine. Persists per user.
settings.update({"sync": False})

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_IMAGES_ROOT = REPO_ROOT / "snapshots"  # where capture_presets.py writes
DEFAULT_OUTPUT_ROOT = REPO_ROOT / "results" / "yolo"
DEFAULT_MODEL = Path(__file__).resolve().parent / "weights" / "yolo26m-pose.pt"  # downloaded on first run

# --- detection ---
# Tuned on the development runs against the ground truth (2026-11-22): 0.35 missed small people at the
# back; with the face rule below, 0.25 recovers them without letting body parts in.
MIN_PERSON_CONFIDENCE = 0.25
INFERENCE_SIZE_PX = 1280      # long side YOLO sees; the camera frames are 1920x1080
DUPLICATE_IOU = 0.5           # two boxes overlapping this much are the same person
CONTAINED_FRACTION = 0.7      # a box this much inside a stronger one is a cut-off copy from a tile edge
# In a full row the box of someone behind sits almost inside the box of the person in front. Two
# overlapping boxes stay two people when their heads are this many body widths apart (tuned on the
# development runs, 2026-11-22: half of the people still missed were lost in this merge).
DISTINCT_HEADS_IN_WIDTHS = 0.5

# --- tiling: people at the back of the room are only 20-40 px tall in the full frame ---
TILE_GRID = (2, 2)            # columns, rows; each tile is then seen at ~2x zoom
TILE_OVERLAP = 0.15           # fraction of a tile shared with its neighbour, so nobody is split in half
# The wide views also get a 3x3 grid (~3x zoom): most people missed against the ground truth were small
# ones at the back of COUNT_J, COUNT_K and COUNT_L.
FINE_TILE_GRID = (3, 3)
FINE_TILE_OVERLAP = 0.2
WIDE_VIEWS = {"COUNT_A", "COUNT_I", "COUNT_J", "COUNT_K", "COUNT_L"}
# A tile cuts the people on its inner edges in half; the full pass or the neighbour tile sees them whole.
TILE_EDGE_PX = 4

# --- a person needs a head ---
# Most false positives against the ground truth were body parts: an arm or legs at the frame border,
# or half a person cut by a tile. They have no face keypoint (nose, eyes, ears), so a detection is kept
# only when one of them reaches this confidence. Ears count, so people seen from behind stay.
FACE = (0, 1, 2, 3, 4)
MIN_FACE_CONFIDENCE = 0.2

# --- seated or standing, from COCO keypoints ---
SHOULDERS, HIPS, KNEES = (5, 6), (11, 12), (13, 14)
MIN_KEYPOINT_CONFIDENCE = 0.5
# Standing, the thigh hangs straight down: hip-to-knee is about 0.9x the shoulder-to-hip length.
# Seated, the thigh is near horizontal and from the camera's height it shrinks to ~0.2-0.4x.
STANDING_THIGH_TO_TORSO = 0.6  # not yet tuned on labels (issue #32)


@dataclass
class Person:
    box: np.ndarray        # x1, y1, x2, y2 in pixels of the full image
    confidence: float
    keypoints: np.ndarray  # 17 x 3: x, y, confidence
    from_tile: bool        # found by a zoomed tile, not by the full-image pass
    seated: bool = True


def tiles_of(width, height, grid=TILE_GRID, overlap=TILE_OVERLAP):
    """Yield (x, y, w, h) for an overlapping grid that covers the whole image."""
    columns, rows = grid
    tile_width = int(width / (columns - (columns - 1) * overlap))
    tile_height = int(height / (rows - (rows - 1) * overlap))
    for row in range(rows):
        for column in range(columns):
            x = round(column * (width - tile_width) / max(columns - 1, 1))
            y = round(row * (height - tile_height) / max(rows - 1, 1))
            yield x, y, tile_width, tile_height


def detect(model, image, offset=(0, 0), from_tile=False, min_confidence=MIN_PERSON_CONFIDENCE):
    """Run the pose model on one image (or tile) and return people in full-image coordinates."""
    result = model.predict(image, imgsz=INFERENCE_SIZE_PX, conf=min_confidence,
                           classes=[0], verbose=False)[0]
    if result.boxes is None or len(result.boxes) == 0:
        return []
    shift = np.array([offset[0], offset[1]], dtype=np.float32)
    boxes = result.boxes.xyxy.cpu().numpy() + np.tile(shift, 2)
    keypoints = result.keypoints.data.cpu().numpy().copy()
    keypoints[:, :, :2] += shift
    confidences = result.boxes.conf.cpu().numpy()
    return [Person(boxes[i], float(confidences[i]), keypoints[i], from_tile) for i in range(len(boxes))]


def head_of(person):
    """Mean of the confident face keypoints, or None when no face keypoint is confident."""
    face = person.keypoints[list(FACE)]
    seen = face[face[:, 2] >= MIN_KEYPOINT_CONFIDENCE]
    return seen[:, :2].mean(axis=0) if len(seen) else None


def same_person(person, other):
    """Overlapping boxes are one person, unless both show a head and the heads are far apart."""
    if iou(person.box, other.box) < DUPLICATE_IOU and fraction_inside(person.box, other.box) < CONTAINED_FRACTION:
        return False
    head, other_head = head_of(person), head_of(other)
    if head is None or other_head is None:
        return True
    width = min(person.box[2] - person.box[0], other.box[2] - other.box[0])
    return np.linalg.norm(head - other_head) <= DISTINCT_HEADS_IN_WIDTHS * width


def merge_duplicates(people):
    """The full pass and the tiles see the same person several times: keep one box per person.

    Greedy, strongest first: a box is dropped when it overlaps a kept one (IoU, or mostly inside it,
    like the half-person a tile edge produces) and does not show a different head.
    """
    unique = []
    for person in sorted(people, key=lambda p: -p.confidence):
        if not any(same_person(person, other) for other in unique):
            unique.append(person)
    return unique


def iou(a, b):
    width = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    height = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = width * height
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def fraction_inside(inner, outer):
    """Share of the inner box's area that lies inside the outer box (0 to 1)."""
    width = max(0.0, min(inner[2], outer[2]) - max(inner[0], outer[0]))
    height = max(0.0, min(inner[3], outer[3]) - max(inner[1], outer[1]))
    area = (inner[2] - inner[0]) * (inner[3] - inner[1])
    return width * height / area if area > 0 else 0.0


def is_seated(keypoints):
    """Standing only when a whole thigh is visible and hangs down. Legs hidden behind a seat = seated."""
    for shoulder, hip, knee in zip(SHOULDERS, HIPS, KNEES):
        if min(keypoints[shoulder, 2], keypoints[hip, 2], keypoints[knee, 2]) < MIN_KEYPOINT_CONFIDENCE:
            continue
        torso = keypoints[hip, 1] - keypoints[shoulder, 1]
        thigh = keypoints[knee, 1] - keypoints[hip, 1]
        if torso > 0 and thigh / torso > STANDING_THIGH_TO_TORSO:
            return False
    return True


def cut_by_inner_edge(box, tile, width, height):
    """True when the box touches an edge of its tile that is not the image border."""
    x1, y1, x2, y2 = box
    x, y, w, h = tile
    return ((x > 0 and x1 <= x + TILE_EDGE_PX) or (y > 0 and y1 <= y + TILE_EDGE_PX) or
            (x + w < width and x2 >= x + w - TILE_EDGE_PX) or (y + h < height and y2 >= y + h - TILE_EDGE_PX))


def has_face(person):
    return max(person.keypoints[i, 2] for i in FACE) >= MIN_FACE_CONFIDENCE


def count_view(model, image, use_tiles, min_confidence=MIN_PERSON_CONFIDENCE, view=None):
    """All people in one camera view, each marked seated or standing.

    min_confidence is lowered by the YOLO + multimodal experiment, where the VLM filters the extra guesses.
    view (e.g. "COUNT_J") turns on the finer tiles for the wide views.
    """
    full_pass = detect(model, image, min_confidence=min_confidence)
    people = list(full_pass)
    if use_tiles:
        height, width = image.shape[:2]
        grids = [(TILE_GRID, TILE_OVERLAP)] + ([(FINE_TILE_GRID, FINE_TILE_OVERLAP)] if view in WIDE_VIEWS else [])
        for grid, overlap in grids:
            for tile in tiles_of(width, height, grid, overlap):
                x, y, w, h = tile
                found = detect(model, image[y:y + h, x:x + w], offset=(x, y), from_tile=True,
                               min_confidence=min_confidence)
                people += [p for p in found if not cut_by_inner_edge(p.box, tile, width, height)]
    people = [person for person in merge_duplicates(people) if has_face(person)]
    for person in people:
        person.seated = is_seated(person.keypoints)
        # The kept box may come from a tile even when the full pass saw the person too; only
        # people the full pass missed entirely count as found by the tiles.
        person.from_tile = person.from_tile and not any(
            fraction_inside(person.box, seen.box) >= 0.5 or fraction_inside(seen.box, person.box) >= 0.5
            for seen in full_pass)
    return people


def anchor(person):
    """One body point that is the same 3D spot in every view: between the shoulders, else upper chest."""
    keypoints = person.keypoints
    if min(keypoints[s, 2] for s in SHOULDERS) >= MIN_KEYPOINT_CONFIDENCE:
        return keypoints[list(SHOULDERS), :2].mean(axis=0)
    x1, y1, x2, y2 = person.box
    return np.array([(x1 + x2) / 2, y1 + 0.25 * (y2 - y1)])


def to_detection(view, person):
    """The person as a row of detections.csv, the format shared by every method."""
    point = anchor(person)
    return Detection(view, (float(point[0]), float(point[1])), person.confidence,
                     tuple(float(value) for value in person.box))


def draw(image, people):
    """Green box = seated, red = standing, dashed-looking thin box = only the zoomed tiles found it."""
    canvas = image.copy()
    for person in people:
        x1, y1, x2, y2 = person.box.astype(int)
        color = (60, 200, 60) if person.seated else (40, 40, 230)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 1 if person.from_tile else 2)
        cv2.putText(canvas, f"{person.confidence:.2f}", (x1, max(y1 - 4, 10)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    return canvas


def count_run(model, run_dir, output_root, use_tiles):
    """Count every COUNT_X.jpg in one capture run; return the rows written to counts.csv."""
    images = sorted(run_dir.glob("COUNT_*.jpg"))
    if not images:
        print(f"{run_dir.name}: no COUNT_*.jpg images, skipped", file=sys.stderr)
        return []
    output_dir = output_root / run_dir.name
    output_dir.mkdir(parents=True, exist_ok=True)

    rows, detections = [], {}
    for path in images:
        image = cv2.imread(str(path))
        if image is None:
            print(f"{path}: unreadable image, skipped", file=sys.stderr)
            continue
        people = count_view(model, image, use_tiles, view=path.stem)
        detections[path.stem] = [to_detection(path.stem, person) for person in people]
        cv2.imwrite(str(output_dir / path.name), draw(image, people))
        heights = [p.box[3] - p.box[1] for p in people]
        rows.append({
            "view": path.stem,
            "people": len(people),
            "seated": sum(p.seated for p in people),
            "standing": sum(not p.seated for p in people),
            "only_found_by_tiles": sum(p.from_tile for p in people),
            "smallest_person_px": round(min(heights)) if heights else "",
            "mean_confidence": round(float(np.mean([p.confidence for p in people])), 2) if people else "",
        })

    write_detections(output_dir / DETECTIONS_FILE, detections)
    with open(output_dir / "counts.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return rows


def print_summary(run_name, rows):
    """Per view, then the room as a range: views overlap, so the true total sits between these two."""
    print(f"\n{run_name}")
    print(f"  {'view':<8} {'people':>6} {'seated':>6} {'standing':>8} {'tiles':>5} {'min px':>6}")
    for row in rows:
        print(f"  {row['view']:<8} {row['people']:>6} {row['seated']:>6} {row['standing']:>8} "
              f"{row['only_found_by_tiles']:>5} {row['smallest_person_px']:>6}")
    seated = [row["seated"] for row in rows]
    # At least as many as the busiest single view; at most every view added up (overlaps counted twice).
    print(f"  seated in the room: at least {max(seated)}, at most {sum(seated)} "
          f"(occupancy/dedup.py counts each person once)")


def main():
    parser = argparse.ArgumentParser(description="Count people per camera view with YOLO.")
    parser.add_argument("runs", nargs="*", type=Path,
                        help=f"capture run folders (default: every folder in {DEFAULT_IMAGES_ROOT})")
    parser.add_argument("--model", default=str(DEFAULT_MODEL), help="YOLO pose weights")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT_ROOT, help="output root")
    parser.add_argument("--no-tiles", action="store_true", help="skip the zoomed tiles (faster, misses small people)")
    args = parser.parse_args()

    runs = args.runs or sorted(p for p in DEFAULT_IMAGES_ROOT.glob("*") if p.is_dir())
    if not runs:
        sys.exit(f"No run folders found. Put captures in {DEFAULT_IMAGES_ROOT} or pass a folder.")

    Path(args.model).parent.mkdir(parents=True, exist_ok=True)
    model = YOLO(args.model)
    for run_dir in runs:
        rows = count_run(model, run_dir, args.out, use_tiles=not args.no_tiles)
        if rows:
            print_summary(run_dir.name, rows)
    print(f"\nCSV and annotated images: {args.out}")


if __name__ == "__main__":
    main()
