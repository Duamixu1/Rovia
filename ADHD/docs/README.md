# ADHD Companion 项目文档

## 1. 项目闭环

`手环(BLE) + 捏捏(BLE)` -> `电脑后端网关` -> `Supabase` -> `桌面宠物/手机端`

## 2. 文档分区

- `frontend.md`：桌面 UI 与移动端交互
- `backend.md`：双蓝牙网关、算法、Supabase 同步、排行
- `device.md`：手环固件与硬件侧协议

## 3. 当前实现状态（简版）

- 前端：桌面宠物可运行，Todo/排行榜窗口已预留。
- 后端：新增双 BLE 网关、HRV/压力算法、Supabase Repository、SQL migration、RLS 脚本。
- 端侧：手环固件可推送 HRV；捏捏按 BLE 通知协议接入。

## 4. 快速入口

```bash
python3 -m backend.gateway.run_service
python3 -m frontend.desktop_pet.main
```

