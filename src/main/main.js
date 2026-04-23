const fs = require("fs");
const path = require("path");
const {
  app,
  BrowserWindow,
  ipcMain,
  Menu,
  Tray,
  nativeImage,
  screen
} = require("electron");

let mainWindow = null;
let taskPanelWindow = null;
let tray = null;
let isQuitting = false;
let taskStorePath = "";

const PET_WINDOW_WIDTH = 180;
const PET_WINDOW_HEIGHT = 228;
const PANEL_WIDTH = 388;
const PANEL_HEIGHT = 620;
const CALENDAR_PANEL_WIDTH = 920;
const CALENDAR_PANEL_HEIGHT = 760;
const DEFAULT_TASK_CATEGORY = "未分类";
const DEFAULT_TASK_STATUS = "未开始";
const DEFAULT_TASK_PRIORITY = "普通";
const TASK_STORE_SCHEMA_VERSION = 1;

function formatDateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function addDays(date, days) {
  const next = new Date(date);
  next.setDate(next.getDate() + days);
  return next;
}

const tasks = [];

function getTodayKey() {
  return formatDateKey(new Date());
}

function createTaskId() {
  return `task-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`;
}

function createDefaultTasks() {
  const now = Date.now();
  const todayKey = getTodayKey();
  const tomorrowKey = formatDateKey(addDays(new Date(), 1));

  return [
    {
      id: "task-1",
      title: "毕业论文初稿",
      category: "深度思考",
      status: "进行中",
      priority: "高",
      dueDate: todayKey,
      dateKey: todayKey,
      timeLabel: "19:30",
      summary: "整理文献综述结构，完成 1.2 节的修改。",
      checklist: [
        { id: "task-1-sub-1", text: "补三篇参考文献", done: true },
        { id: "task-1-sub-2", text: "重写研究问题描述", done: false }
      ],
      updatedAt: now - 1000 * 60 * 12
    },
    {
      id: "task-2",
      title: "修改简历项目经历",
      category: "沟通整理",
      status: "未开始",
      priority: "普通",
      dueDate: todayKey,
      dateKey: todayKey,
      timeLabel: "",
      summary: "把最近一段经历改成结果导向的表达。",
      checklist: [{ id: "task-2-sub-1", text: "补关键数据结果", done: false }],
      updatedAt: now - 1000 * 60 * 55
    },
    {
      id: "task-3",
      title: "新产品运营设计草图",
      category: "创意设计",
      status: "未开始",
      priority: "高",
      dueDate: tomorrowKey,
      dateKey: tomorrowKey,
      timeLabel: "10:00",
      summary: "先列出拉新、转化、留存三段式框架。",
      checklist: [],
      updatedAt: now - 1000 * 60 * 90
    }
  ];
}

function normalizeChecklist(items, seed = Date.now()) {
  return Array.isArray(items)
    ? items
        .map((item, index) => ({
          id: item?.id || `sub-${seed}-${index}`,
          text: String(item?.text || "").trim(),
          done: Boolean(item?.done)
        }))
        .filter((item) => item.text.length > 0)
    : [];
}

function normalizeTask(task = {}, fallbackDateKey = getTodayKey()) {
  const seed = Date.now();
  const dueDate = String(task.dueDate || task.dateKey || fallbackDateKey).trim() || fallbackDateKey;

  return {
    id: String(task.id || createTaskId()).trim() || createTaskId(),
    title: String(task.title || "未命名任务").trim() || "未命名任务",
    category: String(task.category || DEFAULT_TASK_CATEGORY).trim() || DEFAULT_TASK_CATEGORY,
    status: String(task.status || DEFAULT_TASK_STATUS).trim() || DEFAULT_TASK_STATUS,
    priority: String(task.priority || DEFAULT_TASK_PRIORITY).trim() || DEFAULT_TASK_PRIORITY,
    dueDate,
    dateKey: dueDate,
    timeLabel: String(task.timeLabel || "").trim(),
    summary: String(task.summary || "").trim(),
    checklist: normalizeChecklist(task.checklist, seed),
    updatedAt: Number.isFinite(Number(task.updatedAt)) ? Number(task.updatedAt) : seed
  };
}

function replaceTasks(nextTasks) {
  tasks.splice(0, tasks.length, ...nextTasks.map((task) => normalizeTask(task)));
}

function getTaskStorePath() {
  if (!taskStorePath) {
    taskStorePath = path.join(app.getPath("userData"), "tasks.json");
  }

  return taskStorePath;
}

function saveTasksToDisk() {
  const storePath = getTaskStorePath();
  const payload = {
    schemaVersion: TASK_STORE_SCHEMA_VERSION,
    updatedAt: Date.now(),
    tasks: tasks.map((task) => normalizeTask(task))
  };

  fs.mkdirSync(path.dirname(storePath), { recursive: true });
  fs.writeFileSync(storePath, JSON.stringify(payload, null, 2), "utf8");
}

