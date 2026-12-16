# RQ4: push-ups (horizontal) vs upright exercises, REHAB24-6

Phase 4 leave-one-subject-out predictions, 10 FPS, no presence. Upright = the other five exercises. Bad frame = main error > 10°. 95% intervals: whole-subject bootstrap, shared by both groups. Source: results/rq4/rehab_horizontal.csv (analysis/horizontal.py).

| View | Joint-frames (horizontal / upright) | Measure | Push-ups (horizontal) | Upright exercises | Difference (95% CI) | Reading |
|---|---|---|---|---|---|---|
| all views | 56,712 / 598,446 | bad-frame rate (error > 10°) | 23.8% (17.3% to 30.4%) | 16.8% (14.5% to 19.2%) | 7.0% (1.6% to 12.4%) | higher when horizontal |
| all views | 56,712 / 598,446 | AUROC, visibility alone | 0.713 (0.673 to 0.763) | 0.646 (0.613 to 0.682) | 0.066 (0.015 to 0.115) | higher when horizontal |
| all views | 56,712 / 598,446 | AUROC, logistic regression (deployed) | 0.789 (0.731 to 0.860) | 0.788 (0.766 to 0.816) | 0.000 (-0.054 to 0.075) | no clear difference |
| all views | 56,712 / 598,446 | AUROC, random forest with windows (best in Phase 4) | 0.796 (0.734 to 0.870) | 0.820 (0.799 to 0.846) | -0.024 (-0.078 to 0.049) | no clear difference |
| all views | 56,712 / 598,446 | AUROC gain, deployed LR minus visibility | 0.076 (0.033 to 0.135) | 0.142 (0.107 to 0.172) | -0.066 (-0.130 to 0.014) | no clear difference |
| side-on | 28,418 / 157,496 | bad-frame rate (error > 10°) | 29.7% (24.2% to 35.7%) | 24.2% (21.4% to 27.2%) | 5.5% (1.3% to 10.0%) | higher when horizontal |
| side-on | 28,418 / 157,496 | AUROC, visibility alone | 0.679 (0.639 to 0.734) | 0.606 (0.576 to 0.641) | 0.073 (0.023 to 0.131) | higher when horizontal |
| side-on | 28,418 / 157,496 | AUROC, logistic regression (deployed) | 0.811 (0.754 to 0.869) | 0.825 (0.795 to 0.859) | -0.015 (-0.056 to 0.037) | no clear difference |
| side-on | 28,418 / 157,496 | AUROC, random forest with windows (best in Phase 4) | 0.814 (0.757 to 0.876) | 0.854 (0.824 to 0.883) | -0.041 (-0.086 to 0.019) | no clear difference |
| side-on | 28,418 / 157,496 | AUROC gain, deployed LR minus visibility | 0.132 (0.105 to 0.157) | 0.220 (0.185 to 0.248) | -0.087 (-0.122 to -0.042) | lower when horizontal |
| head-on | 28,294 / 160,702 | bad-frame rate (error > 10°) | 17.8% (9.8% to 25.4%) | 8.2% (5.9% to 10.4%) | 9.7% (2.2% to 16.2%) | higher when horizontal |
| head-on | 28,294 / 160,702 | AUROC, visibility alone | 0.760 (0.679 to 0.816) | 0.642 (0.575 to 0.696) | 0.118 (0.015 to 0.206) | higher when horizontal |
| head-on | 28,294 / 160,702 | AUROC, logistic regression (deployed) | 0.739 (0.690 to 0.825) | 0.788 (0.753 to 0.823) | -0.049 (-0.109 to 0.061) | no clear difference |
| head-on | 28,294 / 160,702 | AUROC, random forest with windows (best in Phase 4) | 0.749 (0.691 to 0.841) | 0.800 (0.758 to 0.847) | -0.050 (-0.113 to 0.058) | no clear difference |
| head-on | 28,294 / 160,702 | AUROC gain, deployed LR minus visibility | -0.022 (-0.107 to 0.111) | 0.146 (0.116 to 0.188) | -0.167 (-0.267 to -0.033) | lower when horizontal |
