#!/usr/bin/env python3
"""Count each person once across the 12 views, from any method's detections.csv.

Every detection method (YOLO, multimodal, YOLO + multimodal) writes the same file,
results/<method>/<run>/detections.csv, one row per person found in each view:

    view,x1,y1,x2,y2,px,py,score
    COUNT_B,812,604,890,708,851,630,0.93
    COUNT_I,,,,,1204,388,1.00            <- methods that only return points leave the box empty

(px, py) is the anchor: one body point that is the same 3D spot in every view. The camera only
rotates and zooms around its own centre, so a homography per pair of views (calibrate_views.py)
takes that point from one view to any other, whatever its depth. A person is counted by the most
zoomed-in view that also detected them at that spot; if that view missed them, a view that did
detect them counts them. Views only own people more than BORDER_MARGIN_PX inside their frame.

Standard library only, so the evaluator and the annotation tool can use it on any machine.

Usage:
    python -X utf8 occupancy/dedup.py results/yolo                  # every run under results/yolo/
    python -X utf8 occupancy/dedup.py results/yolo/20261022_194351  # one run

Output: results/<method>/totals.csv, one row per run.
"""
import argparse
import csv
import json
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CALIBRATION_FILE = REPO_ROOT / "occupancy" / "yolo" / "calibration.json"
DETECTIONS_FILE = "detections.csv"
DETECTION_FIELDS = ["view", "x1", "y1", "x2", "y2", "px", "py", "score"]

# A view only "owns" people well inside its frame; someone cut by the border is left to a view
# that sees them whole.
BORDER_MARGIN_PX = 40
# Same person in two views: the projected point lands within this many body widths of the other
# detection. 0.75 (tuned on the development runs, 2026-11-22; it was 0.5) links more of the people seen
# in two views, whose shoulder points shift a little between the two angles.
SAME_PERSON_RADIUS_IN_WIDTHS = 0.75
# For methods without boxes there is no body width; 30 px is about half a person at the back of the
# room in the wide views, and the projection error between views is 4-6 px.
POINT_ONLY_RADIUS_PX = 30


@dataclass(frozen=True)
class Detection:
    view: str
    point: tuple            # anchor (px, py) in pixels of the 1920x1080 image
    score: float = 1.0      # 0 to 1; 1 when the method gives no confidence
    box: tuple = None       # (x1, y1, x2, y2) in pixels, or None for point-only methods

    def match_radius(self):
        if self.box is None:
            return POINT_ONLY_RADIUS_PX
        return SAME_PERSON_RADIUS_IN_WIDTHS * (self.box[2] - self.box[0])


# --- detections.csv ---

