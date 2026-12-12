"""RQ3: does wrong "incorrect" feedback come from bad frames? (Phase 6)

    python -m analysis.feedback

Each REHAB24-6 rep (one camera's view of it) is judged correct or incorrect by
DTW against correct reference reps (dtw.py, ported from the original
prototype), and compared with the dataset's correctness label.

Strict leave one subject out. For each held-out subject:
- References: each training subject gives its most typical correct rep for the
  same exercise, camera, side (subtype) and view. A rep's distance is to the
  nearest reference, and never to one from its own subject.
- The "incorrect" threshold for each exercise and camera is the one with the
  best balanced accuracy on the training subjects' reps, each scored against
  references from the other training subjects.
- The detector is the deployed logistic regression (same 18 features and
  pipeline as models/detector.json), refit without the held-out subject; the
  training subjects' own frames are scored by fits that also leave them out.
  Its cutoff drops the same share of training frames as visibility 0.7 does.

Rows (all at 10 FPS, on the same frames):
1. mocap angles: ground-truth angles, the upper bound.
2. MediaPipe, all frames.
3. visibility >= 0.7: other frames removed before DTW.
4. detector, equal data loss: frames the detector flags removed.
5. visibility-weighted DTW: each point's difference weighted by visibility.
6. detector-weighted DTW: weighted by 1 - detector score.

A rep is "unclear" (abstain) when the share of its trusted joint-frames is
below config.UNCLEAR_BELOW (0.5). Trusted = visibility >= 0.7 for rows 3 and
5; for rows 4 and 6 it is the app's rule, detector score below the threshold
in models/detector.json (0.267). Rows 1 and 2 never abstain. Because
abstaining alone lowers wrong feedback, every row except mocap is also
compared at equal abstention: the same share of reps, those with the lowest
mean trust (mean visibility for rows 2, 3 and 5; mean of 1 - detector score
for rows 4 and 6), with the cutoff set on the training subjects.

Writes results/rq3/feedback.md, feedback.csv and feedback_by_group.csv.
"""

import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from analysis.detector import BAD, make_model
from config import DETECTOR_PATH, UNCLEAR_BELOW, detector_threshold
from dataset import ROOT, facing, read_reps
from dtw import POINTS, batch_dtw
from features import path_for
from metrics import auroc, bootstrap_auroc
from mapping import JOINTS

OUT_DIR = ROOT / "results" / "rq3"
FRAMES = ROOT / "cache" / "phase2" / "frames.parquet"
SCORES_PATH = ROOT / "cache" / "phase6" / "nested_scores.npz"
UNITS_PATH = ROOT / "cache" / "phase6" / "feedback_units.parquet"
PUSH_UPS = 3
VISIBILITY_CUTOFF = 0.7
TRUSTED_RATIO = UNCLEAR_BELOW  # a rep is Unclear when under this share of joint-frames is trusted
MIN_FRAMES = 3  # a joint needs this many kept frames in a rep to be compared
REPEATS = 1000
CHUNK = 10_000  # pairs per DTW batch, to keep memory per process small
WORKERS = max(1, min(10, (os.cpu_count() or 2) - 2))
GROUP = ["exercise", "camera", "subtype", "view"]  # references are matched on these
ROWS = ["mocap angles", "MediaPipe, all frames", "visibility >= 0.7", "detector, equal data loss",
        "visibility-weighted DTW", "detector-weighted DTW"]


# ---------- pure helpers (tested) ----------

def choose_threshold(distances, incorrect):
    """Distance cutoff with the best balanced accuracy; above it means incorrect.

    Candidates are midpoints between sorted distances, plus both ends. The
    smallest best cutoff wins a tie.
    """
    distances, incorrect = np.asarray(distances, float), np.asarray(incorrect, bool)
    if incorrect.all() or not incorrect.any():
        return np.inf if not incorrect.any() else -np.inf
    values = np.unique(distances)
    candidates = np.r_[values[0] - 1, (values[:-1] + values[1:]) / 2, values[-1] + 1]
    flagged = distances[None, :] > candidates[:, None]
    hit = (flagged & incorrect).sum(1) / incorrect.sum()
    clear = (~flagged & ~incorrect).sum(1) / (~incorrect).sum()
    return float(candidates[np.argmax((hit + clear) / 2)])


