# TrustPose progress

The plan and the decisions made so far are in [CLAUDE.md](CLAUDE.md).

| Phase | Status |
|---|---|
| 0. Explore | Done |
| 1. Extract MediaPipe keypoints | Done |
| 2. Angles and per-frame error | Done |
| 3. RQ1, is visibility honest? | Done |
| 4. RQ2, a better detector | Done |
| 5. RQ4, lying down | Done (COCO proxy and REHAB24-6 push-ups) |
| 6. RQ3, does filtering help? | Done (DTW negative result, random forest main result) |
| 7. Integrate into the app | Done |
| 7b. TrustPose redesign (minimal app) | Done, screenshots wait for Supabase keys |
| 8. Paper outputs | Figures and tables done; report.md to write |

**Research is frozen (2026-12-12).** The research analyses in `research/` are
final: no further analyses. Remaining work is Phase 8 (paper write-up from the
existing results).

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

## Phase 4: RQ2, a better detector

Run from `research/` after Phase 3 (PyTorch needs its own index:
`uv pip install --python .venv/Scripts/python.exe torch==2.15.0+cpu --index-url https://download.pytorch.org/whl/cpu`):

```
.venv/Scripts/python.exe -m pytest                 # 66 tests
.venv/Scripts/python.exe features.py               # about 6 minutes
.venv/Scripts/python.exe -m analysis.detector      # about 1.5 hours
.venv/Scripts/python.exe -m analysis.temporal      # about 30 minutes
.venv/Scripts/python.exe -m analysis.ablation      # about 4 minutes
.venv/Scripts/python.exe -m analysis.rq2_report    # about 8 minutes
.venv/Scripts/python.exe export_detector.py
```

- `features.py`: per-frame, per-joint features from MediaPipe only, inside
  each rep (decision 12): visibility, bone-length change, foreshortening,
  left/right asymmetry, jitter, angle speed and acceleration with their
  outlier scores, distance to the image border, the joint, and optional 0.5 s
  window features. Writes `cache/phase4/features_10fps.parquet` (655,158 rows)
  and `features_30fps.parquet` (1,965,508 rows, with presence).
- `analysis/detector.py`: visibility alone, logistic regression, random
  forest, LightGBM and an MLP, each with and without window features, same
  leave-one-subject-out folds; then the best model at 30 FPS with presence,
  scored on the same frames.
- `analysis/temporal.py`: one GRU layer over 15 frames at 10 FPS, trained on
  all windows (CPU was fast enough, so no sample), early stopping on one
  training subject, at most 20 epochs (4 to 7 were used).
- `analysis/rq2_report.py`: `results/rq2/rq2.md`, `all_results.csv`, and the
  head-to-head at equal data loss (`equal_loss.csv`).
- `analysis/ablation.py`: the joint-identity ablation (below), added to
  `rq2.md` and saved as `ablation.csv` and `within_joint.csv`.
- `export_detector.py` and `detector_runtime.py`: the deployable logistic
  regression in `models/detector.json`, scored in plain Python (tested to match
  scikit-learn). Window features did not clearly help it, so it uses the 18
  per-frame features. Its threshold (0.267) flags 20% of training frames.

To check it worked: `results/rq2/rq2.md` and `models/detector.json` match the
committed ones.

### Findings (10 FPS, no presence, leave one subject out)

- **Every detector beats visibility alone on all three measures.** AUROC:
  visibility 0.655 (0.628 to 0.686); logistic regression 0.789 (0.767 to
  0.818); random forest with windows 0.819 (0.795 to 0.846), the highest.
- **The models are not clearly different from each other.** Every model's
  intervals overlap the deployable logistic regression's, so there is no
  clear difference between them.
- **At equal data loss** (each discards 20.0% of frames, like the visibility
  0.7 cutoff), visibility lets 64.3% of bad frames through; the deployable
  logistic regression 49.0% (44.9% to 52.3%); the best, random forest with
  windows, 44.7% (39.8% to 48.4%).
- Window features add little (logistic regression 0.789 to 0.793).
- **The app's limits cost little:** the random forest at 30 FPS with presence
  reaches 0.822, against 0.819 at 10 FPS without it.
- Logistic regression is the fastest to train (15 s for 10 folds) and to run
  (0.8 µs per frame-joint); the GRU is the slowest (1,537 s, 8.8 µs).
- Most useful signals: angle acceleration, foreshortening and visibility. The
  joint itself also matters, because some joints (elbows) are bad far more
  often than others (hips).

**How much of the gain comes from joint identity?** Little of it. The
deployable logistic regression improves on visibility alone from AUROC 0.655
to 0.789 (+0.134) and from 64.3% to 49.0% of bad frames let through at 20.0%
discard (15.3 points fewer). Without the joint features it still reaches
0.772 (0.755 to 0.793) and 49.4% (46.1% to 52.0%): it keeps 87% of the AUROC
gain and 97% of the let-through gain, and its intervals overlap the full
model's, so the joint adds no clear difference. Inside each joint, where
knowing the joint can't help, the model still beats visibility: mean AUROC
over the eight joints 0.737 (0.726 to 0.765) against 0.611 (0.581 to 0.646),
with no overlap. The joint does carry real information on its own: a prior
that only knows the joint, camera and exercise (AUROC 0.736, 56.3% let
through) already beats visibility alone, and adding visibility to the joint
does not clearly improve on it (0.725, 55.3%). So visibility tells us less
than knowing which joint is being measured, and the detector's lead comes
mainly from the geometric and motion features, not from the joint.

