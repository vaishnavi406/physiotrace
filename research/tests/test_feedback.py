import numpy as np
import pytest

from analysis.feedback import bootstrap_rates, choose_threshold, feedback_rates, rep_curves
from dtw import POINTS


def test_choose_threshold_separates_and_prefers_smallest_on_tie():
    distances = [1, 2, 3, 10, 11, 12]
    incorrect = [0, 0, 0, 1, 1, 1]
    assert choose_threshold(distances, incorrect) == pytest.approx(6.5)
    # One class only: everything is called that class.
    assert choose_threshold([1, 2], [0, 0]) == np.inf
    assert choose_threshold([1, 2], [1, 1]) == -np.inf


def test_choose_threshold_maximises_balanced_accuracy():
    # Three correct reps and one incorrect rep: catching it beats calling all correct.
    threshold = choose_threshold([1, 2, 3, 4], [0, 0, 0, 1])
    assert 3 < threshold < 4


def test_feedback_rates_count_only_answered_reps():
    flagged = [1, 0, 0, 1, 1, 0]
    correct = [1, 1, 0, 0, 1, 0]
    answered = [1, 1, 1, 1, 0, 0]
    rates = feedback_rates(flagged, correct, answered)
    assert rates["abstention"] == pytest.approx(2 / 6)
    assert rates["false_alarm"] == pytest.approx(1 / 2)   # reps 0 and 1 answered and correct
    assert rates["missed_error"] == pytest.approx(1 / 2)  # reps 2 and 3 answered and incorrect
    assert rates["balanced_accuracy"] == pytest.approx(0.5)


def test_bootstrap_rates_point_matches_and_interval_contains_it():
    rng = np.random.default_rng(0)
    correct = rng.random(200) < 0.5
    flagged = np.where(rng.random(200) < 0.8, ~correct, correct)
    answered = rng.random(200) < 0.9
    subject = np.repeat(np.arange(10), 20)
    result = bootstrap_rates(flagged, correct, answered, subject, repeats=200)
    point = feedback_rates(flagged, correct, answered)
    for name, value in point.items():
        assert result[name] == pytest.approx(value)
        assert result[f"{name}_low"] <= value <= result[f"{name}_high"]


def test_rep_curves_resamples_kept_frames_and_counts_trust():
    unit = np.array([0] * 4 + [1] * 4)
    joint = np.zeros(8, int)
    frame = np.array([0, 3, 6, 9] * 2)
    values = np.array([0, 30, 60, 90, 10, 10, 10, 10], float)
    keep = np.array([1, 1, 1, 1, 1, 0, 0, 1], bool)
    curves, weights, present, trusted = rep_curves(unit, joint, frame, values, keep)
    assert curves.shape == (2, 8, POINTS)
    assert present[0, 0] and not present[1, 0]  # unit 1 keeps only 2 frames, fewer than 3
    assert curves[0, 0, 0] == 0 and curves[0, 0, -1] == 90
    assert np.allclose(np.diff(curves[0, 0]), 90 / (POINTS - 1))
    assert trusted.tolist() == [1.0, 0.5]
    assert np.all(weights[0, 0] == 1)
