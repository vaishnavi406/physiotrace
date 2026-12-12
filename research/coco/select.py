"""Pick COCO people for the lying-down study (Phase 5). Ground truth only.

A person qualifies if the annotation is not a crowd, has at least 12 labelled
keypoints, is at least 100 px in size (square root of the bounding-box area),
and no other annotated person overlaps its padded crop (so MediaPipe can't
follow someone else).

Two lines from the labelled keypoints set the group: the torso (hip midpoint
to shoulder midpoint) and the legs (hip midpoint to ankle midpoint, or knee
midpoint if an ankle is unlabelled).
- lying: torso within 30° of horizontal and legs within 45° of horizontal
  (option 1). The torso alone also caught people bending over on their legs.
- upright: torso and legs both within 30° of vertical.
- anything else is dropped.
legs_within_30 marks the stricter lying rule (option 2), a sensitivity check.
MediaPipe output is never used for this.
"""

import json
import math
from pathlib import Path

from dataset import ROOT

COCO_DIR = ROOT / "data" / "coco"
MIN_KEYPOINTS = 12
MIN_SIZE = 100.0
PADDING = 0.20
TORSO_LYING_MAX, LEGS_LYING_MAX, LEGS_STRICT_MAX, UPRIGHT_MIN = 30.0, 45.0, 30.0, 60.0
SHOULDERS, HIPS, KNEES, ANKLES = (5, 6), (11, 12), (13, 14), (15, 16)


def keypoint(annotation, index):
    """(x, y, v) of a COCO keypoint; v is 0 unlabelled, 1 hidden, 2 visible."""
    x, y, v = annotation["keypoints"][3 * index: 3 * index + 3]
    return x, y, v


def _midpoint(annotation, indexes):
    points = [keypoint(annotation, i) for i in indexes]
    if any(v == 0 for _, _, v in points):
        return None
    return sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)


def _from_horizontal(start, end):
    """Angle of the line start -> end from horizontal, 0 to 90 degrees."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    if dx == 0 and dy == 0:
        return None
    return math.degrees(math.atan2(abs(dy), abs(dx)))


def body_angle(annotation):
    """Torso angle from horizontal (hip midpoint to shoulder midpoint), and
    whether the shoulders are lower in the image than the hips. None if a
    shoulder or hip is unlabelled."""
    shoulders, hips = _midpoint(annotation, SHOULDERS), _midpoint(annotation, HIPS)
    if shoulders is None or hips is None:
        return None
    angle = _from_horizontal(hips, shoulders)
    return None if angle is None else (angle, shoulders[1] > hips[1])


def leg_angle(annotation):
    """Legs' angle from horizontal: hip midpoint to ankle midpoint, or to the
    knee midpoint if an ankle is unlabelled. None if neither is possible."""
    hips = _midpoint(annotation, HIPS)
    if hips is None:
        return None
    for indexes in (ANKLES, KNEES):
        end = _midpoint(annotation, indexes)
        if end is not None:
            return _from_horizontal(hips, end)
    return None


def group(torso, legs):
    if legs is None:
        return "dropped"
    if torso <= TORSO_LYING_MAX and legs <= LEGS_LYING_MAX:
        return "lying"
    if torso >= UPRIGHT_MIN and legs >= UPRIGHT_MIN:
        return "upright"
    return "dropped"


def crop_box(bbox, width, height, padding=PADDING):
    """COCO bbox (x, y, w, h) padded on each side, kept inside the image.
    Returns (left, top, right, bottom) in whole pixels."""
    x, y, w, h = bbox
    left = max(0, math.floor(x - padding * w))
    top = max(0, math.floor(y - padding * h))
    right = min(width, math.ceil(x + w + padding * w))
    bottom = min(height, math.ceil(y + h + padding * h))
    return left, top, right, bottom


def overlaps(box, bbox):
    """Does the COCO bbox (x, y, w, h) touch the box (left, top, right, bottom)?"""
    x, y, w, h = bbox
    return x < box[2] and x + w > box[0] and y < box[3] and y + h > box[1]


def select(annotations_path):
    """One row per qualifying person, with group, size and crop."""
    data = json.loads(Path(annotations_path).read_text(encoding="utf-8"))
    images = {image["id"]: image for image in data["images"]}
    people = {}
    for annotation in data["annotations"]:
        people.setdefault(annotation["image_id"], []).append(annotation)
    rows = []
    for image_id, annotations in people.items():
        image = images[image_id]
        for annotation in annotations:
            x, y, w, h = annotation["bbox"]
            if (annotation["iscrowd"] or annotation["num_keypoints"] < MIN_KEYPOINTS
                    or math.sqrt(w * h) < MIN_SIZE):
                continue
            found = body_angle(annotation)
            if found is None:
                continue
            angle, upside_down = found
            legs = leg_angle(annotation)
            box = crop_box(annotation["bbox"], image["width"], image["height"])
            alone = not any(overlaps(box, other["bbox"]) for other in annotations
                            if other["id"] != annotation["id"])
            rows.append({
                "annotation_id": annotation["id"], "image_id": image_id,
                "file_name": image["file_name"], "url": image["coco_url"],
                "image_width": image["width"], "image_height": image["height"],
                "angle": angle, "leg_angle": legs, "group": group(angle, legs),
                "legs_within_30": legs is not None and legs <= LEGS_STRICT_MAX,
                "upside_down": upside_down,
                "alone": alone, "keypoints": annotation["num_keypoints"],
                "size": math.sqrt(w * h), "box": box,
                "annotation": annotation["keypoints"],
            })
    return rows


PEOPLE_PATH = ROOT / "cache" / "coco" / "people.parquet"


def main():
    """Save every qualifying lying and upright person from val2017 and train2017."""
    import pandas as pd

    rows = []
    for split in ("val2017", "train2017"):
        rows += select(COCO_DIR / "annotations" / f"person_keypoints_{split}.json")
    table = pd.DataFrame(rows)
    table = table[table.alone & table.group.isin(["lying", "upright"])].reset_index(drop=True)
    table["box"] = table.box.map(list)
    PEOPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(PEOPLE_PATH, index=False)
    print(table.group.value_counts().to_string())


if __name__ == "__main__":
    main()
