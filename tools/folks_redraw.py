"""Перерисовка жителей-«деревенщин» под постапокалипсис Fallout 2 — Tripo image-to-image, 5 кр. за вид.

  python3 tools/folks_redraw.py makar boris ... [--try N]
Исходник: art_source/3d/<город>/<ключ>/views/front.png (вид спереди, по нему Tripo строит модель).
Выход: art_source/3d/<город>/<ключ>/redraw/front_<N>.png — смотреть глазами; принятый кладётся в views/front.png,
старый вид — в views/_village/, после чего модель пересобирается (tripo_hero.py, шаги model/lowpoly/rig заново).
"""
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "sprite3d"))
import tripo_hero as T  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KEEP = ("Keep EXACTLY the same framing: one full-body front view of the same person on a plain white background, "
        "same pose with arms down at the sides, same body proportions, age and face, same scale, same painterly "
        "realistic game-art style and lighting. Restyle ONLY the clothing and props into a post-apocalyptic "
        "retro-futuristic 1950s American wasteland, like the classic isometric RPGs of the late 1990s: clothes "
        "scavenged from pre-war America (diner, gas station, post office, army surplus, denim, leather), sun-bleached, "
        "dusty, desert grime. NOT a peasant, NOT a Russian villager, NOT medieval: no fur hats, no ear-flap hats, no "
        "headscarves tied under the chin, no padded quilted jackets, no felt boots, no striped sailor shirts. ")
FOLKS = {
    "makar": ("fifteen", "Small round old man with the same big white spade beard. A sun-faded navy pre-war mailman "
              "jacket with brass buttons and a torn post office patch, a 1950s bus driver flat cap, suspenders, "
              "patched brown work trousers, worn leather work boots, a short push broom made from a car wiper "
              "and a broomstick tucked under the arm."),
    "boris": ("fifteen", "Same grey-bearded radio operator. Ochre leather jacket with a metal shoulder plate, under it "
              "a faded olive army surplus t-shirt with a stenciled unit number (no stripes), old aviator radio "
              "headphones around the neck, a portable field radio on a strap with a whip antenna, cargo trousers, "
              "combat boots, a machete in a leather sheath on the belt."),
    "marta": ("fifteen", "Same sturdy sun-tanned widow. Hair tied back with a faded red bandana knotted on top in 1950s "
              "workwoman style, rolled-sleeve faded denim work shirt, patched dungarees, a scuffed leather tool apron, "
              "a coil of rope goat halter in hand, a kitchen knife on the belt, heavy work boots."),
    "tikhon": ("fifteen", "Same massive bearded hunter. A shoulder pauldron made of a giant beetle shell, a cracked "
               "leather hunting vest over a sleeveless faded american football jersey with a number, wide belt with "
               "pouches, a bandaged knee, patched canvas trousers, worn boots, a handmade spear with a car-spring "
               "blade on his back. No fur collar."),
    "agafya": ("baker", "Same tiny wrinkled widow about seventy. A black 1950s mourning dress with a small black "
               "pillbox hat and a short lace veil over grey hair (no headscarf), a darned grey cardigan, an apron "
               "with cactus stains, holding a kerosene hurricane lantern in one hand and a cactus pad in a tin can "
               "in the other, old lace-up shoes."),
    "ulyana": ("baker", "Same old beggar woman about seventy, a former music teacher. A moth-eaten tweed coat over "
               "several mismatched knitted scarves wound around the neck (not on the head), uncovered thin grey hair "
               "in a messy bun, fingerless gloves showing frost-scarred fingers, a cracked pair of reading glasses on "
               "a chain, a canvas satchel with torn sheet music sticking out, worn ankle boots."),
    "baker_folk_b": ("baker", "Same round-faced cook about forty with red hands. A white paper diner cook cap over her "
                     "hair (no kerchief), a stained white diner apron over a faded checkered 1950s waitress dress, "
                     "a copper ring hanging on a cord around the neck, a big steel ladle in one hand, a kitchen knife "
                     "tucked in the apron string, sensible shoes."),
    "serafima": ("needles", "Same quiet woman in grey. Grey hair pinned up and uncovered under a faded grey 1950s "
                 "cloche-style felt hat (no headscarf), a long grey wool cardigan over a faded print house dress, "
                 "a worn leather handbag on the arm, darned stockings, scuffed low shoes."),
    "polya": ("needles", "Same elderly cleaning woman. Hair in a hairnet with a few pin curls (no headscarf), a faded "
              "blue pre-war janitorial service smock with a stitched name tag, rubber gloves tucked in the pocket, "
              "a tin bucket and a push broom made from a car wiper, rolled-down socks and worn work shoes."),
}


def one(key, n):
    city, prompt = FOLKS[key]
    home = ROOT / "art_source/3d" / city / key
    out = home / "redraw" / f"front_{n}.png"
    if out.exists():
        return key, n, "уже есть"
    out.parent.mkdir(exist_ok=True)
    src = home / "views" / "_village" / "front.png"
    src = src if src.exists() else home / "views" / "front.png"
    tmp = home / "redraw" / f"_{n}"
    res = T.run(["generate", "image-to-image", str(src), "--prompt", KEEP + prompt], out=tmp)
    files = list(tmp.rglob("generated_image.png"))
    if not files:
        return key, n, f"ОШИБКА {res}"
    shutil.copy(files[0], out)
    shutil.rmtree(tmp, ignore_errors=True)
    return key, n, res.get("credits_consumed")


if __name__ == "__main__":
    keys = [a for a in sys.argv[1:] if not a.startswith("--") and not a.isdigit()] or list(FOLKS)
    n = int(sys.argv[sys.argv.index("--try") + 1]) if "--try" in sys.argv else 0
    with ThreadPoolExecutor(1) as ex:   # больше — «concurrency limit» у Tripo
        for key, i, r in ex.map(lambda k: one(k, n), keys):
            print(key, i, r, flush=True)
