"""Кадр «как в игре» для каждого врага с 3D-моделью: поза покоя, вполоборота (se), игровая камера и свет.

  python3 tools/sprite3d/enemy_stills.py [KEY …]

Берёт art_source/3d/enemies/<ключ>/rig.glb (или model.glb — у роботов без скелета), рост из
data/city_art/enemies.json (как build_city: height × 0.84, не больше 120). Выход:
art_source/3d/enemies/<ключ>/still_se.png — кадр игрового размера (клетка 179). Его показывает
act1_gallery.py, пока полный набор движений врага не отрендерен.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BLENDER = Path("~/opt/blender-5.3.0-linux-x64/blender").expanduser()


def still(key, spec):
    home = ROOT / "art_source/3d/enemies" / key
    model = next((p for p in (home / "rig.glb", home / "model.glb") if p.exists()), None)
    if model is None:
        return "нет модели"
    h = min(120, round(spec.get("height", 130) * 0.84))
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([str(BLENDER), "-b", "-P", str(ROOT / "tools/sprite3d/render.py"), "--",
                            "--model", str(model), "--out", tmp, "--height", str(h), "--still", "--dirs", "se"],
                           capture_output=True, text=True)
        frames = sorted(Path(tmp).rglob("se/*.png"))
        if not frames:
            return "ОШИБКА " + (r.stderr or r.stdout)[-400:]
        im = Image.open(frames[0])
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)   # рендер с запасом ×2, как в игре
        im.save(home / "still_se.png")
    return f"рост {h}"


if __name__ == "__main__":
    cast = json.loads((ROOT / "data/city_art/enemies.json").read_text())["cast"]
    for k in sys.argv[1:] or list(cast):
        print(k, still(k, cast[k]), flush=True)
