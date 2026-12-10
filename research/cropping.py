"""One fixed crop box per video, taken from the ground-truth joints.

Only rep frames go in. Outside the reps people walk in and hold their arms out
to calibrate the motion capture, which makes the box wide enough to let other
people back in.
"""

import numpy as np

PADDING = 0.20
CROP_RULE = "rep frames, 20% padding"  # saved with the keypoints; change it to redo them


def crop_box(joints, width, height, padding=PADDING):
    """Box around the joints in all of these frames, padded and kept inside the image.

    joints has shape (frames, joints, 2) in pixels. The padding is added to each
    side as a share of the box's own width or height. Returns whole-pixel
    (left, top, right, bottom), where right and bottom are exclusive.
    """
    points = joints.reshape(-1, 2)
    low, high = points.min(axis=0), points.max(axis=0)
    margin = padding * (high - low)
    left, top = np.floor(low - margin).astype(int)
    right, bottom = np.ceil(high + margin).astype(int)
    box = (max(left, 0), max(top, 0), min(right, width), min(bottom, height))
    if box[0] >= box[2] or box[1] >= box[3]:
        raise ValueError("The joints are all outside the image.")
    return tuple(int(value) for value in box)


def to_full_frame(x, y, box):
    """Turn MediaPipe's 0-1 position inside the crop into full-video pixels."""
    left, top, right, bottom = box
    return left + x * (right - left), top + y * (bottom - top)
