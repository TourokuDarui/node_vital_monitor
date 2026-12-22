#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Taisei Yamazaki
# SPDX-License-Identifier: Apache-2.0

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class DummyHeavyNode(Node):
    def __init__(self):
        super().__init__('dummy_heavy_node')
        self.pub = self.create_publisher(String, 'heartbeat', 10)

        # 0.1秒周期のタイマーで非ブロッキング制御（Ctrl+Cで即終了できるようにする）
        self.timer = self.create_timer(0.1, self.timer_callback)

        now = self.get_clock().now()
        self.start_time = now
        self.last_pub_time = now
        self.seq = 0
        self.phase = ''

        self.get_logger().info('DummyHeavyNode started. Simulating normal -> slow -> frozen...')

    def timer_callback(self):
        now = self.get_clock().now()
        total_elapsed = (now - self.start_time).nanoseconds / 1e9
        since_last_pub = (now - self.last_pub_time).nanoseconds / 1e9

        if total_elapsed < 3.0:
            interval = 0.2
            current_phase = 'NORMAL (5.0 Hz)'
        elif total_elapsed < 7.5:
            interval = 1.5
            current_phase = 'HEAVY LOAD (0.67 Hz)'
        else:
            if self.phase != 'FROZEN':
                self.phase = 'FROZEN'
                self.get_logger().warn('Phase changed -> FROZEN (heartbeat stopped)')
            return

        if current_phase != self.phase:
            self.phase = current_phase
            self.get_logger().info(f'Phase changed -> {self.phase}')

        if since_last_pub >= interval:
            msg = String()
            msg.data = f'beat #{self.seq}'
            self.pub.publish(msg)
            self.seq += 1
            self.last_pub_time = now


def main(args=None):
    rclpy.init(args=args)
    node = DummyHeavyNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
