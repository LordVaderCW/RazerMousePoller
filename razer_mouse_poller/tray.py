"""Windows tray events; the app draws both popup views in its own palette."""

import threading
from pystray._win32 import Icon

from .icon import make_icon
from .windows import cursor_position, tray_position, user


class PopupIcon(Icon):
    # This adapter uses the pinned pystray 0.19.5 Windows backend. Only click
    # routing changes; pystray still owns Explorer recovery and icon lifetime.
    def __init__(self, notify):
        self.notify_app = notify
        super().__init__("RazerMousePoller", make_icon(), "Mouse Poller")

    def _on_notify(self, wparam, lparam):
        event = lparam & 0xFFFF
        if event in (0x202, 0x205, 0x100, 0x101):
            user.SetForegroundWindow(self._hwnd)
            anchor = tray_position(self) or cursor_position()
            self.notify_app("menu" if event in (0x205, 0x101) else "open", anchor)


class Tray:
    def __init__(self, notify):
        self.notify = notify
        self.ready = False
        self.stopping = threading.Event()
        self.icon = PopupIcon(notify)
        self.thread = threading.Thread(target=self._run, daemon=True, name="Notification tray")
        self.thread.start()

    def _run(self):
        def setup(icon):
            try:
                if self.stopping.is_set():
                    icon.stop()
                    return
                icon.visible = True
                self.ready = True
                self.notify("tray_ready", None)
            except Exception as error:
                self.notify("tray_error", str(error))
                icon.stop()

        try:
            self.icon.run(setup=setup)
        except Exception as error:
            self.notify("tray_error", str(error))
        finally:
            self.ready = False

    def anchor(self):
        return tray_position(self.icon) if self.ready else None

    def update(self, rate, busy):
        if self.ready:
            status = "Working…" if busy else (f"{rate} Hz" if rate else "Mouse unavailable")
            self.icon.title = f"Mouse Poller · {status}"

    def stop(self):
        self.stopping.set()
        if self.ready:
            self.icon.stop()
        self.thread.join(timeout=2)
