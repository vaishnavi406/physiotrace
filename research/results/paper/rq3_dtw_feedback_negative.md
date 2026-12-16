# RQ3: correct/incorrect feedback with DTW (negative result)

Rep views from Segmentation.csv (counts in results/rq3/feedback.md), strict leave one subject out, 10 FPS. False alarm: a correct rep judged incorrect; missed error: an incorrect rep judged correct (shares of answered reps). Balanced accuracy = 1 - (false alarm + missed error) / 2. 95% intervals: whole-subject bootstrap. DTW against correct reference reps from the training subjects. Even on motion-capture angles DTW is at chance, so this scorer cannot show whether filtering helps. Source: results/rq3/feedback.csv (analysis/feedback.py).

| Setting | Frames used | Unclear (abstained) | False alarm | Missed error | Balanced accuracy |
|---|---|---|---|---|---|
| Unclear when < 50% trusted | mocap angles | 0.0% (0.0% to 0.0%) | 48.6% (41.0% to 56.4%) | 53.2% (44.4% to 61.6%) | 49.1% (46.4% to 52.4%) |
| Unclear when < 50% trusted | MediaPipe, all frames | 0.0% (0.0% to 0.0%) | 52.1% (45.0% to 59.2%) | 43.4% (36.1% to 49.3%) | 52.2% (49.0% to 56.0%) |
| Unclear when < 50% trusted | visibility >= 0.7 | 10.2% (6.8% to 13.8%) | 51.4% (45.8% to 57.8%) | 47.5% (36.2% to 54.2%) | 50.5% (48.1% to 54.1%) |
| Unclear when < 50% trusted | detector, equal data loss | 1.1% (0.4% to 1.8%) | 48.7% (42.3% to 53.6%) | 45.1% (39.0% to 51.7%) | 53.1% (50.9% to 55.7%) |
| Unclear when < 50% trusted | visibility-weighted DTW | 10.2% (6.8% to 13.8%) | 47.5% (37.3% to 56.0%) | 46.9% (36.3% to 55.1%) | 52.8% (50.2% to 55.9%) |
| Unclear when < 50% trusted | detector-weighted DTW | 1.1% (0.4% to 1.8%) | 53.3% (45.3% to 59.9%) | 43.6% (35.3% to 50.2%) | 51.6% (48.2% to 55.3%) |
| Equal abstention (11%) | MediaPipe, all frames | 11.3% (7.7% to 15.4%) | 50.6% (43.2% to 57.6%) | 42.8% (34.7% to 48.2%) | 53.3% (49.8% to 57.2%) |
| Equal abstention (11%) | visibility >= 0.7 | 11.3% (7.7% to 15.4%) | 53.1% (45.6% to 60.6%) | 44.4% (35.2% to 50.9%) | 51.2% (48.0% to 55.0%) |
| Equal abstention (11%) | detector, equal data loss | 11.5% (7.6% to 15.7%) | 45.5% (41.4% to 49.4%) | 46.4% (40.7% to 51.7%) | 54.0% (51.4% to 56.7%) |
| Equal abstention (11%) | visibility-weighted DTW | 11.3% (7.7% to 15.4%) | 48.5% (38.6% to 57.9%) | 45.0% (34.6% to 52.2%) | 53.3% (49.9% to 57.0%) |
| Equal abstention (11%) | detector-weighted DTW | 11.5% (7.6% to 15.7%) | 53.9% (43.1% to 62.9%) | 42.0% (32.4% to 49.9%) | 52.0% (49.1% to 55.1%) |
