# RQ2: a better bad-frame detector?

Made by `analysis/detector.py`, `analysis/temporal.py` and `analysis/rq2_report.py`.

Leave one subject out: each model is trained on nine subjects and scores the
tenth; the ten held-out sets are pooled. A bad frame has a main error over 10°.
Recall: share of bad frames removed when 80% of frames are kept
(the highest-scoring 20% removed). Risk-coverage area (AURC): mean error over
every share kept; lower is better. Intervals: 95%, 1,000 bootstrap draws of whole subjects.
Verdicts compare 95% intervals: where they overlap, "no clear difference".
Inference time is per frame-joint row, for the whole held-out set at once.

| Model | Features | Setup | AUROC | AURC | Recall at 80% kept | vs visibility alone | vs deployable logistic regression | Train time (10 folds) | Inference |
|---|---|---|---|---|---|---|---|---|---|
| visibility alone | visibility | 10 FPS, no presence | 0.655 (0.628 to 0.686) | 5.32° (4.73 to 5.95) | 0.356 (0.329 to 0.389) | baseline | auroc: worse, aurc: worse, recall: worse | 0 s | 0.00 µs |
| logistic regression | per-frame | 10 FPS, no presence | 0.789 (0.767 to 0.818) | 4.12° (3.70 to 4.53) | 0.509 (0.477 to 0.551) | auroc: better, aurc: better, recall: better | deployable | 15 s | 0.77 µs |
| random forest | per-frame | 10 FPS, no presence | 0.816 (0.791 to 0.844) | 3.93° (3.53 to 4.36) | 0.548 (0.511 to 0.595) | auroc: better, aurc: better, recall: better | auroc: no clear difference, aurc: no clear difference, recall: no clear difference | 443 s | 7.08 µs |
| gradient boosting | per-frame | 10 FPS, no presence | 0.812 (0.787 to 0.840) | 3.97° (3.57 to 4.39) | 0.540 (0.502 to 0.588) | auroc: better, aurc: better, recall: better | auroc: no clear difference, aurc: no clear difference, recall: no clear difference | 108 s | 10.39 µs |
| MLP | per-frame | 10 FPS, no presence | 0.799 (0.776 to 0.824) | 4.05° (3.68 to 4.44) | 0.517 (0.483 to 0.562) | auroc: better, aurc: better, recall: better | auroc: no clear difference, aurc: no clear difference, recall: no clear difference | 777 s | 1.07 µs |
| logistic regression | with windows | 10 FPS, no presence | 0.793 (0.772 to 0.822) | 4.08° (3.68 to 4.50) | 0.513 (0.481 to 0.554) | auroc: better, aurc: better, recall: better | auroc: no clear difference, aurc: no clear difference, recall: no clear difference | 15 s | 0.75 µs |
| random forest | with windows | 10 FPS, no presence | 0.819 (0.795 to 0.846) | 3.92° (3.53 to 4.34) | 0.553 (0.516 to 0.601) | auroc: better, aurc: better, recall: better | auroc: no clear difference, aurc: no clear difference, recall: no clear difference | 353 s | 4.39 µs |
| gradient boosting | with windows | 10 FPS, no presence | 0.815 (0.791 to 0.841) | 3.96° (3.56 to 4.37) | 0.546 (0.509 to 0.595) | auroc: better, aurc: better, recall: better | auroc: no clear difference, aurc: no clear difference, recall: no clear difference | 98 s | 7.89 µs |
| MLP | with windows | 10 FPS, no presence | 0.797 (0.776 to 0.822) | 4.09° (3.70 to 4.47) | 0.519 (0.481 to 0.568) | auroc: better, aurc: better, recall: better | auroc: no clear difference, aurc: no clear difference, recall: no clear difference | 852 s | 1.26 µs |
| GRU, 1.5 s window | per-frame, 15-frame sequence | 10 FPS, no presence | 0.805 (0.781 to 0.834) | 4.05° (3.62 to 4.48) | 0.541 (0.504 to 0.589) | auroc: better, aurc: better, recall: better | auroc: no clear difference, aurc: no clear difference, recall: no clear difference | 1537 s | 8.80 µs |
| random forest | with windows | 30 FPS, with presence | 0.822 (0.799 to 0.848) | 3.90° (3.51 to 4.32) | 0.556 (0.518 to 0.604) | auroc: better, aurc: better, recall: better | auroc: no clear difference, aurc: no clear difference, recall: no clear difference | 1343 s | 3.49 µs |

