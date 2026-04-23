const { ipcRenderer } = require("electron");

const elements = {
  prevDay: document.getElementById("prev-day"),
  nextDay: document.getElementById("next-day"),
  viewLabel: document.getElementById("view-label"),
  viewDate: document.getElementById("view-date"),
  calendarButton: document.getElementById("calendar-button"),
  footerCalendar: document.getElementById("footer-calendar"),
  datePicker: document.getElementById("date-picker"),
  collapsePanel: document.getElementById("collapse-panel"),
  closePanel: document.getElementById("close-panel"),
  quickInput: document.getElementById("quick-input"),
  quickAdd: document.getElementById("quick-add"),
  taskBoardTitle: document.querySelector(".task-board__title"),
  taskCount: document.getElementById("task-count"),
  taskList: document.getElementById("task-list"),
  toggleCompleted: document.getElementById("toggle-completed"),
  openFullApp: document.getElementById("open-full-app"),
  calendarOverlay: document.getElementById("calendar-overlay"),
  calendarMonthLabel: document.getElementById("calendar-month-label"),
  calendarPrevMonth: document.getElementById("calendar-prev-month"),
  calendarToday: document.getElementById("calendar-today"),
  calendarNextMonth: document.getElementById("calendar-next-month"),
  calendarClose: document.getElementById("calendar-close"),
  calendarDays: document.getElementById("calendar-days"),
  editorOverlay: document.getElementById("editor-overlay"),
  closeEditor: document.getElementById("close-editor"),
  editorTitle: document.getElementById("editor-title"),
  taskForm: document.getElementById("task-form"),
  taskId: document.getElementById("task-id"),
  taskCategory: document.getElementById("task-category"),
  taskStatus: document.getElementById("task-status"),
  taskPriority: document.getElementById("task-priority"),
  taskDueDate: document.getElementById("task-due-date"),
  taskTime: document.getElementById("task-time"),
  taskSummary: document.getElementById("task-summary"),
  checklistEditor: document.getElementById("checklist-editor"),
  addChecklistItem: document.getElementById("add-checklist-item"),
  deleteTask: document.getElementById("delete-task")
};

const state = {
  tasks: [],
  selectedDateKey: formatDateKey(new Date()),
  calendarMonthDate: new Date(new Date().getFullYear(), new Date().getMonth(), 1),
  showCompleted: false,
  activeTaskId: null,
  editingTaskId: null
};

function formatDateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function parseDateKey(dateKey) {
  const [year, month, day] = String(dateKey).split("-").map(Number);
  return new Date(year, month - 1, day);
}

function addDays(date, days) {
  const next = new Date(date);
  next.setDate(next.getDate() + days);
  return next;
}

