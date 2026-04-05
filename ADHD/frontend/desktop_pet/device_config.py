"""Device selection persistence and BLE scanning helpers."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

DEVICE_PREFS_FILE = Path.home() / ".adhd_ble_devices.json"
DEFAULT_WRISTBAND_DEVICE = ""
DEFAULT_SQUEEZE_DEVICE = ""


def _dedupe_names(names: list[str]) -> list[str]:
    out: list[str] = []
    for name in names:
        clean = str(name).strip()
        if not clean or clean in out:
            continue
        out.append(clean)
    return out


def load_device_prefs() -> dict:
    prefs = {
        "wristband": DEFAULT_WRISTBAND_DEVICE,
        "squeeze": DEFAULT_SQUEEZE_DEVICE,
        "devices": [],
    }
    try:
        if DEVICE_PREFS_FILE.exists():
            raw = json.loads(DEVICE_PREFS_FILE.read_text(encoding="utf-8"))
            prefs["wristband"] = str(raw.get("wristband") or prefs["wristband"]).strip()
            prefs["squeeze"] = str(raw.get("squeeze") or prefs["squeeze"]).strip()
            prefs["devices"] = _dedupe_names(
                [*raw.get("devices", []), prefs["wristband"], prefs["squeeze"]]
            )
    except Exception:
        pass
    return prefs


def save_device_prefs(*, wristband: str, squeeze: str, devices: list[str]):
    payload = {
        "wristband": (wristband or "").strip(),
        "squeeze": (squeeze or "").strip(),
        "devices": _dedupe_names([*devices, wristband, squeeze]),
    }
    try:
        DEVICE_PREFS_FILE.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass
    return payload


def apply_device_env(prefs: dict):
    wristband = str(prefs.get("wristband") or "").strip()
    squeeze = str(prefs.get("squeeze") or "").strip()
    if wristband:
        os.environ["WRISTBAND_DEVICE_NAME"] = wristband
    else:
        os.environ.pop("WRISTBAND_DEVICE_NAME", None)
    if squeeze:
        os.environ["SQUEEZE_DEVICE_NAME"] = squeeze
    else:
        os.environ.pop("SQUEEZE_DEVICE_NAME", None)


class BleDeviceScanWorker(QThread):
    scanned = pyqtSignal(object)  # list[str]
    failed = pyqtSignal(str)

    def run(self):
        try:
            names = asyncio.run(self._scan())
            self.scanned.emit(names)
        except Exception as exc:
            self.failed.emit(str(exc))

    async def _scan(self):
        from bleak import BleakScanner

        devices = await BleakScanner.discover(timeout=4.0)
        names = sorted({(d.name or "").strip() for d in devices if (d.name or "").strip()})
        return names
