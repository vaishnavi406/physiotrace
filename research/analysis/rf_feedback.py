"""RQ3 with the pre-specified supervised scorer: a random forest on per-rep
summary features of the 8 joint angles (Phase 6).

    python -m analysis.rf_feedback

Run after analysis.feedback (it reuses that script's cached nested detector
scores, rows, Unclear rule and metrics).

Features per joint (8 joints x 7 = 56): min, max, range, mean, standard
deviation, mean absolute angle velocity (degrees per second) and time to peak
(share of the rep's duration until the largest angle). A joint with fewer than
MIN_FRAMES kept frames gets missing values (the forest handles them). Plus the
camera, side (subtype) and view. One forest per exercise.

Weighted rows use weighted statistics: weighted mean and standard deviation,
the weighted 5th and 95th percentiles in place of min and max (a minimum
cannot be weighted), velocity weighted by the smaller weight of each frame pair,
and time to peak over the frames with at least the rep's median weight.

Fixed hyperparameters, no tuning: 300 trees, at least 3 reps per leaf, square
root of the features per split, balanced class weights, seed 0. A rep is
called incorrect when the forest's probability is above 0.5. Strict leave one
subject out; each forest is trained on the training subjects' reps that its
row would answer.

Stop rule (decided before the run): if the forest on mocap angles does not
clearly beat chance (lower end of its balanced-accuracy interval below 0.60),
no further scorers are tried and Phase 6 concludes that feedback scoring, not
pose error, is the bottleneck on REHAB24-6.

Writes results/rq3/rf_feedback.md, rf_feedback.csv and rf_feedback_by_group.csv.
"""

import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from analysis.feedback import (DETECTOR_ROWS, MIN_FRAMES, OUT_DIR, REPEATS, ROWS, TRUSTED_RATIO,
                               _counts, _rates, bootstrap_rates, detector_cutoffs, load,
                               nested_scores, row_inputs)
from mapping import JOINTS

STATISTICS = ["min", "max", "range", "mean", "sd", "speed", "time_to_peak"]
STOP_LOWER_BOUND = 0.60
VIEWS = ["front", "half-profile", "profile"]
# The rows are shared with the DTW scorer; here the weighted rows weight feature statistics.
LABELS = {name: name.replace("weighted DTW", "weighted features") for name in ROWS}
BASELINE = "MediaPipe, all frames"
EXERCISES = {1: "arm abduction", 2: "arm VW", 3: "push-ups", 4: "leg abduction", 5: "lunge", 6: "squat"}


# ---------- pure helpers (tested) ----------

def weighted_quantile(values, weights, q):
    """Quantile q of values where each value counts by its weight."""
    values, weights = np.asarray(values, float), np.asarray(weights, float)
    values, weights = values[weights > 0], weights[weights > 0]  # zero weight: not counted at all
    order = np.argsort(values)
    values, weights = values[order], weights[order]
    cumulative = np.cumsum(weights) - 0.5 * weights
    return float(np.interp(q * weights.sum(), cumulative, values))


def joint_statistics(seconds, values, start, duration, weights=None):
    """The 7 statistics for one joint in one rep, from its kept frames."""
    seconds, values = np.asarray(seconds, float), np.asarray(values, float)
    steps = np.diff(seconds)
    speed = np.abs(np.diff(values)) / np.where(steps > 0, steps, np.nan)
    if weights is None:
        low, high, mean, sd = values.min(), values.max(), values.mean(), values.std()
        mean_speed = np.nanmean(speed) if len(speed) else np.nan
        peak = seconds[np.argmax(values)]
    else:
        weights = np.asarray(weights, float)
        if weights.sum() <= 0:
            return [np.nan] * len(STATISTICS)
        low, high = weighted_quantile(values, weights, 0.05), weighted_quantile(values, weights, 0.95)
        mean = np.average(values, weights=weights)
        sd = np.sqrt(np.average((values - mean) ** 2, weights=weights))
        pair = np.minimum(weights[:-1], weights[1:])
        ok = np.isfinite(speed) & (pair > 0)
        mean_speed = np.average(speed[ok], weights=pair[ok]) if ok.any() else np.nan
        heavy = weights >= np.median(weights)
        peak = seconds[heavy][np.argmax(values[heavy])]
    time_to_peak = (peak - start) / duration if duration > 0 else np.nan
    return [low, high, high - low, mean, sd, mean_speed, time_to_peak]


