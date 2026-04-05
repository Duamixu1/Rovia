# 端侧文档

## 1. 范围定义

端侧包含两部分：

1. 手环固件
2. 电脑本地 BLE 网关

这部分负责采集真实世界信号，并把它转成可上传、可同步的数据。

## 2. 当前代码映射

| 模块 | 状态 | 代码位置 | 说明 |
| --- | --- | --- | --- |
| 手环主程序 | 已实现原型 | `device/wristband/main/main.c` | 初始化传感器、BLE、通知任务 |
| MAX30102 采样与 HRV 计算 | 已实现原型 | `device/wristband/main/max30102.c` | 计算 BPM / RMSSD / SDNN / focus |
| BLE GATT 服务 | 已实现原型 | `device/wristband/main/ble_hrv.c` | 广播 + Notify JSON 数据 |
| 桌面 BLE 扫描线程 | 已实现原型 | `frontend/desktop_pet/ble_worker.py` | 扫描设备名并用 RSSI 判断在位 |
| 在位检测 CLI 原型 | 已实现原型 | `device/desktop_gateway/ble_presence.py` | 带平滑和状态变化上报 |
| 距离测试工具 | 已实现原型 | `device/desktop_gateway/tools/ble_distance_test.py` | 用于 RSSI 和距离估算调试 |
| 归档 MAX30102 工具副本 | 已归档 | `device/archive/tools_max30102.c`、`device/archive/tools_max30102.h` | 与 `zclaw/main/` 中同名文件重复 |

## 3. PRD 功能映射

| PRD 编号 | 功能 | 当前状态 | 备注 |
| --- | --- | --- | --- |
| F1 | 蓝牙数据聚合 | 部分实现 | RSSI 已实现，HRV 尚未被电脑端消费 |
| F3 | 数据上报同步 | 部分实现 | `telemetry_data` 写入已存在，但字段不完整 |
| F6 | 物理按键交互 | 未实现 | 手环按键触发 `focus_sessions` 还没有代码 |
| F7 | 震动反馈 | 未实现 | 手环震动提醒还没有代码 |

## 4. 手环固件说明

### 4.1 当前能力

手环固件基于 ESP-IDF，当前已经完成：

- NVS 初始化
- MAX30102 传感器初始化
- 采样原始红光信号
- 估算心跳间期 IBI
- 计算 BPM、SDNN、RMSSD
- 生成 0-100 的 `focus` 专注评分
- 通过 BLE GATT Notify 推送 JSON

### 4.2 当前 BLE 协议

| 项目 | 当前值 |
| --- | --- |
| 设备名 | `ZhiYa-Wristband` |
| Service UUID | `4fafc201-1fb5-459e-8fcc-c5c9c331914b` |
| Characteristic UUID | `beb5483e-36e1-4688-b7f5-ea07361b26a8` |
| 发送周期 | 1 秒 |

Notify 负载格式：

```json
{"bpm":72.3,"rmssd":34.1,"sdnn":20.5,"focus":68}
```

预热期间发送：

```json
{"status":"warming_up"}
```

### 4.3 当前缺口

- 固件还没有物理按键中断逻辑，因此无法触发 `focus_sessions`。
- 固件还没有震动马达控制逻辑，因此无法做专注结束或高压提醒。
- 还没有把 `focus` 或 HRV 进一步映射成 PRD 里的 `stress_level`。

## 5. 电脑本地网关说明

### 5.1 当前能力

电脑端现有两类本地网关原型：

1. `frontend/desktop_pet/ble_worker.py`
   用于桌面宠物 UI 内部的 BLE 扫描线程。
2. `device/desktop_gateway/ble_presence.py`
   用于命令行环境下的在位检测与 Supabase 写入验证。

### 5.2 在位检测逻辑

当前实现主要基于 RSSI：

- 设备名匹配 `ZhiYa-Wristband`
- 超时未发现设备则视为离线或离位
- RSSI 阈值大于 `-58 dBm` 视为在桌前

`device/desktop_gateway/ble_presence.py` 还补充了：

- RSSI 转距离估算
- 简单滑动平均
- 仅在状态变化时写 Supabase

### 5.3 当前架构断点

这是当前端侧最关键的问题：

- 手环端已经能通过 GATT Notify 推送 HRV JSON。
- 电脑端当前只做 BLE 广播扫描和 RSSI 判断。
- 电脑端没有建立 GATT 连接，也没有解析手环的 Notify 数据。

这意味着：

- `hrv` 数据没有真正进入电脑网关
- `stress_level` 还没有可靠来源
- 前端告警态和后端遥测字段目前都只有“结构”，没有完整数据链路

### 5.4 归档说明

- `device/archive/tools_max30102.c`
- `device/archive/tools_max30102.h`

这两份文件已经从根目录归档到 `device/archive/`。它们与 `zclaw/main/` 下的同名文件重复，目前不属于 ADHD Companion 主链路的编译或运行输入。

## 6. 端侧数据流

### 6.1 当前已跑通的数据流

1. 手环广播设备名。
2. 电脑扫描到设备名并读取 RSSI。
3. 电脑本地判断 `is_at_desk`。
4. Python 脚本把结果写入 Supabase `telemetry_data`。

### 6.2 目标数据流

1. 手环采集心率信号并计算 HRV。
2. 电脑通过 GATT 连接手环，订阅 Notify。
3. 电脑同时拿到 HRV、focus、RSSI、距离。
4. 本地网关统一计算 `stress_level`、`is_at_desk`。
5. 再由电脑写入 Supabase。

## 7. 运行与构建说明

### 7.1 手环

- 工程目录：`device/wristband/`
- 构建系统：ESP-IDF + CMake
- 核心依赖：`driver`、`nvs_flash`、`bt`、`freertos`

### 7.2 电脑端 Python

从代码依赖看，当前至少需要：

- `PyQt6`
- `bleak`
- `supabase`

## 8. 端侧开发优先级

1. 打通电脑端对手环 GATT Notify 的读取，完成 HRV 真正接入。
2. 统一 `frontend/desktop_pet/ble_worker.py` 与 `device/desktop_gateway/ble_presence.py` 的判定逻辑，避免双套阈值和双套行为。
3. 在本地网关中补齐 `stress_level` 计算和完整遥测对象。
4. 实现手环按键事件上传与震动反馈，补齐 F6 / F7。
