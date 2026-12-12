import numpy as np
import pandas as pd
import pytest

from analysis.rf_feedback import (STATISTICS, context_columns, joint_statistics, rep_features,
                                  weighted_quantile)
from mapping import JOINTS


def test_weighted_quantile_ignores_zero_weight_and_matches_median():
    assert weighted_quantile([1, 2, 3], [1, 1, 1], 0.5) == pytest.approx(2)
    assert weighted_quantile([1, 2, 100], [1, 1, 0], 0.95) <= 2


def test_joint_statistics_unweighted():
    seconds = np.array([0.0, 0.1, 0.2, 0.3, 0.4])
    values = np.array([10.0, 30.0, 50.0, 30.0, 10.0])
    low, high, span, mean, sd, speed, peak = joint_statistics(seconds, values, start=0.0, duration=0.4)
    assert (low, high, span, mean) == (10, 50, 40, 26)
    assert sd == pytest.approx(np.std(values))
    assert speed == pytest.approx(200)  # 20 degrees every 0.1 s
    assert peak == pytest.approx(0.5)


def test_joint_statistics_weighted_drops_untrusted_peak():
    seconds = np.array([0.0, 0.1, 0.2, 0.3])
    values = np.array([10.0, 20.0, 170.0, 20.0])
    weights = np.array([1.0, 1.0, 0.0, 1.0])
    found = dict(zip(STATISTICS, joint_statistics(seconds, values, 0.0, 0.3, weights)))
    assert found["mean"] == pytest.approx(50 / 3)
    assert found["max"] < 30
    assert found["time_to_peak"] != pytest.approx(2 / 3)


def test_rep_features_layout_and_missing_joint():
    unit = np.array([0] * 4 + [0] * 4)
    joint = np.array([0] * 4 + [1] * 4)
    frame = np.array([0, 3, 6, 9] * 2)
    values = np.array([10, 20, 30, 40, 5, 5, 5, 5], float)
    keep = np.array([1, 1, 1, 1, 1, 0, 0, 1], bool)  # joint 1 keeps only 2 frames
    out = rep_features(unit, joint, frame, values, keep, units=1)
    assert out.shape == (1, len(JOINTS) * len(STATISTICS))
    assert out[0, 0] == 10 and out[0, 1] == 40
    assert out[0, 6] == pytest.approx(1.0)  # peak at the last frame
    assert np.isnan(out[0, len(STATISTICS):]).all()


def test_context_columns():
    units = pd.DataFrame({"exercise": [4, 4, 1], "subtype": ["right leg", "left leg", "right arm"],
                          "camera": ["c17", "c18", "c18"], "view": ["front", "profile", "half-profile"]})
    columns = context_columns(units)
    assert columns[:, 0].tolist() == [0, 1, 1]
    assert columns[:, 1].tolist() == [1, 0, 0]
    assert columns[:, 2:].tolist() == [[1, 0, 0], [0, 0, 1], [0, 1, 0]]


def test_paired_difference_same_outcome_is_zero_and_better_is_positive():
    from analysis.rf_feedback import paired_difference
    correct = np.array([1, 0] * 20, bool)
    subject = np.repeat(np.arange(10), 4)
    answered = np.ones(40, bool)
    perfect = (~correct, answered)
    coin = (np.zeros(40, bool), answered)  # calls everything correct: 50%
    assert paired_difference(coin, coin, correct, subject, repeats=50) == (0.0, 0.0, 0.0)
    point, low, high = paired_difference(perfect, coin, correct, subject, repeats=50)
    assert point == pytest.approx(0.5) and low > 0
