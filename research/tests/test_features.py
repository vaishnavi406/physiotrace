import numpy as np
import pytest

from features import BASE, WINDOW, feature_names, other_side, rep_features, robust_outlier, rolling


def standing(frames=20):
    """A still, upright skeleton, 1000 x 1000 px frame, all landmarks fully visible."""
    landmarks = np.zeros((frames, 33, 5))
    landmarks[:, :, 3:] = 1.0
    spots = {11: (450, 300), 12: (550, 300), 13: (420, 420), 14: (580, 420),
             15: (410, 540), 16: (590, 540), 23: (470, 600), 24: (530, 600),
             25: (465, 750), 26: (535, 750), 27: (460, 900), 28: (540, 900)}
    for index, spot in spots.items():
        landmarks[:, index, :2] = spot
    return landmarks


def test_a_still_body_has_no_movement_or_bone_change():
    features = rep_features(standing(), 1000, 1000, fps=10)["left_knee"]
    for name in ("bone_change", "jitter", "angle_speed", "angle_acceleration"):
        np.testing.assert_allclose(features[name], 0, atol=1e-6)
    np.testing.assert_allclose(features["foreshortening"], 1, atol=1e-5)
    np.testing.assert_allclose(features["visibility"], 1)


def test_border_is_the_nearest_edge_as_a_share_of_the_frame():
    features = rep_features(standing(), 1000, 1000, fps=10)
    # Left ankle at x=460, y=900: the bottom edge is 0.1 away.
    np.testing.assert_allclose(features["left_knee"]["border"], 0.1)


def test_jitter_is_per_second_and_per_torso_length():
    landmarks = standing()
    landmarks[10:, 25, 0] += 30  # left knee jumps 30 px once
    torso = 300.0
    at_10 = rep_features(landmarks, 1000, 1000, fps=10)["left_knee"]["jitter"]
    assert at_10[10] == pytest.approx(30 / torso * 10)
    at_30 = rep_features(landmarks, 1000, 1000, fps=30)["left_knee"]["jitter"]
    assert at_30[10] == pytest.approx(3 * at_10[10])
    assert at_10[11] == pytest.approx(0)


def test_a_stretched_bone_and_lower_visibility_show_up():
    landmarks = standing()
    landmarks[5, 27, 1] += 150  # left shin twice as long in one frame
    landmarks[5, 25, 3] = 0.2
    features = rep_features(landmarks, 1000, 1000, fps=10)["left_knee"]
    assert features["bone_change"][5] == pytest.approx(np.log(2), rel=1e-3)
    assert features["asymmetry"][5] == pytest.approx(np.log(2), rel=1e-3)
    assert features["visibility"][5] == pytest.approx(0.2)
    assert features["bone_change"][4] == pytest.approx(0, abs=1e-6)


def test_presence_only_when_asked():
    assert "presence" not in rep_features(standing(), 1000, 1000, fps=10)["left_knee"]
    assert "presence" in rep_features(standing(), 1000, 1000, fps=30, presence=True)["left_knee"]
    assert "presence" not in feature_names(windows=True, presence=False)
    assert feature_names(windows=False, presence=False)[: len(BASE)] == BASE
    assert set(WINDOW) <= set(feature_names(windows=True, presence=False))


def test_rolling_window_is_centred_and_stays_inside():
    np.testing.assert_allclose(rolling(np.array([0, 0, 6, 0, 0.0]), 3, "mean"), [0, 2, 2, 2, 0])
    assert rolling(np.array([1.0, 1.0]), 5, "std").tolist() == [0, 0]


def test_robust_outlier_and_sides():
    values = np.array([1.0, 2.0, 3.0, 100.0])
    assert robust_outlier(values).argmax() == 3
    assert other_side("left_knee") == "right_knee"
    assert other_side("right_elbow") == "left_elbow"


def test_a_single_frame_rep_still_works():
    features = rep_features(standing(1), 1000, 1000, fps=10)["left_elbow"]
    assert features["jitter"].tolist() == [0]
