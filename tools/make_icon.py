from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from razer_mouse_poller.icon import make_icon

target = ROOT / "assets" / "mouse.ico"
target.parent.mkdir(exist_ok=True)
make_icon(256).save(target, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(target)