function isSameDay(left, right) {
  return formatDateKey(left) === formatDateKey(right);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function makeChecklistItem(item = {}) {
  return {
    id: item.id || `sub-${Date.now()}-${Math.random().toString(16).slice(2, 7)}`,
    text: item.text || "",
    done: Boolean(item.done)
  };
}

function normalizeTimeLabel(value) {
  const input = String(value || "").trim();

  if (!input) {
    return "";
  }

  const match = input.match(/^(\d{1,2})(?::|点|时)?(\d{1,2})?$/);

  if (!match) {
    return input;
  }

  const hour = Math.max(0, Math.min(23, Number(match[1])));
  const minute = Math.max(0, Math.min(59, Number(match[2] || 0)));

  return `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
}

function getTodayDate() {
  return new Date();
}

function getViewLabel() {
  const selected = parseDateKey(state.selectedDateKey);
  const today = getTodayDate();
  const tomorrow = addDays(today, 1);

  if (isSameDay(selected, today)) {
    return "Today";
  }

  if (isSameDay(selected, tomorrow)) {
    return "Tomorrow";
  }

  return selected.toLocaleDateString("en-US", { weekday: "short" });
}

function getBoardTitle() {
  const selected = parseDateKey(state.selectedDateKey);
  const today = getTodayDate();
  const tomorrow = addDays(today, 1);

  if (isSameDay(selected, today)) {
    return "今日任务";
  }

  if (isSameDay(selected, tomorrow)) {
    return "明日任务";
  }

  return "当日任务";
}

function getTasksForSelectedDate() {
  return state.tasks
    .filter((task) => getTaskDateKey(task) === state.selectedDateKey)
    .filter((task) => state.showCompleted || task.status !== "已完成")
    .sort((left, right) => {
      if (left.status === "已完成" && right.status !== "已完成") {
        return 1;
      }

      if (left.status !== "已完成" && right.status === "已完成") {
        return -1;
      }

      const leftTime = left.timeLabel || "99:99";
      const rightTime = right.timeLabel || "99:99";

      if (leftTime !== rightTime) {
        return leftTime.localeCompare(rightTime);
      }

      return right.updatedAt - left.updatedAt;
    });
}

function getTaskDateKey(task) {
  return task.dueDate || task.dateKey || state.selectedDateKey;
}

function getTaskTimeLabel(task) {
  return task.timeLabel || "无时间";
}

function getMonthStart(date) {
  return new Date(date.getFullYear(), date.getMonth(), 1);
}

function getTasksByDateKey(dateKey) {
  return state.tasks
    .filter((task) => getTaskDateKey(task) === dateKey)
    .sort((left, right) => {
      const leftTime = left.timeLabel || "99:99";
      const rightTime = right.timeLabel || "99:99";
      return leftTime.localeCompare(rightTime);
    });
}

function collectChecklist() {
  return Array.from(elements.checklistEditor.querySelectorAll(".checklist-row")).map((row) => ({
    id: row.dataset.id,
    text: row.querySelector('input[type="text"]').value,
    done: row.querySelector('input[type="checkbox"]').checked
  }));
}

function renderChecklist(items) {
  elements.checklistEditor.innerHTML = "";

  items.forEach((item) => {
    const row = document.createElement("div");
    row.className = "checklist-row";
    row.dataset.id = item.id;

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = item.done;

    const input = document.createElement("input");
    input.type = "text";
    input.value = item.text;
    input.placeholder = "写下一个子任务";

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "ghost-button";
    remove.textContent = "−";
    remove.addEventListener("click", () => {
      row.remove();
    });

    row.append(checkbox, input, remove);
    elements.checklistEditor.appendChild(row);
  });
}

function renderViewHeader() {
  const selected = parseDateKey(state.selectedDateKey);
  elements.viewLabel.textContent = getViewLabel();
  elements.viewDate.textContent = selected.toLocaleDateString("en-US", {
    month: "2-digit",
    day: "2-digit"
  });
  elements.datePicker.value = state.selectedDateKey;
  elements.taskBoardTitle.textContent = getBoardTitle();
  elements.toggleCompleted.textContent = state.showCompleted ? "隐藏已完成" : "查看已完成";
}

function renderTaskList() {
  const visibleTasks = getTasksForSelectedDate();
  const completedCount = state.tasks.filter(
    (task) => getTaskDateKey(task) === state.selectedDateKey && task.status === "已完成"
  ).length;

  elements.taskCount.textContent = `${visibleTasks.length} 项${
    completedCount ? ` · ${completedCount} 完成` : ""
  }`;

  if (visibleTasks.length === 0) {
    elements.taskList.innerHTML =
      '<div class="empty-state">这里还没有任务，试试在上面快速输入一条。</div>';
    return;
  }

  elements.taskList.innerHTML = "";

  visibleTasks.forEach((task) => {
    const finishedSubtasks = task.checklist.filter((item) => item.done).length;
    const taskItem = document.createElement("article");
    taskItem.className = `task-item${task.status === "已完成" ? " is-completed" : ""}`;
    taskItem.innerHTML = `
      <input class="task-item__checkbox" type="checkbox" ${
        task.status === "已完成" ? "checked" : ""
      } />
      <div class="task-item__content">
        <div class="task-item__main">
          <div class="task-item__title">${escapeHtml(task.title)}</div>
          <div class="task-item__time">${escapeHtml(getTaskTimeLabel(task))}</div>
        </div>
        <div class="task-item__meta">
          <span class="task-item__priority">${escapeHtml(task.priority || "普通")}</span>
          ${
            task.checklist.length
              ? `<span class="task-item__subtask">${finishedSubtasks}/${task.checklist.length} 子任务</span>`
              : '<span class="task-item__subtask">无子任务</span>'
          }
          <span>${escapeHtml(task.category)}</span>
        </div>
      </div>
      <div class="task-item__actions">
        <button class="task-item__action" type="button" data-action="edit">编辑</button>
        <button class="task-item__action task-item__action--danger" type="button" data-action="delete">删除</button>
      </div>
    `;

    const checkbox = taskItem.querySelector(".task-item__checkbox");
    const content = taskItem.querySelector(".task-item__content");
    const editButton = taskItem.querySelector('[data-action="edit"]');
    const deleteButton = taskItem.querySelector('[data-action="delete"]');

    checkbox.addEventListener("change", async () => {
      const nextStatus = checkbox.checked ? "已完成" : task.status === "已完成" ? "进行中" : task.status;
      await saveTask({
        ...task,
        status: nextStatus
      });
    });

    content.addEventListener("click", () => {
      openEditor(task.id);
    });

    editButton.addEventListener("click", () => {
      openEditor(task.id);
    });

    deleteButton.addEventListener("click", async () => {
      state.tasks = await ipcRenderer.invoke("tasks:delete", task.id);

      if (state.activeTaskId === task.id) {
        state.activeTaskId = null;
      }

      if (state.editingTaskId === task.id) {
        closeEditor();
      }

      render();
    });

    elements.taskList.appendChild(taskItem);
  });
}

function openEditor(taskId) {
  const task = state.tasks.find((item) => item.id === taskId);
  state.activeTaskId = task?.id || null;
  state.editingTaskId = task?.id || null;

  elements.taskId.value = task?.id || "";
  elements.taskCategory.value = task?.category || "未分类";
  elements.taskStatus.value = task?.status || "未开始";
  elements.taskPriority.value = task?.priority || "普通";
  elements.taskDueDate.value = getTaskDateKey(task || {}) || state.selectedDateKey;
  elements.taskTime.value = normalizeTimeLabel(task?.timeLabel || "");
  elements.taskSummary.value = task?.summary || "";
  elements.editorTitle.textContent = task ? task.title : "新任务";
  renderChecklist(task?.checklist?.length ? task.checklist : [makeChecklistItem()]);
  elements.deleteTask.hidden = !task;
  elements.editorOverlay.classList.remove("is-hidden");
}

function closeEditor() {
  state.editingTaskId = null;
  elements.editorOverlay.classList.add("is-hidden");
}

function openCalendarOverlay() {
  state.calendarMonthDate = getMonthStart(parseDateKey(state.selectedDateKey));
  ipcRenderer.send("panel:set-mode", "calendar");
  renderCalendarOverlay();
  elements.calendarOverlay.classList.remove("is-hidden");
}

function closeCalendarOverlay() {
  ipcRenderer.send("panel:set-mode", "card");
  elements.calendarOverlay.classList.add("is-hidden");
}

function renderCalendarOverlay() {
  const monthStart = getMonthStart(state.calendarMonthDate);
  const todayKey = formatDateKey(getTodayDate());
  const monthLabel = monthStart.toLocaleDateString("en-US", {
    month: "long",
    year: "numeric"
  });

  elements.calendarMonthLabel.textContent = monthLabel;
  elements.calendarDays.innerHTML = "";

  const gridStart = new Date(monthStart);
  gridStart.setDate(1 - monthStart.getDay());

  for (let index = 0; index < 42; index += 1) {
    const cellDate = addDays(gridStart, index);
    const dateKey = formatDateKey(cellDate);
    const tasksForDay = getTasksByDateKey(dateKey);
    const isOutside = cellDate.getMonth() !== monthStart.getMonth();
    const isSelected = dateKey === state.selectedDateKey;
    const isToday = dateKey === todayKey;

    const day = document.createElement("button");
    day.type = "button";
    day.className = `calendar-day${isOutside ? " is-outside" : ""}${isSelected ? " is-selected" : ""}${isToday ? " is-today" : ""}`;

    const visibleTasks = tasksForDay.slice(0, 3)
      .map((task) => {
        const prefix = task.timeLabel ? `${task.timeLabel} ` : "";
        return `<div class="calendar-day__task">${escapeHtml(`${prefix}${task.title}`)}</div>`;
      })
      .join("");

    const overflowCount = Math.max(0, tasksForDay.length - 3);

    day.innerHTML = `
      <div class="calendar-day__head">
        <div class="calendar-day__number">${cellDate.getDate()}</div>
        <div class="calendar-day__count">${tasksForDay.length ? `${tasksForDay.length} 项` : ""}</div>
      </div>
      <div class="calendar-day__tasks">
        ${visibleTasks}
        ${overflowCount ? `<div class="calendar-day__more">+${overflowCount} more</div>` : ""}
      </div>
    `;

    day.addEventListener("click", () => {
      state.selectedDateKey = dateKey;
      render();
      closeCalendarOverlay();
    });

    elements.calendarDays.appendChild(day);
  }
}

function parseQuickInput(input) {
  const raw = String(input || "").trim();

  if (!raw) {
    return null;
  }

  let dateKey = state.selectedDateKey;
  let dateToken = "";
  let periodHint = "";

  const dateMatch = raw.match(/后天|后晚|明天|明晚|明早|今天|今晚|今早/);
  if (dateMatch) {
    dateToken = dateMatch[0];

    if (dateToken.includes("后")) {
      dateKey = formatDateKey(addDays(getTodayDate(), 2));
    } else if (dateToken.includes("明")) {
      dateKey = formatDateKey(addDays(getTodayDate(), 1));
    } else {
      dateKey = formatDateKey(getTodayDate());
    }

    if (dateToken.includes("晚")) {
      periodHint = "晚上";
    }

    if (dateToken.includes("早")) {
      periodHint = "早上";
    }
  }

  const timeMatch = raw.match(
    /(早上|上午|中午|下午|晚上|晚|凌晨)?\s*(\d{1,2})(?:(?::|点|时)(\d{1,2}))?(半)?/i
  );

  let timeLabel = "";
  let timeToken = "";

  if (timeMatch) {
    timeToken = timeMatch[0];
    const hourValue = Number(timeMatch[2]);
    const minuteValue = timeMatch[4] ? 30 : Number(timeMatch[3] || 0);
    const period = timeMatch[1] || periodHint;
    let hour = hourValue;

    if ((period === "下午" || period === "晚上" || period === "晚") && hour < 12) {
      hour += 12;
    }

    if (period === "中午" && hour < 11) {
      hour += 12;
    }

    if (period === "凌晨" && hour === 12) {
      hour = 0;
    }

    timeLabel = `${String(hour).padStart(2, "0")}:${String(minuteValue).padStart(2, "0")}`;
  }

  const title = raw
    .replace(dateToken, " ")
    .replace(timeToken, " ")
    .replace(/\s+/g, " ")
    .replace(/^[,，。；\s]+|[,，。；\s]+$/g, "");

  return {
    title: title || raw,
    dueDate: dateKey,
    timeLabel
  };
}

async function saveTask(payload) {
  const normalizedTimeLabel = normalizeTimeLabel(payload.timeLabel);
  const normalizedDueDate = payload.dueDate || payload.dateKey || state.selectedDateKey;
  state.tasks = await ipcRenderer.invoke("tasks:save", {
    ...payload,
    dueDate: normalizedDueDate,
    dateKey: normalizedDueDate,
    timeLabel: normalizedTimeLabel
  });

  state.activeTaskId =
    payload.id ||
    state.tasks.find(
      (task) =>
        task.title === payload.title &&
        getTaskDateKey(task) === normalizedDueDate &&
        (task.timeLabel || "") === normalizedTimeLabel
    )?.id ||
    null;

  state.selectedDateKey = normalizedDueDate;

  render();
}

async function createQuickTask() {
  const parsed = parseQuickInput(elements.quickInput.value);

  if (!parsed) {
    return;
  }

  await saveTask({
    title: parsed.title,
    category: "未分类",
    status: "未开始",
    priority: "普通",
    dueDate: parsed.dueDate,
    timeLabel: parsed.timeLabel,
    summary: "",
    checklist: []
  });

  elements.quickInput.value = "";
}

function bindEvents() {
  elements.prevDay.addEventListener("click", () => {
    state.selectedDateKey = formatDateKey(addDays(parseDateKey(state.selectedDateKey), -1));
    render();
  });

  elements.nextDay.addEventListener("click", () => {
    state.selectedDateKey = formatDateKey(addDays(parseDateKey(state.selectedDateKey), 1));
    render();
  });

  const openDatePicker = () => {
    if (typeof elements.datePicker.showPicker === "function") {
      elements.datePicker.showPicker();
      return;
    }

    elements.datePicker.click();
  };

  elements.calendarButton.addEventListener("click", openDatePicker);
  elements.footerCalendar.addEventListener("click", openCalendarOverlay);

  elements.datePicker.addEventListener("change", () => {
    if (!elements.datePicker.value) {
      return;
    }

    state.selectedDateKey = elements.datePicker.value;
    render();
  });

  elements.collapsePanel.addEventListener("click", () => {
    ipcRenderer.send("panel:hide");
  });

  elements.closePanel.addEventListener("click", () => {
    window.close();
  });

  elements.quickAdd.addEventListener("click", () => {
    createQuickTask();
  });
  elements.quickInput.addEventListener("keydown", async (event) => {
    if (event.key !== "Enter") {
      return;
    }

    event.preventDefault();
    await createQuickTask();
  });

  elements.toggleCompleted.addEventListener("click", () => {
    state.showCompleted = !state.showCompleted;
    render();
  });

  elements.openFullApp.addEventListener("click", () => {
    const visibleTasks = getTasksForSelectedDate();
    openEditor(state.activeTaskId || visibleTasks[0]?.id || null);
  });

  elements.calendarPrevMonth.addEventListener("click", () => {
    state.calendarMonthDate = new Date(
      state.calendarMonthDate.getFullYear(),
      state.calendarMonthDate.getMonth() - 1,
      1
    );
    renderCalendarOverlay();
  });

  elements.calendarNextMonth.addEventListener("click", () => {
    state.calendarMonthDate = new Date(
      state.calendarMonthDate.getFullYear(),
      state.calendarMonthDate.getMonth() + 1,
      1
    );
    renderCalendarOverlay();
  });

  elements.calendarToday.addEventListener("click", () => {
    state.selectedDateKey = formatDateKey(getTodayDate());
    state.calendarMonthDate = getMonthStart(getTodayDate());
    render();
    renderCalendarOverlay();
  });

  elements.calendarClose.addEventListener("click", closeCalendarOverlay);
  elements.calendarOverlay
    .querySelector(".calendar-overlay__backdrop")
    .addEventListener("click", closeCalendarOverlay);

  elements.closeEditor.addEventListener("click", closeEditor);
  elements.editorOverlay
    .querySelector(".editor-overlay__backdrop")
    .addEventListener("click", closeEditor);

  elements.addChecklistItem.addEventListener("click", () => {
    const items = collectChecklist();
    items.push(makeChecklistItem());
    renderChecklist(items);
  });

  elements.deleteTask.addEventListener("click", async () => {
    const taskId = elements.taskId.value;

    if (!taskId) {
      closeEditor();
      return;
    }

    state.tasks = await ipcRenderer.invoke("tasks:delete", taskId);
    closeEditor();
    render();
  });

  elements.taskForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const existingTask = state.tasks.find((task) => task.id === elements.taskId.value);

    await saveTask({
      id: elements.taskId.value || undefined,
      title: existingTask?.title || elements.editorTitle.textContent || "未命名任务",
      category: elements.taskCategory.value,
      status: elements.taskStatus.value,
      priority: elements.taskPriority.value,
      dueDate: elements.taskDueDate.value || state.selectedDateKey,
      timeLabel: elements.taskTime.value,
      summary: elements.taskSummary.value,
      checklist: collectChecklist()
    });

    closeEditor();
  });
}

function render() {
  renderViewHeader();
  renderTaskList();

  if (!elements.calendarOverlay.classList.contains("is-hidden")) {
    renderCalendarOverlay();
  }
}

async function init() {
  bindEvents();
  state.tasks = await ipcRenderer.invoke("tasks:list");
  render();
}

init();