def feedback_rates(flagged, correct, answered):
    """Abstention, false-alarm, missed-error rates and balanced accuracy."""
    flagged, correct, answered = (np.asarray(v, bool) for v in (flagged, correct, answered))
    counts = _counts(flagged, correct, answered)
    return _rates(*counts)


def _counts(flagged, correct, answered):
    return (
        float((flagged & correct & answered).sum()),   # false alarms
        float((correct & answered).sum()),
        float((~flagged & ~correct & answered).sum()),  # missed errors
        float((~correct & answered).sum()),
        float((~answered).sum()),
        float(len(answered)),
    )


def _rates(false_alarms, correct, missed, incorrect, unclear, total):
    with np.errstate(invalid="ignore", divide="ignore"):
        false_alarm = np.divide(false_alarms, correct)
        miss = np.divide(missed, incorrect)
        return {
            "abstention": np.divide(unclear, total),
            "false_alarm": false_alarm,
            "missed_error": miss,
            "balanced_accuracy": 1 - (false_alarm + miss) / 2,
        }


def bootstrap_rates(flagged, correct, answered, subject, repeats=REPEATS, seed=0):
    """Point rates and 95% intervals from draws of whole subjects."""
    flagged, correct, answered = (np.asarray(v, bool) for v in (flagged, correct, answered))
    subjects, which = np.unique(subject, return_inverse=True)
    per_subject = np.array([_counts(flagged[which == k], correct[which == k], answered[which == k])
                            for k in range(len(subjects))])  # (subjects, 6)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(repeats):
        times = np.bincount(rng.integers(len(subjects), size=len(subjects)), minlength=len(subjects))
        draws.append(_rates(*(times @ per_subject)))
    point = _rates(*per_subject.sum(0))
    result = {}
    for name, value in point.items():
        low, high = np.nanpercentile([d[name] for d in draws], [2.5, 97.5])
        result[name] = float(value)
        result[f"{name}_low"], result[f"{name}_high"] = float(low), float(high)
    return result


def rep_curves(unit, joint, frame, values, keep, weights=None):
    """Resampled curve per (unit, joint) from kept frames, plus trusted shares.

    unit: integer rep id per row (0..U-1). Returns curves (U, J, POINTS),
    weights (U, J, POINTS), present (U, J) and the share of kept rows per unit.
    """
    unit, joint, frame = (np.asarray(v) for v in (unit, joint, frame))
    values, keep = np.asarray(values, float), np.asarray(keep, bool)
    weights = np.ones(len(values)) if weights is None else np.asarray(weights, float)
    units, joints = unit.max() + 1, len(JOINTS)
    curves = np.zeros((units, joints, POINTS))
    point_weights = np.zeros((units, joints, POINTS))
    present = np.zeros((units, joints), bool)
    order = np.lexsort((frame, joint, unit))
    unit, joint, frame, values, keep, weights = (v[order] for v in (unit, joint, frame, values, keep, weights))
    kept = keep.nonzero()[0]
    starts = np.r_[0, np.flatnonzero(np.diff(unit[kept] * joints + joint[kept])) + 1]
    for start, stop in zip(starts, np.r_[starts[1:], len(kept)]):
        rows = kept[start:stop]
        if len(rows) < MIN_FRAMES:
            continue
        u, j = unit[rows[0]], joint[rows[0]]
        times = frame[rows] / 30.0
        grid = np.linspace(times[0], times[-1], POINTS)
        curves[u, j] = np.interp(grid, times, values[rows])
        point_weights[u, j] = np.interp(grid, times, weights[rows])
        present[u, j] = True
    trusted = np.bincount(unit, weights=keep, minlength=units) / np.bincount(unit, minlength=units)
    return curves, point_weights, present, trusted


# ---------- data ----------

