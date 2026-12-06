"""Портреты всех жителей с 3D-моделью: art_source/3d/CITY/KEY/rig.glb → assets/portraits/CITY/KEY.png (256²).

  python3 tools/sprite3d/portraits.py [CITY …] [--force]

Готовое не переделывается (есть файл — пропуск), --force — заново. Цветокоррекция — grade.py.
  --regrade — только перекрасить готовые из сырых portrait.png, без Blender. Рендер — portrait.py (≈25 с на жителя).
Игра берёт портрет по npc_id собеседника (src/ui/portraits.py), без файла — увеличенный кадр спрайта.
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grade import grade  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BLENDER = Path("~/opt/blender-5.3.0-linux-x64/blender").expanduser()
SKIP = {"hero", "bestiary", "props", "_lib"}
# у кого rig.glb без головы — портрет из кадра спрайта (06.12 все починены облегчением v3.0)
BROKEN = set()


def main():
    force = "--force" in sys.argv
    if "--regrade" in sys.argv:
        for raw in sorted((ROOT / "art_source/3d").glob("*/*/portrait.png")):
            city, key = raw.parts[-3], raw.parts[-2]
            out = ROOT / "assets/portraits" / city / f"{key}.png"
            if out.exists():
                grade(Image.open(raw).resize((256, 256), Image.LANCZOS), portrait=True).save(out)
        return
    cities = [a for a in sys.argv[1:] if not a.startswith("--")]
    rigs = sorted(p for p in (ROOT / "art_source/3d").glob("*/*/rig.glb")
                  if p.parts[-3] not in SKIP and (not cities or p.parts[-3] in cities))
    for rig in rigs:
        city, key = rig.parts[-3], rig.parts[-2]
        out = ROOT / "assets/portraits" / city / f"{key}.png"
        if (city, key) in BROKEN or (out.exists() and not force):
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        raw = rig.parent / "portrait.png"
        r = subprocess.run([str(BLENDER), "-b", "-P", str(ROOT / "tools/sprite3d/portrait.py"), "--",
                            "--model", str(rig), "--out", str(raw)], capture_output=True, text=True)
        if r.returncode or not raw.exists():
            print("ОШИБКА", city, key, r.stderr[-400:], flush=True)
            continue
        grade(Image.open(raw).resize((256, 256), Image.LANCZOS), portrait=True).save(out)
        print("готово", city, key, flush=True)


if __name__ == "__main__":
    main()
