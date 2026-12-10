import numpy as np

from check_alignment import best_shift, orientations


def test_orientations_move_a_point_as_named():
    turned = orientations(np.array([[[10.0, 20.0]]]), 100, 200)
    assert turned["as given"][0, 0].tolist() == [10, 20]
    assert turned["mirrored"][0, 0].tolist() == [90, 20]
    assert turned["rotated 180"][0, 0].tolist() == [90, 180]
    assert turned["transposed"][0, 0].tolist() == [20, 10]
    assert len(turned) == 8


def test_best_shift_finds_a_known_delay():
    truth = np.random.default_rng(0).normal(size=(200, 12, 2)).cumsum(axis=0)
    inside = np.zeros(200, bool)
    inside[30:170] = True
    # The joints happen 3 frames later than MediaPipe sees them.
    assert best_shift(np.roll(truth, -3, 0), truth, inside) == 3
    assert best_shift(truth, truth, inside) == 0
