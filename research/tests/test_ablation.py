import numpy as np
import pandas as pd

from analysis.ablation import joint_prior


def test_joint_prior_uses_only_other_subjects():
    table = pd.DataFrame({
        "subject": [1, 1, 2, 2, 3, 3],
        "joint": ["left_knee", "left_hip"] * 3,
        "camera": ["c17"] * 6,
        "exercise": [6] * 6,
        "error": [50.0, 0.0, 50.0, 0.0, 0.0, 0.0],
    })
    scores = joint_prior(table)
    # Subject 1's knee: subjects 2 and 3 have one bad knee frame of two.
    assert scores[0] == 0.5
    # Subject 3's knee: subjects 1 and 2 both bad.
    assert scores[4] == 1.0
    assert scores[1] == scores[3] == scores[5] == 0.0


def test_joint_prior_falls_back_to_the_joint_alone():
    table = pd.DataFrame({
        "subject": [1, 2, 2],
        "joint": ["left_knee"] * 3,
        "camera": ["c17", "c18", "c18"],
        "exercise": [6, 5, 5],
        "error": [0.0, 50.0, 0.0],
    })
    # No other subject has c17 exercise 6, so subject 1 gets the knee's rate.
    assert joint_prior(table)[0] == 0.5
