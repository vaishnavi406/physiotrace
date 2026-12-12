"""Scores for how well a number (such as 1 - visibility) finds bad frames.

All functions treat a higher score as "more likely bad".
"""

import numpy as np
from scipy.stats import spearmanr


def _score_groups(score):
    """Distinct scores in increasing order, and each row's position among them."""
    return np.unique(score, return_inverse=True)


def _auroc_from_counts(bad, good):
    """AUROC from bad and good counts per distinct score (increasing). Ties count half."""
    good_below = np.cumsum(good) - good
    total_bad, total_good = bad.sum(), good.sum()
    if total_bad == 0 or total_good == 0:
        return np.nan
    return float((bad * (good_below + 0.5 * good)).sum() / (total_bad * total_good))


def auroc(score, bad):
    """Chance that a random bad frame scores higher than a random good one."""
    _, position = _score_groups(score)
    bad = np.asarray(bad, bool)
    counts = len(np.unique(position))
    return _auroc_from_counts(
        np.bincount(position, weights=bad, minlength=counts),
        np.bincount(position, weights=~bad, minlength=counts),
    )


def bootstrap_auroc(score, bad, subject, repeats=1000, seed=0):
    """95% interval for the AUROC, redrawing whole subjects with replacement."""
    _, position = _score_groups(score)
    subjects, which = np.unique(subject, return_inverse=True)
    bad = np.asarray(bad, bool)
    groups, people = position.max() + 1, len(subjects)
    cell = position * people + which
    size = groups * people
    bad_counts = np.bincount(cell, weights=bad, minlength=size).reshape(groups, people)
    good_counts = np.bincount(cell, weights=~bad, minlength=size).reshape(groups, people)
    rng = np.random.default_rng(seed)
    found = []
    for _ in range(repeats):
        times = np.bincount(rng.integers(people, size=people), minlength=people)
        found.append(_auroc_from_counts(bad_counts @ times, good_counts @ times))
    return [float(v) for v in np.nanpercentile(found, [2.5, 97.5])]


def risk_coverage(score, error):
    """Mean error of the frames kept, keeping the lowest scores first.

    Returns (coverage, risk) at each distinct score, starting from the lowest.
    Frames with the same score are kept together.
    """
    _, position = _score_groups(score)
    counts = np.bincount(position)
    sums = np.bincount(position, weights=error)
    kept = np.cumsum(counts)
    return kept / kept[-1], np.cumsum(sums) / kept


def risk_coverage_area(score, error):
    """Area under the risk-coverage curve. Lower is better.

    The curve starts flat at the first group's risk from coverage 0.
    """
    coverage, risk = risk_coverage(score, error)
    coverage = np.r_[0.0, coverage]
    risk = np.r_[risk[0], risk]
    return float(np.sum(np.diff(coverage) * (risk[1:] + risk[:-1]) / 2))


def cutoff_result(visibility, error, bad, cutoff):
    """What keeping only frames with visibility >= cutoff does."""
    kept = visibility >= cutoff
    total_bad = bad.sum()
    return {
        "kept": float(kept.mean()),
        "bad_caught": float((bad & ~kept).sum() / total_bad) if total_bad else np.nan,
        "mean_error_kept": float(error[kept].mean()) if kept.any() else np.nan,
        "bad_share_kept": float(bad[kept].mean()) if kept.any() else np.nan,
    }


def spearman(a, b):
    return float(spearmanr(a, b).statistic)
