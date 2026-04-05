"""
Leaderboard window
- Ranking by today's focus minutes
- Refined visual hierarchy to match desktop pet style
"""

from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

WINDOW_STYLE = """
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

RANK_BADGE = ["TOP1", "TOP2", "TOP3"]

# 示例数据（后续可替换成 Supabase 查询结果）
SAMPLE_DATA = [
    {"name": "你", "minutes": 142, "focus": 78},
    {"name": "Alice", "minutes": 118, "focus": 65},
    {"name": "Bob", "minutes": 95, "focus": 71},
    {"name": "Carol", "minutes": 60, "focus": 55},
    {"name": "Dave", "minutes": 32, "focus": 48},
]


class RankRow(QWidget):
    def __init__(self, rank: int, name: str, minutes: int, focus: int, is_self: bool):
        super().__init__()
        self.setObjectName("rankRow")
        bg = "rgba(18,46,86,0.34)" if is_self else "rgba(10,32,68,0.24)"
        self.setStyleSheet(
            f"#rankRow{{background:{bg};border:none;border-radius:6px;}}"
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(8)

        medal = RANK_BADGE[rank] if rank < 3 else f"NO.{rank + 1}"
        rank_lbl = QLabel(medal)
        rank_lbl.setFixedWidth(44)
        rank_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rank_lbl.setStyleSheet(
            "font-size: 10px; color: rgba(240,248,255,0.92); "
            "background: rgba(84,145,188,0.34); border-radius: 4px; padding: 1px 4px;"
        )

        name_lbl = QLabel(name)
        name_lbl.setStyleSheet(
            f"color: {'rgba(246,252,255,0.96)' if is_self else 'rgba(240,248,255,0.88)'};"
            "font-size: 13px; font-weight: 500; background: transparent;"
        )

        mins_lbl = QLabel(f"{minutes} 分钟")
        mins_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        mins_lbl.setStyleSheet("color: rgba(240,248,255,0.86); font-size: 12px; background: transparent;")

        focus_lbl = QLabel(f"专注 {focus}")
        focus_lbl.setFixedWidth(62)
        focus_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        color = "rgba(246,252,255,0.95)" if focus >= 70 else ("rgba(240,248,255,0.88)" if focus >= 50 else "rgba(255,176,176,1)")
        focus_lbl.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: 600; background: transparent;")

        layout.addWidget(rank_lbl)
        layout.addWidget(name_lbl, 1)
        layout.addWidget(mins_lbl)
        layout.addWidget(focus_lbl)


class LeaderboardWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("排行榜")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Window
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(428, 372)
        self._drag_pos = None
        self._init_ui()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh)
        self._timer.start(60_000)

    def _init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        root = QWidget()
        root.setObjectName("root")
        root.setStyleSheet(WINDOW_STYLE)
        outer.addWidget(root)

        self._layout = QVBoxLayout(root)
        self._layout.setContentsMargins(14, 12, 14, 12)
        self._layout.setSpacing(6)
        self._build()

    def _build(self):
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        title_row = QHBoxLayout()
        title = QLabel("专注排行")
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
        self._layout.addLayout(title_row)

        data = self._fetch_data()
        for i, row in enumerate(data):
            self._layout.addWidget(
                RankRow(
                    rank=i,
                    name=row["name"],
                    minutes=row["minutes"],
                    focus=row["focus"],
                    is_self=(row["name"] == "你"),
                )
            )
        self._layout.addStretch()

        ts = QLabel(f"刷新于 {datetime.now().strftime('%H:%M')}")
        ts.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ts.setStyleSheet("color:rgba(240,248,255,0.82); font-size:12px; background:transparent;")
        self._layout.addWidget(ts)

    def _fetch_data(self):
        # TODO: 接 Supabase 查询 focus_daily_ranking
        return SAMPLE_DATA

    def _refresh(self):
        self._build()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
