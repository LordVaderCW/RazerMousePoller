"""Build an all-users NSIS installer with an explicit, reversible file manifest."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from razer_mouse_poller import APP_NAME, BRANDING_NOTICE, COPYRIGHT, HOMEPAGE, PUBLISHER, __version__


def quote(value):
    return '"' + str(value).replace('$', '$$').replace('"', '$\\"').replace('\n', '$\\n').replace('\r', '$\\r') + '"'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--makensis', required=True)
    args = parser.parse_args()
    exe = ROOT / 'dist' / 'RazerMousePoller.exe'
    if not exe.is_file():
        raise SystemExit('Run build.ps1 before packaging the installer.')
    # Reject a stale EXE when the source version has already been bumped.
    from PyInstaller.utils.win32.versioninfo import read_version_info_from_executable
    info = read_version_info_from_executable(str(exe))
    expected = tuple(map(int, __version__.split('.'))) + (0,)
    actual = (info.ffi.fileVersionMS >> 16, info.ffi.fileVersionMS & 65535,
              info.ffi.fileVersionLS >> 16, info.ffi.fileVersionLS & 65535)
    if actual != expected:
        raise SystemExit('The EXE version differs from the source. Run build.ps1 again.')

    payload = [(exe, Path(exe.name))]
    payload += [(ROOT / name, Path(name)) for name in ('README.md', 'LICENSE', 'LICENSING.md')]
    for folder in ('licenses', 'docs/screenshots'):
        payload += [(p, p.relative_to(ROOT)) for p in sorted((ROOT / folder).rglob('*')) if p.is_file()]
    generated = ROOT / 'build' / 'installer'
    generated.mkdir(parents=True, exist_ok=True)
    # Present project/branding scope before the verbatim GPL text; keep LICENSE intact.
    (generated / 'license-display.txt').write_text(
        (ROOT / 'LICENSING.md').read_text(encoding='utf-8') + '\n\n' + '-' * 72 + '\n\n'
        + (ROOT / 'LICENSE').read_text(encoding='utf-8'), encoding='utf-8-sig')
    output = ROOT / 'dist' / f'RazerMousePoller-{__version__}-Setup.exe'
    metadata = dict(APP_NAME=APP_NAME, APP_VERSION=__version__, WIN_VERSION='.'.join(map(str, expected)),
                    APP_PUBLISHER=PUBLISHER, APP_COPYRIGHT=COPYRIGHT, APP_URL=HOMEPAGE,
                    BRANDING_NOTICE=BRANDING_NOTICE,
                    ROOT=ROOT, OUTPUT=output,
                    INSTALLED_KB=(sum(p.stat().st_size for p, _ in payload) + 1023) // 1024 + 200)
    (generated / 'metadata.nsh').write_text('\n'.join(f'!define {k} {quote(v)}' for k, v in metadata.items()), encoding='utf-8')
    install, uninstall, directories = [], [], set()
    for source, relative in payload:
        parent = str(relative.parent)
        suffix = '' if parent == '.' else '\\' + parent
        install += [f'SetOutPath "$INSTDIR{suffix}"', f'File {quote(source)}']
        uninstall += [f'Delete "$INSTDIR\\{relative}"']
        directories.update(p for p in relative.parents if str(p) != '.')
    uninstall += [f'RMDir "$INSTDIR\\{p}"' for p in sorted(directories, key=lambda p: (-len(p.parts), str(p)))]
    (generated / 'install-files.nsh').write_text('\n'.join(install), encoding='utf-8')
    (generated / 'uninstall-files.nsh').write_text('\n'.join(uninstall), encoding='utf-8')
    subprocess.run([args.makensis, '/V3', str(ROOT / 'installer' / 'RazerMousePoller.nsi')], cwd=ROOT, check=True)
    print(f'Built {output} ({output.stat().st_size / 1048576:.1f} MiB)')


if __name__ == '__main__':
    main()
