"""Detector tests on synthetic images (no ROS, no camera)."""

import numpy as np
import pytest

from serit_tespit.vision import find_lane, find_stop_sign, LaneParams, StopSignParams

W, H = 640, 480


def road(line_x=None, line_width=40):
    """Return a dark road image, optionally with a vertical white line centred at line_x."""
    img = np.full((H, W, 3), 40, np.uint8)
    if line_x is not None:
        x0 = max(0, line_x - line_width // 2)
        img[:, x0:line_x + line_width // 2] = 255
    return img


def test_centred_line_gives_zero_error():
    lane = find_lane(road(W // 2))
    assert lane is not None
    assert lane.error == pytest.approx(0.0, abs=0.01)


def test_line_on_the_left_is_positive_and_right_is_negative():
    assert find_lane(road(W // 4)).error == pytest.approx(0.5, abs=0.02)
    assert find_lane(road(3 * W // 4)).error == pytest.approx(-0.5, abs=0.02)


def test_no_line_is_none_not_zero():
    # The original node published 0.0 here, which the controller read as "centred".
    assert find_lane(road()) is None


def test_small_bright_noise_is_ignored():
    img = road()
    img[int(H * 0.75):int(H * 0.75) + 5, 100:105] = 255
    assert find_lane(img) is None


def test_only_the_roi_is_considered():
    img = road()
    img[:int(H * 0.5), W // 2 - 20:W // 2 + 20] = 255  # line only in the top half
    assert find_lane(img) is None


def test_centroid_is_reported_in_full_image_coordinates():
    lane = find_lane(road(W // 2))
    assert int(H * 0.65) <= lane.centroid[1] <= int(H * 0.90)


def test_invalid_input_and_params():
    assert find_lane(np.zeros((0, 0, 3), np.uint8)) is None
    with pytest.raises(ValueError):
        find_lane(road(W // 2), LaneParams(roi_top=0.9, roi_bottom=0.5))


def red(img, x, y, w, h):
    img[y:y + h, x:x + w] = (0, 0, 220)  # BGR red
    return img


def test_red_square_is_a_stop_sign():
    box = find_stop_sign(red(road(), 300, 100, 80, 80))
    assert box is not None
    x, y, w, h = box
    assert (x, y) == pytest.approx((300, 100), abs=2)


def test_wide_or_small_red_shapes_are_not_stop_signs():
    assert find_stop_sign(red(road(), 100, 100, 300, 60)) is None   # too wide
    assert find_stop_sign(red(road(), 100, 100, 30, 30)) is None    # too small
    assert find_stop_sign(road(W // 2)) is None                     # white line only


def test_square_found_even_when_a_bigger_red_band_is_present():
    img = red(road(), 0, 400, 640, 70)   # large non-square red band
    img = red(img, 300, 100, 80, 80)
    assert find_stop_sign(img, StopSignParams()) is not None
