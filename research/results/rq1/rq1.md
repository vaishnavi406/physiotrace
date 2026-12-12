# RQ1: is MediaPipe visibility honest?

Made by `analysis/calibration.py`.

Usable rep frames only, one row per frame and joint. Visibility is the lowest of
the joint's three landmarks. A bad frame has an angle error over 10°.
Spearman is between visibility and error (negative means low visibility goes
with high error). AUROC is for 1 - visibility finding bad frames (0.5 is chance).
Risk-coverage area (AURC) is the mean error averaged over every share of frames
kept, keeping the most visible first; lower is better. Best: sorted by the true
error. Random: no sorting, the mean error.
AUROC intervals: 95%, 1,000 bootstrap draws of whole subjects.

Errors: **main** removes each joint, camera and exercise's bias, learned from
the other subjects. **per-video bias** (sensitivity) removes the video's own
median. **raw** removes nothing.

## Key results

| Frames | Error | Camera | Rows | Bad (>10°) | Spearman | AUROC (95% CI) | AURC visibility | AURC best | AURC random |
|---|---|---|---|---|---|---|---|---|---|
| all | main | both | 1,965,508 | 17.4% | -0.199 | 0.656 (0.628 to 0.687) | 5.32° | 2.20° | 7.14° |
| all | main | c17 | 990,461 | 16.2% | -0.224 | 0.668 (0.632 to 0.710) | 4.91° | 2.08° | 6.14° |
| all | main | c18 | 975,047 | 18.7% | -0.159 | 0.641 (0.615 to 0.668) | 5.96° | 2.34° | 8.16° |
| all | per-video bias | both | 1,965,508 | 12.8% | -0.210 | 0.675 (0.653 to 0.700) | 4.07° | 1.47° | 5.81° |
| all | per-video bias | c17 | 990,461 | 11.6% | -0.214 | 0.674 (0.640 to 0.706) | 3.82° | 1.41° | 4.89° |
| all | per-video bias | c18 | 975,047 | 14.1% | -0.201 | 0.671 (0.645 to 0.698) | 4.51° | 1.55° | 6.74° |
| all | raw | both | 1,965,508 | 23.1% | -0.269 | 0.683 (0.666 to 0.697) | 5.81° | 2.67° | 8.09° |
| all | raw | c17 | 990,461 | 21.2% | -0.291 | 0.698 (0.677 to 0.719) | 5.30° | 2.49° | 6.96° |
| all | raw | c18 | 975,047 | 25.1% | -0.234 | 0.665 (0.642 to 0.692) | 6.55° | 2.86° | 9.25° |
| without wrong-person frames | main | both | 1,964,340 | 17.4% | -0.199 | 0.656 (0.628 to 0.687) | 5.32° | 2.20° | 7.14° |
| without wrong-person frames | main | c17 | 990,461 | 16.2% | -0.224 | 0.668 (0.632 to 0.710) | 4.91° | 2.08° | 6.14° |
| without wrong-person frames | main | c18 | 973,879 | 18.7% | -0.158 | 0.641 (0.615 to 0.668) | 5.96° | 2.34° | 8.16° |
| without wrong-person frames | per-video bias | both | 1,964,340 | 12.8% | -0.210 | 0.675 (0.653 to 0.700) | 4.07° | 1.47° | 5.81° |
| without wrong-person frames | per-video bias | c17 | 990,461 | 11.6% | -0.214 | 0.674 (0.640 to 0.706) | 3.82° | 1.41° | 4.89° |
| without wrong-person frames | per-video bias | c18 | 973,879 | 14.0% | -0.201 | 0.671 (0.645 to 0.698) | 4.51° | 1.55° | 6.74° |
| without wrong-person frames | raw | both | 1,964,340 | 23.1% | -0.269 | 0.683 (0.666 to 0.697) | 5.81° | 2.66° | 8.09° |
| without wrong-person frames | raw | c17 | 990,461 | 21.2% | -0.291 | 0.698 (0.677 to 0.719) | 5.30° | 2.49° | 6.96° |
| without wrong-person frames | raw | c18 | 973,879 | 25.1% | -0.234 | 0.665 (0.642 to 0.693) | 6.54° | 2.86° | 9.25° |
| without multi-person reps | main | both | 1,562,078 | 17.9% | -0.173 | 0.640 (0.611 to 0.670) | 5.56° | 2.25° | 7.34° |
| without multi-person reps | main | c17 | 618,161 | 16.7% | -0.189 | 0.642 (0.606 to 0.681) | 5.15° | 2.12° | 6.12° |
| without multi-person reps | main | c18 | 943,917 | 18.6% | -0.153 | 0.638 (0.609 to 0.669) | 5.97° | 2.35° | 8.14° |
| without multi-person reps | per-video bias | both | 1,562,078 | 13.3% | -0.201 | 0.665 (0.644 to 0.687) | 4.25° | 1.51° | 6.02° |
| without multi-person reps | per-video bias | c17 | 618,161 | 12.1% | -0.203 | 0.656 (0.627 to 0.685) | 4.00° | 1.45° | 4.94° |
| without multi-person reps | per-video bias | c18 | 943,917 | 14.0% | -0.199 | 0.668 (0.641 to 0.697) | 4.52° | 1.55° | 6.73° |
| without multi-person reps | raw | both | 1,562,078 | 23.6% | -0.256 | 0.674 (0.655 to 0.691) | 5.99° | 2.71° | 8.29° |
| without multi-person reps | raw | c17 | 618,161 | 21.4% | -0.285 | 0.689 (0.664 to 0.712) | 5.39° | 2.51° | 6.91° |
| without multi-person reps | raw | c18 | 943,917 | 24.9% | -0.228 | 0.663 (0.641 to 0.690) | 6.54° | 2.85° | 9.20° |

