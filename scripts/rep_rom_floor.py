"""Ground-truth 2D range of motion per REHAB24-6 rep, to set a minimum ROM for counting.

Squats (Ex6) use the knees, arm abduction (Ex1) the shoulders, camera 17, reps with
correct motion capture only. Reads research/ data and code, changes nothing there.
Run with the research venv:  research/.venv/Scripts/python scripts/rep_rom_floor.py
"""
import csv
import sys
from pathlib import Path

import numpy as np

RESEARCH = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(RESEARCH))
from angles import angle  # noqa: E402
from mapping import truth_ids  # noqa: E402

DATA = RESEARCH / "data" / "rehab24-6"
JOINTS = {6: ("left_knee", "right_knee"), 1: ("left_shoulder", "right_shoulder")}


def main() -> None:
    rows = list(csv.DictReader(open(DATA / "Segmentation.csv"), delimiter=";"))
    joints2d, roms = {}, {}
    for r in rows:
        ex = int(r["exercise_id"])
        if ex not in JOINTS or r["mocap_erroneous"] == "1" or r["video_id"] == "PM_121":
            continue
        key = (r["video_id"], ex)
        if key not in joints2d:
            joints2d[key] = np.load(DATA / "2d_joints" / f"Ex{ex}" / f"{r['video_id']}-c17-30fps.npy")
        g = joints2d[key][int(r["first_frame"]):int(r["last_frame"]) + 1]
        sides = []
        for joint in JOINTS[ex]:
            a, b, c = (g[:, i, :2] for i in truth_ids(joint))
            values = angle(a, b, c)
            sides.append(float(np.nanmax(values) - np.nanmin(values)))
        roms.setdefault((ex, r["correctness"] == "1"), []).append(sides)
    for (ex, correct), v in sorted(roms.items()):
        v = np.array(v)
        print(f"Ex{ex} {'correct' if correct else 'incorrect'} reps: {len(v)}")
        for label, x in (("larger side", v.max(1)), ("smaller side", v.min(1)), ("mean of sides", v.mean(1))):
            print(f"  {label:13s} " + "  ".join(f"p{p}={np.percentile(x, p):.0f}" for p in (0, 1, 5, 50)))


if __name__ == "__main__":
    main()
