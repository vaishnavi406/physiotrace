"""Phase 8: paper figures, tables and a headline-number summary.

    python -m analysis.paper

Reads results that earlier scripts already wrote (results/rq1 to rq4) and, for the
risk-coverage curve only, the cached frame table that analysis/calibration.py
uses. No new analysis: every number is copied from those results. Writes to
results/paper/: tables as Markdown and CSV, figures as PNG (300 dpi) and SVG, and
results_summary.md with every headline number and the script that made it.
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

from analysis.calibration import by_camera, load  # noqa: E402
from dataset import ROOT  # noqa: E402
from metrics import risk_coverage  # noqa: E402

RESULTS = ROOT / "results"
OUT = RESULTS / "paper"
EXERCISES = {1: "arm abduction", 2: "arm VW", 3: "push-ups", 4: "leg abduction", 5: "lunge", 6: "squat"}
SOURCES = {
    "rq1": "analysis/calibration.py",
    "rq2": "analysis/detector.py, analysis/temporal.py, analysis/rq2_report.py",
    "ablation": "analysis/ablation.py",
    "coco": "analysis/coco_lying.py",
    "horizontal": "analysis/horizontal.py",
    "rf": "analysis/rf_feedback.py",
    "dtw": "analysis/feedback.py",
    "rom": "analysis/rom.py",
    "trust": "analysis/trust_signal.py",
}
GRID = np.linspace(0.005, 1.0, 200)  # coverage points kept for the curve figure and CSV
BLUE, RED, GREY = "#257de0", "#d1495b", "#5f6b7a"


# ---------- formatting ----------

def read(path):
    return pd.read_csv(RESULTS / path)


def discarded():
    """Share of frames every method drops at equal data loss (visibility < 0.7)."""
    return pct(read("rq2/equal_loss.csv").discarded.iloc[0])


def pct(x, digits=1):
    return f"{100 * x:.{digits}f}%"


def ci(value, low, high, kind="num", digits=3):
    """Estimate with its 95% interval, e.g. 0.656 (0.628 to 0.687)."""
    if kind == "pct":
        return f"{pct(value)} ({pct(low)} to {pct(high)})"
    if kind == "deg":
        return f"{value:.1f}° ({low:.1f} to {high:.1f})"
    return f"{value:.{digits}f} ({low:.{digits}f} to {high:.{digits}f})"


def reading(low, high, above="higher", below="lower"):
    """Verdict from a difference interval: overlap with 0 means no clear difference."""
    if low > 0:
        return above
    if high < 0:
        return below
    return "no clear difference"


def save_table(frame, name, title, note):
    """The paper table as CSV (as shown) and Markdown with a title and note."""
    frame.to_csv(OUT / f"{name}.csv", index=False)
    header = "| " + " | ".join(frame.columns) + " |"
    rule = "|" + "---|" * len(frame.columns)
    rows = ["| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    text = [f"# {title}", "", note, "", header, rule, *rows, ""]
    (OUT / f"{name}.md").write_text("\n".join(text), encoding="utf-8")
    return name


def save_figure(figure, name):
    figure.savefig(OUT / f"{name}.png", dpi=300, bbox_inches="tight")
    figure.savefig(OUT / f"{name}.svg", bbox_inches="tight")
    plt.close(figure)
    return name


# ---------- 1. RQ1 ----------

def rq1_risk_coverage():
    """Mean error of the frames kept: visibility order vs random vs oracle."""
    table = load()
    curves, rows = {}, []
    for camera, part in by_camera(table):
        error = part.error.to_numpy(float)
        cov, risk = risk_coverage(1 - part.visibility.to_numpy(float), error)
        best_cov, best_risk = risk_coverage(error, error)
        vis = np.interp(GRID, cov, risk)
        oracle = np.interp(GRID, best_cov, best_risk)
        curves[camera] = (vis, oracle, error.mean())
        rows += [{"camera": camera, "coverage": round(c, 3), "visibility": round(v, 4),
                  "oracle": round(o, 4), "random": round(error.mean(), 4)}
                 for c, v, o in zip(GRID, vis, oracle)]
    pd.DataFrame(rows).to_csv(OUT / "rq1_risk_coverage_curve.csv", index=False)

    key = read("rq1/key.csv")
    key = key[(key.population == "all") & (key.error == "main")].set_index("camera")
    figure, axes = plt.subplots(1, 3, figsize=(13, 4.4))
    titles = {"both": "Both cameras", "c17": "Camera 17", "c18": "Camera 18"}
    for axis, camera in zip(axes, ["both", "c17", "c18"]):
        vis, oracle, random = curves[camera]
        k = key.loc[camera]
        axis.axhline(random, color=GREY, linestyle=":", linewidth=2, label="random removal")
        axis.plot(GRID, vis, color=BLUE, linewidth=2, label="lowest visibility removed first")
        axis.plot(GRID, oracle, color=RED, linewidth=2, linestyle="--", label="oracle: truly worst removed first")
        axis.set_title(f"{titles[camera]}, visibility AUROC {k.auroc:.3f}\n"
                       f"AURC: visibility {k.aurc_visibility:.2f}°, random {k.aurc_random:.2f}°, oracle {k.aurc_best:.2f}°",
                       fontsize=9.5)
        axis.set_xlabel("Share of frames kept")
        axis.set_xlim(0, 1)
        axis.set_ylim(0, 1.08 * max(vis.max(), oracle.max(), random))
        axis.grid(alpha=0.25)
    axes[0].set_ylabel("Mean joint-angle error of kept frames (°)")
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, -0.02))
    figure.tight_layout(rect=(0, 0.06, 1, 1))
    return save_figure(figure, "rq1_risk_coverage")


def rq1_cutoffs():
    c = read("rq1/cutoffs.csv")
    c = c[(c.population == "all") & (c.error == "main")]
    frame = pd.DataFrame({
        "Camera": c.camera,
        "Visibility cutoff": c.cutoff.map(lambda v: "none" if v == 0 else f"{v:.1f}"),
        "Frames kept": c.kept.map(pct),
        "Bad frames removed": c.bad_caught.map(pct),
        "Bad frames let through": c.bad_kept.map(pct),
        "Mean error of kept frames": c.mean_error_kept.map(lambda v: f"{v:.2f}°"),
        "Bad among kept": c.bad_share_kept.map(pct),
    })
    return save_table(frame, "rq1_visibility_cutoffs", "RQ1: common visibility cutoffs (REHAB24-6)",
                      "All usable rep frames, main (bias-corrected) error; a bad frame has error > 10°. "
                      "A frame is kept if the lowest visibility of the joint's three landmarks is at least the cutoff. "
                      f"Source: results/rq1/cutoffs.csv ({SOURCES['rq1']}).")


# ---------- 2. RQ2 ----------

def rq2_tables():
    r = read("rq2/all_results.csv")
    comparison = pd.DataFrame({
        "Model": r.model, "Features": r.features, "Setup": r.setup,
        "AUROC (95% CI)": [ci(a, b, c) for a, b, c in zip(r.auroc, r.auroc_low, r.auroc_high)],
        "AURC, ° (95% CI)": [ci(a, b, c, digits=2) for a, b, c in zip(r.aurc, r.aurc_low, r.aurc_high)],
        "Bad-frame recall at 80% kept (95% CI)": [ci(a, b, c) for a, b, c in zip(r.recall, r.recall_low, r.recall_high)],
        "Train time, 10 folds (s)": r.train_seconds.round(0).astype(int),
        "Inference (µs per frame-joint)": r.microseconds_per_frame.round(2),
    })
    names = [save_table(comparison, "rq2_detector_comparison", "RQ2: bad-frame detectors (leave one subject out)",
                        "Each model is trained on nine subjects and scores the tenth; bad frame = main error > 10°. "
                        "Main comparison at the app's setup (10 FPS, no presence); the last row is the best model at "
                        "30 FPS with presence. 95% intervals: 1,000 bootstrap draws of whole subjects; overlapping "
                        f"intervals mean no clear difference. Source: results/rq2/all_results.csv ({SOURCES['rq2']}).")]

    e = read("rq2/equal_loss.csv")
    loss = pd.DataFrame({
        "Method": e.method, "Frames discarded": e.discarded.map(pct),
        "Bad frames let through (95% CI)": [ci(a, b, c, "pct") for a, b, c in zip(e.let_through, e.let_through_low, e.let_through_high)],
        "vs visibility alone": e.vs_visibility,
    })
    names.append(save_table(loss, "rq2_equal_data_loss", "RQ2: bad frames let through at equal data loss",
                            f"Every method discards the same {discarded()} of frames (the share visibility < 0.7 removes); "
                            "lower is better. 95% intervals: whole-subject bootstrap. "
                            f"Source: results/rq2/equal_loss.csv ({SOURCES['rq2']})."))

    a = read("rq2/ablation.csv")
    ablation = pd.DataFrame({
        "Method": a.method,
        "AUROC (95% CI)": [ci(x, y, z) for x, y, z in zip(a.auroc, a.auroc_low, a.auroc_high)],
        "Bad frames let through at 20% discarded (95% CI)": [ci(x, y, z, "pct") for x, y, z in zip(a.let_through, a.let_through_low, a.let_through_high)],
    })
    names.append(save_table(ablation, "rq2_joint_ablation", "RQ2: joint-identity ablation",
                            "Does the detector only learn which joints are often wrong? The joint prior uses only the "
                            "training subjects' bad-frame rate per joint, camera and exercise. Same folds and intervals. "
                            f"Source: results/rq2/ablation.csv ({SOURCES['ablation']})."))

    w = read("rq2/within_joint.csv")
    vis = w[w.method == "visibility alone"].set_index("joint")
    lr = w[w.method != "visibility alone"].set_index("joint")
    within = pd.DataFrame({
        "Joint": vis.index, "Rows": vis.rows.map(lambda v: f"{v:,}"), "Bad": vis.bad_share.map(pct),
        "Visibility alone AUROC (95% CI)": [ci(*vis.loc[j, ["auroc", "auroc_low", "auroc_high"]]) for j in vis.index],
        "Deployable logistic regression AUROC (95% CI)": [ci(*lr.loc[j, ["auroc", "auroc_low", "auroc_high"]]) for j in vis.index],
    })
    names.append(save_table(within, "rq2_within_joint_auroc", "RQ2: AUROC within each joint",
                            "Each joint scored on its own, so knowing the joint cannot help. The mean row uses the same "
                            f"subject draws for every joint. Source: results/rq2/within_joint.csv ({SOURCES['ablation']})."))
    return names


# ---------- 3. Lying and push-ups ----------

def comparison_table(frame, groups, labels, digits_for):
    rows = []
    for _, r in frame.iterrows():
        kind = "pct" if digits_for(r.measure) else "num"
        g1, g2 = groups
        rows.append({
            **labels(r),
            "Measure": r.measure,
            g1.title(): ci(r[g1], r[f"{g1}_ci_low"], r[f"{g1}_ci_high"], kind),
            g2.title(): ci(r[g2], r[f"{g2}_ci_low"], r[f"{g2}_ci_high"], kind),
            "Difference (95% CI)": ci(r.difference, r.difference_ci_low, r.difference_ci_high, kind),
            "Reading": reading(r.difference_ci_low, r.difference_ci_high, f"higher when {g1}", f"lower when {g1}"),
        })
    return pd.DataFrame(rows)


def lying_tables():
    is_rate = lambda m: "rate" in m or "share" in m  # noqa: E731
    coco = read("rq4/coco.csv")
    coco_table = comparison_table(
        coco, ("lying", "upright"),
        lambda r: {"Bad joint": f"error > {r.cutoff}°", "Set": r.set,
                   "People (lying / upright)": f"{r.lying_people} / {r.upright_people}"}, is_rate)
    a = save_table(coco_table, "rq4_coco_lying_vs_upright", "RQ4: lying vs upright on COCO (proxy test)",
                   "COCO val2017 photos, not rehab exercise: human-clicked keypoints, one still frame per person. "
                   "Upright partners are size-matched, 3 per lying person. Error > 15° repeats the test because the "
                   "labels are hand-clicked. 95% intervals: 1,000 draws of whole images. "
                   f"Source: results/rq4/coco.csv ({SOURCES['coco']}).")
    h = read("rq4/rehab_horizontal.csv")
    h_table = comparison_table(
        h, ("horizontal", "upright"),
        lambda r: {"View": r.view, "Joint-frames (horizontal / upright)": f"{r.horizontal_frames:,} / {r.upright_frames:,}"},
        is_rate)
    h_table = h_table.rename(columns={"Horizontal": "Push-ups (horizontal)", "Upright": "Upright exercises"})
    b = save_table(h_table, "rq4_pushups_vs_upright", "RQ4: push-ups (horizontal) vs upright exercises, REHAB24-6",
                   "Phase 4 leave-one-subject-out predictions, 10 FPS, no presence. Upright = the other five exercises. "
                   "Bad frame = main error > 10°. 95% intervals: whole-subject bootstrap, shared by both groups. "
                   f"Source: results/rq4/rehab_horizontal.csv ({SOURCES['horizontal']}).")
    return [a, b]


# ---------- 4. Phase 6 feedback ----------

def feedback_table(path, name, title, note, baseline=True, equal="equal"):
    f = read(path)
    rows = []
    for _, r in f.iterrows():
        row = {
            "Setting": "Unclear when < 50% trusted" if r.setting == "main" else f"Equal abstention ({equal})",
            "Frames used": r.row,
            "Unclear (abstained)": ci(r.abstention, r.abstention_low, r.abstention_high, "pct"),
            "False alarm": ci(r.false_alarm, r.false_alarm_low, r.false_alarm_high, "pct"),
            "Missed error": ci(r.missed_error, r.missed_error_low, r.missed_error_high, "pct"),
            "Balanced accuracy": ci(r.balanced_accuracy, r.balanced_accuracy_low, r.balanced_accuracy_high, "pct"),
        }
        if baseline:
            if r.row == "MediaPipe, all frames":
                row["vs MediaPipe, all frames"] = "baseline"
            else:
                row["vs MediaPipe, all frames"] = (
                    f"{100 * r.vs_mediapipe:+.1f} points ({100 * r.vs_mediapipe_low:+.1f} to {100 * r.vs_mediapipe_high:+.1f}): "
                    + reading(r.vs_mediapipe_low, r.vs_mediapipe_high, "better", "worse"))
        rows.append(row)
    return save_table(pd.DataFrame(rows), name, title, note)


def phase6_tables():
    equal = pct(read("rq3/rf_feedback.csv").query("setting == 'equal abstention' and row == 'visibility >= 0.7'").abstention.iloc[0], 0)
    common = ("Rep views from Segmentation.csv (counts in results/rq3/feedback.md), strict leave one subject out, 10 FPS. False alarm: a "
              "correct rep judged incorrect; missed error: an incorrect rep judged correct (shares of answered reps). "
              "Balanced accuracy = 1 - (false alarm + missed error) / 2. 95% intervals: whole-subject bootstrap. ")
    rf = feedback_table("rq3/rf_feedback.csv", "rq3_rf_feedback", "RQ3: correct/incorrect feedback with a random forest",
                        common + "Random forest per exercise on 7 summary statistics of each of the 8 joint angles. "
                        f"Source: results/rq3/rf_feedback.csv ({SOURCES['rf']}).", equal=equal)
    dtw = feedback_table("rq3/feedback.csv", "rq3_dtw_feedback_negative",
                         "RQ3: correct/incorrect feedback with DTW (negative result)",
                         common + "DTW against correct reference reps from the training subjects. Even on motion-capture "
                         "angles DTW is at chance, so this scorer cannot show whether filtering helps. "
                         f"Source: results/rq3/feedback.csv ({SOURCES['dtw']}).", baseline=False, equal=equal)
    return [rf, dtw]


# ---------- 5. ROM error and trust signal ----------

def rom_and_trust_tables():
    r = read("rq3/rom.csv")
    rows = []
    for _, x in r.iterrows():
        base = x.row == "MediaPipe, all frames"
        rows.append({
            "Frames used": x.row, "Rep-joints": f"{x.rep_joints:,}", "Not measurable": pct(x.not_measurable),
            "Mean ROM error": ci(x.mean_error, x.mean_error_low, x.mean_error_high, "deg"),
            "vs all frames": "baseline" if base else
            f"{x.mean_error_vs_all:+.1f}° ({x.mean_error_vs_all_low:+.1f} to {x.mean_error_vs_all_high:+.1f}): "
            + reading(x.mean_error_vs_all_low, x.mean_error_vs_all_high),
            "ROM error > 10°": ci(x.over_10, x.over_10_low, x.over_10_high, "pct"),
            "Signed error (MediaPipe - mocap)": ci(x.signed_error, x.signed_error_low, x.signed_error_high, "deg"),
        })
    a = save_table(pd.DataFrame(rows), "rq3_rom_error", "Range-of-motion error per rep (REHAB24-6)",
                   "ROM = largest minus smallest joint angle in a rep; error = |MediaPipe ROM - mocap ROM| per rep view "
                   f"and joint, on the {r.rep_joints.iloc[0]:,} rep-joints every row can measure. Detector row: equal data loss ({discarded()} of "
                   f"frames). 95% intervals: whole-subject bootstrap. Source: results/rq3/rom.csv ({SOURCES['rom']}).")

    threshold = json.loads((ROOT / "models" / "detector.json").read_text())["threshold"]
    t = read("rq3/trust_signal.csv")
    trust = pd.DataFrame({
        "Exercise": t.exercise.map(lambda e: "all" if e == "all" else EXERCISES[int(e)]),
        "Camera": t.camera, "Rep-joints": t.rep_joints.map(lambda v: f"{v:,}"), "Bad (ROM error > 10°)": t.bad_share.map(pct),
        "Trusted ratio AUROC": [ci(*v) for v in t[["trusted_ratio_auroc", "trusted_ratio_auroc_low", "trusted_ratio_auroc_high"]].to_numpy()],
        "Mean visibility AUROC": [ci(*v) for v in t[["mean_visibility_auroc", "mean_visibility_auroc_low", "mean_visibility_auroc_high"]].to_numpy()],
        "Difference": [f"{d:+.3f} ({lo:+.3f} to {hi:+.3f})" for d, lo, hi in t[["difference", "difference_low", "difference_high"]].to_numpy()],
        "Reading": [reading(lo, hi, "trusted ratio better", "mean visibility better") for lo, hi in t[["difference_low", "difference_high"]].to_numpy()],
    })
    b = save_table(trust, "rq3_trust_signal", "Does the rep-level trust signal predict ROM error?",
                   f"All frames kept. Trusted ratio = share of a rep-joint's frames with detector score below {threshold:.3f} (the "
                   "app's rule), scored by each subject's own fold refit. AUROC of (1 - signal) for spotting rep-joints "
                   f"with ROM error > 10°. Source: results/rq3/trust_signal.csv ({SOURCES['trust']}).")

    q = read("rq3/trust_signal_quartiles.csv")
    quart = pd.DataFrame({
        "Signal": q.signal, "Quartile": q.quartile, "Rep-joints": q.rep_joints.map(lambda v: f"{v:,}"),
        "Share of all": q.share_of_all.map(pct), "Signal range": [f"{a:.3f} to {b:.3f}" for a, b in zip(q.signal_min, q.signal_max)],
        "Mean ROM error": [ci(*v, "deg") for v in q[["mean_error", "mean_error_low", "mean_error_high"]].to_numpy()],
        "ROM error > 10°": [ci(*v, "pct") for v in q[["over_10", "over_10_low", "over_10_high"]].to_numpy()],
    })
    top = q.set_index(["signal", "quartile"]).loc[("trusted ratio", "highest quartile")].share_of_all
    c = save_table(quart, "rq3_trust_signal_quartiles", "ROM error by quartile of each trust signal",
                   "All rep-joints. Quartiles by value: ties at the edge stay in, so the highest trusted-ratio quartile "
                   f"(all frames trusted) holds {pct(top)} of rep-joints. Source: results/rq3/trust_signal_quartiles.csv ({SOURCES['trust']}).")
    return [a, b, c]


# ---------- 6. Architecture ----------

def architecture():
    """The app as built: video stays in the browser, only keypoints and trust flags leave."""
    teal, ink, muted, line = "#0f766e", "#1f2933", "#52606d", "#9aa5b1"
    figure, axis = plt.subplots(figsize=(12, 6.2))
    axis.set_xlim(0, 120)
    axis.set_ylim(0, 62)
    axis.axis("off")

    def box(x, y, w, h, title, lines=(), edge=line, face="#ffffff", bold=True):
        axis.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                      linewidth=1.4, edgecolor=edge, facecolor=face))
        axis.text(x + w / 2, y + h - 2.0, title, ha="center", va="top", fontsize=10,
                  fontweight="bold" if bold else "normal", color=ink)
        for i, text in enumerate(lines):
            axis.text(x + w / 2, y + h - 5.6 - 2.7 * i, text, ha="center", va="top", fontsize=8.2, color=muted)

    def arrow(start, end, label="", offset=(0, 1.6), color=ink):
        axis.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=14, linewidth=1.5, color=color))
        if label:
            mx, my = (start[0] + end[0]) / 2 + offset[0], (start[1] + end[1]) / 2 + offset[1]
            axis.text(mx, my, label, ha="center", va="bottom", fontsize=8.4, color=ink)

    # Patient's device.
    axis.add_patch(FancyBboxPatch((1, 6), 56, 52, boxstyle="round,pad=0.4,rounding_size=2", linewidth=2,
                                  edgecolor=teal, facecolor="#f0faf8"))
    axis.text(3, 56, "Patient's device: web browser (Next.js app)", fontsize=11.5, fontweight="bold", color=teal, va="top")
    box(4, 40, 22, 11, "Webcam", ["video frames, 10 per second"])
    box(32, 40, 22, 11, "MediaPipe Pose", ["Landmarker, full model", "33 landmarks + visibility"])
    box(4, 20.5, 22, 15, "Rep counter", ["knee or shoulder angle", "cuts the stream into reps", "minimum range set", "by the clinician"])
    box(32, 20.5, 22, 15, "Trust detector", ["logistic regression,", "18 features, per frame", "and joint; Trusted if", "≥ 50% of frames pass"])
    box(4, 9, 50, 7.5, "Live view: skeleton, rep count, ROM, Trusted / Unclear hint", bold=False)
    arrow((26, 45.5), (32, 45.5))
    arrow((36, 40), (20, 35.4), "keypoints", offset=(-4.5, -0.6))
    arrow((26, 28), (32, 28), "rep", offset=(0, 0.4))
    arrow((15, 20.1), (15, 16.9))
    arrow((43, 20.1), (43, 16.9))
    axis.text(29, 3.2, "Video never leaves the device", ha="center", fontsize=10, fontweight="bold", color=teal)

    # Backend and database.
    box(70, 31, 22, 20, "Backend: FastAPI", ["checks the sign-in token", "and the user's role", "validates keypoints", "and trust values", "no video endpoint"])
    box(97, 31, 21, 20, "Supabase", ["Postgres with row-level", "security on every table", "Auth: email + password", "stores keypoints, ROM", "and trust per rep"])
    arrow((57.6, 41), (69.6, 41))
    axis.text(63.6, 43, "keypoints, ROM,\ntrust flags\n(JSON, HTTPS)", ha="center", va="bottom", fontsize=8.2, color=ink)
    arrow((92, 41), (97, 41))

    # Clinician.
    box(70, 8, 48, 14, "Clinician's browser", ["patient list, assign and edit exercises", "ROM chart from Trusted reps only",
                                                "\"Data trust: n of m reps\" per session"])
    arrow((81, 30.4), (81, 22.6), "reads via the API", offset=(8, -1.5))
    figure.tight_layout()
    return save_figure(figure, "architecture")


# ---------- 7. Summary ----------

def summary(files):
    key = read("rq1/key.csv").set_index(["population", "error", "camera"])
    k = key.loc[("all", "main", "both")]
    cut = read("rq1/cutoffs.csv")
    cut = cut[(cut.population == "all") & (cut.error == "main") & (cut.camera == "both")].set_index("cutoff")
    r2 = read("rq2/all_results.csv")
    lr = r2[(r2.model == "logistic regression") & (r2.features == "per-frame")].iloc[0]
    main = r2[r2.setup == "10 FPS, no presence"]
    best = main.loc[main.auroc.idxmax()]
    e = read("rq2/equal_loss.csv").set_index("method")
    ab = read("rq2/ablation.csv").set_index("method")
    wj = read("rq2/within_joint.csv")
    wj = wj[wj.joint == "mean over joints"].set_index("method")
    coco = read("rq4/coco.csv")
    coco = coco[(coco.cutoff == 10) & (coco.set.str.startswith("all verified"))].set_index("measure")
    hz = read("rq4/rehab_horizontal.csv")
    hz = hz[hz.view == "all views"].set_index("measure")
    rf = read("rq3/rf_feedback.csv")
    rf = rf[rf.setting == "main"].set_index("row")
    dtw = read("rq3/feedback.csv")
    dtw = dtw[dtw.setting == "main"].set_index("row")
    rom = read("rq3/rom.csv").set_index("row")
    ts = read("rq3/trust_signal.csv")
    ts = ts[ts.exercise == "all"].iloc[0]
    tq = read("rq3/trust_signal_quartiles.csv").set_index(["signal", "quartile"])

    def c3(row, col):
        return ci(row[col], row[f"{col}_low"], row[f"{col}_high"])

    def cp(row, col, suffix=("_low", "_high")):
        return ci(row[col], row[col + suffix[0]], row[col + suffix[1]], "pct")

    def diff(row, kind="pct"):
        return ci(row.difference, row.difference_ci_low, row.difference_ci_high, kind)

    def grp(row, name, kind="pct"):
        return ci(row[name], row[f"{name}_ci_low"], row[f"{name}_ci_high"], kind)

    vis_auroc = ab.loc["visibility alone"]
    lines = [
        "# TrustPose: headline results",
        "",
        "Made by `python -m analysis.paper` from results already in `research/results/`. Each number names the "
        "file and the script that computed it. 95% intervals are from 1,000 bootstrap draws of whole subjects "
        "(COCO: whole images). Bad frame = joint-angle error > 10° (main, bias-corrected) unless stated.",
        "",
        f"## RQ1: is MediaPipe visibility honest? (REHAB24-6, {int(k.frames):,} joint-frames)",
        f"- AUROC of (1 - visibility) for bad frames: **{c3(k, 'auroc')}**; Spearman with error {k.spearman:.3f}. "
        f"(`rq1/key.csv`, {SOURCES['rq1']})",
        f"- Risk-coverage area: visibility {k.aurc_visibility:.2f}°, random {k.aurc_random:.2f}°, oracle {k.aurc_best:.2f}°. "
        f"(`rq1/key.csv`, {SOURCES['rq1']})",
        f"- Cutoff 0.7 keeps {pct(cut.loc[0.7].kept)} of frames and lets **{pct(cut.loc[0.7].bad_kept)}** of bad frames through; "
        f"cutoff 0.9 keeps {pct(cut.loc[0.9].kept)} and lets {pct(cut.loc[0.9].bad_kept)} through. "
        f"(`rq1/cutoffs.csv`, {SOURCES['rq1']})",
        "",
        "## RQ2: a better detector? (leave one subject out, 10 FPS, no presence)",
        f"- Deployable logistic regression AUROC **{c3(lr, 'auroc')}** vs visibility alone {c3(vis_auroc, 'auroc')}. "
        f"(`rq2/all_results.csv`, {SOURCES['rq2']})",
        f"- Highest AUROC: {best.model}, {best.features}, {c3(best, 'auroc')}; intervals overlap the logistic regression "
        f"(no clear difference). (`rq2/all_results.csv`, {SOURCES['rq2']})",
        f"- At equal data loss ({discarded()} discarded), bad frames let through: visibility "
        f"**{ci(*e.loc['visibility alone', ['let_through', 'let_through_low', 'let_through_high']], 'pct')}**, logistic regression "
        f"**{ci(*e.loc['logistic regression, per-frame', ['let_through', 'let_through_low', 'let_through_high']], 'pct')}**. "
        f"(`rq2/equal_loss.csv`, {SOURCES['rq2']})",
        f"- Joint identity alone (joint prior) reaches AUROC {c3(ab.loc['joint prior only (joint, camera, exercise)'], 'auroc')}; "
        f"within each joint, mean AUROC is {c3(wj.loc['visibility alone'], 'auroc')} for visibility and "
        f"{c3(wj.loc['deployable logistic regression (18 features)'], 'auroc')} for the logistic regression. "
        f"(`rq2/ablation.csv`, `rq2/within_joint.csv`, {SOURCES['ablation']})",
        "",
        "## RQ4: lying and horizontal bodies",
        f"- COCO, bad-joint rate: lying {grp(coco.loc['bad-joint rate (error > 10°)'], 'lying')} vs upright "
        f"{grp(coco.loc['bad-joint rate (error > 10°)'], 'upright')}, difference {diff(coco.loc['bad-joint rate (error > 10°)'])}. "
        f"(`rq4/coco.csv`, {SOURCES['coco']})",
        f"- COCO, visibility AUROC: lying {grp(coco.loc['AUROC, visibility alone'], 'lying', 'num')} vs upright "
        f"{grp(coco.loc['AUROC, visibility alone'], 'upright', 'num')}: "
        f"{reading(coco.loc['AUROC, visibility alone'].difference_ci_low, coco.loc['AUROC, visibility alone'].difference_ci_high)}. "
        f"No pose found: {pct(coco.loc['no pose found (share of people)'].lying)} lying vs "
        f"{pct(coco.loc['no pose found (share of people)'].upright)} upright. (`rq4/coco.csv`, {SOURCES['coco']})",
        f"- REHAB24-6 push-ups vs upright exercises, bad-frame rate {grp(hz.loc['bad-frame rate (error > 10°)'], 'horizontal')} vs "
        f"{grp(hz.loc['bad-frame rate (error > 10°)'], 'upright')}; visibility AUROC "
        f"{grp(hz.loc['AUROC, visibility alone'], 'horizontal', 'num')} vs {grp(hz.loc['AUROC, visibility alone'], 'upright', 'num')}. "
        f"(`rq4/rehab_horizontal.csv`, {SOURCES['horizontal']})",
        "",
        "## RQ3: does filtering help? (Phase 6, REHAB24-6 rep views)",
        f"- Random forest balanced accuracy: mocap angles {cp(rf.loc['mocap angles'], 'balanced_accuracy')}, MediaPipe all frames "
        f"{cp(rf.loc['MediaPipe, all frames'], 'balanced_accuracy')}, visibility ≥ 0.7 {cp(rf.loc['visibility >= 0.7'], 'balanced_accuracy')} "
        f"(worse), detector at equal data loss {cp(rf.loc['detector, equal data loss'], 'balanced_accuracy')} (no clear difference). "
        f"(`rq3/rf_feedback.csv`, {SOURCES['rf']})",
        f"- DTW scorer is at chance even on mocap angles: balanced accuracy {cp(dtw.loc['mocap angles'], 'balanced_accuracy')} "
        f"(negative result). (`rq3/feedback.csv`, {SOURCES['dtw']})",
        f"- Mean ROM error per rep-joint: all frames {ci(*rom.loc['MediaPipe, all frames', ['mean_error', 'mean_error_low', 'mean_error_high']], 'deg')}, "
        f"visibility ≥ 0.7 {ci(*rom.loc['visibility >= 0.7', ['mean_error', 'mean_error_low', 'mean_error_high']], 'deg')}, "
        f"detector {ci(*rom.loc['detector, equal data loss', ['mean_error', 'mean_error_low', 'mean_error_high']], 'deg')} (higher). "
        f"(`rq3/rom.csv`, {SOURCES['rom']})",
        f"- Trust signal for ROM error > 10°: trusted-ratio AUROC **{ci(ts.trusted_ratio_auroc, ts.trusted_ratio_auroc_low, ts.trusted_ratio_auroc_high)}** "
        f"vs mean visibility {ci(ts.mean_visibility_auroc, ts.mean_visibility_auroc_low, ts.mean_visibility_auroc_high)}. "
        f"Mean ROM error {tq.loc[('trusted ratio', 'lowest quartile')].mean_error:.1f}° in the lowest trusted-ratio quartile vs "
        f"{tq.loc[('trusted ratio', 'highest quartile')].mean_error:.1f}° in the highest. "
        f"(`rq3/trust_signal.csv`, `rq3/trust_signal_quartiles.csv`, {SOURCES['trust']})",
        "",
        "## Files in this folder",
        *[f"- `{name}`" for name in files],
        "",
    ]
    (OUT / "results_summary.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    made = []
    made += [rq1_risk_coverage() + ".png/.svg", "rq1_risk_coverage_curve.csv", rq1_cutoffs() + ".md/.csv"]
    made += [n + ".md/.csv" for n in rq2_tables()]
    made += [n + ".md/.csv" for n in lying_tables()]
    made += [n + ".md/.csv" for n in phase6_tables()]
    made += [n + ".md/.csv" for n in rom_and_trust_tables()]
    made.append(architecture() + ".png/.svg")
    summary(made)
    print("\n".join(made + ["results_summary.md"]))


if __name__ == "__main__":
    main()
