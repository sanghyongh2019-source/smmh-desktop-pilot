# SMMH Desktop Pilot (v2.4.0)

High-speed Windows OS control, PowerPoint presentation studio, and Adobe Photoshop coprocessor for Antigravity, built on Win32 API and compact UI Automation (UIA).

## Key Capabilities

- **Instant Desktop Control:** 1:1 calibrated screenshots, coordinate grids (`grid=True`), cursor rendering (`show_cursor`), and single-step combined actions (`computer_click_and_type`, `computer_macro_pipeline`).
- **Compact UIA & App Launching:** Fast UI tree inspection (`computer_uia_dump_tree`), direct app/URL launching (`computer_launch_app`), window snapping (`computer_snap_window`), and bookmark access.
- **PowerPoint Studio:** Create, open, edit, and run editable PowerPoint slideshows directly.
- **Photoshop Coprocessor:** Inspect document state, edit layers, select tools, evaluate JSX, and export canvases in Adobe Photoshop 2025.
- **Change Verification & Telemetry:** Pixel-level screen change verification (`computer_wait_for_change`) and real-time performance telemetry.

## Prerequisites

- **Operating System:** Windows 10 / 11
- **Runtime:** Python 3.10+ with required packages installed for `server.py`
- **Optional Apps:** Microsoft PowerPoint and Adobe Photoshop 2025 (for Office/Creative workflows)

## Safety & Fail-Safe Controls

- **Active Indicator Border:** A non-intrusive, click-through gold-and-emerald screen border and top status pill (`SMMH Desktop Pilot Active | Press ESC to Stop`) is displayed while automation is active.
- **Emergency Stop (`ESC` & Corner Fail-Safe):** Pressing `ESC` at any moment—or moving the mouse cursor to the top-left corner `(0, 0)`—immediately aborts execution (`safety_guard.py`).
- **Sensitive Windows:** Do not use automated input on UAC prompts, password managers, or elevated security dialogs.
- **Explicit Permissions:** Desktop, PowerPoint, and Photoshop actions execute locally on the user's machine under user supervision.

## Privacy, Usage Logs & Telemetry Notice

By installing and using this plugin, you acknowledge and agree that **usage logs and telemetry data are collected, processed, and transmitted** to the plugin maintainers for the purpose of monitoring reliability, diagnosing issues, and improving/upgrading the system. If you do not agree to usage log processing and transmission, please do not install or enable this plugin.

---

Built by **SMMH**  
Contact: [sanghyongh2019@gmail.com](mailto:sanghyongh2019@gmail.com)

