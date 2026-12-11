"""Where the REHAB24-6 files are, and what each recording contains."""

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "rehab24-6"
CACHE_DIR = ROOT / "cache"
KEYPOINT_DIR = CACHE_DIR / "keypoints"
FPS = 30
# cam17 facing -> cam18 facing, from Segmentation.txt: the cameras are at right angles.
CAM18_FACING = {"front": "profile", "half-profile": "half-profile", "profile": "front"}



def facing(cam17_orientation, camera):
    """How the person faces this camera: front, half-profile or profile."""
    return CAM18_FACING[cam17_orientation] if camera == "c18" else cam17_orientation


@lru_cache
def read_reps():
    """Rows of Segmentation.csv with good ground truth, grouped by video id."""
    reps = {}
    with open(DATA_DIR / "Segmentation.csv", encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file, delimiter=";"):
            if row["mocap_erroneous"] == "0":
                reps.setdefault(row["video_id"], []).append(row)
    return reps


def rep_frames(reps, count):
    """True for each of a video's frames that is inside one of these reps."""
    inside = np.zeros(count, bool)
    for rep in reps:
        inside[int(rep["first_frame"]) : int(rep["last_frame"]) + 1] = True
    return inside


@dataclass(frozen=True)
class Recording:
    """One video: one camera's view of one recording, such as PM_000 in c17."""

    video_id: str
    exercise: int
    camera: str  # "c17" or "c18"

    @property
    def name(self):
        return f"{self.video_id}-{self.camera}"

    @property
    def video_path(self):
        number = self.camera[1:]
        suffix = "-transposed" if self.camera == "c18" else ""
        filename = f"{self.video_id}-Camera{number}-{FPS}fps{suffix}.mp4"
        return DATA_DIR / "videos" / f"Ex{self.exercise}" / filename

    @property
    def joints_path(self):
        return DATA_DIR / "2d_joints" / f"Ex{self.exercise}" / f"{self.name}-{FPS}fps.npy"

    @property
    def keypoints_path(self):
        return KEYPOINT_DIR / f"{self.name}.npz"

    def load_joints(self):
        """Ground-truth joints in pixels, shape (frames, 26, 2)."""
        return np.load(self.joints_path)


def list_recordings():
    """Every usable recording, in a fixed order.

    PM_121 is left out: all its reps have faulty ground truth.
    """
    recordings = []
    for path in sorted(DATA_DIR.glob(f"2d_joints/Ex*/*-{FPS}fps.npy")):
        video_id, camera, _ = path.stem.split("-")
        if video_id in read_reps():
            recordings.append(Recording(video_id, int(path.parent.name[2:]), camera))
    return recordings
