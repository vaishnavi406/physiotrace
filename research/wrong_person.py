"""Flag frames where MediaPipe seems to have followed someone else.

    python wrong_person.py        # run after extract.py

Distance: from MediaPipe's hip midpoint to the ground-truth hip midpoint, as a
share of the person's size. Size is the diagonal of the box around all the
ground-truth joints, as the median over the video's rep frames.

Cutoff: the 99.9th percentile of that distance over every rep with nobody else
in view (level 0 for that camera), rounded up to two decimals. A frame beyond
it is "wrong person".

Push-ups may score much higher than the rest, which would make one cutoff too
loose elsewhere. If their 99.9th percentile is at least 1.5 times that of all
other exercises together, each exercise and camera gets its own cutoff, as long
as it has 5,000 clean frames. Smaller groups keep the global cutoff.

Each cutoff has a 95% confidence interval from a bootstrap over whole reps.
Frames of one rep are alike, so resampling frames would look far too certain.

Writes results/phase1/wrong_person.json (the cutoffs, which later phases read)
and wrong_person.md, plus five example images in cache/wrong_person/. The
images show people, so they are never committed.
"""

import json
import math
from collections import defaultdict

import cv2
import numpy as np

from dataset import CACHE_DIR, ROOT, list_recordings, read_reps, rep_frames

PERCENTILE = 99.9
PUSH_UPS = 3  # exercise number
MUCH_HIGHER = 1.5
MIN_CLEAN_FRAMES = 5000
BOOTSTRAPS = 2000
MP_HIPS, TRUE_HIPS = [23, 24], [16, 21]
OUT_DIR = ROOT / "results" / "phase1"
CUTOFF_PATH = OUT_DIR / "wrong_person.json"
IMAGE_DIR = CACHE_DIR / "wrong_person"
IMAGES = 5

# Limbs to draw, as joints along a line.
MP_LINES = [[15, 13, 11, 12, 14, 16], [11, 23, 24, 12], [23, 25, 27], [24, 26, 28]]
TRUE_LINES = [[9, 8, 7, 12, 13, 14], [7, 16, 21, 12], [16, 17, 18], [21, 22, 23]]
GREEN, RED = (0, 255, 0), (0, 0, 255)


def body_size(joints, inside):
    """Median diagonal of the box around all joints, over the rep frames."""
    spread = joints[inside].max(axis=1) - joints[inside].min(axis=1)
    return float(np.median(np.linalg.norm(spread, axis=1)))


def hip_distance(landmarks, joints, inside):
    """Distance between the hip midpoints per frame, in body sizes.

    landmarks: (frames, 33, 2 or more) from MediaPipe. joints: (frames, 26, 2).
    inside: True for rep frames. NaN where MediaPipe found no pose.
    """
    found = landmarks[:, MP_HIPS, :2].mean(axis=1)
    true = joints[:, TRUE_HIPS].mean(axis=1)
    return np.linalg.norm(found - true, axis=1) / body_size(joints, inside)


def round_up(value):
    return math.ceil(float(value) * 100) / 100


def pick_cutoff(distances):
    """The percentile, rounded up to two decimals."""
    return round_up(np.nanpercentile(distances, PERCENTILE))


def cutoff_interval(clean, repeats=BOOTSTRAPS):
    """95% confidence interval for the cutoff, redrawing whole reps.

    Each repeat draws as many reps as there are, with replacement, and finds the
    cutoff again. Both cameras' views of one rep are drawn together. The ends
    are rounded up like the cutoff itself.
    """
    reps = defaultdict(list)
    for entry in clean:
        distance = entry["distance"]
        reps[entry["recording"].video_id, entry["rep"]].append(distance[~np.isnan(distance)])
    reps = [np.concatenate(parts) for parts in reps.values()]
    rng = np.random.default_rng(0)
    found = []
    for _ in range(repeats):
        drawn = np.concatenate([reps[i] for i in rng.integers(len(reps), size=len(reps))])
        if len(drawn):
            found.append(np.percentile(drawn, PERCENTILE))
    return [round_up(end) for end in np.percentile(found, [2.5, 97.5])]


def is_wrong_person(distance, cutoff):
    """A frame with no pose is not the wrong person, so NaN gives False."""
    return distance > cutoff


def group_name(recording):
    return f"{recording.camera} Ex{recording.exercise}"


def push_up_ratio(clean):
    """Push-ups' 99.9th percentile over that of the other exercises together."""
    push_ups = [e["distance"] for e in clean if e["recording"].exercise == PUSH_UPS]
    others = [e["distance"] for e in clean if e["recording"].exercise != PUSH_UPS]
    high, low = (np.nanpercentile(np.concatenate(part), PERCENTILE) for part in (push_ups, others))
    return float(high / low)


