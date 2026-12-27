"""Render the user-supplied branding as application assets."""

from pathlib import Path
import sys
from PIL import Image


def asset(name):
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return root / "assets" / name


def make_icon(size=64):
    with Image.open(asset("razer-mark.png")) as source:
        return source.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)


def make_lockup(size):
    with Image.open(asset("razer-lockup.jpg")) as source:
        return source.resize(size, Image.Resampling.LANCZOS)
