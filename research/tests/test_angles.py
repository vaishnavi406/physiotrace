import numpy as np
import pytest

from angles import angle, bias, segment_lengths, undefined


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
