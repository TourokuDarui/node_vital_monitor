#!/bin/bash -xv
# SPDX-FileCopyrightText: 2026 Taisei Yamazaki
# SPDX-License-Identifier: Apache-2.0

set -e
export PYTHONUNBUFFERED=1

# test.bash自身の場所（<ws>/src/node_vital_monitor/test）からワークスペースのルートを特定
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS_DIR="$(cd "$SCRIPT_DIR/../../.." && pwd)"

# ROS 2本体とビルド済みワークスペースの環境変数を確実に読み込む
source /opt/ros/jazzy/setup.bash
if [ -f "$WS_DIR/install/setup.bash" ]; then
    source "$WS_DIR/install/setup.bash"
else
    echo "ERROR: $WS_DIR/install/setup.bash not found!"
    exit 1
fi

cleanup() {
    if [ -n "$ECHO_PID" ]; then
        kill -9 "$ECHO_PID" 2>/dev/null || true
    fi
    if [ -n "$LAUNCH_PID" ]; then
        kill -INT "$LAUNCH_PID" 2>/dev/null || true
        sleep 1
        kill -9 "$LAUNCH_PID" 2>/dev/null || true
    fi
    pkill -9 -f "lib/node_vital_monitor/" 2>/dev/null || true
    rm -f /tmp/vital_status.log /tmp/launch.log
}
trap cleanup EXIT

wait_for_log() {
    local pattern="$1"
    local timeout_sec="$2"
    local max_tries=$((timeout_sec * 5))
    for ((i=1; i<=max_tries; i++)); do
        if grep -q "$pattern" /tmp/vital_status.log 2>/dev/null; then
            return 0
        fi
        sleep 0.2
    done
    echo "TIMEOUT: '$pattern' did not appear within ${timeout_sec}s"
    echo "--- launch log ---"
    cat /tmp/launch.log || true
    echo "--- vital_status log ---"
    cat /tmp/vital_status.log || true
    return 1
}

# 1. デモ用Launchファイルをバックグラウンド起動
ros2 launch node_vital_monitor demo.launch.py > /tmp/launch.log 2>&1 &
LAUNCH_PID=$!

# 監視トピックの記録を開始
touch /tmp/vital_status.log
ros2 topic echo /vital_status std_msgs/msg/String > /tmp/vital_status.log 2>&1 &
ECHO_PID=$!

# 2. ALIVE状態の検証
wait_for_log "\[ALIVE\]" 15

# 3. SLOW状態の検証
wait_for_log "\[SLOW\]" 15

# 4. FROZEN状態の検証
wait_for_log "\[FROZEN\]" 15
grep -q "FreezeCount: 1" /tmp/vital_status.log

# /is_frozen トピックが true を配信しているか確認
FROZEN_FLAG=$(ros2 topic echo --once /is_frozen std_msgs/msg/Bool)
echo "$FROZEN_FLAG" | grep -q "data: true"

# 5. Service (/reset_vital) による統計リセットの検証
SRV_RES=$(ros2 service call /reset_vital std_srvs/srv/Trigger)
echo "$SRV_RES" | grep -q "success=True"

# リセット直後の /vital_status を1回受信して、カウントと状態が戻っているか確認
AFTER_RESET=$(ros2 topic echo --once /vital_status std_msgs/msg/String)
echo "$AFTER_RESET" | grep -q "FreezeCount: 0"
echo "$AFTER_RESET" | grep -q "\[WAITING\]"

echo "ALL TESTS PASSED!"
