"""
BLE 距离测试脚本
扫描 ZhiYa-Wristband，实时显示 RSSI 和估算距离

用法：python device/desktop_gateway/tools/ble_distance_test.py
"""

import asyncio
from bleak import BleakScanner

# ── 配置 ────────────────────────────────────────────────────
DEVICE_NAME  = "ZhiYa-Wristband"
TX_POWER_1M  = -59    # RSSI @ 1 米（先跑起来，之后校准）
PATH_LOSS_N  = 2.5    # 室内路径损耗指数
PRINT_EVERY  = 3.0    # 每 3 秒打印一次（扫描是持续的）
TIMEOUT_S    = 3.0    # 超过 3 秒没收到包 → 认为离开

# ── 距离估算 ────────────────────────────────────────────────
def rssi_to_distance(rssi: float) -> float:
    return 10 ** ((TX_POWER_1M - rssi) / (10 * PATH_LOSS_N))

def distance_label(d: float) -> str:
    if d < 0.5:  return "📍 极近 (<0.5m)"
    if d < 1.5:  return "🟢 桌前 (<1.5m)"
    if d < 3.0:  return "🟡 附近 (<3m)"
    if d < 6.0:  return "🟠 远离 (<6m)"
    return             "🔴 离开 (>6m)"

# ── 滑动平均 ────────────────────────────────────────────────
class RssiFilter:
    def __init__(self, size=8):
        self._buf = []
        self._size = size

    def update(self, rssi):
        self._buf.append(rssi)
        if len(self._buf) > self._size:
            self._buf.pop(0)
        return sum(self._buf) / len(self._buf)

# ── 持续扫描主循环 ──────────────────────────────────────────
async def main():
    flt       = RssiFilter(size=8)
    last_rssi = None
    last_seen = 0.0

    def on_detected(device, adv):
        nonlocal last_rssi, last_seen
        if device.name == DEVICE_NAME:
            last_rssi = adv.rssi
            last_seen = asyncio.get_event_loop().time()

    print(f"持续扫描中：{DEVICE_NAME}")
    print(f"{'原始RSSI':>10}  {'平滑RSSI':>10}  {'距离':>8}  状态")
    print("-" * 52)

    async with BleakScanner(detection_callback=on_detected):
        while True:
            await asyncio.sleep(PRINT_EVERY)
            now = asyncio.get_event_loop().time()

            if last_rssi is not None and (now - last_seen) < TIMEOUT_S:
                smooth = flt.update(last_rssi)
                dist   = rssi_to_distance(smooth)
                label  = distance_label(dist)
                print(f"{last_rssi:>8} dBm  {smooth:>8.1f} dBm  {dist:>6.2f} m  {label}")
            else:
                print("  -- 设备不在范围内 --")

if __name__ == "__main__":
    asyncio.run(main())
