# Phase 2: angle bias and error

Made by `build_table.py`.

Difference is MediaPipe minus ground truth, in degrees, over usable rep frames.

- **error** (main): removes the median difference for the same joint, camera
  and exercise over all other subjects (leave one subject out).
- **error_video** (sensitivity only): removes the median difference over the
  video's own frames. It can absorb a tracking failure that lasts a whole video.
- **error_raw**: nothing removed.

| Camera | Joint | Frames | Mean difference | Spread of video biases (SD) | Median raw error | Median error | Median error_video |
|---|---|---|---|---|---|---|---|
| c17 | left_elbow | 121,777 | 0.2 | 8.3 | 6.4 | 6.4 | 4.7 |
| c17 | left_hip | 126,664 | 2.2 | 4.4 | 3.5 | 3.0 | 2.0 |
| c17 | left_knee | 124,455 | 4.9 | 5.0 | 4.0 | 4.3 | 2.2 |
| c17 | left_shoulder | 124,420 | -4.1 | 7.2 | 7.5 | 4.4 | 3.0 |
| c17 | right_elbow | 119,855 | 0.1 | 6.7 | 6.1 | 6.0 | 4.5 |
| c17 | right_hip | 126,357 | 1.8 | 2.2 | 3.4 | 2.4 | 1.7 |
| c17 | right_knee | 124,506 | 3.3 | 4.5 | 3.6 | 3.5 | 1.8 |
| c17 | right_shoulder | 122,427 | -3.7 | 4.4 | 6.3 | 4.3 | 3.0 |
| c18 | left_elbow | 116,237 | -0.6 | 7.9 | 6.5 | 6.6 | 4.5 |
| c18 | left_hip | 125,322 | 0.8 | 4.4 | 3.2 | 3.4 | 1.9 |
| c18 | left_knee | 123,724 | 3.1 | 4.3 | 4.6 | 3.3 | 1.7 |
| c18 | left_shoulder | 118,694 | -2.5 | 4.9 | 5.8 | 4.1 | 3.1 |
| c18 | right_elbow | 117,643 | 5.0 | 17.8 | 9.3 | 8.5 | 6.7 |
| c18 | right_hip | 126,453 | 2.6 | 2.9 | 3.6 | 3.3 | 2.4 |
| c18 | right_knee | 126,464 | 6.7 | 5.2 | 6.4 | 3.8 | 2.0 |
| c18 | right_shoulder | 120,510 | -6.7 | 7.4 | 8.2 | 5.6 | 4.5 |

## Share of frames over each error threshold

| Camera | Error | > 5° | > 10° | > 15° |
|---|---|---|---|---|
| c17 | error | 40.9% | 16.2% | 7.3% |
| c17 | error_video | 29.2% | 11.6% | 5.7% |
| c17 | error_raw | 48.9% | 21.2% | 8.8% |
| c18 | error | 44.0% | 18.7% | 10.1% |
| c18 | error_video | 31.5% | 14.1% | 8.2% |
| c18 | error_raw | 53.6% | 25.1% | 12.3% |
