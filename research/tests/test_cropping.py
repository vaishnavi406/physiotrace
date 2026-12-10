import numpy as np
import pytest

from cropping import crop_box, to_full_frame


def test_box_covers_every_frame_and_adds_padding_to_each_side():
    joints = np.array([[[100, 200], [200, 300]], [[150, 250], [300, 600]]], float)
    # 200 wide and 400 tall, so 20% adds 40 and 80 to each side.
    assert crop_box(joints, 1000, 1000) == (60, 120, 340, 680)


def test_box_stays_inside_the_image():
    joints = np.array([[[-50, 10], [500, 490]]], float)
    assert crop_box(joints, 480, 500) == (0, 0, 480, 500)


def test_joints_outside_the_image_are_an_error():
    with pytest.raises(ValueError):
        crop_box(np.array([[[-500, 10], [-400, 20]]], float), 480, 500)


def test_crop_positions_become_full_frame_pixels():
    box = (60, 120, 340, 680)
    assert to_full_frame(0, 0, box) == (60, 120)
    assert to_full_frame(1, 1, box) == (340, 680)
    assert to_full_frame(0.5, 0.25, box) == (200, 260)
