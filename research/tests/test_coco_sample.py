import numpy as np
import pytest

from coco.joints import coco_ids, joint_rows
from coco.sample import size_matched


def test_size_matched_picks_closest_unused_and_repeats():
    lying = [100, 400]
    upright = [90, 110, 105, 400, 390, 800, 50, 420]
    partners = size_matched(lying, upright, per=3, seed=0)
    assert sorted(partners[0]) == [0, 1, 2]
    assert sorted(partners[1]) == [3, 4, 7]
    assert partners == size_matched(lying, upright, per=3, seed=0)


def test_size_matched_never_reuses_and_fails_when_short():
    partners = size_matched([100, 100], [100, 101, 99, 102], per=2, seed=3)
    assert sorted(partners[0] + partners[1]) == [0, 1, 2, 3]
    with pytest.raises(ValueError):
        size_matched([100, 100], [100, 101, 99], per=2)


def test_coco_ids_follow_triplets():
    assert coco_ids("left_elbow") == [5, 7, 9]
    assert coco_ids("right_knee") == [12, 14, 16]


def test_joint_rows_error_and_visibility_rule():
    keypoints = np.zeros((17, 3))
    # Right angle at the left elbow: shoulder above, wrist to the side.
    keypoints[5] = (100, 100, 2)
    keypoints[7] = (100, 200, 2)
    keypoints[9] = (200, 200, 2)
    landmarks = np.zeros((33, 5))
    landmarks[:, :2] = 300
    landmarks[:, 3] = 0.9
    landmarks[11, :2] = (100, 100)
    landmarks[13, :2] = (100, 200)
    landmarks[15, :2] = (200, 100)  # 45 degrees instead of 90
    rows = joint_rows(keypoints, landmarks, 640, 480)
    assert [row["joint"] for row in rows] == ["left_elbow"]
    assert rows[0]["error"] == pytest.approx(45)
    assert rows[0]["visibility"] == pytest.approx(0.9)
    assert rows[0]["is_left_elbow"] == 1.0 and rows[0]["is_right_knee"] == 0.0
    keypoints[9, 2] = 1  # labelled but hidden: the joint is left out
    assert joint_rows(keypoints, landmarks, 640, 480) == []
