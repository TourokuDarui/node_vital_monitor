# node_vital_monitor

![test](https://github.com/TourokuDarui/node_vital_monitor/actions/workflows/test.yml/badge.svg)

ROS 2 ノードの生存状態（ハートビート周期・遅延・フリーズ検知）とシステム負荷（CPU / メモリ使用率）をリアルタイムに監視するパッケージです。

## 概要・利用シーン

自律移動ロボットやセンサー処理パイプラインでは、ノードのプロセス自体は生きていても高負荷やデッドロックによりメッセージ配信が遅延・停止（サイレントフリーズ）することがあります。  
本パッケージは監視対象ノードの `/heartbeat` トピックを購読し、受信間隔に応じて状態を **`[WAITING]` → `[ALIVE]` → `[SLOW]` → `[FROZEN]`** の4段階で判定・配信します。

* **主な機能**
  * ハートビート受信周波数（Hz）・現在遅延時間・最大遅延時間・フリーズ発生回数の計測
  * `psutil` によるシステム全体の CPU / メモリ使用率の取得（未導入環境ではロードアベレージへ自動フォールバック）
  * `/is_frozen` トピックによる緊急停止・フェイルセーフ系ノードへのフリーズ通知
  * `/reset_vital` サービスによる最大遅延・フリーズ回数の統計リセット
  * 負荷上昇と処理停止を模擬するテスト用ダミーノード（`dummy_heavy_node`）および一括起動ランチファイル（`demo.launch.py`）の同梱

---

## ノードと通信仕様

### 1. `vital_monitor`（監視ノード）

#### Subscribed Topics
| トピック名 | 型 | 内容 |
| :--- | :--- | :--- |
| `/heartbeat` | `std_msgs/msg/String` | 監視対象ノードが定期配信するハートビート信号 |

#### Published Topics
| トピック名 | 型 | 内容 |
| :--- | :--- | :--- |
| `/vital_status` | `std_msgs/msg/String` | 判定状態・Hz・遅延・フリーズ回数・CPU/MEM負荷のサマリ文字列（2 Hz 配信） |
| `/is_frozen` | `std_msgs/msg/Bool` | `[FROZEN]` 状態判定時に `true`、それ以外は `false` を配信 |

#### Services
| サービス名 | 型 | 内容 |
| :--- | :--- | :--- |
| `/reset_vital` | `std_srvs/srv/Trigger` | 最大遅延時間・フリーズ回数・状態履歴を初期値（`WAITING`）へリセット |

#### Parameters
| パラメータ名 | 型 | デフォルト値 | 内容 |
| :--- | :--- | :--- | :--- |
| `slow_sec` | `double` | `1.0` | `[SLOW]`（遅延状態）と判定するしきい値 [秒] |
| `freeze_sec` | `double` | `3.0` | `[FROZEN]`（停止状態）と判定するしきい値 [秒] |

### 2. `dummy_heavy_node`（動作確認用負荷シミュレーションノード）
* `/heartbeat` を配信しながら、時間経過で「正常配信（約 5 Hz）」→「処理遅延（1.5 秒間隔）」→「完全停止（フリーズ）」へと段階的に遷移するテスト用ノードです。

---

## 動作環境

* **OS:** Ubuntu 24.04 LTS
* **ROS:** ROS 2 Jazzy Jalisco
* **依存パッケージ:** `rclpy`, `std_msgs`, `std_srvs`, `ros2launch`, `python3-psutil`

---

## インストールとビルド

```bash
$ sudo apt update
$ sudo apt install -y python3-psutil ros-jazzy-ros2launch
$ mkdir -p ~/ros2_ws/src
$ cd ~/ros2_ws/src
$ git clone [https://github.com/](https://github.com/)TourokuDarui/node_vital_monitor.git
$ cd ~/ros2_ws
$ source /opt/ros/jazzy/setup.bash
$ colcon build --packages-select node_vital_monitor
$ source install/setup.bash

```

---

## 実行方法

### デモの一括起動（監視ノード + ダミー負荷ノード）

```bash
$ ros2 launch node_vital_monitor demo.launch.py

```

### 監視結果の確認（別ターミナル）

```bash
$ ros2 topic echo /vital_status

```

**出力例：**

```text
data: '[ALIVE] Hz: 5.0 | Delay: 0.12s (Max: 0.21s) | FreezeCount: 0 | CPU: 4.2% | MEM: 18.5%'
---
data: '[SLOW] Hz: 0.7 | Delay: 1.50s (Max: 1.50s) | FreezeCount: 0 | CPU: 12.8% | MEM: 18.6%'
---
data: '[FROZEN] Hz: 0.7 | Delay: 3.50s (Max: 3.50s) | FreezeCount: 1 | CPU: 1.5% | MEM: 18.6%'

```

### 統計情報のリセット

```bash
$ ros2 service call /reset_vital std_srvs/srv/Trigger

```

### 単体起動する場合

```bash
$ ros2 run node_vital_monitor vital_monitor --ros-args -p slow_sec:=1.0 -p freeze_sec:=3.0

```

---

## テスト

結合テストスクリプトを実行すると、起動から `ALIVE` → `SLOW` → `FROZEN` への状態遷移および `/reset_vital` によるリセット動作を自動検証します。

```bash
$cd ~/ros2_ws$ ./src/node_vital_monitor/test/test.bash

```

---

## ライセンス

* This software package is licensed under the **Apache License 2.0** (see `LICENSE` for details).
* Copyright (c) 2026 Taisei Yamazaki

```

---
