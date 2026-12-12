"""Build the per-frame angle error table (Phase 2).

    python build_table.py      # run after extract.py and wrong_person.py

One row per (video, camera, frame, joint) for every rep frame. Saved to
cache/phase2/frames.parquet. Also writes results/phase2/bias.md and
undefined.md.

Columns:
- angle_mp, angle_true: 2D angle from MediaPipe and from the ground truth.
- difference: angle_mp - angle_true. error_raw is its size.
- bias: median difference over the usable frames of the same joint, camera
  and exercise from all OTHER subjects. error is |difference - bias|, the main
  error (decision 3). It never uses the test subject's own data.
- bias_video, error_video: the same with the median over that video's own
  usable frames instead. A sensitivity analysis only.
- undefined: a ground-truth segment is under half its median length
  (decision 4). no_pose: MediaPipe found nobody. usable: neither of these.
- visibility, presence: lowest of the triplet's three landmarks.
- wrong_person: decision 11, from results/phase1/wrong_person.json.
"""

import numpy as np
import pandas as pd

from angles import angle, bias, other_subject_bias, segment_lengths, undefined
from dataset import CACHE_DIR, ROOT, facing, list_recordings, read_reps, rep_frames
from mapping import JOINTS, landmark_ids, truth_ids
from wrong_person import hip_distance, is_wrong_person, load_cutoffs

TABLE_PATH = CACHE_DIR / "phase2" / "frames.parquet"
OUT_DIR = ROOT / "results" / "phase2"


def rep_columns(reps, count):
    """Per-frame rep details. Frames outside every rep are dropped later."""
    columns = {
        "rep": np.zeros(count, np.int16),
        "correct": np.zeros(count, bool),
        "subtype": np.full(count, "", object),
        "cam17_orientation": np.full(count, "", object),
        "lights_on": np.zeros(count, bool),
        "extra_c17": np.zeros(count, np.int8),
        "extra_c18": np.zeros(count, np.int8),
    }
    for rep in reps:
        part = slice(int(rep["first_frame"]), int(rep["last_frame"]) + 1)
        columns["rep"][part] = int(rep["repetition_number"])
        columns["correct"][part] = rep["correctness"] == "1"
        columns["subtype"][part] = rep["exercise_subtype"]
        columns["cam17_orientation"][part] = rep["cam17_orientation"]
        columns["lights_on"][part] = rep["lights_on"] == "1"
        columns["extra_c17"][part] = int(rep["extra_person_in_cam17"])
        columns["extra_c18"][part] = int(rep["extra_person_in_cam18"])
    return columns


def recording_rows(recording, cutoff):
    """The table rows for one video."""
    landmarks = np.load(recording.keypoints_path)["landmarks"]
    joints = recording.load_joints()[: len(landmarks)]
    reps = read_reps()[recording.video_id]
    inside = rep_frames(reps, len(landmarks))
    wrong = is_wrong_person(hip_distance(landmarks, joints, inside), cutoff)
    details = rep_columns(reps, len(landmarks))
    frames = np.flatnonzero(inside)

    tables = []
    for joint in JOINTS:
        found = [landmarks[:, i] for i in landmark_ids(joint)]
        true = [joints[:, i] for i in truth_ids(joint)]
        angle_mp = angle(*(point[:, :2] for point in found))
        angle_true = angle(*true)
        difference = angle_mp - angle_true
        short = undefined(*segment_lengths(*true), inside)
        no_pose = np.isnan(angle_mp)
        usable = inside & ~short & ~no_pose
        offset = bias(difference, usable)
        table = {
            "frame": frames,
            "joint": joint,
            "angle_mp": angle_mp,
            "angle_true": angle_true,
            "difference": difference,
            "error_raw": np.abs(difference),
            "bias_video": offset,
            "error_video": np.abs(difference - offset),
            "visibility": np.min([point[:, 3] for point in found], axis=0),
            "presence": np.min([point[:, 4] for point in found], axis=0),
            "undefined": short,
            "no_pose": no_pose,
            "usable": usable,
            "wrong_person": wrong,
        }
        table.update(details)
        tables.append(pd.DataFrame({k: v if np.ndim(v) == 0 or k == "frame" else v[frames]
                                    for k, v in table.items()}))
    rows = pd.concat(tables, ignore_index=True)
    camera = recording.camera
    rows.insert(0, "video", recording.video_id)
    rows.insert(1, "camera", camera)
    rows.insert(2, "subject", int(reps[0]["person_id"]))
    rows.insert(3, "exercise", recording.exercise)
    rows["orientation"] = [facing(o, camera) for o in rows.pop("cam17_orientation")]
    rows["extra_person"] = rows.pop(f"extra_{camera}")
    rows = rows.drop(columns=[c for c in ("extra_c17", "extra_c18") if c in rows])
    return rows


