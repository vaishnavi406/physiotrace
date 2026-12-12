import numpy as np
import pandas as pd
import pytest

from analysis.rq2_report import equal_loss


def test_equal_loss_reproduces_the_visibility_cutoff_and_compares():
    rng = np.random.default_rng(0)
    rows = 4000
    visibility = rng.random(rows)
    error = rng.gamma(2, 3, rows) + 15 * (rng.random(rows) < 0.3)
    merged = pd.DataFrame({
        "visibility": visibility, "error": error, "subject": rng.integers(1, 11, rows),
        "visibility alone": 1 - visibility,
        "perfect": error,  # knows the true error
    })
    result = equal_loss(merged, ["visibility alone", "perfect"]).set_index("method")
    bad = error > 10
    kept = visibility >= 0.7
    assert result.loc["visibility alone", "let_through"] == pytest.approx((bad & kept).sum() / bad.sum())
    assert result.loc["visibility alone", "discarded"] == pytest.approx(1 - kept.mean())
    assert result.loc["perfect", "let_through"] < result.loc["visibility alone", "let_through"]
    assert result.loc["perfect", "vs_visibility"] == "lets through fewer"
    for _, row in result.iterrows():
        assert row.let_through_low <= row.let_through <= row.let_through_high
