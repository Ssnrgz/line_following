import time

import pytest
import rclpy
from serit_tespit.serit_takip_kontrol import LaneFollowController
from std_msgs.msg import Bool, Float32


@pytest.fixture
def controller():
    rclpy.init()
    node = LaneFollowController()
    node.sent = []
    node.cmd_vel_pub.publish = node.sent.append
    yield node
    node.destroy_node()
    rclpy.shutdown()


def drive(node):
    node.control_loop()
    return node.sent[-1].linear.x, node.sent[-1].angular.z


def test_stopped_before_first_lane(controller):
    assert drive(controller) == (0.0, 0.0)


def test_follows_lane_then_stops_when_lost(controller):
    controller.error_callback(Float32(data=0.2))
    speed, turn = drive(controller)
    assert speed > 0.0 and turn > 0.0
    time.sleep(controller.lane_timeout + 0.1)
    assert drive(controller) == (0.0, 0.0)


def test_stop_sign_wins(controller):
    controller.error_callback(Float32(data=0.0))
    controller.stop_callback(Bool(data=True))
    assert drive(controller) == (0.0, 0.0)
