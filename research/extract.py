"""Run MediaPipe Pose on every REHAB24-6 video and save the keypoints.

    python extract.py                     # every video
    python extract.py --only PM_101       # one recording, both cameras
    python extract.py --workers 4

Each video becomes cache/keypoints/<video>-<camera>.npz. Finished videos are
skipped, so stopping and restarting is safe.
"""

import argparse
import os
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision
from tqdm import tqdm

from cropping import CROP_RULE, crop_box, to_full_frame
from dataset import CACHE_DIR, FPS, list_recordings, read_reps, rep_frames

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_full/float16/1/pose_landmarker_full.task"
)
MODEL_PATH = CACHE_DIR / "models" / "pose_landmarker_full.task"
LOG_PATH = CACHE_DIR / "extract.log"
COLUMNS = ("x", "y", "z", "visibility", "presence")
LANDMARKS = 33


def ensure_model():
    if not MODEL_PATH.exists():
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        partial = MODEL_PATH.with_suffix(".part")
        urllib.request.urlretrieve(MODEL_URL, partial)
        os.replace(partial, MODEL_PATH)


def make_landmarker():
    """Same settings as the app's live session (frontend pose-model.ts)."""
    # Passing the bytes avoids MediaPipe's trouble with some Windows paths.
    base = BaseOptions(model_asset_buffer=MODEL_PATH.read_bytes())
    return vision.PoseLandmarker.create_from_options(
        vision.PoseLandmarkerOptions(
            base_options=base,
            running_mode=vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
    )


def landmarks_to_array(landmarks, box):
    """The 33 landmarks as rows of COLUMNS, in full-video pixels."""
    rows = []
    for point in landmarks:
        x, y = to_full_frame(point.x, point.y, box)
        # MediaPipe scales z like x, so this puts it in pixels too.
        z = point.z * (box[2] - box[0])
        rows.append((x, y, z, point.visibility, point.presence))
    return np.array(rows, dtype=np.float32)


def extract(recording):
    """Process one video. Returns (name, frames, frames with a pose, FPS)."""
    cv2.setNumThreads(1)  # one process per video already keeps the cores busy
    started = time.perf_counter()
    video = cv2.VideoCapture(str(recording.video_path))
    if not video.isOpened():
        raise RuntimeError(f"Cannot open {recording.video_path}")
    width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
    expected = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    joints = recording.load_joints()
    inside = rep_frames(read_reps()[recording.video_id], len(joints))
    box = crop_box(joints[inside], width, height)
    left, top, right, bottom = box

    frames = []
    with make_landmarker() as landmarker:
        while True:
            ok, frame = video.read()
            if not ok:
                break
            crop = cv2.cvtColor(frame[top:bottom, left:right], cv2.COLOR_BGR2RGB)
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=crop)
            result = landmarker.detect_for_video(image, len(frames) * 1000 // FPS)
            if result.pose_landmarks:
                frames.append(landmarks_to_array(result.pose_landmarks[0], box))
            else:
                frames.append(np.full((LANDMARKS, len(COLUMNS)), np.nan, np.float32))
    video.release()
    if len(frames) != expected:
        raise RuntimeError(f"{recording.name}: read {len(frames)} of {expected} frames")

    landmarks = np.stack(frames)
    save(
        recording.keypoints_path,
        landmarks=landmarks,
        columns=np.array(COLUMNS),
        crop_box=np.array(box),
        frame_size=np.array((width, height)),
        crop_rule=CROP_RULE,
        mediapipe_version=mp.__version__,
    )
    found = int((~np.isnan(landmarks[:, 0, 0])).sum())
    return recording.name, len(frames), found, len(frames) / (time.perf_counter() - started)


def save(path, **arrays):
    """Write to a temporary name first, so a stopped run leaves no half file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part")
    with open(partial, "wb") as file:
        np.savez_compressed(file, **arrays)
    os.replace(partial, path)


def is_done(path):
    """Finished, and with the current crop rule."""
    if not path.exists():
        return False
    with np.load(path) as saved:
        return "crop_rule" in saved and str(saved["crop_rule"]) == CROP_RULE


def log(line):
    with open(LOG_PATH, "a", encoding="utf-8") as file:
        file.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {line}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", help="one recording id, such as PM_101")
    parser.add_argument("--workers", type=int, default=4, help="videos at once")
    args = parser.parse_args()

    ensure_model()
    recordings = list_recordings()
    if args.only:
        recordings = [r for r in recordings if r.video_id == args.only]
    if not recordings:
        parser.error("no matching recordings in research/data/rehab24-6")
    todo = [r for r in recordings if not is_done(r.keypoints_path)]
    print(f"{len(recordings)} videos, {len(recordings) - len(todo)} already done")
    if not todo:
        return

    started = time.perf_counter()
    total_frames = 0
    failed = []
    # The bar counts frames, because the videos differ a lot in length.
    size = sum(len(r.load_joints()) for r in todo)
    with ProcessPoolExecutor(args.workers) as pool, tqdm(total=size, unit="frame") as bar:
        jobs = {pool.submit(extract, r): r for r in todo}
        for job in as_completed(jobs):
            recording = jobs[job]
            try:
                name, frames, found, fps = job.result()
            except Exception as error:
                failed.append(recording.name)
                log(f"{recording.name} FAILED {error}")
                tqdm.write(f"{recording.name} FAILED: {error}")
                continue
            total_frames += frames
            log(f"{name} frames={frames} pose_found={found} fps={fps:.1f}")
            bar.set_postfix_str(name)
            bar.update(frames)

    overall = total_frames / (time.perf_counter() - started)
    log(f"RUN frames={total_frames} workers={args.workers} fps={overall:.1f} failed={len(failed)}")
    print(f"{total_frames} frames at {overall:.1f} FPS overall")
    if failed:
        raise SystemExit(f"Failed: {', '.join(failed)}")


if __name__ == "__main__":
    main()
