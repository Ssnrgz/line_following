"""Control-law tests: the robot must stop whenever it is unsure."""

import math

import pytest

from serit_tespit.control import compute_command, ControllerParams

P = ControllerParams()


def cmd(error=0.0, lane_age=0.0, stop=False, stop_age=0.0):
    return compute_command(error, lane_age, stop, stop_age, P)


def test_centred_line_drives_straight():
    c = cmd(0.01)
    assert (c.linear, c.angular) == (P.speed, 0.0)


def test_proportional_turn_towards_the_line():
    assert cmd(0.2).angular == pytest.approx(P.kp * 0.2)
    assert cmd(-0.2).angular == pytest.approx(-P.kp * 0.2)


def test_angular_speed_is_saturated():
    assert cmd(1.0).angular == P.max_angular
    assert cmd(-1.0).angular == -P.max_angular


@pytest.mark.parametrize('error', [None, math.nan])
def test_lost_line_stops_instead_of_driving_straight(error):
    c = cmd(error)
    assert (c.linear, c.angular, c.reason) == (0.0, 0.0, 'line lost')


def test_stop_sign_stops():
    assert cmd(0.0, stop=True).linear == 0.0


@pytest.mark.parametrize('lane_age,stop_age,reason', [
    (None, 0.0, 'no lane data'),
    (1.0, 0.0, 'lane data stale'),
    (0.0, None, 'no stop-sign data'),
    (0.0, 1.0, 'stop-sign data stale'),
])
def test_missing_or_stale_inputs_stop(lane_age, stop_age, reason):
    c = cmd(0.0, lane_age=lane_age, stop_age=stop_age)
    assert (c.linear, c.angular, c.reason) == (0.0, 0.0, reason)