def load():
    names = json.loads(DETECTOR_PATH.read_text())["features"]
    table = pd.read_parquet(path_for(10), columns=["video", "camera", "frame", "joint", "rep",
                                                   "subject", "exercise", "error", *names])
    angles = pd.read_parquet(FRAMES, columns=["video", "camera", "frame", "joint", "angle_mp", "angle_true"])
    angles = angles.drop_duplicates(["video", "camera", "frame", "joint"])
    table = table.merge(angles, on=["video", "camera", "frame", "joint"], how="left", validate="many_to_one")
    reps = []
    for video, rows in read_reps().items():
        for row in rows:
            for camera in ("c17", "c18"):
                reps.append({"video": video, "camera": camera, "rep": int(row["repetition_number"]),
                             "correct": row["correctness"] == "1", "subtype": row["exercise_subtype"],
                             "view": facing(row["cam17_orientation"], camera)})
    reps = pd.DataFrame(reps)
    units = table[["video", "camera", "rep", "subject", "exercise"]].drop_duplicates()
    units = units.merge(reps, on=["video", "camera", "rep"], how="left", validate="one_to_one")
    units = units.sort_values(["subject", "video", "camera", "rep"]).reset_index(drop=True)
    units["unit"] = np.arange(len(units))
    table = table.merge(units[["video", "camera", "rep", "unit"]], on=["video", "camera", "rep"])
    table["joint_index"] = table.joint.map({joint: i for i, joint in enumerate(JOINTS)})
    return table, units, names


def nested_scores(table, names):
    """Detector scores per fold: fold s scores its own frames with a fit
    without s, and each training subject t's frames with a fit without s and t.
    Cached, because it takes 90 fits."""
    subjects = sorted(table.subject.unique())
    if SCORES_PATH.exists():
        saved = np.load(SCORES_PATH)
        if list(saved["subjects"]) == subjects and saved["scores"].shape[1] == len(table):
            return dict(zip(subjects, saved["scores"]))
    values = table[names].to_numpy(np.float32)
    bad = (table.error > BAD).to_numpy()
    subject = table.subject.to_numpy()
    folds = {}
    for held in subjects:
        scores = np.zeros(len(table))
        for other in subjects:
            out = (subject == held) | (subject == other)
            model = make_model("logistic regression", names).fit(values[~out], bad[~out])
            rows = subject == other
            scores[rows] = model.predict_proba(values[rows])[:, 1]
        folds[held] = scores
        print(f"  nested detector scores for fold {held} done", flush=True)
    SCORES_PATH.parent.mkdir(parents=True, exist_ok=True)
    np.savez(SCORES_PATH, subjects=subjects, scores=np.stack([folds[s] for s in subjects]))
    return folds


# ---------- distances ----------

def mean_joint_distance(curves, weights, present, left, right):
    """DTW distance between units left[k] and right[k], averaged over the
    joints both have. Weights come from the left unit."""
    left, right = np.asarray(left), np.asarray(right)
    both = present[left] & present[right]
    pair, joint = both.nonzero()
    found = np.zeros(len(pair))
    for start in range(0, len(pair), CHUNK):
        part = slice(start, start + CHUNK)
        l, r, j = left[pair[part]], right[pair[part]], joint[part]
        found[part] = batch_dtw(curves[l, j], curves[r, j], weights[l, j])
    sums = np.bincount(pair, weights=found, minlength=len(left))
    counts = both.sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(counts > 0, sums / counts, np.nan)


def references(units, curves, weights, present, eligible):
    """Each subject's most typical eligible correct unit per group: {(subject, group): unit}."""
    chosen = {}
    candidates = units[eligible & units.correct.to_numpy()]
    for key, rows in candidates.groupby(["subject", *GROUP], observed=True):
        ids = rows.unit.to_numpy()
        if len(ids) == 1:
            chosen[key] = int(ids[0])
            continue
        left, right = np.repeat(ids, len(ids)), np.tile(ids, len(ids))
        matrix = mean_joint_distance(curves, weights, present, left, right).reshape(len(ids), len(ids))
        matrix = np.nan_to_num(matrix, nan=1e6)
        chosen[key] = int(ids[pick_reference_from_matrix(matrix)])
    return chosen


def pick_reference_from_matrix(matrix):
    """Same rule as dtw.pick_reference, from precomputed distances."""
    return int(np.argmin(matrix.sum(1)))


def distance_to_references(units, curves, weights, present, chosen):
    """(U, subjects) distance from each unit to each subject's reference in its group."""
    subjects = sorted(units.subject.unique())
    column = {s: i for i, s in enumerate(subjects)}
    left, right, slot = [], [], []
    for row in units.itertuples():
        for subject in subjects:
            ref = chosen.get((subject, *(getattr(row, g) for g in GROUP)))
            if ref is not None:
                left.append(row.unit)
                right.append(ref)
                slot.append(row.unit * len(subjects) + column[subject])
    matrix = np.full(len(units) * len(subjects), np.nan)
    matrix[slot] = mean_joint_distance(curves, weights, present, left, right)
    return matrix.reshape(len(units), len(subjects)), subjects