function loadTasksFromDisk() {
  const storePath = getTaskStorePath();

  if (!fs.existsSync(storePath)) {
    replaceTasks(createDefaultTasks());
    saveTasksToDisk();
    return;
  }

  try {
    const raw = fs.readFileSync(storePath, "utf8");
    const parsed = JSON.parse(raw);
    const storedTasks = Array.isArray(parsed) ? parsed : parsed.tasks;

    if (!Array.isArray(storedTasks)) {
      throw new Error("Invalid task store format");
    }

    replaceTasks(storedTasks);

    if (!parsed.schemaVersion) {
      saveTasksToDisk();
    }
  } catch (error) {
    const backupPath = `${storePath}.corrupt-${Date.now()}`;

    try {
      fs.copyFileSync(storePath, backupPath);
    } catch (_copyError) {
      // Ignore backup errors and still recover with defaults.
    }

    console.error("Failed to load tasks from disk, restoring defaults.", error);
    replaceTasks(createDefaultTasks());
    saveTasksToDisk();
  }
}

function getPetBounds() {
  const { workArea } = screen.getPrimaryDisplay();

  return {
    width: PET_WINDOW_WIDTH,
    height: PET_WINDOW_HEIGHT,
    x: workArea.x + workArea.width - PET_WINDOW_WIDTH - 24,
    y: workArea.y + workArea.height - PET_WINDOW_HEIGHT - 96
  };
}

function positionWindow(window) {
  if (!window || window.isDestroyed()) {
    return;
  }

  const bounds = getPetBounds();
  window.setBounds(bounds);
}

function getTaskPanelBounds() {
  const petBounds = getPetBounds();

  return {
    width: PANEL_WIDTH,
    height: PANEL_HEIGHT,
    x: Math.max(24, petBounds.x - PANEL_WIDTH - 20),
    y: Math.max(24, petBounds.y - PANEL_HEIGHT + PET_WINDOW_HEIGHT)
  };
}

function getCalendarPanelBounds() {
  const { workArea } = screen.getPrimaryDisplay();

  return {
    width: Math.min(CALENDAR_PANEL_WIDTH, workArea.width - 48),
    height: Math.min(CALENDAR_PANEL_HEIGHT, workArea.height - 48),
    x: workArea.x + Math.max(24, Math.round((workArea.width - Math.min(CALENDAR_PANEL_WIDTH, workArea.width - 48)) / 2)),
    y: workArea.y + Math.max(24, Math.round((workArea.height - Math.min(CALENDAR_PANEL_HEIGHT, workArea.height - 48)) / 2))
  };
}

function positionTaskPanel() {
  if (!taskPanelWindow || taskPanelWindow.isDestroyed()) {
    return;
  }

  taskPanelWindow.setBounds(getTaskPanelBounds());
}

function resizeTaskPanelForCalendar(isCalendarOpen) {
  if (!taskPanelWindow || taskPanelWindow.isDestroyed()) {
    return;
  }

  const bounds = isCalendarOpen ? getCalendarPanelBounds() : getTaskPanelBounds();
  taskPanelWindow.setBounds(bounds);
}

function buildTrayIcon() {
  const iconPath = path.join(__dirname, "../assets/roviaicon.png");
  const image = nativeImage.createFromPath(iconPath).resize({
    height: 18,
    quality: "best"
  });

  if (!image.isEmpty()) {
    return image;
  }

  return nativeImage.createEmpty();
}

function showPetWindow() {
  if (!mainWindow || mainWindow.isDestroyed()) {
    createWindow();
    return;
  }

  positionWindow(mainWindow);
  mainWindow.show();
  mainWindow.moveTop();
}

function hidePetWindow() {
  if (!mainWindow || mainWindow.isDestroyed()) {
    return;
  }

  mainWindow.hide();
}

function togglePetWindow() {
  if (!mainWindow || mainWindow.isDestroyed()) {
    createWindow();
    return;
  }

  if (mainWindow.isVisible()) {
    hidePetWindow();
    return;
  }

  showPetWindow();
}

function buildTrayMenu() {
  const isVisible = Boolean(mainWindow && !mainWindow.isDestroyed() && mainWindow.isVisible());

  return Menu.buildFromTemplate([
    {
      label: isVisible ? "隐藏桌宠" : "显示桌宠",
      click: () => {
        togglePetWindow();
      }
    },
    {
      label: "重置位置",
      click: () => {
        showPetWindow();
      }
    },
    { type: "separator" },
    {
      label: "退出",
      click: () => {
        app.quit();
      }
    }
  ]);
}

function refreshTrayMenu() {
  if (!tray) {
    return;
  }

  tray.setContextMenu(buildTrayMenu());
}

function createTray() {
  if (tray) {
    return;
  }

  const trayIcon = buildTrayIcon();
  tray = new Tray(trayIcon);
  tray.setToolTip("Rovia");

  refreshTrayMenu();

  tray.on("click", () => {
    togglePetWindow();
  });

  tray.on("right-click", () => {
    tray.popUpContextMenu(buildTrayMenu());
  });
}

