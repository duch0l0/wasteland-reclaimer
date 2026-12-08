"""Перерисовка домашних зверей Пятнадцатой (и турели) под пустошь Fallout 2 — Tripo image-to-image, 5 кр. за лист.

  python3 tools/beasts_redraw.py [dog cat ...] [--try N]
Исходник: art_source/cities/fifteen/<ключ>.png (лист из трёх видов) или art_source/bestiary15/<ключ>.png.
Выход: art_source/cities/fifteen/redraw/<ключ>_<N>.png — смотреть глазами; принятый кладётся поверх исходника,
старый — в art_source/cities/fifteen/_neutral/.
"""
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "sprite3d"))
import tripo_hero as T  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CITY = ROOT / "art_source/cities/fifteen"
OUT = CITY / "redraw"
KEEP = ("Character turnaround sheet of ONE single animal on a plain white background: exactly three full-body views "
        "of the SAME individual side by side in one horizontal row — front view, left side profile, back view — "
        "identical size and proportions in every view, standing pose, nothing else on the sheet. Same painterly "
        "realistic game-art style and lighting as the source. Make it belong to a harsh "
        "post-apocalyptic 1950s American desert wasteland, like the classic isometric RPGs of the late 1990s: "
        "a survivor animal two hundred years after a nuclear war — lean and scarred, sun-bleached and dusty, subtle "
        "radiation mutation, gear improvised from pre-war junk. Gritty and a bit unsettling, not cute, not a farm "
        "picture-book animal, but still clearly readable as the same species. ")
BEASTS = {
    "dog": "The hero's loyal companion dog: a huge shepherd-type wasteland mutt on steroids — rust-red and sandy coat "
           "(not black and tan), massively muscular chest, neck and shoulders, thick legs with big paws, broad heavy "
           "jaw, one ear cropped by an old bite, scars across the muzzle, patches of bare scarred skin, alert amber "
           "eyes. A wide collar made of a car seat belt with a dented bottle cap tag, a piece of tire rubber strapped "
           "over the chest as light armor. Powerful and intimidating, but clearly a good dog.",
    "stray": "Feral grey-brown yard dog: matted wiry coat with bald radiation patches, a crooked healed jaw showing "
             "teeth, scars across the muzzle, a frayed rope stub around the neck, gaunt and watchful.",
    "cat": "Tough grey tabby wasteland cat: patchy fur, a notched ear, a third small extra ear bud from mutation, "
           "a long scarred tail with a kink, a tiny bell made from a rifle cartridge on a wire collar.",
    "chicken": "Wasteland hen: mottled sand-and-rust feathers with bald pink patches, a double comb, an extra "
               "vestigial third leg clearly visible under the belly, scaly grey legs, beady mutant eyes — still a "
               "laying hen. No bags, no straps, no gear.",
    "brahmin": "Two-headed pack cattle: tough leathery hide with bald scarred patches and lumpy growths, broken "
               "uneven horns, a saddle made from a car bench seat, saddlebags of old army canvas and a jerrycan, "
               "a rusty license plate hanging as a tag.",
    "maruska": "Two-headed goat: light grey coat with bald patches, uneven broken horns on one head, a frayed rope "
               "collar with a tin can bell, a brand mark on the flank.",
    "kolbasa": "Stocky long-bodied short-legged spotted mongrel: scruffy coat with bald spots, a scar across the nose, "
               "a cheerful but battle-worn face with a missing tooth, a collar of braided electrical wire with a "
               "pre-war dog license tag.",
    "turret": "Pre-war 1950s retro-futuristic security turret: rounded streamline chrome-and-enamel body in faded "
              "cream and military green, a single big red glass optic lens like a vintage car tail light, twin "
              "stubby barrels with cooling fins, chipped paint, rust streaks, faded stenciled number 57 and a "
              "peeling 'U.S. GOVERNMENT PROPERTY' style plate (no real logos), cables to a heavy riveted pedestal.",
}


def src(key):
    p = CITY / "_neutral" / f"{key}.png"
    if p.exists():
        return p
    p = CITY / f"{key}.png"
    return p if p.exists() else ROOT / "art_source/bestiary15" / f"{key}.png"


def one(key, n):
    out = OUT / f"{key}_{n}.png"
    if out.exists():
        return key, n, "уже есть"
    OUT.mkdir(exist_ok=True)
    tmp = OUT / f"_{key}_{n}"
    res = T.run(["generate", "image-to-image", str(src(key)), "--prompt", KEEP + BEASTS[key]], out=tmp)
    files = list(tmp.rglob("generated_image.png"))
    if not files:
        return key, n, f"ОШИБКА {res}"
    shutil.copy(files[0], out)
    shutil.rmtree(tmp, ignore_errors=True)
    return key, n, res.get("credits_consumed")


if __name__ == "__main__":
    keys = [a for a in sys.argv[1:] if not a.startswith("--") and not a.isdigit()] or list(BEASTS)
    n = int(sys.argv[sys.argv.index("--try") + 1]) if "--try" in sys.argv else 0
    for k in keys:   # по одному: больше — «concurrency limit» у Tripo
        try:
            print(*one(k, n), flush=True)
        except SystemExit as e:
            print(k, n, "ОШИБКА", str(e)[:200], flush=True)
