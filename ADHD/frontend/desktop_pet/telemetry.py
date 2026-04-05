"""Telemetry parsing helpers for the desktop pet."""

from __future__ import annotations

import json


def parse_wristband_payload(payload: str | bytes) -> dict:
    if isinstance(payload, bytes):
        payload = payload.decode("utf-8", errors="ignore")

    raw = json.loads(payload)
    status = raw.get("status")
    if status:
        return {
            "metrics_status": str(status),
            "bpm": None,
            "hrv": None,
            "sdnn": None,
            "focus": None,
            "stress": None,
            "stress_level": None,
        }

    focus = raw.get("focus")
    focus = int(focus) if focus is not None else None

    pressure = raw.get("pressure")
    squeeze_pressure = float(pressure) if pressure is not None else None

    return {
        "metrics_status": "ready",
        "bpm": float(raw["bpm"]) if raw.get("bpm") is not None else None,
        "hrv": float(raw["rmssd"]) if raw.get("rmssd") is not None else None,
        "sdnn": float(raw["sdnn"]) if raw.get("sdnn") is not None else None,
        "focus": focus,
        "stress": None if focus is None else max(0, min(100, 100 - focus)),
        "stress_level": None if focus is None else max(0, min(100, 100 - focus)),
        "squeeze_pressure": squeeze_pressure,
    }


def parse_squeeze_payload(payload: str | bytes) -> dict:
    if isinstance(payload, bytes):
        try:
            payload = payload.decode("utf-8", errors="ignore").strip()
        except Exception:
            payload = ""

    raw_value = None
    if isinstance(payload, (int, float)):
        raw_value = float(payload)
    else:
        text = str(payload or "").strip()
        if text.startswith("{") and text.endswith("}"):
            try:
                raw = json.loads(text)
            except Exception:
                raw = {}
            for key in ("pressure", "squeeze_pressure", "value", "raw", "adc"):
                if raw.get(key) is not None:
                    raw_value = float(raw[key])
                    break
        elif text:
            with_int = "".join(ch for ch in text if ch in "-.0123456789")
            if with_int:
                raw_value = float(with_int)

    if raw_value is None:
        return {"squeeze_pressure": None}

    normalized = max(0.0, min(1.0, raw_value / 4095.0))
    stress_level = int(round((normalized ** 1.35) * 100))
    return {
        "squeeze_pressure": raw_value,
        "stress_level": stress_level,
    }
