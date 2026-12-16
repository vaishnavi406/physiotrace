# RQ2: joint-identity ablation

Does the detector only learn which joints are often wrong? The joint prior uses only the training subjects' bad-frame rate per joint, camera and exercise. Same folds and intervals. Source: results/rq2/ablation.csv (analysis/ablation.py).

| Method | AUROC (95% CI) | Bad frames let through at 20% discarded (95% CI) |
|---|---|---|
| visibility alone | 0.655 (0.628 to 0.686) | 64.3% (61.1% to 67.1%) |
| joint prior only (joint, camera, exercise) | 0.736 (0.709 to 0.768) | 56.3% (50.7% to 60.3%) |
| visibility + joint (logistic regression) | 0.725 (0.693 to 0.767) | 55.3% (50.5% to 59.1%) |
| logistic regression without the joint (10 features) | 0.772 (0.755 to 0.793) | 49.4% (46.1% to 52.0%) |
| deployable logistic regression (18 features) | 0.789 (0.767 to 0.818) | 49.0% (44.9% to 52.3%) |