function createWindow() {
  const bounds = getPetBounds();

  mainWindow = new BrowserWindow({
    ...bounds,
    show: false,
    frame: false,
    transparent: true,
    hasShadow: false,
    resizable: false,
    maximizable: false,
    minimizable: false,
    fullscreenable: false,
    skipTaskbar: true,
    alwaysOnTop: true,
    title: "Rovia",
    backgroundColor: "#00000000",
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false
    }
  });

  mainWindow.setAlwaysOnTop(true, "screen-saver");
  mainWindow.setVisibleOnAllWorkspaces(true, {
    visibleOnFullScreen: true
  });

  mainWindow.loadFile(path.join(__dirname, "../renderer/index.html"));

  mainWindow.once("ready-to-show", () => {
    mainWindow.show();
  });

  mainWindow.on("close", (event) => {
    if (isQuitting || process.platform !== "darwin") {
      return;
    }

    event.preventDefault();
    mainWindow.hide();
  });

  mainWindow.on("show", () => {
    refreshTrayMenu();
  });

  mainWindow.on("hide", () => {
    refreshTrayMenu();
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
    refreshTrayMenu();
  });
}

function createTaskPanelWindow() {
  if (taskPanelWindow && !taskPanelWindow.isDestroyed()) {
    return taskPanelWindow;
  }

  taskPanelWindow = new BrowserWindow({
    ...getTaskPanelBounds(),
    show: false,
    frame: false,
    transparent: true,
    hasShadow: false,
    resizable: false,
    minimizable: false,
    maximizable: false,
    fullscreenable: false,
    skipTaskbar: true,
    alwaysOnTop: true,
    title: "Rovia Tasks",
    backgroundColor: "#00000000",
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false
    }
  });

  taskPanelWindow.setAlwaysOnTop(true, "floating");
  taskPanelWindow.loadFile(path.join(__dirname, "../renderer/task-panel.html"));

  taskPanelWindow.on("blur", () => {
    if (!taskPanelWindow || taskPanelWindow.isDestroyed()) {
      return;
    }

    taskPanelWindow.hide();
  });

  taskPanelWindow.on("closed", () => {
    taskPanelWindow = null;
  });

  return taskPanelWindow;
}

function showTaskPanel() {
  const panel = createTaskPanelWindow();
  positionTaskPanel();
  panel.show();
  panel.focus();
}

function toggleTaskPanel() {
  const panel = createTaskPanelWindow();

  if (panel.isVisible()) {
    panel.hide();
    return;
  }

  showTaskPanel();
}

function normalizeTasksForView() {
  return tasks
    .slice()
    .sort((left, right) => {
      if (left.dateKey !== right.dateKey) {
        return left.dateKey.localeCompare(right.dateKey);
      }

      if (left.timeLabel !== right.timeLabel) {
        return left.timeLabel.localeCompare(right.timeLabel);
      }

      return right.updatedAt - left.updatedAt;
    })
    .map((task) => ({
      ...task,
      priority: task.priority || DEFAULT_TASK_PRIORITY,
      dueDate: task.dueDate || task.dateKey || getTodayKey(),
      dateKey: task.dateKey || task.dueDate || getTodayKey(),
      checklist: task.checklist.map((item) => ({ ...item }))
    }));
}

function upsertTask(payload) {
  if (payload.id) {
    const existing = tasks.find((task) => task.id === payload.id);

    if (existing) {
      Object.assign(
        existing,
        normalizeTask(
          {
            ...existing,
            ...payload,
            updatedAt: Date.now()
          },
          getTodayKey()
        )
      );
      saveTasksToDisk();
      return existing;
    }
  }

  const task = normalizeTask(
    {
      ...payload,
      id: payload.id || createTaskId(),
      updatedAt: Date.now()
    },
    getTodayKey()
  );
  tasks.unshift(task);
  saveTasksToDisk();
  return task;
}

app.whenReady().then(() => {
  loadTasksFromDisk();

  if (process.platform === "darwin") {
    app.dock.hide();
  }

  createTray();
  createWindow();
  screen.on("display-metrics-changed", () => {
    positionWindow(mainWindow);
    positionTaskPanel();
  });

  app.on("activate", () => {
    if (!mainWindow || mainWindow.isDestroyed()) {
      createWindow();
      return;
    }

    showPetWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});

app.on("before-quit", () => {
  isQuitting = true;
});

ipcMain.on("app:quit", () => {
  app.quit();
});

ipcMain.on("app:toggle-pet", () => {
  togglePetWindow();
});

ipcMain.on("panel:toggle", () => {
  toggleTaskPanel();
});

ipcMain.on("panel:hide", () => {
  if (!taskPanelWindow || taskPanelWindow.isDestroyed()) {
    return;
  }

  taskPanelWindow.hide();
});

ipcMain.on("panel:set-mode", (_event, mode) => {
  resizeTaskPanelForCalendar(mode === "calendar");
});

ipcMain.handle("tasks:list", async () => {
  return normalizeTasksForView();
});

ipcMain.handle("tasks:save", async (_event, payload) => {
  upsertTask(payload || {});
  return normalizeTasksForView();
});

ipcMain.handle("tasks:delete", async (_event, taskId) => {
  const index = tasks.findIndex((task) => task.id === taskId);

  if (index >= 0) {
    tasks.splice(index, 1);
    saveTasksToDisk();
  }

  return normalizeTasksForView();
});
