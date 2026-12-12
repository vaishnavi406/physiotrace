# RQ3 with a random forest on per-rep angle summaries (REHAB24-6)

Made by `python -m analysis.rf_feedback`. A random forest per exercise on 7 summary
statistics of each of the 8 joint angles (min, max, range, mean, SD, mean absolute
velocity, time to peak) plus camera, side and view. Fixed hyperparameters, no
tuning; incorrect when the forest's probability is above 0.5. Strict leave one
subject out, the same rows, frames, Unclear rule and detector folds as the DTW
scorer (`feedback.md`). Weighted rows use weighted statistics (5th and 95th
weighted percentiles in place of min and max).

Equal abstention: every row except mocap abstains on the 11% of reps
with the lowest mean trust (the highest abstention of any row at the main setting,
rounded up). 95% intervals from 1000 draws of whole subjects. Run time
8 minutes.

## Stop rule (decided before the run)

The forest on mocap angles reaches a balanced accuracy of 64.5% (60.8 to 68.8).
The rule needs the interval's lower end at 0.60 or above: **met**, so the comparison below is informative.

## Main: unclear when under 50% trusted

Last column: balanced accuracy minus that of MediaPipe, all frames (same setting),
with a 95% interval from shared draws of whole subjects.

| Row | Unclear | False alarm | Missed error | Balanced accuracy | vs MediaPipe, all frames |
|---|---|---|---|---|---|
| mocap angles | 0.0% (0.0 to 0.0) | 35.7% (27.9 to 43.5) | 35.3% (26.9 to 44.1) | 64.5% (60.8 to 68.8) | +3.0 points (-1.3 to +6.6): no clear difference |
| MediaPipe, all frames | 0.0% (0.0 to 0.0) | 40.6% (34.8 to 46.4) | 36.4% (29.9 to 42.6) | 61.5% (58.5 to 64.6) | (baseline) |
| visibility >= 0.7 | 10.2% (6.8 to 13.8) | 43.4% (37.5 to 48.8) | 38.9% (31.5 to 46.1) | 58.8% (55.7 to 63.0) | -2.7 points (-4.7 to -0.3): worse |
| detector, equal data loss | 1.1% (0.4 to 1.8) | 37.2% (32.1 to 42.1) | 37.9% (31.3 to 43.8) | 62.4% (60.1 to 64.9) | +0.9 points (-1.3 to +2.9): no clear difference |
| visibility-weighted features | 10.2% (6.8 to 13.8) | 42.0% (36.1 to 47.4) | 38.0% (31.4 to 43.7) | 60.0% (57.0 to 63.6) | -1.5 points (-3.2 to +0.5): no clear difference |
| detector-weighted features | 1.1% (0.4 to 1.8) | 39.9% (33.4 to 45.8) | 38.0% (31.2 to 44.2) | 61.0% (57.9 to 64.6) | -0.5 points (-1.8 to +0.8): no clear difference |

## Equal abstention (11% of reps)

Last column: balanced accuracy minus that of MediaPipe, all frames (same setting),
with a 95% interval from shared draws of whole subjects.

| Row | Unclear | False alarm | Missed error | Balanced accuracy | vs MediaPipe, all frames |
|---|---|---|---|---|---|
| MediaPipe, all frames | 11.3% (7.7 to 15.4) | 41.6% (34.5 to 48.1) | 37.6% (29.6 to 45.3) | 60.4% (56.8 to 64.4) | (baseline) |
| visibility >= 0.7 | 11.3% (7.7 to 15.4) | 44.4% (37.7 to 50.1) | 35.0% (25.9 to 44.2) | 60.3% (56.4 to 65.1) | -0.0 points (-2.0 to +1.9): no clear difference |
| detector, equal data loss | 11.5% (7.6 to 15.7) | 37.1% (31.6 to 42.6) | 38.7% (32.4 to 43.8) | 62.1% (59.2 to 65.2) | +1.8 points (-1.5 to +4.4): no clear difference |
| visibility-weighted features | 11.3% (7.7 to 15.4) | 42.3% (35.7 to 48.6) | 36.9% (28.8 to 44.7) | 60.4% (56.6 to 64.4) | +0.0 points (-1.4 to +1.1): no clear difference |
| detector-weighted features | 11.5% (7.6 to 15.7) | 38.9% (33.0 to 45.4) | 39.1% (32.6 to 45.0) | 61.0% (58.2 to 63.8) | +0.6 points (-2.0 to +2.9): no clear difference |

