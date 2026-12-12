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
    """95% interval for the AUROC, redrawing whole subjects with replacement.

    Each draw picks as many subjects as there are, with replacement, and counts
    every frame of a subject drawn k times k times. Frames are never drawn one
    by one, so frames of the same person can't make the interval look too sure.
    """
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
        "bad_kept": float((bad & kept).sum() / total_bad) if total_bad else np.nan,
        "mean_error_kept": float(error[kept].mean()) if kept.any() else np.nan,
        "bad_share_kept": float(bad[kept].mean()) if kept.any() else np.nan,
    }


def spearman(a, b):
    return float(spearmanr(a, b).statistic)


def _curve_scores(bad, good, error_sums, coverage, split_ties=False):
    """AUROC, risk-coverage area and recall at a coverage, from per-score-group
    counts (lowest score first): bad and good frames, and summed error.

    split_ties: when the coverage falls inside a group of equal scores, remove
    that group's share needed to keep exactly `coverage`, as random tie-breaking
    would on average. Otherwise whole groups are kept while they fit."""
    counts = bad + good
    kept = np.cumsum(counts)
    total = kept[-1]
    share = kept / total
    risk = np.cumsum(error_sums) / np.maximum(kept, TINY_COUNT)
    share_axis = np.r_[0.0, share]
    risk_axis = np.r_[risk[0], risk]
    area = float(np.sum(np.diff(share_axis) * (risk_axis[1:] + risk_axis[:-1]) / 2))
    # Keep whole score groups while the kept share stays within the coverage.
    last = np.searchsorted(share, coverage + 1e-12, side="right")
    removed_bad = bad[last:].sum()
    if split_ties and last < len(bad):
        before = kept[last - 1] if last else 0.0
        keep_part = (coverage * total - before) / counts[last] if counts[last] else 0.0
        removed_bad -= bad[last] * min(max(keep_part, 0.0), 1.0)
    recall = float(removed_bad / bad.sum()) if bad.sum() else np.nan
    return _auroc_from_counts(bad, good), area, recall


TINY_COUNT = 1e-12


def detector_scores(score, bad, error, subject, coverage=0.8, repeats=1000, seed=0, split_ties=False):
    """AUROC, risk-coverage area and bad-frame recall when keeping `coverage` of
    the frames (lowest scores kept), each with a 95% interval from a bootstrap
    over whole subjects. Frames with the same score are kept or removed together,
    unless split_ties is set (see _curve_scores).
    """
    _, position = _score_groups(score)
    subjects, which = np.unique(subject, return_inverse=True)
    bad = np.asarray(bad, bool)
    groups, people = position.max() + 1, len(subjects)
    cell = position * people + which
    size = groups * people

    def table(weights):
        return np.bincount(cell, weights=weights, minlength=size).reshape(groups, people)

    bad_counts, good_counts, error_sums = table(bad), table(~bad), table(error)
    ones = np.ones(people)
    point = _curve_scores(bad_counts @ ones, good_counts @ ones, error_sums @ ones, coverage,
                          split_ties)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(repeats):
        times = np.bincount(rng.integers(people, size=people), minlength=people).astype(float)
        draws.append(_curve_scores(bad_counts @ times, good_counts @ times,
                                   error_sums @ times, coverage, split_ties))
    low, high = np.nanpercentile(np.array(draws), [2.5, 97.5], axis=0)
    names = ("auroc", "aurc", "recall")
    result = {name: float(value) for name, value in zip(names, point)}
    for index, name in enumerate(names):
        result[f"{name}_low"], result[f"{name}_high"] = float(low[index]), float(high[index])
    return result


def auroc_draws(score, bad, subject, repeats=1000, seed=0):
    """The AUROC for each bootstrap draw of whole subjects. With the same seed
    and the same subjects, two calls use the same draws, so per-group draws can
    be averaged draw by draw."""
    _, position = _score_groups(score)
    subjects, which = np.unique(subject, return_inverse=True)
    bad = np.asarray(bad, bool)
    groups, people = position.max() + 1, len(subjects)
    cell = position * people + which
    size = groups * people
    bad_counts = np.bincount(cell, weights=bad, minlength=size).reshape(groups, people)
    good_counts = np.bincount(cell, weights=~bad, minlength=size).reshape(groups, people)
    rng = np.random.default_rng(seed)
    draws = np.empty(repeats)
    for index in range(repeats):
        times = np.bincount(rng.integers(people, size=people), minlength=people)
        draws[index] = _auroc_from_counts(bad_counts @ times, good_counts @ times)
    return draws


def group_draws(score, bad, subject, group, repeats=1000, seed=0):
    """AUROC and bad-frame share for each group, with one shared set of subject
    draws, so a difference between groups gets its own interval.

    Each draw picks subjects from all subjects in any group, with replacement.
    A subject drawn k times counts k times in every group it has frames in.
    Returns {group: {"auroc", "bad_rate", "auroc_draws", "bad_rate_draws"}}.
    """
    score, bad, group = np.asarray(score, float), np.asarray(bad, bool), np.asarray(group)
    subjects, which = np.unique(subject, return_inverse=True)
    people = len(subjects)
    rng = np.random.default_rng(seed)
    times = np.stack([np.bincount(rng.integers(people, size=people), minlength=people)
                      for _ in range(repeats)])
    result = {}
    for name in np.unique(group):
        rows = group == name
        _, position = _score_groups(score[rows])
        cell = position * people + which[rows]
        shape = (position.max() + 1, people)
        bad_counts = np.bincount(cell, weights=bad[rows], minlength=shape[0] * people).reshape(shape)
        good_counts = np.bincount(cell, weights=~bad[rows], minlength=shape[0] * people).reshape(shape)
        bad_people, all_people = bad_counts.sum(axis=0), (bad_counts + good_counts).sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            rates = (times @ bad_people) / (times @ all_people)
        result[name] = {
            "auroc": auroc(score[rows], bad[rows]),
            "bad_rate": float(bad[rows].mean()),
            "auroc_draws": np.array([_auroc_from_counts(bad_counts @ t, good_counts @ t) for t in times]),
            "bad_rate_draws": rates,
        }
    return result
