"""Download COCO images and run MediaPipe on one person's crop (Phase 5).

Still images, so PoseLandmarker runs in IMAGE mode (VIDEO mode needs a
sequence of frames). Same model and confidence settings as extract.py.
"""

import os
import time
import urllib.request

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

from coco.select import COCO_DIR
from extract import MODEL_PATH, ensure_model, landmarks_to_array

IMAGE_DIR = COCO_DIR / "images"


def image_path(row):
    split = "train2017" if "train2017" in row["url"] else "val2017"
    return IMAGE_DIR / split / row["file_name"]


def download(row, tries=5):
    """Fetch one image by its COCO url (plain http, as COCO serves it)."""
    path = image_path(row)
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part")
    for attempt in range(tries):
        try:
            urllib.request.urlretrieve(row["url"], partial)
            os.replace(partial, path)
            return path
        except OSError:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Could not download {row['url']}")


def make_landmarker():
    ensure_model()
    return vision.PoseLandmarker.create_from_options(
        vision.PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_buffer=MODEL_PATH.read_bytes()),
            running_mode=vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
    )


def run_crop(landmarker, image, box):
    """33 landmarks (x, y in full-image pixels, z, visibility, presence) for the
    person in box, or None if MediaPipe finds nobody."""
    left, top, right, bottom = box
    crop = cv2.cvtColor(image[top:bottom, left:right], cv2.COLOR_BGR2RGB)
    result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(crop)))
    if not result.pose_landmarks:
        return None
    return landmarks_to_array(result.pose_landmarks[0], box)
