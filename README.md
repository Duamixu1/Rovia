# 灵动浮体

一个用 Electron + Three.js 做的桌面悬浮流体模型原型：

- 透明无边框悬浮窗
- 始终置顶，适合做桌面宠物/氛围组件
- macOS 菜单栏可显示/隐藏桌宠
- 支持拖拽角色互动
- 顶部胶囊可拖动整个窗口

## 运行

```bash
npm install
npm start
```

## 当前实现

- 主进程在 `src/main/main.js`
- 视觉与交互在 `src/renderer/renderer.js`
- UI 样式在 `src/renderer/styles.css`

## 下一步可以继续扩展

- 加表情、眨眼、语音气泡
- 接入 AI 对话或桌面提醒
- 加系统托盘和设置面板
- 做打包发布
