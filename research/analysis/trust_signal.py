"""Check of the rep-level trust signal the app ships (added after Phase 6).

    python -m analysis.trust_signal

Run after analysis.feedback (it reuses the per-fold detector refits). For each
rep view and joint, with all frames kept (no frame removal):
- ROM error = |MediaPipe ROM - mocap ROM|, as in analysis/rom.py; a bad
  rep-joint has ROM error > 10°.
- Trusted ratio = share of the rep-joint's frames the detector trusts (score
  below the threshold in models/detector.json, the app's rule). Each held-out
  subject's frames are scored by its own fold's refit, which never saw that
  subject (strict leave one subject out; only the 0.267 threshold comes from
  all subjects).
- Mean visibility of the rep-joint's frames (the triplet's minimum visibility
  per frame, as everywhere else), for comparison.

Reports the AUROC of (1 - trusted ratio) and of (1 - mean visibility) for
spotting bad rep-joints, overall and by exercise and camera, with 95%
intervals from 1,000 draws of whole subjects and the paired difference on the
same draws; and the ROM error of rep-joints in the lowest and highest quartile
of each signal. Many rep-joints share a trusted ratio of 1.0, so quartiles are
by value: at or below the 25th percentile, at or above the 75th; their sizes
are given.

Writes results/rq3/trust_signal.md, trust_signal.csv and trust_signal_quartiles.csv.
"""

import numpy as np
import pandas as pd

from analysis.feedback import OUT_DIR, REPEATS, load, nested_scores
from analysis.rom import BIG_ERROR, EXERCISES, rep_rom, subject_bootstrap
from config import detector_threshold
from mapping import JOINTS
from metrics import auroc, auroc_draws

SIGNALS = {"trusted ratio": "trusted_ratio", "mean visibility": "mean_visibility"}


def rep_joint_mean(unit, joint, values, units):
    """(units, joints) mean of values over each rep-joint's frames."""
    cell = np.asarray(unit) * len(JOINTS) + np.asarray(joint)
    size = units * len(JOINTS)
    sums = np.bincount(cell, weights=np.asarray(values, float), minlength=size)
    counts = np.bincount(cell, minlength=size)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (sums / counts).reshape(units, len(JOINTS))


def quartile_masks(values):
    """Lowest and highest quartile by value (ties at the edges stay in)."""
    low, high = np.percentile(values, [25, 75])
    return values <= low, values >= high


def build():
    table, units, names = load()
    folds = nested_scores(table, names)
    subject = table.subject.to_numpy()
    trusted = np.zeros(len(table), bool)
    for held, score in folds.items():
        rows = subject == held
        trusted[rows] = score[rows] < detector_threshold()
    unit, joint = table.unit.to_numpy(), table.joint_index.to_numpy()
    everything = np.ones(len(table), bool)
    truth = rep_rom(unit, joint, table.angle_true.to_numpy(), everything, len(units))
    found = rep_rom(unit, joint, table.angle_mp.to_numpy(), everything, len(units))
    ratio = rep_joint_mean(unit, joint, trusted, len(units))
    visibility = rep_joint_mean(unit, joint, table.visibility.to_numpy(), len(units))
    ok = np.isfinite(truth) & np.isfinite(found)
    unit_index, joint_index = np.nonzero(ok)
    info = units.iloc[unit_index]
    return pd.DataFrame({
        "subject": info.subject.to_numpy(), "exercise": info.exercise.to_numpy(),
        "camera": info.camera.to_numpy(), "joint": np.array(JOINTS)[joint_index],
        "rom_error": np.abs(found[ok] - truth[ok]),
        "trusted_ratio": ratio[ok], "mean_visibility": visibility[ok],
    })


def separation(rows):
    """AUROC per signal with subject intervals, and trusted ratio minus visibility."""
    bad = (rows.rom_error > BIG_ERROR).to_numpy()
    subject = rows.subject.to_numpy()
    result = {"rep_joints": len(rows), "bad_share": float(bad.mean())}
    draws = {}
    for label, column in SIGNALS.items():
        risk = 1 - rows[column].to_numpy()
        draws[label] = auroc_draws(risk, bad, subject, REPEATS)
        low, high = np.nanpercentile(draws[label], [2.5, 97.5])
        result[f"{column}_auroc"] = auroc(risk, bad)
        result[f"{column}_auroc_low"], result[f"{column}_auroc_high"] = float(low), float(high)
    difference = draws["trusted ratio"] - draws["mean visibility"]
    result["difference"] = result["trusted_ratio_auroc"] - result["mean_visibility_auroc"]
    result["difference_low"], result["difference_high"] = (float(v) for v in np.nanpercentile(difference, [2.5, 97.5]))
    return result


