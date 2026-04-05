# Project Structure Reorg Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Reorganize the ADHD Companion repository into `frontend`, `backend`, `device`, and `docs` top-level areas without changing runtime behavior.

**Architecture:** Move existing code by responsibility instead of by language or ad hoc prototypes. Keep the desktop pet app intact as a frontend package for now, move desktop BLE utilities under device gateway tooling, move Supabase test code under backend, and archive device-adjacent duplicate files that are not part of the active ADHD path.

**Tech Stack:** Python, PyQt6, Bleak, Supabase Python client, ESP-IDF C firmware, Markdown docs

---

### Task 1: Create target directories

**Files:**
- Create: `frontend/`
- Create: `backend/supabase/tests/`
- Create: `device/desktop_gateway/tools/`
- Create: `device/archive/`

**Step 1: Create the directory tree**

Run: `mkdir -p docs/plans frontend backend/supabase/tests device/desktop_gateway/tools device/archive`

**Step 2: Verify the tree exists**

Run: `find . -maxdepth 3 -type d | sort`

### Task 2: Move the active project folders and loose scripts

**Files:**
- Move: `desktop_pet/` -> `frontend/desktop_pet/`
- Move: `wristband/` -> `device/wristband/`
- Move: `ble_presence.py` -> `device/desktop_gateway/ble_presence.py`
- Move: `ble_distance_test.py` -> `device/desktop_gateway/tools/ble_distance_test.py`
- Move: `test_supabase.py` -> `backend/supabase/tests/test_supabase.py`

**Step 1: Move directories and scripts**

Run non-destructive move commands for each source path.

**Step 2: Verify new locations**

Run: `find frontend backend device -maxdepth 4 -type f | sort`

### Task 3: Archive duplicate device-side files

**Files:**
- Move: `tools_max30102.c` -> `device/archive/tools_max30102.c`
- Move: `tools_max30102.h` -> `device/archive/tools_max30102.h`

**Step 1: Move the duplicate files into archive**

Reason: they duplicate `zclaw/main/tools_max30102.*` and are not in the active ADHD runtime path.

**Step 2: Verify references**

Run: `rg -n "tools_max30102" -S . --glob '!device/archive/**' --glob '!zclaw/build/**'`

### Task 4: Fix Python imports and entrypoint compatibility

**Files:**
- Modify: `frontend/desktop_pet/main.py`

**Step 1: Update imports for package-safe execution**

Change local imports to package-relative imports with a fallback so the file still works when run directly.

**Step 2: Verify syntax**

Run: `python -m py_compile frontend/desktop_pet/main.py frontend/desktop_pet/ble_worker.py frontend/desktop_pet/pet_window.py frontend/desktop_pet/state.py device/desktop_gateway/ble_presence.py device/desktop_gateway/tools/ble_distance_test.py backend/supabase/tests/test_supabase.py`

### Task 5: Update repository docs to match the new structure

**Files:**
- Modify: `docs/README.md`
- Modify: `docs/frontend.md`
- Modify: `docs/backend.md`
- Modify: `docs/device.md`

**Step 1: Rewrite path references**

Update every old path reference to the new directory layout.

**Step 2: Document archived files**

Add the archived `tools_max30102.*` note under device documentation.

**Step 3: Re-read the docs**

Run: `sed -n '1,260p' docs/README.md` and the same for the three section docs.

### Task 6: Final structure verification

**Files:**
- Verify: repository layout

**Step 1: Inspect final tree**

Run: `find . -maxdepth 3 -type d | sort`

**Step 2: Inspect final top-level files**

Run: `find . -maxdepth 1 -type f | sort`

**Step 3: Summarize residual risks**

Call out that runtime execution paths were not fully exercised, only path and syntax checks were performed.