## Common visibility cutoffs

A frame is kept if its visibility is at least the cutoff. Cutoff 0 keeps
everything. Bad caught: share of all bad frames that the cutoff removes.
Bad frames kept: share of all bad frames that get through (100% - bad caught).
Bad among kept: share of the kept frames that are bad.

| Frames | Error | Camera | Cutoff | Kept | Bad caught | Bad frames kept | Mean error kept | Bad among kept |
|---|---|---|---|---|---|---|---|---|
| all | main | both | 0.0 | 100.0% | 0.0% | 100.0% | 7.14° | 17.4% |
| all | main | both | 0.3 | 87.2% | 25.8% | 74.2% | 6.01° | 14.8% |
| all | main | both | 0.5 | 83.6% | 29.6% | 70.4% | 5.93° | 14.7% |
| all | main | both | 0.7 | 80.0% | 35.7% | 64.3% | 5.74° | 14.0% |
| all | main | both | 0.9 | 68.0% | 49.7% | 50.3% | 5.49° | 12.9% |
| all | main | c17 | 0.0 | 100.0% | 0.0% | 100.0% | 6.14° | 16.2% |
| all | main | c17 | 0.3 | 92.1% | 18.8% | 81.2% | 5.58° | 14.3% |
| all | main | c17 | 0.5 | 89.8% | 22.3% | 77.7% | 5.47° | 14.0% |
| all | main | c17 | 0.7 | 86.4% | 28.6% | 71.4% | 5.30° | 13.4% |
| all | main | c17 | 0.9 | 75.6% | 43.9% | 56.1% | 5.04° | 12.0% |
| all | main | c18 | 0.0 | 100.0% | 0.0% | 100.0% | 8.16° | 18.7% |
| all | main | c18 | 0.3 | 82.1% | 32.1% | 67.9% | 6.50° | 15.4% |
| all | main | c18 | 0.5 | 77.2% | 36.0% | 64.0% | 6.47° | 15.4% |
| all | main | c18 | 0.7 | 73.5% | 41.9% | 58.1% | 6.27° | 14.7% |
| all | main | c18 | 0.9 | 60.3% | 54.8% | 45.2% | 6.06° | 14.0% |
| all | per-video bias | both | 0.0 | 100.0% | 0.0% | 100.0% | 5.81° | 12.8% |
| all | per-video bias | both | 0.3 | 87.2% | 29.5% | 70.5% | 4.72° | 10.4% |
| all | per-video bias | both | 0.5 | 83.6% | 33.4% | 66.6% | 4.67° | 10.2% |
| all | per-video bias | both | 0.7 | 80.0% | 39.1% | 60.9% | 4.51° | 9.8% |
| all | per-video bias | both | 0.9 | 68.0% | 53.2% | 46.8% | 4.25° | 8.8% |
| all | per-video bias | c17 | 0.0 | 100.0% | 0.0% | 100.0% | 4.89° | 11.6% |
| all | per-video bias | c17 | 0.3 | 92.1% | 20.6% | 79.4% | 4.40° | 10.0% |
| all | per-video bias | c17 | 0.5 | 89.8% | 24.1% | 75.9% | 4.32° | 9.8% |
| all | per-video bias | c17 | 0.7 | 86.4% | 30.3% | 69.7% | 4.16° | 9.4% |
| all | per-video bias | c17 | 0.9 | 75.6% | 45.6% | 54.4% | 3.92° | 8.4% |
| all | per-video bias | c18 | 0.0 | 100.0% | 0.0% | 100.0% | 6.74° | 14.1% |
| all | per-video bias | c18 | 0.3 | 82.1% | 37.0% | 63.0% | 5.10° | 10.8% |
| all | per-video bias | c18 | 0.5 | 77.2% | 41.1% | 58.9% | 5.08° | 10.7% |
| all | per-video bias | c18 | 0.7 | 73.5% | 46.4% | 53.6% | 4.91° | 10.2% |
| all | per-video bias | c18 | 0.9 | 60.3% | 59.6% | 40.4% | 4.67° | 9.4% |
| without wrong-person frames | main | both | 0.0 | 100.0% | 0.0% | 100.0% | 7.14° | 17.4% |
| without wrong-person frames | main | both | 0.3 | 87.2% | 25.8% | 74.2% | 6.00° | 14.8% |
| without wrong-person frames | main | both | 0.5 | 83.6% | 29.6% | 70.4% | 5.93° | 14.7% |
| without wrong-person frames | main | both | 0.7 | 80.0% | 35.7% | 64.3% | 5.74° | 14.0% |
| without wrong-person frames | main | both | 0.9 | 68.0% | 49.7% | 50.3% | 5.49° | 12.9% |
| without wrong-person frames | main | c17 | 0.0 | 100.0% | 0.0% | 100.0% | 6.14° | 16.2% |
| without wrong-person frames | main | c17 | 0.3 | 92.1% | 18.8% | 81.2% | 5.58° | 14.3% |
| without wrong-person frames | main | c17 | 0.5 | 89.8% | 22.3% | 77.7% | 5.47° | 14.0% |
| without wrong-person frames | main | c17 | 0.7 | 86.4% | 28.6% | 71.4% | 5.30° | 13.4% |
| without wrong-person frames | main | c17 | 0.9 | 75.6% | 43.9% | 56.1% | 5.04° | 12.0% |
| without wrong-person frames | main | c18 | 0.0 | 100.0% | 0.0% | 100.0% | 8.16° | 18.7% |
| without wrong-person frames | main | c18 | 0.3 | 82.1% | 32.1% | 67.9% | 6.49° | 15.4% |
| without wrong-person frames | main | c18 | 0.5 | 77.2% | 36.1% | 63.9% | 6.47° | 15.4% |
| without wrong-person frames | main | c18 | 0.7 | 73.4% | 41.9% | 58.1% | 6.27° | 14.7% |
| without wrong-person frames | main | c18 | 0.9 | 60.3% | 54.8% | 45.2% | 6.06° | 14.0% |
| without wrong-person frames | per-video bias | both | 0.0 | 100.0% | 0.0% | 100.0% | 5.81° | 12.8% |
| without wrong-person frames | per-video bias | both | 0.3 | 87.2% | 29.5% | 70.5% | 4.72° | 10.4% |
| without wrong-person frames | per-video bias | both | 0.5 | 83.6% | 33.4% | 66.6% | 4.66° | 10.2% |
| without wrong-person frames | per-video bias | both | 0.7 | 80.0% | 39.1% | 60.9% | 4.51° | 9.8% |
| without wrong-person frames | per-video bias | both | 0.9 | 68.0% | 53.2% | 46.8% | 4.25° | 8.8% |
| without wrong-person frames | per-video bias | c17 | 0.0 | 100.0% | 0.0% | 100.0% | 4.89° | 11.6% |
| without wrong-person frames | per-video bias | c17 | 0.3 | 92.1% | 20.6% | 79.4% | 4.40° | 10.0% |
| without wrong-person frames | per-video bias | c17 | 0.5 | 89.8% | 24.1% | 75.9% | 4.32° | 9.8% |
| without wrong-person frames | per-video bias | c17 | 0.7 | 86.4% | 30.3% | 69.7% | 4.16° | 9.4% |
| without wrong-person frames | per-video bias | c17 | 0.9 | 75.6% | 45.6% | 54.4% | 3.92° | 8.4% |
| without wrong-person frames | per-video bias | c18 | 0.0 | 100.0% | 0.0% | 100.0% | 6.74° | 14.0% |
| without wrong-person frames | per-video bias | c18 | 0.3 | 82.1% | 37.0% | 63.0% | 5.09° | 10.8% |
| without wrong-person frames | per-video bias | c18 | 0.5 | 77.2% | 41.2% | 58.8% | 5.07° | 10.7% |
| without wrong-person frames | per-video bias | c18 | 0.7 | 73.4% | 46.5% | 53.5% | 4.91° | 10.2% |
| without wrong-person frames | per-video bias | c18 | 0.9 | 60.3% | 59.6% | 40.4% | 4.67° | 9.4% |

