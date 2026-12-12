"""Horizontal body (push-ups) vs upright exercises on REHAB24-6 (Phase 5, part 2).

    python -m analysis.horizontal

Push-ups (Ex3) are the only REHAB24-6 exercise with the body horizontal. The
other five (arm abduction, arm VW, leg abduction, lunge, squat) are upright.
Uses the saved leave-one-subject-out predictions from Phase 4
(cache/phase4/predictions_10fps.parquet); nothing is retrained.

Push-ups are filmed side-on by c17 and head-on by c18, so besides all frames the
comparison is also made within one view: push-ups side-on vs upright exercises
side-on, and the same head-on. Half-profile recordings have no push-ups and are
only in the "all views" rows.

Confidence intervals: 95%, from 1,000 draws of whole subjects. Both groups use
the same draws, so the difference has its own interval.
"""

import numpy as np
import pandas as pd

from analysis.detector import BAD
from metrics import group_draws
from dataset import ROOT

PREDICTIONS = ROOT / "cache" / "phase4" / "predictions_10fps.parquet"
FEATURES = ROOT / "cache" / "phase4" / "features_10fps.parquet"
FRAMES = ROOT / "cache" / "phase2" / "frames.parquet"
OUT_DIR = ROOT / "results" / "rq4"
PUSH_UPS = 3
REPEATS = 1000
MODELS = {
    "visibility alone": "visibility alone",
    "logistic regression (deployed)": "logistic regression, per-frame",
    "random forest with windows (best in Phase 4)": "random forest, with windows",
}
VIEWS = {"all views": None, "side-on": "profile", "head-on": "front"}


def load():
    predictions = pd.read_parquet(PREDICTIONS)
    features = pd.read_parquet(FEATURES, columns=["video", "camera", "frame", "joint", "exercise", "rep"])
    keys = ["video", "camera", "frame", "joint"]
    if not predictions[keys].equals(features[keys]):
        raise ValueError("predictions and features are not in the same row order")
    predictions["exercise"] = features.exercise.to_numpy()
    predictions["rep"] = features.rep.to_numpy()
    # The view is per rep: some videos turn from front to half-profile part way.
    views = pd.read_parquet(FRAMES, columns=["video", "camera", "rep", "orientation"]).drop_duplicates()
    table = predictions.merge(views, on=["video", "camera", "rep"], how="left", validate="many_to_one")
    if table.orientation.isna().any():
        raise ValueError("some reps have no view")
    table["body"] = np.where(table.exercise == PUSH_UPS, "horizontal", "upright")
    return table


def interval(draws):
    low, high = np.nanpercentile(draws, [2.5, 97.5])
    return float(low), float(high)


def compare(rows):
    """One row per measure: horizontal, upright and their difference, with intervals."""
    bad = (rows.error > BAD).to_numpy()
    found = {name: group_draws(rows[column].to_numpy(float), bad, rows.subject.to_numpy(),
                               rows.body.to_numpy(), repeats=REPEATS)
             for name, column in MODELS.items()}
    measures = [("bad-frame rate (error > 10°)", "bad_rate", found["visibility alone"])]
    measures += [(f"AUROC, {name}", "auroc", result) for name, result in found.items()]
    lines = []
    for label, key, result in measures:
        h, u = result["horizontal"], result["upright"]
        lines.append({
            "measure": label,
            "horizontal": h[key], "horizontal_ci": interval(h[f"{key}_draws"]),
            "upright": u[key], "upright_ci": interval(u[f"{key}_draws"]),
            "difference": h[key] - u[key],
            "difference_ci": interval(h[f"{key}_draws"] - u[f"{key}_draws"]),
        })
    gain = {group: found["logistic regression (deployed)"][group]["auroc_draws"]
            - found["visibility alone"][group]["auroc_draws"] for group in ("horizontal", "upright")}
    point = {group: found["logistic regression (deployed)"][group]["auroc"]
             - found["visibility alone"][group]["auroc"] for group in ("horizontal", "upright")}
    lines.append({
        "measure": "AUROC gain, deployed LR minus visibility",
        "horizontal": point["horizontal"], "horizontal_ci": interval(gain["horizontal"]),
        "upright": point["upright"], "upright_ci": interval(gain["upright"]),
        "difference": point["horizontal"] - point["upright"],
        "difference_ci": interval(gain["horizontal"] - gain["upright"]),
    })
    return lines


def run(table):
    results = []
    for view, orientation in VIEWS.items():
        rows = table if orientation is None else table[table.orientation == orientation]
        counts = {body: (int((rows.body == body).sum()), rows.subject[rows.body == body].nunique())
                  for body in ("horizontal", "upright")}
        for line in compare(rows):
            results.append({"view": view,
                            "horizontal_frames": counts["horizontal"][0],
                            "horizontal_subjects": counts["horizontal"][1],
                            "upright_frames": counts["upright"][0],
                            "upright_subjects": counts["upright"][1], **line})
    return pd.DataFrame(results)


def verdict(low, high):
    """Plain reading of a difference interval."""
    if low > 0:
        return "higher when horizontal"
    if high < 0:
        return "lower when horizontal"
    return "no clear difference"


def write(results):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    flat = results.copy()
    for column in ("horizontal_ci", "upright_ci", "difference_ci"):
        flat[f"{column}_low"] = flat[column].map(lambda pair: pair[0])
        flat[f"{column}_high"] = flat[column].map(lambda pair: pair[1])
    flat.drop(columns=["horizontal_ci", "upright_ci", "difference_ci"]).to_csv(
        OUT_DIR / "rehab_horizontal.csv", index=False, float_format="%.4f")

    def cell(value, pair, percent=False):
        if percent:
            return f"{100 * value:.1f}% ({100 * pair[0]:.1f} to {100 * pair[1]:.1f})"
        return f"{value:.3f} ({pair[0]:.3f} to {pair[1]:.3f})"

    lines = [
        "# Horizontal (push-ups) vs upright exercises, REHAB24-6",
        "",
        "Made by `python -m analysis.horizontal` from the Phase 4 leave-one-subject-out",
        "predictions (10 FPS, no presence, nothing retrained). Horizontal = push-ups (Ex3);",
        "upright = the other five exercises. Error is the main bias-corrected joint-angle",
        f"error; a bad frame has error > {BAD}°. 95% intervals from {REPEATS} draws of whole",
        "subjects, shared by both groups, so the difference has its own interval. Where",
        "the difference interval includes 0 the table says \"no clear difference\".",
        "",
    ]
    for view, rows in results.groupby("view", sort=False):
        first = rows.iloc[0]
        lines += [
            f"## {view}",
            "",
            f"Horizontal: {first.horizontal_frames:,} joint-frames from {first.horizontal_subjects} "
            f"subjects. Upright: {first.upright_frames:,} joint-frames from {first.upright_subjects} subjects.",
            "",
            "| Measure | Horizontal | Upright | Difference (h - u) | Reading |",
            "|---|---|---|---|---|",
        ]
        for row in rows.itertuples():
            percent = row.measure.startswith("bad-frame")
            lines.append(f"| {row.measure} | {cell(row.horizontal, row.horizontal_ci, percent)} | "
                         f"{cell(row.upright, row.upright_ci, percent)} | "
                         f"{cell(row.difference, row.difference_ci, percent)} | {verdict(*row.difference_ci)} |")
        lines.append("")
    (OUT_DIR / "rehab_horizontal.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    results = run(load())
    write(results)
    print((OUT_DIR / "rehab_horizontal.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
