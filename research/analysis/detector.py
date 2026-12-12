"""RQ2: can a light detector find bad frames better than visibility alone? (Phase 4)

    python -m analysis.detector            # from research/, after features.py

Every model sees the same features and the same leave-one-subject-out splits.
Main comparison: the app's setup, 10 FPS and no presence. A bad frame has a
main error over 10° (Phase 3). Scores from the ten held-out subjects are pooled,
then AUROC, risk-coverage area and bad-frame recall at 80% of frames kept are
computed, each with a 95% interval from a bootstrap over subjects.

Writes results/rq2/rq2.md, results.csv, predictions are kept in cache/phase4/.
"""

import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from dataset import ROOT
from features import FEATURE_DIR, feature_names, path_for
from metrics import detector_scores

OUT_DIR = ROOT / "results" / "rq2"
BAD = 10
COVERAGE = 0.8
REPEATS = 1000
# Long-tailed features get log(1 + x) before scaling in the linear and neural models.
HEAVY = ["jitter", "angle_speed", "angle_acceleration", "speed_outlier", "acceleration_outlier",
         "jitter_mean", "jitter_std", "angle_speed_mean", "angle_speed_std"]


def log_heavy(names):
    columns = [i for i, name in enumerate(names) if name in HEAVY]

    def transform(values):
        values = np.array(values, dtype=float, copy=True)
        values[:, columns] = np.log1p(np.maximum(values[:, columns], 0))
        return values

    return FunctionTransformer(transform)


def make_model(name, names):
    if name == "logistic regression":
        return make_pipeline(log_heavy(names), StandardScaler(), LogisticRegression(max_iter=2000))
    if name == "random forest":
        return RandomForestClassifier(n_estimators=200, min_samples_leaf=20, max_samples=0.25,
                                      n_jobs=-1, random_state=0)
    if name == "gradient boosting":
        return LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=63, subsample=0.8,
                              subsample_freq=1, colsample_bytree=0.8, verbose=-1, random_state=0)
    if name == "MLP":
        # Early stopping holds back 10% of the training subjects' frames, never the test subject's.
        return make_pipeline(log_heavy(names), StandardScaler(), MLPClassifier(
            hidden_layer_sizes=(64, 32), batch_size=1024, max_iter=50, early_stopping=True,
            random_state=0))
    raise ValueError(name)


MODELS = ["logistic regression", "random forest", "gradient boosting", "MLP"]


def importance(name, model, names):
    if name == "logistic regression":
        return np.abs(model[-1].coef_[0])
    if name == "random forest":
        return model.feature_importances_
    if name == "gradient boosting":
        return model.booster_.feature_importance("gain")
    return None


def leave_one_subject_out(table, name, names):
    """Held-out scores for every row, plus timings and mean feature importance."""
    scores = np.zeros(len(table))
    values = table[names].to_numpy(np.float32)
    bad = (table.error > BAD).to_numpy()
    fit_seconds = predict_seconds = 0.0
    importances = []
    for subject in sorted(table.subject.unique()):
        test = (table.subject == subject).to_numpy()
        model = make_model(name, names)
        started = time.perf_counter()
        model.fit(values[~test], bad[~test])
        fit_seconds += time.perf_counter() - started
        started = time.perf_counter()
        scores[test] = model.predict_proba(values[test])[:, 1]
        predict_seconds += time.perf_counter() - started
        found = importance(name, model, names)
        if found is not None:
            importances.append(found / found.sum())
    timing = {"train_seconds": fit_seconds, "microseconds_per_frame": 1e6 * predict_seconds / len(table)}
    return scores, timing, (np.mean(importances, axis=0) if importances else None)


def evaluate(table, score):
    return detector_scores(score, (table.error > BAD).to_numpy(), table.error.to_numpy(float),
                           table.subject.to_numpy(), COVERAGE, REPEATS)


def compare(row, reference):
    """'better', 'worse' or 'no clear difference' from whether 95% intervals overlap."""
    verdicts = {}
    for metric, higher_is_better in (("auroc", True), ("aurc", False), ("recall", True)):
        low, high = row[f"{metric}_low"], row[f"{metric}_high"]
        ref_low, ref_high = reference[f"{metric}_low"], reference[f"{metric}_high"]
        if low > ref_high:
            verdicts[metric] = "better" if higher_is_better else "worse"
        elif high < ref_low:
            verdicts[metric] = "worse" if higher_is_better else "better"
        else:
            verdicts[metric] = "no clear difference"
    return verdicts


