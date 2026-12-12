"""Per-frame, per-joint features for the bad-frame detector (Phase 4).

Only MediaPipe output is used, never the ground truth. Everything is computed
inside one rep, because the app's backend only ever sees one rep's keypoints.
Times are in seconds, so the features mean the same at 10 and 30 FPS.

    python features.py      # writes cache/phase4/features_10fps.parquet and
                            # features_30fps.parquet (with presence)
"""

import numpy as np
import pandas as pd

from angles import angle
from build_table import TABLE_PATH
from dataset import CACHE_DIR, FPS, list_recordings, read_reps
from mapping import JOINTS, landmark_ids

FEATURE_DIR = CACHE_DIR / "phase4"
WINDOW_SECONDS = 0.5
SHOULDERS, HIPS = [11, 12], [23, 24]
TINY = 1e-6

BASE = [
    "visibility",
    "bone_change",
    "foreshortening",
    "asymmetry",
    "jitter",
    "angle_speed",
    "angle_acceleration",
    "speed_outlier",
    "acceleration_outlier",
    "border",
]
JOINT_COLUMNS = [f"is_{joint}" for joint in JOINTS]
WINDOW = [
    f"{name}_{kind}" for name in ("visibility", "jitter", "angle_speed") for kind in ("mean", "std")
]


def feature_names(windows, presence):
    names = BASE + (["presence"] if presence else []) + JOINT_COLUMNS
    return names + (WINDOW if windows else [])


def other_side(joint):
    side, name = joint.split("_")
    return f"{'right' if side == 'left' else 'left'}_{name}"


def log_ratio(value, reference):
    return np.abs(np.log((value + TINY) / (reference + TINY)))


def robust_outlier(values):
    """How far each value is from the rep's median, in median absolute deviations."""
    median = np.median(values)
    spread = np.median(np.abs(values - median))
    return np.abs(values - median) / (spread + TINY)


def rolling(values, frames, kind):
    """Centred rolling mean or standard deviation over a number of frames."""
    series = pd.Series(values)
    window = series.rolling(frames, center=True, min_periods=1)
    return (window.mean() if kind == "mean" else window.std(ddof=0)).to_numpy()


def rep_features(landmarks, width, height, fps, presence=False):
    """Features for one rep. landmarks: (frames, 33, 5) at the given fps.

    Returns {joint: {feature: array over frames}}.
    """
    points = landmarks[:, :, :2]
    torso = np.median(np.linalg.norm(
        points[:, SHOULDERS].mean(1) - points[:, HIPS].mean(1), axis=1))
    window = max(1, round(WINDOW_SECONDS * fps))
    lengths = {}
    for joint in JOINTS:
        a, b, c = (points[:, i] for i in landmark_ids(joint))
        lengths[joint] = (np.linalg.norm(a - b, axis=1), np.linalg.norm(c - b, axis=1))

    result = {}
    for joint in JOINTS:
        ids = landmark_ids(joint)
        triplet = landmarks[:, ids]
        first, second = lengths[joint]
        mirror_first, mirror_second = lengths[other_side(joint)]
        bend = angle(*(points[:, i] for i in ids))

        if len(bend) > 1:
            moved = np.linalg.norm(np.diff(triplet[:, :, :2], axis=0), axis=2).max(axis=1)
            jitter = np.r_[moved[0], moved] * fps / (torso + TINY)
            speed = np.gradient(bend) * fps
            acceleration = np.gradient(speed) * fps
        else:
            jitter = speed = acceleration = np.zeros(1)

        x, y = triplet[:, :, 0] / width, triplet[:, :, 1] / height
        features = {
            "visibility": triplet[:, :, 3].min(axis=1),
            "bone_change": np.maximum(log_ratio(first, np.median(first)),
                                      log_ratio(second, np.median(second))),
            "foreshortening": np.minimum(first / (np.percentile(first, 95) + TINY),
                                         second / (np.percentile(second, 95) + TINY)),
            "asymmetry": np.maximum(log_ratio(first, mirror_first),
                                    log_ratio(second, mirror_second)),
            "jitter": jitter,
            "angle_speed": np.abs(speed),
            "angle_acceleration": np.abs(acceleration),
            "speed_outlier": robust_outlier(speed),
            "acceleration_outlier": robust_outlier(acceleration),
            "border": np.minimum.reduce([x, 1 - x, y, 1 - y]).min(axis=1),
        }
        if presence:
            features["presence"] = triplet[:, :, 4].min(axis=1)
        for name in ("visibility", "jitter", "angle_speed"):
            for kind in ("mean", "std"):
                features[f"{name}_{kind}"] = rolling(features[name], window, kind)
        result[joint] = features
    return result


def recording_features(recording, fps, presence):
    """Feature rows for every rep of one video, sampled at fps."""
    saved = np.load(recording.keypoints_path)
    landmarks = saved["landmarks"]
    width, height = saved["frame_size"]
    step = FPS // fps
    rows = []
    for rep in read_reps()[recording.video_id]:
        frames = np.arange(int(rep["first_frame"]), int(rep["last_frame"]) + 1)
        frames = frames[(frames % step == 0) & (frames < len(landmarks))]
        if not len(frames):
            continue
        features = rep_features(landmarks[frames], width, height, fps, presence)
        for joint, values in features.items():
            table = pd.DataFrame(values)
            table.insert(0, "frame", frames)
            table.insert(1, "joint", joint)
            table["rep"] = int(rep["repetition_number"])
            for other in JOINTS:
                table[f"is_{other}"] = float(other == joint)
            rows.append(table)
    table = pd.concat(rows, ignore_index=True)
    table.insert(0, "video", recording.video_id)
    table.insert(1, "camera", recording.camera)
    return table


def build(fps, presence):
    """All features joined to the Phase 2 labels, usable rows only."""
    features = pd.concat(
        [recording_features(r, fps, presence) for r in list_recordings()], ignore_index=True)
    labels = pd.read_parquet(TABLE_PATH, columns=[
        "video", "camera", "frame", "joint", "subject", "exercise", "usable",
        "error", "error_video", "wrong_person"])
    for column in ("video", "camera", "joint"):
        labels[column] = labels[column].astype(str)
    table = features.merge(labels, on=["video", "camera", "frame", "joint"], how="inner")
    table = table[table.usable].drop(columns="usable").reset_index(drop=True)
    for column in table.select_dtypes("float64"):
        table[column] = table[column].astype("float32")
    return table


def path_for(fps):
    return FEATURE_DIR / f"features_{fps}fps.parquet"


def main():
    FEATURE_DIR.mkdir(parents=True, exist_ok=True)
    for fps, presence in ((10, False), (30, True)):
        table = build(fps, presence)
        table.to_parquet(path_for(fps), index=False)
        print(f"{fps} FPS: {len(table):,} rows, {table.subject.nunique()} subjects -> {path_for(fps)}")


if __name__ == "__main__":
    main()
