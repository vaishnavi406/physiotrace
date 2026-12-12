# TrustPose progress

The plan and the decisions made so far are in [CLAUDE.md](CLAUDE.md).

| Phase | Status |
|---|---|
| 0. Explore | Done |
| 1. Extract MediaPipe keypoints | Done |
| 2. Angles and per-frame error | Done |
| 3. RQ1, is visibility honest? | Done |
| 4 to 8 | Not started |

## Setup (once)

From `research/`, with Python 3.11 and [uv](https://docs.astral.sh/uv/):

```
uv venv --python 3.11 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
```

Put REHAB24-6 from Zenodo (record 13305826) in `research/data/rehab24-6/`:
`videos/Ex1..Ex6/*.mp4` from videos.zip, `2d_joints/Ex1..Ex6/*-30fps.npy`
from 2d_joints.zip, plus `Segmentation.csv`, `Segmentation.txt` and
`joints_names.txt`. 3d_joints.zip is not needed. The dataset is CC BY-NC 4.0.

## Phase 1: extract MediaPipe keypoints

Run from `research/`:

```
.venv/Scripts/python.exe -m pytest              # 23 tests
.venv/Scripts/python.exe extract.py             # about 1.5 h with 8 workers
.venv/Scripts/python.exe check_alignment.py     # writes results/phase1/alignment.md
.venv/Scripts/python.exe wrong_person.py        # writes results/phase1/wrong_person.md and .json
```

- `extract.py` runs PoseLandmarker (full model, VIDEO mode, same settings as
  the app) on all 128 videos: 64 recordings, two cameras. PM_121 is skipped
  because all its reps have faulty ground truth. Each video is first cropped
  to one fixed box around the ground-truth joints in its rep frames, padded
  20%. Output: `cache/keypoints/<video>-<camera>.npz` with 33 landmarks per
  frame (x, y in full-video pixels, z, visibility, presence; NaN when no pose).
  It is resumable: stop it any time and run it again. Speed is logged to
  `cache/extract.log`: about 8 FPS per process, about 62 FPS with 8 workers on
  this laptop.
- `check_alignment.py` checks orientation, timing and fit of the ground truth.
- `wrong_person.py` sets the wrong-person cutoffs (decision 11) and saves five
  random flagged frames to `cache/wrong_person/` (not committed: they show people).

To check it worked: `cache/keypoints/` has 128 files, `cache/extract.log`
ends with `failed=0`, and the two results files match the numbers below.

### Findings

- MediaPipe found a pose in 99.94% (c17) and 99.98% (c18) of all frames, and
  in every rep frame.
- **Camera 18 needs no fix (decision 10).** Its joints already match the
  transposed video: "as given" is the closest of 16 flips, turns and side
  swaps in all 64 videos, for both cameras. Camera 18 stays in the main results.
- **Timing:** the joints match the video with no shift. Camera 17: all 64
  videos within 1 frame. Camera 18: 58 within 1 frame; the 6 others are mostly
  side views, where movement is toward the camera and timing is hard to
  measure, and their camera 17 copies match. 84 joint files have one frame
  more than the video; the extra last frame is dropped.
- **Wrong person:** the global cutoff is 0.10 body sizes (95% CI 0.10 to
  0.11). Push-ups scored 1.46 times the other exercises, just under the 1.5
  limit, so every group uses the global cutoff. 159 frames in 11 reps are
  flagged, all on camera 18 and all in reps with nobody else in view; none in
  the 386 multi-person reps. All five example frames show the right person
  with a hip error (side-view leg abduction, front-view push-ups). So after
  cropping no real wrong-person frame was found, and the flagged frames are
  ordinary tracking errors. As decided, Phase 3 still keeps them as their own
  category and reports results with and without them.

## Phase 2: angles and per-frame error

Run from `research/` after Phase 1:

```
.venv/Scripts/python.exe -m pytest              # 44 tests
.venv/Scripts/python.exe build_table.py         # about 15 s
.venv/Scripts/python.exe plot_angles.py
```

- `mapping.py` and `MAPPING.md`: which MediaPipe landmark matches which
  REHAB24-6 joint, and the four angle triplets on each side.
- `angles.py`: 2D angle, segment lengths, the "angle undefined" rule
  (decision 4) and the median bias (decision 3).
- `build_table.py` writes `cache/phase2/frames.parquet` (not committed), one
  row per video, camera, rep frame and joint: 2,028,880 rows. It also writes
  `results/phase2/bias.md` and `results/phase2/undefined.md`.
- `plot_angles.py` draws MediaPipe against the ground truth for three random
  videos (fixed seed) to `results/phase2/angles_*.png`.

To check it worked: the table has 2,028,880 rows, and the two results files and
three plots match the committed ones.

### Findings

- 3.1% of rows have an undefined angle (63,372) and are left out; MediaPipe
  found a pose in every rep frame.
- **Bias correction changed before Phase 3 (decision 3 revised).** The main
  error now removes the median difference for the same joint, camera and
  exercise over all other subjects, so it never uses the test subject's own
  data. The first version, the median over each video's own frames, could
  absorb a whole-video tracking failure; it stays in the table as
  `error_video`, for a sensitivity analysis only.
- Frames over 10°:

  | Camera | Main error (other subjects) | Per-video (sensitivity) | Raw |
  |---|---|---|---|
  | c17 | 16.2% | 11.6% | 21.2% |
  | c18 | 18.7% | 14.1% | 25.1% |
- Video biases are mostly small (SD 2 to 8° across videos), but in some videos
  MediaPipe is wrong the same way for the whole video. Then the "bias" is a
  tracking failure: camera 18 right elbow in PM_013 has a bias of 122° with
  visibility 0.02. 27 of 1,024 video-joint biases are more than 15° from their
  joint and camera's typical bias. See the limitation below.

## Phase 3: RQ1, is visibility honest?

Run from `research/` after Phase 2:

```
.venv/Scripts/python.exe -m analysis.calibration     # about 15 minutes
```

- `metrics.py`: AUROC (ties count half), a bootstrap over subjects for its
  95% interval, the risk-coverage curve and its area, cutoff results and
  Spearman. Tested against scikit-learn.
- The AUROC interval resamples whole subjects (10 drawn with replacement per
  draw), never single frames; `tests/test_metrics.py` checks this.
- `analysis/calibration.py` writes `results/rq1/rq1.md`, one CSV per table
  (`key`, `cutoffs`, `thresholds`, `categories`, `groups`), and two figures:
  `risk_coverage.png` and `error_by_visibility.png`. Most of the time goes on
  the 1,000 bootstrap draws for each AUROC interval.

To check it worked: `results/rq1/` has 5 CSV files, `rq1.md` and 2 figures,
and the key table matches the numbers below.

### Findings (main error, both cameras, all usable frames)

- **Visibility is only weakly honest.** Spearman -0.20; AUROC for bad frames
  (> 10°) 0.656 (95% CI 0.628 to 0.687). Camera 17: 0.668; camera 18: 0.641.
- **Common cutoffs let most bad frames through.** At 0.7, 80% of frames are
  kept and only 35.7% of bad frames are removed; mean error falls from 7.14° to
  5.74°. At 0.9: 68% kept, 49.7% of bad frames removed.
- **Visibility mostly separates the extremes.** Error rises sharply below
  about 0.2, but between 0.2 and 0.95 the median and 90th-percentile error
  barely change (`error_by_visibility.png`).
- Sorting by visibility gives a risk-coverage area of 5.32°, against 7.14° for
  no sorting and 2.20° for a perfect sort.
- Weakest for hips (AUROC 0.53 to 0.54), right knee (0.55) and squats (0.57);
  strongest for arm abduction and push-ups (0.71 to 0.72).
- **Robust to the analysis choices:** per-video bias (sensitivity): AUROC 0.675;
  raw error: 0.683. Without wrong-person frames: unchanged (0.656). Without
  multi-person reps: 0.640. Dim and normal lighting: 0.662 and 0.653.
- The 1,168 wrong-person rows (159 frames, all camera 18) have a median
  visibility of 0.973 and a median error of 3.3°, the same as good frames:
  more evidence that they are not real wrong-person frames.

## Exceptions to the original team's rules

- **CPU-only PyTorch, research only.** AGENTS.md says ML uses CUDA PyTorch or
  MLX, never CPU-only torch. This laptop has no NVIDIA GPU, so the Phase 4
  temporal model uses CPU-only PyTorch installed only in `research/.venv`
  (decision 13). The app's dependencies (`backend/pyproject.toml`) are
  unchanged and still follow the rule.

## Limitations

For the paper. Add to this list as they come up.

### Data and ground truth

- The crop box comes from the ground-truth joints, which a real app would not
  have. It removes bystanders the app would see.
- The wrong-person rule found no real wrong-person frames after cropping; the
  159 frames it flags are hip tracking errors. Its 99.9th percentile cutoff
  flags about 0.1% of good frames by design.
- Timing could not be confirmed in 6 camera 18 side-view videos (see Phase 1).

- **Bias correction leaves person-to-person offsets in the error.** The main
  error removes one offset per joint, camera and exercise, learned from other
  subjects. Differences in body shape and marker placement between people stay
  in the error, so it is a little pessimistic. The per-video version removes
  them but can also hide a tracking failure that lasts a whole video (27 of
  1,024 video-joint biases are over 15° from the typical one); it is reported
  as a sensitivity analysis.

### Wrong-person cutoff (rule frozen on 2026-12-10)

Each cutoff has a 95% confidence interval from a bootstrap over whole reps.

1. **The interval shows a bad rep's influence but doesn't remove it.** One bad rep can still set the cutoff. The sign of this is a wide interval.
2. **The upper end is probably too low.** A bootstrap can't draw a value larger than any in the data, so for a percentile as extreme as the 99.9th the true upper limit could be higher.
3. **The interval may be a little too narrow.** Reps from the same person are alike, but the bootstrap treats them as independent. With only 10 subjects, resampling people instead would be less stable.
