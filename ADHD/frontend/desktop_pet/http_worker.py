"""
HTTP 轮询线程（ESP32-S3 / zclaw）
- 每 5 秒 GET /ping 判断在桌
- 每 60 秒 GET /hrv 获取心率/HRV 数据（MAX30102 测量约需 8s，服务器后台缓存）
- 与 BLEWorker 发出相同的 Qt 信号，对 main.py / pet_window.py 透明
"""
import json
import socket
import threading
import time
from urllib.request import urlopen, Request
from urllib.error   import URLError, HTTPError

from PyQt6.QtCore import QThread, pyqtSignal

try:
    from .telemetry import parse_wristband_payload
except ImportError:
    from telemetry import parse_wristband_payload

# ── 配置 ─────────────────────────────────────────────────────
# 设备 IP（或 mDNS 名称）可通过 zclaw 串口日志查看
DEVICE_HOST     = "192.168.1.100"   # ← 改成你的 ESP32-S3 IP
DEVICE_PORT     = 8080
PING_INTERVAL   = 5.0   # 秒
HRV_INTERVAL    = 60.0  # 秒（MAX30102 每次测量约 8s，服务器侧缓存 60s）
REQUEST_TIMEOUT = 3.0   # HTTP 超时

# 设备离线超时：连续多少秒 ping 失败才切为离线
OFFLINE_AFTER   = 15.0


def _get(path: str) -> dict | None:
    """HTTP GET，返回解析后的 JSON dict，失败返回 None。"""
    url = f"http://{DEVICE_HOST}:{DEVICE_PORT}{path}"
    try:
        req  = Request(url, headers={"Connection": "close"})
        resp = urlopen(req, timeout=REQUEST_TIMEOUT)
        raw  = resp.read().decode("utf-8", errors="ignore")
        return json.loads(raw)
    except Exception:
        return None


class HttpWorker(QThread):
    """与 BLEWorker 接口兼容的 HTTP 轮询线程。"""

    # 与 BLEWorker 相同的信号
    data_updated    = pyqtSignal(float, bool)   # (rssi_placeholder, is_at_desk)
    metrics_updated = pyqtSignal(object)        # HRV dict
    device_lost     = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._running     = True
        self._last_ok     = 0.0
        self._is_at_desk  = False
        self._last_hrv_t  = 0.0

    def run(self):
        while self._running:
            now = time.monotonic()

            # ── Ping ─────────────────────────────────────────
            data = _get("/ping")
            if data is not None:
                self._last_ok    = now
                self._is_at_desk = True
                # rssi placeholder: 0.0（HTTP 模式无 RSSI）
                self.data_updated.emit(0.0, True)
            else:
                if now - self._last_ok > OFFLINE_AFTER:
                    self._is_at_desk = False
                    self.device_lost.emit()

            # ── HRV（每 60s 一次）────────────────────────────
            if self._is_at_desk and (now - self._last_hrv_t) >= HRV_INTERVAL:
                hrv_data = _get("/hrv")
                if hrv_data and hrv_data.get("status") not in ("error", None):
                    # 映射为 telemetry 标准格式
                    focus = hrv_data.get("focus", 0) or 0
                    metrics = {
                        "metrics_status": hrv_data.get("status", "ready"),
                        "bpm":            hrv_data.get("bpm"),
                        "hrv":            hrv_data.get("rmssd"),
                        "sdnn":           hrv_data.get("sdnn"),
                        "focus":          focus,
                        "stress":         hrv_data.get("stress"),
                        "stress_level":   hrv_data.get("stress"),
                    }
                    self.metrics_updated.emit(metrics)
                    self._last_hrv_t = now

            time.sleep(PING_INTERVAL)

    def stop(self):
        self._running = False
        self.wait()
