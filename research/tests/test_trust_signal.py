import numpy as np

from analysis.trust_signal import quartile_masks, rep_joint_mean
from mapping import JOINTS


def test_rep_joint_mean():
    unit = np.array([0, 0, 1, 1, 1])
    joint = np.array([0, 0, 0, 0, 2])
    values = np.array([1.0, 0.0, 1.0, 1.0, 0.5])
    means = rep_joint_mean(unit, joint, values, units=2)
    assert means.shape == (2, len(JOINTS))
    assert means[0, 0] == 0.5 and means[1, 0] == 1.0 and means[1, 2] == 0.5
    assert np.isnan(means[0, 1])


def test_quartile_masks_keep_ties():
    values = np.array([0.2, 0.5, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    lowest, highest = quartile_masks(values)
    assert lowest.sum() == 2
    assert highest.sum() == 6  # every 1.0 ties at the 75th percentile