def rep_features(unit, joint, frame, values, keep, weights=None, units=None):
    """(units, 8 * 7) summary features from kept frames; NaN for a joint with
    fewer than MIN_FRAMES kept frames. Rep start and duration come from all of
    the rep's frames, kept or not."""
    unit, joint, frame = (np.asarray(v) for v in (unit, joint, frame))
    values, keep = np.asarray(values, float), np.asarray(keep, bool)
    count = int(unit.max()) + 1 if units is None else units
    seconds = frame / 30.0
    start = np.full(count, np.inf)
    end = np.full(count, -np.inf)
    np.minimum.at(start, unit, seconds)
    np.maximum.at(end, unit, seconds)
    out = np.full((count, len(JOINTS) * len(STATISTICS)), np.nan)
    order = np.lexsort((frame, joint, unit))
    kept = order[keep[order]]
    key = unit[kept] * len(JOINTS) + joint[kept]
    starts = np.r_[0, np.flatnonzero(np.diff(key)) + 1]
    for first, last in zip(starts, np.r_[starts[1:], len(kept)]):
        rows = kept[first:last]
        if len(rows) < MIN_FRAMES:
            continue
        u, j = unit[rows[0]], joint[rows[0]]
        found = joint_statistics(seconds[rows], values[rows], start[u], end[u] - start[u],
                                 None if weights is None else np.asarray(weights, float)[rows])
        out[u, j * len(STATISTICS):(j + 1) * len(STATISTICS)] = found
    return out


def paired_difference(first, second, correct, subject, repeats=REPEATS, seed=0):
    """Balanced accuracy of `first` minus `second` (each a (flagged, answered)
    pair over the same units), with a 95% interval from shared draws of whole
    subjects."""
    correct = np.asarray(correct, bool)
    subjects, which = np.unique(subject, return_inverse=True)

    def per_subject(flagged, answered):
        flagged, answered = np.asarray(flagged, bool), np.asarray(answered, bool)
        return np.array([_counts(flagged[which == k], correct[which == k], answered[which == k])
                         for k in range(len(subjects))])

    a, b = per_subject(*first), per_subject(*second)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(repeats):
        times = np.bincount(rng.integers(len(subjects), size=len(subjects)), minlength=len(subjects))
        draws.append(_rates(*(times @ a))["balanced_accuracy"] - _rates(*(times @ b))["balanced_accuracy"])
    point = _rates(*a.sum(0))["balanced_accuracy"] - _rates(*b.sum(0))["balanced_accuracy"]
    low, high = np.nanpercentile(draws, [2.5, 97.5])
    return float(point), float(low), float(high)


def feature_names():
    return [f"{joint}_{name}" for joint in JOINTS for name in STATISTICS] + \
        ["camera_c18", "side"] + [f"view_{view}" for view in VIEWS]


def context_columns(units):
    """Camera, side (subtype as a number within its exercise) and view, per unit."""
    side = units.groupby("exercise").subtype.transform(lambda s: pd.factorize(s, sort=True)[0])
    columns = [(units.camera == "c18").astype(float), side.astype(float)]
    columns += [(units.view == view).astype(float) for view in VIEWS]
    return np.column_stack(columns)


def make_forest():
    return RandomForestClassifier(n_estimators=300, min_samples_leaf=3, max_features="sqrt",
                                  class_weight="balanced", n_jobs=-1, random_state=0)


# ---------- one row ----------

def row_features(name, table, units, score=None):
    """Features, trusted share and mean trust per unit for one row."""
    values, keep, weights, trust = row_inputs(name, table, score)
    features = rep_features(table.unit, table.joint_index, table.frame, values, keep, weights, len(units))
    features = np.column_stack([features, context_columns(units)])
    count = np.bincount(table.unit, minlength=len(units))
    if name == "mocap angles":
        return features, np.ones(len(units)), np.ones(len(units))
    trusted_share = np.bincount(table.unit, weights=trust[0], minlength=len(units)) / count
    mean_trust = np.bincount(table.unit, weights=trust[1], minlength=len(units)) / count
    return features, trusted_share, mean_trust


