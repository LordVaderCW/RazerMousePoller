"""Smoke-test the installer at its default Program Files path, then uninstall.

Requires an administrator terminal. Uses the real all-users registration and
Start menu paths. Refuses to replace any existing installation or target folder.
"""
from pathlib import Path
import ctypes
import hashlib
import os
import subprocess
import sys
import winreg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from razer_mouse_poller import APP_NAME, __version__
import check_exe

KEY = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\RazerMousePoller'
APP_KEY = r'Software\RazerMousePoller'
ACCESS = winreg.KEY_READ | winreg.KEY_WOW64_64KEY


def registration(key=KEY, hive=winreg.HKEY_LOCAL_MACHINE):
    try:
        with winreg.OpenKey(hive, key, 0, ACCESS) as handle:
            return winreg.QueryValueEx(handle, 'InstallLocation')[0]
    except FileNotFoundError:
        return None


def digest(path):
    return hashlib.sha256(path.read_bytes()).digest()


def main():
    if not ctypes.windll.shell32.IsUserAnAdmin():
        raise SystemExit('Run this installer check from an administrator terminal; Program Files and HKLM require elevation.')
    shortcut_dir = Path(os.environ['PROGRAMDATA']) / 'Microsoft/Windows/Start Menu/Programs' / APP_NAME
    startup_shortcut = shortcut_dir.parent / 'Startup' / f'{APP_NAME}.lnk'
    if (registration() or registration(APP_KEY) or shortcut_dir.exists()
            or startup_shortcut.exists()
            or registration(hive=winreg.HKEY_CURRENT_USER)
            or registration(APP_KEY, hive=winreg.HKEY_CURRENT_USER)):
        raise SystemExit('An installation or its shortcuts already exist; refusing to replace them for testing.')
    setup = ROOT / 'dist' / f'RazerMousePoller-{__version__}-Setup.exe'
    target = Path(os.environ['ProgramW6432']) / 'LordVaderCW/Utilities/Mouse/Razer/Deathadder'
    if target.exists():
        raise SystemExit(f'Refusing to replace an existing folder: {target}')
    uninstall = target / 'Uninstall.exe'
    installed_exe = target / 'RazerMousePoller.exe'
    check_exe.EXE = installed_exe
    process = None

    def install(startup=None):
        # No /D override: verify the real default destination chosen by setup.
        command = [str(setup), '/S']
        if startup is not None:
            command.append(f'/STARTUP={int(startup)}')
        return subprocess.run(command, timeout=60).returncode

    def remove():
        subprocess.run([str(uninstall), '/S'], timeout=60, check=True)
        check_exe.wait_for(lambda: not uninstall.exists() and not registration(), timeout=30)

    def close_app():
        for hwnd, title, _ in check_exe.windows():
            if title == 'Mouse Poller':
                check_exe.user.PostMessageW(hwnd, 0x10, 0, 0)
        if process is not None:
            process.wait(timeout=15)

    try:
        assert install() == 0
        assert registration() == str(target)
        assert digest(installed_exe) == digest(ROOT / 'dist' / installed_exe.name)
        assert (target / 'licenses/Python-LICENSE.txt').is_file()
        assert (target / 'docs/screenshots/controls.png').is_file()
        assert (shortcut_dir / f'{APP_NAME}.lnk').is_file()
        assert not startup_shortcut.exists(), 'Startup must be opt-in on a fresh install.'
        assert digest(target / 'LICENSE') == digest(ROOT / 'LICENSE')
        assert (target / 'LICENSING.md').is_file()
        print('Fresh install: payload, documentation, shortcuts and registration verified.', flush=True)
        assert install(startup=True) == 0
        assert startup_shortcut.is_file()
        assert install() == 0
        assert startup_shortcut.is_file(), 'Reinstall should preserve Startup selection.'
        assert install(startup=False) == 0
        assert not startup_shortcut.exists(), 'Unchecking Startup must remove its shortcut.'
        assert install(startup=True) == 0
        print('Startup opt-in, preservation on reinstall, and explicit opt-out passed.', flush=True)

        process = subprocess.Popen([str(installed_exe)])
        check_exe.wait_for(lambda: any(title == 'Mouse Poller' for _, title, _ in check_exe.windows()))
        assert install() == 2, 'Setup must reject overwriting a running copy.'
        # _?= runs the uninstaller directly, allowing its exact status to be read.
        command = subprocess.list2cmdline([str(uninstall), '/S']) + f' _?={target}'
        result = subprocess.run(command, timeout=30)
        assert result.returncode == 2, 'Uninstall must reject a running copy.'
        assert installed_exe.exists() and registration() == str(target)
        close_app()
        print('Installed EXE launched; running-app install/uninstall protection passed.', flush=True)

        extra = target / 'keep-my-file.txt'
        extra.write_text('User-owned file: retain on uninstall.', encoding='utf-8')
        remove()
        assert extra.is_file() and not installed_exe.exists()
        assert not registration(APP_KEY) and not shortcut_dir.exists() and not startup_shortcut.exists()
        assert list(target.iterdir()) == [extra]
        extra.unlink()
        target.rmdir()
        print('Uninstall removed packaged files and registration, preserving the extra file.', flush=True)

        assert install() == 0
        remove()
        assert not target.exists()
        assert not startup_shortcut.exists()
        print('Clean install/uninstall cycle left no installation folder or shortcuts.', flush=True)
    finally:
        close_app()
        if uninstall.exists() and registration() == str(target):
            remove()


if __name__ == '__main__':
    main()
