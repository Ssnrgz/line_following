#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, Bool
from geometry_msgs.msg import Twist

class LaneFollowController(Node):
    def __init__(self):
        super().__init__('lane_follow_controller')
        
        self.error_sub = self.create_subscription(Float32, '/vision/lane_error', self.error_callback, 10)
        self.stop_sub = self.create_subscription(Bool, '/vision/stop_detected', self.stop_callback, 10)
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        
        self.lane_error = 0.0
        self.stop_active = False

        self.speed = 0.12        # İlerleme hızı (m/s)
        self.Kp = 1.8            # Dönüş katsayısı 
        self.dead_zone = 0.05    # %5'lik hatayı görmezden gel (Titremeyi kesme)

        self.timer = self.create_timer(0.05, self.control_loop) # 20Hz

    def error_callback(self, msg):
        self.lane_error = msg.data

    def stop_callback(self, msg):
        self.stop_active = msg.data

    def control_loop(self):
        twist = Twist()

        if self.stop_active:
            # Dur işareti: Kesin duruş
            twist.linear.x = 0.0
            twist.angular.z = 0.0
        else:

            if abs(self.lane_error) < self.dead_zone:
                twist.linear.x = self.speed
                twist.angular.z = 0.0
            else:
                twist.linear.x = self.speed
                # Oransal Dönüş
                twist.angular.z = self.lane_error * self.Kp
                
                # Dönüş hızı limiti
                if twist.angular.z > 1.0: twist.angular.z = 1.0
                if twist.angular.z < -1.0: twist.angular.z = -1.0

        self.cmd_vel_pub.publish(twist)

def main(args=None):
    rclpy.init(args=args)
    node = LaneFollowController()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()