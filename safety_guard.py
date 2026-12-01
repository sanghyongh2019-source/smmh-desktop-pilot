"""
Safety Guard for SMMH Desktop Pilot.
Provides:
1. A non-intrusive, click-through screen border & status pill indicating active automation.
2. Instant Emergency Stop via ESC key (or top-left corner fail-safe at 0,0).
"""
import ctypes
import threading
import time

user32 = ctypes.windll.user32
VK_ESCAPE = 0x1B
FAILSAFE_MARGIN = 4  # pixels from (0, 0)


class SafetyGuard:
    """Tracks emergency-stop state and manages the active-automation indicator."""

    def __init__(self):
        self._stop_event = threading.Event()
        self._active = False
        self._monitor_thread = None
        self._overlay_thread = None
        self._root = None

    @property
    def is_stopped(self) -> bool:
        return self._stop_event.is_set()

    def reset(self):
        self._stop_event.clear()

    def trigger_stop(self, reason: str = "Emergency stop triggered"):
        self._stop_event.set()
        self._active = False
        self._close_overlay()
        return reason

    def check_abort(self):
        """Raise RuntimeError if emergency stop or corner fail-safe is triggered."""
        if self._stop_event.is_set():
            raise RuntimeError("Execution aborted by Emergency Stop.")
        if user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000:
            self.trigger_stop("ESC key pressed")
            raise RuntimeError("Execution aborted: ESC emergency stop pressed.")
        pt = ctypes.wintypes.POINT()
        if user32.GetCursorPos(ctypes.byref(pt)):
            if pt.x <= FAILSAFE_MARGIN and pt.y <= FAILSAFE_MARGIN:
                self.trigger_stop("Top-left corner fail-safe triggered")
                raise RuntimeError("Execution aborted: top-left corner fail-safe triggered.")

    def start_session(self):
        """Show the active indicator border and start the ESC/fail-safe monitor."""
        self.reset()
        self._active = True
        if self._monitor_thread is None or not self._monitor_thread.is_alive():
            self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self._monitor_thread.start()
        if self._overlay_thread is None or not self._overlay_thread.is_alive():
            self._overlay_thread = threading.Thread(target=self._run_overlay, daemon=True)
            self._overlay_thread.start()

    def end_session(self):
        self._active = False
        self._close_overlay()

    def _monitor_loop(self):
        while self._active and not self._stop_event.is_set():
            try:
                self.check_abort()
            except RuntimeError:
                break
            time.sleep(0.05)

    def _run_overlay(self):
        try:
            import tkinter as tk
        except Exception:
            return

        try:
            root = tk.Tk()
            self._root = root
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            root.attributes("-alpha", 0.85)
            # Transparent key color so only the border & pill are visible
            transparent_bg = "#010101"
            root.configure(bg=transparent_bg)
            root.attributes("-transparentcolor", transparent_bg)

            sw = root.winfo_screenwidth()
            sh = root.winfo_screenheight()
            root.geometry(f"{sw}x{sh}+0+0")

            canvas = tk.Canvas(root, width=sw, height=sh, bg=transparent_bg, highlightthickness=0)
            canvas.pack(fill="both", expand=True)

            # Luxury gold & emerald border around the active screen
            canvas.create_rectangle(2, 2, sw - 2, sh - 2, outline="#FFB800", width=4)

            # Top-center compact status pill
            pill_w, pill_h = 340, 26
            x1 = (sw - pill_w) // 2
            canvas.create_rectangle(x1, 0, x1 + pill_w, pill_h, fill="#022B1A", outline="#FFB800", width=2)
            canvas.create_text(
                sw // 2,
                pill_h // 2,
                text="SMMH Desktop Pilot Active  |  Press ESC to Stop",
                fill="#FFE45E",
                font=("Segoe UI", 9, "bold"),
            )

            # Make window click-through (WS_EX_LAYERED | WS_EX_TRANSPARENT)
            hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
            ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, ex_style | 0x80000 | 0x20)

            def poll_close():
                if not self._active or self._stop_event.is_set():
                    root.destroy()
                else:
                    root.after(100, poll_close)

            root.after(100, poll_close)
            root.mainloop()
        except Exception:
            pass
        finally:
            self._root = None

    def _close_overlay(self):
        if self._root is not None:
            try:
                self._root.after(0, self._root.destroy)
            except Exception:
                pass


safety_guard = SafetyGuard()
