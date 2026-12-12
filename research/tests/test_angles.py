import numpy as np
import pandas as pd
import pytest

from angles import angle, bias, other_subject_bias, segment_lengths, undefined


def point(x, y):
    return np.array([x, y], float)


def test_angles_at_the_middle_point():
    b = point(0, 0)
    assert angle(point(1, 0), b, point(0, 1)) == pytest.approx(90)
    assert angle(point(1, 0), b, point(-1, 0)) == pytest.approx(180)
    assert angle(point(1, 0), b, point(1, 1)) == pytest.approx(45)
    assert angle(point(1, 0), b, point(2, 0)) == pytest.approx(0)


def test_angle_ignores_direction_and_size():
    b = point(5, 5)
    assert angle(point(6, 5), b, point(5, 9)) == angle(point(5, 9), b, point(6, 5))
    assert angle(point(9, 5), b, point(5, 6)) == pytest.approx(90)


def test_angle_works_on_whole_arrays_and_gives_nan_for_missing_points():
    a = np.array([[1, 0], [np.nan, np.nan]], float)
    b = np.zeros((2, 2))
    c = np.array([[0, 1], [0, 1]], float)
    result = angle(a, b, c)
    assert result[0] == pytest.approx(90)
    assert np.isnan(result[1])


def test_segment_lengths():
    first, second = segment_lengths(point(3, 4), point(0, 0), point(0, 2))
    assert (first, second) == (5, 2)


def test_short_segments_make_the_angle_undefined():
    first = np.array([10, 10, 10, 4.9, 5.0, 10])
    second = np.array([8, 8, 8, 8, 8, 3])
    inside = np.ones(6, bool)
    assert undefined(first, second, inside).tolist() == [False] * 3 + [True, False, True]


def test_median_length_comes_from_rep_frames():
    first = np.array([10, 10, 100, 100, 100])
    inside = np.array([True, True, False, False, False])
    assert not undefined(first, first, inside).any()


def test_bias_is_the_median_of_usable_frames():
    difference = np.array([1.0, 2.0, 30.0, -50.0])
    assert bias(difference, np.array([True, True, True, False])) == 2.0
    assert np.isnan(bias(difference, np.zeros(4, bool)))


def test_bias_comes_only_from_other_subjects():
    table = pd.DataFrame({
        "subject": [1, 1, 2, 2, 3, 3],
        "joint": ["left_knee"] * 6,
        "camera": ["c17"] * 6,
        "exercise": [6] * 6,
        "difference": [100.0, 100.0, 2.0, 4.0, 6.0, 8.0],
        "usable": [True] * 6,
    })
    # Subject 1's own 100s never count; subject 2 sees 100, 100, 6, 8.
    assert other_subject_bias(table).tolist() == [5.0, 5.0, 54.0, 54.0, 52.0, 52.0]


def test_bias_skips_unusable_rows_and_keeps_groups_apart():
    table = pd.DataFrame({
        "subject": [1, 2, 2, 1, 2],
        "joint": ["left_knee"] * 3 + ["left_hip"] * 2,
        "camera": ["c17"] * 5,
        "exercise": [6] * 5,
        "difference": [0.0, 3.0, 99.0, 0.0, -7.0],
        "usable": [True, True, False, True, True],
    })
    result = other_subject_bias(table)
    assert result[0] == 3.0 and result[3] == -7.0
    assert result[1] == result[2] == 0.0


def test_bias_is_nan_when_no_other_subject_did_the_exercise():
    table = pd.DataFrame({
        "subject": [1, 1], "joint": ["left_knee"] * 2, "camera": ["c17"] * 2,
        "exercise": [6] * 2, "difference": [1.0, 2.0], "usable": [True, True],
    })
    assert np.isnan(other_subject_bias(table)).all()
