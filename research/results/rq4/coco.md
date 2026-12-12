# Lying vs upright on COCO (supplementary proxy test)

Made by `python -m analysis.coco_lying`. COCO photos stand in for lying-down
exercise: the people are not exercising, the keypoints are human-clicked (not
motion capture), and each person is one still frame. Treat this as a stress test
of MediaPipe on lying bodies, not a rehab result.

Lying: the torso <= 30° and legs <= 45° rule, then checked by eye (coco/verified_lying.csv).
Upright: 3 size-matched upright people per lying person (fixed seed). The
board-in-water people (surfers lying on boards) are a subgroup of the lying set; the
stricter rule keeps lying people whose legs are within 30° of horizontal. Each
subset keeps its own size-matched upright partners.

Error: plain absolute joint-angle difference (no bias correction), only for joints
whose three COCO keypoints are all labelled visible (v = 2). Bad joint: error > 10°
(main). Because the labels are human-clicked, the tables are repeated at 15° as a
sensitivity check.
95% intervals from 1000 draws of whole images, shared by both groups.

The per-frame LR uses visibility, left/right segment asymmetry, distance from the
image border and the joint, the only Phase 4 features a single photo has. On
REHAB24-6 (leave one subject out, 10 FPS) its AUROC is 0.745 (0.715 to 0.784), against 0.655 (0.628 to 0.686) for visibility alone. It is then fit on all REHAB24-6 subjects and applied to COCO unchanged. The full temporal detector
(models/detector.json) is not evaluated on lying poses.

## all verified lying (140), bad joint = error > 10° (main)

Lying: 140 people, 755 scored joints. Upright: 420 people, 2682 scored joints.

| Measure | Lying | Upright | Difference (lying - upright) | Reading |
|---|---|---|---|---|
| no pose found (share of people) | 11.4% (6.4 to 16.6) | 5.5% (3.4 to 7.7) | 6.0% (0.6 to 11.3) | higher when lying |
| bad-joint rate (error > 10°) | 51.8% (47.3 to 56.0) | 26.7% (24.4 to 29.0) | 25.1% (20.0 to 30.0) | higher when lying |
| AUROC, visibility alone | 0.663 (0.620 to 0.703) | 0.630 (0.597 to 0.660) | 0.034 (-0.020 to 0.082) | no clear difference |
| AUROC, per-frame LR | 0.621 (0.583 to 0.662) | 0.630 (0.602 to 0.660) | -0.009 (-0.055 to 0.037) | no clear difference |

## without board-in-water, bad joint = error > 10° (main)

Lying: 126 people, 660 scored joints. Upright: 378 people, 2408 scored joints.

| Measure | Lying | Upright | Difference (lying - upright) | Reading |
|---|---|---|---|---|
| no pose found (share of people) | 12.7% (7.0 to 18.0) | 5.6% (3.4 to 8.1) | 7.1% (0.9 to 13.1) | higher when lying |
| bad-joint rate (error > 10°) | 52.7% (47.9 to 57.6) | 27.9% (25.4 to 30.6) | 24.8% (19.4 to 30.6) | higher when lying |
| AUROC, visibility alone | 0.663 (0.616 to 0.708) | 0.626 (0.594 to 0.658) | 0.036 (-0.021 to 0.092) | no clear difference |
| AUROC, per-frame LR | 0.626 (0.584 to 0.669) | 0.627 (0.599 to 0.654) | -0.000 (-0.048 to 0.053) | no clear difference |

## legs within 30° (stricter rule), bad joint = error > 10° (main)

Lying: 117 people, 630 scored joints. Upright: 351 people, 2261 scored joints.

| Measure | Lying | Upright | Difference (lying - upright) | Reading |
|---|---|---|---|---|
| no pose found (share of people) | 12.0% (6.7 to 18.3) | 4.8% (2.6 to 7.2) | 7.1% (1.5 to 13.5) | higher when lying |
| bad-joint rate (error > 10°) | 51.0% (45.9 to 56.3) | 26.4% (24.0 to 28.8) | 24.5% (18.8 to 30.5) | higher when lying |
| AUROC, visibility alone | 0.666 (0.620 to 0.714) | 0.637 (0.604 to 0.674) | 0.029 (-0.033 to 0.087) | no clear difference |
| AUROC, per-frame LR | 0.641 (0.594 to 0.686) | 0.629 (0.599 to 0.658) | 0.012 (-0.044 to 0.066) | no clear difference |

## all verified lying (140), bad joint = error > 15° (sensitivity check)

Lying: 140 people, 755 scored joints. Upright: 420 people, 2682 scored joints.

| Measure | Lying | Upright | Difference (lying - upright) | Reading |
|---|---|---|---|---|
| bad-joint rate (error > 15°) | 39.3% (34.9 to 44.0) | 15.3% (13.4 to 17.3) | 24.0% (19.2 to 29.1) | higher when lying |
| AUROC, visibility alone | 0.680 (0.635 to 0.722) | 0.665 (0.627 to 0.703) | 0.015 (-0.048 to 0.069) | no clear difference |
| AUROC, per-frame LR | 0.628 (0.589 to 0.669) | 0.674 (0.639 to 0.710) | -0.046 (-0.099 to 0.007) | no clear difference |

## without board-in-water, bad joint = error > 15° (sensitivity check)

Lying: 126 people, 660 scored joints. Upright: 378 people, 2408 scored joints.

| Measure | Lying | Upright | Difference (lying - upright) | Reading |
|---|---|---|---|---|
| bad-joint rate (error > 15°) | 40.5% (35.8 to 45.4) | 16.1% (14.1 to 18.3) | 24.4% (19.5 to 29.7) | higher when lying |
| AUROC, visibility alone | 0.679 (0.633 to 0.726) | 0.663 (0.627 to 0.702) | 0.016 (-0.046 to 0.074) | no clear difference |
| AUROC, per-frame LR | 0.629 (0.585 to 0.672) | 0.669 (0.632 to 0.705) | -0.041 (-0.099 to 0.017) | no clear difference |

## legs within 30° (stricter rule), bad joint = error > 15° (sensitivity check)

Lying: 117 people, 630 scored joints. Upright: 351 people, 2261 scored joints.

| Measure | Lying | Upright | Difference (lying - upright) | Reading |
|---|---|---|---|---|
| bad-joint rate (error > 15°) | 39.0% (33.4 to 44.5) | 15.3% (13.3 to 17.2) | 23.8% (17.9 to 29.9) | higher when lying |
| AUROC, visibility alone | 0.689 (0.637 to 0.738) | 0.669 (0.626 to 0.709) | 0.020 (-0.050 to 0.080) | no clear difference |
| AUROC, per-frame LR | 0.647 (0.607 to 0.688) | 0.674 (0.635 to 0.712) | -0.028 (-0.080 to 0.030) | no clear difference |

## Bad-joint rate (error > 10°) by joint, all verified lying

| Joint | Lying joints | Lying bad | Upright joints | Upright bad |
|---|---|---|---|---|
| left_elbow | 91 | 63.7% | 337 | 36.5% |
| left_hip | 101 | 52.5% | 358 | 26.3% |
| left_knee | 84 | 53.6% | 298 | 24.8% |
| left_shoulder | 95 | 55.8% | 352 | 19.0% |
| right_elbow | 93 | 55.9% | 329 | 34.0% |
| right_hip | 107 | 43.9% | 357 | 25.8% |
| right_knee | 83 | 45.8% | 304 | 24.3% |
| right_shoulder | 101 | 44.6% | 347 | 23.3% |
