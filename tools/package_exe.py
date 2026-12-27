"""Package only the Pillow image formats this small utility actually uses."""
from pathlib import Path
import sys
import PIL
import PyInstaller.__main__
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable,
    VarFileInfo, VarStruct, VSVersionInfo,
)

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from razer_mouse_poller import (
    APP_NAME, BRANDING_NOTICE, COPYRIGHT, FILE_DESCRIPTION, HOMEPAGE, PUBLISHER, __version__,
)

# Keep Windows' numeric resource and displayed strings tied to the app version.
parts = tuple(int(part) for part in __version__.split("."))
if len(parts) != 3 or any(not 0 <= part <= 65535 for part in parts):
    raise ValueError("App version must contain three integers between 0 and 65535.")
numeric_version = (*parts, 0)
version_strings = {
    "CompanyName": PUBLISHER,
    "FileDescription": FILE_DESCRIPTION,
    "FileVersion": ".".join(map(str, numeric_version)),
    "InternalName": "RazerMousePoller",
    "LegalCopyright": COPYRIGHT,
    "LegalTrademarks": BRANDING_NOTICE,
    "OriginalFilename": "RazerMousePoller.exe",
    "ProductName": APP_NAME,
    "ProductVersion": __version__,
    "Comments": f"Offline USB polling-rate control for DeathAdder Essential RZ01-0254. {HOMEPAGE}",
}
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numeric_version, prodvers=numeric_version),
    kids=[
        StringFileInfo([StringTable("080904B0", [StringStruct(key, value) for key, value in version_strings.items()])]),
        VarFileInfo([VarStruct("Translation", [0x0809, 1200])]),
    ],
)
version_file = root / "build" / "windows-version-info.txt"
version_file.parent.mkdir(exist_ok=True)
version_file.write_text(str(version_info), encoding="utf-8")

needed_plugins = {"BmpImagePlugin", "IcoImagePlugin", "JpegImagePlugin", "PngImagePlugin"}
options = ["--noconfirm", "--clean", "--onefile", "--windowed", "--name", "RazerMousePoller",
           "--icon", str(root / "assets" / "mouse.ico"),
           "--version-file", str(version_file),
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
