"""
Постель на полу (29.10, каморка Ноа: «не понятно, что тут, какой посыл»). Беглянка спит не на койке, а на
тюфяке, брошенном на пол чулана: матрас с подушкой и серым церковным одеялом без кроватной рамы. Рисунок
взят из ht_bed_single (hotel_1_004): вырезан матрас без спинок и ножек, клетчатое гостиничное одеяло
перекрашено в серое шерстяное, под тюфяком — тень на полу.

  .venv/bin/python tools/make_floor_bed.py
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

src = props.image("ht_bed_single")                       # 50×91 в игровом масштабе
mat = src.subsurface((3, 11, 44, 66)).copy()            # матрас, подушка, одеяло — без рамы
w, h = mat.get_size()
for y in range(h):
    for x in range(w):
        r, g, b, a = mat.get_at((x, y))
        if not a:
            continue
        if y > 24:                                       # одеяло: серо-синяя шерсть вместо гостиничной клетки
            v = (r + g + b) / 3 / 255
            mat.set_at((x, y), (int(70 + 70 * v), int(76 + 70 * v), int(92 + 70 * v), a))
out = pygame.Surface((w + 4, h + 4), pygame.SRCALPHA)
shadow = pygame.Surface((w, h), pygame.SRCALPHA)
shadow.fill((0, 0, 0, 90))
out.blit(shadow, (3, 4))                                 # тюфяк лежит на полу — тень вниз-вправо
out.blit(mat, (0, 0))
name = "x_floor_bed"
pygame.image.save(out, os.path.join(props.PROPS_DIR, name + ".png"))
INDEX = os.path.join("assets", "town", "index.json")
index = json.load(open(INDEX, encoding="utf-8"))
index[name] = {"page": None, "rect": None, "size": list(out.get_size()), "made_by": "tools/make_floor_bed.py"}
with open(INDEX, "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=1)
print(name, out.get_size())

# хлеб от Эли на ящике у постели: левая буханка из лотка с хлебом (bazaar_2_002), лёжа — повёрнута на бок
loaf = props.pack_image("pk:bazaar/bazaar_2_002").subsurface((15, 45, 12, 18)).copy()
loaf = pygame.transform.rotate(loaf, 90)
name = "x_bread"
pygame.image.save(loaf, os.path.join(props.PROPS_DIR, name + ".png"))
index[name] = {"page": None, "rect": None, "size": list(loaf.get_size()), "made_by": "tools/make_floor_bed.py"}
with open(INDEX, "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=1)
print(name, loaf.get_size())