Highest AUROC in the main comparison: random forest, with windows. The 30 FPS row uses random forest, with windows.

## Head-to-head at equal data loss

Every method discards 20.0% of frames, the share the visibility 0.7 cutoff discards on these 10 FPS frames, each removing its own
highest-scoring frames. Let through: share of all bad frames (> 10°) still kept.
Intervals: 95%, 1,000 bootstrap draws of whole subjects. Phase 3's 64.3% is
the same cutoff on all 30 FPS frames.

| Method | Bad frames let through (95% CI) | vs visibility alone |
|---|---|---|
| visibility alone | 64.3% (61.1% to 67.1%) | baseline |
| logistic regression, per-frame | 49.0% (44.9% to 52.3%) | lets through fewer |
| random forest, per-frame | 45.2% (40.4% to 48.9%) | lets through fewer |
| gradient boosting, per-frame | 45.9% (41.1% to 49.7%) | lets through fewer |
| MLP, per-frame | 48.2% (43.7% to 51.7%) | lets through fewer |
| logistic regression, with windows | 48.6% (44.5% to 51.9%) | lets through fewer |
| random forest, with windows | 44.7% (39.8% to 48.4%) | lets through fewer |
| gradient boosting, with windows | 45.3% (40.4% to 49.1%) | lets through fewer |
| MLP, with windows | 48.1% (43.2% to 51.9%) | lets through fewer |
| GRU, 1.5 s window | 45.8% (41.1% to 49.6%) | lets through fewer |

## Joint-identity ablation

Made by `analysis/ablation.py`. Same folds and intervals as above. Equal data loss:
every method discards exactly 20.0% of frames (ties split proportionally).
The joint prior uses the bad-frame rate of each joint, camera and exercise in the
training subjects and nothing else.

| Method | AUROC (95% CI) | Bad frames let through (95% CI) |
|---|---|---|
| visibility alone | 0.655 (0.628 to 0.686) | 64.3% (61.1% to 67.1%) |
| joint prior only (joint, camera, exercise) | 0.736 (0.709 to 0.768) | 56.3% (50.7% to 60.3%) |
| visibility + joint (logistic regression) | 0.725 (0.693 to 0.767) | 55.3% (50.5% to 59.1%) |
| logistic regression without the joint (10 features) | 0.772 (0.755 to 0.793) | 49.4% (46.1% to 52.0%) |
| deployable logistic regression (18 features) | 0.789 (0.767 to 0.818) | 49.0% (44.9% to 52.3%) |

### AUROC within each joint

Each joint scored on its own, so knowing the joint can't help. The mean's interval
uses the same subject draws for every joint.

| Joint | Rows | Bad | Visibility alone | Deployable logistic regression |
|---|---|---|---|---|
| left_elbow | 79,350 | 32.5% | 0.651 (0.620 to 0.681) | 0.700 (0.671 to 0.730) |
| left_shoulder | 81,046 | 18.8% | 0.661 (0.616 to 0.713) | 0.771 (0.725 to 0.814) |
| left_hip | 83,995 | 6.2% | 0.541 (0.494 to 0.618) | 0.792 (0.744 to 0.871) |
| left_knee | 82,728 | 12.0% | 0.629 (0.541 to 0.735) | 0.728 (0.691 to 0.776) |
| right_elbow | 79,161 | 35.2% | 0.669 (0.633 to 0.709) | 0.674 (0.655 to 0.701) |
| right_shoulder | 80,971 | 21.6% | 0.658 (0.606 to 0.720) | 0.707 (0.647 to 0.779) |
| right_hip | 84,259 | 4.4% | 0.532 (0.476 to 0.591) | 0.865 (0.841 to 0.896) |
| right_knee | 83,648 | 10.4% | 0.548 (0.493 to 0.617) | 0.662 (0.608 to 0.768) |
| mean over joints | 655,158 | 17.4% | 0.611 (0.581 to 0.646) | 0.737 (0.726 to 0.765) |