def build():
    cutoffs = load_cutoffs()
    parts = []
    for recording in list_recordings():
        cutoff = cutoffs[f"{recording.camera} Ex{recording.exercise}"]
        parts.append(recording_rows(recording, cutoff))
    table = pd.concat(parts, ignore_index=True)
    table["bias"] = other_subject_bias(table)
    table["error"] = (table.difference - table.bias).abs()
    for column in ("video", "camera", "joint", "subtype", "orientation"):
        table[column] = table[column].astype("category")
    for column in table.select_dtypes("float64"):
        table[column] = table[column].astype("float32")
    return table


def bias_report(table):
    """Per-joint bias, and the error left after removing it, both ways."""
    usable = table[table.usable]
    per_video = usable.groupby(["camera", "joint", "video"], observed=True).bias_video.first()
    lines = ["# Phase 2: angle bias and error", "", "Made by `build_table.py`."]
    lines += [
        "",
        "Difference is MediaPipe minus ground truth, in degrees, over usable rep frames.",
        "",
        "- **error** (main): removes the median difference for the same joint, camera",
        "  and exercise over all other subjects (leave one subject out).",
        "- **error_video** (sensitivity only): removes the median difference over the",
        "  video's own frames. It can absorb a tracking failure that lasts a whole video.",
        "- **error_raw**: nothing removed.",
        "",
        "| Camera | Joint | Frames | Mean difference | Spread of video biases (SD) "
        "| Median raw error | Median error | Median error_video |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for (camera, joint), group in usable.groupby(["camera", "joint"], observed=True):
        videos = per_video.loc[camera, joint]
        lines.append(
            f"| {camera} | {joint} | {len(group):,} | {group.difference.mean():.1f} "
            f"| {videos.std():.1f} | {group.error_raw.median():.1f} "
            f"| {group.error.median():.1f} | {group.error_video.median():.1f} |"
        )
    lines += ["", "## Share of frames over each error threshold", ""]
    lines += ["| Camera | Error | > 5° | > 10° | > 15° |", "|---|---|---|---|---|"]
    for camera, group in usable.groupby("camera", observed=True):
        for column in ("error", "error_video", "error_raw"):
            shares = [f"{100 * (group[column] > t).mean():.1f}%" for t in (5, 10, 15)]
            lines.append(f"| {camera} | {column} | " + " | ".join(shares) + " |")
    return lines


def undefined_report(table):
    lines = ["# Phase 2: frames left out", "", "Made by `build_table.py`. Rep frames only."]
    lines += [
        "",
        "Undefined: a ground-truth segment is under half its median length (decision 4).",
        "No pose: MediaPipe found nobody. Both are left out of all error statistics.",
        "",
        "| Camera | Joint | Rows | Undefined | No pose | Usable |",
        "|---|---|---|---|---|---|",
    ]

    def row(name, group):
        count = len(group)
        cells = [group.undefined.sum(), (group.no_pose & ~group.undefined).sum(), group.usable.sum()]
        text = " | ".join(f"{c:,} ({100 * c / count:.1f}%)" for c in cells)
        return f"| {name} | {count:,} | {text} |"

    for (camera, joint), group in table.groupby(["camera", "joint"], observed=True):
        lines.append(row(f"{camera} | {joint}", group))
    lines += ["", "## By exercise", "", "| Camera | Exercise | Rows | Undefined | No pose | Usable |"]
    lines.append("|---|---|---|---|---|---|")
    for (camera, exercise), group in table.groupby(["camera", "exercise"], observed=True):
        lines.append(row(f"{camera} | Ex{exercise}", group))
    lines += ["", "| All | | " + row("all", table).split("| all | ")[1]]
    return lines


def main():
    table = build()
    TABLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(TABLE_PATH, index=False)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, lines in (("bias", bias_report(table)), ("undefined", undefined_report(table))):
        text = "\n".join(lines) + "\n"
        (OUT_DIR / f"{name}.md").write_text(text, encoding="utf-8")
        print(text)
    print(f"{len(table):,} rows saved to {TABLE_PATH}")


if __name__ == "__main__":
    main()
