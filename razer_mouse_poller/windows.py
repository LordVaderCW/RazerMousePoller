"""Windows positioning and event delivery; no recurring idle poll is needed."""

import ctypes as C
from ctypes import wintypes as W
import tkinter as tk

from .hid import GUID

user = C.WinDLL("user32", use_last_error=True)
shell = C.WinDLL("shell32", use_last_error=True)


def bind(dll, name, args, result):
    function = getattr(dll, name)
    function.argtypes, function.restype = args, result
    return function


class MonitorInfo(C.Structure):
    _fields_ = [("cbSize", W.DWORD), ("monitor", W.RECT), ("work", W.RECT), ("flags", W.DWORD)]


class IconIdentifier(C.Structure):
    _fields_ = [("cbSize", W.DWORD), ("hWnd", W.HWND), ("uID", W.UINT), ("guidItem", GUID)]


bind(user, "GetAncestor", [W.HWND, W.UINT], W.HWND)
bind(user, "GetForegroundWindow", [], W.HWND)
bind(user, "SetForegroundWindow", [W.HWND], W.BOOL)
bind(user, "GetCursorPos", [C.POINTER(W.POINT)], W.BOOL)
bind(user, "MonitorFromPoint", [W.POINT, W.DWORD], W.HANDLE)
bind(user, "GetMonitorInfoW", [W.HANDLE, C.POINTER(MonitorInfo)], W.BOOL)
bind(user, "PostMessageW", [W.HWND, W.UINT, W.WPARAM, W.LPARAM], W.BOOL)
bind(user, "SetWindowPos", [W.HWND, W.HWND, C.c_int, C.c_int, C.c_int, C.c_int, W.UINT], W.BOOL)
bind(shell, "Shell_NotifyIconGetRect", [C.POINTER(IconIdentifier), C.POINTER(W.RECT)], W.LONG)


def cursor_position():
    point = W.POINT()
    user.GetCursorPos(C.byref(point))
    return point.x, point.y


def work_area(point):
    monitor = user.MonitorFromPoint(W.POINT(*point), 2)
    info = MonitorInfo(cbSize=C.sizeof(MonitorInfo))
    if not user.GetMonitorInfoW(monitor, C.byref(info)):
        raise C.WinError(C.get_last_error())
    return info.work.left, info.work.top, info.work.right, info.work.bottom


def tray_position(icon):
    identifier = IconIdentifier(cbSize=C.sizeof(IconIdentifier), hWnd=icon._hwnd,
                                uID=id(icon) & 0xFFFFFFFF)
    rect = W.RECT()
    if shell.Shell_NotifyIconGetRect(C.byref(identifier), C.byref(rect)) == 0:
        return (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2
    return None


def popup_position(width, height, work, gap=8):
    """Dock above the taskbar at the monitor's bottom-right working-area corner."""
    left, top, right, bottom = work
    target_x = max(left + gap, right - width - gap)
    target_y = max(top + gap, bottom - height - gap)
    return target_x, target_y, 1


class WindowEvents:
    def __init__(self, app, on_event, on_exit):
        self.app = app
        self.hwnd = user.GetAncestor(app.winfo_id(), 2)
        self.closed = False
        app.bind("<<WorkerEvent>>", lambda event: on_event())

    def wake(self):
        if not self.closed:
            # Tk marshals this to its main-loop thread; no native subclassing
            # of Tk's window procedure and no periodic queue polling.
            try:
                self.app.event_generate("<<WorkerEvent>>", when="tail")
            except (RuntimeError, tk.TclError):
                if not self.closed:
                    raise

    def move(self, x, y):
        # Native coordinates avoid Tk's negative offsets from the right edge.
        user.SetWindowPos(self.hwnd, None, x, y, 0, 0, 0x15)

    def activate(self):
        user.SetForegroundWindow(self.hwnd)

    def is_foreground(self):
        return user.GetForegroundWindow() == self.hwnd

    def close(self):
        self.closed = True
