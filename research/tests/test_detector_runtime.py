import numpy as np
import pandas as pd
import pytest

from detector_runtime import bad_frame_probability
from export_detector import export, use_windows
from features import feature_names


def fake_table(rows=400):
    rng = np.random.default_rng(0)
    names = feature_names(windows=True, presence=False)
    table = pd.DataFrame(rng.gamma(2, 1, (rows, len(names))), columns=names)
    table["visibility"] = rng.random(rows)
    table["error"] = 30 * (1 - table.visibility) * rng.random(rows) + 2 * table.jitter
    table["subject"] = rng.integers(1, 4, rows)
    return table, names


def test_plain_python_matches_sklearn():
    from analysis.detector import make_model

    table, _ = fake_table()
    model_json = export(table, windows=False)
    names = model_json["features"]
    model = make_model("logistic regression", names)
    model.fit(table[names].to_numpy(np.float32), (table.error > 10).to_numpy())
    expected = model.predict_proba(table[names].to_numpy(np.float32))[:, 1]
    found = [bad_frame_probability(model_json, row) for row in table[names].to_dict("records")]
    np.testing.assert_allclose(found, expected, rtol=1e-6, atol=1e-9)


def test_threshold_flags_a_fifth_of_training_frames():
    table, _ = fake_table()
    model_json = export(table, windows=False)
    names = model_json["features"]
    scores = np.array([bad_frame_probability(model_json, r) for r in table[names].to_dict("records")])
    assert (scores >= model_json["threshold"]).mean() == pytest.approx(0.2, abs=0.01)
    assert model_json["fps"] == 10 and "presence" not in names


def test_window_features_only_when_clearly_better():
    def results(windowed_low):
        return pd.DataFrame([
            {"model": "logistic regression", "setup": "10 FPS, no presence", "features": "per-frame",
             "auroc": 0.80, "auroc_low": 0.78, "auroc_high": 0.82},
            {"model": "logistic regression", "setup": "10 FPS, no presence", "features": "with windows",
             "auroc": 0.84, "auroc_low": windowed_low, "auroc_high": 0.86},
        ])
    assert use_windows(results(0.83))
    assert not use_windows(results(0.81))
