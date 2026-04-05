"""Dedicated device-connection window with list-based selector."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

try:
    from .device_config import (
        BleDeviceScanWorker,
        apply_device_env,
        load_device_prefs,
        save_device_prefs,
    )
except ImportError:
    from device_config import (
        BleDeviceScanWorker,
        apply_device_env,
        load_device_prefs,
        save_device_prefs,
    )


ROOT_STYLE = """
    QWidget#root {
        background: qlineargradient(
            x1: 0, y1: 0, x2: 1, y2: 1,
            stop: 0 rgba(44, 97, 154, 246),
            stop: 0.55 rgba(48, 114, 156, 242),
            stop: 1 rgba(78, 108, 158, 238)
        );
        border-radius: 12px;
        border: 1px solid rgba(220, 232, 248, 0.24);
    }
"""

COMBO_STYLE = """
    QComboBox {
        background: rgba(8, 18, 40, 0.34);
        border: none;
        border-radius: 6px;
        color: rgba(255,255,255,0.85);
        font-size: 13px;
        padding: 0 12px;
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
    }
    QComboBox:focus {
        background: rgba(8, 18, 40, 0.46);
    }
    QComboBox::drop-down {
        border: none;
        width: 18px;
    }
    QComboBox QAbstractItemView {
        background: rgba(9, 18, 40, 242);
        color: rgba(255,255,255,0.85);
        border: none;
        selection-background-color: rgba(73, 157, 255, 0.32);
    }
"""

BTN_STYLE = """
    QPushButton {
        background: qlineargradient(
            x1: 0, y1: 0, x2: 1, y2: 1,
            stop: 0 rgba(74, 137, 196, 0.46),
            stop: 1 rgba(84, 145, 188, 0.40)
        );
        border: none;
        border-radius: 9px;
        color: rgba(248,253,255,0.96);
        font-size: 12px;
        font-weight: 600;
        padding: 0 10px;
        min-height: 44px;
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
    }
    QPushButton:hover { background: rgba(34, 74, 120, 0.56); }
    QPushButton:disabled {
        color: rgba(255,255,255,0.50);
        background: rgba(8, 18, 40, 0.20);
    }
"""


class DeviceConnectWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("设备连接")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Window
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(428, 238)
        self._scan_worker = None
        self._prefs = load_device_prefs()

        self._init_ui()
        self._apply_prefs(self._prefs, keep_selection=True)
        apply_device_env(self._prefs)

    def _init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        root = QWidget()
        root.setObjectName("root")
        root.setStyleSheet(ROOT_STYLE)
        outer.addWidget(root)

        layout = QVBoxLayout(root)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(7)

        title_row = QHBoxLayout()
        title = QLabel("设备连接")
        title.setStyleSheet("color: rgba(240,248,255,0.92); font-size: 21px; font-weight: 600;")
        close_btn = QPushButton("关闭")
        close_btn.setFixedSize(52, 28)
        close_btn.setStyleSheet(
            "QPushButton{background:rgba(8,18,40,0.24);border:none;border-radius:6px;color:rgba(240,248,255,0.85);}"
            "QPushButton:hover{background:rgba(8,18,40,0.36);color:rgba(255,255,255,0.95);}"
        )
        close_btn.clicked.connect(self.hide)
        title_row.addWidget(title)
        title_row.addStretch()
        title_row.addWidget(close_btn)
        layout.addLayout(title_row)

        self._add_row(layout, "手环", "_cb_wristband")
        self._add_row(layout, "捏捏", "_cb_squeeze")

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self._btn_scan = QPushButton("刷新设备列表")
        self._btn_scan.setStyleSheet(BTN_STYLE)
        self._btn_scan.clicked.connect(self._scan_devices)

        self._btn_apply = QPushButton("保存并应用")
        self._btn_apply.setStyleSheet(BTN_STYLE)
        self._btn_apply.clicked.connect(self._save_and_apply)

        btn_row.addWidget(self._btn_scan, 1)
        btn_row.addWidget(self._btn_apply, 1)
        layout.addLayout(btn_row)

        self._status = QLabel("若没看到目标设备，先点击“刷新设备列表”")
        self._status.setStyleSheet("color: rgba(240,248,255,0.82); font-size: 13px; background: transparent;")
        layout.addWidget(self._status)

        self._drag_pos = None

    def _add_row(self, parent_layout: QVBoxLayout, label_text: str, attr_name: str):
        row = QHBoxLayout()
        row.setSpacing(8)
        lbl = QLabel(label_text)
        lbl.setFixedWidth(48)
        lbl.setStyleSheet("color: rgba(240,248,255,0.82); font-size: 13px; background: transparent;")
        combo = QComboBox()
        combo.setEditable(False)
        combo.setMinimumHeight(40)
        combo.setStyleSheet(COMBO_STYLE)
        row.addWidget(lbl)
        row.addWidget(combo, 1)
        parent_layout.addLayout(row)
        setattr(self, attr_name, combo)

    def _apply_prefs(self, prefs: dict, keep_selection: bool):
        devices = [*prefs.get("devices", [])]

        selected_w = self._cb_wristband.currentText().strip() if keep_selection else ""
        selected_s = self._cb_squeeze.currentText().strip() if keep_selection else ""
        if not selected_w:
            selected_w = str(prefs.get("wristband") or "")
        if not selected_s:
            selected_s = str(prefs.get("squeeze") or "")

        self._set_combo(self._cb_wristband, devices, selected_w)
        self._set_combo(self._cb_squeeze, devices, selected_s)

    @staticmethod
    def _set_combo(combo: QComboBox, devices: list[str], selected: str):
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("请选择设备")
        for name in devices:
            combo.addItem(name)
        if selected and selected not in devices:
            combo.addItem(selected)
        combo.setCurrentText(selected if selected else "请选择设备")
        combo.blockSignals(False)

    def _scan_devices(self):
        if self._scan_worker is not None and self._scan_worker.isRunning():
            return
        self._btn_scan.setEnabled(False)
        self._status.setText("正在扫描蓝牙设备...")
        self._scan_worker = BleDeviceScanWorker(self)
        self._scan_worker.scanned.connect(self._on_scanned)
        self._scan_worker.failed.connect(self._on_scan_failed)
        self._scan_worker.finished.connect(self._on_scan_done)
        self._scan_worker.start()

    def _on_scanned(self, names: object):
        scanned = [str(x).strip() for x in (names or []) if str(x).strip()]
        if not scanned:
            self._status.setText("未扫描到设备，请确认蓝牙已打开")
            return
        self._prefs["devices"] = scanned
        self._apply_prefs(self._prefs, keep_selection=True)
        self._status.setText(f"扫描完成，共 {len(scanned)} 个设备")

    def _on_scan_failed(self, msg: str):
        self._status.setText(f"扫描失败：{msg[:30]}")

    def _on_scan_done(self):
        self._btn_scan.setEnabled(True)
        if self._scan_worker is not None:
            self._scan_worker.deleteLater()
            self._scan_worker = None

    def _save_and_apply(self):
        wristband = self._cb_wristband.currentText().strip()
        squeeze = self._cb_squeeze.currentText().strip()
        if wristband == "请选择设备":
            wristband = ""
        if squeeze == "请选择设备":
            squeeze = ""
        prefs = save_device_prefs(
            wristband=wristband,
            squeeze=squeeze,
            devices=[*self._prefs.get("devices", []), wristband, squeeze],
        )
        self._prefs = prefs
        apply_device_env(prefs)
        if wristband or squeeze:
            self._status.setText("已保存设备选择并应用到当前进程")
        else:
            self._status.setText("未选择设备，当前不会主动连接蓝牙")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
