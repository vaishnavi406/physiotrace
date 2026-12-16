# RQ4: lying vs upright on COCO (proxy test)

COCO val2017 photos, not rehab exercise: human-clicked keypoints, one still frame per person. Upright partners are size-matched, 3 per lying person. Error > 15° repeats the test because the labels are hand-clicked. 95% intervals: 1,000 draws of whole images. Source: results/rq4/coco.csv (analysis/coco_lying.py).

| Bad joint | Set | People (lying / upright) | Measure | Lying | Upright | Difference (95% CI) | Reading |
|---|---|---|---|---|---|---|---|
| error > 10° | all verified lying (140) | 140 / 420 | no pose found (share of people) | 11.4% (6.4% to 16.6%) | 5.5% (3.4% to 7.7%) | 5.9% (0.6% to 11.3%) | higher when lying |
| error > 10° | all verified lying (140) | 140 / 420 | bad-joint rate (error > 10°) | 51.8% (47.3% to 56.0%) | 26.7% (24.4% to 29.0%) | 25.1% (20.0% to 30.0%) | higher when lying |
| error > 10° | all verified lying (140) | 140 / 420 | AUROC, visibility alone | 0.663 (0.620 to 0.703) | 0.630 (0.597 to 0.660) | 0.034 (-0.019 to 0.082) | no clear difference |
| error > 10° | all verified lying (140) | 140 / 420 | AUROC, per-frame LR | 0.621 (0.583 to 0.662) | 0.630 (0.602 to 0.660) | -0.009 (-0.055 to 0.037) | no clear difference |
| error > 10° | without board-in-water | 126 / 378 | no pose found (share of people) | 12.7% (7.0% to 18.0%) | 5.6% (3.4% to 8.1%) | 7.1% (0.9% to 13.1%) | higher when lying |
| error > 10° | without board-in-water | 126 / 378 | bad-joint rate (error > 10°) | 52.7% (47.9% to 57.6%) | 27.9% (25.4% to 30.6%) | 24.8% (19.4% to 30.6%) | higher when lying |
| error > 10° | without board-in-water | 126 / 378 | AUROC, visibility alone | 0.663 (0.616 to 0.708) | 0.626 (0.594 to 0.658) | 0.036 (-0.021 to 0.092) | no clear difference |
| error > 10° | without board-in-water | 126 / 378 | AUROC, per-frame LR | 0.626 (0.584 to 0.669) | 0.627 (0.599 to 0.654) | -0.001 (-0.048 to 0.053) | no clear difference |
| error > 10° | legs within 30° (stricter rule) | 117 / 351 | no pose found (share of people) | 12.0% (6.7% to 18.4%) | 4.8% (2.6% to 7.2%) | 7.1% (1.5% to 13.5%) | higher when lying |
| error > 10° | legs within 30° (stricter rule) | 117 / 351 | bad-joint rate (error > 10°) | 50.9% (45.9% to 56.3%) | 26.5% (24.0% to 28.8%) | 24.5% (18.8% to 30.5%) | higher when lying |
| error > 10° | legs within 30° (stricter rule) | 117 / 351 | AUROC, visibility alone | 0.666 (0.620 to 0.714) | 0.637 (0.604 to 0.673) | 0.029 (-0.033 to 0.087) | no clear difference |
| error > 10° | legs within 30° (stricter rule) | 117 / 351 | AUROC, per-frame LR | 0.641 (0.594 to 0.686) | 0.629 (0.599 to 0.658) | 0.012 (-0.044 to 0.067) | no clear difference |
| error > 15° | all verified lying (140) | 140 / 420 | bad-joint rate (error > 15°) | 39.3% (34.9% to 44.0%) | 15.3% (13.4% to 17.3%) | 24.0% (19.2% to 29.1%) | higher when lying |
| error > 15° | all verified lying (140) | 140 / 420 | AUROC, visibility alone | 0.680 (0.635 to 0.722) | 0.665 (0.626 to 0.703) | 0.015 (-0.048 to 0.069) | no clear difference |
| error > 15° | all verified lying (140) | 140 / 420 | AUROC, per-frame LR | 0.628 (0.589 to 0.669) | 0.674 (0.639 to 0.710) | -0.046 (-0.099 to 0.007) | no clear difference |
| error > 15° | without board-in-water | 126 / 378 | bad-joint rate (error > 15°) | 40.5% (35.9% to 45.4%) | 16.1% (14.1% to 18.3%) | 24.4% (19.5% to 29.7%) | higher when lying |
| error > 15° | without board-in-water | 126 / 378 | AUROC, visibility alone | 0.679 (0.632 to 0.726) | 0.663 (0.627 to 0.702) | 0.016 (-0.046 to 0.074) | no clear difference |
| error > 15° | without board-in-water | 126 / 378 | AUROC, per-frame LR | 0.629 (0.585 to 0.672) | 0.669 (0.632 to 0.705) | -0.041 (-0.099 to 0.017) | no clear difference |
| error > 15° | legs within 30° (stricter rule) | 117 / 351 | bad-joint rate (error > 15°) | 39.1% (33.4% to 44.5%) | 15.3% (13.3% to 17.2%) | 23.8% (17.9% to 29.9%) | higher when lying |
| error > 15° | legs within 30° (stricter rule) | 117 / 351 | AUROC, visibility alone | 0.689 (0.637 to 0.738) | 0.669 (0.626 to 0.709) | 0.020 (-0.050 to 0.080) | no clear difference |
| error > 15° | legs within 30° (stricter rule) | 117 / 351 | AUROC, per-frame LR | 0.647 (0.607 to 0.688) | 0.674 (0.635 to 0.712) | -0.028 (-0.081 to 0.030) | no clear difference |
