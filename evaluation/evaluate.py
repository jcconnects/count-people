#!/usr/bin/env python3
"""Score any method's detections.csv against the person-level ground truth.

Reads results/<method>/<run>/detections.csv (the format every method writes) and
evaluation/groundtruth/<run>/<annotator>.json (written by evaluation/annotator/). Deduplication is
occupancy/dedup.py, the same for every method, so only the detection step differs.

Metrics (docs/pipeline.md explains them):
- detector, per image: precision, recall and F1 per view. A detection matches a ground-truth head
  point when the point lies inside its box, or within MATCH_RADIUS_PX of its point for methods
  without boxes; one-to-one, closest pairs first.
- system, per run: predicted total against the ground-truth total, the plain sum of the views as
  the naive reference, and MAE over the runs of the split.
- deduplication: how many ground-truth people were counted 0, 1 or 2+ times, plus counted
  detections that match nobody (false positives that reached the total).
- human agreement: for runs with two annotators, total difference and point F1 between them.
- cost: seconds per run and peak VRAM, when the method wrote cost.json next to detections.csv.

People marked "uncertain" are neither hits nor misses. Only views the annotator marked as reviewed
are scored, and a run's total is compared only when all of its views were reviewed.

Usage:
    python -X utf8 evaluation/evaluate.py results/yolo                    # development runs
    python -X utf8 evaluation/evaluate.py results/yolo results/qwen --split test   # the final table

Output: results/<method>/evaluation/<split>_views.csv and <split>_runs.csv, plus a printed summary.
Standard library only.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "occupancy"))
from dedup import (CALIBRATION_FILE, DETECTIONS_FILE, all_homographies, count, load_calibration,  # noqa: E402
                   owners, read_detections)

GROUNDTRUTH_ROOT = REPO_ROOT / "evaluation" / "groundtruth"
SPLITS_FILE = REPO_ROOT / "evaluation" / "splits.json"
# Point-only methods (a VLM pointing at heads) match a head point within this distance.
MATCH_RADIUS_PX = 30


# --- ground truth ---

def read_groundtruth(path):
    """One annotator's file: {"run", "annotator", "views_done", "people": [{"points": {view: {x, y}}}]}."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    data["people"] = [person for person in data["people"] if person.get("points")]
    return data


def groundtruth_files(run, root=GROUNDTRUTH_ROOT):
    return sorted((root / run).glob("*.json"))


def splits(path=SPLITS_FILE):
    """{"dev": [run prefix, ...], "test": [...], ...}: a run belongs to a split if its name starts so."""
    table = json.loads(Path(path).read_text(encoding="utf-8"))
    return {name: prefixes for name, prefixes in table.items() if not name.startswith("_")}  # "_" = comment


def in_split(run, prefixes):
    return any(run.startswith(prefix) for prefix in prefixes)


# --- matching ---