# ---------- one row ----------

DETECTOR_ROWS = ("detector, equal data loss", "detector-weighted DTW")


def row_inputs(name, table, score=None):
    """Values, kept frames, weights and per-frame trust for one row."""
    visibility = table.visibility.to_numpy()
    everything = np.ones(len(table), bool)
    if name == "mocap angles":
        return table.angle_true.to_numpy(), everything, None, everything.astype(float)
    values = table.angle_mp.to_numpy()
    if name in DETECTOR_ROWS:
        # score = (frames kept at this fold's equal-loss cutoff, raw detector score).
        # Trust for the Unclear rule is the app's: score below detector.json's threshold.
        kept, raw = score
        trusted, trust = raw < detector_threshold(), 1 - raw
        if name == "detector, equal data loss":
            return values, kept, None, (trusted, trust)
        return values, everything, 1 - raw, (trusted, trust)
    trusted = visibility >= VISIBILITY_CUTOFF
    if name == "visibility >= 0.7":
        return values, trusted, None, (trusted, visibility)
    if name == "visibility-weighted DTW":
        return values, everything, visibility, (trusted, visibility)
    return values, everything, None, (trusted, visibility)  # MediaPipe, all frames


def prepare(name, table, units, score=None):
    """Curves, references and the unit-to-reference distance matrix for one row.

    Returns the matrix, its subject columns, each unit's trusted share, its mean
    trust (for equal abstention) and which units are answered at the main
    setting. References come only from units that would be answered.
    """
    values, keep, weights, trust = row_inputs(name, table, score)
    curves, point_weights, present, _ = rep_curves(table.unit, table.joint_index, table.frame,
                                                   values, keep, weights)
    count = np.bincount(table.unit, minlength=len(units))
    if name == "mocap angles":
        trusted_share = mean_trust = np.ones(len(units))
    else:
        trusted_share = np.bincount(table.unit, weights=trust[0], minlength=len(units)) / count
        mean_trust = np.bincount(table.unit, weights=trust[1], minlength=len(units)) / count
    abstains = name not in ("mocap angles", "MediaPipe, all frames")
    eligible = trusted_share >= TRUSTED_RATIO if abstains else np.ones(len(units), bool)
    chosen = references(units, curves, point_weights, present, eligible)
    matrix, subjects = distance_to_references(units, curves, point_weights, present, chosen)
    return matrix, subjects, trusted_share, mean_trust, eligible


def evaluate_fold(units, matrix, subjects, eligible, held):
    """Flagged, answered and nearest-reference distance for the held-out subject's units."""
    subject = units.subject.to_numpy()
    test, train = subject == held, subject != held
    column = {s: i for i, s in enumerate(subjects)}
    nearest = np.full(len(units), np.nan)
    for unit in range(len(units)):
        allowed = [column[s] for s in subjects if s != held and s != subject[unit]]
        row = matrix[unit, allowed]
        if np.isfinite(row).any():
            nearest[unit] = np.nanmin(row)
    flagged = np.zeros(len(units), bool)
    incorrect = ~units.correct.to_numpy()
    for (exercise, camera), rows in units[test].groupby(["exercise", "camera"]):
        same = ((units.exercise == exercise) & (units.camera == camera)).to_numpy()
        fit = train & same & eligible & np.isfinite(nearest)
        threshold = choose_threshold(nearest[fit], incorrect[fit])
        ids = rows.unit.to_numpy()
        flagged[ids] = nearest[ids] > threshold
    answered = test & eligible & np.isfinite(nearest)
    return flagged[test], answered[test], nearest[test]


def run_row(name, table, units, folds, cuts, memo, abstain_share=None):
    """Flagged, answered and nearest distance for every unit, holding out one subject at a time.
    At equal abstention every row but mocap answers only the units whose mean
    trust is above the training subjects' abstain_share quantile."""
    flagged = np.zeros(len(units), bool)
    answered = np.zeros(len(units), bool)
    nearest = np.full(len(units), np.nan)
    subject = units.subject.to_numpy()
    for held in sorted(units.subject.unique()):
        key = (name, held if name in DETECTOR_ROWS else None)
        if key not in memo:
            score = None
            if name in DETECTOR_ROWS:
                score = (folds[held] < cuts[held], folds[held])
            memo[key] = prepare(name, table, units, score)
        matrix, subjects, _, mean_trust, eligible = memo[key]
        if abstain_share and name != "mocap angles":
            cutoff = np.quantile(mean_trust[subject != held], abstain_share)
            eligible = mean_trust > cutoff
        test = subject == held
        flagged[test], answered[test], nearest[test] = evaluate_fold(units, matrix, subjects, eligible, held)
    return flagged, answered, nearest


