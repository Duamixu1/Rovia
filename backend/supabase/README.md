# Rovia Backend (Supabase)

这个目录是 Rovia 桌宠系统的 Supabase 后端工作区，用来承接桌面端、BLE sidecar 和后续移动端之间的共享数据。

当前它还不是“完整后端实现”，而是一个已经明确了数据模型和联调方向的后端骨架，适合继续往下补 migration、RLS、Realtime 和自动化测试。

## 1. 当前目录结构

```text
backend/supabase/
├── .env.example
├── README.md
├── migrations/        # 预留：SQL migration
├── requirements.txt
├── scripts/           # 预留：部署 / 管理脚本
└── tests/
    └── test_supabase.py
```

## 2. 当前后端职责

Rovia 当前后端主要承接三类数据：

- 生理与空间状态：`telemetry_data`
- Todo 任务列表：`todos`
- 专注会话记录：`focus_sessions`

设计上采用的是：

- Supabase Database：统一状态存储
- Supabase Auth：用户身份与数据隔离
- Supabase Realtime：多端实时同步

## 3. 核心数据表

### `telemetry_data`

用于写入桌面端或 sidecar 上报的实时状态。

| 字段 | 类型 | 说明 |
| :--- | :--- | :--- |
| `id` | int8 / bigint | 主键 |
| `user_id` | uuid | 对应 `auth.users.id` |
| `hrv` | float8 | HRV 数值 |
| `stress_level` | int4 | 压力等级，建议范围 `0-100` |
| `distance_meters` | float8 | 蓝牙距离估算值 |
| `is_at_desk` | bool | 是否在桌前 |
| `created_at` | timestamptz | 记录写入时间 |

### `todos`

用于多端同步 TodoList。

| 字段 | 类型 | 说明 |
| :--- | :--- | :--- |
| `id` | uuid | 主键 |
| `user_id` | uuid | 对应 `auth.users.id` |
| `task_text` | text | 任务文本 |
| `is_completed` | bool | 是否完成 |
| `priority` | int2 | 优先级 |

### `focus_sessions`

用于记录专注开始、进行中、完成、中断等状态。

| 字段 | 类型 | 说明 |
| :--- | :--- | :--- |
| `id` | uuid | 主键 |
| `user_id` | uuid | 对应 `auth.users.id` |
| `start_time` | timestamptz | 会话开始时间 |
| `duration` | int4 | 预计专注时长，单位分钟 |
| `status` | text | `running / completed / canceled` |

## 4. 本地联调准备

### 4.1 创建环境变量

先复制模板：

```bash
cp backend/supabase/.env.example backend/supabase/.env
```

然后填写这些字段：

```env
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
TEST_USER_ID=
TEST_USER_EMAIL=
TEST_USER_PASSWORD=
```

推荐约定：

- 普通用户态联调：填写 `SUPABASE_URL`、`SUPABASE_ANON_KEY`、`TEST_USER_ID`
- 如果表开启了严格 RLS：再补 `TEST_USER_EMAIL` 和 `TEST_USER_PASSWORD`
- 如果做管理或初始化脚本：使用 `SUPABASE_SERVICE_ROLE_KEY`

### 4.2 安装依赖

建议使用单独虚拟环境：

```bash
cd backend/supabase
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 5. 运行 Supabase 冒烟测试

当前测试脚本在：

- [tests/test_supabase.py](/Users/zhangjiayi/.codex/webped/backend/supabase/tests/test_supabase.py)

它会读取 `backend/supabase/.env`，并向指定表插入一条模拟数据，用来验证最基本的写入链路是否通。

### 测试单张表

```bash
cd backend/supabase
python tests/test_supabase.py --table telemetry_data
python tests/test_supabase.py --table todos
python tests/test_supabase.py --table focus_sessions
```

### 一次测试全部核心表

```bash
cd backend/supabase
python tests/test_supabase.py --table all
```

### 当前测试脚本会验证什么

- Supabase URL / Key 是否可用
- 指定业务表是否可写
- 用户态或服务态凭证是否满足当前策略

### 当前测试脚本不会验证什么

- Realtime 订阅是否正常
- RLS 是否覆盖所有边界情况
- 多端事件顺序是否正确
- 数据清洗、聚合、分析逻辑

## 6. Realtime 配置提醒

需要在 Supabase Dashboard 中确认 `supabase_realtime` publication 已勾选：

- `telemetry_data`
- `todos`
- `focus_sessions`

否则即使数据库写入成功，桌面端和手机端也可能收不到实时更新。

## 7. RLS 安全约定

这个项目的数据默认应该按用户隔离。最基本的约束是：

```sql
auth.uid() = user_id
```

最小可用策略建议：

- `SELECT`：只允许读取自己的数据
- `INSERT`：只允许写入自己的 `user_id`
- `UPDATE`：只允许更新自己的记录
- `DELETE`：只允许删除自己的记录

示例：

```sql
CREATE POLICY "telemetry individual access"
ON public.telemetry_data
FOR ALL
USING (auth.uid() = user_id)
WITH CHECK (auth.uid() = user_id);
```

## 8. 当前状态与下一步建议

目前这个目录已经具备：

- 环境变量模板
- Python 依赖定义
- 基础写入测试脚本
- 文档化的数据模型方向

但还缺这些关键部分：

- SQL migration
- 完整 RLS policy 文件
- Realtime 初始化脚本
- 自动化测试用例
- 面向桌面端 / sidecar 的正式同步脚本

推荐后续顺序：

1. 先把三张核心表 migration 固化。
2. 再补 RLS policy 和 publication 配置。
3. 然后让桌面端与 sidecar 对接真实 Supabase。
4. 最后补 Realtime 与集成测试。
