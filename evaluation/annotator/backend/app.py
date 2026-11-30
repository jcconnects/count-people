#!/usr/bin/env python3
"""Local web app to label the gold standard: one head point per person in every view that shows them.

Serves only on 127.0.0.1: meeting images never leave this machine (LGPD). Each annotator runs it on
their own computer, with the images copied from the team's private storage, and commits only the
label files (coordinates, no images) in evaluation/groundtruth/<run>/<annotator>.json.

Usage:
    pip install -r evaluation/annotator/backend/requirements.txt
    (cd evaluation/annotator/frontend && npm install && npm run build)   # once, or after a UI change
    python evaluation/annotator/backend/app.py                           # http://127.0.0.1:8790
    python evaluation/annotator/backend/app.py --images snapshots --port 8791 --no-browser
"""
import argparse
import json
import os
import re
import threading
import webbrowser
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator, model_validator

REPO_ROOT = Path(__file__).resolve().parents[3]
CALIBRATION_FILE = REPO_ROOT / "occupancy" / "yolo" / "calibration.json"
GROUNDTRUTH_ROOT = REPO_ROOT / "evaluation" / "groundtruth"
FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"
IMAGE_ROOT_CANDIDATES = [REPO_ROOT / "docs" / "imgs", REPO_ROOT / "snapshots"]  # first one that exists

LOCALHOST = "127.0.0.1"  # never 0.0.0.0: the images show identifiable people
DEFAULT_PORT = 8790
FORMAT_VERSION = 1
IMAGE_TYPES = {".jpg": "image/jpeg", ".png": "image/png"}  # .png: e.g. anonymized copies for screenshots

RUN_NAME = re.compile(r"^\d{8}_\d{6}$")        # e.g. 20261022_194351; also blocks ../ in URLs
VIEW_NAME = re.compile(r"^COUNT_[A-Z]$")
ANNOTATOR_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")


# ---------- homographies ----------

def matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def inverse(m):
    """Inverse of a 3x3 matrix by cofactors (no numpy: the app installs with two packages)."""
    (a, b, c), (d, e, f), (g, h, i) = m
    cofactors = [[e * i - f * h, c * h - b * i, b * f - c * e],
                 [f * g - d * i, a * i - c * g, c * d - a * f],
                 [d * h - e * g, b * g - a * h, a * e - b * d]]
    determinant = a * cofactors[0][0] + b * cofactors[1][0] + c * cofactors[2][0]
    return [[value / determinant for value in row] for row in cofactors]


