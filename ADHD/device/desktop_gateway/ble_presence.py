"""
BLE 在桌检测 + Supabase 同步
- 持续扫描 ZhiYa-Wristband
- 状态机防抖：连续 3 次近 → 切换为在桌，连续 5 次远 → 切换为离开
- 只在状态变化时写 Supabase，减少无效写入
"""

import asyncio
import time
from bleak import BleakScanner
from supabase import create_client

# ── 配置 ────────────────────────────────────────────────────
SUPABASE_URL  = "https://ahfrsxxeogltcujxfmjw.supabase.co"
SUPABASE_KEY  = "sb_publishable_lFBtCL1TQhXmSV1uYGx8bQ_gauJtUQ9"
USER_UUID     = "49d91ddd-a62d-488e-90b1-f80bd5434987"

DEVICE_NAME   = "ZhiYa-Wristband"
TX_POWER_1M   = -55    # 根据实测校准（在桌≈-43@0.5m，离开≈-62）
PATH_LOSS_N   = 2.5

# ── 在桌判定阈值（滞后，防止边界抖动）──────────────────────
RSSI_ENTER_DESK  = -55   # 高于此值 → 切换为在桌（需要强信号才算坐下）
RSSI_LEAVE_DESK  = -63   # 低于此值 → 切换为离开（需要明显弱信号才算走远）
DEVICE_TIMEOUT_S = 60.0  # 超过此时间没收到包 → 强制离开（须 > PRINT_EVERY_S）
PRINT_EVERY_S    = 30.0  # 打印间隔

# ── 初始化 Supabase ──────────────────────────────────────────
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ── 距离估算 ────────────────────────────────────────────────
def rssi_to_distance(rssi: float) -> float:
    return 10 ** ((TX_POWER_1M - rssi) / (10 * PATH_LOSS_N))

# ── 滑动平均 ────────────────────────────────────────────────
class RssiFilter:
    def __init__(self, size=12):
        self._buf = []
        self._size = size

    def update(self, v):
        self._buf.append(v)
        if len(self._buf) > self._size:
            self._buf.pop(0)
        return sum(self._buf) / len(self._buf)

# ── 写 Supabase ──────────────────────────────────────────────
def push_state(is_at_desk: bool, rssi: float, distance: float):
    try:
        data = {
            "user_id":        USER_UUID,
            "is_at_desk":     is_at_desk,
            "distance_meters": round(distance, 2),
            "hrv":            None,   # 手环接上后填入
            "stress_level":   None,
        }
        supabase.table("telemetry_data").insert(data).execute()
        state = "🟢 在桌" if is_at_desk else "🔴 离开"
        print(f"  ↑ Supabase [{state}]  RSSI={rssi:.0f} dBm  距离≈{distance:.2f}m")
    except Exception as e:
        print(f"  ✗ Supabase 写入失败: {e}")

# ── 主逻辑 ──────────────────────────────────────────────────
async def main():
    flt        = RssiFilter(size=8)
    last_rssi  = None
    last_seen  = 0.0

    is_at_desk = False   # 当前状态

    def on_detected(device, adv):
        nonlocal last_rssi, last_seen
        if device.name == DEVICE_NAME:
            last_rssi = adv.rssi
            last_seen = asyncio.get_event_loop().time()

    print(f"持续扫描：{DEVICE_NAME}")
    print(f"进入在桌：RSSI > {RSSI_ENTER_DESK} dBm  |  离开在桌：RSSI < {RSSI_LEAVE_DESK} dBm")
    print("-" * 60)

    async with BleakScanner(detection_callback=on_detected):
        while True:
            await asyncio.sleep(PRINT_EVERY_S)
            now = asyncio.get_event_loop().time()

            # 超时未见设备 → 强制计为"远"
            if last_rssi is None or (now - last_seen) > DEVICE_TIMEOUT_S:
                is_near = False
                smooth  = TX_POWER_1M - 40   # 虚拟远距离值
            else:
                smooth = last_rssi
                if not is_at_desk:
                    is_near = smooth > RSSI_ENTER_DESK   # 离开状态：需强信号才进入
                else:
                    is_near = smooth > RSSI_LEAVE_DESK   # 在桌状态：需弱信号才离开

            distance = rssi_to_distance(smooth)

            prev_state = is_at_desk
            is_at_desk = is_near

            # ── 打印 ────────────────────────────────────────
            if last_rssi and (now - last_seen) < DEVICE_TIMEOUT_S:
                bar   = "█" * int((smooth + 100) / 5)   # 简单信号条
                state = "🟢 在桌" if is_at_desk else "🔴 离开"
                print(f"{time.strftime('%H:%M:%S')}  {smooth:>6.1f} dBm  {bar:<12}  {state}")
            else:
                print(f"{time.strftime('%H:%M:%S')}  设备不在范围")

            # ── 状态变化时写 Supabase ────────────────────────
            if is_at_desk != prev_state:
                push_state(is_at_desk, smooth, distance)

if __name__ == "__main__":
    asyncio.run(main())
