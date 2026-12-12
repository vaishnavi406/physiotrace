import pytest

from coco.select import body_angle, crop_box, group, leg_angle, overlaps


def person(shoulders, hips, v=2, knees=None, ankles=None):
    points = [0] * 51
    spots = list(zip((5, 6, 11, 12), shoulders + hips))
    spots += list(zip((13, 14), knees or [])) + list(zip((15, 16), ankles or []))
    for index, (x, y) in spots:
        points[3 * index: 3 * index + 3] = [x, y, v]
    return {"keypoints": points}


def test_standing_person_is_upright():
    angle, upside_down = body_angle(person([(90, 100), (110, 100)], [(95, 200), (105, 200)]))
    assert angle == pytest.approx(90) and not upside_down
    assert group(angle, 90) == "upright"


def test_lying_and_in_between():
    angle, _ = body_angle(person([(300, 100), (300, 120)], [(100, 140), (100, 160)]))
    assert angle == pytest.approx(11.31, abs=0.01)
    assert group(angle, 10) == "lying"
    assert group(30, 45) == "lying" and group(60, 60) == "upright"
    assert group(45, 45) == "dropped"


def test_bent_over_is_not_lying():
    # Torso flat, legs straight down: bending over, not lying.
    assert group(5, 85) == "dropped"
    assert group(5, 46) == "dropped"
    assert group(80, 20) == "dropped"
    assert group(10, None) == "dropped"


def test_leg_angle_uses_ankles_then_knees():
    body = person([(0, 0), (0, 10)], [(100, 0), (100, 10)], ankles=[(300, 5), (300, 5)],
                  knees=[(105, 100), (105, 100)])
    assert leg_angle(body) == pytest.approx(0)
    no_ankles = person([(0, 0), (0, 10)], [(100, 0), (100, 10)], knees=[(100, 105), (100, 105)])
    assert leg_angle(no_ankles) == pytest.approx(90)
    assert leg_angle(person([(0, 0), (0, 10)], [(100, 0), (100, 10)])) is None


def test_upside_down_is_marked_and_unlabelled_points_give_none():
    _, upside_down = body_angle(person([(100, 300), (120, 300)], [(100, 100), (120, 100)]))
    assert upside_down
    assert body_angle(person([(0, 0), (0, 0)], [(0, 0), (0, 0)], v=0)) is None


def test_crop_box_and_overlap():
    assert crop_box((100, 100, 50, 100), 1000, 1000) == (90, 80, 160, 220)
    assert crop_box((0, 0, 50, 100), 120, 110) == (0, 0, 60, 110)
    assert overlaps((90, 80, 160, 220), (150, 210, 30, 30))
    assert not overlaps((90, 80, 160, 220), (160, 0, 30, 30))
