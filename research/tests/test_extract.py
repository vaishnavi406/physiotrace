from types import SimpleNamespace

import numpy as np

from cropping import CROP_RULE
from dataset import Recording, rep_frames
from extract import is_done, landmarks_to_array, save


def test_landmark_row_holds_pixels_visibility_and_presence():
    point = SimpleNamespace(x=0.5, y=0.5, z=-0.1, visibility=0.9, presence=0.8)
    row = landmarks_to_array([point], (100, 200, 300, 600))[0]
    np.testing.assert_allclose(row, [200, 400, -20, 0.9, 0.8], rtol=1e-6)


def test_save_leaves_only_the_finished_file(tmp_path):
    path = tmp_path / "a" / "PM_000-c17.npz"
    save(path, landmarks=np.ones(3))
    assert [p.name for p in path.parent.iterdir()] == ["PM_000-c17.npz"]
    np.testing.assert_array_equal(np.load(path)["landmarks"], np.ones(3))


def test_file_names_match_the_dataset():
    front = Recording("PM_000", 1, "c17")
    side = Recording("PM_117a", 5, "c18")
    assert front.video_path.name == "PM_000-Camera17-30fps.mp4"
    assert side.video_path.name == "PM_117a-Camera18-30fps-transposed.mp4"
    assert side.joints_path.name == "PM_117a-c18-30fps.npy"


def test_rep_frames_include_both_ends_of_each_rep():
    reps = [{"first_frame": "2", "last_frame": "3"}, {"first_frame": "6", "last_frame": "6"}]
    assert np.flatnonzero(rep_frames(reps, 8)).tolist() == [2, 3, 6]


def test_keypoints_from_an_older_crop_are_done_again(tmp_path):
    path = tmp_path / "video.npz"
    assert not is_done(path)
    save(path, landmarks=np.ones(3))
    assert not is_done(path)
    save(path, landmarks=np.ones(3), crop_rule=CROP_RULE)
    assert is_done(path)
