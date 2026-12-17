"""stop_sign_node: publishes whether a red square stop sign is in view."""

import cv2
from cv_bridge import CvBridge, CvBridgeError
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from serit_tespit.ros_params import declare_dataclass
from serit_tespit.vision import find_stop_sign, StopSignParams
from std_msgs.msg import Bool


class StopSignDetector(Node):
    """Camera image -> /vision/stop_detected (Bool), published for every frame."""

    def __init__(self):
        super().__init__('stop_sign_node')
        self.params = declare_dataclass(self, StopSignParams)
        self.show_window = self.declare_parameter('show_window', False).value
        self.bridge = CvBridge()
        self.stop_pub = self.create_publisher(Bool, '/vision/stop_detected', 10)
        self.debug_pub = self.create_publisher(Image, '~/debug_image', 1)
        self.create_subscription(
            Image, '/camera/image_raw', self.on_image, qos_profile_sensor_data)
        self.was_detected = False
        self.get_logger().info('stop_sign_node ready')

    def on_image(self, msg: Image) -> None:
        try:
            bgr = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        except CvBridgeError as err:
            self.get_logger().warn(f'cannot convert image: {err}', throttle_duration_sec=5.0)
            return

        box = find_stop_sign(bgr, self.params)
        self.stop_pub.publish(Bool(data=box is not None))
        if (box is not None) != self.was_detected:
            self.was_detected = box is not None
            self.get_logger().info('stop sign in view' if box else 'stop sign gone')

        if self.show_window or self.debug_pub.get_subscription_count() > 0:
            debug = bgr.copy()
            if box:
                x, y, w, h = box
                cv2.rectangle(debug, (x, y), (x + w, y + h), (0, 255, 0), 2)
            if self.debug_pub.get_subscription_count() > 0:
                out = self.bridge.cv2_to_imgmsg(debug, 'bgr8')
                out.header = msg.header
                self.debug_pub.publish(out)
            if self.show_window:
                cv2.imshow('stop sign', cv2.resize(debug, (320, 240)))
                cv2.waitKey(1)


def main(args=None):
    rclpy.init(args=args)
    node = StopSignDetector()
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