## Bad-frame threshold

| Error | Threshold | Camera | Bad | AUROC |
|---|---|---|---|---|
| main | 5° | both | 42.5% | 0.601 |
| main | 5° | c17 | 40.9% | 0.619 |
| main | 5° | c18 | 44.0% | 0.579 |
| main | 10° | both | 17.4% | 0.656 |
| main | 10° | c17 | 16.2% | 0.668 |
| main | 10° | c18 | 18.7% | 0.641 |
| main | 15° | both | 8.7% | 0.708 |
| main | 15° | c17 | 7.3% | 0.716 |
| main | 15° | c18 | 10.1% | 0.691 |
| per-video bias | 5° | both | 30.3% | 0.615 |
| per-video bias | 5° | c17 | 29.2% | 0.617 |
| per-video bias | 5° | c18 | 31.5% | 0.610 |
| per-video bias | 10° | both | 12.8% | 0.675 |
| per-video bias | 10° | c17 | 11.6% | 0.674 |
| per-video bias | 10° | c18 | 14.1% | 0.671 |
| per-video bias | 15° | both | 6.9% | 0.724 |
| per-video bias | 15° | c17 | 5.7% | 0.730 |
| per-video bias | 15° | c18 | 8.2% | 0.710 |

## Wrong-person frames as their own category

