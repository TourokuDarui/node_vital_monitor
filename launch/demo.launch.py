# SPDX-FileCopyrightText: 2026 Taisei Yamazaki
# SPDX-License-Identifier: Apache-2.0

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    vital_monitor_node = Node(
        package='node_vital_monitor',
        executable='vital_monitor',
        name='node_vital_monitor',
        parameters=[{
            'slow_sec': 1.0,
            'freeze_sec': 3.0,
        }],
        output='screen',
        emulate_tty=True,
    )

    dummy_heavy_node = Node(
        package='node_vital_monitor',
        executable='dummy_heavy_node',
        name='dummy_heavy_node',
        output='screen',
        emulate_tty=True,
    )

    return LaunchDescription([
        vital_monitor_node,
        dummy_heavy_node,
    ])
