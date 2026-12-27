"""Opt-in live check: briefly cycle supported rates, always restore the initial rate."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from razer_mouse_poller.mouse import Mouse

if __name__ == "__main__":
    if "--exercise" not in sys.argv:
        raise SystemExit("Pass --exercise to change the connected mouse briefly and restore its initial setting.")
    mouse = Mouse()
    original = mouse.read_rate()
    print(f"Original: {original} Hz", flush=True)
    try:
        for rate in (125, 500, 1000):
            actual = mouse.set_rate(rate)
            assert actual == rate
            assert mouse.read_rate() == rate
            print(f"Set and independently verified: {rate} Hz", flush=True)
    finally:
        mouse.set_rate(original)
        assert mouse.read_rate() == original
        print(f"Restored and verified: {original} Hz", flush=True)
