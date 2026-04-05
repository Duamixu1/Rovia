# Desktop Gateway

电脑端本地网关目录。

职责：

- 扫描手环 BLE 广播
- 判断用户是否在位
- 调试 RSSI 与距离估算
- 后续接入手环 GATT Notify 与完整遥测上报

当前文件：

- `ble_presence.py`
  在位检测与 Supabase 上报原型
- `tools/ble_distance_test.py`
  距离估算调试工具
