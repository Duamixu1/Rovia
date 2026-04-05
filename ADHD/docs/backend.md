# 后端文档

## 1. 对应需求

本次后端实现对应你的 5 条要求：

1. 双蓝牙接入（手环 + 捏捏）+ RSSI 低于 `-60` 回写提醒。
2. 手环心理数据接入并做 HRV 算法处理。
3. 捏捏压力数据接入并做桌面展示前的数据处理。
4. Todo / HRV / 压力同步到 Supabase。
5. 支持多用户专注排行数据。

## 2. 新增代码结构

```text
backend/
  gateway/
    algorithms.py
    config.py
    dual_ble_gateway.py
    service.py
    run_service.py
  supabase/
    client.py
    repository.py
    migrations/
      20260404_0001_core_schema.sql
      20260404_0002_focus_ranking.sql
    scripts/
      enable_rls.sql
```

## 3. 核心能力

### 3.1 双 BLE 网关

`backend/gateway/dual_ble_gateway.py` 实现：

- 并行连接手环与捏捏
- 订阅手环 HRV 通知和捏捏压力通知
- 周期扫描手环 RSSI
- 当 RSSI <= `-60` 且过了冷却时间，回写提醒消息到手环特征值

### 3.2 HRV 与压力算法

`backend/gateway/algorithms.py` 提供：

- `compute_rmssd`
- `compute_sdnn`
- `stress_from_rmssd`
- `normalize_pressure`
- `stress_from_pressure`
- `fuse_stress`

### 3.3 Supabase 同步

`backend/supabase/repository.py` 提供：

- `insert_telemetry`：写入 HRV/压力/在位/距离等遥测
- `upsert_todo` / `update_todo` / `delete_todo` / `list_todos`
- `start_focus_session` / `finish_focus_session`
- `get_focus_ranking`

### 3.4 多用户专注排行

`backend/supabase/migrations/20260404_0002_focus_ranking.sql` 创建 `focus_daily_ranking` 视图，按天聚合：

- `day`
- `user_id`
- `focus_minutes`
- `completed_sessions`
- `avg_focus_score`

## 4. 数据库与安全

- 核心表结构迁移：`20260404_0001_core_schema.sql`
- RLS 策略脚本：`scripts/enable_rls.sql`

三张表都按 `auth.uid() = user_id` 做隔离。

## 5. 运行方式

```bash
export SUPABASE_URL=...
export SUPABASE_KEY=...
export ADHD_USER_ID=...
python3 -m backend.gateway.run_service
```

