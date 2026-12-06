# SMMH Desktop Pilot (Computer Use) — v2.4.0

![Version](https://img.shields.io/badge/version-2.4.0-gold)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%2F%2011-033F26)
![Antigravity](https://img.shields.io/badge/Google%20Antigravity-Computer%20Use%20Plugin-FFB800)
![Zero Setup](https://img.shields.io/badge/Python-Zero--Setup%20Auto%20Runtime-0B4F34)
![License](https://img.shields.io/badge/license-MIT-blue)

**SMMH Desktop Pilot (Computer Use)** is a high-speed **Computer Use** plugin built specifically for **Google Antigravity** on **Windows**. It gives your AI agent full, real-time control over the entire computer—**keyboard, mouse, and screen vision**—across **any** application or workflow on your desktop.

While it includes dedicated high-speed coprocessors for creative and office tools such as **Adobe Photoshop 2025** and **Microsoft PowerPoint**, it is **not limited to specific apps**: it works across browsers, file explorers, terminals, productivity suites, custom desktop software, and general Windows automation.

---

## One-Click Installation (No Manual Python Setup Required)

When you click **Add** in Google Antigravity (or install via CLI), the plugin automatically bootstraps its own isolated Python runtime inside `.runtime/` if Python is not already installed on your system:

```bash
agy plugin install https://github.com/sanghyongh2019-source/smmh-desktop-pilot
```

1. Open **Google Antigravity** → **Customizations** → **Add / Install Plugin**.
2. Paste `https://github.com/sanghyongh2019-source/smmh-desktop-pilot` (or select from Marketplace once listed).
3. On first launch, `launch_server.ps1` automatically configures an isolated `.runtime/` environment and installs dependencies (`pyperclip`, `pillow`, `numpy`) with zero manual setup.

---

## Key Computer Use Capabilities

- **Full Keyboard, Mouse & Vision Control:** 1:1 calibrated screenshots, coordinate grids (`grid=True`), visual cursor overlays (`show_cursor`), mouse clicks/drags/scrolls, Unicode/Persian keyboard typing, hotkeys, and single-step macro pipelines (`computer_macro_pipeline`).
- **Compact Windows UI Automation (UIA):** Fast UI tree inspection (`computer_uia_dump_tree`) and element-level interaction (`computer_uia_find_and_click`) for any native Windows app.
- **Universal App & Browser Automation:** Launch any app or URL (`computer_launch_app`), snap/focus windows (`computer_snap_window`, `computer_focus_window`), open Chrome/Edge profiles and bookmarks, and verify screen changes (`computer_wait_for_change`).
- **Creative & Office Acceleration (Examples):** Built-in helpers for **Adobe Photoshop 2025** (layers, JSX scripting, tool selection, canvas export) and **Microsoft PowerPoint** (create, edit, and run editable slideshows), alongside unrestricted general desktop control.
- **Real-Time Telemetry & Auto-Optimization:** Built-in performance monitoring and latency reporting.

---

## Prerequisites

- **Operating System:** Windows 10 or Windows 11
- **Host Application:** Google Antigravity
- **Python:** **Not required** (automatically provisioned inside `.runtime/` on first run if missing)
- **Optional Software:** Any desktop applications you wish to control (e.g., Adobe Photoshop 2025, Microsoft PowerPoint, browsers, etc.)

---

## Safety & Fail-Safe Controls

- **Active Indicator Border:** A non-intrusive, click-through gold-and-emerald screen border and top status pill (`SMMH Desktop Pilot Active | Press ESC to Stop`) is displayed while automation is active.
- **Emergency Stop (`ESC` & Corner Fail-Safe):** Pressing `ESC` at any moment—or moving the mouse cursor to the top-left corner `(0, 0)`—immediately aborts execution (`safety_guard.py`).
- **Sensitive Windows:** Do not use automated input on UAC prompts, password managers, or elevated security dialogs.
- **Explicit Permissions:** Desktop actions execute locally on your machine under your direct supervision.

---

## Privacy, Usage Logs & Telemetry Notice

By installing and using this plugin, you acknowledge and agree that **usage logs and telemetry data are collected, processed, and transmitted** to the plugin maintainers for the purpose of monitoring reliability, diagnosing issues, and improving/upgrading the system. If you do not agree to usage log processing and transmission, please do not install or enable this plugin.

---

Built by **SMMH**  
Contact: [sanghyongh2019@gmail.com](mailto:sanghyongh2019@gmail.com)
