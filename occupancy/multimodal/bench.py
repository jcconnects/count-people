#!/usr/bin/env python3
"""Check Qwen3-VL-4B on this GPU before any real run, with synthetic images only.

1. Coordinates: draws red discs at known spots on a tile-sized image and asks the model to point at
   them. The answers must land on the discs once read on the COORDINATE_SCALE grid of qwen.py.
2. Cost: seconds and peak VRAM per grounding tile and per yes/no crop.

Usage:
    .venv/Scripts/python -X utf8 occupancy/multimodal/bench.py
"""
import random
import sys
import time
from pathlib import Path

import torch
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from qwen import COORDINATE_SCALE, Qwen, parse_points  # noqa: E402

TILE_SIZE = (730, 620)   # the grounding tiles of ground.py
DISCS = 6
RADIUS = 18


def synthetic_tile(seed):
    random.seed(seed)
    image = Image.new("RGB", TILE_SIZE, (128, 128, 120))
    draw = ImageDraw.Draw(image)
    for y in range(0, TILE_SIZE[1], 60):
        draw.line([(0, y), (TILE_SIZE[0], y)], fill=(100, 100, 96), width=2)
    centres = []
    while len(centres) < DISCS:
        c = (random.randint(40, TILE_SIZE[0] - 40), random.randint(40, TILE_SIZE[1] - 40))
        if all(abs(c[0] - o[0]) + abs(c[1] - o[1]) > 4 * RADIUS for o in centres):
            centres.append(c)
            draw.ellipse([c[0] - RADIUS, c[1] - RADIUS, c[0] + RADIUS, c[1] + RADIUS], fill=(220, 30, 30))
    return image, centres


def main():
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    qwen = Qwen()
    print(f"model loaded in {time.perf_counter() - started:.0f} s, "
          f"{torch.cuda.max_memory_allocated() / 2**20:.0f} MB VRAM")

    prompt = 'Point to the center of every red circle. Answer only with JSON: [{"point_2d": [x, y], "label": "circle"}].'
    errors, timings = [], []
    for seed in range(3):
        image, centres = synthetic_tile(seed)
        started = time.perf_counter()
        answer = qwen.ask(image, prompt)
        timings.append(time.perf_counter() - started)
        points = [(x / COORDINATE_SCALE * TILE_SIZE[0], y / COORDINATE_SCALE * TILE_SIZE[1])
                  for x, y in parse_points(answer)]
        for c in centres:
            errors.append(min((((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2) ** 0.5 for p in points), default=None))
        print(f"tile {seed}: {len(points)} points for {DISCS} discs, {timings[-1]:.1f} s")
    found = [e for e in errors if e is not None]
    hit = sum(e <= RADIUS for e in found)
    print(f"coordinates: {hit}/{len(errors)} discs hit (median error "
          f"{sorted(found)[len(found) // 2]:.0f} px)" if found else "coordinates: no points parsed")
    if found and hit < len(errors) / 2:
        print("  -> most points miss: COORDINATE_SCALE in qwen.py is probably wrong for this model.")

    tile, centres = synthetic_tile(9)
    x, y = centres[0]
    crop = tile.crop((x - 80, y - 100, x + 80, y + 100))  # one disc in the middle
    started = time.perf_counter()
    p = qwen.probability_yes(crop, "Is there a red circle in this picture? Answer yes or no.")
    print(f"yes/no crop: P(yes) = {p:.2f}, {time.perf_counter() - started:.2f} s")
    print(f"peak VRAM: {torch.cuda.max_memory_allocated() / 2**20:.0f} MB")


if __name__ == "__main__":
    main()
