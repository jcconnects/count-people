# The camera

A PTZ camera mounted at the stage end of the auditorium, facing the seating.

| | |
|---|---|
| Address | `192.168.50.205`, reachable only on the auditorium network |
| Model | Generic "IPC" PTZ, firmware 2.00 (2023-04-19) |
| Video | H.264, 1920×1080 main stream, 640-wide sub stream |
| Pan range | About 150°, not a full turn: the left limit faces the stage, the right limit the back of the seating |
| Ports | 80 web UI and control API · 554 RTSP · 2000 ONVIF and snapshots |

## Taking a picture

```bash
curl -o frame.jpg http://192.168.50.205:2000/snapshot/PROFILE_000   # 1920×1080, no login needed
```

`PROFILE_001` returns the 640-wide sub stream. Prefer this to RTSP, whose connections were reset in testing.

The snapshot URL comes from the camera's ONVIF service on port 2000 (device, media, PTZ and imaging), which standard ONVIF clients can use with the same credentials.

## Sending commands

Every command is a POST to one endpoint. The credentials go base64-encoded in every request; there is no session.

```bash
curl -s -X POST http://192.168.50.205/cmdparse \
  --data 'ReqUserName=YWRtaW4=&ReqUserPwd=YWRtaW4=&CmdData={"Cmd":"ReqPresetCtrl","Content":{"PresetCmd":"Call","PresetID":34,"PresetName":""}}'
```

The reply echoes the command with an `Asw` prefix, for example `{"Cmd":"AswPresetCtrl","Content":{"nResult":0}}`.

| `nResult` | Meaning |
|---|---|
| `0` | Success |
| `-55` | Login accepted, but the camera asks for the default password to be changed |
| `-56` | Wrong username or password |

The commands this project uses:

| Command | `Content` | Does |
|---|---|---|
| `ReqGetPreset` | `{}` | Lists the presets (`PresetID`, `PresetName`) |
| `ReqPresetCtrl` | `PresetCmd` (`Call`, `Set` or `Del`), `PresetID`, `PresetName` | Recalls, saves or deletes a preset |
| `ReqPtzCtrl` | `PtzCmd`, `ParamH`, `ParamV` (speeds) | Starts a move (`Left`, `Up`, `ZoomTele`, `FocusNear`, …) that runs until `Stop` |
| `ReqGetRtspUrl` | `{}` | Lists the RTSP stream URLs |

All 69 commands, with their parameters: [command-reference.md](command-reference.md).

## Presets

The project's views are `COUNT_A` to `COUNT_L`. Their IDs have gaps, so look presets up by name with `ReqGetPreset`, never by ID.

| Presets | IDs | View |
|---|---|---|
| `COUNT_A` | 34 | Wide |
| `COUNT_B` to `COUNT_H` | 37 to 43 | Close-ups of smaller blocks of seats |
| `COUNT_I` to `COUNT_L` | 44 to 47 | Wide |

The other presets on the camera, IDs 0 to 15 (`Palcogeral`, `TRIBUNA`, `MESA`, `PORTA1`, …), belong to the auditorium, which uses them to film events. Leave them alone.

## Quirks

- **Recall twice to get focus.** After a single recall the image can stay out of focus indefinitely. Recalling the same preset again, once the camera is in position, makes it refocus. `capture_presets.py` does this by default.
- **Settling takes 3 to over 5 seconds**, so a fixed delay isn't reliable. Watch the snapshot's JPEG size instead: it dips while the camera moves, climbs while it focuses, then holds flat.
- **Bursts of requests stall the camera** for about 30 seconds. Space control requests out and retry with backoff. Polling snapshots twice a second has been fine.
- **An empty `200` reply** means the camera stalled or the command is missing its `wCmdId`. 33 commands need one, at the top level of `CmdData`; the [command reference](command-reference.md) lists them.
- **Position can't be read back.** ONVIF accepts absolute moves but always reports pan and tilt as 0, so presets are the only reliable way back to a framing.

## Security

- The camera still runs the factory credentials (`admin` / `admin`), and snapshots need no login, so anyone on the auditorium network can view it.
- The credentials travel base64-encoded over plain HTTP, which is as good as clear text.
- If the password changes, give it to `capture_presets.py` through `CAMERA_USER` and `CAMERA_PASSWORD`.
