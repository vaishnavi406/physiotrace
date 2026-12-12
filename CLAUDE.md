# TrustPose: can we trust MediaPipe's confidence in home rehab?

College mini project (CSE Data Science, BIT). This repo is a fork of PhysioTrace (MIT licence, by the Hack the Change 2026 team). Keep their LICENSE file and credit them in the README.

The original team's brief is imported here: @AGENTS.md. Where it and this file disagree, this file wins.

## The problem in one paragraph
Webcam rehab apps run MediaPipe Pose and use its per-landmark **visibility** score to throw away bad frames, each with a different guessed cutoff (e.g. 0.3, 0.7). Nobody has checked, for single-camera rehab exercise video, whether that score actually goes down when the joint angle is wrong, and early evidence (infant pose study) suggests it can be misleading for lying-down poses. If bad frames slip through, the doctor sees fake angles and fake progress.

## Research questions
- **RQ1 (calibration):** Does MediaPipe visibility predict per-frame joint-angle error on rehab exercises? How good are common cutoffs (0.3, 0.5, 0.7, 0.9)?
- **RQ2 (better detector):** Can a lightweight detector using visibility plus simple geometric checks flag bad frames better than visibility alone, on unseen subjects?
- **RQ3 (does it matter):** Does removing flagged frames improve rep-level angle accuracy and correct/incorrect exercise detection?
- **RQ4 (lying down):** Is visibility less trustworthy when the person is lying down (COCO/MPII lying subsets) than upright?

## Two parts of this repo
- `research/`: offline Python study on public data. Produces the detector and all results for the paper.
- The existing PhysioTrace app (Next.js frontend, FastAPI backend, Postgres/Supabase): we integrate the trained detector so every rep is marked **trusted** or **unclear**, and doctors see progress from trusted reps only.

## Rules for the agent
- Do ONE phase at a time. Stop after each phase, tell me how to run and check it, update `PROGRESS.md`, and commit.
- Before changing app code, read how the existing code works. Do not break existing tests; run them after every app change.
- Never commit data: `research/data/` and `research/cache/` are in .gitignore.
- Video never leaves the patient's device by default. The backend receives keypoints only, and therapists review the skeleton replay. The original consent-based clip upload stays in the code behind a config flag that is **off by default**.
- Research code: Python 3.11, its own venv in `research/.venv`, pinned `research/requirements.txt`, pytest tests for all pure logic (angles, mapping, features, metrics).
- MediaPipe **Tasks API** (`PoseLandmarker`, full model) in VIDEO running mode. Save visibility AND presence for every landmark.
- Every number in a results table must come from a script in `research/` that regenerates it. No hand-typed results.
- Evaluation is always **leave-one-subject-out** (no subject in both train and test).
- Plain code, small modules, no over-engineering. If something about the data is unclear, ask me instead of guessing.

## Data
- `research/data/rehab24-6/`: REHAB24-6 from Zenodo (videos.zip, 2d_joints.zip, joints_names.txt, Segmentation.csv, Segmentation.txt). 10 subjects, 6 exercises, 2 RGB cameras, motion-capture joints projected to 2D per camera, rep segmentation and correct/incorrect labels. Cite: Černek, Sedmidubský, Budíková (2024).
- COCO val2017 keypoints (later phase): fully public, 17 keypoints.
- MPII (optional, later): 16 keypoints plus activity labels.

## Decisions from Phase 0
These were agreed after the Phase 0 report. Where they differ from the phase descriptions below, they win.

