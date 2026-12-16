#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Float32
from cv_bridge import CvBridge
import cv2
import numpy as np
from rclpy.qos import qos_profile_sensor_data

class LaneDetector(Node):
    def __init__(self):
        super().__init__('lane_node')
        self.subscription = self.create_subscription(
            Image, '/camera/image_raw', self.image_callback, qos_profile_sensor_data)
        self.publisher_ = self.create_publisher(Float32, '/vision/lane_error', 10)
        self.bridge = CvBridge()
        self.get_logger().info('Hassas Lane Node Başlatıldı.')

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            self.get_logger().error(f"Görüntü dönüşüm hatası: {e}")
            return

        h, w, _ = cv_image.shape
        
        #ROI
        start_h = int(h * 0.65)
        end_h = int(h * 0.90)
        roi = cv_image[start_h:end_h, 0:w]
        
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        # Beyaz şerit hassasiyeti (Eşik 160-255)
        _, mask = cv2.threshold(gray, 170, 255, cv2.THRESH_BINARY)
        
        contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        
        err_msg = Float32()
        lane_visible = False
        center_x = w / 2
        
        if len(contours) > 0:
            c = max(contours, key=cv2.contourArea)
            # Küçük gürültüleri yok say (Hassasiyet)
            if cv2.contourArea(c) > 300:
                M = cv2.moments(c)
                if M['m00'] > 0:
                    cx = int(M['m10'] / M['m00'])
                    cy = int(M['m01'] / M['m00'])
                    
                    # --- NORMALIZE HATA (-1 ile 1 arası) ---
                    # Tam Merkez: 0.0, Tam Sol: 1.0, Tam Sağ: -1.0
                    err_msg.data = float((center_x - cx) / (w / 2))
                    lane_visible = True
                    
                    # Görselleştirme
                    debug_img = roi.copy()
                    cv2.drawContours(debug_img, [c], -1, (0, 255, 0), 2)
                    cv2.circle(debug_img, (cx, cy), 4, (0, 0, 255), -1)
                    
                    # --- PENCERE KÜÇÜLTME ---
                    small_view = cv2.resize(debug_img, (0,0), fx=0.5, fy=0.5)
                    cv2.imshow("Lane (Mini)", small_view)
                    cv2.waitKey(1)

        # Şerit yokken 0.0 yayınlamak "tam ortadayım" demek olur. Yayın yapma;
        # kontrolcü zaman aşımına uğrayıp robotu durdurur.
        if lane_visible:
            self.publisher_.publish(err_msg)

def main(args=None):
    rclpy.init(args=args)
    node = LaneDetector()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()