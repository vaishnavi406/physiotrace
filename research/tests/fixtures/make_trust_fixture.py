"""Write ml/fixtures/trust_rep.json: one synthetic squat rep and the detector's
scores for it, so the browser copy (frontend trust.ts) can be checked against
research/features.py and research/detector_runtime.py. No REHAB24-6 data.

    cd research && .venv/Scripts/python tests/fixtures/make_trust_fixture.py
"""

import json
import math
from pathlib import Path

import numpy as np

import detector_runtime
from config import DETECTOR_PATH
from features import rep_features
from angles import angle
from mapping import JOINTS, landmark_ids

OUT = Path(__file__).resolve().parents[3] / "ml" / "fixtures" / "trust_rep.json"
# HEIGHT matches PIXEL_HEIGHT in trust.ts, so the browser sees the same pixels.
WIDTH, HEIGHT, FPS, STEP = 640, 480, 30, 3
SEED = 7


def body(knee_angle):
    """A front-facing person in pixels, knees bending to knee_angle degrees."""
    points = np.tile([320.0, 120.0], (33, 1))
    bend = math.radians(180 - knee_angle) / 2
    for side, sign in ((0, -1), (1, 1)):
        shoulder, elbow, wrist, hip, knee, ankle = (
            (11, 13, 15, 23, 25, 27) if side == 0 else (12, 14, 16, 24, 26, 28))
        ankle_xy = np.array([320 + sign * 40, 440])
        knee_xy = ankle_xy + [sign * 90 * math.sin(bend), -90 * math.cos(bend)]
        hip_xy = knee_xy + [-sign * 90 * math.sin(bend), -90 * math.cos(bend)]
        points[ankle], points[knee], points[hip] = ankle_xy, knee_xy, hip_xy
        points[shoulder] = hip_xy + [0, -130]
        points[elbow] = points[shoulder] + [sign * 25, 70]
        points[wrist] = points[elbow] + [sign * 5, 65]
    return points


def make_rep():
    rng = np.random.default_rng(SEED)
    frames = 75
    knee = 175 - 80 * np.sin(np.linspace(0, math.pi, frames))
    landmarks = np.zeros((frames, 33, 5))
    for i in range(frames):
        landmarks[i, :, :2] = body(knee[i]) + rng.normal(0, 1.5, (33, 2))
        landmarks[i, :, 3] = rng.uniform(0.85, 1.0, 33)
        landmarks[i, :, 4] = 1.0
    # Lose the left leg for part of the rep: low visibility and jumping points.
    for i in range(30, 55):
        landmarks[i, [23, 25, 27], 3] = rng.uniform(0.1, 0.4, 3)
        landmarks[i, [25, 27], :2] += rng.normal(0, 40, (2, 2))
    # The right wrist slides out of the picture.
    landmarks[60:, 16, 0] = WIDTH - rng.uniform(0, 4, frames - 60)
    return landmarks


def main():
    landmarks = make_rep()
    model = detector_runtime.load(DETECTOR_PATH)
    sampled = landmarks[::STEP]
    features = rep_features(sampled, WIDTH, HEIGHT, FPS // STEP)
    threshold = model["threshold"]
    joints = {}
    for joint in JOINTS:
        rows = features[joint]
        scores = []
        for k in range(len(sampled)):
            row = {name: float(values[k]) for name, values in rows.items()}
            row.update({f"is_{other}": float(other == joint) for other in JOINTS})
            scores.append(detector_runtime.bad_frame_probability(model, row))
        bend = angle(*(sampled[:, i, :2] for i in landmark_ids(joint)))
        joints[joint] = {
            "scores": scores,
            "rom": float(bend.max() - bend.min()),
            "trusted_share": float(np.mean(np.array(scores) < threshold)),
        }
    frames = [
        {
            "t": round(i * 1000 / FPS),
            "aspect_ratio": WIDTH / HEIGHT,
            "points": [
                {"x": float(p[0] / WIDTH), "y": float(p[1] / HEIGHT), "z": 0.0,
                 "visibility": float(p[3])}
                for p in frame
            ],
        }
        for i, frame in enumerate(landmarks)
    ]
    OUT.write_text(json.dumps({"seed": SEED, "frames": frames, "joints": joints}), encoding="utf-8")
    trusted = {joint: round(j["trusted_share"], 2) for joint, j in joints.items()}
    print(f"{len(frames)} frames -> {OUT}\ntrusted share: {trusted}")


if __name__ == "__main__":
    main()
