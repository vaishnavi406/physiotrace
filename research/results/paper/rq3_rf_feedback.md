# RQ3: correct/incorrect feedback with a random forest

Rep views from Segmentation.csv (counts in results/rq3/feedback.md), strict leave one subject out, 10 FPS. False alarm: a correct rep judged incorrect; missed error: an incorrect rep judged correct (shares of answered reps). Balanced accuracy = 1 - (false alarm + missed error) / 2. 95% intervals: whole-subject bootstrap. Random forest per exercise on 7 summary statistics of each of the 8 joint angles. Source: results/rq3/rf_feedback.csv (analysis/rf_feedback.py).

| Setting | Frames used | Unclear (abstained) | False alarm | Missed error | Balanced accuracy | vs MediaPipe, all frames |
|---|---|---|---|---|---|---|
| Unclear when < 50% trusted | mocap angles | 0.0% (0.0% to 0.0%) | 35.7% (27.9% to 43.5%) | 35.3% (26.9% to 44.1%) | 64.5% (60.8% to 68.8%) | +3.0 points (-1.3 to +6.6): no clear difference |
| Unclear when < 50% trusted | MediaPipe, all frames | 0.0% (0.0% to 0.0%) | 40.6% (34.8% to 46.4%) | 36.4% (29.8% to 42.5%) | 61.5% (58.5% to 64.6%) | baseline |
| Unclear when < 50% trusted | visibility >= 0.7 | 10.2% (6.8% to 13.8%) | 43.4% (37.5% to 48.8%) | 39.0% (31.5% to 46.1%) | 58.8% (55.7% to 63.0%) | -2.7 points (-4.7 to -0.3): worse |
| Unclear when < 50% trusted | detector, equal data loss | 1.1% (0.4% to 1.8%) | 37.2% (32.1% to 42.1%) | 37.9% (31.3% to 43.8%) | 62.4% (60.1% to 64.9%) | +0.9 points (-1.3 to +2.9): no clear difference |
| Unclear when < 50% trusted | visibility-weighted features | 10.2% (6.8% to 13.8%) | 42.0% (36.1% to 47.4%) | 38.0% (31.4% to 43.7%) | 60.0% (57.0% to 63.6%) | -1.5 points (-3.1 to +0.5): no clear difference |
| Unclear when < 50% trusted | detector-weighted features | 1.1% (0.4% to 1.8%) | 40.0% (33.4% to 45.8%) | 38.0% (31.2% to 44.2%) | 61.0% (57.9% to 64.6%) | -0.5 points (-1.8 to +0.8): no clear difference |
| Equal abstention (11%) | MediaPipe, all frames | 11.3% (7.7% to 15.4%) | 41.6% (34.5% to 48.1%) | 37.6% (29.6% to 45.3%) | 60.4% (56.8% to 64.4%) | baseline |
| Equal abstention (11%) | visibility >= 0.7 | 11.3% (7.7% to 15.4%) | 44.4% (37.7% to 50.1%) | 35.0% (25.9% to 44.2%) | 60.3% (56.4% to 65.1%) | -0.0 points (-2.0 to +1.9): no clear difference |
| Equal abstention (11%) | detector, equal data loss | 11.5% (7.6% to 15.7%) | 37.1% (31.6% to 42.6%) | 38.7% (32.4% to 43.9%) | 62.1% (59.2% to 65.2%) | +1.8 points (-1.6 to +4.4): no clear difference |
| Equal abstention (11%) | visibility-weighted features | 11.3% (7.7% to 15.4%) | 42.3% (35.7% to 48.6%) | 36.9% (28.8% to 44.7%) | 60.4% (56.6% to 64.4%) | +0.0 points (-1.4 to +1.1): no clear difference |
| Equal abstention (11%) | detector-weighted features | 11.5% (7.6% to 15.7%) | 38.9% (33.0% to 45.5%) | 39.1% (32.6% to 45.0%) | 61.0% (58.2% to 63.8%) | +0.6 points (-2.0 to +2.9): no clear difference |
