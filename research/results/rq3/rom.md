# Range-of-motion error per rep (secondary analysis, added after Phase 6)

Made by `python -m analysis.rom`. ROM = largest minus smallest joint angle in a rep
(at least 3 kept frames). Error = |ROM from MediaPipe - ROM from mocap| on
the same rep, per rep view and joint (8 joints). Strict leave one subject out: the
detector rows use each held-out subject's own fold refit and cutoff (equal data
loss: 20.0% of frames, like visibility < 0.7). 10 FPS, Phase 6 frames.

Compared on the 13,687 rep-joints that every row can measure (of 16,841
with a mocap ROM). 95% intervals from 1,000 draws of whole subjects; the
differences from all frames use the same draws.

Signed error = mean of (MediaPipe ROM - mocap ROM): above 0, MediaPipe overstates
the range of motion.

| Row | Not measurable | Mean ROM error | vs all frames | ROM error > 10° | vs all frames | Signed error |
|---|---|---|---|---|---|---|
| MediaPipe, all frames | 0.0% | 8.2° (7.0 to 9.5) | (baseline) | 22.5% (18.6 to 26.7) | (baseline) | 4.3° (3.1 to 5.4) |
| visibility >= 0.7 | 16.5% | 8.2° (7.1 to 9.4) | -0.0° (-0.2 to +0.1): no clear difference | 22.3% (18.7 to 26.2) | -0.2 points (-0.7 to +0.3): no clear difference | 3.0° (2.1 to 4.0) |
| detector, equal data loss | 7.8% | 10.3° (9.6 to 11.0) | +2.0° (+1.0 to +2.9): higher | 23.7% (21.2 to 26.4) | +1.2 points (-0.7 to +3.0): no clear difference | -3.3° (-4.4 to -2.0) |

## By exercise and camera

