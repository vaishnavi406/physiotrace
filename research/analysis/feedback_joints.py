"""Per-joint check for Phase 6: can any single joint's DTW distance tell
incorrect reps from correct ones, on ground-truth (mocap) angles?

    python -m analysis.feedback_joints

Same references as analysis/feedback.py (each subject's most typical correct
rep per exercise, camera, side and view, on mocap angles), but the distance is
taken one joint at a time, to the nearest reference from another subject.
Writes results/rq3/feedback_joints.md and .csv: AUROC per exercise, camera
and joint (0.5 is chance). A diagnostic only: picking the best joint here
would use the test subjects, so it is not a fair classifier.
"""

import numpy as np
import pandas as pd

from analysis.feedback import CHUNK, GROUP, OUT_DIR, load, references, rep_curves
from dtw import batch_dtw
from mapping import JOINTS
from metrics import auroc

EXERCISES = {1: "arm abduction", 2: "arm VW", 3: "push-ups", 4: "leg abduction", 5: "lunge", 6: "squat"}


def main():
    table, units, _ = load()
    everything = np.ones(len(table), bool)
    curves, weights, present, _ = rep_curves(table.unit, table.joint_index, table.frame,
                                             table.angle_true.to_numpy(), everything)
    chosen = references(units, curves, weights, present, np.ones(len(units), bool))
    left, right = [], []
    for row in units.itertuples():
        for (subject, *group), ref in chosen.items():
            if subject != row.subject and tuple(group) == tuple(getattr(row, g) for g in GROUP):
                left.append(row.unit)
                right.append(ref)
    left, right = np.array(left), np.array(right)
    nearest = np.full((len(units), len(JOINTS)), np.inf)
    for j in range(len(JOINTS)):
        for start in range(0, len(left), CHUNK):
            part = slice(start, start + CHUNK)
            ok = present[left[part], j] & present[right[part], j]
            found = np.full(ok.shape, np.inf)
            found[ok] = batch_dtw(curves[left[part][ok], j], curves[right[part][ok], j])
            np.minimum.at(nearest[:, j], left[part], found)
    incorrect = ~units.correct.to_numpy()
    rows = []
    for (exercise, camera), part in units.groupby(["exercise", "camera"]):
        ids = part.unit.to_numpy()
        row = {"exercise": EXERCISES[exercise], "camera": camera}
        for j, joint in enumerate(JOINTS):
            ok = ids[np.isfinite(nearest[ids, j])]
            row[joint] = auroc(nearest[ok, j], incorrect[ok])
        rows.append(row)
    result = pd.DataFrame(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT_DIR / "feedback_joints.csv", index=False, float_format="%.4f")
    lines = ["# Per-joint DTW separability on mocap angles (Phase 6 diagnostic)", "",
             "Made by `python -m analysis.feedback_joints`. AUROC of one joint's distance to the",
             "nearest correct reference from another subject, for spotting incorrect reps.",
             "0.5 is chance; below 0.5 means incorrect reps are closer to the references.", "",
             "| Exercise | Camera | " + " | ".join(JOINTS) + " |", "|---|---|" + "---|" * len(JOINTS)]
    for row in rows:
        lines.append(f"| {row['exercise']} | {row['camera']} | "
                     + " | ".join(f"{row[j]:.2f}" for j in JOINTS) + " |")
    (OUT_DIR / "feedback_joints.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
