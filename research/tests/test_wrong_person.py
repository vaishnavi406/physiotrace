import numpy as np
import pytest

from dataset import Recording
from wrong_person import (
    body_size,
    choose_examples,
    cutoff_interval,
    hip_distance,
    is_wrong_person,
    pick_cutoff,
    pick_cutoffs,
)


def example(hip_shift):
    """A 300 by 400 px skeleton (diagonal 500), with MediaPipe's hips moved."""
    frames = len(hip_shift)
    joints = np.zeros((frames, 26, 2))
    joints[:] = (150, 200)
    joints[:, 0], joints[:, 1] = (0, 0), (300, 400)
    landmarks = np.zeros((frames, 33, 5))
    landmarks[:, [23, 24], :2] = (150, 200)
    landmarks[:, [23, 24], 0] += np.array(hip_shift)[:, None]
    return landmarks, joints, np.ones(frames, bool)


def test_distance_is_a_share_of_the_skeleton_diagonal():
    np.testing.assert_allclose(hip_distance(*example([0, 50, -100])), [0, 0.1, 0.2])


def test_size_is_the_median_over_rep_frames_only():
    _, joints, inside = example([0, 0, 0, 0])
    joints[3, 1] = (3000, 4000)
    inside[3] = False
    assert body_size(joints, inside) == 500


def test_a_missing_pose_gives_nan_and_is_not_flagged():
    distance = hip_distance(*example([0, np.nan]))
    assert is_wrong_person(distance, 0.1).tolist() == [False, False]


def test_cutoff_is_rounded_up_and_ignores_missing_poses():
    assert pick_cutoff(np.array([0.101] * 50 + [np.nan])) == pytest.approx(0.11)


def test_only_frames_beyond_the_cutoff_are_flagged():
    assert is_wrong_person(np.array([0.1, 0.11, 0.12]), 0.11).tolist() == [False, False, True]


def test_examples_cover_different_videos_before_repeating_one():
    entries = [
        {"recording": Recording(v, 1, "c17"), "wrong": np.array([False, True, True])}
        for v in ("PM_1", "PM_2")
    ]
    chosen = choose_examples(entries, count=3)
    assert {e["recording"].video_id for e, _ in chosen[:2]} == {"PM_1", "PM_2"}
    assert len(chosen) == 3
    assert all(offset in (1, 2) for _, offset in chosen)


def clean(camera, exercise, value, frames, rep=1):
    return {
        "recording": Recording("PM_1", exercise, camera),
        "rep": rep,
        "distance": np.full(frames, value),
    }


def test_high_push_ups_give_big_groups_their_own_cutoff():
    entries = [clean("c17", 1, 0.045, 5000), clean("c17", 2, 0.045, 4999)]
    cutoffs = pick_cutoffs(entries + [clean("c18", 3, 0.095, 6000)])
    assert cutoffs["global"] == pytest.approx(0.10)
    groups = cutoffs["groups"]
    assert groups["c17 Ex1"]["cutoff"] == pytest.approx(0.05)
    assert groups["c17 Ex2"]["source"] == "global"  # one frame short
    assert groups["c17 Ex2"]["cutoff"] == pytest.approx(0.10)
    assert groups["c18 Ex6"]["cutoff"] == pytest.approx(0.10)  # no clean frames


def test_ordinary_push_ups_keep_one_cutoff_for_everyone():
    cutoffs = pick_cutoffs([clean("c17", 1, 0.085, 6000), clean("c18", 3, 0.095, 6000)])
    assert {group["cutoff"] for group in cutoffs["groups"].values()} == {0.10}


def test_frames_with_no_pose_do_not_count_as_clean():
    entries = [clean("c17", 1, 0.045, 6000), clean("c18", 3, 0.095, 6000)]
    entries[0]["distance"][:1500] = np.nan
    assert pick_cutoffs(entries)["groups"]["c17 Ex1"]["source"] == "global"


def test_interval_shows_that_one_bad_rep_set_the_cutoff():
    """Resampling reps sometimes leaves the bad one out. Frames never would."""
    entries = [clean("c17", 1, 0.045, 100, rep) for rep in range(10)]
    entries.append(clean("c17", 1, 0.295, 100, rep=10))
    assert cutoff_interval(entries, repeats=300) == pytest.approx([0.05, 0.30])


def test_interval_is_narrow_when_reps_agree_and_repeats_exactly():
    entries = [clean("c17", 1, 0.045, 100, rep) for rep in range(10)]
    entries[0]["distance"][:50] = np.nan
    assert cutoff_interval(entries, repeats=50) == pytest.approx([0.05, 0.05])
    assert cutoff_interval(entries, repeats=50) == cutoff_interval(entries, repeats=50)


def test_both_views_of_a_rep_are_drawn_together():
    entries = [clean("c17", 1, 0.045, 100), clean("c18", 1, 0.295, 100)]
    assert cutoff_interval(entries, repeats=50) == pytest.approx([0.30, 0.30])
