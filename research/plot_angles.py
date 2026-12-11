"""Sanity plots: MediaPipe angle against the ground truth over time (Phase 2).

    python plot_angles.py      # run after build_table.py

Picks three videos at random (fixed seed) and saves one figure per video to
results/phase2/angles_<video>-<camera>.png, with all eight joints. Frames
left out of the statistics (undefined angle or no pose) are shaded.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from build_table import OUT_DIR, TABLE_PATH
from mapping import JOINTS

COUNT = 3
SEED = 2


def pick_videos(table, count=COUNT, seed=SEED):
    names = table[["video", "camera"]].drop_duplicates().astype(str)
    names = sorted(map(tuple, names.to_numpy()))
    rng = np.random.default_rng(seed)
    return [names[i] for i in sorted(rng.choice(len(names), size=count, replace=False))]


def plot(rows, title, path):
    figure, axes = plt.subplots(4, 2, figsize=(14, 12), sharex=True)
    for joint, axis in zip(JOINTS, axes.T.flatten()):
        part = rows[rows.joint == joint].sort_values("frame")
        frame = part.frame.to_numpy()
        # Break the lines between reps.
        gap = np.r_[False, np.diff(frame) > 1]
        for column, colour, label in (("angle_true", "#2a9d8f", "ground truth"),
                                      ("angle_mp", "#e76f51", "MediaPipe")):
            values = part[column].to_numpy(float).copy()
            values[gap] = np.nan
            axis.plot(frame, values, color=colour, linewidth=1, label=label)
        for left_out in frame[~part.usable.to_numpy()]:
            axis.axvspan(left_out - 0.5, left_out + 0.5, color="0.85", linewidth=0)
        median = part.loc[part.usable, "error"].median()
        axis.set_title(f"{joint.replace('_', ' ')}: median error {median:.1f}°", fontsize=10)
        axis.set_ylabel("angle (°)")
    axes[0, 0].legend(loc="upper right", fontsize=8)
    for axis in axes[-1]:
        axis.set_xlabel("frame (30 FPS); grey = left out")
    figure.suptitle(title)
    figure.tight_layout()
    figure.savefig(path, dpi=110)
    plt.close(figure)


def main():
    table = pd.read_parquet(TABLE_PATH)
    for video, camera in pick_videos(table):
        rows = table[(table.video == video) & (table.camera == camera)]
        exercise, subject = rows.exercise.iloc[0], rows.subject.iloc[0]
        title = f"{video} {camera}: exercise {exercise}, subject {subject}"
        path = OUT_DIR / f"angles_{video}-{camera}.png"
        plot(rows, title, path)
        print(path)


if __name__ == "__main__":
    main()