def pick_cutoffs(clean):
    """The global cutoff, and a cutoff for every exercise and camera.

    clean: entries with nobody else in view. A frame with no pose has no
    distance, so it doesn't count towards the 5,000.
    """
    overall = pick_cutoff(np.concatenate([e["distance"] for e in clean]))
    overall_interval = cutoff_interval(clean)
    ratio = push_up_ratio(clean)
    groups = {}
    for camera in ("c17", "c18"):
        for exercise in range(1, 7):
            name = f"{camera} Ex{exercise}"
            members = [e for e in clean if group_name(e["recording"]) == name]
            parts = [e["distance"] for e in members]
            values = np.concatenate(parts) if parts else np.array([])
            frames = int((~np.isnan(values)).sum())
            own = ratio >= MUCH_HIGHER and frames >= MIN_CLEAN_FRAMES
            groups[name] = {
                "cutoff": pick_cutoff(values) if own else overall,
                "interval": cutoff_interval(members) if own else overall_interval,
                "source": "own" if own else "global",
                "clean_reps": len(members),
                "clean_frames": frames,
                "own_percentile": float(np.nanpercentile(values, PERCENTILE)) if frames else None,
            }
    return {
        "percentile": PERCENTILE,
        "global": overall,
        "global_interval": overall_interval,
        "push_up_ratio": ratio,
        "groups": groups,
    }


def load_cutoffs():
    """Cutoff by exercise and camera, such as {"c17 Ex1": 0.06}."""
    saved = json.loads(CUTOFF_PATH.read_text(encoding="utf-8"))
    return {name: group["cutoff"] for name, group in saved["groups"].items()}


def cutoff_table(cutoffs):
    lines = ["| Group | Clean reps | Clean frames | 99.9th percentile | Cutoff | 95% CI | Source |"]
    lines.append("|---|---|---|---|---|---|---|")
    for name, group in cutoffs["groups"].items():
        own = group["own_percentile"]
        low, high = group["interval"]
        lines.append(
            f"| {name} | {group['clean_reps']} | {group['clean_frames']:,} "
            f"| {'none' if own is None else f'{own:.3f}'} "
            f"| {group['cutoff']:.2f} | {low:.2f} to {high:.2f} | {group['source']} |"
        )
    return lines


def collect():
    """One entry per rep and camera, with the distance for each of its frames."""
    entries = []
    for recording in list_recordings():
        landmarks = np.load(recording.keypoints_path)["landmarks"]
        joints = recording.load_joints()[: len(landmarks)]
        reps = read_reps()[recording.video_id]
        distance = hip_distance(landmarks, joints, rep_frames(reps, len(landmarks)))
        for rep in reps:
            first = int(rep["first_frame"])
            entries.append(
                {
                    "recording": recording,
                    "rep": int(rep["repetition_number"]),
                    "first_frame": first,
                    "extra": int(rep[f"extra_person_in_cam{recording.camera[1:]}"]),
                    "distance": distance[first : int(rep["last_frame"]) + 1],
                }
            )
    return entries


def by_group(entries, field):
    """One field of every entry ("distance" or "wrong"), for "all", each camera, and each camera and exercise."""
    groups = defaultdict(list)
    for entry in entries:
        recording = entry["recording"]
        camera = recording.camera
        for name in ("all", camera, group_name(recording)):
            groups[name].append(entry[field])
    return dict(sorted(groups.items()))


def spread_table(groups):
    lines = ["| Group | Reps | Frames | No pose | Median | 95th | 99th | 99.9th | Max |"]
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for name, parts in groups.items():
        values = np.concatenate(parts)
        cells = " | ".join(f"{v:.3f}" for v in np.nanpercentile(values, [50, 95, 99, 99.9, 100]))
        lines.append(
            f"| {name} | {len(parts)} | {len(values):,} | {int(np.isnan(values).sum())} | {cells} |"
        )
    return lines


def flag_table(groups):
    lines = ["| Group | Wrong-person frames | Reps with any | Reps with over half |"]
    lines.append("|---|---|---|---|")
    for name, flags in groups.items():
        hit, total = int(sum(f.sum() for f in flags)), sum(map(len, flags))
        some, most = sum(f.any() for f in flags), sum(f.mean() > 0.5 for f in flags)
        lines.append(
            f"| {name} | {hit:,} of {total:,} ({100 * hit / total:.2f}%) "
            f"| {some} of {len(flags)} | {most} |"
        )
    return lines


