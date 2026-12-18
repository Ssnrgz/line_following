#!/usr/bin/env python3
"""
Gazebo + TurtleBot3 + the serit_tespit nodes in one command.

The serit.world world from this package is loaded, the robot (model from
TURTLEBOT3_MODEL, default burger) is spawned at (x_pose, y_pose) and
the lane, stop-sign and controller nodes start on simulation time.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EnvironmentVariable, LaunchConfiguration

PKG = 'serit_tespit'


def _include(package, launch_file, **arguments):
    path = os.path.join(get_package_share_directory(package), 'launch', launch_file)
    return IncludeLaunchDescription(
        PythonLaunchDescriptionSource(path), launch_arguments=list(arguments.items()))


def generate_launch_description():
    world = LaunchConfiguration('world')
    gui = LaunchConfiguration('gui')
    x, y = LaunchConfiguration('x_pose'), LaunchConfiguration('y_pose')

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=os.path.join(get_package_share_directory(PKG), 'worlds', 'serit.world'),
            description='Gazebo world file'),
        DeclareLaunchArgument('gui', default_value='true', description='Open the Gazebo window'),
        DeclareLaunchArgument('x_pose', default_value='0.0'),
        DeclareLaunchArgument('y_pose', default_value='0.0'),
        # TurtleBot3 launch files read the model from the environment.
        SetEnvironmentVariable(
            'TURTLEBOT3_MODEL', EnvironmentVariable('TURTLEBOT3_MODEL', default_value='burger')),

        _include('gazebo_ros', 'gzserver.launch.py', world=world),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory('gazebo_ros'), 'launch', 'gzclient.launch.py')),
            condition=IfCondition(gui)),
        _include('turtlebot3_gazebo', 'robot_state_publisher.launch.py', use_sim_time='true'),
        _include('turtlebot3_gazebo', 'spawn_turtlebot3.launch.py', x_pose=x, y_pose=y),

        _include(PKG, 'serit_takip.launch.py', use_sim_time='true'),
    ])