def read_detections(path):
    """{view: [Detection, ...]} in file order; a detection's index is its position within its view."""
    detections = {}
    with open(path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            has_box = all(row.get(key, "").strip() for key in ("x1", "y1", "x2", "y2"))
            box = tuple(float(row[key]) for key in ("x1", "y1", "x2", "y2")) if has_box else None
            score = float(row["score"]) if row.get("score", "").strip() else 1.0
            detections.setdefault(row["view"], []).append(
                Detection(row["view"], (float(row["px"]), float(row["py"])), score, box))
    return detections


def write_detections(path, detections):
    """Write {view: [Detection, ...]} as detections.csv, views in name order."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(DETECTION_FIELDS)
        for view in sorted(detections):
            for detection in detections[view]:
                box = [round(value, 1) for value in detection.box] if detection.box else ["", "", "", ""]
                writer.writerow([view, *box, round(detection.point[0], 1), round(detection.point[1], 1),
                                 round(detection.score, 3)])


# --- homographies, in plain Python (3x3 matrices as lists of rows) ---

def identity():
    return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def inverse(m):
    (a, b, c), (d, e, f), (g, h, i) = m
    cofactors = [[e * i - f * h, c * h - b * i, b * f - c * e],
                 [f * g - d * i, a * i - c * g, c * d - a * f],
                 [d * h - e * g, b * g - a * h, a * e - b * d]]
    determinant = a * cofactors[0][0] + b * cofactors[1][0] + c * cofactors[2][0]
    return [[value / determinant for value in row] for row in cofactors]


def load_calibration(path=CALIBRATION_FILE):
    path = Path(path)
    if not path.exists():
        sys.exit(f"{path} not found. Run occupancy/yolo/calibrate_views.py first.")
    return json.loads(path.read_text(encoding="utf-8"))


def all_homographies(calibration):
    """Matrix from every view to every other, chaining calibrated pairs (A->I->J when A-J is missing).

    Breadth-first from each view, so the chain is always the shortest one available.
    """
    neighbours = {view: {} for view in calibration["views"]}
    for pair in calibration["pairs"]:
        forward = [list(map(float, row)) for row in pair["homography"]]
        neighbours[pair["a"]][pair["b"]] = forward
        neighbours[pair["b"]][pair["a"]] = inverse(forward)
    matrices = {}
    for start in calibration["views"]:
        reached = {start: identity()}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for following, step in neighbours[current].items():
                if following not in reached:
                    reached[following] = matmul(step, reached[current])
                    queue.append(following)
        for target, matrix in reached.items():
            matrices[start, target] = matrix
    return matrices


def project(matrix, point):
    """Map one pixel through a homography; None when the spot is behind the other view's camera."""
    x, y = point
    u, v, w = (row[0] * x + row[1] * y + row[2] for row in matrix)
    return None if w <= 1e-9 else (u / w, v / w)


def inside(point, width, height, margin=0):
    return point is not None and margin <= point[0] < width - margin and margin <= point[1] < height - margin


# --- deduplication ---

def detection_at(people, point):
    """Index of the detection whose anchor sits at this point (within its match radius), or None."""
    best_index, best_distance = None, float("inf")
    for index, person in enumerate(people):
        distance = ((person.point[0] - point[0]) ** 2 + (person.point[1] - point[1]) ** 2) ** 0.5
        if distance <= person.match_radius() and distance < best_distance:
            best_index, best_distance = index, distance
    return best_index


def owner_of(view, index, detections, matrices, zoom, size, priority_sign=1):
    """(view, detection index) that counts this person: the most zoomed-in view that detected them here.

    Views that see the spot well inside their frame win over views that see it at the border.
    priority_sign=-1 flips the preference to the least zoomed-in view (used as a cross-check).
    """
    width, height = size
    point = detections[view][index].point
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


def owners(detections, calibration, matrices=None, priority_sign=1):
    """{(view, index): (owner view, owner index)} for every detection; counted when it owns itself.

    Each detection picks its owner from its own anchor, and near the border margin a few pixels of
    projection error can make E pick D while D picks E: then nobody counts the person. Following the
    picks until they settle fixes that: every chain ends at one detection that owns itself, and in a
    loop the member the priority rule prefers becomes the owner.
    """
    matrices = matrices or all_homographies(calibration)
    zoom, size = calibration["zoom"], tuple(calibration["image_size"])
    picked = {(view, index): owner_of(view, index, detections, matrices, zoom, size, priority_sign)
              for view, people in detections.items() for index in range(len(people))}
    preference = lambda key: (priority_sign * zoom[key[0]], key[0])  # noqa: E731, same rule as owner_of
    for key, owner in picked.items():  # a loop's chosen member owns itself before any chain is followed
        if owner != key and picked[owner] != owner:
            loop, current = [], key
            while current not in loop:
                loop.append(current)
                current = picked[current]
            cycle = loop[loop.index(current):]
            if len(cycle) > 1:
                winner = max(cycle, key=preference)
                picked[winner] = winner
    settled = {}
    for key in picked:
        current, seen = key, set()
        while picked[current] != current and current not in seen:
            seen.add(current)
            current = picked[current]
        settled[key] = current
    return settled


def count(detections, calibration, matrices=None):
    """Totals for one run: each person once, plus the checks the reports show next to it."""
    matrices = matrices or all_homographies(calibration)
    owned = owners(detections, calibration, matrices)
    reverse = owners(detections, calibration, matrices, priority_sign=-1)
    counted = {view: sum(owned[view, i][0] == view for i in range(len(people)))
               for view, people in detections.items()}
    return {
        "people": sum(counted.values()),
        "detections_all_views": sum(len(people) for people in detections.values()),
        "busiest_single_view": max((len(people) for people in detections.values()), default=0),
        "people_reverse_priority": sum(reverse[key][0] == key[0] for key in reverse),
        **{f"counted_in_{view}": counted.get(view, 0) for view in calibration["views"]},
    }


def run_dirs(paths):
    """Run folders holding a detections.csv: the paths themselves, or the runs inside a method folder."""
    found = []
    for path in paths:
        if (path / DETECTIONS_FILE).is_file():
            found.append(path)
        else:
            found += sorted(p.parent for p in path.glob(f"*/{DETECTIONS_FILE}"))
    return found


def main():
    parser = argparse.ArgumentParser(description="Count each person once from a method's detections.csv.")
    parser.add_argument("paths", nargs="+", type=Path, help="method folder (results/yolo) or run folders")
    parser.add_argument("--calibration", type=Path, default=CALIBRATION_FILE)
    args = parser.parse_args()

    calibration = load_calibration(args.calibration)
    matrices = all_homographies(calibration)
    runs = run_dirs(args.paths)
    if not runs:
        sys.exit(f"No {DETECTIONS_FILE} found under {', '.join(map(str, args.paths))}.")

    rows_by_method = {}
    print(f"{'method':<12} {'run':<16} {'people':>6} {'all views':>9} {'busiest':>7} {'reverse':>7}")
    for run_dir in runs:
        totals = count(read_detections(run_dir / DETECTIONS_FILE), calibration, matrices)
        row = {"run": run_dir.name, **totals}
        rows_by_method.setdefault(run_dir.parent, []).append(row)
        print(f"{run_dir.parent.name:<12} {run_dir.name:<16} {row['people']:>6} {row['detections_all_views']:>9} "
              f"{row['busiest_single_view']:>7} {row['people_reverse_priority']:>7}")

    for method_dir, rows in rows_by_method.items():
        totals_file = method_dir / "totals.csv"
        merged = {}  # keep the runs this call did not touch
        if totals_file.exists():
            with open(totals_file, newline="", encoding="utf-8") as file:
                merged = {row["run"]: row for row in csv.DictReader(file)}
        merged.update({row["run"]: row for row in rows})
        with open(totals_file, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(merged[run] for run in sorted(merged))
        print(f"CSV: {totals_file}")


if __name__ == "__main__":
    main()
