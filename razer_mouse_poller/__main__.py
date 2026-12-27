import argparse
import json
from dataclasses import asdict
import sys


def main():
    parser = argparse.ArgumentParser(description="Local polling-rate control for the Razer DeathAdder Essential RZ01-0254.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true", help="Print the configured rate (use from Python).")
    group.add_argument("--set", type=int, choices=(125, 500, 1000), metavar="HZ", help="Set and verify a rate (use from Python).")
    group.add_argument("--diagnose", action="store_true", help="List matching HID interfaces without changing settings.")
    args = parser.parse_args()
    try:
        if args.diagnose:
            from .hid import WindowsHid
            print(json.dumps([asdict(d) for d in WindowsHid().devices()], indent=2))
        elif args.status or args.set is not None:
            from .mouse import Mouse
            mouse = Mouse()
            rate = mouse.read_rate() if args.status else mouse.set_rate(args.set)
            print(f"{rate} Hz")
        else:
            from .ui import PollerWindow
            PollerWindow().mainloop()
        return 0
    except Exception as error:
        if args.status or args.set is not None or args.diagnose:
            if sys.stderr is not None:
                print(f"Error: {error}", file=sys.stderr)
        else:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Mouse Poller", str(error), parent=root)
            root.destroy()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
