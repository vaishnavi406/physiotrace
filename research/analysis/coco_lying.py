"""Lying vs upright on COCO: a small supplementary stress test (Phase 5, part 1).

    python -m coco.select && python -m coco.sample && python -m coco.run_pose
    python -m analysis.coco_lying

COCO photos are a proxy for lying-down exercise, not rehab video: the people are
not exercising, the labels are human-clicked, and each photo is a single frame.
So this tests only (a) MediaPipe visibility and (b) a logistic regression on the
per-frame features (no rep medians, no neighbouring frames), retrained on
REHAB24-6. The full temporal detector (models/detector.json) is NOT run here.

Measures, lying vs upright, each with a 95% interval from 1,000 draws of whole
images (both groups share the draws, so the difference gets its own interval):
- no pose found: MediaPipe returns no person for the crop (per person)
- bad-joint rate: angle error > 10° (per joint with all three keypoints v = 2);
  15° is repeated as a sensitivity check
- AUROC of 1 - visibility, and of the per-frame LR, for spotting bad joints
"""

import pickle

import numpy as np
import pandas as pd

from analysis.detector import BAD, make_model
from coco.joints import PER_FRAME, joint_rows
from coco.run_pose import LANDMARKS_PATH
from coco.sample import SAMPLE_PATH
from dataset import ROOT
from features import path_for
from metrics import auroc, bootstrap_auroc, group_draws

OUT_DIR = ROOT / "results" / "rq4"
REPEATS = 1000
# 10° is the main cutoff; 15° is a sensitivity check, because COCO keypoints are
# human-clicked and carry more label noise than motion capture.
CUTOFFS = (BAD, 15)
SETS = {
    "all verified lying (140)": lambda table: np.ones(len(table), bool),
    "without board-in-water": lambda table: table.board_in_water.to_numpy() == 0,
    "legs within 30° (stricter rule)": lambda table: table.partner_legs_within_30.to_numpy(bool),
}


def load():
    sample = pd.read_parquet(SAMPLE_PATH)
    found = pickle.loads(LANDMARKS_PATH.read_bytes())
    missing = set(sample.annotation_id) - set(found)
    if missing:
        raise ValueError(f"run coco.run_pose first: {len(missing)} people have no result")
    sample["no_pose"] = [found[int(i)] is None for i in sample.annotation_id]
    joints = []
    for row in sample.itertuples():
        landmarks = found[int(row.annotation_id)]
        if landmarks is None:
            continue
        for joint in joint_rows(row.annotation, landmarks, row.image_width, row.image_height):
            joints.append({"annotation_id": row.annotation_id, "image_id": row.image_id,
                           "group": row.group, "board_in_water": row.board_in_water,
                           "partner_legs_within_30": row.partner_legs_within_30, **joint})
    return sample, pd.DataFrame(joints)


def rehab_per_frame_lr():
    """Leave-one-subject-out AUROC on REHAB24-6, then the model fit on all subjects."""
    table = pd.read_parquet(path_for(10))
    values = table[PER_FRAME].to_numpy(np.float32)
    bad = (table.error > BAD).to_numpy()
    scores = np.zeros(len(table))
    for subject in sorted(table.subject.unique()):
        test = (table.subject == subject).to_numpy()
        model = make_model("logistic regression", PER_FRAME).fit(values[~test], bad[~test])
        scores[test] = model.predict_proba(values[test])[:, 1]
    subject = table.subject.to_numpy()
    risk = 1 - table.visibility.to_numpy(float)
    check = {
        "per-frame LR": (auroc(scores, bad), bootstrap_auroc(scores, bad, subject, REPEATS)),
        "visibility alone": (auroc(risk, bad), bootstrap_auroc(risk, bad, subject, REPEATS)),
    }
    return make_model("logistic regression", PER_FRAME).fit(values, bad), check


def interval(draws):
    low, high = np.nanpercentile(draws, [2.5, 97.5])
    return float(low), float(high)


def difference_rows(score, bad, image, group, measure, key):
    result = group_draws(score, bad, image, group, repeats=REPEATS)
    lying, upright = result["lying"], result["upright"]
    return {
        "measure": measure,
        "lying": lying[key], "lying_ci": interval(lying[f"{key}_draws"]),
        "upright": upright[key], "upright_ci": interval(upright[f"{key}_draws"]),
        "difference": lying[key] - upright[key],
        "difference_ci": interval(lying[f"{key}_draws"] - upright[f"{key}_draws"]),
    }


def run(sample, joints, model):
    joints["lr_score"] = model.predict_proba(joints[PER_FRAME].to_numpy(np.float32))[:, 1]
    results = []
    for cutoff in CUTOFFS:
        for name, choose in SETS.items():
            results += compare_set(sample[choose(sample)], joints[choose(joints)], name, cutoff)
    return pd.DataFrame(results)