def run_row(name, table, units, folds, cuts, abstain_share=None):
    """Flagged and answered for every unit, holding out one subject at a time."""
    subject, exercise = units.subject.to_numpy(), units.exercise.to_numpy()
    incorrect = ~units.correct.to_numpy()
    flagged = np.zeros(len(units), bool)
    answered = np.zeros(len(units), bool)
    shared = None if name in DETECTOR_ROWS else row_features(name, table, units)
    abstains = name not in ("mocap angles", "MediaPipe, all frames")
    for held in sorted(units.subject.unique()):
        if shared is None:
            features, trusted_share, mean_trust = row_features(
                name, table, units, (folds[held] < cuts[held], folds[held]))
        else:
            features, trusted_share, mean_trust = shared
        train, test = subject != held, subject == held
        if abstain_share and name != "mocap angles":
            eligible = mean_trust > np.quantile(mean_trust[train], abstain_share)
        elif abstains:
            eligible = trusted_share >= TRUSTED_RATIO
        else:
            eligible = np.ones(len(units), bool)
        for number in np.unique(exercise[test]):
            same = exercise == number
            fit = train & same & eligible
            ids = np.flatnonzero(test & same)
            if len(np.unique(incorrect[fit])) < 2:
                flagged[ids] = incorrect[fit].any()
            else:
                forest = make_forest().fit(features[fit], incorrect[fit])
                flagged[ids] = forest.predict_proba(features[ids])[:, 1] > 0.5
        answered[test] = eligible[test]
    return flagged, answered


# ---------- report ----------

def summarize(units, outcomes):
    rows, groups = [], []
    correct, subject = units.correct.to_numpy(), units.subject.to_numpy()
    for (setting, name), (flagged, answered) in outcomes.items():
        baseline = outcomes.get((setting, BASELINE))
        difference = paired_difference((flagged, answered), baseline, correct, subject) \
            if baseline is not None else (np.nan, np.nan, np.nan)
        rows.append({"setting": setting, "row": name, **bootstrap_rates(flagged, correct, answered, subject),
                     "vs_mediapipe": difference[0], "vs_mediapipe_low": difference[1],
                     "vs_mediapipe_high": difference[2]})
        for (exercise, camera), part in units.groupby(["exercise", "camera"]):
            ids = part.unit.to_numpy()
            groups.append({"setting": setting, "row": name, "exercise": exercise, "camera": camera,
                           "reps": len(ids),
                           **bootstrap_rates(flagged[ids], correct[ids], answered[ids], subject[ids])})
    return pd.DataFrame(rows), pd.DataFrame(groups)


def verdict(low, high):
    if low > 0:
        return "better"
    if high < 0:
        return "worse"
    return "no clear difference"


def pct(row, name):
    return f"{100 * row[name]:.1f}% ({100 * row[f'{name}_low']:.1f} to {100 * row[f'{name}_high']:.1f})"


