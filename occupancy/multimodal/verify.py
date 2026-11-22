#!/usr/bin/env python3
"""YOLO + multimodal experiment: YOLO proposes with a low threshold, Qwen3-VL-4B checks each crop.

Lowering YOLO's threshold recovers people it would miss, but also brings in coats, bags and chair
backs. The VLM sees each candidate's crop and answers whether it is a person; P(yes) becomes the
score, and candidates under the threshold are dropped. The anchor is YOLO's (between the
shoulders), so deduplication works as in the YOLO experiment.

Every candidate is kept in candidates.csv with its P(yes), so the threshold can be tuned on the
development runs without running the model again (--rethreshold).

Usage:
    .venv/Scripts/python -X utf8 occupancy/multimodal/verify.py                    # every run in snapshots/
    .venv/Scripts/python -X utf8 occupancy/multimodal/verify.py snapshots/20261022_194351
    python -X utf8 occupancy/multimodal/verify.py --rethreshold 0.7                # no GPU needed

With OLLAMA_URL in .env, Qwen runs on the university's Ollama server; YOLO still runs here.

Output: results/yolo_qwen/<run>/ (results/yolo_qwen_ollama/<run>/ on the server): detections.csv,
candidates.csv and cost.json. No images are written.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "yolo")]
from dedup import DETECTIONS_FILE, Detection, write_detections  # noqa: E402

REPO_ROOT = HERE.parents[1]
DEFAULT_IMAGES_ROOT = REPO_ROOT / "snapshots"
RESULTS_ROOT = REPO_ROOT / "results"
CANDIDATES_FILE = "candidates.csv"
VIEWS = [f"COUNT_{letter}" for letter in "ABCDEFGHIJKL"]

PROPOSAL_CONFIDENCE = 0.15   # YOLO alone uses 0.35; the VLM filters what this lets in
DEFAULT_THRESHOLD = 0.5      # P(yes) to keep a candidate; tune on the dev runs only
CROP_PADDING = 0.25          # context around the box, as a fraction of its size
MIN_CROP_SIDE_PX = 96        # tiny crops are enlarged so the model sees more than a few patches
PROMPT = ("Is there a real person in this picture, sitting or standing, even if partly hidden? "
          "A coat, bag or empty chair is not a person. Answer yes or no.")


def crop(image, box):
    import cv2  # only needed with the GPU path
    height, width = image.shape[:2]
    x1, y1, x2, y2 = box
    pad_x, pad_y = CROP_PADDING * (x2 - x1), CROP_PADDING * (y2 - y1)
    left, top = max(0, int(x1 - pad_x)), max(0, int(y1 - pad_y))
    right, bottom = min(width, int(x2 + pad_x)), min(height, int(y2 + pad_y))
    patch = image[top:bottom, left:right]
    side = min(patch.shape[:2])
    if side and side < MIN_CROP_SIDE_PX:
        factor = MIN_CROP_SIDE_PX / side
        patch = cv2.resize(patch, None, fx=factor, fy=factor, interpolation=cv2.INTER_CUBIC)
    return patch


def write_candidates(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["view", "x1", "y1", "x2", "y2", "px", "py",
                                                  "yolo_confidence", "p_yes"])
        writer.writeheader()
        writer.writerows(rows)


def apply_threshold(candidates_path, threshold):
    """Detections from the saved candidates: those whose P(yes) reaches the threshold."""
    detections = {}
    with open(candidates_path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            detections.setdefault(row["view"], [])
            if float(row["p_yes"]) >= threshold:
                box = tuple(float(row[k]) for k in ("x1", "y1", "x2", "y2"))
                detections[row["view"]].append(
                    Detection(row["view"], (float(row["px"]), float(row["py"])), float(row["p_yes"]), box))
    write_detections(candidates_path.parent / DETECTIONS_FILE, detections)
    return sum(map(len, detections.values()))


def run_models(runs, out_root, threshold):
    import cv2
    import torch
    from count_people import DEFAULT_MODEL, count_view, to_detection
    from qwen import is_remote, load_model
    from ultralytics import YOLO

    yolo, qwen = YOLO(str(DEFAULT_MODEL)), load_model()
    out_root = out_root or RESULTS_ROOT / ("yolo_qwen_ollama" if is_remote(qwen) else "yolo_qwen")
    gpu = torch.cuda.is_available()
    for run_dir in runs:
        if gpu:
            torch.cuda.reset_peak_memory_stats()
        started = time.perf_counter()
        rows = []
        for view in VIEWS:
            image = cv2.imread(str(run_dir / f"{view}.jpg"))
            if image is None:
                continue
            for person in count_view(yolo, image, use_tiles=True, min_confidence=PROPOSAL_CONFIDENCE, view=view):
                detection = to_detection(view, person)
                p_yes = qwen.probability_yes(crop(image, detection.box), PROMPT)
                rows.append({"view": view, **dict(zip(("x1", "y1", "x2", "y2"), (round(v, 1) for v in detection.box))),
                             "px": round(detection.point[0], 1), "py": round(detection.point[1], 1),
                             "yolo_confidence": round(person.confidence, 3), "p_yes": round(p_yes, 4)})
        out = out_root / run_dir.name
        write_candidates(out / CANDIDATES_FILE, rows)
        kept = apply_threshold(out / CANDIDATES_FILE, threshold)
        cost = {"seconds": round(time.perf_counter() - started, 1),  # VRAM here: YOLO, plus Qwen when local
                "vram_peak_mb": round(torch.cuda.max_memory_allocated() / 2**20) if gpu else None,
                "model": qwen.model_name}
        (out / "cost.json").write_text(json.dumps(cost), encoding="utf-8")
        print(f"{run_dir.name}: {len(rows)} candidates, {kept} kept at P(yes) >= {threshold}, "
              f"{cost['seconds']} s, {cost['vram_peak_mb']} MB VRAM")
    print(f"Next: python -X utf8 occupancy/dedup.py {out_root}")


def main():
    parser = argparse.ArgumentParser(description="YOLO proposes, Qwen3-VL verifies each crop.")
    parser.add_argument("runs", nargs="*", type=Path, help=f"run folders (default: all in {DEFAULT_IMAGES_ROOT})")
    parser.add_argument("--out", type=Path, help="default: results/yolo_qwen, or results/yolo_qwen_ollama on the server")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--rethreshold", type=float, metavar="P",
                        help="rewrite detections.csv from the saved candidates at this threshold (no GPU)")
    args = parser.parse_args()

    if args.rethreshold is not None:
        for path in sorted((args.out or RESULTS_ROOT / "yolo_qwen").glob(f"*/{CANDIDATES_FILE}")):
            print(f"{path.parent.name}: {apply_threshold(path, args.rethreshold)} kept at P(yes) >= {args.rethreshold}")
        return
    runs = args.runs or sorted(p for p in DEFAULT_IMAGES_ROOT.glob("*") if p.is_dir())
    run_models(runs, args.out, args.threshold)


if __name__ == "__main__":
    main()
