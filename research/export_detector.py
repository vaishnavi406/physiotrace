"""Train the deployable detector on all subjects and save it as JSON (Phase 4).

    python export_detector.py      # after analysis.detector

Logistic regression at 10 FPS without presence (decision 8). It uses the
window features only if the leave-one-subject-out results show they clearly
help it (AUROC intervals don't overlap); otherwise the simpler per-frame set.
The threshold flags 20% of the training frames, the same share the RQ2 recall
is measured at; the app can change it in config.
"""

import json

import numpy as np
import pandas as pd

from analysis.detector import BAD, COVERAGE, HEAVY, OUT_DIR, make_model
from dataset import ROOT
from features import WINDOW_SECONDS, feature_names, path_for

MODEL_PATH = ROOT / "models" / "detector.json"
VERSION = "trustpose-detector-1.0.0"


def use_windows(results):
    rows = results[(results.model == "logistic regression") & results.setup.str.startswith("10")]
    plain = rows[rows.features == "per-frame"].iloc[0]
    windowed = rows[rows.features == "with windows"].iloc[0]
    return bool(windowed.auroc_low > plain.auroc_high)


def export(table, windows):
    names = feature_names(windows, presence=False)
    values = table[names].to_numpy(np.float32)
    bad = (table.error > BAD).to_numpy()
    model = make_model("logistic regression", names)
    model.fit(values, bad)
    scaler, regression = model[1], model[2]
    probability = model.predict_proba(values)[:, 1]
    return {
        "version": VERSION,
        "model": "logistic regression",
        "fps": 10,
        "window_seconds": WINDOW_SECONDS,
        "bad_frame_degrees": BAD,
        "features": names,
        "log_features": [name for name in names if name in HEAVY],
        "mean": scaler.mean_.tolist(),
        "scale": scaler.scale_.tolist(),
        "coefficients": regression.coef_[0].tolist(),
        "intercept": float(regression.intercept_[0]),
        "threshold": float(np.quantile(probability, COVERAGE)),
        "trained_on": f"REHAB24-6, {table.subject.nunique()} subjects, {len(table):,} frame-joint rows",
    }


def main():
    results = pd.read_csv(OUT_DIR / "results.csv")
    detector = export(pd.read_parquet(path_for(10)), use_windows(results))
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    MODEL_PATH.write_text(json.dumps(detector, indent=2) + "\n", encoding="utf-8")
    print(f"{MODEL_PATH}: {len(detector['features'])} features, threshold {detector['threshold']:.3f}")


if __name__ == "__main__":
    main()
