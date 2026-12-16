#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Bool
from cv_bridge import CvBridge
import cv2
import numpy as np
from rclpy.qos import qos_profile_sensor_data

class StopSignDetector(Node):
    def __init__(self):
        super().__init__('stop_sign_node')
        self.subscription = self.create_subscription(
            Image, '/camera/image_raw', self.image_callback, qos_profile_sensor_data)
        self.publisher_ = self.create_publisher(Bool, '/vision/stop_detected', 10)
        self.bridge = CvBridge()
        
        # Algılama alanı 
        self.min_area = 2500 

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            self.get_logger().error(f"Görüntü dönüşüm hatası: {e}")
            return

        # HSV Renk Uzayı
        hsv = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)
        
        # Kırmızı Maskeleme
        lower1 = np.array([0, 100, 100]); upper1 = np.array([10, 255, 255])
        lower2 = np.array([160, 100, 100]); upper2 = np.array([180, 255, 255])
        mask = cv2.add(cv2.inRange(hsv, lower1, upper1), cv2.inRange(hsv, lower2, upper2))
        
        # Gürültü temizleme
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3,3),np.uint8))
        
        contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        
        detected = False
        debug_img = cv_image.copy()

        for c in contours:
            if cv2.contourArea(c) > self.min_area:
                x, y, w, h = cv2.boundingRect(c)
                ratio = float(w)/h
                
                # Kare kontrolü 
                # 0.75 ile 1.25 arası oran kabul edilir
                if 0.75 < ratio < 1.25:
                    detected = True
                    cv2.rectangle(debug_img, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    cv2.putText(debug_img, "DUR", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                    break 

        msg = Bool()
        msg.data = detected
        self.publisher_.publish(msg)
        
        #Peencere boyutlandırma
        small_view = cv2.resize(debug_img, (320, 240))
        cv2.imshow("Stop Sign (Mini)", small_view)
        cv2.waitKey(1)

def main(args=None):
    rclpy.init(args=args)
    node = StopSignDetector()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()