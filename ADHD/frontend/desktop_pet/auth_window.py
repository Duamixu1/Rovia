"""Account auth window for desktop pet (login + register)."""

from __future__ import annotations

import os
import re

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from supabase import create_client

SUPABASE_URL = os.getenv("SUPABASE_URL", "https://ahfrsxxeogltcujxfmjw.supabase.co")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "sb_publishable_lFBtCL1TQhXmSV1uYGx8bQ_gauJtUQ9")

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

TAB_STYLE = """
    QPushButton {
        border: none;
        border-radius: 6px;
        background: rgba(18, 56, 104, 0.34);
        color: rgba(240,248,255,0.76);
        font-size: 12px;
        padding: 8px 10px;
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
    }
    QPushButton:hover { background: rgba(12,42,80,0.50); }
"""

TAB_ACTIVE_STYLE = """
    QPushButton {
        border: none;
        border-radius: 6px;
        background: rgba(12, 42, 80, 0.58);
        color: rgba(255,255,255,0.96);
        font-size: 12px;
        font-weight: 500;
        padding: 8px 10px;
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
    }
"""

INPUT_STYLE = """
    QLineEdit {
        background: rgba(10, 32, 68, 0.38);
        border: none;
        border-radius: 6px;
        color: rgba(255,255,255,0.85);
        font-size: 13px;
        padding: 0 14px;
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
    }
    QLineEdit:focus {
        background: rgba(10,40,80,0.52);
    }
"""

PRIMARY_BTN_STYLE = """
    QPushButton {
        background: qlineargradient(
            x1: 0, y1: 0, x2: 1, y2: 1,
            stop: 0 rgba(74, 137, 196, 0.46),
            stop: 1 rgba(84, 145, 188, 0.40)
        );
        border: none;
        border-radius: 9px;
        color: rgba(248,253,255,0.96);
        font-size: 13px;
        font-weight: 600;
        padding: 0 12px;
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
    }
    QPushButton:hover {
        background: rgba(34, 74, 120, 0.56);
    }
    QPushButton:disabled {
        background: rgba(8,18,40,0.20);
        color: rgba(240,248,255,0.58);
    }
"""

SECONDARY_BTN_STYLE = """
    QPushButton {
        background: rgba(18,56,104,0.34);
        border: none;
        border-radius: 6px;
        color: rgba(240,248,255,0.84);
        font-size: 12px;
        padding: 0 10px;
        font-family: 'Inter', 'Avenir Next', 'PingFang SC';
    }
    QPushButton:hover { background: rgba(12,42,80,0.50); }
"""


