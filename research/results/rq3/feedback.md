# RQ3: wrong exercise feedback caused by bad frames (REHAB24-6)

Made by `python -m analysis.feedback`. Each rep (one camera's view) is judged
correct or incorrect by DTW against correct reference reps from the training
subjects (nearest of one typical rep per training subject, same exercise, camera,
side and view), with the "incorrect" threshold per exercise and camera chosen on
the training subjects only. Strict leave one subject out throughout, including
the detector, which is refit without the held-out subject (nested for the
training subjects). 10 FPS, the same usable frames in every row.

- 2,114 rep views: 1,116 correct, 998 incorrect (dataset labels).
- Visibility < 0.7 removes 20.0% of frames; the detector's cutoff is set
  per fold to remove the same share of training frames (equal data loss).
  The per-fold cutoffs run from 0.252 to 0.276.
- Unclear (abstain): fewer than 50% of the rep's joint-frames trusted.
  Trusted = visibility >= 0.7 (visibility rows), or detector score below
  0.267, the threshold in models/detector.json (detector rows; the
  app's rule). That threshold was set on all 10 subjects, the only number here
  not refit per fold.
  Equal abstention: every row except mocap abstains on the 11% least
  trusted reps by mean visibility or mean detector trust (the highest abstention of
  any row at the main setting, rounded up).
- False alarm: a correct rep judged incorrect. Missed error: an incorrect rep judged
  correct. Both are shares of the reps that got an answer. Balanced accuracy =
  1 - (false alarm + missed error) / 2.
- 95% intervals from 1000 draws of whole subjects. Run time 14 minutes.

## Main: unclear when under 50% trusted

| Row | Unclear | False alarm | Missed error | Balanced accuracy |
|---|---|---|---|---|
| mocap angles | 0.0% (0.0 to 0.0) | 48.6% (41.0 to 56.4) | 53.2% (44.3 to 61.6) | 49.1% (46.4 to 52.4) |
| MediaPipe, all frames | 0.0% (0.0 to 0.0) | 52.2% (45.0 to 59.2) | 43.4% (36.1 to 49.3) | 52.2% (49.0 to 56.0) |
| visibility >= 0.7 | 10.2% (6.8 to 13.8) | 51.4% (45.8 to 57.8) | 47.5% (36.2 to 54.2) | 50.5% (48.1 to 54.1) |
| detector, equal data loss | 1.1% (0.4 to 1.8) | 48.7% (42.3 to 53.6) | 45.1% (39.0 to 51.7) | 53.1% (50.9 to 55.7) |
| visibility-weighted DTW | 10.2% (6.8 to 13.8) | 47.5% (37.3 to 56.0) | 46.9% (36.3 to 55.1) | 52.8% (50.2 to 55.9) |
| detector-weighted DTW | 1.1% (0.4 to 1.8) | 53.3% (45.3 to 59.9) | 43.6% (35.3 to 50.2) | 51.6% (48.2 to 55.3) |

## Equal abstention (11% of reps)

| Row | Unclear | False alarm | Missed error | Balanced accuracy |
|---|---|---|---|---|
| MediaPipe, all frames | 11.3% (7.7 to 15.4) | 50.6% (43.2 to 57.6) | 42.8% (34.7 to 48.2) | 53.3% (49.8 to 57.2) |
| visibility >= 0.7 | 11.3% (7.7 to 15.4) | 53.1% (45.6 to 60.6) | 44.4% (35.2 to 50.9) | 51.3% (48.0 to 55.0) |
| detector, equal data loss | 11.5% (7.6 to 15.7) | 45.5% (41.4 to 49.4) | 46.4% (40.7 to 51.7) | 54.0% (51.4 to 56.7) |
| visibility-weighted DTW | 11.3% (7.7 to 15.4) | 48.5% (38.6 to 57.9) | 45.0% (34.6 to 52.2) | 53.3% (49.9 to 57.0) |
| detector-weighted DTW | 11.5% (7.6 to 15.7) | 53.9% (43.1 to 62.9) | 42.0% (32.4 to 49.9) | 52.1% (49.1 to 55.1) |

## Does the DTW distance separate correct from incorrect reps at all?

AUROC of the nearest-reference distance for spotting incorrect reps, over all
reps with a reference, before any threshold or abstention. 0.5 is chance.
The mocap row is the ceiling for any filtering of MediaPipe frames.

| Row | All (95% CI) | Ex1 c17 | Ex1 c18 | Ex2 c17 | Ex2 c18 | Ex3 c17 | Ex3 c18 | Ex4 c17 | Ex4 c18 | Ex5 c17 | Ex5 c18 | Ex6 c17 | Ex6 c18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mocap angles | 0.526 (0.481 to 0.577) | 0.52 | 0.54 | 0.64 | 0.56 | 0.86 | 0.81 | 0.46 | 0.56 | 0.49 | 0.42 | 0.38 | 0.42 |
| MediaPipe, all frames | 0.544 (0.500 to 0.589) | 0.54 | 0.52 | 0.69 | 0.59 | 0.83 | 0.82 | 0.60 | 0.50 | 0.46 | 0.43 | 0.40 | 0.41 |
| visibility >= 0.7 | 0.555 (0.515 to 0.600) | 0.56 | 0.50 | 0.70 | 0.57 | 0.85 | 0.80 | 0.59 | 0.53 | 0.51 | 0.47 | 0.40 | 0.43 |
| detector, equal data loss | 0.556 (0.521 to 0.589) | 0.50 | 0.43 | 0.64 | 0.60 | 0.65 | 0.83 | 0.59 | 0.48 | 0.49 | 0.53 | 0.52 | 0.55 |
| visibility-weighted DTW | 0.543 (0.502 to 0.587) | 0.53 | 0.50 | 0.69 | 0.62 | 0.75 | 0.82 | 0.60 | 0.51 | 0.49 | 0.41 | 0.41 | 0.41 |
| detector-weighted DTW | 0.540 (0.495 to 0.583) | 0.53 | 0.48 | 0.68 | 0.66 | 0.83 | 0.82 | 0.61 | 0.51 | 0.47 | 0.42 | 0.38 | 0.39 |

## Exploratory: push-ups only, both cameras

Push-ups are the one exercise where the DTW distance separates the labels on
mocap angles, so this asks, for push-ups only, whether MediaPipe errors and
filtering change feedback quality. Exploratory: chosen after seeing the results,
and only 192 rep views from 9 subjects.

| Row | Distance AUROC | Unclear | False alarm | Missed error | Balanced accuracy |
|---|---|---|---|---|---|
| mocap angles | 0.832 (0.740 to 0.934) | 0.0% (0.0 to 0.0) | 15.2% (6.2 to 22.6) | 30.0% (12.8 to 47.7) | 77.4% (69.3 to 86.0) |
| MediaPipe, all frames | 0.830 (0.674 to 0.971) | 0.0% (0.0 to 0.0) | 31.5% (12.5 to 46.7) | 30.0% (6.4 to 54.4) | 69.2% (55.6 to 84.8) |
| visibility >= 0.7 | 0.831 (0.708 to 0.956) | 20.8% (12.0 to 30.6) | 27.8% (13.3 to 41.2) | 28.8% (0.0 to 54.4) | 71.7% (57.5 to 88.2) |
| detector, equal data loss | 0.738 (0.588 to 0.900) | 0.5% (0.0 to 1.4) | 30.8% (8.6 to 50.9) | 36.0% (9.8 to 62.3) | 66.6% (53.4 to 82.0) |
| visibility-weighted DTW | 0.792 (0.627 to 0.947) | 20.8% (12.0 to 30.6) | 25.3% (10.2 to 39.7) | 24.7% (3.3 to 43.9) | 75.0% (63.5 to 88.2) |
| detector-weighted DTW | 0.826 (0.677 to 0.964) | 0.5% (0.0 to 1.4) | 23.1% (3.8 to 41.1) | 23.0% (5.4 to 38.6) | 77.0% (65.7 to 90.5) |

## Balanced accuracy by exercise and camera (main setting)

Full rates (unclear, false alarm, missed error) for both settings are in
`feedback_by_group.csv`.

| Exercise | Camera | Reps | mocap angles | MediaPipe, all frames | visibility >= 0.7 | detector, equal data loss | visibility-weighted DTW | detector-weighted DTW |
|---|---|---|---|---|---|---|---|---|
| arm abduction | c17 | 178 | 0.56 (0.52 to 0.61) | 0.56 (0.44 to 0.67) | 0.53 (0.41 to 0.64) | 0.50 (0.40 to 0.57) | 0.49 (0.38 to 0.58) | 0.55 (0.44 to 0.66) |
| arm abduction | c18 | 178 | 0.54 (0.50 to 0.59) | 0.47 (0.44 to 0.49) | 0.45 (0.36 to 0.53) | 0.50 (0.45 to 0.57) | 0.50 (0.41 to 0.58) | 0.44 (0.36 to 0.49) |
| arm VW | c17 | 208 | 0.50 (0.42 to 0.59) | 0.63 (0.55 to 0.72) | 0.65 (0.57 to 0.74) | 0.55 (0.43 to 0.66) | 0.63 (0.54 to 0.72) | 0.61 (0.53 to 0.68) |
| arm VW | c18 | 208 | 0.51 (0.44 to 0.57) | 0.57 (0.51 to 0.62) | 0.56 (0.45 to 0.66) | 0.58 (0.54 to 0.62) | 0.57 (0.45 to 0.68) | 0.58 (0.52 to 0.63) |
| push-ups | c17 | 96 | 0.78 (0.69 to 0.87) | 0.62 (0.46 to 0.78) | 0.65 (0.46 to 0.90) | 0.60 (0.47 to 0.76) | 0.64 (0.41 to 0.84) | 0.72 (0.61 to 0.87) |
| push-ups | c18 | 96 | 0.77 (0.66 to 0.89) | 0.77 (0.61 to 0.94) | 0.75 (0.59 to 0.92) | 0.73 (0.58 to 0.92) | 0.80 (0.66 to 0.96) | 0.82 (0.69 to 0.96) |
| leg abduction | c17 | 210 | 0.41 (0.34 to 0.48) | 0.57 (0.46 to 0.70) | 0.52 (0.45 to 0.61) | 0.54 (0.47 to 0.63) | 0.58 (0.47 to 0.73) | 0.60 (0.52 to 0.72) |
| leg abduction | c18 | 210 | 0.50 (0.42 to 0.58) | 0.47 (0.38 to 0.54) | 0.48 (0.40 to 0.58) | 0.45 (0.36 to 0.53) | 0.50 (0.38 to 0.60) | 0.47 (0.38 to 0.54) |
| lunge | c17 | 174 | 0.44 (0.29 to 0.56) | 0.45 (0.33 to 0.54) | 0.51 (0.37 to 0.62) | 0.53 (0.49 to 0.57) | 0.50 (0.40 to 0.59) | 0.47 (0.33 to 0.59) |
| lunge | c18 | 174 | 0.40 (0.27 to 0.50) | 0.43 (0.30 to 0.50) | 0.43 (0.31 to 0.51) | 0.59 (0.53 to 0.65) | 0.51 (0.40 to 0.60) | 0.44 (0.29 to 0.53) |
| squat | c17 | 191 | 0.41 (0.37 to 0.49) | 0.51 (0.42 to 0.59) | 0.43 (0.35 to 0.50) | 0.43 (0.31 to 0.53) | 0.44 (0.35 to 0.51) | 0.41 (0.31 to 0.50) |
| squat | c18 | 191 | 0.39 (0.32 to 0.47) | 0.52 (0.43 to 0.62) | 0.56 (0.49 to 0.63) | 0.51 (0.42 to 0.61) | 0.59 (0.52 to 0.65) | 0.41 (0.29 to 0.54) |

## False alarms and missed errors by exercise and camera (main setting)

| Exercise | Camera | Row | Unclear | False alarm | Missed error |
|---|---|---|---|---|---|
| arm abduction | c17 | mocap angles | 0.0% | 11.1% (0.0 to 21.6) | 77.3% (64.8 to 89.5) |
| arm abduction | c17 | MediaPipe, all frames | 0.0% | 24.4% (9.9 to 40.9) | 63.6% (49.4 to 77.4) |
| arm abduction | c17 | visibility >= 0.7 | 6.7% | 15.3% (0.0 to 35.3) | 77.8% (58.9 to 93.4) |
| arm abduction | c17 | detector, equal data loss | 0.0% | 18.9% (0.0 to 38.6) | 81.8% (68.6 to 92.2) |
| arm abduction | c17 | visibility-weighted DTW | 6.7% | 27.1% (9.8 to 45.5) | 74.1% (55.4 to 90.4) |
| arm abduction | c17 | detector-weighted DTW | 0.0% | 21.1% (6.5 to 38.3) | 68.2% (52.4 to 83.1) |
| arm abduction | c18 | mocap angles | 0.0% | 64.4% (31.9 to 95.4) | 28.4% (0.0 to 55.6) |
| arm abduction | c18 | MediaPipe, all frames | 0.0% | 45.6% (19.7 to 72.9) | 61.4% (34.1 to 87.2) |
| arm abduction | c18 | visibility >= 0.7 | 21.3% | 36.4% (14.8 to 62.5) | 73.0% (48.7 to 93.2) |
| arm abduction | c18 | detector, equal data loss | 0.0% | 82.2% (59.5 to 100.0) | 18.2% (3.4 to 41.7) |
| arm abduction | c18 | visibility-weighted DTW | 21.3% | 36.4% (12.3 to 65.5) | 63.5% (40.3 to 83.5) |
| arm abduction | c18 | detector-weighted DTW | 0.0% | 76.7% (55.0 to 95.5) | 35.2% (11.7 to 59.3) |
| arm VW | c17 | mocap angles | 0.0% | 40.4% (23.5 to 56.0) | 58.8% (41.6 to 75.4) |
| arm VW | c17 | MediaPipe, all frames | 0.0% | 41.5% (26.2 to 56.6) | 31.6% (19.2 to 43.2) |
| arm VW | c17 | visibility >= 0.7 | 0.0% | 40.4% (20.3 to 61.3) | 28.9% (16.8 to 40.8) |
| arm VW | c17 | detector, equal data loss | 0.0% | 54.3% (38.2 to 69.5) | 36.0% (11.5 to 60.9) |
| arm VW | c17 | visibility-weighted DTW | 0.0% | 40.4% (23.8 to 56.6) | 33.3% (22.3 to 44.2) |
| arm VW | c17 | detector-weighted DTW | 0.0% | 43.6% (30.2 to 60.0) | 35.1% (23.8 to 45.0) |
| arm VW | c18 | mocap angles | 0.0% | 25.5% (5.7 to 47.9) | 72.8% (51.0 to 88.0) |
| arm VW | c18 | MediaPipe, all frames | 0.0% | 54.3% (34.4 to 74.7) | 32.5% (19.6 to 46.1) |
| arm VW | c18 | visibility >= 0.7 | 25.0% | 24.2% (9.2 to 45.2) | 64.4% (48.1 to 79.6) |
| arm VW | c18 | detector, equal data loss | 0.0% | 18.1% (5.6 to 30.9) | 65.8% (51.9 to 78.8) |
| arm VW | c18 | visibility-weighted DTW | 25.0% | 31.8% (12.1 to 58.5) | 54.4% (32.1 to 75.9) |
| arm VW | c18 | detector-weighted DTW | 0.0% | 35.1% (17.6 to 52.3) | 49.1% (32.1 to 62.7) |
| push-ups | c17 | mocap angles | 0.0% | 10.9% (1.4 to 22.9) | 34.0% (14.0 to 56.4) |
| push-ups | c17 | MediaPipe, all frames | 0.0% | 32.6% (11.4 to 51.4) | 44.0% (12.8 to 68.9) |
| push-ups | c17 | visibility >= 0.7 | 41.7% | 27.3% (2.6 to 53.4) | 43.5% (0.0 to 76.2) |
| push-ups | c17 | detector, equal data loss | 1.0% | 35.6% (13.3 to 56.4) | 44.0% (14.3 to 72.3) |
| push-ups | c17 | visibility-weighted DTW | 41.7% | 24.2% (0.0 to 55.0) | 47.8% (0.0 to 82.6) |
| push-ups | c17 | detector-weighted DTW | 1.0% | 17.8% (2.2 to 33.8) | 38.0% (10.9 to 61.5) |
| push-ups | c18 | mocap angles | 0.0% | 19.6% (2.2 to 35.1) | 26.0% (7.3 to 42.4) |
| push-ups | c18 | MediaPipe, all frames | 0.0% | 30.4% (8.6 to 52.2) | 16.0% (0.0 to 41.4) |
| push-ups | c18 | visibility >= 0.7 | 0.0% | 28.3% (4.4 to 50.9) | 22.0% (0.0 to 48.9) |
| push-ups | c18 | detector, equal data loss | 0.0% | 26.1% (0.0 to 49.1) | 28.0% (0.0 to 57.1) |
| push-ups | c18 | visibility-weighted DTW | 0.0% | 26.1% (0.0 to 49.1) | 14.0% (0.0 to 32.1) |
| push-ups | c18 | detector-weighted DTW | 0.0% | 28.3% (4.4 to 50.9) | 8.0% (0.0 to 20.7) |
| leg abduction | c17 | mocap angles | 0.0% | 60.0% (25.0 to 91.1) | 57.8% (18.5 to 86.4) |
| leg abduction | c17 | MediaPipe, all frames | 0.0% | 39.2% (23.0 to 54.4) | 47.8% (20.0 to 73.2) |
| leg abduction | c17 | visibility >= 0.7 | 0.5% | 49.2% (29.1 to 65.2) | 47.2% (19.0 to 73.3) |
| leg abduction | c17 | detector, equal data loss | 0.5% | 50.0% (30.0 to 66.4) | 41.6% (14.6 to 64.7) |
| leg abduction | c17 | visibility-weighted DTW | 0.5% | 37.5% (22.3 to 52.7) | 46.1% (17.1 to 72.4) |
| leg abduction | c17 | detector-weighted DTW | 0.5% | 37.5% (21.8 to 52.3) | 41.6% (16.3 to 63.6) |
| leg abduction | c18 | mocap angles | 0.0% | 62.5% (47.0 to 80.2) | 36.7% (15.2 to 62.6) |
| leg abduction | c18 | MediaPipe, all frames | 0.0% | 51.7% (26.2 to 76.2) | 54.4% (26.0 to 84.2) |
| leg abduction | c18 | visibility >= 0.7 | 25.2% | 30.5% (5.5 to 49.5) | 72.6% (44.9 to 100.0) |
| leg abduction | c18 | detector, equal data loss | 0.5% | 57.5% (28.0 to 85.0) | 52.8% (18.2 to 81.3) |
| leg abduction | c18 | visibility-weighted DTW | 25.2% | 45.3% (13.0 to 69.0) | 54.8% (26.1 to 86.4) |
| leg abduction | c18 | detector-weighted DTW | 0.5% | 55.8% (26.3 to 83.9) | 50.6% (19.0 to 81.9) |
| lunge | c17 | mocap angles | 0.0% | 69.2% (36.2 to 100.0) | 43.8% (8.3 to 77.2) |
| lunge | c17 | MediaPipe, all frames | 0.0% | 51.3% (16.1 to 84.3) | 58.3% (24.7 to 88.4) |
| lunge | c17 | visibility >= 0.7 | 0.0% | 53.8% (27.4 to 81.6) | 44.8% (20.9 to 67.8) |
| lunge | c17 | detector, equal data loss | 0.0% | 43.6% (20.0 to 66.7) | 51.0% (33.3 to 70.4) |
| lunge | c17 | visibility-weighted DTW | 0.0% | 52.6% (23.3 to 83.7) | 46.9% (19.0 to 71.6) |
| lunge | c17 | detector-weighted DTW | 0.0% | 50.0% (20.6 to 82.9) | 55.2% (21.4 to 83.2) |
| lunge | c18 | mocap angles | 0.0% | 62.8% (30.8 to 93.1) | 56.2% (19.5 to 84.0) |
| lunge | c18 | MediaPipe, all frames | 0.0% | 64.1% (31.7 to 94.3) | 50.0% (12.3 to 80.8) |
| lunge | c18 | visibility >= 0.7 | 0.0% | 57.7% (26.6 to 89.2) | 56.2% (22.2 to 84.3) |
| lunge | c18 | detector, equal data loss | 0.0% | 69.2% (53.8 to 85.2) | 12.5% (3.4 to 23.1) |
| lunge | c18 | visibility-weighted DTW | 0.0% | 29.5% (0.0 to 63.0) | 68.8% (34.5 to 91.5) |
| lunge | c18 | detector-weighted DTW | 0.0% | 70.5% (38.9 to 98.8) | 41.7% (8.3 to 74.4) |
| squat | c17 | mocap angles | 0.0% | 23.8% (5.1 to 43.1) | 93.4% (77.8 to 100.0) |
| squat | c17 | MediaPipe, all frames | 0.0% | 79.2% (62.5 to 92.2) | 19.7% (5.6 to 35.7) |
| squat | c17 | visibility >= 0.7 | 0.0% | 99.2% (97.4 to 100.0) | 14.8% (0.0 to 31.0) |
| squat | c17 | detector, equal data loss | 8.9% | 77.0% (51.5 to 94.4) | 37.5% (0.0 to 64.0) |
| squat | c17 | visibility-weighted DTW | 0.0% | 81.5% (55.1 to 99.4) | 31.1% (5.2 to 59.8) |
| squat | c17 | detector-weighted DTW | 8.9% | 91.3% (71.2 to 100.0) | 27.1% (0.0 to 58.9) |
| squat | c18 | mocap angles | 0.0% | 90.0% (69.7 to 100.0) | 32.8% (7.7 to 60.0) |
| squat | c18 | MediaPipe, all frames | 0.0% | 75.4% (46.9 to 100.0) | 19.7% (0.0 to 49.0) |
| squat | c18 | visibility >= 0.7 | 10.5% | 87.1% (73.6 to 100.0) | 1.8% (0.0 to 7.1) |
| squat | c18 | detector, equal data loss | 1.6% | 30.5% (9.1 to 53.9) | 66.7% (50.0 to 82.9) |
| squat | c18 | visibility-weighted DTW | 10.5% | 81.0% (68.5 to 94.1) | 1.8% (0.0 to 5.3) |
| squat | c18 | detector-weighted DTW | 1.6% | 68.0% (38.1 to 92.7) | 50.0% (13.9 to 84.1) |
