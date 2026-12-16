# Range-of-motion error per rep (REHAB24-6)

ROM = largest minus smallest joint angle in a rep; error = |MediaPipe ROM - mocap ROM| per rep view and joint, on the 13,687 rep-joints every row can measure. Detector row: equal data loss (20.0% of frames). 95% intervals: whole-subject bootstrap. Source: results/rq3/rom.csv (analysis/rom.py).

| Frames used | Rep-joints | Not measurable | Mean ROM error | vs all frames | ROM error > 10° | Signed error (MediaPipe - mocap) |
|---|---|---|---|---|---|---|
| MediaPipe, all frames | 13,687 | 0.0% | 8.2° (7.0 to 9.5) | baseline | 22.5% (18.6% to 26.7%) | 4.3° (3.1 to 5.4) |
| visibility >= 0.7 | 13,687 | 16.5% | 8.2° (7.1 to 9.4) | -0.0° (-0.2 to +0.1): no clear difference | 22.3% (18.7% to 26.2%) | 3.0° (2.1 to 4.0) |
| detector, equal data loss | 13,687 | 7.8% | 10.3° (9.6 to 11.0) | +2.0° (+1.0 to +2.9): higher | 23.7% (21.2% to 26.4%) | -3.3° (-4.4 to -2.0) |