## Phase 5: RQ4, lying down

### Part 1: COCO, a supplementary proxy test

COCO photos are a **proxy** for lying-down exercise, not rehab data: the people
are not exercising, the keypoints are human-clicked, and each person is one
still frame. This part is kept small and is a stress test only.

Download `annotations_trainval2017.zip` from cocodataset.org into
`research/data/coco/` and unzip `person_keypoints_val2017.json` and
`person_keypoints_train2017.json` into `research/data/coco/annotations/`.
Images are fetched one by one from their COCO url (plain http; https fails the
certificate check). Then, from `research/`:

```
.venv/Scripts/python.exe -m pytest                    # 77 tests
.venv/Scripts/python.exe -m coco.select               # candidates, about 1 minute
.venv/Scripts/python.exe -m coco.contact_sheets D:/trustpose_coco_check   # optional, for checking by eye
.venv/Scripts/python.exe -m coco.sample               # verified lying + matched upright
.venv/Scripts/python.exe -m coco.run_pose             # MediaPipe, about 20 minutes with downloads
.venv/Scripts/python.exe -m analysis.coco_lying       # about 1 minute
```

- `coco/select.py`: people from val2017 and train2017, not crowd, at least 12
  labelled keypoints, box size (square root of area) at least 100 px, and alone
  (no other person's box overlaps the 20%-padded crop). **Lying** = torso
  (shoulder midpoint to hip midpoint) within 30° of horizontal and legs within
  45°; **upright** = torso and legs within 30° of vertical; everything in
  between is dropped. Both use ground-truth keypoints only, never MediaPipe.
  This gives 262 lying candidates and 11,673 upright people.
- **Manual check of the 262 lying candidates.** Contact sheets (COCO labels
  only, not committed: they show people) were screened with AI assistance and
  verified by one author, with the rule "body resting on a surface, roughly
  flat; unsure = drop". 140 were kept, so **the angle rule's precision is
  140 / 262 = 53.4%**. Most drops were motorcycle riders leaning into a turn,
  jumps and wipeouts. The kept annotation IDs are in
  `research/coco/verified_lying.csv` (IDs only). 14 kept people lie on a board
  in water (surfers) and are tagged, and results are given with and without
  them. The stricter legs-within-30° rule keeps 117 of the 140 and is a
  sensitivity check on the verified set only. MPII is not used.
- `coco/sample.py`: for each lying person, the 3 unused upright people closest
  in size (log scale, fixed seed): 420 upright people, with the same size
  distribution (median 258 px in both groups).
- `coco/run_pose.py`: PoseLandmarker (full model, IMAGE mode, because these are
  still photos) on each padded crop.
- `analysis/coco_lying.py`: joint-angle error for the same 8 joints as
  REHAB24-6, only where all three COCO keypoints are labelled visible (v = 2),
  with no bias correction. It tests (a) visibility alone and (b) a logistic
  regression on per-frame features only (visibility, left/right asymmetry,
  border distance, the joint), retrained on REHAB24-6 and applied to COCO
  unchanged. **The full temporal detector (`models/detector.json`) is not
  evaluated on lying poses**: its rep-median and motion features need video.
  Intervals are 95% from 1,000 draws of whole images. Bad joint = error > 10°;
  15° is a sensitivity check because the labels are human-clicked. Writes
  `results/rq4/coco.md` and `coco.csv`.

To check it worked: `results/rq4/coco.md` matches the committed one.

### Findings, part 1 (COCO proxy, all 140 verified lying vs 420 upright)

- **MediaPipe fails more often on lying people.** No pose found: 11.4%
  (6.4% to 16.6%) lying against 5.5% (3.4% to 7.7%) upright, a difference of
  6.0 points (0.6 to 11.3). Bad joints (error > 10°): 51.8% against 26.7%,
  25.1 points more (20.0 to 30.0). The same holds without the surfers, with the
  stricter legs rule, and at 15°.
- **But visibility is not clearly less honest when lying.** Its AUROC is 0.663
  lying and 0.630 upright: no clear difference (-0.020 to 0.082), in every
  subset and at 15°. Visibility separates good and bad joints about as poorly
  in both groups; it just doesn't drop enough to reflect how much more often
  lying joints are wrong.
- **The per-frame LR does not transfer to photos.** On REHAB24-6 it reaches
  0.745 against 0.655 for visibility, but on COCO it is 0.621 lying and 0.630
  upright, no better than visibility. Its extra features (asymmetry, border)
  were learned on one lab's camera setup.

### Part 2: horizontal body on REHAB24-6 (push-ups)

Push-ups (Ex3) are the only REHAB24-6 exercise with the body horizontal; the
other five (arm abduction, arm VW, leg abduction, lunge, squat) are upright.
Camera 17 films push-ups side-on and camera 18 head-on, so the comparison is
made over all frames and also within one view (push-ups side-on vs upright
exercises side-on, and the same head-on; the view is taken per rep).

Run from `research/` after Phase 4 (it reads
`cache/phase4/predictions_10fps.parquet`; nothing is retrained):

```
.venv/Scripts/python.exe -m analysis.horizontal       # about 2 minutes
```

It compares the bad-frame rate (main error > 10°), the AUROC of visibility
alone, of the deployed logistic regression and of the best Phase 4 model
(random forest with windows), and the deployed model's gain over visibility.
Intervals are 95% from 1,000 draws of whole subjects shared by both groups, so
each difference has its own interval (push-ups have subject 10 but not 7; a
draw counts a subject in every group it has frames in). Writes
`results/rq4/rehab_horizontal.md` and `rehab_horizontal.csv`.

### Findings, part 2 (REHAB24-6, leave one subject out, 10 FPS)

- **MediaPipe is wrong more often on push-ups.** Bad frames: 23.8% (17.3% to
  30.4%) against 16.8% (14.5% to 19.2%) for upright exercises, 7.0 points more
  (1.6 to 12.4). Higher in both views: side-on +5.5 points, head-on +9.7.
- **Visibility is more honest on push-ups, not less.** AUROC 0.713 against
  0.646, a difference of 0.066 (0.015 to 0.115), and higher in both views.
  This matches the COCO result: lying or horizontal bodies get more errors,
  but visibility does not become less informative about them.
- **The detectors work equally well on push-ups.** The deployed logistic
  regression scores 0.789 on push-ups and 0.788 on upright exercises (no clear
  difference); the random forest also shows no clear difference.
- **But the detector's lead over visibility is smaller on push-ups.** Side-on
  the gain is 0.132 against 0.220 (difference -0.087, -0.122 to -0.042), and
  head-on it is -0.022 (-0.107 to 0.111) against 0.146: on head-on push-ups
  the deployed detector is no better than visibility alone.

### Phase 5 answer to RQ4

On both COCO photos and REHAB24-6 push-ups, MediaPipe makes more errors when
the body is lying or horizontal (about 25 points more bad joints on COCO, 7
points more bad frames on push-ups) and, on COCO, finds no person twice as
often. Visibility does not become less honest: its AUROC is not clearly lower
on COCO and is higher on push-ups. The practical problem is that a horizontal
body simply gives more bad frames, and on head-on push-ups the geometric
detector adds nothing over visibility.

## Phase 6: RQ3, does filtering help?

The question: do bad MediaPipe frames cause wrong exercise feedback (a correct
rep called incorrect, or an incorrect rep called correct), and do visibility
0.7 or the detector reduce it at equal data loss? Labels: REHAB24-6's
correctness label per rep. Each rep is scored once per camera (2,114 rep
views: 1,116 correct, 998 incorrect).

**Rep trust rule (also the app's default).** A joint-frame is trusted when the
detector's score is below the threshold in `models/detector.json` (0.267). A
rep is **Unclear** (no feedback given) when fewer than 50% of its joint-frames
are trusted. The 50% default is `UNCLEAR_BELOW` in `research/config.py`;
Phase 7 uses the same rule and default.

### Part 1: DTW template scorer (negative result)

`research/dtw.py` ports the DTW rep scoring from the original TrustPose
prototype (`d:/rehab1`, commit f887a5c, `rehab/scoring.py`): resample to 100
points, exact DTW with the same tie order, distance = mean difference in
degrees along the path. It runs many pairs at once in numpy, so research needs
no fastdtw. `tests/test_dtw.py` checks the port against values saved from the
original code (`tests/fixtures/dtw_original.json`, made by
`tests/fixtures/make_dtw_fixture.py` in the original project's venv).

Run from `research/` after Phase 4:

```
.venv/Scripts/python.exe -m analysis.feedback          # about 15 minutes, 10 processes
.venv/Scripts/python.exe -m analysis.feedback_joints   # about 5 minutes
```

- **Scorer:** a rep's distance is the mean over the 8 joints of the DTW
  distance to the nearest reference. References: each training subject's most
  typical correct rep (the original `pick_reference` rule) for the same
  exercise, camera, side and view; never one from the rep's own subject. The
  "incorrect" threshold per exercise and camera has the best balanced accuracy
  on the training subjects' reps.
- **Strict leave one subject out.** The detector (same 18 features and
  pipeline as `detector.json`) is refit without the held-out subject, and the
  training subjects' own frames are scored by fits that also leave them out
  (90 fits, cached in `cache/phase6/nested_scores.npz`). Its frame cutoff
  drops the same share of training frames as visibility < 0.7 (20.0%); the
  per-fold cutoffs are 0.252 to 0.276. Only the Unclear rule's 0.267 comes
  from all subjects.
- **Rows:** mocap angles (upper bound); MediaPipe, all frames; visibility
  >= 0.7; detector at equal data loss; visibility-weighted DTW; detector-weighted
  DTW (each point's difference weighted by visibility or 1 - detector score).
  All at 10 FPS on the same usable frames.
- **Equal abstention:** abstaining alone lowers wrong feedback, so every row
  except mocap is also scored when it abstains on the same 11% of reps, those
  with the lowest mean visibility or mean detector trust.
- Writes `results/rq3/feedback.md` (and `feedback.csv`,
  `feedback_by_group.csv`, `feedback_separability.csv`,
  `feedback_push_ups.csv`) and `results/rq3/feedback_joints.md`.

To check it worked: those files match the committed ones.

### Findings, part 1 (DTW)

- **Template DTW against other subjects' correct reps does not separate
  correct from incorrect reps on REHAB24-6, even on mocap angles.** Balanced
  accuracy with mocap angles is 49.1% (46.4% to 52.4%), at chance, and no row
  is clearly better: MediaPipe 52.2%, visibility 0.7 50.5%, detector 53.1%,
  visibility-weighted 52.8%, detector-weighted 51.6%, all with overlapping
  intervals. The same at equal abstention (51.3% to 54.0%).
- **The distance itself carries little signal.** AUROC of the distance for
  spotting incorrect reps is 0.526 (0.481 to 0.577) on mocap angles. It works
  only for push-ups (0.86 and 0.81 by camera) and a little for arm VW (0.64
  side-on). For squats and lunges it is below 0.5: incorrect reps are closer
  to the references than correct ones.
- **No single joint rescues it** (`feedback_joints.md`): one joint's distance
  on mocap angles gives AUROC 0.34 to 0.70 outside push-ups (up to 0.85 there).
  REHAB24-6's mistakes mostly do not show up as 2D angle curves that differ
  from other people's correct reps.
- So with this scorer, bad frames cannot be shown to cause wrong feedback: the
  scorer is wrong about as often on perfect angles.
- **Exploratory, push-ups only** (chosen after seeing the results; 192 rep
  views, 9 subjects): balanced accuracy 77.4% (69.3% to 86.0%) on mocap angles
  against 69.2% (55.6% to 84.8%) for MediaPipe, mostly from more false alarms
  (31.5% against 15.2%). Visibility 0.7 gives 71.7% (abstaining on 20.8% of
  push-up reps), detector filtering 66.6%, detector-weighted DTW 77.0% (65.7%
  to 90.5%). The intervals all overlap, so there is no clear difference.

### Part 2: random forest on per-rep angle summaries (main result)

The scorer pre-specified in CLAUDE.md. Run from `research/` after
`analysis.feedback` (it reuses the cached nested detector scores):

```
.venv/Scripts/python.exe -m pytest                     # 102 tests
.venv/Scripts/python.exe -m analysis.rf_feedback       # about 6 minutes
```

- **Features:** for each of the 8 joint angles, min, max, range, mean, standard
  deviation, mean absolute velocity and time to peak (56), plus camera, side
  and view. A joint with fewer than 3 kept frames is left missing. Weighted
  rows use weighted statistics (weighted 5th and 95th percentiles in place of
  min and max).
- **Model:** one random forest per exercise, fixed settings (300 trees, at
  least 3 reps per leaf, square root of the features per split, balanced class
  weights, seed 0), incorrect when its probability is above 0.5. Nothing is
  tuned. Strict leave one subject out; each forest trains only on the
  training reps its row would answer.
- Same rows, frames, detector folds, Unclear rule, equal abstention (11%) and
  subject bootstrap as part 1. Each row is also compared with "MediaPipe, all
  frames" as a paired difference (shared subject draws).
- **Stop rule, set before the run:** if the forest on mocap angles did not
  clearly beat chance (lower end of its balanced-accuracy interval below
  0.60), Phase 6 would stop and conclude that scoring, not pose error, is the
  bottleneck.
- Writes `results/rq3/rf_feedback.md`, `rf_feedback.csv` and
  `rf_feedback_by_group.csv`.

To check it worked: those files match the committed ones.

### Findings, part 2 (random forest)

- **Stop rule met, narrowly.** On mocap angles the forest reaches 64.5%
  (60.8% to 68.8%) balanced accuracy, so the comparison is informative, but
  the scorer is weak even with perfect angles.
- **Pose error costs little.** MediaPipe on all frames reaches 61.5% (58.5% to
  64.6%); mocap is 3.0 points better (-1.3 to +6.6), no clear difference.
  False alarms (correct reps called incorrect) are 40.6% with MediaPipe against
  35.7% with mocap; missed errors are about the same (36.4% against 35.3%).
- **Visibility 0.7 filtering makes feedback worse:** 58.8%, 2.7 points below
  using all frames (-4.7 to -0.3), while also giving no feedback on 10.2% of
  reps. Removing frames before computing the summaries hurts more than the bad
  frames do.
- **The detector does not clearly help either:** filtering at equal data loss
  62.4%, +0.9 points (-1.3 to +2.9); detector-weighted statistics 61.0%; it
  leaves only 1.1% of reps Unclear. Visibility-weighted statistics 60.0%. No
  clear difference from using all frames.
- **At equal abstention (11%)** every row is within 2 points of all frames
  (60.3% to 62.1%), no clear differences.
- **By exercise:** best for leg abduction (0.77 and 0.78 on mocap), push-ups
  (0.79 and 0.73) and arm VW head-on (0.68); lunges stay at chance even on
  mocap (0.44 and 0.46). Intervals per exercise and camera are wide (9 or 10
  subjects, 96 to 210 rep views).

### Phase 6 answer to RQ3

On REHAB24-6, bad MediaPipe frames are not what limits correct/incorrect
feedback. With perfect (mocap) angles a pre-specified random forest is right
only about 65% of the time, and MediaPipe angles lose about 3 points of that,
with no clear difference. Filtering does not recover it: removing frames with
visibility below 0.7 makes feedback slightly but clearly worse, and the
detector, at the same data loss, is no better than using all frames. Template
DTW against other subjects' correct reps does not work at all, even on mocap
angles. So the feedback scorer, not pose error, is the bottleneck here. Where
the detector earns its place is in the angles themselves (Phase 4: fewer bad
frames let through at equal data loss), and in marking reps Unclear, not in
changing correct/incorrect decisions.

### Secondary analysis (added after Phase 6): range-of-motion error per rep

Added after the Phase 6 results, as a secondary analysis. Range of motion (ROM)
is what a therapist's progress chart would show, so this asks whether
filtering makes each rep's ROM closer to the mocap ROM. Run from `research/`
after `analysis.feedback` (it reuses the per-fold detector refits):

```
.venv/Scripts/python.exe -m analysis.rom               # under a minute
```

- ROM = largest minus smallest angle of a joint in a rep (at least 3 kept
  frames), per rep view and joint. Error = |MediaPipe ROM - mocap ROM| on the
  same rep. A constant offset between the skeletons cancels out.
- Rows: MediaPipe all frames; visibility >= 0.7; the detector at equal data
  loss (each held-out subject's frames scored by its own fold's refit, frames
  above that fold's cutoff removed). Compared on the 13,687 rep-joints every row
  can measure (of 16,841). 95% intervals from draws of whole subjects; the
  difference from all frames uses the same draws.
- Writes `results/rq3/rom.md`, `rom.csv` and `rom_by_group.csv`.

Findings:

- **MediaPipe overstates ROM:** mean ROM error 8.2° (7.0° to 9.5°) on all
  frames, 22.5% of rep-joints off by more than 10°, and on average +4.3° (3.1°
  to 5.4°) too large: brief tracking spikes widen the max minus min.
- **Visibility 0.7 changes almost nothing:** 8.2°, no clear difference
  (-0.2° to +0.1°), with 22.3% off by more than 10°. It cannot measure 16.5% of
  rep-joints (too few frames left).
- **The detector overcorrects:** mean error 10.3° (9.6° to 11.0°), 2.0° worse
  than all frames (+1.0° to +2.9°); ROM is now on average 3.3° too small
  (-4.4° to -2.0°). Off by more than 10°: 23.7%, no clear difference.
- **It depends on the exercise.** The detector clearly lowers ROM error where
  MediaPipe overstates ROM most, e.g. arm abduction from camera 18 (12.1° to
  4.9°) and leg abduction side-on (5.9° to 4.8°). It clearly raises it for
  fast or large movements: arm VW (camera 18: 6.6° to 19.6°), push-ups (11.1°
  to 16.8° and 8.8° to 13.3°) and squats side-on (9.6° to 13.5°), where
  removing flagged frames cuts the ROM short.
- So for progress charts, removing detector-flagged frames before taking max
  minus min is not safe as it stands: it trades a too-large ROM for a too-small
  one. A rep-level Unclear flag is the safer use of the detector.

### Secondary check (added after Phase 6): does the rep-level trust signal predict ROM error?

Added after the Phase 6 results, as the last research check before the
freeze. It tests the signal the app ships, a rep-joint's trusted-frame ratio,
without removing any frames. Run from `research/` after `analysis.feedback`:

```
.venv/Scripts/python.exe -m analysis.trust_signal      # under a minute
```

- All frames kept. Bad rep-joint = ROM error > 10° against mocap (ROM as in
  the section above), 16,841 rep-joints, 26.4% bad.
- Trusted ratio = share of the rep-joint's frames with detector score below
  0.267 (the app's rule), each subject scored by its own fold's refit (strict
  leave one subject out; only 0.267 comes from all subjects). Compared with the
  rep-joint's mean visibility. AUROC with 95% intervals from draws of whole
  subjects, and the paired difference on the same draws.
- Writes `results/rq3/trust_signal.md`, `trust_signal.csv` and
  `trust_signal_quartiles.csv`.

Findings:

- **The trusted ratio predicts large ROM errors, and better than visibility.**
  AUROC 0.776 (0.754 to 0.800) against 0.641 (0.615 to 0.672) for mean
  visibility; difference +0.135 (+0.111 to +0.161).
- **By exercise and camera** it is clearly better in 8 of the 12 groups (e.g.
  arm VW head-on +0.237, push-ups side-on +0.214) and never clearly worse; no
  clear difference for arm VW side-on, push-ups head-on, leg abduction side-on
  and both lunge views. It is weakest for squats and lunges (AUROC 0.65 to
  0.69).
- **Quartiles:** rep-joints in the lowest trusted-ratio quartile (ratio 0 to
  0.62) have a mean ROM error of 21.5° (17.3° to 25.7°), 56.2% of them over 10°;
  those with every frame trusted (ratio 1.0, 57% of rep-joints, so this "top
  quartile" is larger than a quarter) have 4.6° (4.1° to 5.2°), 9.7% over 10°.
  For mean visibility the lowest and highest quartiles give 17.7° and 6.4°.
- So the app's use of the detector, flagging a rep as Unclear from its
  trusted-frame ratio while charting ROM from all frames, is supported. Removing
  flagged frames is not (see the ROM section above).

## Phase 7: the detector in the app

Built as the user asked: simple, no new pages, no review workflow, no new libraries.

**What it does**
- **Browser detector.** `frontend/src/features/physio/trust.ts` is a plain
  TypeScript copy of `research/features.py` (`rep_features`) and
  `research/detector_runtime.py`. It samples each rep to 10 FPS (the first frame
  in each 100 ms) and scores every frame-joint with `detector.json`. The JSON is a
  copy of `research/models/detector.json`; a test checks they are identical.
- **Per rep, per joint.** ROM is max minus min of the joint angle over ALL
  sampled frames (no frame removal, see the ROM check in Phase 6). A joint is
  Trusted if at least 50% of its frames score below 0.267, otherwise Unclear. The
  rep's own ROM and flag come from the joints the exercise measures: the more
  trusted knee for squats, both shoulders (mean ROM, both must be Trusted) for
  shoulder abduction. A therapist exercise on other landmarks uses its own angle
  and the pooled share of all 8 joints.
- **One config file.** `frontend/src/features/physio/trust-config.ts`:
  `DETECTOR_THRESHOLD` (0.2668973591814431, from detector.json), `TRUSTED_SHARE`
  (0.5) and `CLIP_UPLOAD` (false).
- **Patient screen.** The live session counts every rep, shows the last rep's ROM,
  and on an Unclear rep shows one hint: "Move so your whole body is visible." The
  correct/incorrect banner, the incorrect-rep replay pause and "waiting for
  review" are gone. History shows ROM and a Trusted/Unclear badge instead of the
  verdict. The demo buttons are "Good rep" and "Poorly tracked rep".
- **Clinician screen.** The therapist's first page is now Patients & plans
  (the review queue is hidden, not deleted). Each patient card has one ROM
  progress chart (per session mean of Trusted reps only, last 90 days, one line
  per exercise) and the five most recent sessions, with a "Data trust: n of m
  reps" badge and Unclear reps greyed.
- **Verdict hidden.** The rule classifier still runs and its columns are still
  stored, so nothing old breaks, but no screen shows it and nothing routes on it.
- **Privacy.** The backend receives keypoints plus `rom`, `trusted`,
  `trusted_share` and per-joint trust. Clip upload is behind `CLIP_UPLOAD`
  (frontend) and `CLIP_UPLOAD` env / `settings.clip_upload` (backend), both off
  by default; with it off the API answers 403 and the consent choice is hidden.
- **Database.** One migration, `20261212010000_trustpose.sql`: four nullable
  columns on `exercise_reps` and `record_care_rep` with a new `p_trust` argument.
  Reps saved before Phase 7 have no ROM and are left out of the chart.

**Check it**
```
cd frontend && npm test && npm run typecheck     # 29 tests, incl. trust.test.ts
cd backend && uv run pytest                      # 34 passed, 3 skipped
cd research && .venv/Scripts/python -m pytest    # 106 passed
```
`trust.test.ts` compares the TypeScript scores with Python's on
`ml/fixtures/trust_rep.json`, a synthetic 75-frame squat with one leg lost and a
wrist leaving the picture (no REHAB24-6 data). Every frame-joint score matches to
1e-9, and so do the ROM and trusted share. Regenerate the fixture with
`cd research && PYTHONPATH=. .venv/Scripts/python tests/fixtures/make_trust_fixture.py`.
The browser puts normalised points on a 480 px tall frame (`PIXEL_HEIGHT`)
because the features add a tiny constant (1e-6) that is not scale-free; the
fixture uses the same height.

**Try it:** `cd frontend && npm run dev`, open `/demo`, start the squat, press
"Good rep" and "Poorly tracked rep", then switch to Therapist.

**Not done:** the migration was not applied to a live Supabase project here (no
local database). It was compared line by line with the current
`record_care_rep`. Tracking-loss logging per session (decision 7) was left out
to keep this phase to the user's six points.

## Phase 7b: TrustPose redesign

The app was cut down to TrustPose's own minimal product (plan approved by the
user on 2026-12-13). Research and detector logic are unchanged.

**Kept:** one sign-in page (email and password, role and a required consent
box at sign-up), patient Home / Session / Summary, clinician Patients and
Patient detail (ROM chart from Trusted reps, recent sessions with "Data trust:
n of m reps", assign and edit exercises), the browser detector and its fixture
test.

**Removed:** the admin console, review queue, correct/incorrect verdict (UI,
browser classifier, backend classifier and database columns), clip upload and
storage, custom exercises and their offline trainer (`ml/` except the trust
fixture), the demo, Google sign-in, the AI assistant, the template's `notes`,
`profiles` and `ai_usage` tables, and the old docs and screenshots.

**Changed on purpose:**
- Rep cutting keeps at most 0.5 s of standing still before a rep (was 3 s, only
  needed for the old video replay). Long still lead-ins padded a rep's
  trusted-frame share and could hide Unclear reps.
- Role values are `patient` and `clinician`; columns `therapist_id` became
  `clinician_id`.
- A clinician adds a patient by email; only patient accounts are found, the
  patient sees "Your clinician: …" on Home and can remove the link.
- Consent: `care_profiles.consent_at` stores when the person agreed. The
  database refuses a sign-up without it.

**Database:** `20261213010000_trustpose_cleanup.sql` plus
`20261213020000_storage_policies.sql`. Earlier migrations are unchanged, so an
existing database upgrades with these files. Applied to a fresh Supabase project
on 2026-12-13: row level security is on for every table, `anon` has no grants,
and a 32-check probe with real tokens for two unlinked patient/clinician pairs
passed (linked access works; cross-account reads, writes, deletes, direct RPC
calls and sign-up without consent are refused). See `backend/supabase/README.md`.

**Checked end to end** against that project with headless Chrome and a
REHAB24-6 squat video as the camera: sign-up with consent, add patient by email,
assign an exercise, live session (reps saved through the API; dim-light reps came
out Unclear with the hint), summary, and the clinician detail page (chart from
Trusted reps only, "Data trust: n of m reps"). The screenshots show a dataset
subject, so they are not in the repo.

**Check it**
```
cd frontend && npm test && npm run typecheck     # 18 tests
cd backend && uv run pytest                      # 24 tests
cd research && .venv/Scripts/python -m pytest    # 106 tests (unchanged)
```

### 2026-12-13 follow-ups

- **Account deletion** (`20261213030000_account_deletion.sql`): deleting a
  patient deletes all their data; deleting a clinician deletes only their links
  and prescriptions, and patients keep every measurement. Three database tests in
  `backend/tests/test_account_deletion.py` (rolled back, skipped without
  `SUPABASE_DB_URL`). `psycopg[binary]` is a new dev-only dependency for them.
- **Unclear hint** is now "Tracking was unclear. Make sure your whole body is
  visible and the room is well lit." (one constant, on the session screen and
  the summary).
- **The 8° squat counted as Trusted** was a real REHAB24-6 rep (PM_029 rep 7,
  mostly one knee) measured correctly; the counter and the ROM report chose
  different knees. Details, ground-truth ROM table (`scripts/rep_rom_floor.py`)
  and a proposed minimum-ROM rule are in `docs/decisions.md`.
- **Both rules applied:** a rep's headline ROM and trust flag come from the side
  that moved most, with both sides shown ("L 9° · R 35°") on the summary and in
  the clinician's session detail. A movement must reach a minimum range to count
  (squat 25°, shoulder abduction 40°), editable per prescription as "Minimum
  range (°)" (`20261213040000_min_rom.sql`). Checked end to end with a 60°
  minimum: shallower squats were not counted and the patient saw why.
- **Rule 1 revised:** the headline side is the Trusted side that moved most
  (else the side that moved most, flagged Unclear), and the minimum-range check
  uses the same choice. In a dim-light rerun, Unclear reps fell from 9 of 14 to
  2 of 14 on the same stored reps. App changes are frozen from here unless a bug
  turns up in the user's own webcam test.
- **Clinician notes and report (2026-12-16, on request):** one optional note per
  session (assigned clinician writes, patient reads on Home and Summary), a
  print-friendly report with a date range and a per-rep CSV. Migration
  `20261216010000_session_notes.sql`; RLS checked in `backend/tests/test_session_notes.py`.
  See `docs/decisions.md`.

## Phase 8: paper figures and tables

Run from `research/`: `.venv/Scripts/python -m analysis.paper` (about a minute).
It reads only existing results (`results/rq1` to `rq4`) plus the cached frame
table for the risk-coverage curve, and writes `results/paper/`:

- Figures (PNG at 300 dpi and SVG): `rq1_risk_coverage` (visibility vs random
  vs oracle, per camera) and `architecture` (the app as built).
- Tables (Markdown and CSV): `rq1_visibility_cutoffs`, `rq2_detector_comparison`,
  `rq2_equal_data_loss`, `rq2_joint_ablation`, `rq2_within_joint_auroc`,
  `rq4_coco_lying_vs_upright`, `rq4_pushups_vs_upright`, `rq3_rf_feedback`,
  `rq3_dtw_feedback_negative`, `rq3_rom_error`, `rq3_trust_signal`,
  `rq3_trust_signal_quartiles`, plus `rq1_risk_coverage_curve.csv`.
- `results_summary.md`: every headline number with its source file and script.

Check: the AURC values in the figure titles match `results/rq1/key.csv`
(visibility 5.32°, random 7.14°, oracle 2.20° for both cameras), and the curve
CSV's mean per camera gives the same values.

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

- **The joint prior uses the camera, which the app doesn't know.** The
  ablation's joint-only baseline uses joint, camera and exercise, so it is
  slightly optimistic for the app. The deployable model uses only the joint.
- **Model intervals overlap.** With 10 subjects, the 95% intervals are wide;
  comparing overlapping intervals is cautious and can miss real differences.

### COCO lying test (Phase 5, part 1)

- **COCO is a proxy.** The people are not doing rehab exercises, and lying in
  photos (sleeping, lounging, surfing) is not the same as a supine exercise.
- **COCO keypoints are human-clicked, not motion capture.** Click noise of a
  few pixels can move an angle by several degrees on small limbs, so part of
  the "error" is label noise; this is why 15° is also reported.
- **The lying set was checked by one author** (with AI-assisted screening),
  with no second rater, so the 53.4% precision and the kept set carry one
  person's judgement.
- **Single still frames.** MediaPipe runs in IMAGE mode, without the tracking
  that VIDEO mode uses, so failure rates may be higher than in video.

### Push-ups as the horizontal case (Phase 5, part 2)

- **One exercise.** Push-ups are the only horizontal exercise, so
  "horizontal" is mixed up with everything else about push-ups (fast
  movement, arms bearing weight, the body close to the floor). They are prone
  and active, not a supine exercise.
- **9 subjects per group**, and not the same nine, so the intervals are wide.

### Feedback scoring (Phase 6)

- **REHAB24-6 correctness labels are per rep and do not say what the mistake
  was,** so a scorer cannot be checked against the kind of error.
- **One threshold, 0.267, was set on all 10 subjects.** It only decides which
  reps are Unclear; everything else is refit per fold.
- **The push-ups analysis is exploratory,** picked after seeing that DTW works
  only there.
- **The random forest passed its stop rule narrowly** (lower bound 60.8% against
  60%), and its upper bound on mocap is only about 65%, which limits how much
  any frame filtering could show. A stronger scorer or richer labels might
  change the comparison.
- **The trust-signal check was added after Phase 6,** as the last analysis
  before the freeze. Its trusted-ratio quartiles are by value, and the top one
  holds the 57% of rep-joints with every frame trusted, so the two signals'
  quartiles are not the same size.
- **The ROM analysis was added after Phase 6** and is secondary. Its rows
  were fixed before running it; the signed-error column was added after the
  first run, to explain the direction of the detector's error.
- **The paired comparison with "MediaPipe, all frames" was added after the
  first random forest run,** to compare rows on the same subject draws; the
  rows, settings and stop rule were fixed before it.

### Wrong-person cutoff (rule frozen on 2026-12-10)

Each cutoff has a 95% confidence interval from a bootstrap over whole reps.

1. **The interval shows a bad rep's influence but doesn't remove it.** One bad rep can still set the cutoff. The sign of this is a wide interval.
2. **The upper end is probably too low.** A bootstrap can't draw a value larger than any in the data, so for a percentile as extreme as the 99.9th the true upper limit could be higher.
3. **The interval may be a little too narrow.** Reps from the same person are alike, but the bootstrap treats them as independent. With only 10 subjects, resampling people instead would be less stable.

## Future work

- **Own lying-exercise recordings, with ethics approval.** Record supine and
  side-lying rehab exercises (e.g. bridges, straight-leg raises) with a
  reference measurement, to test visibility on real lying-down exercise
  instead of the COCO proxy.

## Recorded videos (2026-12-17)

Patients can analyse a recorded exercise video instead of the live camera (see `docs/decisions.md`, 2026-12-17). Everything runs in the browser; the video is not uploaded.

New files in `frontend/src/features/physio/`: `correction.ts` (Kalman and bone-length depth correction), `checker3d.ts` with `checker3d.json` (the 3D checker), `recorded.ts` (rep cutting, ROM and trust for a whole video). In `frontend/src/features/trustpose/`: `recorded-video.ts` (MediaPipe frame by frame) and `recorded-session.tsx` (the screen). Backend: optional `rom_raw` and `source` on a rep's trust, migration `20261217010000_recorded_video.sql`.

Regenerate the model and test fixture from the outer TrustPose project: `research/.venv/Scripts/python export_browser.py` in `research/`.

Check:
- `cd frontend && npm test && npm run typecheck`: `checker3d.test.ts` (TypeScript gives Python's features, scores and angles) and `recorded.test.ts` (reps, ROM, minimum ROM, the far-knee case) pass.
- `cd backend && uv run pytest`: the video rep tests pass and `record_care_rep` receives the same body as before.
- Apply the migration, then in the app: Session, "Use a recorded video instead", pick a squat video, Analyse, Save. The Summary shows each rep's ROM with "raw n°, from a recorded video".

Manual check, not a results table: on 21 s of REHAB24-6 PM_008 camera 17 (squats, from 3 s to 24 s), the browser found 5 reps, each inside one of the 5 labelled reps, all Trusted.
