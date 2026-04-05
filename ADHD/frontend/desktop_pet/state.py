"""
宠物状态机
输入：rssi, stress_level, is_at_desk
输出：PetState
"""
from enum import Enum

class PetState(Enum):
    NORMAL  = "normal"   # 在位 + 压力正常 → 闲置动画
    ALERT   = "alert"    # 在位 + stress > 80 → 焦虑动画
    SLEEP   = "sleep"    # 不在桌前 → 睡眠
    OFFLINE = "offline"  # 蓝牙断连 → 离线

STRESS_ALERT_THRESHOLD = 80
DESK_RSSI_THRESHOLD    = -58

def compute_state(rssi: float | None, stress_level: int, is_at_desk: bool) -> PetState:
    """
    rssi=None  → 离线（BLE 断连或 HTTP 不可达）
    is_at_desk → 由调用方根据 BLE RSSI 或 HTTP 可达性确定
    """
    if rssi is None and not is_at_desk:
        return PetState.OFFLINE
    if not is_at_desk:
        return PetState.SLEEP
    if stress_level and stress_level > STRESS_ALERT_THRESHOLD:
        return PetState.ALERT
    return PetState.NORMAL
