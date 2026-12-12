# Per-joint DTW separability on mocap angles (Phase 6 diagnostic)

Made by `python -m analysis.feedback_joints`. AUROC of one joint's distance to the
nearest correct reference from another subject, for spotting incorrect reps.
0.5 is chance; below 0.5 means incorrect reps are closer to the references.

| Exercise | Camera | left_elbow | left_shoulder | left_hip | left_knee | right_elbow | right_shoulder | right_hip | right_knee |
|---|---|---|---|---|---|---|---|---|---|
| arm abduction | c17 | 0.49 | 0.51 | 0.56 | 0.40 | 0.67 | 0.45 | 0.46 | 0.37 |
| arm abduction | c18 | 0.52 | 0.51 | 0.56 | 0.55 | 0.51 | 0.52 | 0.44 | 0.47 |
| arm VW | c17 | 0.63 | 0.66 | 0.59 | 0.49 | 0.60 | 0.55 | 0.51 | 0.50 |
| arm VW | c18 | 0.57 | 0.62 | 0.61 | 0.52 | 0.54 | 0.69 | 0.62 | 0.53 |
| push-ups | c17 | 0.61 | 0.63 | 0.85 | 0.58 | 0.63 | 0.75 | 0.85 | 0.49 |
| push-ups | c18 | 0.78 | 0.72 | 0.75 | 0.54 | 0.68 | 0.69 | 0.58 | 0.37 |
| leg abduction | c17 | 0.37 | 0.50 | 0.67 | 0.57 | 0.43 | 0.51 | 0.68 | 0.50 |
| leg abduction | c18 | 0.53 | 0.50 | 0.60 | 0.70 | 0.52 | 0.62 | 0.70 | 0.52 |
| lunge | c17 | 0.45 | 0.50 | 0.36 | 0.59 | 0.48 | 0.43 | 0.41 | 0.64 |
| lunge | c18 | 0.41 | 0.56 | 0.42 | 0.60 | 0.39 | 0.50 | 0.59 | 0.46 |
| squat | c17 | 0.34 | 0.46 | 0.57 | 0.57 | 0.41 | 0.57 | 0.64 | 0.57 |
| squat | c18 | 0.37 | 0.42 | 0.58 | 0.66 | 0.39 | 0.40 | 0.50 | 0.60 |
