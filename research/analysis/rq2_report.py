"""Combine the RQ2 results into one report (Phase 4).

    python -m analysis.rq2_report     # after analysis.detector and analysis.temporal

Reads results/rq2/results.csv (detector.py) and temporal.csv (temporal.py),
puts the temporal model with the main 10 FPS rows, and rewrites
results/rq2/rq2.md and all_results.csv.

It also adds a head-to-head at equal data loss: every method discards the same
share of frames as the visibility 0.7 cutoff (each its own highest-scoring
frames), and the table shows the share of bad frames each still lets through.
Written to results/rq2/equal_loss.csv as well. If analysis.ablation has been
run, its joint-identity ablation is added at the end.
"""

import numpy as np
import pandas as pd

from analysis.detector import BAD, OUT_DIR, REPEATS, write_report
from analysis.temporal import NAME as TEMPORAL, SCORES_PATH
from features import FEATURE_DIR, path_for
from metrics import detector_scores

CUTOFF = 0.7


def combine():
    results = pd.read_csv(OUT_DIR / "results.csv")
    temporal = pd.read_csv(OUT_DIR / "temporal.csv").drop(columns=["note"], errors="ignore")
    main = results[results.setup.str.startswith("10")]
    extra = results[~results.setup.str.startswith("10")]
    return pd.concat([main, temporal, extra], ignore_index=True)


def scores_table():
    """Held-out scores of every 10 FPS method, one column each, with labels."""
    keys = ["video", "camera", "frame", "joint"]
    table = pd.read_parquet(path_for(10), columns=keys + ["visibility", "subject", "error"])
    predictions = pd.read_parquet(FEATURE_DIR / "predictions_10fps.parquet").drop(
        columns=["subject", "error"], errors="ignore")
    temporal = pd.read_parquet(SCORES_PATH)
    for frame in (table, predictions, temporal):
        for column in ("video", "camera", "joint"):
            frame[column] = frame[column].astype(str)
    merged = table.merge(predictions.drop(columns=[TEMPORAL], errors="ignore"), on=keys, how="left")
    merged = merged.merge(temporal, on=keys, how="left")
    methods = [c for c in merged.columns if c not in keys + ["visibility", "subject", "error"]]
    missing = [m for m in methods if merged[m].isna().any()]
    if missing:
        raise ValueError(f"Missing scores for {missing}")
    return merged, methods


def equal_loss(merged, methods):
    """Bad frames let through when each method discards as many frames as the cutoff."""
    coverage = float((merged.visibility >= CUTOFF).mean())
    bad = (merged.error > BAD).to_numpy()
    rows = []
    for method in methods:
        found = detector_scores(merged[method].to_numpy(), bad, merged.error.to_numpy(float),
                                merged.subject.to_numpy(), coverage, REPEATS)
        rows.append({"method": method, "discarded": 1 - coverage,
                     "let_through": 1 - found["recall"],
                     "let_through_low": 1 - found["recall_high"],
                     "let_through_high": 1 - found["recall_low"]})
    result = pd.DataFrame(rows)
    baseline = result[result.method == "visibility alone"].iloc[0]

    def verdict(row):
        if row.method == "visibility alone":
            return "baseline"
        if row.let_through_high < baseline.let_through_low:
            return "lets through fewer"
        if row.let_through_low > baseline.let_through_high:
            return "lets through more"
        return "no clear difference"

    result["vs_visibility"] = result.apply(verdict, axis=1)
    return result


def equal_loss_lines(result):
    share = result.discarded.iloc[0]
    lines = ["", "## Head-to-head at equal data loss", "",
             f"Every method discards {share:.1%} of frames, the share the visibility "
             f"{CUTOFF} cutoff discards on these 10 FPS frames, each removing its own",
             "highest-scoring frames. Let through: share of all bad frames (> 10°) still kept.",
             f"Intervals: 95%, {REPEATS:,} bootstrap draws of whole subjects. Phase 3's 64.3% is",
             "the same cutoff on all 30 FPS frames.", "",
             "| Method | Bad frames let through (95% CI) | vs visibility alone |", "|---|---|---|"]
    for _, row in result.iterrows():
        lines.append(f"| {row.method} | {row.let_through:.1%} ({row.let_through_low:.1%} to "
                     f"{row.let_through_high:.1%}) | {row.vs_visibility} |")
    return lines


def main():
    combined = combine()
    combined.to_csv(OUT_DIR / "all_results.csv", index=False, float_format="%.4f")
    write_report(combined)
    main_rows = combined[combined.setup.str.startswith("10") & (combined.model != "visibility alone")]
    best = main_rows.loc[main_rows.auroc.idxmax()]
    extra = combined[~combined.setup.str.startswith("10")].iloc[0]
    merged, methods = scores_table()
    loss = equal_loss(merged, methods)
    loss.to_csv(OUT_DIR / "equal_loss.csv", index=False, float_format="%.4f")
    with open(OUT_DIR / "rq2.md", "a", encoding="utf-8") as file:
        file.write(f"\nHighest AUROC in the main comparison: {best.model}, {best.features}. "
                   f"The 30 FPS row uses {extra.model}, {extra.features}.\n")
        file.write("\n".join(equal_loss_lines(loss)) + "\n")
        ablation = OUT_DIR / "ablation.md"
        if ablation.exists():
            file.write(ablation.read_text(encoding="utf-8"))
    print((OUT_DIR / "rq2.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
