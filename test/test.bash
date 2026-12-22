#!/bin/bash -xv
# SPDX-FileCopyrightText: 2026 Taisei Yamazaki
# SPDX-License-Identifier: Apache-2.0

set -e
export PYTHONUNBUFFERED=1

cleanup() {
    if [ -n "$ECHO_PID" ]; then
        kill "$ECHO_PID" 2>/dev/null || true
    fi
    if [ -n "$LAUNCH_PID" ]; then
        kill -INT "$LAUNCH_PID" 2>/dev/null || true
        wait "$LAUNCH_PID" 2>/dev/null || true
    fi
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
    cat /tmp/launch.log || true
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
wait_for_log "\[ALIVE\]" 6

# 3. SLOW状態の検証
wait_for_log "\[SLOW\]" 8

# 4. FROZEN状態の検証
wait_for_log "\[FROZEN\]" 10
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
