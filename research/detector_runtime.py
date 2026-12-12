"""Score frames with the exported detector. Plain Python: no numpy, no sklearn.

This is the code the app's backend will copy in Phase 7.

    model = load("models/detector.json")
    probability = bad_frame_probability(model, {"visibility": 0.93, ...})
    flagged = probability >= model["threshold"]
"""

import json
import math


def load(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def bad_frame_probability(model, features):
    """Chance this frame-joint is bad, from a dict of feature values."""
    total = model["intercept"]
    for name, mean, scale, weight in zip(
        model["features"], model["mean"], model["scale"], model["coefficients"]
    ):
        value = float(features[name])
        if name in model["log_features"]:
            value = math.log1p(max(value, 0.0))
        total += weight * (value - mean) / scale
    if total >= 0:
        return 1.0 / (1.0 + math.exp(-total))
    exp = math.exp(total)
    return exp / (1.0 + exp)
