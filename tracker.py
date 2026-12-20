"""Cross-platform active window and idle detection."""

import ctypes
import platform
import subprocess
import sys
from typing import Dict, List, Tuple


def categorize_activity(
    app_name: str,
    window_title: str,
    categories: Dict[str, List[str]],
    default_category: str = "Other",
) -> str:
    """Assign a category based on keyword matching against app name and window title."""
    haystack = f"{app_name} {window_title}".lower()
    for category, keywords in categories.items():
        for kw in keywords:
            if kw.lower() in haystack:
                return category
    return default_category


def get_idle_seconds() -> float:
    """Return seconds since last user input (keyboard/mouse). Falls back to 0.0."""
    system = platform.system()
    try:
        if system == "Windows":
            class LASTINPUTINFO(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

            info = LASTINPUTINFO()
            info.cbSize = ctypes.sizeof(LASTINPUTINFO)
            if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
                millis = ctypes.windll.kernel32.GetTickCount() - info.dwTime
                return max(0.0, millis / 1000.0)
        elif system == "Darwin":
            out = subprocess.check_output(
                ["ioreg", "-c", "IOHIDSystem"], text=True, stderr=subprocess.DEVNULL
            )
            for line in out.splitlines():
                if "HIDIdleTime" in line:
                    nanos = int(line.split("=")[-1].strip())
                    return nanos / 1e9
        elif system == "Linux":
            out = subprocess.check_output(
                ["xprintidle"], text=True, stderr=subprocess.DEVNULL
            ).strip()
            return float(out) / 1000.0
    except Exception:
        pass
    return 0.0


def get_active_window() -> Tuple[str, str]:
    """Return (app_name, window_title) for the currently focused window."""
    system = platform.system()
    try:
        if system == "Windows":
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value.strip() or "Desktop"
            app = title.split(" - ")[-1].strip() if " - " in title else title
            return app[:80], title[:200]
        elif system == "Darwin":
            script = (
                'tell application "System Events" to get name of first application '
                "process whose frontmost is true"
            )
            app = subprocess.check_output(
                ["osascript", "-e", script], text=True, stderr=subprocess.DEVNULL
            ).strip() or "Unknown"
            return app[:80], app[:200]
        elif system == "Linux":
            win_id = subprocess.check_output(
                ["xdotool", "getactivewindow"], text=True, stderr=subprocess.DEVNULL
            ).strip()
            title = subprocess.check_output(
                ["xdotool", "getwindowname", win_id], text=True, stderr=subprocess.DEVNULL
            ).strip() or "Unknown"
            app = title.split(" - ")[-1].strip() if " - " in title else title
            return app[:80], title[:200]
    except Exception:
        pass

    return f"python ({sys.platform})", "Active Session"
