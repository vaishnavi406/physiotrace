import json
from pathlib import Path

import numpy as np
import pytest

from dtw import batch_dtw, dtw_distance, pick_reference, resample

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "dtw_original.json").read_text())


@pytest.mark.parametrize("pair", FIXTURE["pairs"])
def test_port_matches_original_distance(pair):
    assert dtw_distance(pair["a"], pair["b"]) == pytest.approx(pair["distance"], abs=1e-9)


def test_port_matches_original_resample_and_reference():
    saved = FIXTURE["resample"]
    assert np.allclose(resample(saved["times"], saved["angles"]), saved["out"])
    saved = FIXTURE["pick_reference"]
    assert pick_reference(saved["curves"]) == saved["index"]


def test_batch_matches_one_by_one():
    rng = np.random.default_rng(0)
    a, b = rng.normal(size=(6, 12)), rng.normal(size=(6, 9))
    assert np.allclose(batch_dtw(a, b), [dtw_distance(x, y) for x, y in zip(a, b)])


def test_unit_weights_match_unweighted_and_weights_shift_the_mean():
    a, b = [50.0] * 10, [60.0] * 10
    assert batch_dtw([a], [b], [[1.0] * 10])[0] == pytest.approx(10)
    # Zero weight on the points that differ leaves only the matching points.
    a2 = [60.0] * 5 + [0.0] * 5
    weights = [1.0] * 5 + [0.0] * 5
    assert batch_dtw([a2], [[60.0] * 10], [weights])[0] == pytest.approx(0)
