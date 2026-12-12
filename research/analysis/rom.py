"""Secondary analysis, added after Phase 6: range-of-motion (ROM) error per rep.

    python -m analysis.rom

Run after analysis.feedback (it reuses that script's cached per-fold detector
scores). For each rep view and joint, ROM = largest minus smallest angle over
the rep's kept frames (at least MIN_FRAMES of them). The error is the absolute
difference from the ROM of the mocap angles on the same rep's frames. A
constant offset between the two skeletons cancels in max minus min, so raw
angles are used.

Rows (10 FPS, the same usable frames as Phase 6):
- MediaPipe, all frames
- visibility >= 0.7: other frames removed first
- detector at equal data loss: frames flagged by the detector removed first.
  Each held-out subject's frames are scored by its fold's refit, which never
  saw that subject, with that fold's cutoff (same share of training frames
  dropped as visibility < 0.7). Strict leave one subject out.

The rows are compared on the rep-joints that every row can measure; each
row's share of rep-joints it cannot measure (too few kept frames) is given too.
Mean absolute ROM error, the share of rep-joints with ROM error > 10° and the
signed mean error (does MediaPipe over- or understate ROM), with
95% intervals from 1,000 draws of whole subjects, and each filtered row minus
all frames as a paired difference on the same draws.

Writes results/rq3/rom.md, rom.csv and rom_by_group.csv.
"""

import numpy as np
import pandas as pd

from analysis.feedback import (MIN_FRAMES, OUT_DIR, REPEATS, VISIBILITY_CUTOFF, detector_cutoffs, load,
                               nested_scores)
from mapping import JOINTS

BIG_ERROR = 10.0
ROWS = ["MediaPipe, all frames", "visibility >= 0.7", "detector, equal data loss"]
BASELINE = ROWS[0]
EXERCISES = {1: "arm abduction", 2: "arm VW", 3: "push-ups", 4: "leg abduction", 5: "lunge", 6: "squat"}


# ---------- pure helpers (tested) ----------

def rep_rom(unit, joint, values, keep, units):
    """(units, joints) max minus min over kept frames; NaN with fewer than MIN_FRAMES."""
    unit, joint = np.asarray(unit), np.asarray(joint)
    values, keep = np.asarray(values, float), np.asarray(keep, bool)
    cell = unit[keep] * len(JOINTS) + joint[keep]
    size = units * len(JOINTS)
    high = np.full(size, -np.inf)
    low = np.full(size, np.inf)
    np.maximum.at(high, cell, values[keep])
    np.minimum.at(low, cell, values[keep])
    count = np.bincount(cell, minlength=size)
    rom = np.where(count >= MIN_FRAMES, high - low, np.nan)
    return rom.reshape(units, len(JOINTS))


def subject_bootstrap(values, subject, repeats=REPEATS, seed=0):
    """Mean of values with a 95% interval from draws of whole subjects; also
    returns the per-draw means, so two measures on the same subjects can be
    compared draw by draw."""
    values = np.asarray(values, float)
    subjects, which = np.unique(subject, return_inverse=True)
    sums = np.bincount(which, weights=values, minlength=len(subjects))
    counts = np.bincount(which, minlength=len(subjects))
    rng = np.random.default_rng(seed)
    draws = np.empty(repeats)
    for index in range(repeats):
        times = np.bincount(rng.integers(len(subjects), size=len(subjects)), minlength=len(subjects))
        draws[index] = (times @ sums) / (times @ counts)
    low, high = np.percentile(draws, [2.5, 97.5])
    return float(values.mean()), float(low), float(high), draws


# ---------- analysis ----------

def kept_frames(table, folds, cuts):
    """Kept-frame mask per row. Detector frames: each subject scored by its own fold."""
    subject = table.subject.to_numpy()
    detector_keep = np.zeros(len(table), bool)
    for held, score in folds.items():
        rows = subject == held
        detector_keep[rows] = score[rows] < cuts[held]
    return {
        "MediaPipe, all frames": np.ones(len(table), bool),
        "visibility >= 0.7": table.visibility.to_numpy() >= VISIBILITY_CUTOFF,
        "detector, equal data loss": detector_keep,
    }


def summarize(errors, subject, missing, signed):
    """Rows of mean error, share above 10°, and paired differences from all frames."""
    rows = []
    base_mean = subject_bootstrap(errors[BASELINE], subject)
    base_big = subject_bootstrap(errors[BASELINE] > BIG_ERROR, subject)
    for name in ROWS:
        mean = subject_bootstrap(errors[name], subject)
        big = subject_bootstrap(errors[name] > BIG_ERROR, subject)
        bias = subject_bootstrap(signed[name], subject)
        row = {"signed_error": bias[0], "signed_error_low": bias[1], "signed_error_high": bias[2],"row": name, "rep_joints": len(errors[name]), "not_measurable": missing[name],
               "mean_error": mean[0], "mean_error_low": mean[1], "mean_error_high": mean[2],
               "over_10": big[0], "over_10_low": big[1], "over_10_high": big[2]}
        for key, own, base in (("mean_error", mean, base_mean), ("over_10", big, base_big)):
            difference = own[3] - base[3]
            row[f"{key}_vs_all"] = own[0] - base[0]
            row[f"{key}_vs_all_low"], row[f"{key}_vs_all_high"] = np.percentile(difference, [2.5, 97.5])
        rows.append(row)
    return rows


