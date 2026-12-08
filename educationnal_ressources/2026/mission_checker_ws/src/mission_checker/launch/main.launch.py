from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory
import os
from launch_ros.actions import Node


def generate_launch_description():

    #navigation_absolute = Node(package='bluerov_simu_multi_mode', executable='navigation_absolute_node', name='navigation_absolute',output='screen',  parameters=[{'namespace': NAMESPACE}])

    return LaunchDescription([
        #navigation_relative,

    ])