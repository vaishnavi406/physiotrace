# Does the rep-level trust signal predict ROM error?

All frames kept. Trusted ratio = share of a rep-joint's frames with detector score below 0.267 (the app's rule), scored by each subject's own fold refit. AUROC of (1 - signal) for spotting rep-joints with ROM error > 10°. Source: results/rq3/trust_signal.csv (analysis/trust_signal.py).

| Exercise | Camera | Rep-joints | Bad (ROM error > 10°) | Trusted ratio AUROC | Mean visibility AUROC | Difference | Reading |
|---|---|---|---|---|---|---|---|
| all | all | 16,841 | 26.4% | 0.776 (0.754 to 0.800) | 0.641 (0.615 to 0.672) | +0.135 (+0.111 to +0.161) | trusted ratio better |
| arm abduction | c17 | 1,424 | 16.6% | 0.859 (0.800 to 0.906) | 0.696 (0.608 to 0.777) | +0.163 (+0.071 to +0.265) | trusted ratio better |
| arm abduction | c18 | 1,424 | 27.5% | 0.903 (0.884 to 0.923) | 0.784 (0.750 to 0.820) | +0.119 (+0.079 to +0.147) | trusted ratio better |
| arm VW | c17 | 1,664 | 19.0% | 0.716 (0.643 to 0.810) | 0.550 (0.380 to 0.727) | +0.166 (-0.023 to +0.344) | no clear difference |
| arm VW | c18 | 1,664 | 25.4% | 0.848 (0.831 to 0.868) | 0.610 (0.547 to 0.679) | +0.237 (+0.171 to +0.302) | trusted ratio better |
| push-ups | c17 | 768 | 30.9% | 0.806 (0.759 to 0.857) | 0.592 (0.547 to 0.637) | +0.214 (+0.178 to +0.258) | trusted ratio better |
| push-ups | c18 | 768 | 25.8% | 0.742 (0.678 to 0.820) | 0.768 (0.690 to 0.826) | -0.026 (-0.104 to +0.060) | no clear difference |
| leg abduction | c17 | 1,680 | 18.2% | 0.820 (0.779 to 0.868) | 0.806 (0.770 to 0.851) | +0.014 (-0.024 to +0.043) | no clear difference |
| leg abduction | c18 | 1,678 | 22.4% | 0.823 (0.786 to 0.858) | 0.745 (0.726 to 0.771) | +0.078 (+0.029 to +0.120) | trusted ratio better |
| lunge | c17 | 1,392 | 27.2% | 0.683 (0.626 to 0.752) | 0.618 (0.567 to 0.678) | +0.065 (-0.016 to +0.167) | no clear difference |
| lunge | c18 | 1,368 | 41.9% | 0.689 (0.661 to 0.722) | 0.646 (0.556 to 0.735) | +0.043 (-0.028 to +0.117) | no clear difference |
| squat | c17 | 1,518 | 33.9% | 0.652 (0.586 to 0.705) | 0.547 (0.491 to 0.604) | +0.105 (+0.052 to +0.160) | trusted ratio better |
| squat | c18 | 1,493 | 33.6% | 0.683 (0.599 to 0.764) | 0.542 (0.470 to 0.620) | +0.141 (+0.088 to +0.197) | trusted ratio better |
