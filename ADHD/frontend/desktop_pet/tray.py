"""Menu bar tray controller for the desktop pet."""

from __future__ import annotations

from PyQt6.QtCore import QObject, Qt
from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon


def create_placeholder_tray_icon(size: int = 30) -> QIcon:
    """Create a compact white pet-head icon for menu bar."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)

    # Head base
    head = QPainterPath()
    head.addEllipse(QRectF(size * 0.03, size * 0.09, size * 0.94, size * 0.88))

    # Ears
    left_ear = QPainterPath()
    left_ear.moveTo(size * 0.27, size * 0.08)
    left_ear.lineTo(size * 0.11, size * -0.05)
    left_ear.lineTo(size * 0.44, size * 0.08)
    left_ear.closeSubpath()

    right_ear = QPainterPath()
    right_ear.moveTo(size * 0.73, size * 0.08)
    right_ear.lineTo(size * 0.89, size * -0.05)
    right_ear.lineTo(size * 0.56, size * 0.08)
    right_ear.closeSubpath()

    shape = QPainterPath()
    shape.addPath(head)
    shape.addPath(left_ear)
    shape.addPath(right_ear)

    painter.setBrush(QColor(255, 255, 255, 248))
    painter.drawPath(shape)

    # Eye cutouts (transparent) for recognizability on small size
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
    eye_w = max(1.4, size * 0.08)
    painter.drawEllipse(QRectF(size * 0.34, size * 0.50, eye_w, eye_w))
    painter.drawEllipse(QRectF(size * 0.58, size * 0.50, eye_w, eye_w))
    painter.end()

    icon = QIcon(pixmap)
    if hasattr(icon, "setIsMask"):
        icon.setIsMask(True)
    return icon


class TrayController(QObject):
    def __init__(self, app: QApplication, pet_window):
        super().__init__()
        self._app = app
        self._pet_window = pet_window

        self.tray = QSystemTrayIcon(create_placeholder_tray_icon(), app)
        self.tray.setToolTip("ADHD Companion")

        self.menu = QMenu()
        self.status_action = QAction("桌宠运行中", self.menu)
        self.status_action.setEnabled(False)

        self.show_action = QAction("显示宠物", self.menu)
        self.show_action.triggered.connect(self.reveal_pet)

        self.hide_action = QAction("隐藏宠物", self.menu)
        self.hide_action.triggered.connect(self.hide_pet)

        self.device_action = QAction("设备", self.menu)
        self.device_action.triggered.connect(self.open_device)

        self.auth_action = QAction("账号", self.menu)
        self.auth_action.triggered.connect(self.open_auth)

        self.quit_action = QAction("退出", self.menu)
        self.quit_action.triggered.connect(self._app.quit)

        self.menu.addAction(self.status_action)
        self.menu.addSeparator()
        self.menu.addAction(self.show_action)
        self.menu.addAction(self.hide_action)
        self.menu.addSeparator()
        self.menu.addAction(self.device_action)
        self.menu.addAction(self.auth_action)
        self.menu.addSeparator()
        self.menu.addAction(self.quit_action)

        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._on_tray_activated)
        self._refresh_menu()

    def show(self):
        self.tray.show()

    def _refresh_menu(self):
        visible = self._pet_window.isVisible()
        self.show_action.setEnabled(not visible)
        self.hide_action.setEnabled(visible)

    def reveal_pet(self):
        if not self._pet_window.isVisible():
            self._pet_window.show_pet()
        else:
            # Keep the pet on top when the menu bar icon is clicked.
            self._pet_window.raise_()
        self._refresh_menu()

    def hide_pet(self):
        self._pet_window.hide()
        self._refresh_menu()

    def open_device(self):
        if hasattr(self._pet_window, "_open_device_connect"):
            self._pet_window._open_device_connect()

    def open_auth(self):
        if hasattr(self._pet_window, "_open_auth"):
            self._pet_window._open_auth()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.reveal_pet()
