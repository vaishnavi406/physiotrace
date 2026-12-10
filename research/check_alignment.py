"""Do the ground-truth joints line up with the videos? Run after extract.py.

    python check_alignment.py

1. Orientation: tries the joints as they are, and flipped and rotated every
   possible way, with and without swapping left and right. The version closest
   to MediaPipe's landmarks is the right one.
2. Timing: shifts the joints by a few frames. The best shift should be 0.
3. Fit: distance to MediaPipe by camera and by how the person is facing.

Distances are shares of torso length, so people near and far compare fairly.
Only frames inside reps count. Writes results/phase1/alignment.md.
"""

from collections import Counter, defaultdict

import numpy as np

from dataset import ROOT, list_recordings, read_reps, rep_frames

OUT_PATH = ROOT / "results" / "phase1" / "alignment.md"

# (MediaPipe landmark, REHAB24-6 joint): shoulder, elbow, wrist, hip, knee, ankle.
LEFT = [(11, 7), (13, 8), (15, 9), (23, 16), (25, 17), (27, 18)]
RIGHT = [(12, 12), (14, 13), (16, 14), (24, 21), (26, 22), (28, 23)]
PAIRS = LEFT + RIGHT
SWAPPED = list(range(6, 12)) + list(range(6))
SHOULDERS, HIPS = [0, 6], [3, 9]
MAX_SHIFT = 10
# cam17 facing -> cam18 facing, from Segmentation.txt.
CAM18_FACING = {"front": "profile", "half-profile": "half-profile", "profile": "front"}


def orientations(joints, width, height):
    """The joints under all eight flips and quarter turns, named."""
    x, y = joints[..., 0], joints[..., 1]
    return {
        "as given": np.stack((x, y), -1),
        "mirrored": np.stack((width - x, y), -1),
        "upside down": np.stack((x, height - y), -1),
        "rotated 180": np.stack((width - x, height - y), -1),
        "transposed": np.stack((y, x), -1),
        "rotated 90 one way": np.stack((width - y, x), -1),
        "rotated 90 other way": np.stack((y, height - x), -1),
        "transposed and rotated 180": np.stack((width - y, height - x), -1),
    }


def torso_length(points):
    middle = points[:, SHOULDERS].mean(1) - points[:, HIPS].mean(1)
    return float(np.nanmedian(np.linalg.norm(middle, axis=-1)))


def error(predicted, truth, scale):
    """Per-frame median distance over the 12 joints."""
    return np.nanmedian(np.linalg.norm(predicted - truth, axis=-1), axis=1) / scale


def best_shift(predicted, truth, inside):
    """How many frames later the joints must be read to match MediaPipe best.

    Compares movement, not position: each joint's average place is removed first.
    The two skeletons put joints in slightly different places, and still joints
    say nothing about timing.
    """
    errors = {}
    for shift in range(-MAX_SHIFT, MAX_SHIFT + 1):
        gap = (predicted - np.roll(truth, -shift, 0))[inside]
        errors[shift] = np.nanmean((gap - np.nanmean(gap, axis=0)) ** 2)
    return min(errors, key=errors.get)


def main():
    reps = read_reps()
    by_orientation = defaultdict(lambda: defaultdict(list))
    winners = defaultdict(Counter)
    shifts = defaultdict(list)
    by_facing = defaultdict(list)
    frames, found, videos, lengths = Counter(), Counter(), Counter(), Counter()

    for recording in list_recordings():
        saved = np.load(recording.keypoints_path)
        landmarks = saved["landmarks"]
        width, height = saved["frame_size"]
        joints = recording.load_joints()
        camera = recording.camera
        videos[camera] += 1
        lengths[len(joints) - len(landmarks)] += 1
        frames[camera] += len(landmarks)
        found[camera] += int((~np.isnan(landmarks[:, 0, 0])).sum())

        joints = joints[: len(landmarks)]
        predicted = landmarks[:, [m for m, _ in PAIRS], :2]
        truth = joints[:, [j for _, j in PAIRS]]
        scale = torso_length(truth)
        inside = rep_frames(reps[recording.video_id], len(landmarks))
        inside[[0, -1]] = False

        scores = {}
        for name, turned in orientations(truth, width, height).items():
            for label, points in ((name, turned), (f"{name}, sides swapped", turned[:, SWAPPED])):
                scores[label] = float(np.nanmedian(error(predicted, points, scale)[inside]))
                by_orientation[camera][label].append(scores[label])
        winners[camera][min(scores, key=scores.get)] += 1
        shifts[camera].append(best_shift(predicted, truth, inside))

        distance = error(predicted, truth, scale)
        for rep in reps[recording.video_id]:
            part = slice(int(rep["first_frame"]), int(rep["last_frame"]) + 1)
            facing = rep["cam17_orientation"]
            if camera == "c18":
                facing = CAM18_FACING[facing]
            by_facing[camera, facing].append(distance[part])

    lines = ["# Phase 1: do the joints line up with the videos?", ""]
    lines += ["Made by `check_alignment.py`. Distances are shares of torso length.", ""]
    lines += ["## Extraction", "", "| Camera | Videos | Frames | Pose found |", "|---|---|---|---|"]
    for camera in sorted(videos):
        share = 100 * found[camera] / frames[camera]
        lines.append(f"| {camera} | {videos[camera]} | {frames[camera]:,} | {share:.2f}% |")
    extra = ", ".join(f"{gap} in {count} videos" for gap, count in sorted(lengths.items()))
    lines += ["", f"Joint frames minus video frames: {extra}.", ""]

    lines += ["## Orientation", "", "The five closest versions per camera.", ""]
    lines += ["| Camera | Joints | Median distance | Best in |", "|---|---|---|---|"]
    for camera, scores in sorted(by_orientation.items()):
        middle = {name: np.median(values) for name, values in scores.items()}
        for name in sorted(middle, key=middle.get)[:5]:
            wins = f"{winners[camera][name]} of {videos[camera]} videos"
            lines.append(f"| {camera} | {name} | {middle[name]:.3f} | {wins} |")

    lines += ["", "## Timing", "", "| Camera | Median shift | Within 1 frame | Within 2 frames | All shifts |"]
    lines += ["|---|---|---|---|---|"]
    for camera, values in sorted(shifts.items()):
        values = np.array(values)
        spread = ", ".join(f"{s}: {n}" for s, n in sorted(Counter(values.tolist()).items()))
        near = [f"{int((abs(values) <= limit).sum())} of {len(values)}" for limit in (1, 2)]
        lines.append(f"| {camera} | {np.median(values):.0f} | {near[0]} | {near[1]} | {spread} |")

    lines += ["", "## Fit by facing", "", "| Camera | Person faces | Reps | Median distance | 90th percentile |"]
    lines += ["|---|---|---|---|---|"]
    for (camera, facing), parts in sorted(by_facing.items()):
        values = np.concatenate(parts)
        lines.append(
            f"| {camera} | {facing} | {len(parts)} | {np.nanmedian(values):.3f} "
            f"| {np.nanpercentile(values, 90):.3f} |"
        )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
