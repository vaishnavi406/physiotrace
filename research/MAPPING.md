# MediaPipe to REHAB24-6 mapping

The code is in `mapping.py`; `tests/test_mapping.py` checks it.

## Points

REHAB24-6 names its joints after the bone that starts there, so "LeftArm" is
the shoulder joint and "LeftShoulder" is the collarbone. Left and right are the
person's own, in both skeletons. Phase 1 confirmed this: for all 128 videos the
joints match MediaPipe better as given than with the sides swapped
(`results/phase1/alignment.md`).

| Point | MediaPipe landmark | REHAB24-6 joint |
|---|---|---|
| Left shoulder | 11 left_shoulder | 7 LeftArm |
| Left elbow | 13 left_elbow | 8 LeftForeArm |
| Left wrist | 15 left_wrist | 9 LeftHand |
| Left hip | 23 left_hip | 16 LeftUpLeg |
| Left knee | 25 left_knee | 17 LeftLeg |
| Left ankle | 27 left_ankle | 18 LeftFoot |
| Right shoulder | 12 right_shoulder | 12 RightArm |
| Right elbow | 14 right_elbow | 13 RightForeArm |
| Right wrist | 16 right_wrist | 14 RightHand |
| Right hip | 24 right_hip | 21 RightUpLeg |
| Right knee | 26 right_knee | 22 RightLeg |
| Right ankle | 28 right_ankle | 23 RightFoot |

## Angles

Each angle is the 2D angle at the middle point, from 0 to 180 degrees, in the
same camera's pixels for both skeletons.

| Joint | Points |
|---|---|
| Elbow | shoulder, elbow, wrist |
| Shoulder | hip, shoulder, elbow |
| Hip | shoulder, hip, knee |
| Knee | hip, knee, ankle |

That gives eight joints: these four on each side.

## Known differences between the skeletons

The motion-capture joints are centres of rotation fitted to markers on the
skin. MediaPipe's landmarks are its guess at points on the visible body. They
are not the same points, most clearly at the hip, where the mocap hip joint is
higher than MediaPipe's. So each joint's angle has a steady offset that
depends on the person and the view. Phase 2 removes it with the median
difference per video, camera and joint (decision 3), and reports it in
`results/phase2/bias.md`.

## Frames

The joint files and videos are both 30 FPS and start together (Phase 1 timing
check). Segmentation.csv frame numbers are used as 0-based indexes into both.
Whether they are really 0- or 1-based is not documented; one frame at a rep's
edge makes no practical difference.
