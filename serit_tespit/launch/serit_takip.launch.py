"""Start the lane detector, stop-sign detector and controller with config/serit_takip.yaml."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    config = os.path.join(
        get_package_share_directory('serit_tespit'), 'config', 'serit_takip.yaml')
    use_sim_time = LaunchConfiguration('use_sim_time')
    common = {'use_sim_time': use_sim_time}

    def node(executable, name):
        return Node(package='serit_tespit', executable=executable, name=name,
                    parameters=[config, common], output='screen')

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        node('tespit', 'lane_node'),
        node('tespit_dur', 'stop_sign_node'),
        node('serit_takip_kontrol', 'lane_follow_controller'),
    ])
