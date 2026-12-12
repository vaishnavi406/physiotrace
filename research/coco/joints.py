"""Joint angles, angle error and per-frame features for one COCO person (Phase 5).

Same 8 joints and triplets as REHAB24-6 (mapping.py). A joint counts only when
all three of its COCO keypoints have v = 2 (labelled and visible).
"""

import numpy as np

from angles import angle
from features import JOINT_COLUMNS, rep_features
from mapping import JOINTS, landmark_ids, triplet_points

COCO_IDS = {
    "left_shoulder": 5, "right_shoulder": 6, "left_elbow": 7, "right_elbow": 8,
    "left_wrist": 9, "right_wrist": 10, "left_hip": 11, "right_hip": 12,
    "left_knee": 13, "right_knee": 14, "left_ankle": 15, "right_ankle": 16,
}
# Phase 4 features that need only the frame itself: no rep medians, no neighbours.
PER_FRAME = ["visibility", "asymmetry", "border"] + JOINT_COLUMNS


def coco_ids(joint):
    return [COCO_IDS[point] for point in triplet_points(joint)]


def joint_rows(keypoints, landmarks, width, height):
    """One dict per joint with all three COCO keypoints visible.

    keypoints: (17, 3) COCO x, y, v. landmarks: (33, 5) MediaPipe output in
    image pixels. Error is the plain absolute angle difference in degrees.
    """
    keypoints = np.asarray(keypoints, float).reshape(17, 3)
    features = rep_features(np.asarray(landmarks, float)[None], width, height, fps=10)
    rows = []
    for joint in JOINTS:
        ids = coco_ids(joint)
        if not np.all(keypoints[ids, 2] == 2):
            continue
        truth = float(angle(*(keypoints[i, :2][None] for i in ids))[0])
        found = float(angle(*(landmarks[i, :2][None] for i in landmark_ids(joint)))[0])
        row = {"joint": joint, "truth": truth, "mediapipe": found, "error": abs(found - truth)}
        row.update({name: float(features[joint][name][0]) for name in ("visibility", "asymmetry", "border")})
        row.update({column: float(column == f"is_{joint}") for column in JOINT_COLUMNS})
        rows.append(row)
    return rows