class AuthWindow(QWidget):
    def __init__(self):
        super().__init__()
        self._client = create_client(SUPABASE_URL, SUPABASE_KEY)
        self._mode = "login"
        self._drag_pos = None
        self._is_loading = False
        self._cooldown_seconds = 0
        self._cooldown_timer = QTimer(self)
        self._cooldown_timer.setInterval(1000)
        self._cooldown_timer.timeout.connect(self._tick_cooldown)

        self.setWindowTitle("账号")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Window
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(428, 344)

        self._init_ui()
        self._sync_mode("login")
        self._refresh_user()

    def _init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        root = QWidget()
        root.setObjectName("root")
        root.setStyleSheet(ROOT_STYLE)
        outer.addWidget(root)

        layout = QVBoxLayout(root)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        title_row = QHBoxLayout()
        self._title = QLabel("账号登录")
        self._title.setStyleSheet("color:rgba(240,248,255,0.92); font-size:21px; font-weight:600;")
        close_btn = QPushButton("关闭")
        close_btn.setFixedHeight(28)
        close_btn.setFixedWidth(52)
        close_btn.setStyleSheet(SECONDARY_BTN_STYLE)
        close_btn.clicked.connect(self.hide)
        title_row.addWidget(self._title)
        title_row.addStretch()
        title_row.addWidget(close_btn)
        layout.addLayout(title_row)

        subtitle = QLabel("登录后可同步任务、HRV 和压力数据")
        subtitle.setStyleSheet("color: rgba(240,248,255,0.86); font-size: 13px;")
        layout.addWidget(subtitle)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        self._btn_login_mode = QPushButton("登录")
        self._btn_register_mode = QPushButton("注册")
        self._btn_login_mode.setFixedHeight(40)
        self._btn_register_mode.setFixedHeight(40)
        self._btn_login_mode.clicked.connect(lambda: self._sync_mode("login"))
        self._btn_register_mode.clicked.connect(lambda: self._sync_mode("register"))
        mode_row.addWidget(self._btn_login_mode, 1)
        mode_row.addWidget(self._btn_register_mode, 1)
        layout.addLayout(mode_row)

        self._input_email = QLineEdit()
        self._input_email.setPlaceholderText("邮箱")
        self._input_email.setStyleSheet(INPUT_STYLE)
        self._input_email.setFixedHeight(40)

        self._input_password = QLineEdit()
        self._input_password.setPlaceholderText("密码（至少 6 位）")
        self._input_password.setEchoMode(QLineEdit.EchoMode.Password)
        self._input_password.setStyleSheet(INPUT_STYLE)
        self._input_password.setFixedHeight(40)

        self._input_confirm = QLineEdit()
        self._input_confirm.setPlaceholderText("确认密码")
        self._input_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self._input_confirm.setStyleSheet(INPUT_STYLE)
        self._input_confirm.setFixedHeight(40)

        layout.addWidget(self._input_email)
        layout.addWidget(self._input_password)
        layout.addWidget(self._input_confirm)

        self._submit_btn = QPushButton("登录")
        self._submit_btn.setStyleSheet(PRIMARY_BTN_STYLE)
        self._submit_btn.setFixedHeight(40)
        self._submit_btn.clicked.connect(self._submit)
        layout.addWidget(self._submit_btn)

        self._status = QLabel("")
        self._status.setMinimumHeight(24)
        self._status.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._status.setWordWrap(True)
        self._status.setStyleSheet(
            "color: rgba(240,248,255,0.86); font-size: 13px; "
            "background: transparent; border: none; padding: 0;"
        )
        layout.addWidget(self._status)

        session_row = QHBoxLayout()
        self._user_info = QLabel("当前账号：未登录")
        self._user_info.setStyleSheet("color: rgba(240,248,255,0.84); font-size: 12px;")
        self._logout_btn = QPushButton("退出")
        self._logout_btn.setStyleSheet(SECONDARY_BTN_STYLE)
        self._logout_btn.setFixedHeight(40)
        self._logout_btn.setFixedWidth(64)
        self._logout_btn.clicked.connect(self._logout)
        session_row.addWidget(self._user_info, 1)
        session_row.addWidget(self._logout_btn)
        layout.addLayout(session_row)

    def _set_status(self, text: str, *, is_error: bool = False):
        color = "#ffd0d0" if is_error else "rgba(240,248,255,0.86)"
        self._status.setStyleSheet(
            f"color: {color}; font-size: 13px; "
            "background: transparent; border: none; padding: 0;"
        )
        self._status.setText(text)

    @staticmethod
    def _humanize_error(error_text: str, *, action: str) -> str:
        lowered = error_text.lower()
        if "invalid login credentials" in lowered:
            return "邮箱或密码不正确，请检查后重试。"
        if "email not confirmed" in lowered:
            return "邮箱未验证，请先去邮箱点击确认链接。"
        if "user already registered" in lowered:
            return "该邮箱已注册，请直接登录。"
        if "signup is disabled" in lowered:
            return "当前环境未开启注册，请联系管理员。"
        if "network" in lowered or "timeout" in lowered:
            return "网络连接异常，请稍后重试。"
        short = error_text.strip().replace("\n", " ")
        if len(short) > 88:
            short = short[:88] + "..."
        return f"{action}失败：{short}"

    def _sync_mode(self, mode: str):
        self._mode = mode
        self._btn_login_mode.setStyleSheet(TAB_ACTIVE_STYLE if mode == "login" else TAB_STYLE)
        self._btn_register_mode.setStyleSheet(TAB_ACTIVE_STYLE if mode == "register" else TAB_STYLE)
        is_register = mode == "register"
        self._input_confirm.setVisible(is_register)
        self._title.setText("账号注册" if is_register else "账号登录")
        self._sync_submit_button()
        self._set_status("")

    def _sync_submit_button(self):
        base_text = "注册" if self._mode == "register" else "登录"
        if self._is_loading:
            self._submit_btn.setEnabled(False)
            self._submit_btn.setText("请求处理中...")
            return
        if self._mode == "register" and self._cooldown_seconds > 0:
            self._submit_btn.setEnabled(False)
            self._submit_btn.setText(f"请等待 {self._cooldown_seconds}s")
            return
        self._submit_btn.setEnabled(True)
        self._submit_btn.setText(base_text)

    @staticmethod
    def _extract_retry_seconds(error_text: str) -> int | None:
        match = re.search(r"after\s+(\d+)\s+seconds", error_text)
        if not match:
            return None
        try:
            return int(match.group(1))
        except Exception:
            return None

    def _start_cooldown(self, seconds: int):
        if seconds <= 0:
            return
        self._cooldown_seconds = max(self._cooldown_seconds, seconds)
        self._cooldown_timer.start()
        self._sync_submit_button()

    def _tick_cooldown(self):
        if self._cooldown_seconds <= 0:
            self._cooldown_timer.stop()
            self._sync_submit_button()
            return
        self._cooldown_seconds -= 1
        self._sync_submit_button()

    def _submit(self):
        if self._is_loading:
            return
        if self._mode == "register" and self._cooldown_seconds > 0:
            self._set_status(f"操作太频繁，请 {self._cooldown_seconds} 秒后重试。", is_error=True)
            return

        email = self._input_email.text().strip()
        password = self._input_password.text().strip()
        confirm = self._input_confirm.text().strip()

        if not email or not password:
            self._set_status("请输入邮箱和密码。", is_error=True)
            return
        if len(password) < 6:
            self._set_status("密码至少 6 位。", is_error=True)
            return
        if self._mode == "register" and password != confirm:
            self._set_status("两次输入密码不一致。", is_error=True)
            return

        self._is_loading = True
        self._sync_submit_button()
        try:
            if self._mode == "register":
                self._register(email, password)
            else:
                self._login(email, password)
        finally:
            self._is_loading = False
            self._sync_submit_button()
            self._refresh_user()

    def _register(self, email: str, password: str):
        try:
            data = self._client.auth.sign_up({"email": email, "password": password})
            user = getattr(data, "user", None)
            identities = getattr(user, "identities", None) if user else None
            if user and isinstance(identities, list) and len(identities) == 0:
                self._set_status("该邮箱已注册，请直接登录。", is_error=True)
                return
            self._set_status("注册成功，请前往邮箱确认激活链接。")
        except Exception as exc:
            error_text = str(exc)
            retry_seconds = self._extract_retry_seconds(error_text)
            if retry_seconds is not None:
                self._start_cooldown(retry_seconds)
                self._set_status(f"请求过快，请 {retry_seconds} 秒后再试。", is_error=True)
                return
            self._set_status(self._humanize_error(error_text, action="注册"), is_error=True)

    def _login(self, email: str, password: str):
        try:
            self._client.auth.sign_in_with_password({"email": email, "password": password})
            self._set_status("登录成功，账号已连接。")
        except Exception as exc:
            self._set_status(self._humanize_error(str(exc), action="登录"), is_error=True)

    def _logout(self):
        try:
            self._client.auth.sign_out()
            self._set_status("已退出登录。")
        except Exception as exc:
            self._set_status(self._humanize_error(str(exc), action="退出"), is_error=True)
        finally:
            self._refresh_user()

    def _refresh_user(self):
        try:
            user = self._client.auth.get_user()
            user_obj = getattr(user, "user", None)
            email = getattr(user_obj, "email", None) if user_obj else None
        except Exception:
            email = None
        self._user_info.setText(f"当前账号：{email or '未登录'}")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
