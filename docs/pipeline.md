# Pipeline

![Pipeline sketch](pipeline.png)

Every stage works on the same twelve views, the camera presets `COUNT_A` to `COUNT_L`. Recalling a preset returns the camera to the same framing every time, so a chair sits at the same pixels in every capture of its view. That is what lets the chairs be mapped once per view and reused for every meeting.

## 1. Capture images (*pegar imagens*): done

`capture_presets.py` recalls each `COUNT_` preset (twice, for focus), waits until the image holds steady and saves it.

- Output: `snapshots/<timestamp>/COUNT_X.jpg` (1920×1080) and a `manifest.json` with preset IDs, capture times and whether each frame settled.
- The next stages need two kinds of capture:
  - **Empty reference**: the auditorium with nobody in it and the lights as they are during meetings. Not taken yet; the latest run (2026-10-01) still shows a few people in `COUNT_D`, `COUNT_E` and `COUNT_L`.
  - **During meetings**: the material to count.

## 2. Chair map (*processar imagens e delimitar cada cadeira*): not started

Goal: for each view, the region of every chair on the empty reference, each with a stable ID.

- With twelve fixed views, annotating by hand once (CVAT, Label Studio, LabelMe, …) is a realistic option. Automatic detection plus manual correction is the other: the chairs have blue upholstery on a light floor, which suits color segmentation, and general-purpose object detectors have a "chair" class.
- The views overlap, so the same chair shows up in more than one image. Each physical chair must be counted in exactly one view; decide which view owns it.
- Check coverage: every seat in the room should belong to some view. The first survey found the camera can't pan far enough to see the far-right seats head-on.
- A proposal for the output, one file per view:

  ```json
  {"preset": "COUNT_A", "reference": "COUNT_A.jpg", "chairs": [{"id": "A-01", "polygon": [[812, 604], [890, 598], [902, 701], [818, 709]]}]}
  ```

## 3. Occupancy (*comparar imagem do auditório vazio com ele cheio*): not started

Goal: decide for each chair region whether someone is sitting in it, then add up across views. The sketch plans two tracks, to be compared.

**Traditional methods (*usando métodos tradicionais*).** Compare each chair region with the same region of the empty reference (pixel difference, SSIM, color histograms) and apply a threshold. Expect to need lighting normalization, and alignment if the framings drift slightly between recalls.

**AI (*usando IA*).** Detect people (for example with a YOLO-family model) and match them to chair regions by overlap, or classify each chair crop as occupied or empty.

Things already seen in real captures that both tracks have to handle:

- Bags, jackets and laptops left on seats: the region changed, but nobody is sitting there.
- People standing or walking in the aisles, and staff at the back desk: present, but not seated.
- Lighting changes with the time of day; evening captures come out darker and bluer.
- In the wide views (`COUNT_A`, `COUNT_I` to `COUNT_L`), people in front can hide the rows behind them.

**Evaluation.** Count the seated people by hand in a few meeting captures and compare each track against those counts, per view and in total.

## Open questions

- Who keeps the meeting captures, where, and for how long (see Data and privacy in the README).
- When captures run during a meeting, and how often.
