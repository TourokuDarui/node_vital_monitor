#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Taisei Yamazaki
# SPDX-License-Identifier: Apache-2.0

import os
import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String
from std_srvs.srv import Trigger

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


class NodeVitalMonitor(Node):
    def __init__(self):
        super().__init__('node_vital_monitor')

        # 1. Parameterの宣言（しきい値設定）
        self.declare_parameter('slow_sec', 1.0)
        self.declare_parameter('freeze_sec', 3.0)

        # 2. Publisherの作成
        self.status_pub = self.create_publisher(String, 'vital_status', 10)
        self.frozen_pub = self.create_publisher(Bool, 'is_frozen', 10)

        # 3. Subscriberの作成（監視対象ノードのトピック）
        self.heartbeat_sub = self.create_subscription(
            String,
            'heartbeat',
            self.heartbeat_callback,
            10
        )

        # 4. Serviceの作成（統計情報のリセット用）
        self.reset_srv = self.create_service(
            Trigger,
            'reset_vital',
            self.reset_callback
        )

        # 5. Timerの作成（0.5秒ごとに生存確認と配信）
        self.timer = self.create_timer(0.5, self.timer_callback)

        # 状態管理用変数
        now = self.get_clock().now()
        self.start_time = now
        self.last_msg_time = None
        self.current_hz = 0.0
        self.max_delay = 0.0
        self.freeze_count = 0
        self.prev_state = 'WAITING'

        self.get_logger().info('NodeVitalMonitor started. Listening on /heartbeat ...')

    def heartbeat_callback(self, msg: String):
        now = self.get_clock().now()
        if self.last_msg_time is not None:
            dt = (now - self.last_msg_time).nanoseconds / 1e9
            if dt > 0.0:
                self.current_hz = 1.0 / dt
            if dt > self.max_delay:
                self.max_delay = dt
        self.last_msg_time = now

    def reset_callback(self, request, response):
        self.max_delay = 0.0
        self.freeze_count = 0
        self.current_hz = 0.0
        self.last_msg_time = None
        self.start_time = self.get_clock().now()
        self.prev_state = 'WAITING'

        response.success = True
        response.message = 'Vital statistics (max_delay, freeze_count) have been reset.'
        self.get_logger().info(response.message)
        return response

    def get_system_load(self) -> str:
        if HAS_PSUTIL:
            cpu = psutil.cpu_percent(interval=None)
            mem = psutil.virtual_memory().percent
            return f'CPU: {cpu:.1f}% | MEM: {mem:.1f}%'
        # psutil未インストール時のフォールバック（Linuxロードアベレージ）
        load1, _, _ = os.getloadavg()
        return f'LoadAvg(1m): {load1:.2f}'

    def timer_callback(self):
        now = self.get_clock().now()
        slow_sec = self.get_parameter('slow_sec').get_parameter_value().double_value
        freeze_sec = self.get_parameter('freeze_sec').get_parameter_value().double_value

        if self.last_msg_time is None:
            elapsed = (now - self.start_time).nanoseconds / 1e9
            if elapsed >= freeze_sec:
                state = 'FROZEN'
            else:
                state = 'WAITING'
        else:
            elapsed = (now - self.last_msg_time).nanoseconds / 1e9
            if elapsed > self.max_delay:
                self.max_delay = elapsed

            if elapsed >= freeze_sec:
                state = 'FROZEN'
            elif elapsed >= slow_sec:
                state = 'SLOW'
            else:
                state = 'ALIVE'

        # FROZEN状態へ遷移した瞬間だけカウントを増やす
        if state == 'FROZEN' and self.prev_state != 'FROZEN':
            self.freeze_count += 1
        self.prev_state = state

        # ステータス文字列の配信
        sys_info = self.get_system_load()
        status_msg = String()
        status_msg.data = (
            f'[{state}] Hz: {self.current_hz:.1f} | '
            f'Delay: {elapsed:.2f}s (Max: {self.max_delay:.2f}s) | '
            f'FreezeCount: {self.freeze_count} | {sys_info}'
        )
        self.status_pub.publish(status_msg)

        # フリーズ判定フラグの配信
        frozen_msg = Bool()
        frozen_msg.data = (state == 'FROZEN')
        self.frozen_pub.publish(frozen_msg)


def main(args=None):
    rclpy.init(args=args)
    node = NodeVitalMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
