"""Скачать модели Poly Haven (CC0) из godot/data/prop_models.json в godot/assets/ph/<id>/ (glTF, 1k).

  python3 tools/godot/polyhaven.py [--res 1k]
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "godot")
UA = {"User-Agent": "wr-asset-fetch/1.0"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def main(res="1k"):
    rules = json.load(open(os.path.join(ROOT, "data/prop_models.json")))["rules"]
    ids = sorted({m for _, m in rules} | set(json.load(open(os.path.join(ROOT, "data/prop_models.json"))).get("extra", [])))
    for mid in ids:
        out = os.path.join(ROOT, "assets/ph", mid)
        if os.path.exists(os.path.join(out, f"{mid}.gltf")):
            continue
        files = json.loads(get(f"https://api.polyhaven.com/files/{mid}"))
        g = files["gltf"].get(res) or files["gltf"][sorted(files["gltf"])[0]]
        g = g["gltf"]
        os.makedirs(out, exist_ok=True)
        for rel, f in g["include"].items():
            p = os.path.join(out, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(get(f["url"]))
        open(os.path.join(out, f"{mid}.gltf"), "wb").write(get(g["url"]))
        print("ok", mid, flush=True)


if __name__ == "__main__":
    main(*(sys.argv[1:2] or ["1k"]))