def distance(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def can_match(detection, point):
    """Cost of pairing this detection with a head point, or None when they cannot be the same person."""
    if detection.box is not None:
        x1, y1, x2, y2 = detection.box
        if not (x1 <= point[0] <= x2 and y1 <= point[1] <= y2):
            return None
        return distance(((x1 + x2) / 2, y1), point)  # heads sit near the top centre of a person's box
    gap = distance(detection.point, point)
    return gap if gap <= MATCH_RADIUS_PX else None


def match(detections, points):
    """One-to-one pairs {detection index: point index}, closest pairs first."""
    pairs = sorted((cost, d, p) for d, detection in enumerate(detections) for p, point in enumerate(points)
                   if (cost := can_match(detection, point)) is not None)
    matched, used_points = {}, set()
    for _, d, p in pairs:
        if d not in matched and p not in used_points:
            matched[d] = p
            used_points.add(p)
    return matched


def points_in(groundtruth, view):
    """[(person index, (x, y), uncertain)] for every person the annotator marked in this view."""
    return [(index, (person["points"][view]["x"], person["points"][view]["y"]), bool(person.get("uncertain")))
            for index, person in enumerate(groundtruth["people"]) if view in person["points"]]


def f1(precision, recall):
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def ratio(part, whole):
    return part / whole if whole else 0.0


# --- one method on one run ---

def evaluate_run(detections, groundtruth, calibration, matrices):
    """Per-view detector rows and one system row for a run."""
    views_done = [view for view in calibration["views"] if view in groundtruth["views_done"]]
    owned = owners(detections, calibration, matrices)
    person_of = {}  # (view, detection index) -> ground-truth person index, or "uncertain"
    view_rows = []
    for view in views_done:
        found = detections.get(view, [])
        marked = points_in(groundtruth, view)
        matched = match(found, [point for _, point, _ in marked])
        hits = misses = false_positives = 0
        for d in range(len(found)):
            if d in matched:
                person, _, uncertain = marked[matched[d]]
                person_of[view, d] = "uncertain" if uncertain else person
                hits += not uncertain
            else:
                false_positives += 1
        matched_points = set(matched.values())
        misses = sum(1 for p, (_, _, uncertain) in enumerate(marked) if p not in matched_points and not uncertain)
        precision, recall = ratio(hits, hits + false_positives), ratio(hits, hits + misses)
        view_rows.append({"view": view, "groundtruth": sum(not u for _, _, u in marked), "detected": len(found),
                          "hits": hits, "misses": misses, "false_positives": false_positives,
                          "precision": round(precision, 3), "recall": round(recall, 3),
                          "f1": round(f1(precision, recall), 3)})

    # Deduplication: follow every counted detection back to the person it matched.
    times_counted = [0] * len(groundtruth["people"])
    counted_false_positives = 0
    for (view, d), (owner_view, _) in owned.items():
        if owner_view != view or view not in views_done:
            continue
        person = person_of.get((view, d))
        if person is None:
            counted_false_positives += 1
        elif person != "uncertain":
            times_counted[person] += 1
    certain = [i for i, person in enumerate(groundtruth["people"]) if not person.get("uncertain")]
    complete = len(views_done) == len(calibration["views"])
    totals = count(detections, calibration, matrices)
    truth = len(certain)
    run_row = {
        "run": groundtruth["run"], "annotator": groundtruth["annotator"],
        "views_reviewed": len(views_done), "complete": int(complete),
        "groundtruth_people": truth if complete else "",
        "groundtruth_uncertain": len(groundtruth["people"]) - truth,
        "predicted": totals["people"], "naive_sum": totals["detections_all_views"],
        "error": totals["people"] - truth if complete else "",
        "relative_error": round((totals["people"] - truth) / truth, 3) if complete and truth else "",
        "naive_error": totals["detections_all_views"] - truth if complete else "",
        "counted_0": sum(times_counted[i] == 0 for i in certain),
        "counted_1": sum(times_counted[i] == 1 for i in certain),
        "counted_2plus": sum(times_counted[i] >= 2 for i in certain),
        "counted_false_positives": counted_false_positives,
    }
    return view_rows, run_row


def read_cost(run_dir):
    """{"seconds": ..., "vram_peak_mb": ...} when the method recorded it."""
    path = run_dir / "cost.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


# --- human agreement ---

def agreement(first, second, calibration):
    """Total difference and head-point F1 between two annotators of the same run."""
    hits = only_first = only_second = 0
    for view in calibration["views"]:
        if view not in first["views_done"] or view not in second["views_done"]:
            continue
        a = [point for _, point, _ in points_in(first, view)]
        b = [point for _, point, _ in points_in(second, view)]
        pairs = sorted((distance(p, q), i, j) for i, p in enumerate(a) for j, q in enumerate(b)
                       if distance(p, q) <= MATCH_RADIUS_PX)
        used_a, used_b = set(), set()
        for _, i, j in pairs:
            if i not in used_a and j not in used_b:
                used_a.add(i)
                used_b.add(j)
        hits += len(used_a)
        only_first += len(a) - len(used_a)
        only_second += len(b) - len(used_b)
    precision, recall = ratio(hits, hits + only_second), ratio(hits, hits + only_first)
    return {"run": first["run"], "annotators": f"{first['annotator']} x {second['annotator']}",
            "total_first": sum(not p.get("uncertain") for p in first["people"]),
            "total_second": sum(not p.get("uncertain") for p in second["people"]),
            "points_matched": hits, "only_first": only_first, "only_second": only_second,
            "point_f1": round(f1(precision, recall), 3)}


# --- reporting ---

def write_csv(path, rows):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(dict.fromkeys(key for row in rows for key in row)))
        writer.writeheader()
        writer.writerows(rows)