def write(summary, groups, abstain_share, units, seconds):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary.assign(row=summary.row.map(LABELS)).to_csv(OUT_DIR / "rf_feedback.csv", index=False,
                                                       float_format="%.4f")
    groups.assign(row=groups.row.map(LABELS)).to_csv(OUT_DIR / "rf_feedback_by_group.csv", index=False,
                                                     float_format="%.4f")
    mocap = summary[(summary.setting == "main") & (summary.row == "mocap angles")].iloc[0]
    passed = mocap.balanced_accuracy_low >= STOP_LOWER_BOUND
    lines = [
        "# RQ3 with a random forest on per-rep angle summaries (REHAB24-6)",
        "",
        "Made by `python -m analysis.rf_feedback`. A random forest per exercise on 7 summary",
        "statistics of each of the 8 joint angles (min, max, range, mean, SD, mean absolute",
        "velocity, time to peak) plus camera, side and view. Fixed hyperparameters, no",
        "tuning; incorrect when the forest's probability is above 0.5. Strict leave one",
        "subject out, the same rows, frames, Unclear rule and detector folds as the DTW",
        "scorer (`feedback.md`). Weighted rows use weighted statistics (5th and 95th",
        "weighted percentiles in place of min and max).",
        "",
        f"Equal abstention: every row except mocap abstains on the {100 * abstain_share:.0f}% of reps",
        "with the lowest mean trust (the highest abstention of any row at the main setting,",
        f"rounded up). 95% intervals from {REPEATS} draws of whole subjects. Run time",
        f"{seconds / 60:.0f} minutes.",
        "",
        "## Stop rule (decided before the run)",
        "",
        f"The forest on mocap angles reaches a balanced accuracy of {pct(mocap, 'balanced_accuracy')}.",
        f"The rule needs the interval's lower end at {STOP_LOWER_BOUND:.2f} or above: "
        + ("**met**, so the comparison below is informative." if passed else
           "**not met**, so no further scorers are tried: on REHAB24-6, feedback scoring, "
           "not pose error, is the bottleneck."),
        "",
    ]
    for setting, title in (("main", f"Main: unclear when under {TRUSTED_RATIO:.0%} trusted"),
                           ("equal abstention", f"Equal abstention ({100 * abstain_share:.0f}% of reps)")):
        lines += [f"## {title}", "",
                  "Last column: balanced accuracy minus that of MediaPipe, all frames (same setting),",
                  "with a 95% interval from shared draws of whole subjects.", "",
                  "| Row | Unclear | False alarm | Missed error | Balanced accuracy | vs MediaPipe, all frames |",
                  "|---|---|---|---|---|---|"]
        for row in summary[summary.setting == setting].to_dict("records"):
            if row["row"] == BASELINE:
                versus = "(baseline)"
            else:
                versus = (f"{100 * row['vs_mediapipe']:+.1f} points ({100 * row['vs_mediapipe_low']:+.1f} to "
                          f"{100 * row['vs_mediapipe_high']:+.1f}): "
                          f"{verdict(row['vs_mediapipe_low'], row['vs_mediapipe_high'])}")
            lines.append(f"| {LABELS[row['row']]} | {pct(row, 'abstention')} | {pct(row, 'false_alarm')} | "
                         f"{pct(row, 'missed_error')} | {pct(row, 'balanced_accuracy')} | {versus} |")
        lines.append("")
    main = groups[groups.setting == "main"]
    lines += ["## Balanced accuracy by exercise and camera (main setting)", "",
              "Unclear, false-alarm and missed-error rates for both settings are in",
              "`rf_feedback_by_group.csv`.", "",
              "| Exercise | Camera | Reps | " + " | ".join(LABELS[name] for name in ROWS) + " |", "|---|---|---|" + "---|" * len(ROWS)]
    for (exercise, camera), part in main.groupby(["exercise", "camera"]):
        cells = []
        for name in ROWS:
            row = part[part.row == name].iloc[0]
            cells.append(f"{row.balanced_accuracy:.2f} ({row.balanced_accuracy_low:.2f} to "
                         f"{row.balanced_accuracy_high:.2f})")
        lines.append(f"| {EXERCISES[exercise]} | {camera} | {part.reps.iloc[0]} | " + " | ".join(cells) + " |")
    (OUT_DIR / "rf_feedback.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    started = time.perf_counter()
    table, units, names = load()
    folds = nested_scores(table, names)
    cuts, _ = detector_cutoffs(table, folds)
    outcomes = {}
    for name in ROWS:
        outcomes[("main", name)] = run_row(name, table, units, folds, cuts)
        print(f"main, {name}: done ({time.perf_counter() - started:.0f} s)", flush=True)
    highest = max(1 - answered.mean() for _, answered in outcomes.values())
    abstain_share = float(np.ceil(100 * highest) / 100)
    for name in ROWS[1:]:
        outcomes[("equal abstention", name)] = run_row(name, table, units, folds, cuts, abstain_share)
        print(f"equal abstention, {name}: done ({time.perf_counter() - started:.0f} s)", flush=True)
    summary, groups = summarize(units, outcomes)
    write(summary, groups, abstain_share, units, time.perf_counter() - started)
    print((OUT_DIR / "rf_feedback.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
