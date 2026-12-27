"""Package only the Pillow image formats this small utility actually uses."""
from pathlib import Path
import PIL
import PyInstaller.__main__

root = Path(__file__).resolve().parents[1]
needed_plugins = {"BmpImagePlugin", "IcoImagePlugin", "JpegImagePlugin", "PngImagePlugin"}
options = ["--noconfirm", "--clean", "--onefile", "--windowed", "--name", "RazerMousePoller",
           "--icon", str(root / "assets" / "mouse.ico"),
           "--add-data", f"{root / 'assets' / 'razer-mark.png'};assets",
           "--add-data", f"{root / 'assets' / 'razer-lockup.jpg'};assets",
           "--hidden-import", "pystray._win32"]
for module in ("pystray._darwin", "pystray._xorg", "pystray._appindicator", "pystray._gtk",
               "PIL.ImageQt", "PIL.ImageGrab", "PIL.ImageShow", "PIL._avif", "PIL._webp"):
    options += ["--exclude-module", module]
for plugin in Path(PIL.__file__).parent.glob("*ImagePlugin.py"):
    if plugin.stem not in needed_plugins:
        options += ["--exclude-module", f"PIL.{plugin.stem}"]
PyInstaller.__main__.run(options + [str(root / "run.py")])