def run():
    table, units, names = load()
    folds = nested_scores(table, names)
    cuts, share = detector_cutoffs(table, folds)
    unit, joint = table.unit.to_numpy(), table.joint_index.to_numpy()
    truth = rep_rom(unit, joint, table.angle_true.to_numpy(), np.ones(len(table), bool), len(units))
    roms = {name: rep_rom(unit, joint, table.angle_mp.to_numpy(), keep, len(units))
            for name, keep in kept_frames(table, folds, cuts).items()}
    measurable = np.isfinite(truth)
    missing = {name: float(1 - np.isfinite(rom[measurable]).mean()) for name, rom in roms.items()}
    common = measurable & np.all([np.isfinite(rom) for rom in roms.values()], axis=0)
    unit_index, _ = np.nonzero(common)
    subject = units.subject.to_numpy()[unit_index]
    signed = {name: rom[common] - truth[common] for name, rom in roms.items()}
    errors = {name: np.abs(value) for name, value in signed.items()}
    overall = pd.DataFrame(summarize(errors, subject, missing, signed))
    groups = []
    for (exercise, camera), part in units.groupby(["exercise", "camera"]):
        inside = np.isin(unit_index, part.unit.to_numpy())
        group_missing = {}
        for name, rom in roms.items():
            cells = measurable[part.unit.to_numpy()]
            group_missing[name] = float(1 - np.isfinite(rom[part.unit.to_numpy()][cells]).mean())
        for row in summarize({k: v[inside] for k, v in errors.items()}, subject[inside], group_missing,
                             {k: v[inside] for k, v in signed.items()}):
            groups.append({"exercise": exercise, "camera": camera, **row})
    return overall, pd.DataFrame(groups), share, int(measurable.sum()), int(common.sum())


def interval(row, key, scale=1.0, unit=""):
    return (f"{scale * row[key]:.1f}{unit} ({scale * row[f'{key}_low']:.1f} to "
            f"{scale * row[f'{key}_high']:.1f})")


def versus(row, key, scale=1.0, unit=""):
    if row["row"] == BASELINE:
        return "(baseline)"
    low, high = row[f"{key}_vs_all_low"], row[f"{key}_vs_all_high"]
    reading = "lower" if high < 0 else "higher" if low > 0 else "no clear difference"
    return (f"{scale * row[f'{key}_vs_all']:+.1f}{unit} ({scale * low:+.1f} to {scale * high:+.1f}): "
            f"{reading}")


def write(overall, groups, share, measurable, common):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    overall.to_csv(OUT_DIR / "rom.csv", index=False, float_format="%.4f")
    groups.to_csv(OUT_DIR / "rom_by_group.csv", index=False, float_format="%.4f")
    lines = [
        "# Range-of-motion error per rep (secondary analysis, added after Phase 6)",
        "",
        "Made by `python -m analysis.rom`. ROM = largest minus smallest joint angle in a rep",
        f"(at least {MIN_FRAMES} kept frames). Error = |ROM from MediaPipe - ROM from mocap| on",
        "the same rep, per rep view and joint (8 joints). Strict leave one subject out: the",
        "detector rows use each held-out subject's own fold refit and cutoff (equal data",
        f"loss: {100 * share:.1f}% of frames, like visibility < 0.7). 10 FPS, Phase 6 frames.",
        "",
        f"Compared on the {common:,} rep-joints that every row can measure (of {measurable:,}",
        "with a mocap ROM). 95% intervals from 1,000 draws of whole subjects; the",
        "differences from all frames use the same draws.",
        "",
        "Signed error = mean of (MediaPipe ROM - mocap ROM): above 0, MediaPipe overstates",
        "the range of motion.",
        "",
        "| Row | Not measurable | Mean ROM error | vs all frames | ROM error > 10° | vs all frames | Signed error |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in overall.to_dict("records"):
        lines.append(f"| {row['row']} | {100 * row['not_measurable']:.1f}% | {interval(row, 'mean_error', unit='°')} | "
                     f"{versus(row, 'mean_error', unit='°')} | {interval(row, 'over_10', 100, '%')} | "
                     f"{versus(row, 'over_10', 100, ' points')} | {interval(row, 'signed_error', unit='°')} |")
    lines += ["", "## By exercise and camera", "",
              "| Exercise | Camera | Rep-joints | Row | Mean ROM error | vs all frames | ROM error > 10° | Signed error |",
              "|---|---|---|---|---|---|---|---|"]
    for row in groups.to_dict("records"):
        lines.append(f"| {EXERCISES[row['exercise']]} | {row['camera']} | {row['rep_joints']} | {row['row']} | "
                     f"{interval(row, 'mean_error', unit='°')} | {versus(row, 'mean_error', unit='°')} | "
                     f"{interval(row, 'over_10', 100, '%')} | {interval(row, 'signed_error', unit='°')} |")
    (OUT_DIR / "rom.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    write(*run())
    print((OUT_DIR / "rom.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
