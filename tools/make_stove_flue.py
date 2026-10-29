"""
Печки с дымоходом: у спрайта набора короткий обрубок трубы, который кончается посреди стены (куда дым?).
Наращиваем трубу тем же чугуном до потолка (верх лица стены) с хомутом на входе; под печку — железный лист,
чтобы угли не падали на пол. Рисунок берётся из самой печки — гамма и пиксели свои.

  .venv/bin/python tools/make_stove_flue.py
"""
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))
from src import props  # noqa: E402

T = 48
INDEX = os.path.join("assets", "town", "index.json")


def flue(src, x0, x1, body_y, rise, sh=6):
    """Труба x0..x1 (по картинке печки) поднимается на rise пикселей; образец чугуна — строки body_y…+sh
    (sh=1 — гладкая труба, если у обрубка поперечные кольца)."""
    w, h = src.get_size()
    out = pygame.Surface((w, h + rise), pygame.SRCALPHA)
    out.blit(src, (0, rise))
    strip = src.subsurface((x0, body_y, x1 - x0, sh)).copy()
    for y in range(0, rise + body_y, sh):                       # тело трубы до самого обрубка (закрывает его колпак)
        out.blit(strip, (x0, y))
    dark = strip.get_at((1, 0))
    for ry in (rise // 2, rise + 2):                           # стык колен трубы
        pygame.draw.rect(out, dark, (x0 - 1, ry, x1 - x0 + 2, 2))
    pygame.draw.rect(out, dark, (x0 - 3, 0, x1 - x0 + 6, 4))   # хомут: здесь труба уходит в потолок
    return out


def plate(w, h):
    """Железный лист под печкой: тёмный, с заклёпками по углам, чуть потёртый край."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (58, 58, 62), (0, 0, w, h), border_radius=3)
    pygame.draw.rect(s, (84, 84, 90), (0, 0, w, h), 2, border_radius=3)
    pygame.draw.line(s, (40, 40, 44), (3, h - 3), (w - 4, h - 3), 1)
    for rx, ry in ((5, 5), (w - 6, 5), (5, h - 6), (w - 6, h - 6)):
        pygame.draw.rect(s, (120, 120, 126), (rx - 1, ry - 1, 2, 2))
    return s


index = json.load(open(INDEX, encoding="utf-8"))
made = {
    # печка west_2_018: обрубок x 26..39, чугун без колпака со строки 6; поднимаем трубу на клетку — до потолка
    "x_stove_flue": flue(props.pack_image("pk:west/west_2_018"), 26, 40, 6, T),
    # кухонная плита west_5_026: труба x 31..46, гладкий чугун; плиту ставят вплотную к стене (oy −12) — труба короче
    "x_cookstove_flue": flue(props.pack_image("pk:west/west_5_026"), 31, 47, 8, T - 12, sh=1),
    "x_stove_plate": plate(80, 40),
}
for name, img in made.items():
    pygame.image.save(img, os.path.join(props.PROPS_DIR, name + ".png"))
    index[name] = {"page": None, "rect": None, "size": list(img.get_size()), "made_by": "tools/make_stove_flue.py"}
    print(name, img.get_size())
with open(INDEX, "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=1)