def choose_examples(entries, count=IMAGES):
    """Random flagged frames, not hand-picked: spread over videos first."""
    rng = np.random.default_rng(0)
    by_video = defaultdict(list)
    for entry in entries:
        for offset in np.flatnonzero(entry["wrong"]):
            by_video[entry["recording"]].append((entry, int(offset)))
    queues = [list(rng.permutation(len(v))) for v in by_video.values()]
    pools = list(by_video.values())
    order = rng.permutation(len(pools))
    chosen = []
    while len(chosen) < count and any(queues):
        for index in order:
            if queues[index] and len(chosen) < count:
                chosen.append(pools[index][queues[index].pop()])
    return chosen


def draw_lines(image, points, lines, colour):
    for line in lines:
        path = points[line].round().astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(image, [path], False, colour, 4)


def draw_example(entry, offset, path):
    """One frame with the ground truth in green and MediaPipe in red."""
    recording = entry["recording"]
    number = entry["first_frame"] + offset
    video = cv2.VideoCapture(str(recording.video_path))
    for _ in range(number):  # seeking can land on a neighbouring frame
        video.grab()
    ok, image = video.read()
    video.release()
    if not ok:
        raise RuntimeError(f"Cannot read frame {number} of {recording.name}")
    saved = np.load(recording.keypoints_path)
    left, top, right, bottom = saved["crop_box"].tolist()
    cv2.rectangle(image, (left, top), (right, bottom), (255, 0, 0), 3)
    draw_lines(image, recording.load_joints()[number], TRUE_LINES, GREEN)
    draw_lines(image, saved["landmarks"][number, :, :2], MP_LINES, RED)
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), image)


def main():
    entries = collect()
    alone = [e for e in entries if e["extra"] == 0]
    cutoffs = pick_cutoffs(alone)
    for entry in entries:
        cutoff = cutoffs["groups"][group_name(entry["recording"])]["cutoff"]
        entry["wrong"] = is_wrong_person(entry["distance"], cutoff)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CUTOFF_PATH.write_text(json.dumps(cutoffs, indent=2) + "\n", encoding="utf-8")

    others = [e for e in entries if e["extra"] > 0]
    lines = ["# Phase 1: wrong-person frames", "", "Made by `wrong_person.py`.", ""]
    ratio = cutoffs["push_up_ratio"]
    kind = "one per exercise and camera" if ratio >= MUCH_HIGHER else "one global cutoff"
    low, high = cutoffs["global_interval"]
    lines += ["## Cutoffs", "", f"Global cutoff: **{cutoffs['global']:.2f}** body sizes "]
    lines[-1] += f"(95% CI {low:.2f} to {high:.2f})."
    lines.append("")
    lines += [
        f"Push-ups' {PERCENTILE}th percentile is {ratio:.2f} times that of the other "
        f"exercises, against a limit of {MUCH_HIGHER}, so this uses {kind}. A group needs "
        f"{MIN_CLEAN_FRAMES:,} clean frames (nobody else in view) for its own cutoff. The 95% CI belongs to "
        f"the cutoff in use. It comes from {BOOTSTRAPS:,} bootstrap draws of whole reps.",
        "",
    ]
    lines += cutoff_table(cutoffs) + [""]
    lines += ["## Hip distance with nobody else in view", ""]
    lines += spread_table(by_group(alone, "distance"))
    lines += ["", "## Hip distance with someone else in view", ""]
    lines += spread_table(by_group(others, "distance"))
    lines += ["", "## Flagged, all reps", ""] + flag_table(by_group(entries, "wrong"))
    lines += ["", "## Flagged, nobody else in view (false alarms)", ""]
    lines += flag_table(by_group(alone, "wrong"))
    for level in (1, 2, 3):
        rows = [e for e in others if e["extra"] == level]
        lines += ["", f"## Flagged, extra person level {level}", ""]
        lines += flag_table(by_group(rows, "wrong"))

    lines += ["", "## Example frames", "", "Picked at random, spread over videos.", ""]
    for number, (entry, offset) in enumerate(choose_examples(entries), 1):
        recording = entry["recording"]
        path = IMAGE_DIR / f"{number}_{recording.name}_{entry['first_frame'] + offset}.jpg"
        draw_example(entry, offset, path)
        lines.append(
            f"{number}. {recording.name}, rep {entry['rep']}, frame "
            f"{entry['first_frame'] + offset}: distance {entry['distance'][offset]:.3f}, "
            f"extra person level {entry['extra']}"
        )
    text = "\n".join(lines) + "\n"
    (OUT_DIR / "wrong_person.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