def compare_set(people, rows, name, cutoff):
    """Lying vs upright measures for one set of people at one bad-joint cutoff."""
    bad = (rows.error > cutoff).to_numpy()
    counts = {
        "lying_people": int((people.group == "lying").sum()),
        "upright_people": int((people.group == "upright").sum()),
        "lying_joints": int((rows.group == "lying").sum()),
        "upright_joints": int((rows.group == "upright").sum()),
    }
    measures = [] if cutoff != BAD else [
        difference_rows(np.zeros(len(people)), people.no_pose.to_numpy(), people.image_id.to_numpy(),
                        people.group.to_numpy(), "no pose found (share of people)", "bad_rate"),
    ]
    measures += [
        difference_rows(rows.error.to_numpy(), bad, rows.image_id.to_numpy(), rows.group.to_numpy(),
                        f"bad-joint rate (error > {cutoff}°)", "bad_rate"),
        difference_rows(1 - rows.visibility.to_numpy(), bad, rows.image_id.to_numpy(),
                        rows.group.to_numpy(), "AUROC, visibility alone", "auroc"),
        difference_rows(rows.lr_score.to_numpy(), bad, rows.image_id.to_numpy(),
                        rows.group.to_numpy(), "AUROC, per-frame LR", "auroc"),
    ]
    return [{"cutoff": cutoff, "set": name, **counts, **measure} for measure in measures]


def verdict(low, high):
    if low > 0:
        return "higher when lying"
    if high < 0:
        return "lower when lying"
    return "no clear difference"


def write(results, check, joints):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    flat = results.copy()
    for column in ("lying_ci", "upright_ci", "difference_ci"):
        flat[f"{column}_low"] = flat[column].map(lambda pair: pair[0])
        flat[f"{column}_high"] = flat[column].map(lambda pair: pair[1])
    flat.drop(columns=["lying_ci", "upright_ci", "difference_ci"]).to_csv(
        OUT_DIR / "coco.csv", index=False, float_format="%.4f")

    def cell(value, pair, percent=False):
        if percent:
            return f"{100 * value:.1f}% ({100 * pair[0]:.1f} to {100 * pair[1]:.1f})"
        return f"{value:.3f} ({pair[0]:.3f} to {pair[1]:.3f})"

    lr, vis = check["per-frame LR"], check["visibility alone"]
    lines = [
        "# Lying vs upright on COCO (supplementary proxy test)",
        "",
        "Made by `python -m analysis.coco_lying`. COCO photos stand in for lying-down",
        "exercise: the people are not exercising, the keypoints are human-clicked (not",
        "motion capture), and each person is one still frame. Treat this as a stress test",
        "of MediaPipe on lying bodies, not a rehab result.",
        "",
        "Lying: the torso <= 30° and legs <= 45° rule, then checked by eye (coco/verified_lying.csv).",
        "Upright: 3 size-matched upright people per lying person (fixed seed). The",
        "board-in-water people (surfers lying on boards) are a subgroup of the lying set; the",
        "stricter rule keeps lying people whose legs are within 30° of horizontal. Each",
        "subset keeps its own size-matched upright partners.",
        "",
        f"Error: plain absolute joint-angle difference (no bias correction), only for joints",
        f"whose three COCO keypoints are all labelled visible (v = 2). Bad joint: error > {BAD}°",
        "(main). Because the labels are human-clicked, the tables are repeated at 15° as a",
        "sensitivity check.",
        f"95% intervals from {REPEATS} draws of whole images, shared by both groups.",
        "",
        "The per-frame LR uses visibility, left/right segment asymmetry, distance from the",
        "image border and the joint, the only Phase 4 features a single photo has. On",
        "REHAB24-6 (leave one subject out, 10 FPS) its AUROC is "
        f"{lr[0]:.3f} ({lr[1][0]:.3f} to {lr[1][1]:.3f}), against {vis[0]:.3f} "
        f"({vis[1][0]:.3f} to {vis[1][1]:.3f}) for visibility alone. It is then fit on all "
        "REHAB24-6 subjects and applied to COCO unchanged. The full temporal detector",
        "(models/detector.json) is not evaluated on lying poses.",
        "",
    ]
    for (cutoff, name), rows in results.groupby(["cutoff", "set"], sort=False):
        first = rows.iloc[0]
        kind = "main" if cutoff == BAD else "sensitivity check"
        lines += [
            f"## {name}, bad joint = error > {cutoff}° ({kind})",
            "",
            f"Lying: {first.lying_people} people, {first.lying_joints} scored joints. "
            f"Upright: {first.upright_people} people, {first.upright_joints} scored joints.",
            "",
            "| Measure | Lying | Upright | Difference (lying - upright) | Reading |",
            "|---|---|---|---|---|",
        ]
        for row in rows.itertuples():
            percent = row.measure.startswith(("no pose", "bad-joint"))
            lines.append(f"| {row.measure} | {cell(row.lying, row.lying_ci, percent)} | "
                         f"{cell(row.upright, row.upright_ci, percent)} | "
                         f"{cell(row.difference, row.difference_ci, percent)} | "
                         f"{verdict(*row.difference_ci)} |")
        lines.append("")
    by_joint = joints.groupby(["group", "joint"]).error.agg(
        joints="size", bad_rate=lambda e: (e > BAD).mean()).unstack(0)
    lines += [f"## Bad-joint rate (error > {BAD}°) by joint, all verified lying", "",
              "| Joint | Lying joints | Lying bad | Upright joints | Upright bad |", "|---|---|---|---|---|"]
    for joint, row in by_joint.iterrows():
        lines.append(f"| {joint} | {int(row[('joints', 'lying')])} | {100 * row[('bad_rate', 'lying')]:.1f}% | "
                     f"{int(row[('joints', 'upright')])} | {100 * row[('bad_rate', 'upright')]:.1f}% |")
    (OUT_DIR / "coco.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    sample, joints = load()
    model, check = rehab_per_frame_lr()
    results = run(sample, joints, model)
    write(results, check, joints)
    print((OUT_DIR / "coco.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
