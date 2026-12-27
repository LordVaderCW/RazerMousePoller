"""Exercise auto-apply, branded flyouts, tray events and idle behavior without USB writes."""
from pathlib import Path
import sys
import time
import tkinter as tk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PIL import ImageGrab
from razer_mouse_poller.ui import PollerWindow
from razer_mouse_poller.windows import user, work_area


class FakeMouse:
    rate = 1000
    disconnected = False
    fail_write = False
    writes = 0

    def read_rate(self):
        time.sleep(0.02)
        if self.disconnected:
            raise OSError("Mouse not connected. Reconnect it and reopen controls.")
        return self.rate

    def set_rate(self, rate):
        self.read_rate()
        self.writes += 1
        if self.fail_write:
            raise OSError("Could not confirm the change.")
        self.rate = rate
        return rate


def wait_for(app, condition, timeout=8):
    until = time.monotonic() + timeout
    satisfied = False

    def check():
        nonlocal satisfied
        if condition() or app.closed:
            satisfied = condition()
            app.quit()
            return
        if time.monotonic() >= until:
            app.quit()
            return
        app.after(10, check)

    app.after(10, check)
    app.mainloop()
    if not satisfied and not (app.closed and condition()):
        raise AssertionError("UI condition timed out")


def snap(app, name):
    app.update()
    target = ROOT / "build" / name
    target.parent.mkdir(exist_ok=True)
    ImageGrab.grab(window=app.bridge.hwnd).save(target)
    print(f"Preview: {target}", flush=True)


def tray_click(app, right=False):
    user.PostMessageW(app.tray.icon._hwnd, 0x40B, 0, 0x205 if right else 0x202)


if __name__ == "__main__":
    app = PollerWindow(FakeMouse())
    try:
        wait_for(app, lambda: app.current_rate == 1000 and app.tray.ready and app.animation_done)
        assert app.winfo_width() == app.px(300)
        assert app.winfo_height() == app.px(180)
        snap(app, "ui-preview.png")
        for rate in (125, 500, 1000):
            app.rate_buttons[rate].invoke()
            wait_for(app, lambda: not app.busy and app.current_rate == rate)
            assert app.mouse.rate == rate
        assert app.mouse.writes == 3
        print("Each of the three buttons applies immediately and confirms the new rate.", flush=True)
        app.hide_button.invoke()
        assert app.state() == "withdrawn"
        tray_click(app)
        wait_for(app, lambda: app.state() == "normal" and app.mode == "main" and app.animation_done and not app.busy)
        app._hide()
        tray_click(app, right=True)
        wait_for(app, lambda: app.state() == "normal" and app.mode == "menu" and app.animation_done and not app.busy)
        snap(app, "menu-preview.png")
        for rate in (125, 500, 1000):
            app.menu_buttons[rate].invoke()
            wait_for(app, lambda: not app.busy and app.current_rate == rate)
            assert app.menu_buttons[rate].cget("text").startswith("●")
        print("Native tray left/right clicks open the slide-up controls/themed menu; all menu rates apply.", flush=True)
        app.open_button.invoke()
        wait_for(app, lambda: app.mode == "main" and app.animation_done and not app.busy)
        other = tk.Toplevel(app)
        other.geometry("50x50+20+20")
        other.focus_force()
        wait_for(app, lambda: app.state() == "withdrawn")
        other.destroy()
        print("Clicking/focusing outside dismisses the popup.", flush=True)
        app.update()
        assert not app.tk.call("after", "info"), app.tk.call("after", "info")
        print("Hidden app has no scheduled Tk callbacks or recurring idle timer.", flush=True)
        app.mouse.disconnected = True
        tray_click(app)
        wait_for(app, lambda: app.current_rate is None and app.state() == "normal" and not app.busy)
        assert "unavailable" in app.status.cget("text")
        assert all(str(button.cget("state")) == "disabled" for button in app.rate_buttons.values())
        app.mouse.disconnected = False
        app._hide()
        tray_click(app)
        wait_for(app, lambda: app.current_rate == 1000 and not app.busy)
        app.mouse.fail_write = True
        app.rate_buttons[500].invoke()
        wait_for(app, lambda: app.current_rate is None and not app.busy)
        assert "not confirmed" in app.status.cget("text")
        assert app.mouse.rate == 1000
        print("Disconnect and failed writes clear the active selection; reopening recovers.", flush=True)
        app.mouse.fail_write = False
        app._start()
        app._close()
        assert app.close_pending
        wait_for(app, lambda: app.closed)
        assert not app.tray.thread.is_alive()
        print("Exit waits for in-flight USB work, then removes the tray icon.", flush=True)
    finally:
        if not app.closed:
            app._shutdown()
