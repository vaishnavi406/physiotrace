import numpy as np
import pytest
from sklearn.metrics import roc_auc_score

from metrics import (
    auroc,
    bootstrap_auroc,
    cutoff_result,
    risk_coverage,
    risk_coverage_area,
    spearman,
)


def test_auroc_matches_sklearn_with_ties():
    rng = np.random.default_rng(1)
    score = rng.integers(0, 20, 500) / 20
    bad = rng.random(500) < 0.2 + 0.5 * score
    assert auroc(score, bad) == pytest.approx(roc_auc_score(bad, score))


def test_auroc_extremes():
    assert auroc(np.array([0.1, 0.2, 0.8, 0.9]), np.array([0, 0, 1, 1])) == 1.0
    assert auroc(np.array([0.5, 0.5]), np.array([0, 1])) == 0.5
    assert np.isnan(auroc(np.array([0.1, 0.2]), np.array([1, 1])))


def test_bootstrap_interval_contains_the_estimate_and_repeats():
    rng = np.random.default_rng(2)
    score = rng.random(2000)
    bad = rng.random(2000) < score
    subject = rng.integers(1, 11, 2000)
    low, high = bootstrap_auroc(score, bad, subject, repeats=200)
    assert low < auroc(score, bad) < high
    assert bootstrap_auroc(score, bad, subject, repeats=200) == [low, high]


def test_bootstrap_with_one_subject_gives_no_spread():
    score, bad = np.array([0.1, 0.9, 0.4]), np.array([0, 1, 0])
    assert bootstrap_auroc(score, bad, np.ones(3), repeats=20) == [1.0, 1.0]


def test_risk_coverage_keeps_low_scores_first_and_groups_ties():
    score = np.array([0.0, 0.0, 0.5, 1.0])
    error = np.array([2.0, 4.0, 6.0, 20.0])
    coverage, risk = risk_coverage(score, error)
    np.testing.assert_allclose(coverage, [0.5, 0.75, 1.0])
    np.testing.assert_allclose(risk, [3.0, 4.0, 8.0])


def test_risk_coverage_area():
    error = np.array([1.0, 3.0])
    # Best order: risk 1 up to half, then 2. Area = 0.5 * 1 + 0.5 * 1.5.
    assert risk_coverage_area(np.array([0.0, 1.0]), error) == pytest.approx(1.25)
    # One shared score: flat at the mean error.
    assert risk_coverage_area(np.array([0.5, 0.5]), error) == pytest.approx(2.0)


def test_cutoff_result():
    visibility = np.array([0.2, 0.6, 0.8, 0.95])
    error = np.array([30.0, 12.0, 4.0, 2.0])
    result = cutoff_result(visibility, error, error > 10, 0.7)
    assert result == {"kept": 0.5, "bad_caught": 1.0, "mean_error_kept": 3.0, "bad_share_kept": 0.0}


def test_spearman_sign():
    assert spearman(np.array([1, 2, 3]), np.array([30, 20, 10])) == pytest.approx(-1)
