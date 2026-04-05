# Desktop Pet Menubar Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make the desktop pet run as a background-style macOS companion with a menu bar icon, hidden Dock presence, and a topmost pet window that can be shown or hidden from the menu bar.

**Architecture:** Keep the existing PyQt6 desktop pet app, add a runtime helper for Qt/macOS setup, add a tray controller for menu bar actions, and keep the pet window as a separate floating UI. Minimize risk by preserving the current pet window and BLE logic while only changing app shell behavior.

**Tech Stack:** Python, PyQt6, AppKit, unittest

---

### Task 1: Add runtime helpers

**Files:**
- Create: `frontend/desktop_pet/runtime.py`
- Test: `tests/frontend/desktop_pet/test_runtime.py`

**Step 1: Write failing tests**

Test:
- plugin paths are resolved from the installed PyQt6 package
- environment variables are set to those plugin paths

**Step 2: Run tests to verify red**

Run: `python3 -m unittest tests/frontend/desktop_pet/test_runtime.py -v`

**Step 3: Implement runtime helpers**

Add:
- `qt_plugin_paths()`
- `configure_qt_plugin_paths()`
- `hide_dock_icon_on_macos()`

**Step 4: Run tests to verify green**

Run: `python3 -m unittest tests/frontend/desktop_pet/test_runtime.py -v`

### Task 2: Add tray controller

**Files:**
- Create: `frontend/desktop_pet/tray.py`
- Modify: `frontend/desktop_pet/main.py`

**Step 1: Implement a small tray controller**

Add:
- placeholder menu bar icon
- show/hide pet action
- quit action
- status action

**Step 2: Wire tray controller in app startup**

Keep app alive in background and attach tray lifecycle to the running `QApplication`.

### Task 3: Improve pet window behavior

**Files:**
- Modify: `frontend/desktop_pet/pet_window.py`

**Step 1: Harden screen detection**

Avoid crashes when no active screen is available.

**Step 2: Improve topmost behavior**

Keep existing always-on-top flags and add non-activating behavior suitable for a desktop pet.

### Task 4: Verify behavior manually

**Files:**
- Verify runtime only

**Step 1: Run tests**

Run: `python3 -m unittest tests/frontend/desktop_pet/test_runtime.py -v`

**Step 2: Run the app**

Run: `python3 -m frontend.desktop_pet.main`

**Step 3: Verify**

Confirm:
- menu bar icon appears
- Dock icon is hidden or minimized by accessory activation policy
- pet window can be shown and hidden
- no Qt plugin error appears
