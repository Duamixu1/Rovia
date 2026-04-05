const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("rovia", {
  getState: () => ipcRenderer.invoke("rovia:get-state"),
  getPetBounds: () => ipcRenderer.invoke("rovia:get-pet-bounds"),
  togglePanel: () => ipcRenderer.invoke("rovia:toggle-panel"),
  signIn: (email, password) =>
    ipcRenderer.invoke("rovia:sign-in", {
      email,
      password
    }),
  signUp: (email, password) =>
    ipcRenderer.invoke("rovia:sign-up", {
      email,
      password
    }),
  enterDemoMode: () => ipcRenderer.invoke("rovia:enter-demo"),
  exitDemoMode: () => ipcRenderer.invoke("rovia:exit-demo"),
  signOut: () => ipcRenderer.invoke("rovia:sign-out"),
  startFocus: (triggerSource = "desktop") =>
    ipcRenderer.invoke("rovia:action", "start-focus", {
      triggerSource
    }),
  endFocus: () => ipcRenderer.invoke("rovia:action", "end-focus"),
  restartFocus: () => ipcRenderer.invoke("rovia:action", "restart-focus"),
  acknowledgeCompleted: () =>
    ipcRenderer.invoke("rovia:action", "acknowledge-completed"),
  setPhysioState: (payload) =>
    ipcRenderer.invoke("rovia:action", "set-physio", payload),
  setPresenceState: (presenceState) =>
    ipcRenderer.invoke("rovia:action", "set-presence", {
      presenceState
    }),
  toggleSound: () => ipcRenderer.invoke("rovia:action", "toggle-sound"),
  setCameraEnabled: (cameraEnabled) =>
    ipcRenderer.invoke("rovia:action", "set-camera-enabled", {
      cameraEnabled
    }),
  createTodo: (payload, tag = "general") =>
    ipcRenderer.invoke(
      "rovia:action",
      "create-todo",
      typeof payload === "object" && payload !== null
        ? payload
        : {
            title: payload,
            tag
          }
    ),
  updateTodoTitle: (todoId, title) =>
    ipcRenderer.invoke("rovia:action", "update-todo", {
      todoId,
      title
    }),
  updateTodoTag: (todoId, tag) =>
    ipcRenderer.invoke("rovia:action", "update-todo-tag", {
      todoId,
      tag
    }),
  setActiveTodo: (todoId) =>
    ipcRenderer.invoke("rovia:action", "set-active-todo", {
      todoId
    }),
  markTodoDone: (todoId) =>
    ipcRenderer.invoke("rovia:action", "mark-todo-done", {
      todoId
    }),
  movePetWindow: (x, y) =>
    ipcRenderer.invoke("rovia:action", "move-pet", {
      x,
      y
    }),
  recenterPet: () => ipcRenderer.invoke("rovia:action", "recenter-pet"),
  quitApp: () => ipcRenderer.invoke("rovia:action", "quit-app"),
  openPanelTab: (tab) => ipcRenderer.invoke("rovia:open-panel-tab", tab),
  getDevicesStatus: () => ipcRenderer.invoke("rovia:backend", "devices-status"),
  getDevicesConfig: () => ipcRenderer.invoke("rovia:backend", "devices-config"),
  scanDevices: (timeout = 5) =>
    ipcRenderer.invoke("rovia:backend", "devices-scan", {
      timeout
    }),
  configureDevices: (payload) =>
    ipcRenderer.invoke("rovia:backend", "devices-configure", payload),
  disconnectDevice: (deviceType = "all") =>
    ipcRenderer.invoke("rovia:backend", "devices-disconnect", {
      deviceType
    }),
  reconnectDevice: (deviceType = "all") =>
    ipcRenderer.invoke("rovia:backend", "devices-reconnect", {
      deviceType
    }),
  getBackendTelemetry: () => ipcRenderer.invoke("rovia:backend", "telemetry-latest"),
  onLocaleChange: (callback) => {
    const listener = (_event, locale) => callback(locale);
    ipcRenderer.on("rovia:locale", listener);
    return () => ipcRenderer.removeListener("rovia:locale", listener);
  },
  onOpenPanelTab: (callback) => {
    const listener = (_event, tab) => callback(tab);
    ipcRenderer.on("rovia:open-panel-tab", listener);
    return () => ipcRenderer.removeListener("rovia:open-panel-tab", listener);
  },
  onStateUpdate: (callback) => {
    const listener = (_event, state) => callback(state);
    ipcRenderer.on("rovia:state", listener);
    return () => ipcRenderer.removeListener("rovia:state", listener);
  }
});
