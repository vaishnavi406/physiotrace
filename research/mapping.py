"""Which MediaPipe landmark matches which REHAB24-6 joint. See MAPPING.md."""

# Point: (MediaPipe landmark, REHAB24-6 joint). REHAB24-6 names are bones, so
# the shoulder joint is "LeftArm" (7), not "LeftShoulder" (6, the collarbone).
POINTS = {
    "left_shoulder": (11, 7),
    "left_elbow": (13, 8),
    "left_wrist": (15, 9),
    "left_hip": (23, 16),
    "left_knee": (25, 17),
    "left_ankle": (27, 18),
    "right_shoulder": (12, 12),
    "right_elbow": (14, 13),
    "right_wrist": (16, 14),
    "right_hip": (24, 21),
    "right_knee": (26, 22),
    "right_ankle": (28, 23),
}

# Angle at the middle point of each triplet.
TRIPLETS = {
    "elbow": ("shoulder", "elbow", "wrist"),
    "shoulder": ("hip", "shoulder", "elbow"),
    "hip": ("shoulder", "hip", "knee"),
    "knee": ("hip", "knee", "ankle"),
}

SIDES = ("left", "right")
JOINTS = [f"{side}_{name}" for side in SIDES for name in TRIPLETS]


def triplet_points(joint):
    """The three points of a joint's angle, such as left_elbow -> left_shoulder..."""
    side, name = joint.split("_")
    return [f"{side}_{point}" for point in TRIPLETS[name]]


def landmark_ids(joint):
    return [POINTS[point][0] for point in triplet_points(joint)]


def truth_ids(joint):
    return [POINTS[point][1] for point in triplet_points(joint)]
