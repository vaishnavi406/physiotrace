"""Settings for the rep trust rule, shared by the research scripts.

The app (Phase 7) uses the same rule and the same default.

A joint-frame is trusted when the detector's score is below the threshold
saved in models/detector.json (0.267). A rep is Unclear when fewer than
UNCLEAR_BELOW of its joint-frames are trusted.
"""

import json

from dataset import ROOT

DETECTOR_PATH = ROOT / "models" / "detector.json"
UNCLEAR_BELOW = 0.5  # default share of trusted joint-frames below which a rep is Unclear


def detector_threshold():
    """The trusted / not trusted cutoff on the detector score, from detector.json."""
    return float(json.loads(DETECTOR_PATH.read_text())["threshold"])
