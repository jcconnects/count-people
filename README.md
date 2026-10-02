# count-people

Count how many people are seated in the auditorium during a meeting, using snapshots from the room's PTZ camera.

![Pipeline sketch](docs/pipeline.png)

## Pipeline

The sketch above is the plan (labels in Portuguese). Every stage works on the same twelve fixed camera views: the presets `COUNT_A` to `COUNT_L`.

| Stage | What it does | Status |
|---|---|---|
| 1. Capture images (*pegar imagens*) | Moves the camera through each `COUNT_` preset and saves a snapshot of each | Done: `capture_presets.py` |
| 2. Chair map (*processar imagens e delimitar cada cadeira*) | Marks the region of every chair on an empty-room image of each view | Not started |
| 3. Occupancy (*comparar imagem do auditório vazio com ele cheio*) | Compares each chair region between the empty room and the room during a meeting, with traditional methods and with AI | Not started |

Inputs, outputs, candidate approaches and the pitfalls already seen in real captures: [docs/pipeline.md](docs/pipeline.md).

## Quick start

Capturing needs Python 3 (no packages) and a machine on the auditorium network. Stages 2 and 3 only need the captured images.

```bash
python3 capture_presets.py                          # all COUNT_ presets -> snapshots/<timestamp>/
python3 capture_presets.py COUNT_A COUNT_F          # only these
python3 capture_presets.py --return-to Palcogeral   # park the camera on the stage view when done
```

A run takes about 90 seconds and writes `COUNT_X.jpg` for every preset, plus a `manifest.json`.

## Before you move the camera

The camera isn't ours alone: the auditorium uses it to film events, and a capture run swings it through twelve positions.

- Check it's free first: open `http://192.168.50.205:2000/snapshot/PROFILE_000` and make sure no event is going on.
- Put it back afterwards with `--return-to <preset>`.
- Don't change or delete the auditorium's own presets (`Palcogeral`, `TRIBUNA`, `MESA`, …). Only the `COUNT_` presets belong to this project.

Camera details: [docs/camera.md](docs/camera.md).

## Data and privacy

Snapshots taken during meetings show identifiable people, which makes them personal data under the LGPD.

- `snapshots/` is git-ignored. Share captures through the team's private storage, not the repository.
- The end product is a count per meeting; don't keep meeting images longer than the analysis needs.

## Repository

| Path | |
|---|---|
| `capture_presets.py` | Stage 1: one snapshot per `COUNT_` preset |
| `docs/camera.md` | The camera: endpoints, presets, quirks |
| `docs/command-reference.md` | Every command the camera accepts, with its parameters |
| `docs/pipeline.md` | The stages in detail |
| `docs/pipeline.excalidraw` | Source of the sketch. Open it at excalidraw.com to edit, then re-export `pipeline.png` |
| `snapshots/` | Capture output (git-ignored) |
| `CLAUDE.md` | Project context for Claude Code |
