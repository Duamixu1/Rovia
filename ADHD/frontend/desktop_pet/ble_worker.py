"""
BLE 扫描线程
- 支持按设备选择连接「手环 + 捏捏」
- 手环用于 RSSI/HRV；捏捏用于压力原始值
"""
import asyncio
import contextlib
import logging
import os

from PyQt6.QtCore import QThread, pyqtSignal
from bleak import BleakClient, BleakScanner

try:
    from .telemetry import parse_squeeze_payload, parse_wristband_payload
except ImportError:
    from telemetry import parse_squeeze_payload, parse_wristband_payload

DEVICE_TIMEOUT = 60.0
CHECK_INTERVAL = 5.0
RSSI_ENTER_DESK = -55
RSSI_LEAVE_DESK = -63
HRV_CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26a8"

log = logging.getLogger(__name__)


class BLEWorker(QThread):
    data_updated = pyqtSignal(float, bool)  # (rssi, is_at_desk)
    metrics_updated = pyqtSignal(object)
    device_lost = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._loop = None
        self._is_at_desk = False

        self._wristband_name = ""
        self._squeeze_name = ""
        self._wristband_char_uuid = HRV_CHAR_UUID
        self._squeeze_char_uuid = HRV_CHAR_UUID

        self._wristband_device = None
        self._squeeze_device = None
        self._wristband_client = None
        self._squeeze_client = None
        self._wb_connecting = False
        self._sq_connecting = False

        self._last_wb_rssi = None
        self._last_wb_seen = 0.0
        self._last_sq_rssi = None
        self._last_sq_seen = 0.0
        self._wb_online = False

    def run(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._scan_loop())

    def _refresh_target_names(self):
        self._wristband_name = os.getenv("WRISTBAND_DEVICE_NAME", "").strip()
        self._squeeze_name = os.getenv("SQUEEZE_DEVICE_NAME", "").strip()
        self._wristband_char_uuid = os.getenv("WRISTBAND_NOTIFY_CHAR_UUID", HRV_CHAR_UUID).strip()
        self._squeeze_char_uuid = os.getenv("SQUEEZE_NOTIFY_CHAR_UUID", self._wristband_char_uuid).strip()

    def _handle_wristband_notification(self, _handle, data):
        try:
            self.metrics_updated.emit(parse_wristband_payload(bytes(data)))
        except Exception as exc:
            log.warning("Failed to parse wristband payload: %s", exc)

    def _handle_squeeze_notification(self, _handle, data):
        try:
            self.metrics_updated.emit(parse_squeeze_payload(bytes(data)))
        except Exception as exc:
            log.warning("Failed to parse squeeze payload: %s", exc)

    async def _disconnect_wristband(self):
        if self._wristband_client is None:
            return
        client = self._wristband_client
        self._wristband_client = None
        with contextlib.suppress(Exception):
            if client.is_connected:
                await client.disconnect()

    async def _disconnect_squeeze(self):
        if self._squeeze_client is None:
            return
        client = self._squeeze_client
        self._squeeze_client = None
        with contextlib.suppress(Exception):
            if client.is_connected:
                await client.disconnect()

    async def _ensure_wristband_connected(self):
        if not self._wristband_name or self._wristband_device is None or self._wb_connecting:
            return
        if self._wristband_client is not None and self._wristband_client.is_connected:
            return
        self._wb_connecting = True
        try:
            client = BleakClient(self._wristband_device)
            await client.connect()
            await client.start_notify(self._wristband_char_uuid, self._handle_wristband_notification)
            self._wristband_client = client
            self.metrics_updated.emit(parse_wristband_payload('{"status":"warming_up"}'))
        except Exception as exc:
            log.info("Wristband notify connection not ready: %s", exc)
            await self._disconnect_wristband()
        finally:
            self._wb_connecting = False

    async def _ensure_squeeze_connected(self):
        if not self._squeeze_name or self._squeeze_device is None or self._sq_connecting:
            return
        if self._squeeze_client is not None and self._squeeze_client.is_connected:
            return
        self._sq_connecting = True
        try:
            client = BleakClient(self._squeeze_device)
            await client.connect()
            await client.start_notify(self._squeeze_char_uuid, self._handle_squeeze_notification)
            self._squeeze_client = client
        except Exception as exc:
            log.info("Squeeze notify connection not ready: %s", exc)
            await self._disconnect_squeeze()
        finally:
            self._sq_connecting = False

    async def _scan_loop(self):
        def on_detected(device, adv):
            name = (device.name or "").strip()
            if self._wristband_name and name == self._wristband_name:
                self._wristband_device = device
                self._last_wb_rssi = adv.rssi
                self._last_wb_seen = self._loop.time()
            if self._squeeze_name and name == self._squeeze_name:
                self._squeeze_device = device
                self._last_sq_rssi = adv.rssi
                self._last_sq_seen = self._loop.time()

        async with BleakScanner(detection_callback=on_detected):
            while True:
                await asyncio.sleep(CHECK_INTERVAL)
                self._refresh_target_names()
                now = self._loop.time()

                if not self._wristband_name and not self._squeeze_name:
                    self._is_at_desk = False
                    self._wb_online = False
                    await self._disconnect_wristband()
                    await self._disconnect_squeeze()
                    self.device_lost.emit()
                    continue

                wb_alive = (
                    self._wristband_name
                    and self._last_wb_rssi is not None
                    and (now - self._last_wb_seen) <= DEVICE_TIMEOUT
                )
                sq_alive = (
                    self._squeeze_name
                    and self._last_sq_rssi is not None
                    and (now - self._last_sq_seen) <= DEVICE_TIMEOUT
                )

                if not wb_alive and self._wristband_name:
                    await self._disconnect_wristband()
                if not sq_alive and self._squeeze_name:
                    await self._disconnect_squeeze()

                # 在位状态只由手环蓝牙决定，捏捏不参与在位判定
                if not wb_alive:
                    self._is_at_desk = False
                    if self._wb_online:
                        self.device_lost.emit()
                    self._wb_online = False
                    # 即便手环离线，也允许捏捏保持连接用于压力采集
                    await self._ensure_squeeze_connected()
                    continue

                rssi = self._last_wb_rssi
                self._wb_online = True

                if not self._is_at_desk:
                    is_near = rssi > RSSI_ENTER_DESK
                else:
                    is_near = rssi > RSSI_LEAVE_DESK
                self._is_at_desk = is_near

                await self._ensure_wristband_connected()
                await self._ensure_squeeze_connected()
                self.data_updated.emit(float(rssi), is_near)