def summarize_views(view_rows):
    """Detector metrics per view, pooled over the runs of the split."""
    pooled = {}
    for row in view_rows:
        total = pooled.setdefault(row["view"], {"hits": 0, "misses": 0, "false_positives": 0})
        for key in total:
            total[key] += row[key]
    summary = []
    for view in sorted(pooled):
        t = pooled[view]
        precision, recall = ratio(t["hits"], t["hits"] + t["false_positives"]), ratio(t["hits"], t["hits"] + t["misses"])
        summary.append((view, precision, recall, f1(precision, recall)))
    return summary


def main():
    parser = argparse.ArgumentParser(description="Score methods against the person-level ground truth.")
    parser.add_argument("methods", nargs="+", type=Path, help="method folders, e.g. results/yolo")
    parser.add_argument("--split", default="dev", help="dev (tuning), test (final table), empty, or all")
    parser.add_argument("--groundtruth", type=Path, default=GROUNDTRUTH_ROOT)
    parser.add_argument("--calibration", type=Path, default=CALIBRATION_FILE)
    args = parser.parse_args()

    calibration = load_calibration(args.calibration)
    matrices = all_homographies(calibration)
    split_table = splits()
    prefixes = [p for name in split_table for p in split_table[name]] if args.split == "all" \
        else split_table.get(args.split)
    if prefixes is None:
        sys.exit(f"Unknown split {args.split!r}. Known: {', '.join(split_table)}, all.")
    labelled = sorted(p.name for p in args.groundtruth.iterdir() if p.is_dir() and in_split(p.name, prefixes)) \
        if args.groundtruth.is_dir() else []
    if not labelled:
        sys.exit(f"No ground truth for split {args.split!r} in {args.groundtruth}. Label runs with evaluation/annotator/.")

    for method_dir in args.methods:
        view_rows, run_rows = [], []
        for run in labelled:
            run_dir = method_dir / run
            if not (run_dir / DETECTIONS_FILE).is_file():
                print(f"{method_dir.name}: no {DETECTIONS_FILE} for {run}, skipped", file=sys.stderr)
                continue
            detections = read_detections(run_dir / DETECTIONS_FILE)
            for path in groundtruth_files(run, args.groundtruth):
                groundtruth = read_groundtruth(path)
                views, row = evaluate_run(detections, groundtruth, calibration, matrices)
                view_rows += [{"run": run, "annotator": groundtruth["annotator"], **v} for v in views]
                run_rows.append({**row, **read_cost(run_dir)})
        out = method_dir / "evaluation"
        write_csv(out / f"{args.split}_views.csv", view_rows)
        write_csv(out / f"{args.split}_runs.csv", run_rows)

        print(f"\n{method_dir.name} · split {args.split}")
        print(f"  {'run':<16} {'annot.':<10} {'truth':>5} {'pred.':>5} {'error':>6} {'naive':>5} "
              f"{'0x':>4} {'1x':>4} {'2x+':>4} {'FP':>4}")
        for r in run_rows:
            print(f"  {r['run']:<16} {r['annotator']:<10} {str(r['groundtruth_people']):>5} {r['predicted']:>5} "
                  f"{str(r['error']):>6} {r['naive_sum']:>5} {r['counted_0']:>4} {r['counted_1']:>4} "
                  f"{r['counted_2plus']:>4} {r['counted_false_positives']:>4}")
        errors = [abs(r["error"]) for r in run_rows if r["error"] != ""]
        if errors:
            print(f"  MAE over {len(errors)} complete run(s): {sum(errors) / len(errors):.1f} people")
        for view, precision, recall, score in summarize_views(view_rows):
            print(f"  {view:<8} precision {precision:.2f}  recall {recall:.2f}  F1 {score:.2f}")
        print(f"  CSV: {out}")

    for run in labelled:
        files = groundtruth_files(run, args.groundtruth)
        if len(files) >= 2:
            row = agreement(read_groundtruth(files[0]), read_groundtruth(files[1]), calibration)
            print(f"\nhuman agreement {row['run']} ({row['annotators']}): totals {row['total_first']} "
                  f"vs {row['total_second']}, point F1 {row['point_f1']}")


if __name__ == "__main__":
    main()
