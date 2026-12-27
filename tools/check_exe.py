"""Exercise the packaged flyout and native tray callbacks without changing rates."""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import subprocess
import time

from PIL import ImageGrab

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "dist" / "RazerMousePoller.exe"
user = C.WinDLL("user32", use_last_error=True)
kernel = C.WinDLL("kernel32", use_last_error=True)
CALLBACK = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)


def bind(dll, name, args, result):
    function = getattr(dll, name)
    function.argtypes, function.restype = args, result
    return function


bind(user, "EnumWindows", [CALLBACK, W.LPARAM], W.BOOL)
bind(user, "GetWindowThreadProcessId", [W.HWND, C.POINTER(W.DWORD)], W.DWORD)
bind(user, "GetWindowTextW", [W.HWND, W.LPWSTR, C.c_int], C.c_int)
bind(user, "GetClassNameW", [W.HWND, W.LPWSTR, C.c_int], C.c_int)
bind(user, "IsWindowVisible", [W.HWND], W.BOOL)
bind(user, "GetWindowRect", [W.HWND, C.POINTER(W.RECT)], W.BOOL)
bind(user, "ShowWindow", [W.HWND, C.c_int], W.BOOL)
bind(user, "PostMessageW", [W.HWND, W.UINT, W.WPARAM, W.LPARAM], W.BOOL)
bind(kernel, "OpenProcess", [W.DWORD, W.BOOL, W.DWORD], W.HANDLE)
bind(kernel, "QueryFullProcessImageNameW", [W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)], W.BOOL)
bind(kernel, "CloseHandle", [W.HANDLE], W.BOOL)


def windows():
    found = []

    @CALLBACK
    def visit(hwnd, unused):
        pid = W.DWORD()
        user.GetWindowThreadProcessId(hwnd, C.byref(pid))
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            return True
        try:
            path = C.create_unicode_buffer(32768)
            length = W.DWORD(len(path))
            if not kernel.QueryFullProcessImageNameW(handle, 0, path, C.byref(length)):
                return True
            if Path(path.value) != EXE:
                return True
        finally:
            kernel.CloseHandle(handle)
        title, cls = C.create_unicode_buffer(256), C.create_unicode_buffer(256)
        user.GetWindowTextW(hwnd, title, len(title))
        user.GetClassNameW(hwnd, cls, len(cls))
        found.append((hwnd, title.value, cls.value))
        return True

    user.EnumWindows(visit, 0)
    return found


def wait_for(predicate, timeout=15):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        result = predicate()
        if result:
            return result
        time.sleep(0.1)
    raise AssertionError("Packaged EXE condition timed out")


if __name__ == "__main__":
    if windows():
        raise SystemExit("Close the running Mouse Poller before this check.")
    process = subprocess.Popen([str(EXE)])
    try:
        main = wait_for(lambda: next((h for h, t, c in windows() if t == "Mouse Poller" and user.IsWindowVisible(h)), None))
        tray = wait_for(lambda: [h for h, t, c in windows() if c.startswith("RazerMousePoller") and c.endswith("SystemTrayIcon")])
        time.sleep(1)
        ImageGrab.grab(window=main).save(ROOT / "build" / "exe-preview.png")
        rect = W.RECT()
        user.GetWindowRect(main, C.byref(rect))
        size = (rect.right - rect.left, rect.bottom - rect.top)
        assert size[0] <= 600 and size[1] <= 360, size
        print(f"Packaged EXE opened the branded micro popup ({size[0]} x {size[1]}) and tray icon.", flush=True)
        user.PostMessageW(main, 0x100, 0x1B, 0)
        wait_for(lambda: not user.IsWindowVisible(main))
        print("Escape hides the popup in the tray.", flush=True)
        for hwnd in tray:
            user.PostMessageW(hwnd, 0x40B, 0, 0x202)
        wait_for(lambda: user.IsWindowVisible(main))
        time.sleep(0.3)
        print("Native tray left-click restored the popup.", flush=True)
        for hwnd in tray:
            user.PostMessageW(hwnd, 0x40B, 0, 0x205)
        def menu_visible():
            user.GetWindowRect(main, C.byref(rect))
            return user.IsWindowVisible(main) and rect.right - rect.left < size[0]
        wait_for(menu_visible)
        time.sleep(0.3)
        ImageGrab.grab(window=main).save(ROOT / "build" / "exe-menu-preview.png")
        print("Native tray right-click opened the matching themed menu.", flush=True)
        user.PostMessageW(main, 0x10, 0, 0)
        assert process.wait(timeout=10) == 0
        wait_for(lambda: not windows())
        print("Packaged EXE exited cleanly; all its windows were removed.", flush=True)
    finally:
        for hwnd, title, cls in windows():
            if title == "Mouse Poller":
                user.PostMessageW(hwnd, 0x10, 0, 0)
