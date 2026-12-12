"""RQ2 ablation: how much of the detector's gain comes from knowing the joint?

    python -m analysis.ablation      # from research/, after analysis.detector

Same setup as the main comparison: 10 FPS, no presence, the same
leave-one-subject-out folds, 95% intervals from 1,000 bootstrap draws of whole
subjects, and the head-to-head at equal data loss (each method discards the
same 20.0% of frames as the visibility 0.7 cutoff). Ties are split
proportionally there, so every method discards exactly that share.

Rows:
- joint prior only: each frame-joint gets the bad-frame rate of its joint,
  camera and exercise in the training subjects. Nothing else.
- visibility + joint: logistic regression on visibility and the joint one-hot.
- logistic regression without the joint: the 10 per-frame features only.
- visibility alone and the deployable logistic regression, for reference
  (their held-out scores from analysis.detector).

Also the AUROC within each joint for visibility and the deployable model, and
the mean over the eight joints, with an interval from the same subject draws.

Writes results/rq2/ablation.csv, within_joint.csv and ablation.md; the RQ2
report includes them.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from analysis.detector import BAD, OUT_DIR, REPEATS, log_heavy
from features import BASE, FEATURE_DIR, JOINT_COLUMNS, path_for
from mapping import JOINTS
from metrics import auroc, auroc_draws, detector_scores

CUTOFF = 0.7
DEPLOYABLE = "logistic regression, per-frame"
PRIOR_KEYS = ["joint", "camera", "exercise"]


def joint_prior(table):
    """Held-out bad-frame rate of each row's joint, camera and exercise."""
    bad = table.error > BAD
    scores = np.zeros(len(table))
    for subject in sorted(table.subject.unique()):
        test = table.subject == subject
        rates = bad[~test].groupby([table[k][~test] for k in PRIOR_KEYS]).mean()
        joint_rates = bad[~test].groupby(table.joint[~test]).mean()
        keys = pd.MultiIndex.from_frame(table.loc[test, PRIOR_KEYS])
        found = rates.reindex(keys).to_numpy()
        fallback = joint_rates.reindex(table.joint[test]).to_numpy()
        scores[test.to_numpy()] = np.where(np.isnan(found), fallback, found)
    return scores


def logistic(table, names):
    """Held-out scores of a logistic regression on the given features."""
    values = table[names].to_numpy(np.float32)
    bad = (table.error > BAD).to_numpy()
    scores = np.zeros(len(table))
    for subject in sorted(table.subject.unique()):
        test = (table.subject == subject).to_numpy()
        model = make_pipeline(log_heavy(names), StandardScaler(), LogisticRegression(max_iter=2000))
        model.fit(values[~test], bad[~test])
        scores[test] = model.predict_proba(values[test])[:, 1]
    return scores


def held_out_scores():
    table = pd.read_parquet(path_for(10))
    predictions = pd.read_parquet(FEATURE_DIR / "predictions_10fps.parquet",
                                  columns=["video", "camera", "frame", "joint", "visibility alone", DEPLOYABLE])
    keys = ["video", "camera", "frame", "joint"]
    for frame in (table, predictions):
        for column in ("video", "camera", "joint"):
            frame[column] = frame[column].astype(str)
    table = table.merge(predictions, on=keys, how="left")
    if table[[DEPLOYABLE, "visibility alone"]].isna().any().any():
        raise ValueError("Run analysis.detector first: held-out scores are missing.")
    scores = {
        "visibility alone": table["visibility alone"].to_numpy(),
        "joint prior only (joint, camera, exercise)": joint_prior(table),
        "visibility + joint (logistic regression)": logistic(table, ["visibility"] + JOINT_COLUMNS),
        "logistic regression without the joint (10 features)": logistic(table, BASE),
        "deployable logistic regression (18 features)": table[DEPLOYABLE].to_numpy(),
    }
    return table, scores


