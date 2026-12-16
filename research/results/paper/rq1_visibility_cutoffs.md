# RQ1: common visibility cutoffs (REHAB24-6)

All usable rep frames, main (bias-corrected) error; a bad frame has error > 10°. A frame is kept if the lowest visibility of the joint's three landmarks is at least the cutoff. Source: results/rq1/cutoffs.csv (analysis/calibration.py).

| Camera | Visibility cutoff | Frames kept | Bad frames removed | Bad frames let through | Mean error of kept frames | Bad among kept |
|---|---|---|---|---|---|---|
| both | none | 100.0% | 0.0% | 100.0% | 7.14° | 17.4% |
| both | 0.3 | 87.2% | 25.8% | 74.2% | 6.01° | 14.8% |
| both | 0.5 | 83.6% | 29.6% | 70.4% | 5.93° | 14.7% |
| both | 0.7 | 80.0% | 35.7% | 64.3% | 5.74° | 14.0% |
| both | 0.9 | 68.0% | 49.7% | 50.3% | 5.49° | 12.9% |
| c17 | none | 100.0% | 0.0% | 100.0% | 6.14° | 16.2% |
| c17 | 0.3 | 92.1% | 18.8% | 81.2% | 5.58° | 14.3% |
| c17 | 0.5 | 89.8% | 22.3% | 77.7% | 5.47° | 14.0% |
| c17 | 0.7 | 86.4% | 28.6% | 71.4% | 5.30° | 13.4% |
| c17 | 0.9 | 75.6% | 43.9% | 56.1% | 5.04° | 12.0% |
| c18 | none | 100.0% | 0.0% | 100.0% | 8.16° | 18.6% |
| c18 | 0.3 | 82.1% | 32.1% | 67.9% | 6.50° | 15.4% |
| c18 | 0.5 | 77.2% | 36.0% | 63.9% | 6.47° | 15.4% |
| c18 | 0.7 | 73.5% | 41.9% | 58.1% | 6.27° | 14.7% |
| c18 | 0.9 | 60.3% | 54.8% | 45.2% | 6.06° | 14.0% |
