# Foreground-window observer: sends metadata only, never screenshots.
import os
import time
import requests
from datetime import datetime, timezone

API = f"http://{os.getenv('SCREENPILOT_HOST', '127.0.0.1')}:{os.getenv('SCREENPILOT_PORT', '8766')}"
EXCLUDED_HINTS = ("password", "1password", "bitwarden", "bank", "payment", "incognito")

def foreground_window():
    try:
        import win32gui, win32process, win32api
        hwnd = win32gui.GetForegroundWindow()
        title = win32gui.GetWindowText(hwnd) or ""
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        try:
            handle = win32api.OpenProcess(0x0400 | 0x0010, False, pid)
            process_name = win32process.GetModuleFileNameEx(handle, 0).split("\\\\")[-1]
        except Exception:
            process_name = ""
        return title, process_name
    except Exception:
        return "", ""

def main():
    print("ScreenPilot observer started. Metadata only. Ctrl+C to stop.")
    while True:
        title, process_name = foreground_window()
        lowered = (title + " " + process_name).lower()
        safe_title = "[excluded sensitive window]" if any(x in lowered for x in EXCLUDED_HINTS) else title
        payload = {"window_title": safe_title, "process_name": process_name,
                   "captured_at": datetime.now(timezone.utc).isoformat()}
        try:
            requests.post(f"{API}/context/desktop", json=payload, timeout=2)
            print(f"Active window: {safe_title[:100]}")
        except requests.RequestException:
            print("Backend unavailable. Is uvicorn running?")
        time.sleep(3)

if __name__ == "__main__":
    main()
