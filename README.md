# Razer Mouse Poller

An offline Windows tray utility for the **Razer DeathAdder Essential v1, RZ01-0254 (USB 1532:006E)**. It changes only the supported polling-rate setting: **125, 500, or 1000 Hz**.

Small controls. One-click rate changes. No Synapse or account required.

## Screenshots

| Controls | Tray context menu |
| --- | --- |
| ![Compact polling-rate controls showing 500 Hz active](docs/screenshots/controls.png) | ![Matching tray menu with 125, 500 and 1000 Hz options](docs/screenshots/tray-menu.png) |

Screenshots show the actual Windows utility. Both views open at the desktop's bottom-right corner, just above the taskbar.

## Run

**Building from this repository?** Follow [Build from Python](#build-from-python) first. Generated executables, the virtual environment, and build output are excluded from Git.

Double-click **`dist\RazerMousePoller.exe`**. This Windows x64 build includes Python and its libraries. Synapse, a Razer account, administrator privileges, and additional drivers are not required.

- **Left-click the tray icon** to slide open the **300 × 180** control popup (scaled with Windows display settings).
- **Click a rate** to apply it immediately. The active highlight changes only after the mouse confirms the new setting. There is no Apply button.
- **Right-click the tray icon** for a matching black-and-green menu with the three rates, Open controls, and Exit.
- **Click outside**, press **Escape**, or click **−** to hide the popup. The tray icon remains available. Use **Exit** in the menu to quit.
- The **⋯** button also opens the menu. Keyboard keys **1 / 2 / 3** select 125 / 500 / 1000 Hz; Tab and Space work with the buttons.

The current rate is read automatically when either popup opens; no Refresh button is needed. Windows may place the tray icon under its overflow arrow.

Both supplied logos are included: the Razer wordmark in the controls and the snake mark in the tray/menu/EXE. Both popup views slide up at the bottom-right corner of the tray's monitor, with an 8-pixel inset (scaled with display settings). Their bottom edge sits just above the taskbar, using Windows' working-area boundary. The position is recalculated whenever the popup opens, independently of the tray icon's horizontal position or overflow menu.

## Lightweight behavior

The app installs no service and makes no network requests. The installer offers an optional Windows Startup shortcut; the portable EXE does not register itself for startup. While idle, the app waits for events: there is **no periodic USB polling, preference reapplication, or recurring UI queue timer**. The short animation runs only while opening a popup. USB operations run on a worker thread so the controls remain responsive.

The setting is applied to the mouse, so the utility can exit afterward. Persistence across USB disconnection/reboot has not been tested. Reopen the controls to read the setting after reconnecting. The displayed rate is the device's configured setting, not a measurement of movement-event frequency.

## Device matching and troubleshooting

The supplied `USB\VID_1532&PID_006E&MI_02` ID belongs to this mouse, but its polling-control feature report is exposed on **MI_00**. The app verifies VID/PID and requires the expected mouse collection with a 91-byte Windows feature report. Other DeathAdder models/PIDs are intentionally unsupported.

Reconnect a missing mouse and reopen the controls. If another application changes the rate or responses do not match, close Synapse and retry. If multiple matching mice are attached, disconnect the extras. Failed or uncertain writes clear the active highlight and display an error; click the error text for details. The application never reports an unverified change as successful. Exit waits for an in-flight operation to finish.

## Build from Python

Developed with Python 3.13 x64, Tkinter, pystray, Pillow, and PyInstaller. From this directory in PowerShell:

```powershell
.\build.ps1
```

The build creates `.venv`, installs pinned direct dependencies, runs unit tests, generates the EXE icon from the supplied mark, and packages `dist\RazerMousePoller.exe`. Only the image formats the application needs are bundled. Internet access is needed only to obtain build dependencies.

Windows **Properties → Details** includes the product name, file description, publisher, copyright, original filename, and version. These come from `razer_mouse_poller/__init__.py`; update that file and rebuild for future releases. Product version `1.0.0` maps to Windows file version `1.0.0.0`. The resource language is English (United Kingdom).

### Nullsoft installer

Install [NSIS 3](https://nsis.sourceforge.io/Download/) on the build machine, then run:

```powershell
.\build-installer.ps1
```

This builds the application and creates **`dist\RazerMousePoller-1.0.0-Setup.exe`**. To package an already-built EXE, use `.\build-installer.ps1 -SkipAppBuild`. A portable NSIS compiler is supported with `-MakeNsis 'C:\path\to\makensis.exe'`. The version and publisher come from the same application metadata as the portable EXE.

Setup installs for **all Windows users** into the native 64-bit Program Files directory:

```text
C:\Program Files\LordVaderCW\Utilities\Mouse\Razer\Deathadder
```

The actual Program Files drive follows the Windows configuration. This publisher/category/device hierarchy is the packaging convention for this utility. All application files, including the EXE, uninstaller, documentation, screenshots, GPL v3 license, and dependency notices, stay inside that folder and its subfolders. Setup also creates a shared Start menu shortcut and registers an uninstaller in Windows **Settings → Apps → Installed apps**.

Setup displays the **GNU GPL v3 license agreement**, followed by a components page with an explicit **Start with Windows** checkbox. Startup is unchecked on a fresh installation. Selecting it adds a shared Startup shortcut that launches the utility at Windows sign-in. Reinstalling preserves the current shortcut selection; unchecking it removes the shortcut. Windows Startup apps settings can also disable it, and uninstall removes it. Silent installs accept `/STARTUP=1` or `/STARTUP=0`.

Installation, upgrades, and removal require administrator permission. The utility itself still runs without administrator privileges; open it from Start after setup finishes. Setup adds no service. If you installed the earlier per-user package, uninstall it before using this all-users package.

Exit the installed copy through its tray menu before upgrading or uninstalling. Reinstalling uses the existing location by default. Uninstall removes only packaged files and preserves any extra files you added. Silent installation and removal use `/S`; a running copy causes silent setup to exit with code 2. Keep the portable EXE if you prefer to run without installation.

### Run from source

```powershell
.\.venv\Scripts\python.exe -m razer_mouse_poller
```

Developer CLI (use Python for console output; the EXE is windowed):

```powershell
.\.venv\Scripts\python.exe -m razer_mouse_poller --status
.\.venv\Scripts\python.exe -m razer_mouse_poller --set 500
.\.venv\Scripts\python.exe -m razer_mouse_poller --diagnose
```

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tools\check_ui.py
.\.venv\Scripts\python.exe tools\check_exe.py
```

Unit tests cover the protocol, invalid/ambiguous devices, bounded busy retries, readback verification, and popup placement including negative monitor coordinates. The UI check uses a fake mouse with a real tray icon: auto-apply, native tray clicks, themed menu, focus dismissal, absent/failed hardware, clean shutdown, and no scheduled idle callbacks. The EXE check launches the package, reads the attached mouse, and checks tray interactions without changing its rate. Close an existing instance before that check.

After building the installer, run `.\.venv\Scripts\python.exe tools\check_installer.py` **from an administrator terminal** to check installation, reinstalling, installed-app launch, running-app protection, and uninstall cleanup. This tests the real default Program Files location, all-users registration, and shared Start menu shortcuts, then removes the installation; it refuses to run when an existing installation or target folder is present. It also verifies that uninstall preserves user-added files. It does not change the mouse's polling rate.

The optional live hardware check **briefly changes the actual mouse**, verifies all three rates, and restores the initial rate in a `finally` block:

```powershell
.\.venv\Scripts\python.exe tools\check_hardware.py --exercise
```

All three rates were previously set and independently read back successfully on the attached 1532:006E mouse. The compact UI revision preserves the user's selected setting.

## References and dependencies

- [Razer DeathAdder Essential manual](https://dl.razerzone.com/master-guides/RazerSynapse3/DeathAdderEssential-00000110-en.pdf): supported polling settings.
- [OpenRazer](https://github.com/openrazer/openrazer): wire-format reference (`driver/razercommon.h`, `razerchromacommon.c`, `razermouse_driver.c`). This utility implements only the polling read/write commands in Python; it does not install OpenRazer.
- [Microsoft HID feature reports](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/hidsdi/nf-hidsdi-hidd_setfeature): native HID access through `ctypes`.
- [pystray](https://github.com/moses-palmer/pystray), [Pillow](https://github.com/python-pillow/Pillow), [six](https://github.com/benjaminp/six), CPython, and Tcl/Tk: runtime components; their available license notices are in `licenses/`.
- [PyInstaller](https://github.com/pyinstaller/pyinstaller): EXE packaging.

The Windows tray adapter uses the pinned pystray 0.19.5 backend to route left/right clicks into custom popup views; pystray manages the native icon and Explorer restart handling. The attached branding images are kept in `assets/` and rendered at UI size.

## License

Project source code and build scripts are licensed under **GNU GPL v3** (`GPL-3.0-only`). See [LICENSE](LICENSE) for the complete text and [LICENSING.md](LICENSING.md) for copyright and third-party scope. The installer displays the license and installs both files. Dependency licenses remain in `licenses/`; supplied Razer branding is excluded from the project's GPL grant.

**Razer logos and branding: Copyright © Razer, Inc. All rights reserved.** Razer, the Razer wordmark, and the triple-headed snake logo are trademarks of Razer, Inc. Branding, generated icons, and branding reproduced in screenshots are excluded from the project's GPL license. See the [branding notice](licenses/Razer-BRANDING.txt) and [Razer company information](https://www.razer.com/about-razer). This independent project is unaffiliated with and is not endorsed by Razer, Inc.
