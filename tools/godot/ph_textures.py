"""Текстуры Poly Haven (CC0) для домов: цвет, нормали, ARM (затенение/шероховатость/металл), 1k.

  python3 tools/godot/ph_textures.py id1 id2 …   → art_source/3d/_lib/tex/<id>/{diff,nor,arm}.jpg
"""
import json
import os
import sys
import urllib.request

UA = {"User-Agent": "wr-asset-fetch/1.0"}
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "art_source/3d/_lib/tex")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


for tid in sys.argv[1:]:
    d = os.path.join(OUT, tid)
    if os.path.exists(os.path.join(d, "diff.jpg")):
        continue
    f = json.loads(get(f"https://api.polyhaven.com/files/{tid}"))
    os.makedirs(d, exist_ok=True)
    for key, name in (("Diffuse", "diff"), ("nor_gl", "nor"), ("arm", "arm")):
        if key in f:
            data = get(f[key]["1k"]["jpg"]["url"])
            if len(data) < 1000:
                raise SystemExit(f"{tid}: пустой файл {name}")
            open(os.path.join(d, name + ".jpg"), "wb").write(data)
    print("ok", tid, flush=True)
