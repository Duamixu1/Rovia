"""
ADHD 桌面宠物 - 入口
"""
import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore    import QTimer
from supabase        import create_client

try:
    from .pet_window  import PetWindow
    from .ble_worker  import BLEWorker
    from .runtime     import configure_qt_plugin_paths, hide_dock_icon_on_macos
    from .tray        import TrayController
except ImportError:
    from pet_window  import PetWindow
    from ble_worker  import BLEWorker
    from runtime     import configure_qt_plugin_paths, hide_dock_icon_on_macos
    from tray        import TrayController

# ── Supabase 配置 ────────────────────────────────────────────
SUPABASE_URL = "https://ahfrsxxeogltcujxfmjw.supabase.co"
SUPABASE_KEY = "sb_publishable_lFBtCL1TQhXmSV1uYGx8bQ_gauJtUQ9"
USER_UUID    = "49d91ddd-a62d-488e-90b1-f80bd5434987"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ── 最新数据缓存（供 Supabase 上报用）───────────────────────
_cache = {
    "rssi": None,
    "is_at_desk": False,
    "stress": 0,
    "hrv": None,
    "bpm": None,
    "squeeze_pressure": None,
}

def upload_telemetry():
    """每 15 秒上报一次遥测数据"""
    if _cache["rssi"] is None:
        return
    try:
        supabase.table("telemetry_data").insert({
            "user_id":         USER_UUID,
            "is_at_desk":      _cache["is_at_desk"],
            "distance_meters": None,
            "hrv":             _cache["hrv"],
            "stress_level":    _cache["stress"],
            "squeeze_pressure": _cache["squeeze_pressure"],
        }).execute()
    except Exception as e:
        print(f"Supabase 上报失败: {e}")

def main():
    configure_qt_plugin_paths()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    hide_dock_icon_on_macos()

    # 宠物窗口
    pet = PetWindow()
    pet.show_pet()

    # 菜单栏图标
    tray = TrayController(app, pet)
    tray.show()

    # BLE 扫描线程
    ble = BLEWorker()

    def on_ble_data(rssi, is_at_desk):
        _cache["rssi"]       = rssi
        _cache["is_at_desk"] = is_at_desk
        pet.on_ble_data(rssi, is_at_desk)

    def on_metrics_update(metrics):
        if metrics.get("hrv") is not None:
            _cache["hrv"] = metrics.get("hrv")
        if metrics.get("bpm") is not None:
            _cache["bpm"] = metrics.get("bpm")
        if metrics.get("stress_level") is not None:
            _cache["stress"] = metrics.get("stress_level") or 0
        if metrics.get("squeeze_pressure") is not None:
            _cache["squeeze_pressure"] = metrics.get("squeeze_pressure")
        pet.update_metrics(metrics)

    ble.data_updated.connect(on_ble_data)
    ble.metrics_updated.connect(on_metrics_update)
    ble.device_lost.connect(pet.on_device_lost)
    ble.start()

    # Supabase 定时上报（15 秒）
    upload_timer = QTimer()
    upload_timer.timeout.connect(upload_telemetry)
    upload_timer.start(15_000)

    # 持有引用，避免被 GC 回收
    app._pet_window = pet
    app._tray = tray
    app._ble_worker = ble
    app._upload_timer = upload_timer

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