1. **Repo:** work in `physiotrace/`. This file and `research/` live inside it.
2. **Video upload:** keep the feature, behind a config flag that defaults to OFF. Therapists review the skeleton replay instead. (App change, done in Phase 7.)
3. **Error (revised before Phase 3):** the main corrected error removes a bias that never uses the test subject's own data: for each joint × camera × exercise, the median signed difference (MediaPipe minus ground truth) over all OTHER subjects' usable frames. The earlier per-joint, per-video median bias could absorb a tracking failure that lasted a whole video, so it is kept as a sensitivity analysis only; key Phase 3 results are reported both ways. Raw error is a secondary result. "Bad frame" = corrected error > 10°, with 5° and 15° as sensitivity checks.
4. **Foreshortening:** a frame where either ground-truth segment's 2D length is below 50% of its per-video median is marked "angle undefined". Exclude these from error stats and report how many there are. The detector may still use foreshortening features computed from MediaPipe only.
5. **Other people:** before running MediaPipe, crop each video to the subject with one fixed per-video bounding box from the ground-truth joints (union over rep frames, padded 20%; frames outside reps are left out because the arms-out calibration poses widen the box and let bystanders in). Also report results excluding the 386 multi-person reps.
6. **Data:** exclude the 15 reps with faulty ground truth. Keep subject 10. Keep subjects 1 and 2, and add lighting (dim vs normal) as an analysis factor.
7. **Phase 7 tracking loss:** also log tracking-lost events per session, so the trust score isn't inflated.
8. **Phase 4 detector:** train the deployable detector on data subsampled to 10 FPS, using only features the app has (no presence). Export it as a logistic regression in JSON with pure-Python inference. All other models are for the paper only, as a comparison.
9. **Phase 7 charts:** simple progress charts only (ROM and trust ratio per session).
10. **Camera 18:** check whether the c18 `.npy` coordinates are in the original (non-transposed) orientation and need rotating to match the transposed video. If the fit can't be fixed, use camera 17 only for the main results and report camera 18 separately.
11. **Wrong person (rule frozen 2026-12-10):** a frame is "wrong person" if MediaPipe's hip midpoint is too far from the ground-truth hip midpoint. Distance is scaled by the diagonal of the ground-truth skeleton's bounding box (median over the video's rep frames). The global cutoff is the 99.9th percentile of that distance over all reps with nobody else in view, rounded up to two decimals; if push-ups score much higher than the other exercises (99.9th percentile at least 1.5 times theirs), each exercise and camera with at least 5,000 clean frames gets its own cutoff the same way, and smaller groups use the global one. `research/wrong_person.py` computes the cutoffs and saves them to `research/results/phase1/wrong_person.json`. Report every cutoff in a table with a 95% confidence interval from a bootstrap over whole reps, the distribution per exercise and camera, and the frames and reps affected per camera. Check at least 5 flagged frames by eye. In Phase 3 these frames are their own category, separate from ordinary tracking errors, and results are reported with and without them.
12. **Phase 4 bone length:** bone-length change (and the other per-rep reference values, such as torso length and the foreshortening ratio) is measured against that rep's own median, not the whole video's, because the deployed backend only ever sees one rep's keypoints. This keeps the tested logistic regression identical to the shipped one.
13. **Phase 4 temporal model:** runs on CPU-only PyTorch, installed only in `research/.venv`, as a research-only exception to the AGENTS.md accelerator rule. The app's dependencies are not touched. Small model (one GRU layer or a 1D CNN, 15-frame windows at 10 FPS, no presence), same leave-one-subject-out folds, early stopping on training subjects only and a fixed epoch cap. If CPU training is too slow, train on a stratified sample of windows (state the size) and still evaluate on all test frames.

## Phases

### Phase 0: Explore (no code changes)
Report back:
1. PhysioTrace structure: where MediaPipe runs in the frontend, where the rep rule classifier lives (frontend and the backend re-run), how "inconclusive" reps reach the therapist review queue, the DB tables for reps/sessions, how tests run.
2. REHAB24-6 structure: file naming, what each file contains, joint order and units, how video frames map to joint frames (both 30 FPS, check alignment), how Segmentation.csv identifies subject, exercise, camera, rep start/end and correctness. List the 6 exercises.
3. Anything that blocks the plan below.

### Phase 1: Extract MediaPipe keypoints
`research/extract.py`: run PoseLandmarker on every REHAB24-6 video (both cameras), save per-frame 33 landmarks (x, y in pixels, z, visibility, presence) to `research/cache/` (parquet or npz, one file per video). Resumable, with a progress bar. Log FPS. Test on one short video first.

### Phase 2: Ground truth angles and per-frame error
- Map MediaPipe landmarks to REHAB24-6 joints (shoulder, elbow, wrist, hip, knee, ankle, left/right). Document the mapping in `research/MAPPING.md`.
- Joint triplets: elbow (shoulder-elbow-wrist), shoulder (hip-shoulder-elbow), hip (shoulder-hip-knee), knee (hip-knee-ankle).
- Compute 2D angles from MediaPipe and from the 2D ground-truth joints in the same camera view, per frame.
- Per-frame absolute angle error per joint. Note: the two skeletons define joints slightly differently, so report the per-joint mean bias and also an error after removing each subject's median bias (both versions are kept).
- Sanity plots for 3 random videos: MediaPipe angle vs truth over time.
Output: one tidy table, one row per (video, frame, joint), with error, the triplet's min visibility and presence, subject, exercise, camera, rep id, correctness.

### Phase 3: RQ1, is visibility honest?
`research/analysis/calibration.py`:
- "Bad frame" = error > 10° (also report 5° and 15°).
- Spearman correlation between visibility and error, overall and per joint, exercise and camera.
- AUROC of (1 - visibility) for detecting bad frames.
- For cutoffs 0.3, 0.5, 0.7, 0.9: % frames kept, % bad frames caught, mean error of kept frames.
- Report everything with and without "wrong person" frames (decision 11), and show them as their own category.
- Risk-coverage curve: mean error vs fraction of frames kept, sorted by visibility.
Save tables (CSV and markdown) and figures to `research/results/rq1/`.

### Phase 4: RQ2, a better detector
Per-frame, per-joint features (no ground truth used as input):
- Min visibility of the triplet. (Presence only in the extra 30 FPS row below.)
- Bone-length deviation: current 2D segment length / that subject-video's median length.
- Jitter: landmark displacement vs previous frame, normalised by torso length.
- Angle velocity and acceleration outliers.
- Limb foreshortening ratio and left/right segment-length asymmetry.
- Distance of the landmarks from the image border.
Also test window-based features: the rolling mean and standard deviation of visibility, jitter and angle velocity over 0.5 s (5 frames at 10 FPS). Report every model with and without them. A window never crosses from one video into another.

Compare these, all with the same features and the same leave-one-subject-out splits. The main comparison uses the app's setup for every model, 10 FPS and no presence, so the logistic regression we test is the one we ship:
1. Visibility alone (baseline)
2. Logistic regression
3. Random forest
4. Gradient boosting (LightGBM or XGBoost)
5. A small MLP
6. A temporal model over 1.5 s, 15 frames at 10 FPS (1D CNN or GRU)

Windows are defined in seconds, so they cover the same time at any frame rate.

Add one extra row, for the best model only (highest AUROC): the same model at 30 FPS with presence, to show how much the app's limits cost. Score it on the same frames as the main comparison.

Any tuning, scaling or early stopping uses the training subjects only, never the held-out one.

Report for each model:
- AUROC, risk-coverage area, and bad-frame recall at equal coverage (the same % of frames kept), each with a 95% confidence interval from a bootstrap over subjects. Where intervals overlap, write "no clear difference" and don't pick a winner.
- Training time and inference time per frame, all on the same machine.
- A feature importance plot for the models that support one.

The logistic regression stays the deployable model, exported as JSON with its feature list and threshold (decision 8). The other models are for the paper only.

### Phase 5: RQ4, lying down
- COCO val2017 keypoint annotations: select single, well-annotated people (at least 12 labelled keypoints). "Lying" = ground-truth shoulder-midpoint to hip-midpoint line within 30° of horizontal; "upright" = within 30° of vertical.
- Run MediaPipe on each person crop, map 33 to COCO 17, compute keypoint error normalised by torso length.
- Repeat the RQ1 calibration analysis for lying vs upright. Is visibility less honest when lying?
- If lying samples are too few (< 200), add COCO train2017 annotations, and MPII if needed.
Save to `research/results/rq4/`.

### Phase 6: RQ3, does filtering help?
Using Segmentation.csv reps:
- Rep-level max/min angle error vs truth: all frames vs frames kept by visibility cutoffs vs frames kept by our detector.
- Correct/incorrect rep classification with a simple baseline (angle features + random forest, leave-one-subject-out) under the same three filtering options.
Save to `research/results/rq3/`.

### Phase 7: Integrate into the app
- Backend: when the API re-runs the rules on a rep's keypoints, run our detector per frame. Store per rep: trusted-frame ratio, main reason (e.g. low visibility, bone-length jump, out of frame), and a status of **trusted** or **unclear** (threshold in config).
- **Unclear** reps go to the existing therapist review queue with the reason shown.
- Doctor dashboard: progress charts use trusted reps only, plus a small "data trust" indicator per session.
- Patient live view: a gentle hint when tracking is poor ("Move so your knee is visible").
- Add a DB migration, API tests and frontend tests. Keep everything existing working.

### Phase 8: Paper outputs
`research/report.md`: methods, dataset description, results tables, figures, limitations (healthy subjects, lab setting, 2D angles, joint-definition offsets, COCO lying images are not clinical), and future work (UCO supine exercises, SLP).

## Done means
All research scripts rerun from scratch to the same results, all tests pass, the app runs locally with the demo, and PROGRESS.md explains how to reproduce everything.