def quartiles(rows):
    """ROM error in the lowest and highest quartile of each signal."""
    subject = rows.subject.to_numpy()
    error = rows.rom_error.to_numpy()
    found = []
    for label, column in SIGNALS.items():
        lowest, highest = quartile_masks(rows[column].to_numpy())
        for name, mask in (("lowest quartile", lowest), ("highest quartile", highest)):
            mean = subject_bootstrap(error[mask], subject[mask])
            big = subject_bootstrap(error[mask] > BIG_ERROR, subject[mask])
            found.append({"signal": label, "quartile": name, "rep_joints": int(mask.sum()),
                          "share_of_all": float(mask.mean()),
                          "signal_min": float(rows[column][mask].min()),
                          "signal_max": float(rows[column][mask].max()),
                          "mean_error": mean[0], "mean_error_low": mean[1], "mean_error_high": mean[2],
                          "over_10": big[0], "over_10_low": big[1], "over_10_high": big[2]})
    return pd.DataFrame(found)


def verdict(low, high):
    if low > 0:
        return "trusted ratio better"
    if high < 0:
        return "visibility better"
    return "no clear difference"


def write(overall, groups, quarters):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame([{"exercise": "all", "camera": "all", **overall}, *groups])
    table.to_csv(OUT_DIR / "trust_signal.csv", index=False, float_format="%.4f")
    quarters.to_csv(OUT_DIR / "trust_signal_quartiles.csv", index=False, float_format="%.4f")

    def auc(row, column):
        return f"{row[f'{column}_auroc']:.3f} ({row[f'{column}_auroc_low']:.3f} to {row[f'{column}_auroc_high']:.3f})"

    lines = [
        "# Does the rep-level trust signal predict ROM error? (added after Phase 6)",
        "",
        "Made by `python -m analysis.trust_signal`. All frames kept. Bad rep-joint = ROM error",
        f"> {BIG_ERROR:.0f}° against mocap. Trusted ratio = share of the rep-joint's frames with",
        f"detector score below {detector_threshold():.3f} (the app's rule), each subject scored by",
        "its own fold's refit (strict leave one subject out). AUROC of (1 - signal) for",
        "spotting bad rep-joints; 95% intervals from 1,000 draws of whole subjects, and the",
        "difference on the same draws.",
        "",
        "| Exercise | Camera | Rep-joints | Bad | Trusted ratio AUROC | Mean visibility AUROC | Difference | Reading |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in table.to_dict("records"):
        name = row["exercise"] if row["exercise"] == "all" else EXERCISES[row["exercise"]]
        lines.append(f"| {name} | {row['camera']} | {row['rep_joints']:,} | {100 * row['bad_share']:.1f}% | "
                     f"{auc(row, 'trusted_ratio')} | {auc(row, 'mean_visibility')} | "
                     f"{row['difference']:+.3f} ({row['difference_low']:+.3f} to {row['difference_high']:+.3f}) | "
                     f"{verdict(row['difference_low'], row['difference_high'])} |")
    lines += ["", "## ROM error by quartile of each signal (all rep-joints)", "",
              "Quartiles by value: ties at the edge stay in, so a quartile can hold more than",
              "a quarter of the rep-joints.", "",
              "| Signal | Quartile | Rep-joints (share) | Signal range | Mean ROM error | ROM error > 10° |",
              "|---|---|---|---|---|---|"]
    for row in quarters.to_dict("records"):
        lines.append(f"| {row['signal']} | {row['quartile']} | {row['rep_joints']:,} ({100 * row['share_of_all']:.0f}%) | "
                     f"{row['signal_min']:.2f} to {row['signal_max']:.2f} | "
                     f"{row['mean_error']:.1f}° ({row['mean_error_low']:.1f} to {row['mean_error_high']:.1f}) | "
                     f"{100 * row['over_10']:.1f}% ({100 * row['over_10_low']:.1f} to {100 * row['over_10_high']:.1f}) |")
    (OUT_DIR / "trust_signal.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    rows = build()
    overall = separation(rows)
    groups = [{"exercise": exercise, "camera": camera, **separation(part)}
              for (exercise, camera), part in rows.groupby(["exercise", "camera"])]
    write(overall, groups, quartiles(rows))
    print((OUT_DIR / "trust_signal.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
