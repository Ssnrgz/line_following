"""lane_node: publishes the normalised lane error (NaN when no line is visible)."""

import math

import cv2
from cv_bridge import CvBridge, CvBridgeError
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from serit_tespit.ros_params import declare_dataclass
from serit_tespit.vision import find_lane, LaneParams
from std_msgs.msg import Float32


class LaneDetector(Node):
    """Camera image -> /vision/lane_error (Float32, +left / -right, NaN = lost)."""

    def __init__(self):
        super().__init__('lane_node')
        self.params = declare_dataclass(self, LaneParams)
        self.show_window = self.declare_parameter('show_window', False).value
        self.bridge = CvBridge()
        self.error_pub = self.create_publisher(Float32, '/vision/lane_error', 10)
        self.debug_pub = self.create_publisher(Image, '~/debug_image', 1)
        self.create_subscription(
            Image, '/camera/image_raw', self.on_image, qos_profile_sensor_data)
        self.get_logger().info('lane_node ready')

    def on_image(self, msg: Image) -> None:
        try:
            bgr = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        except CvBridgeError as err:
            self.get_logger().warn(f'cannot convert image: {err}', throttle_duration_sec=5.0)
            return

        lane = find_lane(bgr, self.params)
        self.error_pub.publish(Float32(data=lane.error if lane else math.nan))
        if lane is None:
            self.get_logger().warn('line lost', throttle_duration_sec=2.0)

        # Debug drawing only when someone is looking: it costs a copy per frame.
        if self.show_window or self.debug_pub.get_subscription_count() > 0:
            debug = bgr.copy()
            if lane:
                cv2.drawContours(debug, [lane.contour], -1, (0, 255, 0), 2)
                cv2.circle(debug, lane.centroid, 4, (0, 0, 255), -1)
            if self.debug_pub.get_subscription_count() > 0:
                out = self.bridge.cv2_to_imgmsg(debug, 'bgr8')
                out.header = msg.header
                self.debug_pub.publish(out)
            if self.show_window:
                cv2.imshow('lane', cv2.resize(debug, (0, 0), fx=0.5, fy=0.5))
                cv2.waitKey(1)


def main(args=None):
    rclpy.init(args=args)
    node = LaneDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
