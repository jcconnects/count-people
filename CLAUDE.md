# count-people

Counts how many people are seated in an auditorium during meetings, from snapshots taken by the room's PTZ camera. Overview and status: `README.md`. Stage details: `docs/pipeline.md`. Camera reference: `docs/camera.md`.

## Pipeline

1. Capture: `capture_presets.py`. Done.
2. Chair map: a region per chair on an empty-room image of each view. Not started.
3. Occupancy: per chair region, empty reference vs meeting frame, with a traditional-CV track and an AI track. Not started.

All stages share the same 12 views, the camera presets `COUNT_A` to `COUNT_L`. A preset returns to the same framing every time, which is what lets a chair map be drawn once per view.

## The camera is shared

- The auditorium films its events with it. Before anything that moves it (`capture_presets.py`, `ReqPresetCtrl` `Call`, `ReqPtzCtrl`), fetch a snapshot and look at it; if an event seems to be on, stop and ask.
- Never `Set` or `Del` presets other than `COUNT_<letter>`. IDs 0 to 15 belong to the auditorium.
- Stick to reads, preset recalls and PTZ moves. Commands marked ⚠ in `docs/command-reference.md` (reboot, factory reset, firmware, network, users) need the user's explicit go-ahead.
- It is only reachable on the auditorium network (`192.168.50.205`). If it doesn't answer, say so instead of probing other ports or hammering it.

## Camera facts that bite

- Find presets by exact name, `^COUNT_[A-Z]$`, through `ReqGetPreset`; never hardcode IDs (today they are 34 and 37 to 47).
- Recall a preset twice, waiting for a steady image after each recall, or the frame can stay out of focus. Steady means the snapshot's JPEG size stays within ~2% over three polls; settling takes 3 to over 5 s, so don't use fixed sleeps.
- Images: `GET http://192.168.50.205:2000/snapshot/PROFILE_000`, no auth. RTSP connections get reset; don't use them.
- Control: `POST /cmdparse` with base64 credentials in every request. `nResult` 0 is success, -55 is success plus a default-password nag, -56 is bad credentials.
- Bursts of requests stall the camera for ~30 s. Space control requests and retry with backoff (`with_retries` in `capture_presets.py`).
- All 69 commands: `docs/command-reference.md`. When it lists a `wCmdId` for a command, send it; without it the camera answers `200` with an empty body.

## Commands

```bash
python3 capture_presets.py [COUNT_A ...] [--recalls N] [--min-wait S] [--max-wait S] [--return-to PRESET]
```

## Conventions

- `capture_presets.py` is stdlib-only so it runs on any machine on the auditorium network. Keep it that way.
- Credentials come from `CAMERA_USER` and `CAMERA_PASSWORD` (default `admin` / `admin`). Don't hardcode others.
- When a change affects what the docs describe (presets, stage status, camera behavior), update `README.md` and `docs/` in the same change.

## Data

Meeting snapshots show identifiable people, which is personal data under the LGPD. Never commit images that show people; `snapshots/` is git-ignored.
