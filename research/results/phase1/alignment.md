# Phase 1: do the joints line up with the videos?

Made by `check_alignment.py`. Distances are shares of torso length.

## Extraction

| Camera | Videos | Frames | Pose found |
|---|---|---|---|
| c17 | 64 | 184,783 | 99.94% |
| c18 | 64 | 184,783 | 99.98% |

Joint frames minus video frames: 0 in 44 videos, 1 in 84 videos.

## Orientation

The five closest versions per camera.

| Camera | Joints | Median distance | Best in |
|---|---|---|---|
| c17 | as given | 0.095 | 64 of 64 videos |
| c17 | as given, sides swapped | 0.621 | 0 of 64 videos |
| c17 | upside down | 1.389 | 0 of 64 videos |
| c17 | mirrored | 1.605 | 0 of 64 videos |
| c17 | upside down, sides swapped | 1.646 | 0 of 64 videos |
| c18 | as given | 0.104 | 64 of 64 videos |
| c18 | as given, sides swapped | 0.532 | 0 of 64 videos |
| c18 | mirrored, sides swapped | 0.665 | 0 of 64 videos |
| c18 | mirrored | 0.812 | 0 of 64 videos |
| c18 | upside down | 1.310 | 0 of 64 videos |

## Timing

| Camera | Median shift | Within 1 frame | Within 2 frames | All shifts |
|---|---|---|---|---|
| c17 | 0 | 64 of 64 | 64 of 64 | -1: 8, 0: 56 |
| c18 | 0 | 58 of 64 | 61 of 64 | -8: 1, -3: 2, -2: 2, -1: 11, 0: 45, 1: 2, 2: 1 |

## Fit by facing

| Camera | Person faces | Reps | Median distance | 90th percentile |
|---|---|---|---|---|
| c17 | front | 499 | 0.083 | 0.106 |
| c17 | half-profile | 462 | 0.110 | 0.144 |
| c17 | profile | 96 | 0.132 | 0.193 |
| c18 | front | 96 | 0.116 | 0.165 |
| c18 | half-profile | 462 | 0.090 | 0.114 |
| c18 | profile | 499 | 0.121 | 0.175 |
