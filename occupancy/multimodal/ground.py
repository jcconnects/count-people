#!/usr/bin/env python3
"""Multimodal experiment: Qwen3-VL-4B points at the head of every person, tile by tile.

Each view is cut into overlapping tiles (people at the back are 40-80 px tall); the model returns
one point per head in each tile, and points the overlap sees twice are merged. The result is a
detections.csv with points only (no boxes), deduplicated across views by occupancy/dedup.py like
every other method.

Usage:
    .venv/Scripts/python -X utf8 occupancy/multimodal/ground.py                     # every run in snapshots/
    .venv/Scripts/python -X utf8 occupancy/multimodal/ground.py snapshots/20261022_194351

With OLLAMA_URL in .env the model runs on the university's Ollama server instead (no torch needed).

Output: results/qwen/<run>/ (results/qwen_ollama/<run>/ on the server): detections.csv, cost.json
and answers.jsonl (the raw answers, to debug the parsing). No images are written.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from dedup import DETECTIONS_FILE, Detection, write_detections  # noqa: E402
from qwen import COORDINATE_SCALE, is_remote, load_model, parse_points  # noqa: E402

REPO_ROOT = HERE.parents[1]
DEFAULT_IMAGES_ROOT = REPO_ROOT / "snapshots"
RESULTS_ROOT = REPO_ROOT / "results"
VIEWS = [f"COUNT_{letter}" for letter in "ABCDEFGHIJKL"]

TILE_GRID = (3, 2)       # columns, rows: 1920x1080 becomes six ~730x620 tiles, each seen near full size
TILE_OVERLAP = 0.15
# --tiles wide cuts only the wide views, as the YOLO track does (occupancy/yolo/count_people.py). In the
# close-ups a person can be larger than a tile, and the model sees only pieces of them.
WIDE_VIEWS = {"COUNT_A", "COUNT_I", "COUNT_J", "COUNT_K", "COUNT_L"}
TILE_MODES = ("all", "wide", "none")
MERGE_RADIUS_PX = 20     # two points this close, from overlapping tiles, are the same head
PROMPT = ("Point to the head of every person in this image, including people who are partly hidden, "
          "seen from behind, or small in the background. Do not point at empty chairs, bags or coats. "
          'Answer only with JSON: [{"point_2d": [x, y], "label": "person"}, ...]. '
          "Answer [] if there is nobody.")


def tiles_of(width, height):
    columns, rows = TILE_GRID
    tile_width = int(width / (columns - (columns - 1) * TILE_OVERLAP))
    tile_height = int(height / (rows - (rows - 1) * TILE_OVERLAP))
    for row in range(rows):
        for column in range(columns):
            x = round(column * (width - tile_width) / max(columns - 1, 1))
            y = round(row * (height - tile_height) / max(rows - 1, 1))
            yield x, y, tile_width, tile_height


def merge(points):
    """Average the points closer than MERGE_RADIUS_PX: one head seen by two overlapping tiles."""
    groups = []
    for point in points:
        for group in groups:
            cx = sum(p[0] for p in group) / len(group)
            cy = sum(p[1] for p in group) / len(group)
            if ((point[0] - cx) ** 2 + (point[1] - cy) ** 2) ** 0.5 <= MERGE_RADIUS_PX:
                group.append(point)
                break
        else:
            groups.append([point])
    return [(sum(p[0] for p in g) / len(g), sum(p[1] for p in g) / len(g)) for g in groups]


def ground_view(qwen, image, log, tiled=True):
    height, width = image.shape[:2]
    points = []
    for x, y, w, h in (tiles_of(width, height) if tiled else [(0, 0, width, height)]):
        answer = qwen.ask(image[y:y + h, x:x + w], PROMPT)
        found = parse_points(answer)
        log.append({"tile": [x, y, w, h], "answer": answer, "points": len(found)})
        points += [(x + px / COORDINATE_SCALE * w, y + py / COORDINATE_SCALE * h) for px, py in found]
    return merge(points)


def main():
    parser = argparse.ArgumentParser(description="Qwen3-VL grounding: one point per head.")
    parser.add_argument("runs", nargs="*", type=Path, help=f"run folders (default: all in {DEFAULT_IMAGES_ROOT})")
    parser.add_argument("--out", type=Path, help="default: results/qwen, or results/qwen_ollama on the server")
    parser.add_argument("--tiles", choices=TILE_MODES, default="all",
                        help="cut every view into tiles (default), only the wide views, or none")
    args = parser.parse_args()
    runs = args.runs or sorted(p for p in DEFAULT_IMAGES_ROOT.glob("*") if p.is_dir())

    qwen = load_model()
    out_root = args.out or RESULTS_ROOT / ("qwen_ollama" if is_remote(qwen) else "qwen")
    for run_dir in runs:
        qwen.reset_vram()
        started = time.perf_counter()
        detections, log = {}, []
        for view in VIEWS:
            image = cv2.imread(str(run_dir / f"{view}.jpg"))
            if image is None:
                continue
            view_log = []
            tiled = args.tiles == "all" or (args.tiles == "wide" and view in WIDE_VIEWS)
            detections[view] = [Detection(view, point) for point in ground_view(qwen, image, view_log, tiled)]
            log += [{"view": view, **entry} for entry in view_log]
        out = out_root / run_dir.name
        write_detections(out / DETECTIONS_FILE, detections)
        cost = {"seconds": round(time.perf_counter() - started, 1), "vram_peak_mb": qwen.vram_peak_mb(),
                "model": qwen.model_name}
        (out / "cost.json").write_text(json.dumps(cost), encoding="utf-8")
        (out / "answers.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in log),
                                           encoding="utf-8")
        print(f"{run_dir.name}: {sum(map(len, detections.values()))} points in {len(detections)} views, "
              f"{cost['seconds']} s, {cost['vram_peak_mb']} MB VRAM")
    print(f"Next: python -X utf8 occupancy/dedup.py {out_root}")


if __name__ == "__main__":
    main()
