#pragma once
#include <stdint.h>
#include <stdbool.h>

// 初始化并启动 BLE GATT Server
// device_name: 广播名称（App 搜索用）
void ble_hrv_init(const char *device_name);

// 将最新 HRV 数据推送给已连接的 App（Notify）
// payload: JSON 字符串，如 {"bpm":72.3,"rmssd":34.1,"focus":68}
void ble_hrv_notify(const char *payload);

// 是否有 App 已连接
bool ble_hrv_connected(void);