def ablation_rows(table, scores):
    coverage = float((table.visibility >= CUTOFF).mean())
    bad = (table.error > BAD).to_numpy()
    rows = []
    for name, score in scores.items():
        found = detector_scores(score, bad, table.error.to_numpy(float), table.subject.to_numpy(),
                                coverage, REPEATS, split_ties=True)
        rows.append({
            "method": name, "discarded": 1 - coverage,
            "auroc": found["auroc"], "auroc_low": found["auroc_low"], "auroc_high": found["auroc_high"],
            "let_through": 1 - found["recall"],
            "let_through_low": 1 - found["recall_high"], "let_through_high": 1 - found["recall_low"],
        })
    return pd.DataFrame(rows)


def within_joint(table, scores):
    """AUROC inside each joint, and the mean over joints, with subject intervals."""
    rows, draws = [], {}
    bad = (table.error > BAD).to_numpy()
    for name in ("visibility alone", "deployable logistic regression (18 features)"):
        per_joint = []
        for joint in JOINTS:
            part = (table.joint == joint).to_numpy()
            found = auroc_draws(scores[name][part], bad[part], table.subject.to_numpy()[part], REPEATS)
            per_joint.append(found)
            low, high = np.nanpercentile(found, [2.5, 97.5])
            rows.append({"method": name, "joint": joint, "rows": int(part.sum()),
                         "bad_share": bad[part].mean(), "auroc": auroc(scores[name][part], bad[part]),
                         "auroc_low": low, "auroc_high": high})
        mean_draws = np.nanmean(np.vstack(per_joint), axis=0)
        draws[name] = mean_draws
        low, high = np.nanpercentile(mean_draws, [2.5, 97.5])
        point = np.mean([r["auroc"] for r in rows if r["method"] == name])
        rows.append({"method": name, "joint": "mean over joints", "rows": int(len(table)),
                     "bad_share": bad.mean(), "auroc": point, "auroc_low": low, "auroc_high": high})
    return pd.DataFrame(rows)


def ci(row, metric, percent=False):
    if percent:
        return f"{row[metric]:.1%} ({row[metric + '_low']:.1%} to {row[metric + '_high']:.1%})"
    return f"{row[metric]:.3f} ({row[metric + '_low']:.3f} to {row[metric + '_high']:.3f})"


def report_lines(rows, joints):
    share = rows.discarded.iloc[0]
    lines = ["", "## Joint-identity ablation", "",
             "Made by `analysis/ablation.py`. Same folds and intervals as above. Equal data loss:",
             f"every method discards exactly {share:.1%} of frames (ties split proportionally).",
             "The joint prior uses the bad-frame rate of each joint, camera and exercise in the",
             "training subjects and nothing else.", "",
             "| Method | AUROC (95% CI) | Bad frames let through (95% CI) |", "|---|---|---|"]
    for _, row in rows.iterrows():
        lines.append(f"| {row.method} | {ci(row, 'auroc')} | {ci(row, 'let_through', True)} |")
    lines += ["", "### AUROC within each joint", "",
              "Each joint scored on its own, so knowing the joint can't help. The mean's interval",
              "uses the same subject draws for every joint.", "",
              "| Joint | Rows | Bad | Visibility alone | Deployable logistic regression |",
              "|---|---|---|---|---|"]
    by = joints.set_index(["method", "joint"])
    for joint in JOINTS + ["mean over joints"]:
        visibility = by.loc[("visibility alone", joint)]
        model = by.loc[("deployable logistic regression (18 features)", joint)]
        lines.append(f"| {joint} | {int(visibility.rows):,} | {visibility.bad_share:.1%} "
                     f"| {ci(visibility, 'auroc')} | {ci(model, 'auroc')} |")
    return lines


def main():
    table, scores = held_out_scores()
    rows = ablation_rows(table, scores)
    joints = within_joint(table, scores)
    rows.to_csv(OUT_DIR / "ablation.csv", index=False, float_format="%.4f")
    joints.to_csv(OUT_DIR / "within_joint.csv", index=False, float_format="%.4f")
    text = "\n".join(report_lines(rows, joints)) + "\n"
    (OUT_DIR / "ablation.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
