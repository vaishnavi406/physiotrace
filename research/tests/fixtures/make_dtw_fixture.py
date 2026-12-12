"""Make dtw_original.json with the ORIGINAL DTW code (d:/rehab1, commit f887a5c).

Run with the original project's environment, which has fastdtw installed:

    cd d:/rehab1 && .venv/Scripts/python.exe physiotrace/research/tests/fixtures/make_dtw_fixture.py

The research port (research/dtw.py) is tested against the saved values, so the
research venv does not need fastdtw.
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, ".")  # d:/rehab1, the original project
from rehab.scoring import dtw_distance, pick_reference, resample  # noqa: E402

rng = np.random.default_rng(7)
pairs = []
for n, m in [(5, 5), (8, 6), (20, 20), (30, 17), (100, 100)]:
    for integer in (True, False):  # integer curves have many ties, which test the tie order
        a = rng.integers(0, 6, n) if integer else rng.normal(90, 30, n)
        b = rng.integers(0, 6, m) if integer else rng.normal(90, 30, m)
        pairs.append({"a": [float(v) for v in a], "b": [float(v) for v in b],
                      "distance": dtw_distance(a, b)})
times = sorted(float(t) for t in rng.uniform(0, 3, 25))
angles = [float(v) for v in rng.normal(100, 20, 25)]
curves = [[float(v) for v in resample(times, np.asarray(angles) + shift, 100)] for shift in (0, 7, -3, 30)]
fixture = {
    "pairs": pairs,
    "resample": {"times": times, "angles": angles, "out": [float(v) for v in resample(times, angles, 100)]},
    "pick_reference": {"curves": curves, "index": pick_reference(curves)},
}
Path(__file__).with_name("dtw_original.json").write_text(json.dumps(fixture), encoding="utf-8")
print("saved", len(pairs), "pairs")
