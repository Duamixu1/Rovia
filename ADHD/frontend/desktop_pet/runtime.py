"""Runtime helpers for the desktop pet shell."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import PyQt6


def qt_plugin_paths() -> tuple[str, str]:
    """Return the Qt plugin directories bundled with the installed PyQt6."""
    pkg_dir = Path(PyQt6.__file__).resolve().parent
    plugins_path = pkg_dir / "Qt6" / "plugins"
    platforms_path = plugins_path / "platforms"
    return str(plugins_path), str(platforms_path)


def configure_qt_plugin_paths() -> tuple[str, str]:
    """Point Qt at the PyQt6-bundled plugins to avoid Qt5/Qt6 mismatches."""
    plugins_path, platforms_path = qt_plugin_paths()
    os.environ["QT_PLUGIN_PATH"] = plugins_path
    os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = platforms_path
    return plugins_path, platforms_path


def hide_dock_icon_on_macos() -> bool:
    """Use accessory activation policy so the app stays out of the Dock."""
    if sys.platform != "darwin":
        return False

    try:
        import AppKit

        app = AppKit.NSApplication.sharedApplication()
        return bool(
            app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)
        )
    except Exception:
        return False
