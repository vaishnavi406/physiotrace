# TrustPose: headline results

Made by `python -m analysis.paper` from results already in `research/results/`. Each number names the file and the script that computed it. 95% intervals are from 1,000 bootstrap draws of whole subjects (COCO: whole images). Bad frame = joint-angle error > 10° (main, bias-corrected) unless stated.

## RQ1: is MediaPipe visibility honest? (REHAB24-6, 1,965,508 joint-frames)
- AUROC of (1 - visibility) for bad frames: **0.656 (0.628 to 0.687)**; Spearman with error -0.199. (`rq1/key.csv`, analysis/calibration.py)
- Risk-coverage area: visibility 5.32°, random 7.14°, oracle 2.20°. (`rq1/key.csv`, analysis/calibration.py)
- Cutoff 0.7 keeps 80.0% of frames and lets **64.3%** of bad frames through; cutoff 0.9 keeps 68.0% and lets 50.3% through. (`rq1/cutoffs.csv`, analysis/calibration.py)

## RQ2: a better detector? (leave one subject out, 10 FPS, no presence)
- Deployable logistic regression AUROC **0.789 (0.767 to 0.818)** vs visibility alone 0.655 (0.628 to 0.686). (`rq2/all_results.csv`, analysis/detector.py, analysis/temporal.py, analysis/rq2_report.py)
- Highest AUROC: random forest, with windows, 0.819 (0.795 to 0.846); intervals overlap the logistic regression (no clear difference). (`rq2/all_results.csv`, analysis/detector.py, analysis/temporal.py, analysis/rq2_report.py)
- At equal data loss (20.0% discarded), bad frames let through: visibility **64.3% (61.1% to 67.1%)**, logistic regression **49.0% (44.9% to 52.3%)**. (`rq2/equal_loss.csv`, analysis/detector.py, analysis/temporal.py, analysis/rq2_report.py)
- Joint identity alone (joint prior) reaches AUROC 0.736 (0.709 to 0.768); within each joint, mean AUROC is 0.611 (0.581 to 0.646) for visibility and 0.737 (0.726 to 0.765) for the logistic regression. (`rq2/ablation.csv`, `rq2/within_joint.csv`, analysis/ablation.py)

## RQ4: lying and horizontal bodies
- COCO, bad-joint rate: lying 51.8% (47.3% to 56.0%) vs upright 26.7% (24.4% to 29.0%), difference 25.1% (20.0% to 30.0%). (`rq4/coco.csv`, analysis/coco_lying.py)
- COCO, visibility AUROC: lying 0.663 (0.620 to 0.703) vs upright 0.630 (0.597 to 0.660): no clear difference. No pose found: 11.4% lying vs 5.5% upright. (`rq4/coco.csv`, analysis/coco_lying.py)
- REHAB24-6 push-ups vs upright exercises, bad-frame rate 23.8% (17.3% to 30.4%) vs 16.8% (14.5% to 19.2%); visibility AUROC 0.713 (0.673 to 0.763) vs 0.646 (0.613 to 0.682). (`rq4/rehab_horizontal.csv`, analysis/horizontal.py)

## RQ3: does filtering help? (Phase 6, REHAB24-6 rep views)
- Random forest balanced accuracy: mocap angles 64.5% (60.8% to 68.8%), MediaPipe all frames 61.5% (58.5% to 64.6%), visibility ≥ 0.7 58.8% (55.7% to 63.0%) (worse), detector at equal data loss 62.4% (60.1% to 64.9%) (no clear difference). (`rq3/rf_feedback.csv`, analysis/rf_feedback.py)
- DTW scorer is at chance even on mocap angles: balanced accuracy 49.1% (46.4% to 52.4%) (negative result). (`rq3/feedback.csv`, analysis/feedback.py)
- Mean ROM error per rep-joint: all frames 8.2° (7.0 to 9.5), visibility ≥ 0.7 8.2° (7.1 to 9.4), detector 10.3° (9.6 to 11.0) (higher). (`rq3/rom.csv`, analysis/rom.py)
- Trust signal for ROM error > 10°: trusted-ratio AUROC **0.776 (0.754 to 0.800)** vs mean visibility 0.641 (0.615 to 0.672). Mean ROM error 21.5° in the lowest trusted-ratio quartile vs 4.6° in the highest. (`rq3/trust_signal.csv`, `rq3/trust_signal_quartiles.csv`, analysis/trust_signal.py)

## Files in this folder
- `rq1_risk_coverage.png/.svg`
- `rq1_risk_coverage_curve.csv`
- `rq1_visibility_cutoffs.md/.csv`
- `rq2_detector_comparison.md/.csv`
- `rq2_equal_data_loss.md/.csv`
- `rq2_joint_ablation.md/.csv`
- `rq2_within_joint_auroc.md/.csv`
- `rq4_coco_lying_vs_upright.md/.csv`
- `rq4_pushups_vs_upright.md/.csv`
- `rq3_rf_feedback.md/.csv`
- `rq3_dtw_feedback_negative.md/.csv`
- `rq3_rom_error.md/.csv`
- `rq3_trust_signal.md/.csv`
- `rq3_trust_signal_quartiles.md/.csv`
- `architecture.png/.svg`
