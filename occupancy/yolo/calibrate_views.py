#!/usr/bin/env python3
"""Find how the 12 camera views overlap, once, so a person seen in several views is counted once.

The PTZ camera only rotates and zooms around its own centre, so any two views are related by a
homography (a 3x3 matrix that maps a pixel of one view to the same spot in the other), whatever
the depth. Presets always return to the same framing, so these matrices are computed once and
reused for every meeting.

Usage:
    python -X utf8 occupancy/yolo/calibrate_views.py            # uses every complete run in snapshots/
Output: occupancy/yolo/calibration.json (matrices only, no image content)
"""
import itertools
import json
import sys
from pathlib import Path

import cv2
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
IMAGES_ROOT = REPO_ROOT / "snapshots"  # where capture_presets.py writes
CALIBRATION_FILE = Path(__file__).resolve().parent / "calibration.json"
VIEWS = [f"COUNT_{letter}" for letter in "ABCDEFGHIJKL"]

SIFT_FEATURES_PER_IMAGE = 8000
MATCH_RATIO = 0.75            # Lowe's ratio test: keep a match only if clearly better than the runner-up
RANSAC_THRESHOLD_PX = 4.0     # a match farther than this from the fitted homography is an outlier
MIN_INLIERS = 60              # pooled over all runs; fewer means the views barely overlap or matched chairs by mistake
MAX_MEDIAN_ERROR_PX = 3.0     # median reprojection error of the inliers; above it the fit is not trustworthy


def complete_runs():
    """Run folders that have all 12 views (people move between runs; the room does not)."""
    return [run for run in sorted(IMAGES_ROOT.glob("*"))
            if all((run / f"{view}.jpg").exists() for view in VIEWS)]


def extract_features(runs):
    """SIFT keypoints and descriptors for every view of every run."""
    sift = cv2.SIFT_create(nfeatures=SIFT_FEATURES_PER_IMAGE)
    features = {}
    for run in runs:
        for view in VIEWS:
            gray = cv2.imread(str(run / f"{view}.jpg"), cv2.IMREAD_GRAYSCALE)
            features[run.name, view] = sift.detectAndCompute(gray, None)
    return features


def pooled_matches(features, runs, view_a, view_b):
    """Matching points between two views, gathered from every run.

    The walls, stage and seats match in every run; a person who moved matches in one run at most.
    Pooling makes the static room outvote everything that changes.
    """
    matcher = cv2.BFMatcher()
    points_a, points_b = [], []
    for run in runs:
        keypoints_a, descriptors_a = features[run.name, view_a]
        keypoints_b, descriptors_b = features[run.name, view_b]
        if descriptors_a is None or descriptors_b is None:
            continue
        for best, second in matcher.knnMatch(descriptors_a, descriptors_b, k=2):
            if best.distance < MATCH_RATIO * second.distance:
                points_a.append(keypoints_a[best.queryIdx].pt)
                points_b.append(keypoints_b[best.trainIdx].pt)
    return np.float32(points_a), np.float32(points_b)


def fit_homography(points_a, points_b):
    """Robust homography from view a to view b, with its inlier count and median error in px."""
    if len(points_a) < MIN_INLIERS:
        return None, 0, float("inf")
    homography, mask = cv2.findHomography(points_a, points_b, cv2.USAC_MAGSAC, RANSAC_THRESHOLD_PX)
    if homography is None:
        return None, 0, float("inf")
    inliers = mask.ravel().astype(bool)
    projected = cv2.perspectiveTransform(points_a[inliers].reshape(-1, 1, 2), homography).reshape(-1, 2)
    errors = np.linalg.norm(projected - points_b[inliers], axis=1)
    return homography, int(inliers.sum()), float(np.median(errors))


def zoom_ratio(homography, points_a):
    """How much bigger things look in view b than in view a, measured where the two overlap.

    Example: 2.0 means a person 40 px tall in view a is 80 px tall in view b.
    """
    centre = points_a.mean(axis=0)
    square = np.float32([centre, centre + [10, 0], centre + [0, 10]]).reshape(-1, 1, 2)
    mapped = cv2.perspectiveTransform(square, homography).reshape(-1, 2)
    edge_x, edge_y = mapped[1] - mapped[0], mapped[2] - mapped[0]
    area = abs(edge_x[0] * edge_y[1] - edge_x[1] * edge_y[0])  # parallelogram area
    return float(np.sqrt(area / 100.0))


def zoom_levels(pairs):
    """One zoom level per view from all pairwise ratios (least squares on log scale, COUNT_A = 1)."""
    index = {view: i for i, view in enumerate(VIEWS)}
    rows, targets = [], []
    for pair in pairs:
        row = np.zeros(len(VIEWS))
        row[index[pair["b"]]], row[index[pair["a"]]] = 1, -1
        rows.append(row)
        targets.append(np.log(pair["zoom_ratio"]))
    anchor = np.zeros(len(VIEWS))
    anchor[index["COUNT_A"]] = 1
    rows.append(anchor)
    targets.append(0.0)
    log_levels, *_ = np.linalg.lstsq(np.array(rows), np.array(targets), rcond=None)
    return {view: round(float(np.exp(log_levels[index[view]])), 3) for view in VIEWS}


def connected_groups(pairs):
    """Views that can reach each other through calibrated pairs; more than one group = an island."""
    groups = [{view} for view in VIEWS]
    for pair in pairs:
        group_a = next(g for g in groups if pair["a"] in g)
        group_b = next(g for g in groups if pair["b"] in g)
        if group_a is not group_b:
            group_a |= group_b
            groups.remove(group_b)
    return [sorted(group) for group in groups]


def main():
    runs = complete_runs()
    if not runs:
        sys.exit(f"No complete run (all 12 views) in {IMAGES_ROOT}.")
    print(f"Calibrating from {len(runs)} runs: {', '.join(run.name for run in runs)}")
    features = extract_features(runs)

    pairs = []
    for view_a, view_b in itertools.combinations(VIEWS, 2):
        points_a, points_b = pooled_matches(features, runs, view_a, view_b)
        homography, inliers, median_error = fit_homography(points_a, points_b)
        accepted = homography is not None and inliers >= MIN_INLIERS and median_error <= MAX_MEDIAN_ERROR_PX
        if inliers >= MIN_INLIERS:
            verdict = "ok" if accepted else "rejected (error too high)"
            print(f"  {view_a}-{view_b}: {inliers:5d} inliers, median error {median_error:4.2f} px  {verdict}")
        if accepted:
            pairs.append({"a": view_a, "b": view_b, "inliers": inliers,
                          "median_error_px": round(median_error, 2),
                          "zoom_ratio": round(zoom_ratio(homography, points_a), 3),
                          "homography": homography.tolist()})

    groups = connected_groups(pairs)
    zooms = zoom_levels(pairs)
    print(f"\nZoom level per view (COUNT_A = 1): {zooms}")
    print(f"Connected groups: {groups}")
    if len(groups) > 1:
        print("WARNING: some views are not linked to the rest; people in their overlaps may be counted twice.")

    CALIBRATION_FILE.write_text(json.dumps(
        {"views": VIEWS, "image_size": [1920, 1080], "zoom": zooms, "groups": groups, "pairs": pairs},
        indent=2))
    print(f"Saved {len(pairs)} calibrated pairs to {CALIBRATION_FILE}")


if __name__ == "__main__":
    main()
