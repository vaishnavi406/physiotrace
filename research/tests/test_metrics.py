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


def test_bootstrap_draws_whole_subjects_not_frames():
    """Two subjects: one perfectly ranked, one perfectly wrong. Drawing whole
    subjects can only give AUROC 0, 0.5 or 1 within a subject mix; drawing
    frames would land near 0.5 with a narrow interval."""
    score = np.array([0.1, 0.9] * 50 + [0.9, 0.1] * 50)
    bad = np.array([0, 1] * 100)
    subject = np.repeat([1, 2], 100)
    low, high = bootstrap_auroc(score, bad, subject, repeats=400)
    assert low == 0.0 and high == 1.0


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
    assert result == {
        "kept": 0.5, "bad_caught": 1.0, "bad_kept": 0.0, "mean_error_kept": 3.0, "bad_share_kept": 0.0
    }
    half = cutoff_result(visibility, error, error > 5, 0.7)
    assert half["bad_caught"] + half["bad_kept"] == 1.0


def test_spearman_sign():
    assert spearman(np.array([1, 2, 3]), np.array([30, 20, 10])) == pytest.approx(-1)


def test_detector_scores_match_the_single_metrics():
    from metrics import detector_scores

    rng = np.random.default_rng(3)
    score = rng.random(3000)
    error = rng.gamma(2, 3, 3000) + 10 * score
    bad = error > 10
    subject = rng.integers(1, 11, 3000)
    result = detector_scores(score, bad, error, subject, coverage=0.8, repeats=100)
    assert result["auroc"] == pytest.approx(auroc(score, bad))
    assert result["aurc"] == pytest.approx(risk_coverage_area(score, error))
    removed = score > np.sort(score)[int(0.8 * len(score)) - 1]
    assert result["recall"] == pytest.approx(bad[removed].sum() / bad.sum())
    for name in ("auroc", "aurc", "recall"):
        assert result[f"{name}_low"] <= result[name] <= result[f"{name}_high"]


def test_recall_keeps_tied_scores_together():
    from metrics import detector_scores

    score = np.array([0.0, 0.0, 1.0, 1.0])
    bad = np.array([0, 1, 1, 1], bool)
    # Keeping 75% would split the tied group at 1.0, so only the first two stay.
    result = detector_scores(score, bad, bad * 20.0, np.ones(4), coverage=0.75, repeats=5)
    assert result["recall"] == pytest.approx(2 / 3)


def test_split_ties_removes_exactly_the_share_needed():
    from metrics import detector_scores

    # Two score groups of 50 frames: low (10 bad) and high (30 bad).
    score = np.r_[np.zeros(50), np.ones(50)]
    bad = np.r_[np.arange(50) < 10, np.arange(50) < 30]
    subject = np.ones(100)
    # Keeping 80% needs 30 of the 50 high-score frames kept: 20 removed, 12 bad.
    split = detector_scores(score, bad, bad * 20.0, subject, coverage=0.8, repeats=5, split_ties=True)
    assert split["recall"] == pytest.approx(12 / 40)
    whole = detector_scores(score, bad, bad * 20.0, subject, coverage=0.8, repeats=5)
    assert whole["recall"] == pytest.approx(30 / 40)
    # When the coverage falls between groups, both agree.
    edge = [detector_scores(score, bad, bad * 1.0, subject, coverage=0.5, repeats=5, split_ties=t)
            for t in (False, True)]
    assert edge[0]["recall"] == edge[1]["recall"] == pytest.approx(30 / 40)


def test_auroc_draws_share_draws_across_groups():
    from metrics import auroc_draws

    rng = np.random.default_rng(4)
    score, bad, subject = rng.random(500), rng.random(500) < 0.3, rng.integers(1, 11, 500)
    first = auroc_draws(score, bad, subject, repeats=50)
    np.testing.assert_array_equal(first, auroc_draws(score, bad, subject, repeats=50))
    low, high = np.percentile(first, [2.5, 97.5])
    assert [low, high] == pytest.approx(bootstrap_auroc(score, bad, subject, repeats=50))


def test_group_draws_matches_point_values_and_shares_draws():
    from metrics import group_draws
    score = np.array([0.9, 0.1, 0.8, 0.2, 0.7, 0.3, 0.6, 0.4])
    bad = np.array([1, 0, 1, 0, 0, 1, 1, 0], bool)
    subject = np.array([1, 1, 2, 2, 3, 3, 4, 4])
    group = np.array(["a", "a", "a", "a", "b", "b", "b", "b"])
    result = group_draws(score, bad, subject, group, repeats=50, seed=1)
    assert result["a"]["auroc"] == 1.0
    assert result["b"]["auroc"] == 0.25  # one of four bad-good pairs ordered right
    assert result["a"]["bad_rate"] == 0.5
    assert len(result["a"]["auroc_draws"]) == 50
    # Group a only has subjects 1 and 2: a draw of only 3 and 4 leaves it empty.
    assert np.all(np.isnan(result["a"]["bad_rate_draws"]) == np.isnan(result["a"]["auroc_draws"]))
    # Group a is perfect in every draw that has it.
    assert np.nanmin(result["a"]["auroc_draws"]) == 1.0