_SHARED = {}


def _start_worker(table, units, folds, cuts):
    _SHARED.update(table=table, units=units, folds=folds, cuts=cuts)


def _prepare_task(key):
    name, held = key
    folds, cuts = _SHARED["folds"], _SHARED["cuts"]
    score = None if held is None else (folds[held] < cuts[held], folds[held])
    return key, prepare(name, _SHARED["table"], _SHARED["units"], score)


def prepare_all(table, units, folds, cuts):
    """Every row's references and distance matrix, in parallel: one task per
    row, and one per fold for the detector rows (their frames change by fold)."""
    keys = [(name, None) for name in ROWS if name not in DETECTOR_ROWS]
    keys += [(name, held) for name in DETECTOR_ROWS for held in sorted(folds)]
    columns = ["unit", "joint_index", "frame", "angle_mp", "angle_true", "visibility", "subject"]
    memo = {}
    with ProcessPoolExecutor(WORKERS, initializer=_start_worker,
                             initargs=(table[columns], units, folds, cuts)) as pool:
        for key, value in pool.map(_prepare_task, keys):
            memo[key] = value
            print(f"  prepared {key[0]}" + ("" if key[1] is None else f", fold {key[1]}"), flush=True)
    return memo


def detector_cutoffs(table, folds):
    """Per fold, the detector cutoff that drops the same share of training
    frames as visibility < 0.7 does."""
    subject = table.subject.to_numpy()
    low_visibility = table.visibility.to_numpy() < VISIBILITY_CUTOFF
    cuts = {}
    for held, score in folds.items():
        train = subject != held
        cuts[held] = float(np.quantile(score[train], 1 - low_visibility[train].mean()))
    return cuts, float(low_visibility.mean())


# ---------- report ----------

def summarize(units, outcomes):
    rows, groups = [], []
    correct, subject = units.correct.to_numpy(), units.subject.to_numpy()
    for (setting, name), (flagged, answered, _) in outcomes.items():
        rows.append({"setting": setting, "row": name,
                     **bootstrap_rates(flagged, correct, answered, subject)})
        for (exercise, camera), part in units.groupby(["exercise", "camera"]):
            ids = part.unit.to_numpy()
            groups.append({"setting": setting, "row": name, "exercise": exercise, "camera": camera,
                           "reps": len(ids),
                           **bootstrap_rates(flagged[ids], correct[ids], answered[ids], subject[ids])})
    return pd.DataFrame(rows), pd.DataFrame(groups)


def separability(units, outcomes):
    """How well each row's nearest-reference distance alone separates incorrect
    from correct reps (AUROC, all reps with a reference, before any threshold
    or abstention). Overall with a subject-bootstrap interval, and per group."""
    incorrect, subject = ~units.correct.to_numpy(), units.subject.to_numpy()
    rows = []
    for name in ROWS:
        nearest = outcomes[("main", name)][2]
        ok = np.isfinite(nearest)
        low, high = bootstrap_auroc(nearest[ok], incorrect[ok], subject[ok], REPEATS)
        row = {"row": name, "all": auroc(nearest[ok], incorrect[ok]), "all_low": low, "all_high": high}
        for (exercise, camera), part in units.groupby(["exercise", "camera"]):
            ids = part.unit.to_numpy()
            ids = ids[np.isfinite(nearest[ids])]
            row[f"Ex{exercise} {camera}"] = auroc(nearest[ids], incorrect[ids])
        rows.append(row)
    return pd.DataFrame(rows)


def push_ups(units, outcomes):
    """Exploratory: the DTW rows on push-ups only, both cameras together, the
    one exercise where the DTW distance separates the labels on mocap angles."""
    ids = units.unit[units.exercise == PUSH_UPS].to_numpy()
    correct, subject = units.correct.to_numpy(), units.subject.to_numpy()
    incorrect = ~correct
    rows = []
    for name in ROWS:
        flagged, answered, nearest = outcomes[("main", name)]
        ok = ids[np.isfinite(nearest[ids])]
        low, high = bootstrap_auroc(nearest[ok], incorrect[ok], subject[ok], REPEATS)
        rows.append({"row": name, "distance_auroc": auroc(nearest[ok], incorrect[ok]),
                     "distance_auroc_low": low, "distance_auroc_high": high,
                     **bootstrap_rates(flagged[ids], correct[ids], answered[ids], subject[ids])})
    return pd.DataFrame(rows)


