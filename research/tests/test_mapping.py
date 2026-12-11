from mapping import JOINTS, POINTS, landmark_ids, triplet_points, truth_ids


def test_eight_joints_with_the_planned_triplets():
    assert JOINTS == [
        "left_elbow", "left_shoulder", "left_hip", "left_knee",
        "right_elbow", "right_shoulder", "right_hip", "right_knee",
    ]
    assert triplet_points("right_shoulder") == ["right_hip", "right_shoulder", "right_elbow"]
    assert triplet_points("left_knee") == ["left_hip", "left_knee", "left_ankle"]


def test_landmark_and_joint_numbers():
    assert landmark_ids("left_elbow") == [11, 13, 15]
    assert truth_ids("left_elbow") == [7, 8, 9]
    assert landmark_ids("right_knee") == [24, 26, 28]
    assert truth_ids("right_knee") == [21, 22, 23]


def test_every_point_is_used_once_on_each_side():
    mediapipe = [m for m, _ in POINTS.values()]
    truth = [t for _, t in POINTS.values()]
    assert len(set(mediapipe)) == len(set(truth)) == 12
    # MediaPipe's even numbers are the right side.
    assert all((m % 2 == 0) == name.startswith("right") for name, (m, _) in POINTS.items())
    # REHAB24-6 numbers its left limbs below its right ones.
    assert all((t < 12 if name in ("left_shoulder", "left_elbow", "left_wrist") else True)
               for name, (_, t) in POINTS.items())
