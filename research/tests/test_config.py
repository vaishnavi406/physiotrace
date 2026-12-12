from config import UNCLEAR_BELOW, detector_threshold


def test_rep_rule_defaults():
    assert UNCLEAR_BELOW == 0.5
    assert abs(detector_threshold() - 0.267) < 0.001
