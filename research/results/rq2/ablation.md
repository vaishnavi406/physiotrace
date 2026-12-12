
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
