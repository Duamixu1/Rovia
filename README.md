# Rovia Desktop Prototype

这是一个可运行的桌宠桌面原型，覆盖了以下 MVP 能力：

- 常驻桌面的桌宠窗口
- 轻量任务面板
- `Ready / Support / Focusing / Away / Completed` 状态机
- 可模拟的生理状态与蓝牙距离输入
- 20 分钟专注会话
- 本地持久化
- 可选 Supabase Todo / 会话同步
- 可选 BLE sidecar WebSocket 接入

## 快速开始

```bash
npm install
npm start
```

## 可选 Supabase 接入

1. 复制环境变量模板：

```bash
cp .env.example .env
```

2. 填入：

- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `ROVIA_USER_ID`（可选，仅用于固定 user_id 的开发模式）

现在面板里支持直接邮箱密码登录。更推荐的方式是：

- 配置 `SUPABASE_URL`
- 配置 `SUPABASE_ANON_KEY`
- 打开面板后使用 Supabase 账号登录

只有在你明确要走固定 `user_id` 调试时，才需要填写 `ROVIA_USER_ID`。

未配置时，应用自动退回本地演示模式，仍然可以完整运行桌宠原型。

## 可选 Sidecar 接入

默认会尝试连接 `ROVIA_SIDECAR_URL`，未连上时不影响应用运行。

当前同时兼容两种 WebSocket 来源：

- 现有 Python sidecar：`ws://127.0.0.1:8765`
- `backend` FastAPI：`ws://127.0.0.1:8000/ws/telemetry`

如果同时配置了 `ADHD_API_URL=http://127.0.0.1:8000`，桌宠还会直接读取：

- `GET /api/telemetry/latest`
- `GET /api/todos`
- `GET /api/focus/sessions`
- `POST /api/todos`
- `PATCH /api/todos/:id`
- `POST /api/focus/start`
- `POST /api/focus/finish`

如果要启用模拟 sidecar：

```bash
cd sidecar
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python gateway.py --simulate
```

如果要改接 `backend`：

```bash
ADHD_API_URL=http://127.0.0.1:8000 \
ROVIA_SIDECAR_URL=ws://127.0.0.1:8000/ws/telemetry \
npm start
```

## 当前原型包含什么

- 桌宠主窗口：显示当前情绪、任务、剩余时间
- 任务面板：管理 Todo、查看状态、触发专注、模拟传感器输入
- 模拟控制：
  - `physioState = ready / strained / unknown`
  - `presenceState = near / far`
  - 模拟手环触发 `enter_task`

## 目录

- `src/main`: Electron 主进程、状态机、存储、Supabase 同步
- `src/renderer`: 桌宠和任务面板界面
- `docs/rovia-technical-plan.md`: 技术方案拆解