Main error. Bad and good frames here exclude wrong-person frames.

| Camera | Category | Rows | Share | Median visibility | Median error |
|---|---|---|---|---|---|
| both | good | 1,622,281 | 82.54% | 0.977 | 3.3° |
| both | bad (tracking error) | 342,059 | 17.40% | 0.902 | 15.0° |
| both | wrong person | 1,168 | 0.06% | 0.973 | 3.3° |
| c17 | good | 830,041 | 83.80% | 0.986 | 3.2° |
| c17 | bad (tracking error) | 160,420 | 16.20% | 0.941 | 14.3° |
| c17 | wrong person | 0 | 0.00% | none | none |
| c18 | good | 792,240 | 81.25% | 0.956 | 3.4° |
| c18 | bad (tracking error) | 181,639 | 18.63% | 0.855 | 15.8° |
| c18 | wrong person | 1,168 | 0.12% | 0.973 | 3.3° |

## By group (main error, all frames)

| Split by | Group | Rows | Bad (>10°) | Spearman | AUROC |
|---|---|---|---|---|---|
| camera | c17 | 990,461 | 16.2% | -0.224 | 0.668 |
| camera | c18 | 975,047 | 18.7% | -0.159 | 0.641 |
| joint | left_elbow | 238,014 | 32.6% | -0.264 | 0.651 |
| joint | left_hip | 251,986 | 6.2% | -0.049 | 0.540 |
| joint | left_knee | 248,179 | 12.0% | -0.135 | 0.630 |
| joint | left_shoulder | 243,114 | 18.8% | -0.196 | 0.662 |
| joint | right_elbow | 237,498 | 35.2% | -0.309 | 0.670 |
| joint | right_hip | 252,810 | 4.4% | -0.125 | 0.532 |
| joint | right_knee | 250,970 | 10.4% | -0.060 | 0.549 |
| joint | right_shoulder | 242,937 | 21.7% | -0.226 | 0.658 |
| exercise | Ex1 | 429,922 | 11.3% | -0.197 | 0.716 |
| exercise | Ex2 | 522,096 | 15.9% | -0.149 | 0.650 |
| exercise | Ex3 | 170,304 | 23.8% | -0.359 | 0.713 |
| exercise | Ex4 | 289,578 | 19.9% | -0.276 | 0.694 |
| exercise | Ex5 | 269,497 | 22.0% | -0.196 | 0.630 |
| exercise | Ex6 | 284,111 | 18.7% | -0.104 | 0.568 |
| camera and exercise | c17 Ex1 | 216,382 | 9.9% | -0.161 | 0.661 |
| camera and exercise | c17 Ex2 | 265,532 | 12.8% | -0.121 | 0.637 |
| camera and exercise | c17 Ex3 | 85,332 | 29.7% | -0.312 | 0.679 |
| camera and exercise | c17 Ex4 | 145,738 | 18.8% | -0.304 | 0.715 |
| camera and exercise | c17 Ex5 | 134,396 | 16.5% | -0.159 | 0.626 |
| camera and exercise | c17 Ex6 | 143,081 | 21.1% | -0.220 | 0.630 |
| camera and exercise | c18 Ex1 | 213,540 | 12.8% | -0.231 | 0.777 |
| camera and exercise | c18 Ex2 | 256,564 | 19.0% | -0.097 | 0.635 |
| camera and exercise | c18 Ex3 | 84,972 | 17.9% | -0.350 | 0.760 |
| camera and exercise | c18 Ex4 | 143,840 | 21.0% | -0.247 | 0.672 |
| camera and exercise | c18 Ex5 | 135,101 | 27.5% | -0.219 | 0.628 |
| camera and exercise | c18 Ex6 | 141,030 | 16.3% | -0.062 | 0.546 |
| camera and joint | c17 left_elbow | 121,777 | 32.2% | -0.330 | 0.689 |
| camera and joint | c17 left_hip | 126,664 | 5.5% | -0.201 | 0.636 |
| camera and joint | c17 left_knee | 124,455 | 14.6% | -0.328 | 0.714 |
| camera and joint | c17 left_shoulder | 124,420 | 20.2% | -0.298 | 0.724 |
| camera and joint | c17 right_elbow | 119,855 | 27.3% | -0.229 | 0.632 |
| camera and joint | c17 right_hip | 126,357 | 3.6% | -0.015 | 0.350 |
| camera and joint | c17 right_knee | 124,506 | 11.1% | -0.096 | 0.618 |
| camera and joint | c17 right_shoulder | 122,427 | 16.3% | -0.006 | 0.529 |
| camera and joint | c18 left_elbow | 116,237 | 33.0% | -0.240 | 0.640 |
| camera and joint | c18 left_hip | 125,322 | 6.9% | 0.112 | 0.455 |
| camera and joint | c18 left_knee | 123,724 | 9.4% | 0.184 | 0.403 |
| camera and joint | c18 left_shoulder | 118,694 | 17.4% | -0.093 | 0.589 |
| camera and joint | c18 right_elbow | 117,643 | 43.4% | -0.312 | 0.657 |
| camera and joint | c18 right_hip | 126,453 | 5.1% | -0.016 | 0.539 |
| camera and joint | c18 right_knee | 126,464 | 9.8% | -0.022 | 0.534 |
| camera and joint | c18 right_shoulder | 120,510 | 27.1% | -0.371 | 0.718 |
| facing the camera | front | 567,118 | 9.6% | -0.183 | 0.689 |
| facing the camera | half-profile | 840,549 | 17.6% | -0.129 | 0.607 |
| facing the camera | profile | 557,841 | 25.1% | -0.180 | 0.618 |
| lighting | dim | 626,481 | 17.7% | -0.215 | 0.662 |
| lighting | normal | 1,339,027 | 17.3% | -0.191 | 0.653 |
| subject | subject 1 | 282,753 | 16.1% | -0.231 | 0.699 |
| subject | subject 10 | 12,222 | 18.5% | -0.387 | 0.731 |
| subject | subject 2 | 205,074 | 22.4% | -0.177 | 0.610 |
| subject | subject 3 | 234,850 | 14.8% | -0.221 | 0.669 |
| subject | subject 4 | 165,087 | 19.9% | -0.246 | 0.678 |
| subject | subject 5 | 189,778 | 12.7% | -0.186 | 0.705 |
| subject | subject 6 | 193,615 | 21.1% | -0.230 | 0.679 |
| subject | subject 7 | 203,962 | 13.4% | -0.134 | 0.644 |
| subject | subject 8 | 283,384 | 22.6% | -0.138 | 0.585 |
| subject | subject 9 | 194,783 | 12.8% | -0.228 | 0.704 |
