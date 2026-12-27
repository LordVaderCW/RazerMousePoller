"""A micro tray flyout: immediate rate selection, no idle timer or background USB reads."""

import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox
from PIL import ImageTk

from .mouse import Mouse
from .tray import Tray
from .icon import make_icon, make_lockup
from .windows import WindowEvents, cursor_position, popup_position, work_area

BACKGROUND = "#000000"
SURFACE = "#111411"
TEXT = "#edf4ed"
MUTED = "#7b877b"
GREEN = "#39d52d"
BORDER = "#243523"
ERROR = "#ffad9c"
RATES = (125, 500, 1000)


class PollerWindow(tk.Tk):
    def __init__(self, mouse=None):
        super().__init__()
        self.withdraw()
        self.title("Mouse Poller")
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-toolwindow", True)
        self.configure(bg=BORDER)
        self.resizable(False, False)
        self.mouse = mouse if mouse is not None else Mouse()
        self.events = queue.Queue()
        self.busy = False
        self.close_pending = False
        self.closed = False
        self.current_rate = None
        self.error = None
        self.mode = "main"
        self.anchor = None
        self.animation = None
        self.animation_done = True
        self.dialog_open = False
        self.opened_at = 0.0
        self.tray = None
        # Tk font points and pixel geometry scale together at the system DPI.
        self.scale = max(1.0, self.winfo_fpixels("1i") / 96)
        self.px = lambda value: round(value * self.scale)
        self.window_icon = ImageTk.PhotoImage(make_icon(self.px(64)))
        self.iconphoto(True, self.window_icon)
        self.brand = ImageTk.PhotoImage(make_lockup((self.px(136), self.px(77))))
        self.small_mark = ImageTk.PhotoImage(make_icon(self.px(22)))
        self.main_frame = tk.Frame(self, bg=BACKGROUND)
        self.menu_frame = tk.Frame(self, bg=BACKGROUND)
        self._build_main()
        self._build_menu()
        self.update_idletasks()
        self.bridge = WindowEvents(self, self._drain_events, self._close)
        self.tray = Tray(self._notify)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Escape>", lambda event: self._hide())
        self.bind("<FocusOut>", self._focus_out)
        self.bind("<Button-3>", lambda event: self._show("menu", (event.x_root, event.y_root)))
        self.bind("<F5>", lambda event: self._start())
        for index, rate in enumerate(RATES, 1):
            self.bind(str(index), lambda event, value=rate: self._choose(value))
        self._update_controls()
        # First launch shows the flyout as soon as the tray has its real location.
        # If the tray fails, the error path keeps the popup accessible instead.

    def _label(self, parent, text, size=9, color=TEXT, bold=False, **kwargs):
        return tk.Label(parent, text=text, bg=BACKGROUND, fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"), **kwargs)

    def _button(self, parent, text, command, **kwargs):
        return tk.Button(parent, text=text, command=command,
                         font=("Segoe UI", 9), bg=SURFACE, fg=TEXT,
                         activebackground="#20321c", activeforeground=GREEN,
                         disabledforeground="#5e695c", relief="flat", borderwidth=0,
                         highlightthickness=1, highlightbackground=BORDER,
                         highlightcolor=GREEN, cursor="hand2", takefocus=True, **kwargs)

    def _build_main(self):
        body = self.main_frame
        tk.Label(body, image=self.brand, bg=BACKGROUND, borderwidth=0).place(
            x=self.px(9), y=self.px(0), width=self.px(136), height=self.px(77))
        self._label(body, "MOUSE POLLER", 9, GREEN, True).place(x=self.px(158), y=self.px(18))
        self._label(body, "DeathAdder Essential", 8, MUTED).place(x=self.px(158), y=self.px(39))
        self.hide_button = self._button(body, "−", self._hide, padx=0, pady=0)
        self.hide_button.place(x=self.px(276), y=self.px(4), width=self.px(18), height=self.px(18))
        self.current_label = self._label(body, "Reading…", 9, MUTED)
        self.current_label.place(x=self.px(12), y=self.px(72))
        self.rate_buttons = {}
        for index, (rate, interval) in enumerate(((125, 8), (500, 2), (1000, 1))):
            button = self._button(body, f"{rate} Hz\n{interval} ms", lambda value=rate: self._choose(value))
            button.place(x=self.px(12 + index * 94), y=self.px(98), width=self.px(88), height=self.px(47))
            self.rate_buttons[rate] = button
        self.status = self._label(body, "Reading the mouse…", 8, MUTED, anchor="w")
        self.status.place(x=self.px(12), y=self.px(152), width=self.px(255), height=self.px(18))
        self.status.bind("<Button-1>", lambda event: self._show_error())
        self.more_button = self._button(body, "⋯", lambda: self._show("menu", self.anchor))
        self.more_button.place(x=self.px(272), y=self.px(151), width=self.px(20), height=self.px(20))

    def _build_menu(self):
        body = self.menu_frame
        tk.Label(body, image=self.small_mark, bg=BACKGROUND).place(
            x=self.px(10), y=self.px(10), width=self.px(24), height=self.px(24))
        self._label(body, "MOUSE POLLER", 9, GREEN, True).place(x=self.px(42), y=self.px(12))
        self.menu_buttons = {}
        for index, rate in enumerate(RATES):
            button = self._button(body, f"○   {rate} Hz", lambda value=rate: self._choose(value), anchor="w", padx=self.px(12))
            button.place(x=self.px(8), y=self.px(44 + index * 34), width=self.px(184), height=self.px(30))
            self.menu_buttons[rate] = button
        tk.Frame(body, bg=BORDER).place(x=self.px(8), y=self.px(151), width=self.px(184), height=1)
        self.open_button = self._button(body, "Open controls", lambda: self._show("main", self.anchor), anchor="w", padx=self.px(12))
        self.open_button.place(x=self.px(8), y=self.px(160), width=self.px(184), height=self.px(30))
        self.exit_button = self._button(body, "Exit", self._close, anchor="w", padx=self.px(12))
        self.exit_button.place(x=self.px(8), y=self.px(194), width=self.px(184), height=self.px(30))

    def _notify(self, event, payload=None):
        if self.closed:
            return
        self.events.put((event, payload))
        self.bridge.wake()

    def _update_controls(self):
        enabled = not self.busy and self.current_rate is not None
        for rate in RATES:
            active = self.current_rate == rate
            for button in (self.rate_buttons[rate], self.menu_buttons[rate]):
                button.configure(state="normal" if enabled else "disabled",
                                 bg=GREEN if active else SURFACE,
                                 fg="#071007" if active else TEXT,
                                 disabledforeground="#284b24" if active else "#5e695c",
                                 highlightbackground=GREEN if active else BORDER)
            self.menu_buttons[rate].configure(text=f"{'●' if active else '○'}   {rate} Hz")
        self.current_label.configure(text=f"●  {self.current_rate} Hz active" if self.current_rate else "Mouse unavailable",
                                     fg=GREEN if self.current_rate else MUTED)
        if self.tray:
            self.tray.update(self.current_rate, self.busy)

    def _choose(self, rate):
        if self.busy or self.current_rate is None:
            return
        if rate == self.current_rate:
            return
        self._start(rate)

    def _start(self, rate=None):
        if self.busy or self.closed or self.close_pending:
            return
        self.busy = True
        self.error = None
        self._update_controls()
        self.status.configure(text="Reading…" if rate is None else f"Applying {rate} Hz…", fg=MUTED, cursor="arrow")

        def worker():
            try:
                actual = self.mouse.read_rate() if rate is None else self.mouse.set_rate(rate)
                self._notify("result", (actual, None, rate is not None))
            except Exception as error:
                self._notify("result", (None, str(error), rate is not None))

        threading.Thread(target=worker, daemon=True, name="Mouse USB request").start()

    def _drain_events(self):
        while not self.events.empty() and not self.closed:
            event, payload = self.events.get_nowait()
            if event in ("open", "menu"):
                self._show("main" if event == "open" else "menu", payload)
            elif event == "tray_ready":
                self.tray.update(self.current_rate, self.busy)
                self._show("main")
            elif event == "tray_error":
                self.error = f"The notification tray is unavailable. {payload}"
                self._show("main", refresh=False)
                self.status.configure(text="Tray unavailable · click for details", fg=ERROR, cursor="hand2")
            elif event == "result":
                actual, error, changed = payload
                self.busy = False
                self.current_rate = actual
                self.error = error
                self._update_controls()
                if self.close_pending:
                    self._shutdown()
                    return
                if error:
                    self._show("main", refresh=False)
                    self.status.configure(text="Change not confirmed · click for details" if changed else "Mouse unavailable · click for details",
                                          fg=ERROR, cursor="hand2")
                else:
                    self.status.configure(text=f"{actual} Hz applied and verified" if changed else "Click a rate to apply instantly",
                                          fg=GREEN if changed else MUTED, cursor="arrow")

    def _show(self, mode="main", anchor=None, refresh=True):
        if self.closed or self.close_pending:
            return
        # Cancel an earlier animation before changing popup dimensions.
        self._cancel_animation()
        was_visible = self.state() == "normal"
        self.mode = mode
        self.main_frame.place_forget()
        self.menu_frame.place_forget()
        width, height = (300, 180) if mode == "main" else (200, 234)
        width, height = self.px(width), self.px(height)
        frame = self.main_frame if mode == "main" else self.menu_frame
        frame.place(x=1, y=1, width=width - 2, height=height - 2)
        self.geometry(f"{width}x{height}")
        anchor = anchor or (self.tray.anchor() if self.tray else None)
        if anchor is None:
            area = work_area(cursor_position())
            anchor = (area[2] - self.px(20), area[3] + self.px(12))
        self.anchor = anchor
        area = work_area(anchor)
        x, y, direction = popup_position(width, height, area, self.px(8))
        self.target_position = (x, y)
        self.opened_at = time.monotonic()
        self.animation_done = False
        offset = 0 if was_visible else self.px(28) * direction
        self.attributes("-alpha", 0.0 if not was_visible else 1.0)
        self.bridge.move(x, y + offset)
        self.deiconify()
        self.update_idletasks()
        self.bridge.move(x, y + offset)
        self.bridge.activate()
        self.focus_force()
        self._animate(x, y, offset, time.monotonic())
        if refresh:
            self._start()

    def _animate(self, x, y, offset, started):
        progress = min(1.0, (time.monotonic() - started) / 0.16)
        eased = 1 - (1 - progress) ** 3
        self.bridge.move(x, y + round(offset * (1 - eased)))
        self.attributes("-alpha", min(1.0, 0.35 + progress * 0.65))
        if progress < 1:
            self.animation = self.after(12, self._animate, x, y, offset, started)
        else:
            self.animation = None
            self.animation_done = True

    def _cancel_animation(self):
        if self.animation is not None:
            self.after_cancel(self.animation)
            self.animation = None
        self.animation_done = True

    def _focus_out(self, event):
        # Focus can move between controls inside this same popup.
        self.after_idle(self._dismiss_if_outside)

    def _dismiss_if_outside(self):
        if self.closed or self.dialog_open or self.state() != "normal":
            return
        if not self.bridge.is_foreground():
            self._hide()

    def _hide(self):
        if self.tray and self.tray.ready:
            self._cancel_animation()
            self.withdraw()

    def _show_error(self):
        if self.error:
            self.dialog_open = True
            try:
                messagebox.showerror("Mouse Poller", self.error, parent=self)
            finally:
                self.dialog_open = False

    def _close(self):
        if self.busy:
            self.close_pending = True
            self.status.configure(text="Finishing USB request…", fg=MUTED)
        else:
            self._shutdown()

    def _shutdown(self):
        self.closed = True
        self._cancel_animation()
        if self.tray:
            self.tray.stop()
        self.bridge.close()
        self.destroy()