def all_homographies(calibration):
    """Matrix from every view to every other, chaining calibrated pairs (same rule as count_room.py)."""
    neighbours = {view: {} for view in calibration["views"]}
    for pair in calibration["pairs"]:
        neighbours[pair["a"]][pair["b"]] = pair["homography"]
        neighbours[pair["b"]][pair["a"]] = inverse(pair["homography"])
    matrices = {}
    for start in calibration["views"]:
        reached = {start: [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for following, step in neighbours[current].items():
                if following not in reached:
                    reached[following] = matmul(step, reached[current])
                    queue.append(following)
        for target, matrix in reached.items():
            if target != start:
                matrices[f"{start}>{target}"] = matrix
    return matrices


# ---------- label file ----------

class Point(BaseModel):
    x: float = Field(ge=0)
    y: float = Field(ge=0)


class Person(BaseModel):
    id: int = Field(ge=1)
    standing: bool = False
    uncertain: bool = False
    points: dict[str, Point]

    @field_validator("points")
    @classmethod
    def known_views(cls, points):
        if not points:
            raise ValueError("a person needs at least one point")
        bad = [view for view in points if not VIEW_NAME.match(view)]
        if bad:
            raise ValueError(f"unknown views: {bad}")
        return points


class Annotation(BaseModel):
    format: Literal[1] = FORMAT_VERSION
    run: str
    annotator: str
    image_size: tuple[int, int]
    views_done: list[str] = []
    people: list[Person] = []
    updated_at: str | None = None

    @model_validator(mode="after")
    def consistent(self):
        ids = [person.id for person in self.people]
        if len(ids) != len(set(ids)):
            raise ValueError("person ids must be unique")
        width, height = self.image_size
        for person in self.people:
            for point in person.points.values():
                if point.x > width or point.y > height:
                    raise ValueError(f"point of person {person.id} is outside the image")
        return self


# ---------- app ----------

def create_app(images_root: Path, groundtruth_root: Path) -> FastAPI:
    calibration = json.loads(CALIBRATION_FILE.read_text(encoding="utf-8"))
    views = calibration["views"]
    config = {
        "views": views,
        "image_size": calibration["image_size"],
        "zoom": calibration["zoom"],
        "homographies": all_homographies(calibration),
        "images_root": str(images_root),
    }
    app = FastAPI(title="Rotulador de pessoas", docs_url=None, redoc_url=None)

    def checked_run(run):
        if not RUN_NAME.match(run) or not (images_root / run).is_dir():
            raise HTTPException(404, f"Ciclo {run} não encontrado em {images_root}")
        return run

    def checked_annotator(annotator):
        if not ANNOTATOR_NAME.match(annotator):
            raise HTTPException(400, "Nome de anotador: letras minúsculas, números, - ou _ (até 32)")
        return annotator

    def image_file(run_dir, view):
        """The view's image, .jpg first; None when there is none."""
        return next((run_dir / f"{view}{suffix}" for suffix in IMAGE_TYPES
                     if (run_dir / f"{view}{suffix}").is_file()), None)

    def label_file(run, annotator):
        return groundtruth_root / run / f"{annotator}.json"

    @app.get("/api/config")
    def get_config():
        return config

    @app.get("/api/runs")
    def list_runs():
        runs = []
        for run_dir in sorted(p for p in images_root.iterdir() if p.is_dir() and RUN_NAME.match(p.name)):
            present = [view for view in views if image_file(run_dir, view)]
            labels = []
            for path in sorted((groundtruth_root / run_dir.name).glob("*.json")):
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                labels.append({"annotator": path.stem, "people": len(data.get("people", [])),
                               "views_done": len(data.get("views_done", [])),
                               "updated_at": data.get("updated_at")})
            runs.append({"run": run_dir.name, "views": present, "complete": len(present) == len(views),
                         "labels": labels})
        return runs

    @app.get("/api/runs/{run}/labels/{annotator}")
    def get_labels(run: str, annotator: str):
        path = label_file(checked_run(run), checked_annotator(annotator))
        if not path.is_file():
            return Annotation(run=run, annotator=annotator, image_size=tuple(calibration["image_size"]))
        return Annotation.model_validate_json(path.read_text(encoding="utf-8"))

    @app.put("/api/runs/{run}/labels/{annotator}")
    def put_labels(run: str, annotator: str, annotation: Annotation):
        path = label_file(checked_run(run), checked_annotator(annotator))
        if annotation.run != run or annotation.annotator != annotator:
            raise HTTPException(400, "run e annotator do corpo não batem com a URL")
        unknown = [v for v in annotation.views_done if v not in views] + \
                  [v for p in annotation.people for v in p.points if v not in views]
        if unknown:
            raise HTTPException(400, f"Vistas desconhecidas: {sorted(set(unknown))}")
        annotation.updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        annotation.people.sort(key=lambda person: person.id)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(annotation.model_dump_json(indent=1) + "\n", encoding="utf-8")
        os.replace(temporary, path)  # atomic: a crash mid-write never leaves half a file
        return {"updated_at": annotation.updated_at}

    @app.get("/images/{run}/{view}.jpg")
    def get_image(run: str, view: str):
        if not VIEW_NAME.match(view):
            raise HTTPException(404)
        run_dir = images_root / checked_run(run)
        path = image_file(run_dir, view)
        if path is None:
            raise HTTPException(404, f"{view}.jpg nem {view}.png está em {run_dir}")
        return FileResponse(path, media_type=IMAGE_TYPES[path.suffix], headers={"Cache-Control": "no-store"})

    if FRONTEND_DIST.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
    return app


def default_images_root():
    return next((path for path in IMAGE_ROOT_CANDIDATES if path.is_dir()), IMAGE_ROOT_CANDIDATES[0])


def main():
    parser = argparse.ArgumentParser(description="Rotulador local do gabarito (pessoas por vista).")
    parser.add_argument("--images", type=Path, default=None,
                        help="pasta com as execuções <run>/COUNT_X.jpg ou .png (padrão: docs/imgs ou snapshots)")
    parser.add_argument("--labels", type=Path, default=GROUNDTRUTH_ROOT, help="onde gravar os rótulos")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true", help="não abrir o navegador")
    args = parser.parse_args()

    images_root = (args.images or default_images_root()).resolve()
    if not images_root.is_dir():
        raise SystemExit(f"Pasta de imagens não encontrada: {images_root}. Passe --images.")
    if not FRONTEND_DIST.is_dir():
        print(f"Aviso: {FRONTEND_DIST} não existe. Rode 'npm install && npm run build' em frontend/,"
              " ou use 'npm run dev' para desenvolver.", flush=True)

    url = f"http://{LOCALHOST}:{args.port}"
    print(f"Imagens: {images_root}\nRótulos: {args.labels.resolve()}\nRotulador em {url} (só esta máquina).",
          flush=True)
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, [url]).start()
    uvicorn.run(create_app(images_root, args.labels.resolve()), host=LOCALHOST, port=args.port,
                log_level="warning")


if __name__ == "__main__":
    main()
