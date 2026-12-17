"""lane_follow_controller: turns vision outputs into /cmd_vel, stopping when unsure."""

from typing import Optional

from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node
from rclpy.time import Time
from serit_tespit.control import compute_command, ControllerParams
from serit_tespit.ros_params import declare_dataclass
from std_msgs.msg import Bool, Float32


class LaneFollowController(Node):
    """20 Hz loop over the latest lane error and stop-sign state."""

    def __init__(self):
        super().__init__('lane_follow_controller')
        self.params = declare_dataclass(self, ControllerParams)
        rate = self.declare_parameter('rate_hz', 20.0).value

        self.lane_error: Optional[float] = None
        self.lane_stamp: Optional[Time] = None
        self.stop_detected = False
        self.stop_stamp: Optional[Time] = None
        self.last_reason = ''

        self.create_subscription(Float32, '/vision/lane_error', self.on_lane, 10)
        self.create_subscription(Bool, '/vision/stop_detected', self.on_stop, 10)
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.create_timer(1.0 / rate, self.control_loop)

    def on_lane(self, msg: Float32) -> None:
        self.lane_error = msg.data
        self.lane_stamp = self.get_clock().now()

    def on_stop(self, msg: Bool) -> None:
        self.stop_detected = msg.data
        self.stop_stamp = self.get_clock().now()

    def age(self, stamp: Optional[Time]) -> Optional[float]:
        if stamp is None:
            return None
        return (self.get_clock().now() - stamp).nanoseconds / 1e9

    def control_loop(self) -> None:
        cmd = compute_command(
            self.lane_error, self.age(self.lane_stamp),
            self.stop_detected, self.age(self.stop_stamp), self.params)
        if cmd.reason != self.last_reason:
            self.get_logger().info(f'state: {cmd.reason}')
            self.last_reason = cmd.reason
        twist = Twist()
        twist.linear.x = cmd.linear
        twist.angular.z = cmd.angular
        self.cmd_pub.publish(twist)

    def stop_robot(self) -> None:
        self.cmd_pub.publish(Twist())


def main(args=None):
    rclpy.init(args=args)
    node = LaneFollowController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.stop_robot()  # never leave the robot moving on exit
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
