const path = require("path");
const { app, BrowserWindow, ipcMain, screen, session } = require("electron");
const dotenv = require("dotenv");

const { JsonStorage } = require("./storage");
const { SupabaseService } = require("./supabase-service");
const { RoviaStateManager } = require("./state-manager");
const { SidecarClient } = require("./sidecar-client");

dotenv.config();
app.commandLine.appendSwitch("disable-http-cache");

let petWindow = null;
let panelWindow = null;
let stateManager = null;
let sidecarClient = null;
let isQuitting = false;

function snapPetWindowToCorner() {
  if (!petWindow) {
    return;
  }

  const bounds = petWindow.getBounds();
  const display =
    petWindow && !petWindow.isDestroyed()
      ? screen.getDisplayMatching(bounds)
      : screen.getPrimaryDisplay();
  const area = display.workArea;

  const x = area.x + area.width - bounds.width - 22;
  const y = area.y + area.height - bounds.height - 22;
  petWindow.setPosition(Math.round(x), Math.round(y), false);

  if (panelWindow && panelWindow.isVisible()) {
    positionPanelWindow();
  }
}

function createPetWindow() {
  petWindow = new BrowserWindow({
    width: 220,
    height: 250,
    frame: false,
    transparent: true,
    resizable: false,
    hasShadow: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    webPreferences: {
      preload: path.join(__dirname, "..", "preload.js"),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  petWindow.setAlwaysOnTop(true, "screen-saver");
  petWindow.setVisibleOnAllWorkspaces(true, {
    visibleOnFullScreen: true
  });
  petWindow.loadFile(path.join(__dirname, "..", "renderer", "pet.html"), {
    query: {
      v: "20260405-04"
    }
  });
  petWindow.once("ready-to-show", () => {
    snapPetWindowToCorner();
  });

  petWindow.on("move", () => {
    if (panelWindow && panelWindow.isVisible()) {
      positionPanelWindow();
    }
  });

  petWindow.on("closed", () => {
    petWindow = null;
  });
}

function createPanelWindow() {
  panelWindow = new BrowserWindow({
    width: 436,
    height: 760,
    frame: false,
    transparent: true,
    show: false,
    resizable: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    webPreferences: {
      preload: path.join(__dirname, "..", "preload.js"),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  panelWindow.setAlwaysOnTop(true, "floating");
  panelWindow.setVisibleOnAllWorkspaces(true, {
    visibleOnFullScreen: true
  });
  panelWindow.loadFile(path.join(__dirname, "..", "renderer", "panel.html"), {
    query: {
      v: "20260405-11"
    }
  });

  panelWindow.on("blur", () => {
    if (!isQuitting) {
      hidePanel();
    }
  });

  panelWindow.on("close", (event) => {
    if (!isQuitting) {
      event.preventDefault();
      hidePanel();
    }
  });
}

function positionPanelWindow() {
  if (!petWindow || !panelWindow) {
    return;
  }

  const petBounds = petWindow.getBounds();
  const panelBounds = panelWindow.getBounds();
  const display = screen.getDisplayMatching(petBounds);
  const area = display.workArea;

  let x = petBounds.x + petBounds.width + 16;
  const y = Math.min(
    Math.max(area.y + 20, petBounds.y - 24),
    area.y + area.height - panelBounds.height - 20
  );

  if (x + panelBounds.width > area.x + area.width - 20) {
    x = petBounds.x - panelBounds.width - 16;
  }

  x = Math.max(area.x + 20, x);
  panelWindow.setPosition(Math.round(x), Math.round(y), false);
}

function showPanel() {
  if (!panelWindow) {
    return;
  }

  positionPanelWindow();
  panelWindow.show();
  panelWindow.focus();
  stateManager.setPanelOpen(true);
}

function hidePanel() {
  if (!panelWindow) {
    return;
  }

  panelWindow.hide();
  stateManager.setPanelOpen(false);
}

function togglePanel() {
  if (!panelWindow) {
    return;
  }

  if (panelWindow.isVisible()) {
    hidePanel();
  } else {
    showPanel();
  }
}

function bindStateUpdates() {
  stateManager.on("state", (state) => {
    if (petWindow && !petWindow.isDestroyed()) {
      petWindow.webContents.send("rovia:state", state);
    }

    if (panelWindow && !panelWindow.isDestroyed()) {
      panelWindow.webContents.send("rovia:state", state);
    }
  });
}

function registerIpc() {
  ipcMain.handle("rovia:get-state", async () => stateManager.getPublicState());
  ipcMain.handle("rovia:get-pet-bounds", async () =>
    petWindow ? petWindow.getBounds() : null
  );

  ipcMain.handle("rovia:toggle-panel", async () => {
    togglePanel();
    return stateManager.getPublicState();
  });

  ipcMain.handle("rovia:sign-in", async (_event, payload = {}) => {
    await stateManager.signInWithPassword(payload);
    return stateManager.getPublicState();
  });

  ipcMain.handle("rovia:sign-up", async (_event, payload = {}) => {
    return stateManager.signUpWithPassword(payload);
  });

  ipcMain.handle("rovia:enter-demo", async () => {
    await stateManager.enterDemoMode();
    return stateManager.getPublicState();
  });

  ipcMain.handle("rovia:exit-demo", async () => {
    await stateManager.exitDemoMode();
    return stateManager.getPublicState();
  });

  ipcMain.handle("rovia:sign-out", async () => {
    await stateManager.signOut();
    return stateManager.getPublicState();
  });

  ipcMain.handle("rovia:action", async (_event, action, payload = {}) => {
    switch (action) {
      case "start-focus":
        await stateManager.startFocus(payload);
        break;
      case "end-focus":
        await stateManager.endFocusEarly();
        break;
      case "restart-focus":
        await stateManager.restartFocus();
        break;
      case "acknowledge-completed":
        await stateManager.acknowledgeCompleted();
        break;
      case "set-physio":
        await stateManager.setPhysioState(payload);
        break;
      case "set-presence":
        await stateManager.setPresenceState(payload.presenceState);
        break;
      case "toggle-sound":
        await stateManager.toggleSound();
        break;
      case "create-todo":
        await stateManager.createTodo({
          title: payload.title,
          tag: payload.tag
        });
        break;
      case "update-todo":
        await stateManager.updateTodoTitle(payload.todoId, payload.title);
        break;
      case "update-todo-tag":
        await stateManager.updateTodoTag(payload.todoId, payload.tag);
        break;
      case "set-active-todo":
        await stateManager.setActiveTodo(payload.todoId);
        break;
      case "mark-todo-done":
        await stateManager.markTodoDone(payload.todoId);
        break;
      case "quit-app":
        isQuitting = true;
        app.quit();
        break;
      case "recenter-pet":
        snapPetWindowToCorner();
        break;
      case "move-pet":
        if (petWindow && typeof payload.x === "number" && typeof payload.y === "number") {
          petWindow.setPosition(Math.round(payload.x), Math.round(payload.y), false);
        }
        break;
      default:
        break;
    }

    return stateManager.getPublicState();
  });
}

async function bootstrap() {
  await session.defaultSession.clearCache();
  const fallbackUserId =
    process.env.ROVIA_USER_ID && process.env.ROVIA_USER_ID !== "demo-user"
      ? process.env.ROVIA_USER_ID
      : null;
  const storage = new JsonStorage(
    path.join(app.getPath("userData"), "rovia-state.json")
  );
  const authStorage = new JsonStorage(
    path.join(app.getPath("userData"), "rovia-auth.json")
  );
  const supabase = new SupabaseService({
    url: process.env.SUPABASE_URL,
    anonKey: process.env.SUPABASE_ANON_KEY,
    defaultUserId: fallbackUserId,
    authStorage
  });
  await supabase.init();

  stateManager = new RoviaStateManager({
    storage,
    supabase
  });

  await stateManager.init();
  createPetWindow();
  createPanelWindow();
  bindStateUpdates();
  registerIpc();
  sidecarClient = new SidecarClient({
    url: process.env.ROVIA_SIDECAR_URL || "ws://127.0.0.1:8765",
    onEvent: (event) => {
      stateManager.ingestSidecarEvent(event);
    },
    onConnectionChange: (isConnected) => {
      stateManager.setWearableConnection(isConnected);
    }
  });
  sidecarClient.connect();
  stateManager.emitState();
}

app.whenReady().then(async () => {
  if (process.platform === "darwin" && app.dock) {
    app.dock.hide();
  }

  await bootstrap();
});

app.on("before-quit", () => {
  isQuitting = true;
  if (stateManager) {
    stateManager.destroy();
  }
  if (sidecarClient) {
    sidecarClient.destroy();
  }
});

app.on("activate", () => {
  if (petWindow) {
    petWindow.show();
  }
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});
