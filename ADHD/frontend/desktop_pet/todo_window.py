"""
To Do List window
- Unified premium visual style with the desktop pet panels
- Add / complete / delete todos
- Persist data in local JSON
"""

from __future__ import annotations

import json
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

DATA_FILE = Path.home() / ".adhd_todos.json"

WINDOW_STYLE = """
    QWidget#root {
        background: qlineargradient(
            x1: 0, y1: 0, x2: 1, y2: 1,
            stop: 0 rgba(54, 108, 172, 238),
            stop: 0.55 rgba(58, 126, 168, 232),
            stop: 1 rgba(94, 120, 170, 224)
        );
        border-radius: 12px;
        border: 1px solid rgba(220, 232, 248, 0.24);
    }
"""

ITEM_STYLE = """
    QWidget#todoItem {
        background: rgba(8, 18, 40, 0.24);
        border: none;
        border-radius: 6px;
    }
    QCheckBox {
        color: rgba(255,255,255,0.85);
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
        font-size: 13px;
        spacing: 8px;
        background: transparent;
    }
    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border-radius: 8px;
        border: none;
        background: rgba(255,255,255,0.12);
    }
    QCheckBox::indicator:checked {
        background: rgba(73, 157, 255, 0.72);
    }
"""

INPUT_STYLE = """
    QLineEdit {
        background: rgba(8, 18, 40, 0.30);
        border: none;
        border-radius: 6px;
        color: rgba(255,255,255,0.85);
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
        font-size: 13px;
        padding: 0 14px;
    }
    QLineEdit:focus {
        background: rgba(8, 18, 40, 0.44);
    }
"""

BTN_ADD_STYLE = """
    QPushButton {
        background: qlineargradient(
            x1: 0, y1: 0, x2: 1, y2: 1,
            stop: 0 rgba(66, 128, 198, 0.48),
            stop: 1 rgba(74, 138, 188, 0.42)
        );
        border: none;
        border-radius: 6px;
        color: rgba(255,255,255,0.85);
        font-size: 15px;
        font-weight: 400;
        padding: 0;
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
    }
    QPushButton:hover {
        background: rgba(30, 70, 118, 0.58);
    }
"""

BTN_DEL_STYLE = """
    QPushButton {
        background: transparent;
        border: none;
        color: rgba(255,255,255,0.40);
        font-size: 14px;
    }
    QPushButton:hover {
        color: rgba(255,255,255,0.70);
    }
"""


class TodoItem(QWidget):
    def __init__(self, text: str, done: bool, on_toggle, on_delete):
        super().__init__()
        self.setObjectName("todoItem")
        self.setStyleSheet(ITEM_STYLE)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 6, 6)
        layout.setSpacing(6)

        self._cb = QCheckBox(text)
        self._cb.setChecked(done)
        self._update_style(done)
        self._cb.toggled.connect(lambda checked: (self._update_style(checked), on_toggle(checked)))

        del_btn = QPushButton("删")
        del_btn.setFixedSize(22, 22)
        del_btn.setStyleSheet(BTN_DEL_STYLE)
        del_btn.clicked.connect(on_delete)

        layout.addWidget(self._cb, 1)
        layout.addWidget(del_btn)

    def _update_style(self, done: bool):
        color = "rgba(193,222,255,0.82)" if done else "rgba(246,252,255,0.94)"
        deco = "line-through" if done else "none"
        self._cb.setStyleSheet(
            ITEM_STYLE
            + f"QCheckBox {{ color: {color}; text-decoration: {deco}; }}"
        )


class TodoWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("To Do List")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Window
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(428)

        self._todos: list[dict] = []
        self._drag_pos = None
        self._load()
        self._init_ui()

    def _init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        root = QWidget()
        root.setObjectName("root")
        root.setStyleSheet(WINDOW_STYLE)
        outer.addWidget(root)

        layout = QVBoxLayout(root)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(7)

        title_row = QHBoxLayout()
        title = QLabel("任务列表")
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

        self._stats_lbl = QLabel("")
        self._stats_lbl.setStyleSheet(
            "color: rgba(240,248,255,0.86); font-size: 13px; background: transparent;"
        )
        layout.addWidget(self._stats_lbl)

        self._list_layout = QVBoxLayout()
        self._list_layout.setSpacing(6)
        layout.addLayout(self._list_layout)

        self._empty_lbl = QLabel("还没有任务，先加一个最小动作")
        self._empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_lbl.setStyleSheet(
            "color: rgba(240,248,255,0.82); font-size: 13px; background: transparent; padding: 8px 0;"
        )
        layout.addWidget(self._empty_lbl)

        input_row = QHBoxLayout()
        input_row.setSpacing(6)
        self._input = QLineEdit()
        self._input.setPlaceholderText("输入新任务，按回车添加")
        self._input.setStyleSheet(INPUT_STYLE)
        self._input.setFixedHeight(40)
        self._input.returnPressed.connect(self._add_todo)
        add_btn = QPushButton("+")
        add_btn.setFixedSize(40, 40)
        add_btn.setStyleSheet(BTN_ADD_STYLE)
        add_btn.clicked.connect(self._add_todo)
        input_row.addWidget(self._input, 1)
        input_row.addWidget(add_btn)
        layout.addLayout(input_row)

        self._rebuild_list()

    def _rebuild_list(self):
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for i, todo in enumerate(self._todos):
            idx = i

            def make_toggle(j):
                def toggle(checked):
                    self._todos[j]["done"] = checked
                    self._save()
                    self._refresh_stats()
                return toggle

            def make_delete(j):
                def delete():
                    self._todos.pop(j)
                    self._save()
                    self._rebuild_list()
                return delete

            item = TodoItem(todo["text"], todo["done"], make_toggle(idx), make_delete(idx))
            self._list_layout.addWidget(item)

        self._refresh_stats()
        self._empty_lbl.setVisible(len(self._todos) == 0)
        self._resize()

    def _refresh_stats(self):
        total = len(self._todos)
        done = sum(1 for x in self._todos if x.get("done"))
        if total == 0:
            self._stats_lbl.setText("0 项任务")
        else:
            self._stats_lbl.setText(f"已完成 {done}/{total}")

    def _resize(self):
        n = len(self._todos)
        h = 192 + n * 42
        self.setFixedHeight(max(210, min(560, h)))

    def _add_todo(self):
        text = self._input.text().strip()
        if not text:
            return
        self._todos.append({"text": text, "done": False})
        self._input.clear()
        self._save()
        self._rebuild_list()

    def _load(self):
        try:
            self._todos = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            self._todos = []

    def _save(self):
        try:
            DATA_FILE.write_text(
                json.dumps(self._todos, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
