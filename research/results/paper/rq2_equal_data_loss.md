# RQ2: bad frames let through at equal data loss

Every method discards the same 20.0% of frames (the share visibility < 0.7 removes); lower is better. 95% intervals: whole-subject bootstrap. Source: results/rq2/equal_loss.csv (analysis/detector.py, analysis/temporal.py, analysis/rq2_report.py).

| Method | Frames discarded | Bad frames let through (95% CI) | vs visibility alone |
|---|---|---|---|
| visibility alone | 20.0% | 64.3% (61.1% to 67.1%) | baseline |
| logistic regression, per-frame | 20.0% | 49.0% (44.9% to 52.3%) | lets through fewer |
| random forest, per-frame | 20.0% | 45.2% (40.4% to 48.9%) | lets through fewer |
| gradient boosting, per-frame | 20.0% | 45.9% (41.1% to 49.7%) | lets through fewer |
| MLP, per-frame | 20.0% | 48.2% (43.8% to 51.7%) | lets through fewer |
| logistic regression, with windows | 20.0% | 48.6% (44.5% to 51.9%) | lets through fewer |
| random forest, with windows | 20.0% | 44.7% (39.8% to 48.4%) | lets through fewer |
| gradient boosting, with windows | 20.0% | 45.3% (40.4% to 49.1%) | lets through fewer |
| MLP, with windows | 20.0% | 48.0% (43.2% to 51.9%) | lets through fewer |
| GRU, 1.5 s window | 20.0% | 45.8% (41.1% to 49.6%) | lets through fewer |