def save_units(units, outcomes):
    frames = []
    for (setting, name), (flagged, answered, nearest) in outcomes.items():
        frames.append(units[["video", "camera", "rep", "subject", "exercise", "correct"]].assign(
            setting=setting, row=name, flagged=flagged, answered=answered, nearest=nearest))
    pd.concat(frames, ignore_index=True).to_parquet(UNITS_PATH, index=False)


def pct(row, name):
    return f"{100 * row[name]:.1f}% ({100 * row[f'{name}_low']:.1f} to {100 * row[f'{name}_high']:.1f})"


def write(summary, groups, share, abstain_share, units, seconds, cuts, separated, pushed):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pushed.to_csv(OUT_DIR / "feedback_push_ups.csv", index=False, float_format="%.4f")
    separated.to_csv(OUT_DIR / "feedback_separability.csv", index=False, float_format="%.4f")
    summary.to_csv(OUT_DIR / "feedback.csv", index=False, float_format="%.4f")
    groups.to_csv(OUT_DIR / "feedback_by_group.csv", index=False, float_format="%.4f")
    exercise_names = {1: "arm abduction", 2: "arm VW", 3: "push-ups", 4: "leg abduction",
                      5: "lunge", 6: "squat"}
    lines = [
        "# RQ3: wrong exercise feedback caused by bad frames (REHAB24-6)",
        "",
        "Made by `python -m analysis.feedback`. Each rep (one camera's view) is judged",
        "correct or incorrect by DTW against correct reference reps from the training",
        "subjects (nearest of one typical rep per training subject, same exercise, camera,",
        "side and view), with the \"incorrect\" threshold per exercise and camera chosen on",
        "the training subjects only. Strict leave one subject out throughout, including",
        "the detector, which is refit without the held-out subject (nested for the",
        "training subjects). 10 FPS, the same usable frames in every row.",
        "",
        f"- {len(units):,} rep views: {int(units.correct.sum()):,} correct, "
        f"{int((~units.correct).sum()):,} incorrect (dataset labels).",
        f"- Visibility < 0.7 removes {100 * share:.1f}% of frames; the detector's cutoff is set",
        "  per fold to remove the same share of training frames (equal data loss).",
        f"  The per-fold cutoffs run from {min(cuts.values()):.3f} to {max(cuts.values()):.3f}.",
        f"- Unclear (abstain): fewer than {TRUSTED_RATIO:.0%} of the rep's joint-frames trusted.",
        "  Trusted = visibility >= 0.7 (visibility rows), or detector score below",
        f"  {detector_threshold():.3f}, the threshold in models/detector.json (detector rows; the",
        "  app's rule). That threshold was set on all 10 subjects, the only number here",
        "  not refit per fold.",
        f"  Equal abstention: every row except mocap abstains on the {100 * abstain_share:.0f}% least",
        "  trusted reps by mean visibility or mean detector trust (the highest abstention of",
        "  any row at the main setting, rounded up).",
        "- False alarm: a correct rep judged incorrect. Missed error: an incorrect rep judged",
        "  correct. Both are shares of the reps that got an answer. Balanced accuracy =",
        "  1 - (false alarm + missed error) / 2.",
        f"- 95% intervals from {REPEATS} draws of whole subjects. Run time {seconds / 60:.0f} minutes.",
        "",
    ]
    for setting, title in (("main", f"Main: unclear when under {TRUSTED_RATIO:.0%} trusted"),
                           ("equal abstention", f"Equal abstention ({100 * abstain_share:.0f}% of reps)")):
        lines += [f"## {title}", "",
                  "| Row | Unclear | False alarm | Missed error | Balanced accuracy |",
                  "|---|---|---|---|---|"]
        for row in summary[summary.setting == setting].to_dict("records"):
            lines.append(f"| {row['row']} | {pct(row, 'abstention')} | {pct(row, 'false_alarm')} | "
                         f"{pct(row, 'missed_error')} | {pct(row, 'balanced_accuracy')} |")
        lines.append("")
    group_columns = [c for c in separated.columns if c.startswith("Ex")]
    lines += ["## Does the DTW distance separate correct from incorrect reps at all?", "",
              "AUROC of the nearest-reference distance for spotting incorrect reps, over all",
              "reps with a reference, before any threshold or abstention. 0.5 is chance.",
              "The mocap row is the ceiling for any filtering of MediaPipe frames.", "",
              "| Row | All (95% CI) | " + " | ".join(group_columns) + " |",
              "|---|---|" + "---|" * len(group_columns)]
    for row in separated.to_dict("records"):
        lines.append(f"| {row['row']} | {row['all']:.3f} ({row['all_low']:.3f} to {row['all_high']:.3f}) | "
                     + " | ".join(f"{row[c]:.2f}" for c in group_columns) + " |")
    lines.append("")
    lines += ["## Exploratory: push-ups only, both cameras", "",
              "Push-ups are the one exercise where the DTW distance separates the labels on",
              "mocap angles, so this asks, for push-ups only, whether MediaPipe errors and",
              "filtering change feedback quality. Exploratory: chosen after seeing the results,",
              f"and only {int((units.exercise == PUSH_UPS).sum())} rep views from 9 subjects.", "",
              "| Row | Distance AUROC | Unclear | False alarm | Missed error | Balanced accuracy |",
              "|---|---|---|---|---|---|"]
    for row in pushed.to_dict("records"):
        lines.append(f"| {row['row']} | {row['distance_auroc']:.3f} ({row['distance_auroc_low']:.3f} to "
                     f"{row['distance_auroc_high']:.3f}) | {pct(row, 'abstention')} | {pct(row, 'false_alarm')} | "
                     f"{pct(row, 'missed_error')} | {pct(row, 'balanced_accuracy')} |")
    lines.append("")
    lines += ["## Balanced accuracy by exercise and camera (main setting)", "",
              "Full rates (unclear, false alarm, missed error) for both settings are in",
              "`feedback_by_group.csv`.", "",
              "| Exercise | Camera | Reps | " + " | ".join(ROWS) + " |",
              "|---|---|---|" + "---|" * len(ROWS)]
    main = groups[groups.setting == "main"]
    for (exercise, camera), part in main.groupby(["exercise", "camera"]):
        cells = []
        for name in ROWS:
            row = part[part.row == name].iloc[0]
            cells.append(f"{row.balanced_accuracy:.2f} ({row.balanced_accuracy_low:.2f} to "
                         f"{row.balanced_accuracy_high:.2f})")
        lines.append(f"| {exercise_names[exercise]} | {camera} | {part.reps.iloc[0]} | " + " | ".join(cells) + " |")
    lines += ["", "## False alarms and missed errors by exercise and camera (main setting)", "",
              "| Exercise | Camera | Row | Unclear | False alarm | Missed error |", "|---|---|---|---|---|---|"]
    for (exercise, camera), part in main.groupby(["exercise", "camera"]):
        for row in part.to_dict("records"):
            lines.append(f"| {exercise_names[exercise]} | {camera} | {row['row']} | "
                         f"{100 * row['abstention']:.1f}% | {pct(row, 'false_alarm')} | "
                         f"{pct(row, 'missed_error')} |")
    (OUT_DIR / "feedback.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    started = time.perf_counter()
    table, units, names = load()
    folds = nested_scores(table, names)
    cuts, share = detector_cutoffs(table, folds)
    memo = prepare_all(table, units, folds, cuts)
    print(f"distances ready ({time.perf_counter() - started:.0f} s)", flush=True)
    outcomes = {}
    for name in ROWS:
        outcomes[("main", name)] = run_row(name, table, units, folds, cuts, memo)
        print(f"main, {name}: done ({time.perf_counter() - started:.0f} s)", flush=True)
    highest = max(1 - answered.mean() for (_, _), (_, answered, _) in outcomes.items())
    abstain_share = float(np.ceil(100 * highest) / 100)
    for name in ROWS[1:]:
        outcomes[("equal abstention", name)] = run_row(name, table, units, folds, cuts, memo, abstain_share)
        print(f"equal abstention, {name}: done ({time.perf_counter() - started:.0f} s)", flush=True)
    summary, groups = summarize(units, outcomes)
    save_units(units, outcomes)
    write(summary, groups, share, abstain_share, units, time.perf_counter() - started, cuts,
          separability(units, outcomes), push_ups(units, outcomes))
    print((OUT_DIR / "feedback.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
