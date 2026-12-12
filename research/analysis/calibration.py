"""RQ1: does MediaPipe visibility predict per-frame joint-angle error? (Phase 3)

    python -m analysis.calibration      # from research/, after build_table.py

Uses the usable rep frames of cache/phase2/frames.parquet: one row per video,
camera, frame and joint. Visibility is the lowest of the joint's three
landmarks. A bad frame has an error over 10° (5° and 15° as checks).

Errors (decision 3):
- error: main. Bias for the same joint, camera and exercise removed, learned
  from the other subjects only.
- error_video: sensitivity. The video's own median bias removed.
- error_raw: secondary. Nothing removed.

Writes CSV and markdown tables and figures to results/rq1/.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from build_table import TABLE_PATH
from dataset import ROOT
from metrics import auroc, bootstrap_auroc, cutoff_result, risk_coverage, risk_coverage_area, spearman

OUT_DIR = ROOT / "results" / "rq1"
ERRORS = {"error": "main", "error_video": "per-video bias", "error_raw": "raw"}
THRESHOLDS = (5, 10, 15)
BAD = 10
CUTOFFS = (0.3, 0.5, 0.7, 0.9)
REPEATS = 1000


def load():
    columns = ["video", "camera", "subject", "exercise", "joint", "rep", "frame", "orientation",
               "lights_on", "extra_person", "visibility", "wrong_person", "usable", *ERRORS]
    table = pd.read_parquet(TABLE_PATH, columns=columns)
    return table[table.usable].reset_index(drop=True)


def populations(table):
    """The frame sets every key result is given for."""
    return {
        "all": table,
        "without wrong-person frames": table[~table.wrong_person],
        "without multi-person reps": table[table.extra_person == 0],
    }


def summary(rows, error, threshold=BAD, interval=False):
    """Frames, bad share, Spearman, AUROC and risk-coverage areas for one set."""
    values = rows[error].to_numpy(float)
    visibility = rows.visibility.to_numpy(float)
    bad = values > threshold
    risk = 1 - visibility
    result = {
        "frames": len(rows),
        "bad_share": bad.mean(),
        "spearman": spearman(visibility, values),
        "auroc": auroc(risk, bad),
    }
    if interval:
        low, high = bootstrap_auroc(risk, bad, rows.subject.to_numpy(), REPEATS)
        result.update(auroc_low=low, auroc_high=high)
        result["aurc_visibility"] = risk_coverage_area(risk, values)
        result["aurc_best"] = risk_coverage_area(values, values)
        result["aurc_random"] = values.mean()
    return result


def by_camera(table):
    return [("both", table)] + [(c, g) for c, g in table.groupby("camera", observed=True)]


def key_results(table):
    rows = []
    for population, frames in populations(table).items():
        for error, label in ERRORS.items():
            for camera, part in by_camera(frames):
                result = summary(part, error, interval=True)
                rows.append({"population": population, "error": label, "camera": camera, **result})
    return pd.DataFrame(rows)


def group_results(table, error="error"):
    """Spearman and AUROC split by one factor at a time."""
    factors = {
        "camera": table.camera.astype(str),
        "joint": table.joint.astype(str),
        "exercise": "Ex" + table.exercise.astype(str),
        "camera and exercise": table.camera.astype(str) + " Ex" + table.exercise.astype(str),
        "camera and joint": table.camera.astype(str) + " " + table.joint.astype(str),
        "facing the camera": table.orientation.astype(str),
        "lighting": np.where(table.lights_on, "normal", "dim"),
        "subject": "subject " + table.subject.astype(str),
    }
    rows = []
    for factor, labels in factors.items():
        for label, part in table.groupby(labels, sort=True):
            rows.append({"factor": factor, "group": label, **summary(part, error)})
    return pd.DataFrame(rows)


def threshold_results(table):
    rows = []
    for error in ("error", "error_video"):
        for threshold in THRESHOLDS:
            for camera, part in by_camera(table):
                result = summary(part, error, threshold)
                rows.append({"error": ERRORS[error], "threshold": threshold, "camera": camera,
                             "bad_share": result["bad_share"], "auroc": result["auroc"]})
    return pd.DataFrame(rows)


def cutoff_results(table):
    rows = []
    for population in ("all", "without wrong-person frames"):
        frames = populations(table)[population]
        for error in ("error", "error_video"):
            for camera, part in by_camera(frames):
                values = part[error].to_numpy(float)
                visibility = part.visibility.to_numpy(float)
                bad = values > BAD
                for cutoff in (0.0, *CUTOFFS):
                    rows.append({"population": population, "error": ERRORS[error], "camera": camera,
                                 "cutoff": cutoff, **cutoff_result(visibility, values, bad, cutoff)})
    return pd.DataFrame(rows)


def category_results(table):
    """Wrong-person frames as their own category, next to bad and good frames."""
    category = np.where(table.wrong_person, "wrong person",
                        np.where(table.error > BAD, "bad (tracking error)", "good"))
    rows = []
    for camera, part in by_camera(table.assign(category=category)):
        for name in ("good", "bad (tracking error)", "wrong person"):
            rows_in = part[part.category == name]
            rows.append({
                "camera": camera, "category": name, "frames": len(rows_in),
                "share": len(rows_in) / len(part),
                "median_visibility": rows_in.visibility.median() if len(rows_in) else np.nan,
                "median_error": rows_in.error.median() if len(rows_in) else np.nan,
            })
    return pd.DataFrame(rows)


def percent(value):
    return f"{100 * value:.1f}%"


def markdown(frame, formats):
    header = "| " + " | ".join(formats) + " |"
    lines = [header, "|" + "---|" * len(formats)]
    for _, row in frame.iterrows():
        lines.append("| " + " | ".join(f(row) for f in formats.values()) + " |")
    return lines


def write_report(key, groups, thresholds, cutoffs, categories):
    lines = ["# RQ1: is MediaPipe visibility honest?", "", "Made by `analysis/calibration.py`."]
    lines += [
        "",
        "Usable rep frames only, one row per frame and joint. Visibility is the lowest of",
        "the joint's three landmarks. A bad frame has an angle error over 10°.",
        "Spearman is between visibility and error (negative means low visibility goes",
        "with high error). AUROC is for 1 - visibility finding bad frames (0.5 is chance).",
        "Risk-coverage area (AURC) is the mean error averaged over every share of frames",
        "kept, keeping the most visible first; lower is better. Best: sorted by the true",
        "error. Random: no sorting, the mean error.",
        f"AUROC intervals: 95%, {REPEATS:,} bootstrap draws of whole subjects.",
        "",
        "Errors: **main** removes each joint, camera and exercise's bias, learned from",
        "the other subjects. **per-video bias** (sensitivity) removes the video's own",
        "median. **raw** removes nothing.",
        "",
        "## Key results",
        "",
    ]
    lines += markdown(key, {
        "Frames": lambda r: r.population,
        "Error": lambda r: r.error,
        "Camera": lambda r: r.camera,
        "Rows": lambda r: f"{r.frames:,}",
        "Bad (>10°)": lambda r: percent(r.bad_share),
        "Spearman": lambda r: f"{r.spearman:.3f}",
        "AUROC (95% CI)": lambda r: f"{r.auroc:.3f} ({r.auroc_low:.3f} to {r.auroc_high:.3f})",
        "AURC visibility": lambda r: f"{r.aurc_visibility:.2f}°",
        "AURC best": lambda r: f"{r.aurc_best:.2f}°",
        "AURC random": lambda r: f"{r.aurc_random:.2f}°",
    })
    lines += ["", "## Common visibility cutoffs", "",
              "A frame is kept if its visibility is at least the cutoff. Cutoff 0 keeps",
              "everything. Bad caught: share of all bad frames that the cutoff removes.",
              "Bad frames kept: share of all bad frames that get through (100% - bad caught).",
              "Bad among kept: share of the kept frames that are bad.", ""]
    lines += markdown(cutoffs, {
        "Frames": lambda r: r.population,
        "Error": lambda r: r.error,
        "Camera": lambda r: r.camera,
        "Cutoff": lambda r: f"{r.cutoff:.1f}",
        "Kept": lambda r: percent(r.kept),
        "Bad caught": lambda r: percent(r.bad_caught),
        "Bad frames kept": lambda r: percent(r.bad_kept),
        "Mean error kept": lambda r: f"{r.mean_error_kept:.2f}°",
        "Bad among kept": lambda r: percent(r.bad_share_kept),
    })
    lines += ["", "## Bad-frame threshold", ""]
    lines += markdown(thresholds, {
        "Error": lambda r: r.error,
        "Threshold": lambda r: f"{r.threshold}°",
        "Camera": lambda r: r.camera,
        "Bad": lambda r: percent(r.bad_share),
        "AUROC": lambda r: f"{r.auroc:.3f}",
    })
    lines += ["", "## Wrong-person frames as their own category", "",
              "Main error. Bad and good frames here exclude wrong-person frames.", ""]
    lines += markdown(categories, {
        "Camera": lambda r: r.camera,
        "Category": lambda r: r.category,
        "Rows": lambda r: f"{r.frames:,}",
        "Share": lambda r: f"{100 * r.share:.2f}%",
        "Median visibility": lambda r: "none" if np.isnan(r.median_visibility) else f"{r.median_visibility:.3f}",
        "Median error": lambda r: "none" if np.isnan(r.median_error) else f"{r.median_error:.1f}°",
    })
    lines += ["", "## By group (main error, all frames)", ""]
    lines += markdown(groups, {
        "Split by": lambda r: r.factor,
        "Group": lambda r: r.group,
        "Rows": lambda r: f"{r.frames:,}",
        "Bad (>10°)": lambda r: percent(r.bad_share),
        "Spearman": lambda r: f"{r.spearman:.3f}",
        "AUROC": lambda r: f"{r.auroc:.3f}",
    })
    (OUT_DIR / "rq1.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot_risk_coverage(table):
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for axis, (camera, part) in zip(axes, by_camera(table)[1:]):
        values = part.error.to_numpy(float)
        coverage, risk = risk_coverage(1 - part.visibility.to_numpy(float), values)
        best_coverage, best_risk = risk_coverage(values, values)
        axis.plot(coverage, risk, "-", color="#1f77b4", label="remove lowest visibility first")
        axis.plot(best_coverage, best_risk, "--", color="#d62728",
                  label="oracle: remove truly worst frames first")
        axis.axhline(values.mean(), color="0.4", linestyle=":", label="random removal")
        # The gap visibility leaves between itself and the oracle.
        axis.fill_between(coverage, np.interp(coverage, best_coverage, best_risk), risk,
                          color="#1f77b4", alpha=0.12, label="gap to the oracle")
        axis.set_title(f"{camera}: mean error of the frames kept")
        axis.set_xlabel("share of frames kept")
        axis.set_xlim(0, 1)
    axes[0].set_ylabel("mean error (°), main")
    axes[0].legend()
    figure.tight_layout()
    figure.savefig(OUT_DIR / "risk_coverage.png", dpi=120)
    plt.close(figure)


def plot_error_by_visibility(table):
    edges = np.array([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0001])
    figure, axis = plt.subplots(figsize=(8, 4.5))
    for camera, part in by_camera(table)[1:]:
        bins = np.digitize(part.visibility, edges) - 1
        grouped = part.error.groupby(bins)
        middle = [(edges[b] + min(edges[b + 1], 1)) / 2 for b in grouped.median().index]
        axis.plot(middle, grouped.median(), "o-", label=f"{camera} median")
        axis.plot(middle, grouped.quantile(0.9), "o--", label=f"{camera} 90th percentile")
    axis.axhline(BAD, color="0.5", linestyle=":", label="bad frame (10°)")
    axis.set_xlabel("visibility (lowest of the joint's three landmarks)")
    axis.set_ylabel("angle error (°), main")
    axis.legend()
    figure.tight_layout()
    figure.savefig(OUT_DIR / "error_by_visibility.png", dpi=120)
    plt.close(figure)


def main():
    table = load()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = {
        "key": key_results(table),
        "groups": group_results(table),
        "thresholds": threshold_results(table),
        "cutoffs": cutoff_results(table),
        "categories": category_results(table),
    }
    for name, frame in results.items():
        frame.to_csv(OUT_DIR / f"{name}.csv", index=False, float_format="%.4f")
    write_report(**results)
    plot_risk_coverage(table)
    plot_error_by_visibility(table)
    print((OUT_DIR / "rq1.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