## Balanced accuracy by exercise and camera (main setting)

Unclear, false-alarm and missed-error rates for both settings are in
`rf_feedback_by_group.csv`.

| Exercise | Camera | Reps | mocap angles | MediaPipe, all frames | visibility >= 0.7 | detector, equal data loss | visibility-weighted features | detector-weighted features |
|---|---|---|---|---|---|---|---|---|
| arm abduction | c17 | 178 | 0.64 (0.56 to 0.71) | 0.68 (0.60 to 0.75) | 0.55 (0.50 to 0.60) | 0.55 (0.49 to 0.62) | 0.57 (0.49 to 0.66) | 0.59 (0.53 to 0.64) |
| arm abduction | c18 | 178 | 0.60 (0.49 to 0.72) | 0.68 (0.61 to 0.76) | 0.62 (0.56 to 0.68) | 0.66 (0.59 to 0.72) | 0.70 (0.61 to 0.78) | 0.66 (0.57 to 0.75) |
| arm VW | c17 | 208 | 0.61 (0.57 to 0.66) | 0.54 (0.49 to 0.60) | 0.59 (0.54 to 0.66) | 0.56 (0.46 to 0.65) | 0.50 (0.42 to 0.56) | 0.53 (0.48 to 0.58) |
| arm VW | c18 | 208 | 0.68 (0.59 to 0.78) | 0.65 (0.57 to 0.74) | 0.51 (0.41 to 0.63) | 0.69 (0.60 to 0.78) | 0.54 (0.43 to 0.66) | 0.64 (0.55 to 0.75) |
| push-ups | c17 | 96 | 0.79 (0.63 to 0.94) | 0.67 (0.51 to 0.85) | 0.66 (0.54 to 0.88) | 0.71 (0.54 to 0.87) | 0.71 (0.56 to 0.96) | 0.69 (0.52 to 0.88) |
| push-ups | c18 | 96 | 0.73 (0.55 to 0.89) | 0.58 (0.41 to 0.77) | 0.65 (0.49 to 0.82) | 0.73 (0.59 to 0.88) | 0.68 (0.49 to 0.87) | 0.57 (0.42 to 0.77) |
| leg abduction | c17 | 210 | 0.77 (0.72 to 0.82) | 0.72 (0.68 to 0.78) | 0.72 (0.67 to 0.78) | 0.73 (0.66 to 0.81) | 0.72 (0.66 to 0.79) | 0.71 (0.65 to 0.78) |
| leg abduction | c18 | 210 | 0.78 (0.70 to 0.86) | 0.66 (0.59 to 0.72) | 0.59 (0.51 to 0.68) | 0.63 (0.57 to 0.69) | 0.69 (0.61 to 0.76) | 0.65 (0.57 to 0.72) |
| lunge | c17 | 174 | 0.44 (0.35 to 0.56) | 0.40 (0.30 to 0.53) | 0.46 (0.31 to 0.59) | 0.48 (0.34 to 0.63) | 0.41 (0.30 to 0.53) | 0.41 (0.29 to 0.54) |
| lunge | c18 | 174 | 0.46 (0.35 to 0.58) | 0.47 (0.42 to 0.51) | 0.45 (0.33 to 0.56) | 0.52 (0.45 to 0.58) | 0.46 (0.41 to 0.52) | 0.48 (0.41 to 0.55) |
| squat | c17 | 191 | 0.59 (0.49 to 0.72) | 0.51 (0.40 to 0.63) | 0.49 (0.35 to 0.64) | 0.60 (0.47 to 0.72) | 0.53 (0.43 to 0.65) | 0.56 (0.42 to 0.71) |
| squat | c18 | 191 | 0.58 (0.48 to 0.69) | 0.62 (0.51 to 0.74) | 0.64 (0.53 to 0.76) | 0.60 (0.52 to 0.67) | 0.65 (0.55 to 0.77) | 0.60 (0.48 to 0.71) |
