"""2D joint angles and the error between two sets of them."""

import numpy as np

UNDEFINED_SHARE = 0.5


def angle(a, b, c):
    """Angle at b, in degrees from 0 to 180. Points have shape (..., 2)."""
    first, second = a - b, c - b
    cross = first[..., 0] * second[..., 1] - first[..., 1] * second[..., 0]
    dot = (first * second).sum(axis=-1)
    return np.degrees(np.abs(np.arctan2(cross, dot)))


def segment_lengths(a, b, c):
    """Lengths of b to a and b to c."""
    return np.linalg.norm(a - b, axis=-1), np.linalg.norm(c - b, axis=-1)


def undefined(first, second, inside):
    """True where either segment is under half its median over the rep frames.

    Then the limb points toward the camera and the 2D angle means little.
    """
    short = np.zeros(len(first), bool)
    for length in (first, second):
        short |= length < UNDEFINED_SHARE * np.median(length[inside])
    return short


def bias(difference, usable):
    """Median signed difference over the usable frames (NaN if there are none)."""
    values = difference[usable]
    return float(np.median(values)) if len(values) else float("nan")
