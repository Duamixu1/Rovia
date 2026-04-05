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
  createTodo: (title, tag = "general") =>
    ipcRenderer.invoke("rovia:action", "create-todo", {
      title,
      tag
    }),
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
  onStateUpdate: (callback) => {
    const listener = (_event, state) => callback(state);
    ipcRenderer.on("rovia:state", listener);
    return () => ipcRenderer.removeListener("rovia:state", listener);
  }
});
