"""Враги акта I без вшитого оружия — Tripo image-to-image, 5 кр. за вид (08.12).

  python3 tools/unarm_redraw.py sniper cult_guard ... [--try N]

Зачем: Tripo строит одну сетку на всё, оружие в руке сплавляется с кистями и грудью (пилот снайпера 08.12:
стволы двоятся, в смерти обрубок в руке, вырезать — дыра в теле). В бою у врага настоящее оружие из
art_source/3d/_lib/weapons (build_city "weapon"), оно же падает в лут — поэтому модель нужна с пустыми руками.
Исходник: art_source/3d/enemies/<ключ>/views/front.png. Выход: .../redraw/front_<N>.png — смотреть глазами;
принятый кладётся в views/front.png, старый — в views/_armed/, затем tripo_hero.py enemies KEY --force model,lowpoly,rig.
"""
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "sprite3d"))
import tripo_hero as T  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KEEP = ("Keep EXACTLY the same character: same face, body, proportions, clothing, armor, colours, accessories, "
        "same painterly realistic game-art style and lighting, one full-body front view on a plain white background, "
        "same scale. The ONLY change: remove every weapon from the hands and from in front of the body. Both hands "
        "are EMPTY, open and relaxed, arms hanging down at the sides slightly away from the hips, nothing held, "
        "nothing crossing the chest or the belly, the torso and clothing fully visible where the weapon was. ")
WHAT = {
    "sniper": "Remove the scoped rifle held across the body; the rifle sling too.",
    "cult_guard": "Remove the submachine gun held at the hip and its strap.",
    "feral_marine": "Remove the rifle held in the hands.",
    "morrow_boss": "Remove the rifle held in the hand and the rifle slung on the back; keep the helmet.",
    "raider_elite": "Remove the spiked club from the hand. Stand upright, not crouching.",
    "ratman_boss": "Remove the stick from the paw; both paws empty, the rat creature otherwise identical.",
    "river_guard_e": "Remove the road-sign shield from the hand and the rifle slung on the back; keep the traffic "
                     "cone hat and the yellow-black chevron clothing.",
}


FOLK = ("Remove whatever is held in the hands or carried in front of the body (tools, bags, books, baskets, "
        "lanterns, brooms, bottles, towels, instruments, weapons, a cane or a cart). Keep things worn on the belt, "
        "back or shoulders only if they do not touch the hands. Same person exactly otherwise.")
VILLAGERS = {
    "fifteen": "silas mo lenny marta doc ada dale loner walt miss_lane ghoul_kid_b mila zina pashka glasha tasya makar",
    "baker": "hollis baker_folk_a baker_folk_b baker_folk_d acolyte_a dorin agafya lidiya ulyana",
    "zzyzx": "nurse_ava pilgrim_hank mirra tonya esfir ignat_b polina irma feliks zakhar",
    "needles": "billy preacher_eli river_guard gambler_lou fisher_joe fishmonger needles_girl warehouse_kate serafima "
               "tikhon_n yegor_n dominika polya",
}


def one(key, n):
    city, key = key.split(":") if ":" in key else ("enemies", key)
    home = ROOT / "art_source/3d" / city / key
    out = home / "redraw" / f"front_{n}.png"
    if out.exists():
        return key, n, "уже есть"
    out.parent.mkdir(exist_ok=True)
    src = home / "views" / "_armed" / "front.png"
    src = src if src.exists() else home / "views" / "front.png"
    tmp = home / "redraw" / f"_{n}"
    res = T.run(["generate", "image-to-image", str(src), "--prompt", KEEP + WHAT.get(key, FOLK)], out=tmp)
    files = list(tmp.rglob("generated_image.png"))
    if not files:
        return key, n, f"ОШИБКА {res}"
    shutil.copy(files[0], out)
    shutil.rmtree(tmp, ignore_errors=True)
    return key, n, res.get("credits_consumed")


if __name__ == "__main__":
    keys = [a for a in sys.argv[1:] if not a.startswith("--") and not a.isdigit()] or list(WHAT)
    if keys == ["villagers"]:      # 08.12, автор: «все жители с пустыми руками»
        keys = [f"{c}:{k}" for c, ks in VILLAGERS.items() for k in ks.split()]
    n = int(sys.argv[sys.argv.index("--try") + 1]) if "--try" in sys.argv else 0
    with ThreadPoolExecutor(1) as ex:   # больше — «concurrency limit» у Tripo
        for key, i, r in ex.map(lambda k: one(k, n), keys):
            print(key, i, r, flush=True)
