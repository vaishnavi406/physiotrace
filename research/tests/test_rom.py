import numpy as np
import pytest

from analysis.rom import rep_rom, subject_bootstrap
from mapping import JOINTS


def test_rep_rom_uses_kept_frames_and_needs_three():
    unit = np.array([0, 0, 0, 0, 1, 1, 1])
    joint = np.zeros(7, int)
    values = np.array([10, 90, 50, 200, 5, 6, 7], float)
    keep = np.array([1, 1, 1, 0, 1, 1, 0], bool)  # drops the 200 spike; unit 1 keeps only 2
    rom = rep_rom(unit, joint, values, keep, units=2)
    assert rom.shape == (2, len(JOINTS))
    assert rom[0, 0] == 80
    assert np.isnan(rom[1, 0]) and np.isnan(rom[0, 1])


def test_subject_bootstrap_mean_and_interval():
    values = np.array([1.0, 1.0, 3.0, 3.0])
    subject = np.array([1, 1, 2, 2])
    mean, low, high, draws = subject_bootstrap(values, subject, repeats=200)
    assert mean == 2.0
    assert low == pytest.approx(1.0) and high == pytest.approx(3.0)
    assert len(draws) == 200
