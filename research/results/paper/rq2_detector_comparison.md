# RQ2: bad-frame detectors (leave one subject out)

Each model is trained on nine subjects and scores the tenth; bad frame = main error > 10°. Main comparison at the app's setup (10 FPS, no presence); the last row is the best model at 30 FPS with presence. 95% intervals: 1,000 bootstrap draws of whole subjects; overlapping intervals mean no clear difference. Source: results/rq2/all_results.csv (analysis/detector.py, analysis/temporal.py, analysis/rq2_report.py).

| Model | Features | Setup | AUROC (95% CI) | AURC, ° (95% CI) | Bad-frame recall at 80% kept (95% CI) | Train time, 10 folds (s) | Inference (µs per frame-joint) |
|---|---|---|---|---|---|---|---|
| visibility alone | visibility | 10 FPS, no presence | 0.655 (0.628 to 0.686) | 5.32 (4.73 to 5.95) | 0.356 (0.329 to 0.389) | 0 | 0.0 |
| logistic regression | per-frame | 10 FPS, no presence | 0.789 (0.767 to 0.818) | 4.12 (3.70 to 4.53) | 0.509 (0.477 to 0.551) | 15 | 0.77 |
| random forest | per-frame | 10 FPS, no presence | 0.816 (0.791 to 0.844) | 3.93 (3.53 to 4.36) | 0.548 (0.511 to 0.595) | 443 | 7.08 |
| gradient boosting | per-frame | 10 FPS, no presence | 0.812 (0.787 to 0.840) | 3.97 (3.57 to 4.39) | 0.540 (0.502 to 0.588) | 108 | 10.39 |
| MLP | per-frame | 10 FPS, no presence | 0.799 (0.776 to 0.824) | 4.05 (3.68 to 4.44) | 0.517 (0.483 to 0.562) | 777 | 1.07 |
| logistic regression | with windows | 10 FPS, no presence | 0.793 (0.772 to 0.822) | 4.08 (3.68 to 4.50) | 0.513 (0.481 to 0.554) | 15 | 0.75 |
| random forest | with windows | 10 FPS, no presence | 0.819 (0.795 to 0.846) | 3.92 (3.53 to 4.34) | 0.553 (0.516 to 0.601) | 353 | 4.39 |
| gradient boosting | with windows | 10 FPS, no presence | 0.815 (0.791 to 0.841) | 3.96 (3.56 to 4.37) | 0.546 (0.509 to 0.595) | 98 | 7.89 |
| MLP | with windows | 10 FPS, no presence | 0.797 (0.776 to 0.822) | 4.09 (3.70 to 4.47) | 0.519 (0.481 to 0.568) | 852 | 1.26 |
| GRU, 1.5 s window | per-frame, 15-frame sequence | 10 FPS, no presence | 0.805 (0.781 to 0.834) | 4.05 (3.62 to 4.48) | 0.541 (0.504 to 0.589) | 1537 | 8.8 |
| random forest | with windows | 30 FPS, with presence | 0.822 (0.799 to 0.848) | 3.90 (3.51 to 4.32) | 0.556 (0.518 to 0.604) | 1343 | 3.49 |
