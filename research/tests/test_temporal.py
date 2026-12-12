import numpy as np
import pandas as pd

from analysis.temporal import Gru, stratified_sample, window_index


def test_windows_stay_inside_one_rep_and_joint():
    table = pd.DataFrame({
        "video": ["PM_1"] * 5, "camera": ["c17"] * 5, "joint": ["left_knee"] * 5,
        "rep": [1, 1, 1, 2, 2], "frame": [0, 3, 6, 9, 12],
    })
    index = window_index(table)
    assert index.shape == (5, 15)
    assert set(index[0]) == {0, 1, 2}
    assert index[1, 7] == 1  # the middle of each window is the row itself
    assert set(index[3]) == {3, 4}
    assert index[4, 0] == 3 and index[4, -1] == 4


def test_stratified_sample_keeps_the_bad_share():
    rng = np.random.default_rng(0)
    bad = np.r_[np.ones(200, bool), np.zeros(800, bool)]
    picked = stratified_sample(np.arange(1000), bad, 100, rng)
    assert len(picked) == 100 and bad[picked].sum() == 20
    assert len(set(picked)) == 100


def test_the_gru_scores_a_batch_of_windows():
    import torch

    model = Gru(inputs=6)
    assert model(torch.zeros(4, 15, 6)).shape == (4,)
