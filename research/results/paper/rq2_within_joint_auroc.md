# RQ2: AUROC within each joint

Each joint scored on its own, so knowing the joint cannot help. The mean row uses the same subject draws for every joint. Source: results/rq2/within_joint.csv (analysis/ablation.py).

| Joint | Rows | Bad | Visibility alone AUROC (95% CI) | Deployable logistic regression AUROC (95% CI) |
|---|---|---|---|---|
| left_elbow | 79,350 | 32.6% | 0.651 (0.620 to 0.681) | 0.700 (0.671 to 0.730) |
| left_shoulder | 81,046 | 18.8% | 0.661 (0.616 to 0.713) | 0.770 (0.725 to 0.814) |
| left_hip | 83,995 | 6.2% | 0.541 (0.494 to 0.618) | 0.792 (0.744 to 0.871) |
| left_knee | 82,728 | 12.0% | 0.629 (0.541 to 0.735) | 0.728 (0.691 to 0.776) |
| right_elbow | 79,161 | 35.2% | 0.669 (0.633 to 0.709) | 0.674 (0.655 to 0.701) |
| right_shoulder | 80,971 | 21.6% | 0.658 (0.606 to 0.720) | 0.707 (0.647 to 0.779) |
| right_hip | 84,259 | 4.4% | 0.532 (0.476 to 0.591) | 0.865 (0.841 to 0.896) |
| right_knee | 83,648 | 10.4% | 0.548 (0.493 to 0.617) | 0.662 (0.608 to 0.768) |
| mean over joints | 655,158 | 17.4% | 0.611 (0.581 to 0.646) | 0.737 (0.726 to 0.765) |
