"""Картинки прибора «ПУЛЬС» (окно журнала) — Tripo banana_pro, 15 кр. за картинку.

  python3 tools/puls_art.py body [n]   — корпус: стальная панель слева, пустой экран справа (n вариантов)
  python3 tools/puls_art.py button     — кнопка-вкладка, пустая
Оригиналы — art_source/ui/puls/<имя>_<i>/tripo-out; в игру режет tools/build_puls_skin.py.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "sprite3d"))
import tripo_hero as T  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "art_source/ui/puls"
STYLE = ("hand-painted game UI art, worn riveted dark steel with rust stains, scratched gunmetal, small brass "
         "accents, warm dim light, gritty post-apocalyptic 1950s industrial look, crisp clean edges")
PROMPTS = {
    "body": ("Game UI asset, straight front orthographic view of a wide horizontal casing of a rugged handheld "
             "field terminal, proportions exactly 2 to 1, filling the image width. On the right about 82% of the width: "
             "one large EMPTY recessed rectangular screen opening with a thick bevelled steel bezel, the glass "
             "is flat pure black, nothing on it. On the left a narrow vertical plain steel control plate: "
             "a small blank brass nameplate at the top, the middle of the plate is FLAT EMPTY smooth metal "
             "(no buttons), a round speaker grille near the bottom, corner screws. No text, no letters, no "
             "numbers, no logos, no icons anywhere. " + STYLE + ". Isolated on a pure white background, flat even "
             "lighting, no perspective, no drop shadow."),
    "button": ("Game UI asset, straight front view of ONE wide rectangular chunky mechanical push key for a "
               "rugged field terminal, proportions 4 to 1, a thick worn brass bezel around a dark matte bakelite "
               "face, the face is completely blank and flat, small screws at the ends. No text, no letters, no "
               "icons, no lamp. " + STYLE + ". Isolated on a pure white background, flat even lighting, no shadow."),
}


def one(name, i):
    d = OUT / f"{name}_{i}"
    if list(d.rglob("generated_image.png")):
        return name, i, "уже есть"
    d.mkdir(parents=True, exist_ok=True)
    res = T.run(["generate", "text-to-image", "--model", "banana_pro", PROMPTS[name]], d / "tripo-out")
    return name, i, res.get("credits_consumed", res)


if __name__ == "__main__":
    name = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(lambda i: one(name, i), range(n)):
            print(*r)