def run():
    table = pd.read_parquet(path_for(10))
    rows, predictions, importances = [], {"visibility alone": 1 - table.visibility.to_numpy()}, {}
    rows.append({"model": "visibility alone", "features": "visibility", "setup": "10 FPS, no presence",
                 "train_seconds": 0.0, "microseconds_per_frame": 0.0,
                 **evaluate(table, predictions["visibility alone"])})
    for windows in (False, True):
        names = feature_names(windows, presence=False)
        label = "with windows" if windows else "per-frame"
        for name in MODELS:
            started = time.perf_counter()
            score, timing, found = leave_one_subject_out(table, name, names)
            predictions[f"{name}, {label}"] = score
            if found is not None:
                importances[f"{name}, {label}"] = pd.Series(found, index=names)
            rows.append({"model": name, "features": label, "setup": "10 FPS, no presence",
                         **timing, **evaluate(table, score)})
            print(f"{name}, {label}: AUROC {rows[-1]['auroc']:.3f} "
                  f"({time.perf_counter() - started:.0f} s)", flush=True)
    return table, pd.DataFrame(rows), predictions, importances


def extra_row(results):
    """The best model again at 30 FPS with presence, scored on the same frames."""
    main = results[results.model != "visibility alone"]
    best = main.loc[main.auroc.idxmax()]
    windows = best.features == "with windows"
    names = feature_names(windows, presence=True)
    table = pd.read_parquet(path_for(30))
    score, timing, _ = leave_one_subject_out(table, best.model, names)
    same = (table.frame % 3 == 0).to_numpy()
    row = {"model": best.model, "features": best.features, "setup": "30 FPS, with presence",
           **timing, **evaluate(table[same], score[same])}
    return pd.DataFrame([row])


def interval(row, metric, digits=3, unit=""):
    return (f"{row[metric]:.{digits}f}{unit} "
            f"({row[metric + '_low']:.{digits}f} to {row[metric + '_high']:.{digits}f})")


def write_report(results):
    baseline = results.iloc[0]
    deployable = results[(results.model == "logistic regression")
                         & (results.features == "per-frame")].iloc[0]
    lines = ["# RQ2: a better bad-frame detector?", "",
             "Made by `analysis/detector.py`, `analysis/temporal.py` and `analysis/rq2_report.py`.", ""]
    lines += [
        "Leave one subject out: each model is trained on nine subjects and scores the",
        "tenth; the ten held-out sets are pooled. A bad frame has a main error over 10°.",
        f"Recall: share of bad frames removed when {COVERAGE:.0%} of frames are kept",
        "(the highest-scoring 20% removed). Risk-coverage area (AURC): mean error over",
        "every share kept; lower is better. Intervals: 95%, "
        f"{REPEATS:,} bootstrap draws of whole subjects.",
        "Verdicts compare 95% intervals: where they overlap, \"no clear difference\".",
        "Inference time is per frame-joint row, for the whole held-out set at once.",
        "",
        "| Model | Features | Setup | AUROC | AURC | Recall at 80% kept | vs visibility alone "
        "| vs deployable logistic regression | Train time (10 folds) | Inference |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for _, row in results.iterrows():
        versus = compare(row, baseline) if row.model != "visibility alone" else None
        versus_lr = compare(row, deployable)
        text = "baseline" if versus is None else ", ".join(f"{k}: {v}" for k, v in versus.items())
        text_lr = ", ".join(f"{k}: {v}" for k, v in versus_lr.items())
        if row is deployable or (row.model == "logistic regression" and row.features == "per-frame"
                                 and row.setup.startswith("10")):
            text_lr = "deployable"
        lines.append(
            f"| {row.model} | {row.features} | {row.setup} | {interval(row, 'auroc')} "
            f"| {interval(row, 'aurc', 2, '°')} | {interval(row, 'recall')} | {text} | {text_lr} "
            f"| {row.train_seconds:.0f} s | {row.microseconds_per_frame:.2f} µs |"
        )
    (OUT_DIR / "rq2.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot_importance(importances):
    figure, axes = plt.subplots(1, len(importances), figsize=(5 * len(importances), 7))
    for axis, (name, values) in zip(np.atleast_1d(axes), importances.items()):
        values = values.sort_values()
        axis.barh(values.index, values.to_numpy())
        axis.set_title(name, fontsize=10)
        axis.set_xlabel("share of importance")
    figure.tight_layout()
    figure.savefig(OUT_DIR / "feature_importance.png", dpi=110)
    plt.close(figure)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    table, results, predictions, importances = run()
    results = pd.concat([results, extra_row(results)], ignore_index=True)
    results.to_csv(OUT_DIR / "results.csv", index=False, float_format="%.4f")
    pd.DataFrame(predictions).assign(
        video=table.video, camera=table.camera, frame=table.frame, joint=table.joint,
        subject=table.subject, error=table.error,
    ).to_parquet(FEATURE_DIR / "predictions_10fps.parquet", index=False)
    write_report(results)
    plot_importance(importances)
    print((OUT_DIR / "rq2.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
