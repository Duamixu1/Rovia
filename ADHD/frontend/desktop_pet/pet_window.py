"""
Desktop pet window.
- Transparent floating shell
- Prefers rendering roviapet.html directly via Qt WebEngine for visual fidelity
- Falls back to native PyQt fluid blob avatar if WebEngine is unavailable
- Click avatar to expand/collapse metrics panel
"""

from __future__ import annotations

import math
from pathlib import Path

from PyQt6.QtCore import (
    QPoint,
    QRectF,
    Qt,
    QTimer,
    QUrl,
    QUrlQuery,
    pyqtSlot,
)
from PyQt6.QtGui import (
    QColor,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
try:
    from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
    from PyQt6.QtWebEngineWidgets import QWebEngineView
except Exception:
    QWebEngineView = None
    QWebEnginePage = None
    QWebEngineSettings = None

try:
    from .state import PetState, compute_state
    from .device_config import apply_device_env, load_device_prefs
except ImportError:
    from state import PetState, compute_state
    from device_config import apply_device_env, load_device_prefs

ROW_LABEL_STYLE = (
    "color: rgba(226, 238, 255, 0.78); font-size: 10px; "
    "letter-spacing: 0.22px; background: transparent; font-weight: 500;"
)
ROW_VALUE_STYLE = (
    "color: rgba(246,252,255,0.97); font-size: 12px; "
    "font-weight: 600; background: transparent;"
)
WINDOW_COLLAPSED_SIZE = (236, 340)
WINDOW_EXPANDED_SIZE  = (490, 340)

PANEL_STYLE = """
    #panel {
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

PANEL_BADGE_BASE = (
    "padding: 0 14px; border-radius: 999px; font-size: 11px; "
    "font-weight: 700; color: rgba(250,253,255,0.99); "
    "background: rgba(20, 40, 70, 0.30); "
    "border: 1px solid rgba(220, 232, 248, 0.18);"
)

PANEL_ACTION_STYLE = """
    QPushButton {
        border: none;
        border-radius: 9px;
        background: qlineargradient(
            x1: 0, y1: 0, x2: 1, y2: 1,
            stop: 0 rgba(74, 137, 196, 0.46),
            stop: 1 rgba(84, 145, 188, 0.40)
        );
        color: rgba(248,253,255,0.98);
        font-size: 12px;
        font-weight: 600;
        padding: 6px 10px;
        min-height: 32px;
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
    }
    QPushButton:hover {
        background: rgba(34, 74, 120, 0.56);
    }
    QPushButton:pressed {
        background: rgba(28, 62, 102, 0.64);
    }
"""

class HtmlPetWidget(QWidget):
    """Render the reference roviapet HTML directly for near pixel-level fidelity."""

    def __init__(self, html_path: Path):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._state = PetState.OFFLINE
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._view = QWebEngineView(self)
        self._view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self._view.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._view.setStyleSheet("background: transparent; border: 1px solid rgba(0,0,0,0);")
        self._view.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        page = QWebEnginePage(self._view)
        page.setBackgroundColor(QColor(0, 0, 0, 0))
        self._view.setPage(page)
        self._view.loadFinished.connect(self._on_loaded)
        if QWebEngineSettings is not None:
            settings = self._view.settings()
            settings.setAttribute(
                QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
            )
            settings.setAttribute(
                QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True
            )

        if html_path.exists():
            url = QUrl.fromLocalFile(str(html_path))
            query = QUrlQuery(url)
            query.addQueryItem("embed", "1")
            url.setQuery(query)
            self._view.load(url)

        layout.addWidget(self._view)

    def _on_loaded(self, ok: bool):
        if ok:
            self._push_state_to_web()

    def _push_state_to_web(self):
        state_value = self._state.value if hasattr(self._state, "value") else str(self._state)
        self._view.page().runJavaScript(f"window.setPetState && window.setPetState('{state_value}');")

    def set_state(self, state: PetState):
        self._state = state
        self._push_state_to_web()


class FluidPetWidget(QWidget):
    """Unicorn-girl character avatar."""

    def __init__(self):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._state    = PetState.OFFLINE
        self._pulse    = 0.0
        self._blink_t  = 0.0
        self._blink    = 1.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)

    def set_state(self, state: PetState):
        self._state = state
        self.update()

    def _tick(self):
        self._pulse   += 0.035
        self._blink_t += 0.055
        bw = math.sin(self._blink_t)
        self._blink = 0.12 if bw > 0.97 else 1.0
        self.update()

    # ── 绘制独角兽少女 ──────────────────────────────────────────
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        w, h = self.width(), self.height()
        bob = -3.0 * math.sin(self._pulse * 0.6)   # 上下浮动

        # 角色中心 & 缩放基准
        cx  = w / 2
        # 整体缩放让角色恰好填满控件
        sc  = min(w / 120.0, h / 160.0)

        def y(raw): return bob + raw * sc
        def x(raw): return cx + raw * sc

        p.setPen(Qt.PenStyle.NoPen)

        # ── 1. 靴子 ───────────────────────────────────────────
        boot_col  = QColor(196, 100, 110, 240)
        boot_col2 = QColor(170, 75,  88, 240)
        for bx_off in (-18, 6):
            bg = QLinearGradient(x(bx_off), y(128), x(bx_off), y(148))
            bg.setColorAt(0, boot_col)
            bg.setColorAt(1, boot_col2)
            p.setBrush(bg)
            p.drawRoundedRect(QRectF(x(bx_off), y(128), 20*sc, 18*sc), 6*sc, 6*sc)

        # ── 2. 裙身（波浪下摆）────────────────────────────────
        body_path = QPainterPath()
        body_path.addEllipse(QRectF(x(-38), y(82), 76*sc, 56*sc))
        bg = QLinearGradient(cx, y(82), cx, y(138))
        bg.setColorAt(0.0, QColor(216, 180, 220, 245))
        bg.setColorAt(0.6, QColor(200, 158, 210, 245))
        bg.setColorAt(1.0, QColor(185, 138, 195, 240))
        p.setBrush(bg)
        p.drawPath(body_path)

        # 裙摆波浪（5 个半圆）
        scallop_y = y(122)
        for i in range(5):
            sx = x(-32 + i * 16)
            p.setBrush(QColor(200, 158, 210, 220))
            p.drawEllipse(QRectF(sx, scallop_y, 14*sc, 10*sc))

        # ── 3. 腰带 ───────────────────────────────────────────
        belt_g = QLinearGradient(cx, y(101), cx, y(108))
        belt_g.setColorAt(0, QColor(252, 248, 235, 240))
        belt_g.setColorAt(1, QColor(235, 228, 210, 230))
        p.setBrush(belt_g)
        p.drawRoundedRect(QRectF(x(-34), y(101), 68*sc, 7*sc), 3*sc, 3*sc)

        # ── 4. 手臂（两侧圆润小手）────────────────────────────
        arm_col = QColor(245, 205, 195, 230)
        for ax, ay, aw, ah in [(-52, 94, 20, 26), (32, 94, 20, 26)]:
            p.setBrush(arm_col)
            p.drawEllipse(QRectF(x(ax), y(ay), aw*sc, ah*sc))
        # 手
        for hx in (-46, 36):
            p.setBrush(QColor(250, 220, 210, 220))
            p.drawEllipse(QRectF(x(hx), y(115), 12*sc, 10*sc))

        # ── 5. 白色兜帽圆环 ───────────────────────────────────
        hood_g = QRadialGradient(cx, y(48), 52*sc)
        hood_g.setColorAt(0.55, QColor(255, 255, 255, 0))
        hood_g.setColorAt(0.72, QColor(250, 248, 245, 255))
        hood_g.setColorAt(0.88, QColor(240, 238, 234, 255))
        hood_g.setColorAt(1.00, QColor(222, 218, 212, 220))
        p.setBrush(hood_g)
        p.drawEllipse(QRectF(x(-52), y(-4), 104*sc, 104*sc))

        # ── 6. 脸（桃肤色椭圆）────────────────────────────────
        face_g = QRadialGradient(cx, y(46), 34*sc)
        face_g.setColorAt(0.0, QColor(255, 232, 218, 255))
        face_g.setColorAt(0.7, QColor(248, 218, 200, 255))
        face_g.setColorAt(1.0, QColor(238, 205, 188, 255))
        p.setBrush(face_g)
        p.drawEllipse(QRectF(x(-30), y(14), 60*sc, 68*sc))

        # ── 7. 紫色刘海 ───────────────────────────────────────
        hair_col = QColor(130, 100, 190, 230)
        # 主刘海弧
        p.setBrush(hair_col)
        p.drawEllipse(QRectF(x(-28), y(10), 56*sc, 28*sc))
        # 左右刘海垂下来
        for hx, hw in [(-30, 14), (16, 14)]:
            p.drawEllipse(QRectF(x(hx), y(20), hw*sc, 22*sc))

        # ── 8. 腮红 ───────────────────────────────────────────
        p.setBrush(QColor(255, 160, 150, 70))
        p.drawEllipse(QRectF(x(-30), y(52), 18*sc, 10*sc))
        p.drawEllipse(QRectF(x(12),  y(52), 18*sc, 10*sc))

        # ── 9. 眼睛 ───────────────────────────────────────────
        eye_y_pos = y(40)
        for ex in (-16, 6):
            ew, eh = 12*sc, 13*sc * self._blink
            # 眼白
            p.setBrush(QColor(255, 255, 255, 230))
            p.drawEllipse(QRectF(x(ex), eye_y_pos, ew, eh))
            # 瞳孔
            p.setBrush(QColor(70, 48, 140, 240))
            p.drawEllipse(QRectF(x(ex+2), eye_y_pos + eh*0.2, ew*0.68, eh*0.72))
            # 高光
            p.setBrush(QColor(255, 255, 255, 220))
            p.drawEllipse(QRectF(x(ex+2.5), eye_y_pos + eh*0.12, 3*sc, 3*sc))

            if self._state != PetState.SLEEP:
                # 睫毛（上弧线）
                lash = QPainterPath()
                lash.moveTo(x(ex - 1), eye_y_pos + 1)
                lash.quadTo(x(ex + ew/(2*sc)), eye_y_pos - 4*sc,
                            x(ex + ew/sc + 1), eye_y_pos + 1)
                p.setPen(QPen(QColor(50, 32, 100, 200), 1.5*sc,
                              cap=Qt.PenCapStyle.RoundCap))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPath(lash)
                p.setPen(Qt.PenStyle.NoPen)
            else:
                # 睡眠：画一条细线代替眼睛
                p.setPen(QPen(QColor(80, 55, 140, 180), 2.0*sc,
                              cap=Qt.PenCapStyle.RoundCap))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawLine(QRectF(x(ex), eye_y_pos + eh*0.5,
                                  ew, 0).topLeft(),
                           QRectF(x(ex), eye_y_pos + eh*0.5,
                                  ew, 0).topRight())
                p.setPen(Qt.PenStyle.NoPen)

        # ── 10. 鼻子 & 嘴 ─────────────────────────────────────
        p.setPen(QPen(QColor(200, 140, 130, 160), 1.2*sc,
                      cap=Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        # 小猫鼻（两点）
        nose_y = y(57)
        p.drawLine(QRectF(x(-4), nose_y, 3*sc, 0).topLeft(),
                   QRectF(x(-4), nose_y, 3*sc, 0).topRight())
        p.drawLine(QRectF(x(2), nose_y, 3*sc, 0).topLeft(),
                   QRectF(x(2), nose_y, 3*sc, 0).topRight())
        # 嘴
        if self._state == PetState.ALERT:
            # 紧绷直线
            p.drawLine(x(-5), y(63), x(5), y(63))
        else:
            smile = QPainterPath()
            smile.moveTo(x(-6), y(61))
            smile.quadTo(cx, y(66), x(6), y(61))
            p.drawPath(smile)
        p.setPen(Qt.PenStyle.NoPen)

        # ── 11. 独角兽角（螺旋粉橙圆锥）────────────────────────
        horn = QPainterPath()
        horn.moveTo(cx, y(-26))          # 尖端
        horn.lineTo(x(-9), y(-2))
        horn.lineTo(x(9),  y(-2))
        horn.closeSubpath()
        horn_g = QLinearGradient(cx, y(-26), cx, y(-2))
        horn_g.setColorAt(0.0, QColor(255, 182, 140, 240))
        horn_g.setColorAt(0.5, QColor(230, 150, 110, 240))
        horn_g.setColorAt(1.0, QColor(210, 120, 90,  230))
        p.setBrush(horn_g)
        p.drawPath(horn)
        # 螺旋纹
        p.setPen(QPen(QColor(255, 230, 200, 130), 1.2*sc))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i in range(3):
            hy = y(-20 + i * 7)
            p.drawLine(x(-5 + i*1.5), hy, x(5 - i*1.5), hy)
        p.setPen(Qt.PenStyle.NoPen)

        # ── 12. 耳朵装饰（右侧小熊耳）────────────────────────
        p.setBrush(QColor(240, 220, 210, 200))
        p.drawEllipse(QRectF(x(36), y(2), 18*sc, 18*sc))
        p.setBrush(QColor(230, 170, 155, 200))
        p.drawEllipse(QRectF(x(39), y(5), 12*sc, 12*sc))

        # ── 13. 在桌时加一张桌子 ──────────────────────────────
        if self._state == PetState.NORMAL:
            self._draw_desk(p, w, h, sc, cx, bob)

    def _draw_desk(self, p: QPainter, w, h, sc, cx, bob):
        desk_w  = 80 * sc
        desk_h  = 8  * sc
        desk_x  = cx - desk_w / 2
        desk_y  = bob + h * 0.80

        leg_w, leg_h = 4*sc, 16*sc
        for lx in (desk_x + 8*sc, desk_x + desk_w - 12*sc):
            p.setBrush(QColor(165, 120, 70, 200))
            p.drawRoundedRect(QRectF(lx, desk_y + desk_h, leg_w, leg_h), 2, 2)

        dg = QLinearGradient(desk_x, desk_y, desk_x, desk_y + desk_h)
        dg.setColorAt(0, QColor(240, 210, 170, 235))
        dg.setColorAt(1, QColor(210, 175, 125, 235))
        p.setBrush(dg)
        p.drawRoundedRect(QRectF(desk_x, desk_y, desk_w, desk_h), 4, 4)
        p.setPen(QPen(QColor(255, 245, 220, 150), 0.8))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(desk_x+0.5, desk_y+0.5, desk_w-1, desk_h-1), 3.5, 3.5)
        p.setPen(Qt.PenStyle.NoPen)


class DataRow(QWidget):
    def __init__(self, label: str, default: str = "--"):
        super().__init__()
        self.setObjectName("dataRow")
        self.setFixedHeight(31)
        self.setStyleSheet("""
            #dataRow {
                background: rgba(18, 40, 70, 0.34);
                border: 1px solid rgba(220, 232, 248, 0.14);
                border-radius: 10px;
            }
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 5, 8, 5)
        layout.setSpacing(6)

        name_lbl = QLabel(label)
        name_lbl.setStyleSheet(ROW_LABEL_STYLE)

        self._val = QLabel(default)
        self._val.setStyleSheet(ROW_VALUE_STYLE)
        self._val.setMinimumWidth(72)
        self._val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        layout.addWidget(name_lbl)
        layout.addStretch()
        layout.addWidget(self._val)

    def set_value(self, text: str, color: str = "#ffffff"):
        self._val.setText(text)
        self._val.setStyleSheet(
            f"color: {color}; font-size: 12px; font-weight: 600; background: transparent;"
        )


class PetWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        apply_device_env(load_device_prefs())
        self._state = PetState.OFFLINE
        self._drag_pos = QPoint()
        self._rssi = None
        self._stress = 0
        self._squeeze_pressure = None
        self._bpm = None
        self._hrv = None
        self._focus = None
        self._metrics_status = "waiting"
        self._panel_expanded = False
        self._press_in_pet = False
        self._is_dragging = False
        self._press_global_pos = QPoint()
        self._press_button = None

        self._init_ui()

    def _init_ui(self):
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
        if hasattr(Qt.WindowType, "WindowDoesNotAcceptFocus"):
            flags |= Qt.WindowType.WindowDoesNotAcceptFocus
        if hasattr(Qt.WindowType, "NoDropShadowWindowHint"):
            flags |= Qt.WindowType.NoDropShadowWindowHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(*WINDOW_COLLAPSED_SIZE)

        root = QWidget()
        root.setStyleSheet("background: transparent;")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(10)
        root_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        pet_col = QWidget()
        pet_col.setStyleSheet("background: transparent;")
        pet_col.setFixedWidth(194)
        pet_col_layout = QVBoxLayout(pet_col)
        pet_col_layout.setContentsMargins(0, 14, 0, 0)
        pet_col_layout.setSpacing(0)

        self._pet_hitbox = QWidget()
        self._pet_hitbox.setStyleSheet("background: transparent;")
        self._pet_hitbox.setFixedHeight(236)
        pet_layout = QVBoxLayout(self._pet_hitbox)
        pet_layout.setContentsMargins(0, 0, 0, 0)
        pet_layout.setSpacing(0)
        pet_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        rovia_html = Path(__file__).resolve().parents[1] / "roviapet.html"
        if QWebEngineView is not None and rovia_html.exists():
            self._pet_widget = HtmlPetWidget(rovia_html)
        else:
            self._pet_widget = FluidPetWidget()
        self._pet_widget.setFixedSize(168, 148)
        self._pet_widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        pet_layout.addWidget(self._pet_widget)
        pet_col_layout.addWidget(
            self._pet_hitbox,
            0,
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter,
        )
        pet_col_layout.addStretch(1)

        self._state_label = QLabel("离线")
        self._state_label.setVisible(False)

        self._panel = QWidget()
        self._panel.setObjectName("panel")
        self._panel.setStyleSheet(PANEL_STYLE)
        self._panel.setFixedWidth(286)
        panel_layout = QVBoxLayout(self._panel)
        panel_layout.setContentsMargins(10, 10, 10, 10)
        panel_layout.setSpacing(6)

        head_row = QHBoxLayout()
        head_row.setContentsMargins(0, 0, 0, 0)
        head_row.setSpacing(6)

        self._panel_badge = QLabel("设备离线")
        self._panel_badge.setStyleSheet(PANEL_BADGE_BASE)
        self._panel_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._panel_badge.setMinimumWidth(96)
        self._panel_badge.setFixedHeight(28)

        head_row.addWidget(self._panel_badge)
        head_row.addStretch()
        panel_layout.addLayout(head_row)

        self._rows_scroll = QScrollArea()
        self._rows_scroll.setWidgetResizable(True)
        self._rows_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._rows_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._rows_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._rows_scroll.setStyleSheet(
            "QScrollArea{background:transparent;border:none;}"
            "QScrollBar:vertical{background:rgba(255,255,255,0.06); width:6px; border-radius:3px; margin:2px;}"
            "QScrollBar::handle:vertical{background:rgba(220,236,255,0.30); border-radius:3px; min-height:16px;}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical{height:0;}"
        )
        rows_host = QWidget()
        rows_host.setStyleSheet("background: transparent;")
        rows_layout = QVBoxLayout(rows_host)
        rows_layout.setContentsMargins(0, 0, 2, 0)
        rows_layout.setSpacing(5)

        self._row_rssi = DataRow("RSSI")
        self._row_link = DataRow("连接")
        self._row_desk = DataRow("在位")
        self._row_bpm = DataRow("心率")
        self._row_hrv = DataRow("HRV")
        self._row_stress = DataRow("压力")

        for row in [
            self._row_rssi,
            self._row_link,
            self._row_desk,
            self._row_bpm,
            self._row_hrv,
            self._row_stress,
        ]:
            rows_layout.addWidget(row)
        self._rows_scroll.setWidget(rows_host)
        self._rows_scroll.setFixedHeight(214)
        panel_layout.addWidget(self._rows_scroll)

        btn_todo = QPushButton("任务")
        btn_todo.setStyleSheet(PANEL_ACTION_STYLE)
        btn_todo.setFixedHeight(44)
        btn_todo.clicked.connect(self._open_todo)

        btn_rank = QPushButton("排行")
        btn_rank.setStyleSheet(PANEL_ACTION_STYLE)
        btn_rank.setFixedHeight(44)
        btn_rank.clicked.connect(self._open_leaderboard)

        actions_grid = QGridLayout()
        actions_grid.setContentsMargins(0, 10, 0, 2)
        actions_grid.setHorizontalSpacing(10)
        actions_grid.setVerticalSpacing(10)
        actions_grid.addWidget(btn_todo, 0, 0)
        actions_grid.addWidget(btn_rank, 0, 1)
        actions_grid.setColumnStretch(0, 1)
        actions_grid.setColumnStretch(1, 1)
        panel_layout.addLayout(actions_grid)

        root_layout.addWidget(pet_col, 0)
        root_layout.addWidget(self._panel, 1)
        self.setCentralWidget(root)
        self._panel.setVisible(False)
        self._refresh_rows(None, False)

        screen = self.screen() or QGuiApplication.primaryScreen()
        if screen is not None:
            rect = screen.availableGeometry()
            start_x = rect.right() - WINDOW_COLLAPSED_SIZE[0] - 6
            start_y = rect.bottom() - WINDOW_COLLAPSED_SIZE[1] - 6
            self.move(start_x, start_y)
        else:
            self.move(20, 20)
        self._refresh_panel_header()

    def _apply_state(self, state: PetState):
        if state == self._state:
            return
        self._state = state
        self._pet_widget.set_state(state)
        self._refresh_panel_header()

    def _refresh_rows(self, rssi, is_at_desk):
        color_ok = "rgba(255,255,255,0.85)"
        color_mid = "rgba(255,255,255,0.70)"
        color_bad = "#f87171"
        color_present = "#34d399"
        color_away = "#a78bfa"
        if rssi is None:
            self._row_rssi.set_value("--")
            self._row_desk.set_value("--")
        elif rssi == 0.0:
            # HTTP 模式（ESP32-S3/WiFi），无 RSSI
            self._row_rssi.set_value(
                "WiFi在线" if is_at_desk else "WiFi离线",
                color_present if is_at_desk else color_away,
            )
            self._row_desk.set_value(
                "在位" if is_at_desk else "离位",
                color_present if is_at_desk else color_away,
            )
        else:
            color = color_ok if rssi > -55 else (color_mid if rssi > -65 else color_bad)
            self._row_rssi.set_value(f"{rssi:.0f} dBm", color)
            self._row_desk.set_value(
                "在位" if is_at_desk else "离位",
                color_present if is_at_desk else color_away,
            )

        if self._metrics_status == "ready":
            self._row_link.set_value("已接收", color_ok)
        elif self._metrics_status == "warming_up":
            self._row_link.set_value("预热中", color_mid)
        elif self._state == PetState.OFFLINE:
            self._row_link.set_value("离线", color_bad)
        else:
            self._row_link.set_value("等待中", color_mid)

        if self._bpm is not None:
            bpm_color = color_ok if 60 <= self._bpm <= 100 else color_bad
            self._row_bpm.set_value(f"{self._bpm} bpm", bpm_color)
        else:
            self._row_bpm.set_value("--")

        if self._hrv is not None:
            self._row_hrv.set_value(f"{self._hrv:.1f} ms")
        else:
            self._row_hrv.set_value("--")

        if self._squeeze_pressure is not None:
            pressure_color = color_ok if self._squeeze_pressure < 2200 else (color_mid if self._squeeze_pressure < 3200 else color_bad)
            self._row_stress.set_value(f"{self._squeeze_pressure:.0f}", pressure_color)
        elif self._stress:
            color = color_ok if self._stress < 40 else (color_mid if self._stress < 70 else color_bad)
            self._row_stress.set_value(str(self._stress), color)
        else:
            self._row_stress.set_value("--")

        self._refresh_panel_header()

    @pyqtSlot(float, bool)
    def on_ble_data(self, rssi: float, is_at_desk: bool):
        self._rssi = rssi
        # HTTP 模式（rssi=0.0）直接用 is_at_desk；BLE 模式用 RSSI 计算
        if rssi == 0.0:
            new_state = compute_state(None, self._stress, is_at_desk)
        else:
            new_state = compute_state(rssi, self._stress, is_at_desk)
        self._apply_state(new_state)
        self._refresh_rows(rssi, is_at_desk)

    @pyqtSlot()
    def on_device_lost(self):
        self._rssi = None
        self._metrics_status = "offline"
        self._apply_state(PetState.OFFLINE)
        self._refresh_rows(None, False)

    def update_metrics(self, metrics: dict):
        if "metrics_status" in metrics:
            self._metrics_status = metrics.get("metrics_status", "waiting")
        if "bpm" in metrics and metrics.get("bpm") is not None:
            self._bpm = metrics.get("bpm")
        if "hrv" in metrics and metrics.get("hrv") is not None:
            self._hrv = metrics.get("hrv")
        if "squeeze_pressure" in metrics and metrics.get("squeeze_pressure") is not None:
            self._squeeze_pressure = float(metrics.get("squeeze_pressure"))
        if "stress_level" in metrics and metrics.get("stress_level") is not None:
            self._stress = metrics.get("stress_level") or 0
        if "focus" in metrics and metrics.get("focus") is not None:
            self._focus = metrics.get("focus")
        is_at_desk = self._state not in (PetState.OFFLINE, PetState.SLEEP)
        self._refresh_rows(self._rssi, is_at_desk)

    def _set_panel_expanded(self, expanded: bool):
        if expanded == self._panel_expanded:
            return
        old_pos = self.pos()
        self._panel_expanded = expanded
        self._panel.setVisible(expanded)
        target_size = WINDOW_EXPANDED_SIZE if expanded else WINDOW_COLLAPSED_SIZE
        self.setFixedSize(*target_size)
        self.move(old_pos)

    def toggle_panel(self):
        self._set_panel_expanded(not self._panel_expanded)
        if self._panel_expanded:
            is_at_desk = self._state not in (PetState.OFFLINE, PetState.SLEEP)
            self._refresh_rows(self._rssi, is_at_desk)

    def _state_badge_visual(self) -> tuple[str, str]:
        if self._state == PetState.NORMAL:
            return "在位专注", "rgba(255,255,255,0.18)"
        if self._state == PetState.ALERT:
            return "压力预警", "rgba(248,113,113,0.35)"
        if self._state == PetState.SLEEP:
            return "离位休眠", "rgba(255,255,255,0.12)"
        return "设备离线", "rgba(255,255,255,0.10)"

    def _refresh_panel_header(self):
        state_text, state_color = self._state_badge_visual()
        self._panel_badge.setText(state_text)
        self._panel_badge.setStyleSheet(
            "padding: 0 14px; border-radius: 999px; font-size: 11px; "
            "font-weight: 700; color: rgba(250,253,255,0.97); "
            "border: 1px solid rgba(220,232,248,0.17); "
            f"background: {state_color};"
        )

    def _open_device_connect(self):
        try:
            from .device_connect_window import DeviceConnectWindow
        except ImportError:
            from device_connect_window import DeviceConnectWindow
        if not hasattr(self, "_device_win") or self._device_win is None:
            self._device_win = DeviceConnectWindow()
        self._show_aux_window(self._device_win)

    def _open_todo(self):
        try:
            from .todo_window import TodoWindow
        except ImportError:
            from todo_window import TodoWindow
        if not hasattr(self, "_todo_win") or self._todo_win is None:
            self._todo_win = TodoWindow()
        self._show_aux_window(self._todo_win)

    def _open_leaderboard(self):
        try:
            from .leaderboard_window import LeaderboardWindow
        except ImportError:
            from leaderboard_window import LeaderboardWindow
        if not hasattr(self, "_lb_win") or self._lb_win is None:
            self._lb_win = LeaderboardWindow()
        self._show_aux_window(self._lb_win)

    def _open_auth(self):
        try:
            from .auth_window import AuthWindow
        except ImportError:
            from auth_window import AuthWindow
        if not hasattr(self, "_auth_win") or self._auth_win is None:
            self._auth_win = AuthWindow()
        self._show_aux_window(self._auth_win)

    def _show_aux_window(self, win: QWidget):
        # Place auxiliary windows to the left of the panel by default to avoid overlap.
        target_x = self.x() - win.width() - 14
        target_y = self.y() + 8
        screen = self.screen() or QGuiApplication.primaryScreen()
        if screen is not None:
            rect = screen.availableGeometry()
            if target_x < rect.left() + 8:
                target_x = self.x() + self.width() + 14
            target_x = max(rect.left() + 8, min(target_x, rect.right() - win.width() - 8))
            target_y = max(rect.top() + 8, min(target_y, rect.bottom() - win.height() - 8))
        win.move(target_x, target_y)
        win.show()
        win.raise_()
        win.activateWindow()

    def show_pet(self):
        self.show()
        self.raise_()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._press_global_pos = event.globalPosition().toPoint()
            self._press_button = event.button()
            self._is_dragging = False
            pos = event.position().toPoint()
            self._press_in_pet = (
                self._pet_hitbox.geometry().contains(pos)
                or (not self._panel_expanded and pos.y() <= self._pet_hitbox.height() + 6)
            )

    def mouseMoveEvent(self, event):
        if self._press_button == Qt.MouseButton.LeftButton and event.buttons() & Qt.MouseButton.LeftButton:
            if (event.globalPosition().toPoint() - self._press_global_pos).manhattanLength() > 8:
                self._is_dragging = True
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        if self._press_in_pet and not self._is_dragging:
            if self._press_button == Qt.MouseButton.LeftButton and event.button() == Qt.MouseButton.LeftButton:
                self.toggle_panel()
        self._press_in_pet = False
        self._is_dragging = False
        self._press_button = None
