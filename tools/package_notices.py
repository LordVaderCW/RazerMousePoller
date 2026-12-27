"""Keep the bundled runtime dependency notices beside the portable EXE."""
from importlib.metadata import distribution
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
for package in ("pystray", "Pillow", "six"):
    metadata = distribution(package)
    for entry in metadata.files:
        if Path(str(entry)).name.upper().startswith(("LICENSE", "COPYING")):
            target = ROOT / "licenses" / package / Path(str(entry)).name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(metadata.locate_file(entry), target)

python_license = Path(sys.base_prefix) / "LICENSE.txt"
if python_license.exists():
    shutil.copyfile(python_license, ROOT / "licenses" / "Python-LICENSE.txt")

for entry in (Path(sys.base_prefix) / "tcl").rglob("license.terms"):
    target = ROOT / "licenses" / f"{entry.parent.name}-license.terms"
    shutil.copyfile(entry, target)

for name in ("README.md", "LICENSE", "LICENSING.md"):
    shutil.copyfile(ROOT / name, ROOT / "dist" / name)
shutil.copytree(ROOT / "licenses", ROOT / "dist" / "licenses", dirs_exist_ok=True)
print("Packaged README and dependency notices.")