| Exercise | Camera | Rep-joints | Row | Mean ROM error | vs all frames | ROM error > 10° | Signed error |
|---|---|---|---|---|---|---|---|
| arm abduction | c17 | 1226 | MediaPipe, all frames | 5.2° (4.4 to 6.2) | (baseline) | 12.7% (10.1 to 15.5) | 4.1° (3.2 to 5.1) |
| arm abduction | c17 | 1226 | visibility >= 0.7 | 5.0° (4.2 to 5.8) | -0.2° (-0.6 to -0.0): lower | 12.0% (8.8 to 15.1) | 3.9° (3.0 to 4.8) |
| arm abduction | c17 | 1226 | detector, equal data loss | 5.6° (4.9 to 6.5) | +0.4° (-0.2 to +1.1): no clear difference | 11.9% (9.5 to 14.4) | 0.6° (-0.3 to 1.3) |
| arm abduction | c18 | 1051 | MediaPipe, all frames | 12.1° (8.9 to 15.3) | (baseline) | 20.7% (16.3 to 25.3) | 11.6° (8.3 to 14.9) |
| arm abduction | c18 | 1051 | visibility >= 0.7 | 10.6° (7.6 to 13.6) | -1.5° (-2.7 to -0.7): lower | 15.4% (11.6 to 19.1) | 9.8° (6.7 to 13.0) |
| arm abduction | c18 | 1051 | detector, equal data loss | 4.9° (4.0 to 6.0) | -7.2° (-9.4 to -4.8): lower | 12.8% (9.5 to 16.4) | 2.7° (1.3 to 4.4) |
| arm VW | c17 | 1638 | MediaPipe, all frames | 5.9° (4.8 to 6.9) | (baseline) | 18.6% (12.8 to 24.6) | 4.0° (2.9 to 5.1) |
| arm VW | c17 | 1638 | visibility >= 0.7 | 6.0° (4.9 to 7.0) | +0.1° (-0.1 to +0.4): no clear difference | 18.4% (12.3 to 24.2) | 3.2° (2.0 to 4.5) |
| arm VW | c17 | 1638 | detector, equal data loss | 10.6° (8.7 to 12.7) | +4.7° (+3.1 to +6.4): higher | 21.6% (15.6 to 27.9) | -2.9° (-4.8 to -1.0) |
| arm VW | c18 | 1223 | MediaPipe, all frames | 6.6° (5.3 to 8.0) | (baseline) | 19.8% (15.3 to 24.8) | 1.6° (0.4 to 2.8) |
| arm VW | c18 | 1223 | visibility >= 0.7 | 6.7° (5.3 to 8.1) | +0.0° (-0.0 to +0.1): no clear difference | 19.7% (15.1 to 24.9) | 1.5° (0.3 to 2.7) |
| arm VW | c18 | 1223 | detector, equal data loss | 19.6° (17.4 to 22.2) | +13.0° (+11.1 to +15.0): higher | 24.8% (21.0 to 29.0) | -14.2° (-16.6 to -12.0) |
| push-ups | c17 | 367 | MediaPipe, all frames | 11.1° (9.5 to 13.4) | (baseline) | 29.7% (26.1 to 33.1) | 3.5° (0.8 to 6.8) |
| push-ups | c17 | 367 | visibility >= 0.7 | 10.3° (8.4 to 12.8) | -0.7° (-1.9 to +0.0): no clear difference | 30.0% (26.1 to 33.7) | 2.0° (-0.6 to 4.6) |
| push-ups | c17 | 367 | detector, equal data loss | 16.8° (13.5 to 20.3) | +5.7° (+1.9 to +9.6): higher | 38.7% (35.0 to 42.0) | -13.4° (-18.0 to -9.0) |
| push-ups | c18 | 755 | MediaPipe, all frames | 8.8° (6.2 to 12.2) | (baseline) | 25.4% (16.6 to 34.0) | -1.8° (-4.8 to 3.0) |
| push-ups | c18 | 755 | visibility >= 0.7 | 8.4° (6.1 to 10.9) | -0.4° (-1.4 to +0.3): no clear difference | 23.8% (15.9 to 31.4) | -3.1° (-5.7 to 0.2) |
| push-ups | c18 | 755 | detector, equal data loss | 13.3° (9.3 to 17.9) | +4.5° (+2.9 to +6.1): higher | 33.8% (25.1 to 42.4) | -8.2° (-11.9 to -4.4) |
| leg abduction | c17 | 1482 | MediaPipe, all frames | 5.9° (4.8 to 6.9) | (baseline) | 13.7% (9.0 to 17.9) | 3.6° (2.2 to 5.0) |
| leg abduction | c17 | 1482 | visibility >= 0.7 | 5.4° (4.5 to 6.3) | -0.4° (-0.8 to -0.1): lower | 13.0% (8.6 to 17.1) | 2.8° (1.6 to 4.2) |
| leg abduction | c17 | 1482 | detector, equal data loss | 4.8° (4.3 to 5.4) | -1.0° (-1.8 to -0.3): lower | 11.0% (7.7 to 14.4) | 1.2° (-0.0 to 2.1) |
| leg abduction | c18 | 1151 | MediaPipe, all frames | 6.1° (4.6 to 7.5) | (baseline) | 13.9% (9.2 to 18.3) | 2.8° (1.4 to 4.0) |
| leg abduction | c18 | 1151 | visibility >= 0.7 | 5.8° (4.5 to 7.2) | -0.3° (-0.6 to -0.0): lower | 14.2% (9.1 to 18.8) | 1.7° (0.6 to 2.7) |
| leg abduction | c18 | 1151 | detector, equal data loss | 5.3° (3.8 to 7.1) | -0.8° (-1.7 to +0.2): no clear difference | 10.4% (5.5 to 16.1) | -0.3° (-2.2 to 1.2) |
| lunge | c17 | 1285 | MediaPipe, all frames | 8.5° (6.7 to 11.0) | (baseline) | 24.9% (17.2 to 35.4) | 2.1° (0.2 to 3.9) |
| lunge | c17 | 1285 | visibility >= 0.7 | 10.0° (7.5 to 12.8) | +1.4° (+0.7 to +2.3): higher | 26.1% (19.3 to 34.8) | -0.8° (-2.7 to 0.8) |
| lunge | c17 | 1285 | detector, equal data loss | 11.1° (8.8 to 13.6) | +2.6° (+1.4 to +3.9): higher | 26.1% (19.4 to 34.3) | -3.3° (-5.6 to -1.3) |
| lunge | c18 | 1122 | MediaPipe, all frames | 12.7° (10.1 to 15.6) | (baseline) | 37.8% (30.7 to 45.9) | 7.5° (3.5 to 12.0) |
| lunge | c18 | 1122 | visibility >= 0.7 | 13.0° (10.5 to 15.9) | +0.3° (-0.0 to +0.7): no clear difference | 39.5% (33.1 to 46.6) | 5.5° (1.0 to 10.6) |
| lunge | c18 | 1122 | detector, equal data loss | 12.7° (11.2 to 14.1) | +0.1° (-2.5 to +2.4): no clear difference | 36.6% (32.1 to 41.8) | -0.4° (-4.6 to 4.5) |
| squat | c17 | 1357 | MediaPipe, all frames | 9.6° (7.7 to 11.9) | (baseline) | 30.9% (24.0 to 39.2) | 4.0° (1.9 to 6.5) |
| squat | c17 | 1357 | visibility >= 0.7 | 9.9° (8.4 to 11.8) | +0.4° (-0.5 to +1.2): no clear difference | 32.0% (25.8 to 39.7) | 2.3° (0.2 to 4.7) |
| squat | c17 | 1357 | detector, equal data loss | 13.5° (11.4 to 15.9) | +3.9° (+1.2 to +6.9): higher | 40.1% (33.7 to 47.6) | -7.3° (-10.3 to -4.8) |
| squat | c18 | 1030 | MediaPipe, all frames | 11.0° (8.8 to 13.4) | (baseline) | 32.2% (22.8 to 42.6) | 7.5° (5.0 to 10.0) |
| squat | c18 | 1030 | visibility >= 0.7 | 11.1° (9.1 to 13.3) | +0.1° (-1.0 to +1.2): no clear difference | 33.0% (23.8 to 42.5) | 6.0° (3.5 to 8.6) |
| squat | c18 | 1030 | detector, equal data loss | 10.4° (8.6 to 12.1) | -0.6° (-2.6 to +1.8): no clear difference | 32.4% (25.0 to 40.7) | -1.9° (-3.9 to 0.2) |
