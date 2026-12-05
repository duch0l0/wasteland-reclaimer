"""
Свои объекты карт, которых нет в наборе «wasteland town», — рисуются кодом:

  x_grave        могильный холмик (обыскивается лопатой)
  x_cross        деревянный крест          x_tombstone  надгробие
  x_vault_door   дверь-шестерня Убежища 57 в скале (снаружи)
  x_vault_gear   та же дверь изнутри убежища (x_vault_gear12 — с номером 12, Мертвоград)
  x_manhole      люк ливнёвки (спуск)      x_ladder     лестница наверх с полосой света
  x_board        доска объявлений          x_sandbags   мешки с песком (низкое укрытие)
  x_cliff        скала (кусок обрыва)      x_pipe       ржавая труба у стены (только у стены!)
  x_pipe_stack   штабель труб лёжа на подкладках
  x_puddle       лужа с тиной (пол)        x_vault_sign табличка «57» Safe-Tec
  x_barrel_boom  красная бочка с горючим — взрывается от выстрела
  x_thermometer  Термометр Бейкера — «самый высокий градусник в мире», стрелка на 134 °F

Ещё здесь — описания объектов из набора «War ruins» (RUINS ниже: картинки уже нарезаны
tools/slice_ruins.py, рисовать ничего не надо — только имя, масштаб и пятно на земле).

Рисуем в половинном размере и увеличиваем вдвое без сглаживания — в тон
пиксель-арту персонажей. Картинки ложатся в assets/town/props/, размеры —
в assets/town/index.json, описания — в data/props.json (добавляются, если
их там нет; уже заданные поля не трогаются).

Запуск из папки game_project:  .venv/bin/python tools/make_props.py
"""
import json
import math
import os
import random
import sys

import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "town", "props")
INDEX = os.path.join(ROOT, "assets", "town", "index.json")
CATALOG = os.path.join(ROOT, "data", "props.json")
sys.path.insert(0, ROOT)          # vault_door_cliff берёт куски наборов через src.props

INK = (20, 16, 14)
rnd = random.Random(57)


def canvas(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def px(s, x, y, c):
    if 0 <= x < s.get_width() and 0 <= y < s.get_height():
        s.set_at((int(x), int(y)), c)


def rect(s, x, y, w, h, c):
    pygame.draw.rect(s, c, (x, y, w, h))


def outline(s, color=INK):
    """Контур в 1 пиксель вокруг непрозрачного."""
    w, h = s.get_size()
    src = s.copy()
    for y in range(h):
        for x in range(w):
            if src.get_at((x, y)).a:
                continue
            if any(0 <= x + dx < w and 0 <= y + dy < h and src.get_at((x + dx, y + dy)).a > 100
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                s.set_at((x, y), color)
    return s


def noise(s, colors, n, area=None):
    x0, y0, w, h = area or (0, 0, *s.get_size())
    for _ in range(n):
        x, y = x0 + rnd.randrange(w), y0 + rnd.randrange(h)
        if s.get_at((x, y)).a > 200:
            s.set_at((x, y), rnd.choice(colors))


# ------------------------------------------------------------ рисунки (половинный размер)

def grave():
    s = canvas(24, 16)
    pygame.draw.ellipse(s, (92, 70, 48), (1, 4, 22, 11))
    pygame.draw.ellipse(s, (120, 94, 64), (3, 4, 17, 7))
    noise(s, [(70, 52, 36), (140, 112, 78), (104, 80, 56)], 40)
    return outline(s)


def cross():
    s = canvas(14, 26)
    rect(s, 6, 2, 3, 22, (110, 78, 48))
    rect(s, 2, 7, 11, 3, (110, 78, 48))
    rect(s, 7, 2, 1, 22, (146, 106, 66))
    rect(s, 2, 7, 11, 1, (146, 106, 66))
    pygame.draw.ellipse(s, (80, 60, 40), (3, 22, 9, 4))
    return outline(s)


def tombstone():
    s = canvas(16, 20)
    pygame.draw.ellipse(s, (130, 128, 122), (2, 1, 12, 10))
    rect(s, 2, 6, 12, 12, (130, 128, 122))
    rect(s, 3, 3, 4, 14, (156, 154, 146))
    rect(s, 5, 9, 6, 1, (90, 88, 84))
    rect(s, 5, 12, 5, 1, (90, 88, 84))
    rect(s, 1, 17, 14, 3, (86, 70, 50))
    noise(s, [(110, 108, 104), (90, 110, 70)], 14, (2, 2, 12, 14))
    return outline(s)


def cliff(w=48, h=40):
    s = canvas(w, h)
    pts = [(0, h)] + [(x, 6 + int(5 * math.sin(x * 0.5) + rnd.randrange(3))) for x in range(0, w + 1, 4)] + [(w, h)]
    pygame.draw.polygon(s, (104, 84, 62), pts)
    for y in range(h):
        for x in range(w):
            c = s.get_at((x, y))
            if c.a:
                k = (y / h) * 0.5
                shade = (int(104 - 40 * k), int(84 - 34 * k), int(62 - 26 * k))
                if rnd.random() < 0.08:
                    shade = tuple(v + 18 for v in shade)
                s.set_at((x, y), shade)
    for _ in range(7):  # трещины
        x, y = rnd.randrange(4, w - 4), rnd.randrange(10, h - 6)
        for k in range(rnd.randrange(3, 7)):
            px(s, x + k // 2, y + k, (58, 44, 32))
    return outline(s)


def vault_door(label="57"):
    """Скала с круглой дверью-шестернёй и жёлтой рамой (снаружи)."""
    s = cliff(96, 72)
    cx, cy, r = 48, 42, 22
    pygame.draw.circle(s, (40, 36, 34), (cx, cy), r + 4)              # проём
    gear(s, cx, cy, r, label)
    for k in range(-26, 27, 4):                                          # жёлто-чёрная рама
        col = (220, 180, 40) if (k // 4) % 2 == 0 else (30, 28, 26)
        px(s, cx + k, cy - r - 6, col)
        px(s, cx + k + 1, cy - r - 6, col)
    return s


def vault_door_cliff(label="11"):
    """Дверь убежища, врезанная в обрыв плато из набора desert-natural: сверху песок плато, ниже — каменный
    фасад обрыва (те же куски, что у скал вокруг), в фасаде — тёмный проём, жёлто-чёрная рама и шестерня."""
    from src import props as PP
    face = PP.pack_image("pk:desnat/p1/10,14,2,2")              # 96×96: верх — песок, низ — камень
    s = pygame.Surface((192, 144), pygame.SRCALPHA)
    s.blit(face, (0, 48))
    s.blit(face, (96, 48))
    cx, cy, r = 96, 100, 30
    pygame.draw.rect(s, (34, 30, 28), (cx - r - 8, cy - r - 4, 2 * r + 16, r + 40))       # проём в скале
    pygame.draw.circle(s, (34, 30, 28), (cx, cy), r + 8)
    for k in range(-r - 8, r + 9, 6):                                                      # жёлто-чёрная рама
        col = (220, 180, 40) if (k // 6) % 2 == 0 else (30, 28, 26)
        pygame.draw.rect(s, col, (cx + k, cy - r - 10, 6, 4))
    gear(s, cx, cy, r, label)
    pygame.draw.rect(s, (70, 64, 58), (cx - r - 14, 139, 2 * r + 28, 5))                  # порог
    return s


def gear(s, cx, cy, r, label="57"):
    teeth = 10
    for i in range(teeth):
        a = i / teeth * math.tau
        tx, ty = cx + math.cos(a) * r, cy + math.sin(a) * r
        pygame.draw.circle(s, (120, 124, 128), (int(tx), int(ty)), 4)
    pygame.draw.circle(s, (132, 136, 140), (cx, cy), r - 1)
    pygame.draw.circle(s, (160, 164, 168), (cx - 3, cy - 3), r - 7)
    pygame.draw.circle(s, (104, 108, 112), (cx, cy), r - 9)
    pygame.draw.circle(s, (132, 136, 140), (cx, cy), 5)
    font = pygame.font.Font(None, 20)
    t = font.render(label, False, (230, 190, 50))
    s.blit(t, t.get_rect(center=(cx, cy + 1)))


def vault_gear(label="57"):
    s = canvas(64, 64)
    pygame.draw.circle(s, (46, 50, 58), (32, 32), 31)
    gear(s, 32, 32, 22, label)
    return outline(s)


def manhole():
    s = canvas(22, 16)
    pygame.draw.ellipse(s, (58, 58, 62), (0, 0, 22, 16))
    pygame.draw.ellipse(s, (84, 84, 90), (2, 2, 18, 12))
    for x in range(5, 18, 3):
        rect(s, x, 4, 1, 8, (36, 36, 40))
    return outline(s)


def ladder(h=40):
    """Лестница к люку. Свет из люка — не плашка, а конус: ярче всего наверху, к полу и к краям
    сходит на нет (иначе лестница выглядит наклеенной — замечание автора 24.10)."""
    s = canvas(24, h)
    for y in range(h):
        t = y / (h - 1)                         # 0 — у люка, 1 — у пола
        half = 8 + 4 * t                        # конус расширяется книзу
        for x in range(24):
            d = abs(x + 0.5 - 12) / half
            if d < 1:
                a = 70 * (1 - t) ** 1.5 * (1 - d * d)
                if a >= 1:
                    px(s, x, y, (255, 240, 180, int(a)))
    for y in range(h):                          # стойки: внизу темнее — свет до пола не доходит
        k = 1 - 0.25 * y / (h - 1)
        c = tuple(int(v * k) for v in (120, 110, 96))
        rect(s, 6, y, 2, 1, c)
        rect(s, 16, y, 2, 1, c)
    for y in range(3, h, 6):
        k = 1 - 0.25 * y / (h - 1)
        rect(s, 6, y, 12, 2, tuple(int(v * k) for v in (150, 140, 120)))
    for x in range(4, 20):                      # тень у пола, где лестница упирается
        px(s, x, h - 1, (0, 0, 0, 60))
    return s


def pendant():
    """Лампа под потолком на шнуре: эмалированный абажур и горящая лампочка. Ставится движком над каждым
    пятном «потолочного» света (map lights), чтобы у света был видимый источник (замечание автора 27.10)."""
    s = canvas(18, 30)
    rect(s, 8, 0, 2, 17, (52, 48, 42))                       # шнур от потолка
    rect(s, 7, 16, 4, 2, (90, 84, 74))                       # патрон
    for y in range(7):                                       # конус абажура, светлая эмаль
        half = 2 + y
        c = (196 - y * 6, 186 - y * 6, 150 - y * 5)
        rect(s, 9 - half, 18 + y, half * 2, 1, c)
    rect(s, 1, 25, 16, 1, (120, 104, 70))                    # кромка
    rect(s, 3, 24, 12, 1, (255, 230, 160))                   # отсвет изнутри
    for r, a in ((6, 60), (4, 130), (2, 255)):               # лампочка
        glow = canvas(18, 30)
        pygame.draw.circle(glow, (255, 232, 160, a), (9, 26), r)
        s.blit(glow, (0, 0))
    return s


def partition_h():
    """Тонкая перегородка санузла (по горизонтали): кромка-верх в 6 px и невысокая стенка в кафеле со
    стороны ванной (юг, к камере). Толщина как у настоящей перегородки, а не целая клетка стены
    (замечание автора 27.10). Рисуется в половинном размере — make_props удваивает."""
    s = canvas(24, 20)
    rect(s, 0, 0, 24, 3, (226, 214, 190))                    # кромка: штукатурка
    rect(s, 0, 3, 24, 1, (150, 130, 104))
    for y in range(4, 20):                                   # стенка в голубом кафеле
        for x in range(24):
            c = (122, 168, 204) if ((x // 4) + (y // 4)) % 2 else (136, 182, 216)
            if x % 4 == 0 or y % 4 == 0:
                c = (200, 214, 226)
            px(s, x, y, c)
    rect(s, 0, 19, 24, 1, (90, 110, 130))                    # плинтус
    return s


def partition_v():
    """Тонкая перегородка санузла по вертикали: кромка у восточного края клетки. Поднята на высоту кафельной
    стенки (20 px вверх) — до самого угла, где сходится с горизонтальной перегородкой; та начинается
    со следующей клетки, поэтому кромка идёт вдоль её торца, а не поверх кафеля."""
    s = canvas(24, 44)
    rect(s, 17, 20, 3, 24, (0, 0, 0, 70))                    # тень на полу номера
    rect(s, 20, 0, 3, 44, (226, 214, 190))                   # кромка-верх
    rect(s, 20, 0, 1, 44, (150, 130, 104))
    rect(s, 23, 0, 1, 44, (150, 130, 104))
    return s


def partition_v_low():
    """Нижний кусок вертикальной перегородки (под проёмом двери санузла): ровно в клетку, вверх не тянется."""
    s = canvas(24, 24)
    rect(s, 17, 0, 3, 24, (0, 0, 0, 70))
    rect(s, 20, 0, 3, 24, (226, 214, 190))
    rect(s, 20, 0, 1, 24, (150, 130, 104))
    rect(s, 23, 0, 1, 24, (150, 130, 104))
    return s


def wall_cap():
    """Верх тонкой внутренней стены — полоса в полклетки поверх верхней половины фасада. Стена в два ряда
    (одни фасады) выглядит картонной, в три — бункером; с этой полосой толщина в полклетки, а створка
    в 1,5 клетки встаёт под неё, как под притолоку."""
    s = canvas(24, 12)
    rect(s, 0, 0, 24, 12, (30, 25, 22))
    rect(s, 0, 0, 24, 1, (196, 180, 150))                    # кромка со стороны комнаты
    rect(s, 0, 11, 24, 1, (196, 180, 150))                   # кромка над фасадом
    return s


def wall_cap_v():
    """Верх тонкой стены между комнатами — та же полоса в полклетки, что и x_wall_cap, только стоймя."""
    s = canvas(12, 24)
    rect(s, 0, 0, 12, 24, (30, 25, 22))
    rect(s, 0, 0, 1, 24, (196, 180, 150))
    rect(s, 11, 0, 1, 24, (196, 180, 150))
    return s


def board():
    s = canvas(40, 30)
    rect(s, 4, 18, 2, 12, (90, 64, 40))
    rect(s, 34, 18, 2, 12, (90, 64, 40))
    rect(s, 1, 2, 38, 20, (120, 86, 52))
    rect(s, 3, 4, 34, 16, (150, 112, 70))
    for x, y, w, h, c in ((5, 5, 8, 9, (230, 222, 196)), (15, 6, 7, 7, (240, 236, 214)),
                          (24, 5, 10, 8, (214, 204, 170)), (8, 14, 9, 5, (236, 230, 200)),
                          (22, 14, 8, 5, (200, 70, 60))):
        rect(s, x, y, w, h, c)
        for k in range(1, h - 1, 2):
            rect(s, x + 1, y + k, w - 2, 1, (130, 120, 100))
        px(s, x + w // 2, y, (200, 40, 40))
    return outline(s)


def sandbags():
    s = canvas(48, 18)
    for row, y in ((0, 8), (1, 2)):
        for i in range(4 - row):
            x = 2 + i * 11 + row * 6
            pygame.draw.ellipse(s, (170, 150, 110), (x, y, 13, 9))
            pygame.draw.ellipse(s, (196, 178, 136), (x + 2, y + 1, 8, 4))
    noise(s, [(150, 132, 96), (140, 122, 90)], 30)
    return outline(s)


def pipe():
    s = canvas(16, 36)
    rect(s, 4, 0, 8, 36, (120, 72, 40))
    rect(s, 5, 0, 2, 36, (170, 104, 60))
    rect(s, 2, 10, 12, 3, (90, 54, 30))
    rect(s, 2, 26, 12, 3, (90, 54, 30))
    noise(s, [(80, 110, 70), (140, 60, 30)], 12)
    return outline(s)


def pipe_stack():
    """Штабель ржавых труб на подкладках: три внизу, две сверху в ложбинах — лежат вдоль, торцы справа."""
    s = canvas(44, 24)
    rect(s, 5, 19, 4, 4, (92, 66, 40))                   # деревянные подкладки
    rect(s, 33, 19, 4, 4, (92, 66, 40))
    def bar(x, y):
        rect(s, x, y, 34, 6, (104, 98, 90))          # сталь, не дерево: рыжее читалось как дрова
        rect(s, x, y + 1, 34, 2, (152, 146, 136))         # блик сверху
        rect(s, x, y + 5, 34, 1, (62, 58, 54))
        rect(s, x + 9, y, 2, 6, (78, 74, 68))            # хомуты, как у стоячей трубы
        rect(s, x + 25, y, 2, 6, (78, 74, 68))
        pygame.draw.ellipse(s, (126, 120, 110), (x + 31, y, 6, 6))   # торец
        pygame.draw.ellipse(s, (30, 28, 26), (x + 32, y + 1, 4, 4))
    for i, x in enumerate((3, 5, 2)):                   # нижний ряд — от дальней к ближней
        bar(x, 8 + i * 4)
    for i, x in enumerate((4, 6)):                      # верхний — в ложбинах
        bar(x, 4 + i * 4)
    noise(s, [(150, 76, 36), (122, 62, 30), (170, 96, 50)], 90)          # ржавчина
    return outline(s)


def puddle():
    s = canvas(34, 16)
    pygame.draw.ellipse(s, (40, 60, 44, 200), (0, 2, 34, 13))
    pygame.draw.ellipse(s, (60, 86, 58, 200), (5, 4, 20, 6))
    px(s, 9, 5, (150, 190, 140))
    px(s, 20, 8, (150, 190, 140))
    return s


def vault_sign(label="57"):
    s = canvas(26, 20)
    rect(s, 1, 1, 24, 16, (40, 70, 140))
    rect(s, 2, 2, 22, 14, (52, 90, 170))
    font = pygame.font.Font(None, 18)
    t = font.render(label, False, (236, 200, 60))
    s.blit(t, t.get_rect(center=(13, 9)))
    rect(s, 12, 17, 2, 3, (80, 80, 84))
    return outline(s)


def barrel_boom():
    s = canvas(16, 22)
    rect(s, 2, 3, 12, 17, (170, 40, 30))
    rect(s, 3, 3, 3, 17, (210, 70, 50))
    for y in (6, 13):
        rect(s, 2, y, 12, 1, (110, 24, 20))
    pygame.draw.ellipse(s, (130, 30, 24), (2, 1, 12, 5))
    rect(s, 6, 8, 4, 4, (240, 200, 40))                 # знак «огнеопасно»
    px(s, 7, 9, (30, 24, 20))
    px(s, 8, 10, (30, 24, 20))
    return outline(s)


DIGITS = {"1": ["010", "110", "010", "010", "111"], "3": ["111", "001", "011", "001", "111"],
          "4": ["101", "101", "111", "001", "001"], "F": ["111", "100", "110", "100", "100"]}


def thermometer():
    """Термометр Бейкера: табло с цифрами наверху, белая колонна со шкалой и красным
    столбиком, бетонное основание. Половинный размер 32×200."""
    s = canvas(32, 200)
    rect(s, 2, 186, 28, 14, (120, 112, 100))           # основание
    rect(s, 2, 186, 28, 3, (150, 142, 128))
    noise(s, [(100, 92, 82), (138, 130, 116)], 30, (2, 189, 28, 11))
    rect(s, 9, 24, 14, 163, (206, 200, 184))           # колонна
    rect(s, 19, 24, 4, 163, (168, 160, 144))           # тень справа
    rect(s, 9, 24, 2, 163, (230, 226, 212))            # блик слева
    for y in range(34, 180, 8):                        # шкала
        rect(s, 9, y, 4 if (y // 8) % 2 else 3, 1, (70, 60, 52))
    rect(s, 15, 64, 3, 116, (176, 36, 28))             # столбик
    rect(s, 15, 64, 1, 116, (214, 70, 52))
    pygame.draw.circle(s, (176, 36, 28), (16, 180), 4)
    for _ in range(14):                                # ржавчина
        x, y = rnd.randint(9, 22), rnd.randint(26, 184)
        rect(s, x, y, rnd.randint(1, 2), rnd.randint(1, 4), (150, 90, 50))
    rect(s, 0, 0, 32, 24, (46, 44, 42))                # табло
    rect(s, 1, 1, 30, 22, (28, 26, 26))
    x = 3
    for ch in "134F":
        for row, line in enumerate(DIGITS[ch]):
            for col, bit in enumerate(line):
                if bit == "1":
                    rect(s, x + col * 2, 4 + row * 3, 2, 2, (238, 128, 44))
        x += 7
    rect(s, 4, 20, 24, 1, (90, 40, 30))
    outline(s)
    return s


def mesa_vault():
    """Столовая гора с дверью Убежища 57 в южном склоне (вид сверху-спереди)."""
    w, h = 336, 176
    s = canvas(w, h)
    top_h = 70                                   # плоская вершина
    # контур: неровная вершина, склон вниз к подножию
    ridge = [(x, 18 + int(10 * math.sin(x * 0.045) + 6 * math.sin(x * 0.13) + rnd.randrange(3))
              + int(max(0, 40 - min(x, w - x)) ** 1.35))                # плечи горы ниже вершины
             for x in range(0, w + 1, 6)]
    foot = [(x, h - 4 - int(4 * math.sin(x * 0.09)) - rnd.randrange(3)) for x in range(w, -1, -6)]
    pygame.draw.polygon(s, (120, 98, 72), ridge + foot)
    for y in range(h):
        for x in range(w):
            if not s.get_at((x, y)).a:
                continue
            if y < top_h + int(8 * math.sin(x * 0.05)):
                c = (134, 112, 82)                                   # вершина — светлее
            else:
                k = (y - top_h) / (h - top_h)
                c = (int(112 - 44 * k), int(90 - 38 * k), int(66 - 28 * k))   # склон темнеет к низу
                if (x + y // 3) % 17 == 0:                            # вертикальные рёбра породы
                    c = tuple(v - 16 for v in c)
            if rnd.random() < 0.06:
                c = tuple(max(0, min(255, v + rnd.choice((-14, 12)))) for v in c)
            s.set_at((x, y), c)
    for _ in range(40):                                               # камни и кусты на вершине
        x, y = rnd.randrange(10, w - 10), rnd.randrange(24, top_h - 6)
        if s.get_at((x, y)).a:
            pygame.draw.circle(s, rnd.choice([(96, 80, 60), (150, 130, 96), (90, 110, 60)]), (x, y), rnd.randrange(2, 4))
    for _ in range(14):                                               # трещины на склоне
        x, y = rnd.randrange(8, w - 8), rnd.randrange(top_h + 6, h - 20)
        for k in range(rnd.randrange(5, 12)):
            px(s, x + (k // 3) * rnd.choice((-1, 1)), y + k, (54, 42, 30))
    # проём и дверь-шестерня внизу посередине
    cx, cy, r = w // 2, h - 34, 26
    pygame.draw.rect(s, (60, 54, 48), (cx - r - 10, cy - r - 8, 2 * r + 20, 2 * r + 28))
    pygame.draw.circle(s, (34, 30, 28), (cx, cy), r + 5)
    gear(s, cx, cy, r)
    for k in range(-r - 10, r + 11, 4):                                # жёлто-чёрная рама
        col = (220, 180, 40) if (k // 4) % 2 == 0 else (30, 28, 26)
        pygame.draw.rect(s, col, (cx + k, cy - r - 10, 4, 3))
    pygame.draw.rect(s, (84, 80, 76), (cx - r - 12, h - 8, 2 * r + 24, 6))   # порог
    return outline(s)


def rocket():
    """Ракета STELCONN «Гиперион» на стартовом столе: белый корпус с красными кольцами, стабилизаторы,
    кабина-иллюминатор, ферма обслуживания сбоку. Половинный размер 48×176."""
    w, h = 48, 176
    s = canvas(w, h)
    cx = 22
    rect(s, cx - 9, 34, 18, 120, (226, 226, 220))                       # корпус
    rect(s, cx - 9, 34, 4, 120, (190, 192, 190))                        # тень на корпусе
    for y in (60, 96, 132):
        rect(s, cx - 9, y, 18, 4, (196, 54, 46))                       # красные кольца
    for k in range(18):                                                  # обтекатель
        rect(s, cx - 9 + k // 2, 34 - k, 18 - k, 1, (226, 226, 220) if k < 14 else (196, 54, 46))
    pygame.draw.circle(s, (60, 110, 160), (cx, 46), 4)                  # иллюминатор
    pygame.draw.circle(s, (150, 200, 240), (cx - 1, 45), 2)
    for side in (-1, 1):                                                 # стабилизаторы
        pts = [(cx + side * 9, 128), (cx + side * 17, 150), (cx + side * 17, 158), (cx + side * 9, 150)]
        pygame.draw.polygon(s, (196, 54, 46), pts)
    rect(s, cx - 6, 154, 12, 6, (70, 70, 74))                          # сопло
    rect(s, 2, 160, w - 4, 14, (120, 118, 112))                        # стартовый стол
    rect(s, 2, 160, w - 4, 3, (150, 148, 140))
    for y in range(40, 160, 8):                                          # ферма обслуживания
        rect(s, w - 8, y, 6, 1, (90, 88, 84))
        px(s, w - 8 + (y // 8) % 6, y + 4, (90, 88, 84))
    rect(s, w - 8, 40, 1, 120, (90, 88, 84))
    rect(s, w - 3, 40, 1, 120, (90, 88, 84))
    return outline(s)


def police_box():
    """Синяя полицейская будка посреди пустыни. Внутри, говорят, больше, чем снаружи."""
    w, h = 44, 92
    s = canvas(w, h)
    blue, dark, lite = (36, 66, 128), (24, 44, 92), (64, 98, 168)
    rect(s, 4, 14, 36, 76, blue)
    rect(s, 4, 14, 4, 76, dark)
    rect(s, 2, 8, 40, 8, blue)                                          # карниз
    rect(s, 6, 9, 32, 5, (20, 22, 26))                                  # табличка
    for x in range(9, 36, 4):
        rect(s, x, 11, 2, 1, (230, 230, 230))
    rect(s, 18, 2, 8, 7, (230, 228, 200))                               # фонарь
    rect(s, 20, 0, 4, 3, dark)
    for row in range(3):                                                 # окошки
        for col in range(2):
            rect(s, 10 + col * 13, 20 + row * 22, 11, 16, dark)
            if row == 0:
                for i in range(2):
                    for j in range(2):
                        rect(s, 11 + col * 13 + i * 5, 21 + j * 7, 4, 6, (220, 226, 236))
            else:
                rect(s, 11 + col * 13, 21 + row * 22, 9, 14, lite)
    rect(s, 21, 20, 2, 66, dark)                                         # створки
    rect(s, 3, 88, 38, 4, (90, 84, 70))                                  # песок у основания
    return outline(s)


def saucer():
    """Летающая тарелка, зарывшаяся краем в песок: серебристый диск, купол, мигающие огоньки."""
    w, h = 120, 60
    s = canvas(w, h)
    pygame.draw.ellipse(s, (150, 130, 100), (0, 38, w, 22))             # воронка
    pygame.draw.ellipse(s, (110, 94, 70), (8, 42, w - 16, 14))
    hull = [(6, 34), (60, 18), (114, 26), (108, 40), (52, 50), (10, 44)]
    pygame.draw.polygon(s, (176, 182, 190), hull)
    pygame.draw.polygon(s, (130, 136, 146), [(10, 44), (52, 50), (108, 40), (110, 36), (52, 44), (10, 38)])
    pygame.draw.ellipse(s, (120, 200, 210), (44, 6, 34, 22))            # купол
    pygame.draw.ellipse(s, (190, 240, 245), (50, 9, 12, 7))
    for i, x in enumerate((20, 38, 56, 74, 92)):                          # огоньки
        pygame.draw.circle(s, (120, 255, 120) if i % 2 else (255, 90, 80), (x, 36 + (x - 60) // 12), 2)
    pygame.draw.line(s, (60, 60, 64), (84, 26), (100, 12), 2)           # обломанная антенна
    return outline(s)


def whale():
    """Кашалот, упавший с неба. Удивлённый. Очень удивлённый."""
    w, h = 150, 64
    s = canvas(w, h)
    body = (96, 104, 118)
    pygame.draw.ellipse(s, (140, 120, 92), (0, 48, w, 16))              # вмятина в песке
    pygame.draw.ellipse(s, body, (6, 14, 112, 44))                       # туловище
    rect(s, 10, 22, 50, 30, body)                                        # тупая голова кашалота
    pygame.draw.ellipse(s, (150, 156, 166), (14, 40, 96, 16))            # светлое брюхо
    pygame.draw.polygon(s, body, [(112, 30), (146, 14), (140, 30), (148, 46), (112, 42)])   # хвост
    pygame.draw.circle(s, (20, 20, 24), (24, 30), 3)                     # глаз — удивлённый
    pygame.draw.circle(s, (240, 240, 240), (23, 29), 1)
    pygame.draw.line(s, (60, 64, 74), (12, 44), (40, 46), 2)             # рот
    return outline(s)


def petunia():
    """Горшок с цветами. Тот же спрайт лежит у кита — до перерисовки под гондолу метеозонда."""
    w, h = 22, 26
    s = canvas(w, h)
    pygame.draw.polygon(s, (176, 92, 56), [(4, 14), (18, 14), (16, 25), (6, 25)])
    rect(s, 3, 12, 16, 3, (196, 108, 66))
    for x, y, c in ((7, 8, (210, 80, 170)), (12, 5, (230, 110, 190)), (15, 9, (200, 70, 160))):
        pygame.draw.circle(s, c, (x, y), 3)
        px(s, x, y, (250, 230, 120))
    rect(s, 10, 9, 1, 4, (70, 130, 60))
    return outline(s)


def planks():
    """Дощатый настил моста через каньон (лежит на земле, по нему ходят)."""
    w, h = 48, 48
    s = canvas(w, h)
    for i, y in enumerate(range(2, 46, 7)):
        c = (128, 92, 58) if i % 2 else (146, 106, 66)
        rect(s, 0, y, w, 6, c)
        rect(s, 0, y + 5, w, 1, (90, 62, 38))
        px(s, 6 + (i * 13) % 34, y + 2, (70, 50, 30))
    rect(s, 3, 0, 2, h, (96, 70, 44))                                   # верёвочные перила-бревна
    rect(s, w - 5, 0, 2, h, (96, 70, 44))
    return s


# ------------------------------------------------ Пятнадцатая: что не нашлось в наборах
# Сначала искали готовое в бандле SCKR (483 набора, сводки _catalog/*.png). Всё, что нашлось,
# взято оттуда — таблица REPLACED, своих картинок у этих предметов больше нет (docs/furnish/fifteen.md §2.2).
# Здесь рисуем только то, чего в наборах нет.
#
# Рисуем в полном размере (1 px = 1 px картинки), как предметы наборов: контур в 1 px с полупрозрачной
# кромкой (soft_outline), десятки оттенков, блики и тени по граням, дизеринг на переходах.
# Прежние версии рисовались вдвое мельче и растягивались вдвое — отсюда и был пиксель вчетверо крупнее.

WOOD_D, WOOD, WOOD_L = (86, 60, 36), (120, 86, 52), (150, 112, 70)
METAL_D, METAL, METAL_L = (78, 82, 86), (120, 124, 128), (162, 166, 170)
BRASS, BRASS_L = (170, 134, 62), (212, 178, 96)
PAPER, PAPER_D = (232, 226, 204), (176, 168, 142)
SHADOW = (66, 52, 38)

# было -> (картинка из набора, поля для P(...) на шаге 4.2)
REPLACED = {
    "x_piano": ("pk:west/west_2_012", {"foot": [2, 1]}),
    "x_screen": ("pk:west/west_2_016", {"foot": [2, 1], "sight": True}),
    "x_garden": ("pk:wfarm/wfarm_5_057", {"foot": [2, 1]}),
    "x_scales": ("pk:bazaar/bazaar_1_022", {"foot": [2, 1]}),
    "x_radio": ("pk:jtown/jtown_5_019", {"foot": [1, 1]}),
    "x_portrait": ("pk:west/west_8_018", {"foot": [1, 1], "block": False}),
    "x_clock": ("pk:west/west_2_011", {"foot": [1, 1], "block": False}),
    "x_carpet": ("pk:bazaar/bazaar_1_089", {"foot": [2, 1], "block": False, "layer": "floor"}),
    "x_register": ("pk:town50/town50_2_104", {"foot": [1, 1], "scale": 0.4, "search": "drawer", "title": "касса"}),   # в наборе огромная — с продавца ростом
    "x_fireext": ("pk:fstation/fstation_1_047", {"foot": [1, 1]}),
    "x_cart": ("pk:bazaar/bazaar_1_023", {"foot": [2, 1], "search": "junk", "title": "тележка"}),
    "x_cauldron": ("pk:west/west_5_031", {"foot": [1, 1], "search": "junk", "title": "котелок",
                                          "light": {"r": 110, "color": [255, 150, 70], "at": [0.5, 0.85],
                                                    "flicker": 1}}),
    # не верёвка, а моток проволоки (решение автора): место — гараж и свалка, не спортзал
    "x_wire_coil": ("pk:west/west_4_076", {"foot": [1, 1], "block": False, "layer": "floor", "scale": 0.75,
                                           "title": "моток проволоки", "search": "junk"}),
    "x_safe": ("pk:west/west_3_132", {"foot": [1, 1], "search": "military", "title": "сейф"}),
    "x_microscope": ("pk:wschool/wschool_3_038", {"foot": [1, 1]}),
    "x_easel": ("pk:aoffice/aoffice_3_037", {"foot": [1, 1]}),
    "x_curtain": ("pk:lhotel/lhotel_5_035", {"foot": [2, 1], "sight": True}),
}


def soft_outline(s, color=INK):
    """Контур в 1 px и полупрозрачная кромка снаружи — так выглядят вырезанные предметы наборов."""
    w, h = s.get_size()
    solid = {(x, y) for y in range(h) for x in range(w) if s.get_at((x, y)).a > 96}
    ring = set()
    for x, y in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in solid:
                ring.add((nx, ny))
    for p in ring:
        s.set_at(p, color)
    for x, y in list(ring):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in solid and (nx, ny) not in ring:
                s.set_at((nx, ny), (color[0], color[1], color[2], 96))
    return s


def dither(s, x, y, w, h, c1, c2, step=2):
    """Шахматка двух оттенков — переход вместо плашки."""
    for py in range(y, y + h):
        for px_ in range(x, x + w):
            if (px_ + py) % step == 0:
                px(s, px_, py, c2)
            elif (px_ + py) % step == 1:
                px(s, px_, py, c1)


def _shadow(s, x, y, w, h):
    pygame.draw.ellipse(s, SHADOW, (x, y, w, h))


def _star(s, cx, cy, r, color, inner=0.45):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    pygame.draw.polygon(s, color, pts)


# ------------------------------------------------------------ флаги (в наборах флагов на древке нет)
def _flag(cloth, emblem, star=True):
    s = canvas(40, 52)
    _shadow(s, 3, 45, 10, 4)
    # древко: волокна, блик слева, тень справа
    rect(s, 4, 6, 4, 44, WOOD)
    rect(s, 4, 6, 1, 44, (156, 118, 74))
    rect(s, 7, 6, 1, 44, (72, 48, 30))
    for y in range(9, 47, 4):
        px(s, 5, y, (102, 72, 44))
        px(s, 6, y + 2, (134, 98, 60))
    px(s, 6, 22, (86, 60, 38))
    px(s, 5, 34, (86, 60, 38))
    pygame.draw.circle(s, (146, 112, 52), (6, 4), 2)              # навершие
    pygame.draw.circle(s, (206, 172, 92), (6, 4), 1)
    px(s, 5, 3, (238, 214, 150))
    # полотнище: полосы с волной, складки через одну
    for i in range(10):
        x = 8 + i * 3
        top = 7 + (1 if i % 3 == 0 else 0)
        bot = 38 + (1 if i % 4 == 1 else 0) - (1 if i % 5 == 3 else 0)
        k = (0, 4, -10, -14, 8, 6, -6, -12, 10, 2)[i]
        c = tuple(max(0, min(255, v + k)) for v in cloth)
        rect(s, x, top, 3, bot - top, c)
        if i in (2, 6):                                            # глубокая складка
            rect(s, x + 1, top + 1, 1, bot - top - 2, tuple(max(0, v - 26) for v in c))
        if i in (4, 8):                                            # гребень складки
            rect(s, x, top + 1, 1, bot - top - 2, tuple(min(255, v + 26) for v in c))
    rect(s, 8, 6, 32, 2, tuple(min(255, v + 14) for v in cloth))   # верхняя кромка
    # герб
    if star:
        _star(s, 23, 18, 8, tuple(max(0, v - 40) for v in emblem), 0.5)
        _star(s, 23, 18, 7, emblem, 0.45)
        px(s, 23, 15, (250, 232, 168))
    else:                                                          # герб Safe-Tec: шестерня-дверь
        pygame.draw.circle(s, (32, 34, 44), (23, 18), 9)
        pygame.draw.circle(s, emblem, (23, 18), 8)
        for i in range(8):
            a = i * math.pi / 4
            x0, y0 = 23 + math.cos(a) * 3, 18 + math.sin(a) * 3
            x1, y1 = 23 + math.cos(a) * 7, 18 + math.sin(a) * 7
            pygame.draw.line(s, (78, 74, 62), (x0, y0), (x1, y1), 1)
        pygame.draw.circle(s, (52, 50, 44), (23, 18), 3)
        pygame.draw.circle(s, (120, 132, 158), (23, 18), 2)
    # тень полотнища на древке
    rect(s, 8, 8, 1, 27, (54, 36, 24))
    return soft_outline(s)


def flag():
    """Флаг города на древке — ратуша."""
    return _flag((136, 52, 42), (228, 198, 96), star=True)


def flag_vt():
    """Флаг Safe-Tec: синее полотнище, шестерня-дверь убежища."""
    return _flag((58, 82, 138), (214, 176, 92), star=False)


# ------------------------------------------------------------ табличка «НЕТ БЕНЗИНА»
def sign_fuel():
    """Щит на двух столбах у навеса заправки. Надпись — DejaVuSans-Bold без сглаживания."""
    s = canvas(120, 76)
    for x in (18, 96):
        _shadow(s, x - 3, 70, 14, 5)
        rect(s, x, 32, 8, 40, (112, 78, 46))
        rect(s, x, 32, 1, 40, (150, 112, 70))
        rect(s, x + 7, 32, 1, 40, (74, 50, 32))
        for y in range(36, 70, 5):
            px(s, x + 2, y, (94, 66, 40))
            px(s, x + 5, y + 2, (134, 98, 60))
        pygame.draw.circle(s, (56, 54, 52), (x + 4, 38), 1)        # гвоздь
        pygame.draw.circle(s, (56, 54, 52), (x + 4, 62), 1)
    # щит: жесть с потёками ржавчины
    rect(s, 2, 2, 116, 40, (228, 220, 198))
    dither(s, 6, 6, 108, 32, (228, 220, 198), (218, 210, 188), 2)
    rect(s, 2, 2, 116, 2, (244, 238, 218))
    rect(s, 2, 40, 116, 2, (188, 176, 150))
    pygame.draw.rect(s, (138, 50, 40), (2, 2, 116, 40), 1)
    pygame.draw.rect(s, (176, 82, 62), (4, 4, 112, 36), 1)
    for x0, y0, w0, h0 in ((92, 6, 3, 12), (96, 20, 2, 9), (10, 26, 3, 10), (104, 30, 3, 6)):
        rect(s, x0, y0, w0, h0, (146, 92, 58))                     # ржавые потёки
        px(s, x0 + 1, y0 + h0, (116, 70, 44))
    pygame.draw.circle(s, (92, 84, 72), (100, 36), 3)              # пулевая пробоина в углу
    pygame.draw.circle(s, (44, 40, 36), (100, 36), 2)
    px(s, 101, 35, (30, 28, 26))
    pygame.draw.line(s, (172, 160, 134), (6, 6), (12, 12), 1)      # царапины у края
    pygame.draw.line(s, (172, 160, 134), (110, 8), (114, 14), 1)
    for x, y in ((5, 5), (114, 5), (5, 38), (114, 38)):            # заклёпки
        pygame.draw.circle(s, (112, 106, 96), (x, y), 1)
        px(s, x, y - 1, (168, 162, 150))
    font = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 16)
    for size, line, cy in ((13, "НЕТ БЕНЗИНА", 14), (9, "ПРИВОЗ В ПЯТНИЦУ", 26)):
        font = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), size)
        t = font.render(line, False, (156, 42, 32))
        r = t.get_rect(center=(60, cy))
        s.blit(t, (r.x, r.y))
    return soft_outline(s)


# ------------------------------------------------------------ сортир-кабинка
def outhouse():
    """Кабинка во дворе: доски в четверть, дранка внахлёст, месяц в двери, трава у порога."""
    s = canvas(56, 72)
    _shadow(s, 4, 64, 48, 8)
    tones = [(122, 88, 54), (132, 96, 60), (114, 82, 50), (126, 92, 56)]
    for i, x in enumerate(range(7, 49, 5)):
        rect(s, x, 17, 5, 51, tones[i % 4])
        rect(s, x, 17, 1, 51, (92, 64, 40))
        rect(s, x + 1, 17, 1, 51, (146, 108, 70))
        px(s, x + 3, 26, (74, 52, 32))
        px(s, x + 3, 48, (74, 52, 32))
    rect(s, 6, 17, 1, 51, (158, 118, 76))
    rect(s, 50, 17, 1, 51, (72, 48, 30))
    rect(s, 6, 17, 45, 3, (54, 40, 28))                          # тень под свесом
    # крыша: два ската, дранка рядами внахлёст
    pygame.draw.polygon(s, (66, 46, 30), [(0, 19), (28, 1), (56, 19)])
    for row, y in enumerate(range(4, 19, 3)):
        half = int((y - 1) * 1.5)
        for x in range(28 - half, 28 + half, 4):
            off = 2 if row % 2 else 0
            col = (106, 76, 46) if (x // 4 + row) % 3 else (88, 62, 38)
            rect(s, x + off, y, 3, 3, col)
            px(s, x + off, y, (132, 98, 62))
            px(s, x + off + 2, y + 2, (58, 42, 28))
    pygame.draw.line(s, (54, 38, 26), (0, 19), (28, 1), 1)        # конёк
    pygame.draw.line(s, (54, 38, 26), (28, 1), (56, 19), 1)
    rect(s, 25, 0, 6, 3, (86, 62, 38))
    rect(s, 25, 0, 6, 1, (118, 86, 54))
    pygame.draw.line(s, (46, 34, 24), (0, 19), (56, 19), 1)       # свес крыши
    # дверь: рама, доски, петли
    rect(s, 13, 21, 30, 48, (146, 108, 70))                       # наличник
    rect(s, 13, 21, 30, 1, (172, 132, 88))
    rect(s, 13, 68, 30, 1, (96, 68, 44))
    rect(s, 15, 23, 26, 44, (124, 90, 56))                        # полотно
    for x in (20, 25, 30, 35):
        rect(s, x, 23, 1, 44, (106, 76, 46))
        px(s, x + 1, 24, (140, 102, 64))
    rect(s, 15, 23, 26, 1, (152, 114, 74))
    # месяц-прорезь: тёмный кружок, из него вырезан светлый — серп открыт вправо
    pygame.draw.circle(s, (36, 28, 22), (26, 31), 7)
    pygame.draw.circle(s, (124, 90, 56), (23, 29), 7)
    # вентиляционные щели у пола
    for y in (54, 57):
        rect(s, 19, y, 16, 1, (88, 62, 40))
        rect(s, 19, y + 1, 16, 1, (142, 104, 66))
    # петли, щеколда
    for y in (27, 58):
        rect(s, 13, y, 8, 2, METAL_D)
        px(s, 14, y, METAL)
        px(s, 19, y, METAL_L)
    rect(s, 36, 46, 5, 2, METAL_D)
    px(s, 40, 46, METAL_L)
    # порог и трава
    rect(s, 11, 67, 34, 4, (98, 70, 46))
    rect(s, 11, 67, 34, 1, (138, 100, 64))
    rect(s, 11, 70, 34, 1, (74, 52, 32))
    for x, y in ((6, 65), (8, 68), (48, 64), (50, 67), (44, 69), (3, 68)):
        px(s, x, y, (92, 116, 62))
        px(s, x + 1, y - 1, (118, 142, 80))
        px(s, x, y - 2, (104, 128, 70))
    noise(s, [(104, 74, 48), (140, 102, 64), (92, 66, 42)], 34, (7, 20, 43, 45))
    return soft_outline(s)


# ------------------------------------------------------------ спортзал
def wallbars():
    """Шведская стенка у стены спортзала: две стойки, десять перекладин, крепления."""
    s = canvas(40, 80)
    for x0 in (3, 33):
        rect(s, x0, 2, 4, 78, (150, 112, 70))
        rect(s, x0, 2, 1, 78, (178, 138, 90))
        rect(s, x0 + 3, 2, 1, 78, (102, 72, 44))
        for y in range(6, 78, 7):
            px(s, x0 + 2, y + 2, (120, 86, 52))
    for y in range(8, 78, 7):                                      # перекладины
        rect(s, 3, y, 34, 3, (166, 126, 80))
        rect(s, 3, y, 34, 1, (198, 158, 102))
        rect(s, 3, y + 2, 34, 1, (116, 82, 48))
        px(s, 8, y + 3, (96, 68, 40))                              # тень от перекладины
        px(s, 20, y + 3, (96, 68, 40))
        px(s, 32, y + 3, (96, 68, 40))
    for y in (4, 40, 76):                                          # крепления к стене
        rect(s, 0, y, 3, 4, METAL_D)
        rect(s, 37, y, 3, 4, METAL_D)
        px(s, 1, y + 1, METAL)
        px(s, 38, y + 1, METAL)
    noise(s, [(136, 100, 62), (108, 78, 46)], 40, (3, 2, 34, 78))
    return soft_outline(s)


def climb_rope():
    """Канат с крюка в спортзале: витая верёвка в пять пикселей, узел с двумя хвостами."""
    s = canvas(24, 80)
    rect(s, 7, 0, 10, 3, METAL_D)                                 # пластина на потолке
    rect(s, 7, 0, 10, 1, METAL_L)
    px(s, 9, 1, (56, 58, 60))
    px(s, 15, 1, (56, 58, 60))
    pygame.draw.circle(s, METAL, (12, 5), 3, 1)
    px(s, 11, 4, METAL_L)
    for y in range(8, 66):
        i = y - 8
        x = 9 + (1 if (i // 4) % 2 else 0)
        rect(s, x, y, 5, 1, (124, 96, 60))                        # тело каната
        k = i % 4                                                # косая прядь, шаг 4 px
        px(s, x + k, y, (180, 148, 98))
        px(s, x + (k + 1) % 5, y, (162, 130, 84))
        px(s, x + (k + 3) % 5, y, (96, 72, 44))
        if i % 7 == 0:
            px(s, x + 2, y, (196, 164, 110))
    pygame.draw.ellipse(s, (142, 112, 70), (5, 63, 14, 10))       # узел
    pygame.draw.ellipse(s, (172, 140, 90), (6, 64, 12, 6))
    pygame.draw.line(s, (110, 84, 52), (6, 70), (18, 68), 1)
    px(s, 8, 66, (198, 166, 112))
    rect(s, 9, 72, 2, 7, (132, 104, 66))                          # хвосты
    rect(s, 13, 71, 2, 8, (150, 120, 78))
    px(s, 10, 78, (108, 84, 52))
    px(s, 14, 78, (122, 96, 60))
    px(s, 12, 73, (176, 144, 96))
    return soft_outline(s)


# ------------------------------------------------------------ класс
def globe():
    """Глобус у стола учителя: латунный меридиан, шар с материками, деревянная стойка."""
    s = canvas(40, 48)
    _shadow(s, 8, 40, 24, 6)
    rect(s, 9, 38, 22, 5, WOOD)                                    # основание
    rect(s, 9, 38, 22, 1, (168, 128, 82))
    rect(s, 9, 42, 22, 1, (74, 50, 32))
    rect(s, 18, 30, 4, 8, BRASS)                                   # стойка
    rect(s, 18, 30, 1, 8, BRASS_L)
    pygame.draw.circle(s, BRASS, (20, 20), 15, 1)                  # меридиан
    pygame.draw.circle(s, BRASS_L, (20, 20), 13, 0)                # латунная подложка
    pygame.draw.circle(s, (48, 84, 124), (20, 20), 12)              # океан
    dither(s, 9, 9, 22, 22, (48, 84, 124), (56, 94, 136), 2)
    pygame.draw.circle(s, (40, 72, 108), (20, 20), 12, 1)
    for pts in ([(12, 13), (17, 11), (20, 14), (18, 19), (13, 20), (11, 16)],       # материк
                [(24, 12), (30, 14), (31, 19), (26, 21), (23, 17)],
                [(17, 24), (22, 23), (24, 27), (19, 29)]):
        pygame.draw.polygon(s, (104, 146, 84), pts)
        pygame.draw.polygon(s, (128, 166, 96), pts[:3])
    for x, y in ((11, 21), (27, 24), (29, 10)):                    # мелкие острова
        px(s, x, y, (110, 150, 88))
    rect(s, 14, 12, 3, 1, (188, 214, 236))                          # блик
    px(s, 13, 13, (206, 226, 244))
    pygame.draw.arc(s, (86, 62, 38), pygame.Rect(4, 16, 8, 8), math.pi * 0.5, math.pi * 1.5, 1)  # рожки оси
    pygame.draw.arc(s, (86, 62, 38), pygame.Rect(28, 16, 8, 8), -math.pi * 0.5, math.pi * 0.5, 1)
    px(s, 6, 19, BRASS_L)
    px(s, 33, 19, BRASS_L)
    return soft_outline(s)


def kids_drawings():
    """Детский рисунок на стене класса: лист со скотчем, солнце, дом, две фигурки; второй — позади."""
    s = canvas(44, 40)
    rect(s, 26, 4, 15, 18, (222, 214, 190))                         # второй лист
    pygame.draw.rect(s, (196, 186, 160), (26, 4, 15, 18), 1)
    pygame.draw.circle(s, (226, 182, 58), (34, 11), 3)              # солнце
    for dx, dy in ((0, -5), (5, 0), (0, 5), (-5, 0), (4, -4), (-4, 4)):
        px(s, 34 + dx, 11 + dy, (230, 190, 70))
    rect(s, 28, 16, 11, 4, (110, 150, 90))                          # трава
    px(s, 31, 18, (188, 72, 60)); px(s, 35, 17, (188, 72, 60))      # цветы
    # основной лист
    rect(s, 3, 3, 32, 33, PAPER)
    rect(s, 3, 3, 32, 1, (246, 240, 220))
    rect(s, 3, 35, 32, 1, (198, 190, 164))
    pygame.draw.rect(s, (188, 178, 152), (3, 3, 32, 33), 1)
    rect(s, 5, 5, 28, 12, (206, 220, 232))                          # небо
    dither(s, 5, 5, 28, 12, (206, 220, 232), (216, 228, 238), 2)
    pygame.draw.circle(s, (232, 186, 52), (11, 11), 4)              # солнце с лучами
    for i in range(8):
        a = i * math.pi / 4
        px(s, 11 + math.cos(a) * 6, 11 + math.sin(a) * 6, (230, 190, 64))
    rect(s, 18, 8, 3, 1, (86, 88, 96))                              # облако
    rect(s, 20, 7, 3, 1, (96, 98, 106))
    # дом
    rect(s, 22, 15, 10, 9, (196, 88, 64))
    pygame.draw.polygon(s, (132, 84, 58), [(21, 15), (27, 10), (33, 15)])
    rect(s, 25, 19, 4, 5, (92, 70, 52))
    rect(s, 29, 16, 2, 2, (238, 220, 140))                          # окно
    px(s, 27, 8, (200, 200, 190))                                    # дым
    px(s, 28, 7, (210, 210, 200))
    # фигурки и трава
    for x, c in ((9, (60, 70, 140)), (15, (70, 130, 80))):
        pygame.draw.circle(s, c, (x, 23), 2)
        rect(s, x - 1, 25, 3, 4, c)
        pygame.draw.line(s, c, (x - 2, 26), (x + 2, 26), 1)
        pygame.draw.line(s, c, (x - 1, 29), (x - 2, 32), 1)
        pygame.draw.line(s, c, (x + 1, 29), (x + 2, 32), 1)
    pygame.draw.line(s, (110, 150, 88), (6, 32), (32, 32), 1)
    for x in range(7, 31, 3):
        px(s, x, 31, (128, 168, 96))
    rect(s, 4, 4, 5, 2, (222, 218, 208))                            # скотч
    px(s, 4, 3, (198, 194, 184))
    rect(s, 30, 33, 4, 2, (210, 206, 196))                          # отогнутый угол
    return soft_outline(s, (78, 70, 60))


def jail_cell():
    """Камера за решёткой для участка шерифа: уличный спрайт west_7_020 без кактуса и перекати-поля
    на крыше (верхние 56 px) — внутри здания на камере ничего не растёт."""
    img = pygame.image.load(os.path.join("assets", "packs", "west", "props", "west_7_020.png")).convert_alpha()
    w, h = img.get_size()
    return img.subsurface((0, 56, w, h - 56)).copy()


def _mark_full(*fns):
    for f in fns:
        f.full_size = True
    return fns


# ------------------------------------------------------------ Нидлс: вывески, баржа, обгоревшая лодка
# В наборах нет ничего с русской надписью, а в Нидлсе вывеска — половина смысла места: у салуна, лавки,
# конторы стражи и вокзала своё лицо, и читается оно с улицы. Доска рисуется одна на всех, меняются
# размер, цвет и строки.
def _sign_text(s, lines, cx, cy0, board_w):
    """Строки на доске: [(текст, размер)] сверху вниз, по центру. Шрифт ужимается, пока строка не влезет."""
    fit = []
    for text, size in lines:
        while size > 5:
            font = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), size)
            if font.size(text)[0] <= board_w - 16:
                break
            size -= 1
        fit.append((text, size))
    total = sum(sz + 3 for _, sz in fit) - 3
    y = cy0 - total // 2
    for text, size in fit:
        font = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), size)
        t = font.render(text, False, (150, 44, 34))
        s.blit(t, t.get_rect(center=(cx, y + size // 2)))
        y += size + 3


def sign_painted(w, lines, board=(206, 194, 166), ink=(150, 44, 34), posts=True):
    """Доска на двух столбах, крашеная, с потёками и пулевой пробоиной. w — в клетках."""
    W = w * 48
    s = canvas(W, 78)
    if posts:
        for x in (6, W - 13):
            _shadow(s, x - 4, 71, 15, 6)
            rect(s, x, 33, 7, 42, (108, 76, 44))
            rect(s, x, 33, 1, 42, (148, 112, 70))
            rect(s, x + 6, 33, 1, 42, (72, 48, 30))
            for yy in range(37, 74, 6):
                px(s, x + 2, yy, (92, 64, 38))
                px(s, x + 4, yy + 3, (130, 98, 60))
            pygame.draw.circle(s, (54, 52, 50), (x + 3, 39), 1)
            pygame.draw.circle(s, (54, 52, 50), (x + 3, 63), 1)
    rect(s, 2, 2, W - 4, 32, board)
    dither(s, 5, 5, W - 10, 26, board, (board[0] - 10, board[1] - 10, board[2] - 10), 2)
    rect(s, 2, 2, W - 4, 2, (min(255, board[0] + 22), min(255, board[1] + 22), min(255, board[2] + 20)))
    rect(s, 2, 32, W - 4, 2, (max(0, board[0] - 46), max(0, board[1] - 46), max(0, board[2] - 44)))
    pygame.draw.rect(s, (120, 84, 48), (2, 2, W - 4, 32), 1)
    for x0, y0, h0 in ((W // 3, 6, 9), (W // 3 + 5, 20, 7), (W - 24, 8, 6)):
        rect(s, x0, y0, 2, h0, (146, 92, 58))                    # ржавые потёки
    if W > 100:
        pygame.draw.circle(s, (92, 84, 72), (W - 16, 27), 2)      # пробоина
        pygame.draw.circle(s, (40, 38, 34), (W - 16, 27), 1)
    _sign_text(s, lines, W // 2, 18, W)
    return soft_outline(s)


def sign_nailed(w, text, size=9):
    """Малая дощечка на двух коротких колышках — «не берём», «досмотр»."""
    W = w * 48
    s = canvas(W, 40)
    for x in (7, W - 13):
        rect(s, x, 20, 6, 18, (112, 82, 50))
        pygame.draw.circle(s, (58, 54, 50), (x + 3, 24), 1)
    rect(s, 2, 2, W - 4, 22, (222, 214, 190))
    rect(s, 2, 2, W - 4, 1, (240, 234, 214))
    rect(s, 2, 22, W - 4, 2, (176, 164, 138))
    pygame.draw.rect(s, (120, 84, 48), (2, 2, W - 4, 22), 1)
    while size > 5:
        font = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), size)
        if font.size(text)[0] <= W - 12:
            break
        size -= 1
    font = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), size)
    t = font.render(text, False, (150, 44, 34))
    s.blit(t, t.get_rect(center=(W // 2, 13)))
    return soft_outline(s)


def board_train():
    """Расписание у платформы: 24.10.2077 — поезд, который не пришёл. Белая доска на столбах."""
    W = 2 * 48
    s = canvas(W, 88)
    for x in (7, W - 13):
        _shadow(s, x - 4, 81, 15, 6)
        rect(s, x, 44, 7, 40, (104, 72, 42))
        rect(s, x, 44, 1, 40, (146, 110, 68))
    rect(s, 2, 2, W - 4, 44, (226, 220, 200))
    rect(s, 2, 2, W - 4, 2, (242, 238, 220))
    pygame.draw.rect(s, (122, 88, 52), (2, 2, W - 4, 44), 1)
    f0 = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans.ttf"), 7)
    f1 = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 10)
    f2 = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 12)
    s.blit(f0.render("САНТА-ФЕ — БАРСТОУ", False, (74, 68, 60)), (7, 7))
    s.blit(f1.render("24.10.2077", False, (60, 56, 50)), (7, 17))
    s.blit(f2.render("НЕ ПРИШЁЛ", False, (150, 44, 34)), (7, 29))
    return soft_outline(s)


def steps():
    """Две ступени к двери — крыльцо читается без стрелки (logic.md: портал ровно под дверью)."""
    s = canvas(96, 26)
    for i, w in enumerate((96, 86, 76)):
        x, y = (96 - w) // 2, i * 8
        rect(s, x, y, w, 8, (150, 116, 74))
        rect(s, x, y, w, 1, (188, 152, 106))
        rect(s, x, y + 7, w, 1, (92, 66, 38))
    noise(s, [(130, 98, 60), (166, 130, 86)], 40)
    return soft_outline(s)


def glow_fish():
    """Светящийся карп на доске у прилавка: рыба светится, её не берут."""
    s = canvas(48, 40)
    _shadow(s, 4, 28, 40, 8)
    rect(s, 3, 22, 42, 9, (128, 92, 56))
    rect(s, 3, 22, 42, 1, (160, 120, 76))
    pygame.draw.ellipse(s, (166, 226, 150), (9, 12, 30, 13))
    pygame.draw.ellipse(s, (206, 244, 176), (13, 15, 20, 7))
    pygame.draw.ellipse(s, (120, 190, 120), (9, 12, 30, 13), 1)
    pygame.draw.polygon(s, (150, 214, 132), [(8, 18), (2, 12), (2, 24)])       # хвост
    pygame.draw.circle(s, (40, 60, 40), (34, 18), 1)                           # глаз
    for x, y in ((15, 16), (20, 21), (26, 14), (31, 22), (18, 19)):            # светящиеся чешуйки
        px(s, x, y, (236, 255, 210))
    return soft_outline(s)


def charred_boat():
    """Остов лодки Кейт, сожжённой Эрли: чёрные шпангоуты, пепел, обугленные борта."""
    s = canvas(96, 44)
    _shadow(s, 2, 34, 92, 8)
    pygame.draw.polygon(s, (52, 44, 40), [(6, 24), (16, 12), (78, 10), (92, 22), (86, 32), (14, 34)])
    pygame.draw.polygon(s, (34, 30, 28), [(12, 25), (20, 16), (74, 14), (86, 22), (80, 29), (18, 30)])
    for x in range(14, 84, 7):                                                 # шпангоуты
        pygame.draw.line(s, (78, 66, 56), (x, 14 + (x % 3)), (x + 1, 29), 1)
    for x in range(24, 80, 5):                                                 # пепел и угли
        px(s, x, 22 + (x % 4), (120, 108, 96))
        px(s, x + 2, 24 + (x % 3), (86, 74, 66))
    pygame.draw.polygon(s, (64, 52, 44), [(70, 10), (82, 8), (86, 16), (72, 18)])   # отломанный борт
    pygame.draw.line(s, (26, 22, 20), (6, 24), (92, 22), 1)
    return soft_outline(s)


def barge():
    """Армейская баржа ниже по течению: ржавый корпус, бочки на палубе, одна проржавела —
    из неё в воду уходит зелёный след. Отсюда светится рыба (docs/story.md §9)."""
    s = canvas(240, 100)
    # корпус: нос справа, плоская корма слева
    pygame.draw.polygon(s, (96, 78, 62), [(6, 40), (14, 24), (200, 22), (232, 40), (232, 62), (24, 74), (8, 62)])
    pygame.draw.polygon(s, (74, 60, 48), [(12, 42), (20, 30), (196, 28), (224, 42), (224, 58), (30, 68), (14, 58)])
    pygame.draw.polygon(s, (56, 46, 38), [(20, 44), (28, 34), (190, 32), (216, 44), (216, 54), (34, 62), (22, 54)])
    for i in range(14):                                                         # ржавые потёки по борту
        x = 24 + i * 15
        rect(s, x, 46 + (i % 3), 2, 10 + (i % 4) * 3, (118, 68, 44))
    # палуба
    rect(s, 26, 30, 168, 26, (128, 112, 88))
    for x in range(28, 194, 6):
        pygame.draw.line(s, (110, 96, 76), (x, 30), (x, 56), 1)
    # рубка на корме
    rect(s, 30, 16, 34, 20, (150, 142, 122))
    rect(s, 30, 16, 34, 3, (176, 170, 150))
    rect(s, 36, 22, 12, 8, (60, 78, 84))
    rect(s, 52, 22, 8, 8, (60, 78, 84))
    # бочки на палубе: ряд вдоль борта, одна проржавела
    for i, x in enumerate((78, 96, 114, 132, 150, 168)):
        y = 34 + (i % 2) * 6
        col = (150, 96, 56) if i % 3 else (128, 76, 46)
        pygame.draw.ellipse(s, col, (x, y, 16, 18))
        pygame.draw.ellipse(s, (176, 118, 72), (x + 2, y + 2, 12, 13))
        pygame.draw.ellipse(s, (88, 56, 34), (x, y, 16, 18), 1)
        if i == 4:                                                              # проржавевшая
            pygame.draw.ellipse(s, (54, 44, 36), (x + 3, y + 7, 9, 7))
            px(s, x + 7, y + 10, (120, 220, 120))
            px(s, x + 6, y + 12, (90, 190, 96))
    pygame.draw.line(s, (70, 58, 48), (14, 40), (232, 56), 1)
    pygame.draw.line(s, (60, 50, 42), (6, 40), (14, 24), 2)
    # зелёный след из пробоины в воду
    for i in range(9):
        pygame.draw.circle(s, (110 + i * 4, 200 + i * 3, 120 + i * 2), (150 + i * 7, 66 + (i % 3)), 3 - i // 4)
    return soft_outline(s)


def rail_buffer():
    """Тупик в конце пути: два стальных башмака и ржавый отбойник поперёк рельсов, в торце — шпалы."""
    s = canvas(48, 48)
    _shadow(s, 4, 34, 40, 12)
    for x in (5, 33):                                                      # башмаки
        rect(s, x, 20, 10, 16, (98, 90, 80))
        rect(s, x, 20, 10, 2, (132, 124, 112))
        rect(s, x + 8, 20, 2, 16, (70, 64, 56))
        pygame.draw.circle(s, (58, 52, 46), (x + 5, 26), 1)
    rect(s, 2, 15, 44, 9, (122, 76, 52))                                   # отбойник
    rect(s, 2, 15, 44, 2, (156, 104, 72))
    rect(s, 2, 22, 44, 2, (84, 52, 34))
    for x in range(6, 44, 7):                                              # шпалы в торце
        rect(s, x, 27, 5, 7, (86, 66, 46))
    for x, y in ((12, 18), (26, 21), (38, 17)):                            # ржавые пятна
        px(s, x, y, (168, 96, 60))
    return soft_outline(s)


def board_watch():
    """Своя доска конторы Речной стражи: «досмотр · груз по списку» — не путать с «не берём»."""
    return sign_painted(2, [("ДОСМОТР", 11), ("груз — по списку", 7)], board=(176, 170, 154))


def wall_lamp():
    """Фонарь на наружной стене над дверью: кованый кронштейн из фасада, под ним тот же фонарь,
    что висит в сенях (lantern_lit) — один предмет на весь город. Висит, а не стоит: пятка
    кронштейна прибита к стене, плечо вынесено, подкос держит. Карта ставит его флагом "facade",
    и картинка поднимается на стену (docs/furnish/logic.md §2б)."""
    from src import props as PP
    lamp = PP.image("lantern_lit")
    s = canvas(40, 54)
    rect(s, 1, 9, 6, 18, (92, 76, 58))                                     # деревянная пятка на стене
    rect(s, 1, 9, 6, 1, (126, 106, 82))
    rect(s, 1, 26, 6, 1, (66, 52, 38))
    for by in (13, 23):                                                    # кованые болты
        px(s, 4, by, (28, 24, 20))
    rect(s, 6, 9, 22, 2, (52, 46, 40))                                     # плечо наружу
    rect(s, 6, 9, 22, 1, (104, 94, 84))
    pygame.draw.line(s, (52, 46, 40), (6, 27), (25, 11), 1)                # подкос
    rect(s, 26, 9, 2, 5, (52, 46, 40))                                     # спуск к крюку
    px(s, 25, 14, (70, 62, 54))
    s.blit(lamp, (21, 16))                                                 # фонарь под крюком
    return soft_outline(s)


def board_queue():
    """Список очереди на паром: кто за кем и сколько заплатил. Третью фамилию вычеркнули —
    эти не дождались и ушли на мост, где берут пятидесятью."""
    W = 2 * 48
    s = canvas(W, 78)
    for x in (7, W - 13):
        _shadow(s, x - 4, 71, 15, 6)
        rect(s, x, 42, 7, 32, (104, 72, 42))
        rect(s, x, 42, 1, 32, (146, 110, 68))
    rect(s, 2, 2, W - 4, 42, (224, 218, 198))
    rect(s, 2, 2, W - 4, 2, (240, 236, 218))
    pygame.draw.rect(s, (122, 88, 52), (2, 2, W - 4, 42), 1)
    f0 = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 8)
    f1 = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 8)
    s.blit(f0.render("ПАРОМ · ОЧЕРЕДЬ", False, (62, 58, 50)), (6, 6))
    pygame.draw.line(s, (156, 146, 122), (5, 19), (W - 6, 19), 1)
    for i, line in enumerate(("1  ХЭНК — 5", "2  ЭЛЛА С ДЕТЬМИ", "3  СЕМЬЯ ФРАЙ")):
        y = 22 + i * 8
        s.blit(f1.render(line, False, (74, 68, 58)), (7, y))
    pygame.draw.line(s, (150, 44, 34), (6, 43), (62, 43), 2)          # третью вычеркнули
    return soft_outline(s)


# ------------------------------------------------------------ салун и лавка Нидлса: обжитые мелочи
# В наборах есть столы и бутылки, но нет того, что рассказывает, кто здесь живёт: доски долгов, фотографии
# парома, сломанной клавиши, детского противогаза с биркой. Рисуются в размер клетки: 2×1 — 96 px.
def board_debts():
    """Доска долгов за стойкой: мелом, кто сколько задолжал. Эрли в списке первым — это видят все,
    кроме него; ВИК зачёркнут: заплатил, когда принесли жалованье."""
    W, H = 2 * 48, 58
    s = canvas(W, H)
    rect(s, 0, 0, W, H, (108, 74, 42))                       # рама
    rect(s, 1, 1, W - 2, 2, (140, 100, 60))
    rect(s, 1, H - 3, W - 2, 2, (78, 52, 30))
    rect(s, 4, 4, W - 8, H - 8, (64, 68, 64))                # грифель
    for y in range(6, H - 6, 3):                             # следы мела и стёртого
        for x in range(6, W - 6, 7):
            if (x * 3 + y * 5) % 11 == 0:
                px(s, x, y, (80, 84, 78))
    for x in (3, W - 4):
        for y in (3, H - 4):
            pygame.draw.circle(s, (52, 46, 40), (x, y), 1)
    font = lambda n: pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), n)
    s.blit(font(9).render("ДОЛГИ", False, (228, 230, 218)), (8, 6))
    pygame.draw.line(s, (150, 152, 140), (8, 17), (46, 17), 1)
    rows = (("МОРРОУ — 25", (222, 224, 210)), ("КУЗЬМИЧ — 40", (208, 210, 198)),
            ("ВИК — 9", (168, 170, 160)), ("ЛУ — 12", (208, 210, 198)))
    for i, (line, col) in enumerate(rows):
        y = 19 + i * 10
        s.blit(font(7).render(line, False, col), (8, y))
    pygame.draw.line(s, (206, 208, 196), (7, 43), (42, 46), 2)     # ВИК зачёркнут
    return soft_outline(s)


def ferry_photo():
    """Фотография парома «Упрямая Мэри» в лучшие годы: сепия на паспарту, деревянная рамка, подпись.
    Висит там, где Нед видит её от стойки: река была его делом до того, как стала чужой."""
    W, H = 2 * 48, 56
    s = canvas(W, H)
    rect(s, 0, 0, W, H, (104, 72, 42))
    rect(s, 1, 1, W - 2, 2, (138, 98, 58))
    rect(s, 4, 4, W - 8, H - 8, (206, 190, 156))             # паспарту
    rect(s, 7, 7, W - 14, 34, (150, 128, 92))                # выцветшая фотография
    rect(s, 7, 7, W - 14, 2, (176, 154, 116))
    rect(s, 10, 27, 66, 9, (88, 70, 46))                     # корпус парома
    rect(s, 10, 27, 66, 2, (116, 96, 64))
    rect(s, 62, 18, 14, 10, (108, 88, 60))                   # рубка
    rect(s, 64, 20, 4, 4, (74, 60, 40))
    rect(s, 44, 14, 4, 14, (74, 58, 40))                     # труба
    px(s, 45, 13, (52, 42, 30))
    pygame.draw.circle(s, (96, 76, 50), (24, 30), 8)         # гребное колесо
    pygame.draw.circle(s, (128, 104, 70), (24, 30), 8, 1)
    for a in range(0, 360, 45):
        pygame.draw.line(s, (76, 60, 40), (24, 30),
                         (24 + int(7 * math.cos(math.radians(a))), 30 + int(7 * math.sin(math.radians(a)))), 1)
    for i, y in enumerate((38, 40)):                         # вода
        pygame.draw.line(s, (120, 102, 74), (7, y), (W - 8, y), 1)
    s.blit(pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 6)
           .render("«УПРЯМАЯ МЭРИ»", False, (74, 58, 40)), (16, 45))
    return soft_outline(s)


def piano_key():
    """Одна выломанная клавиша на полу у пианино: белая костяшка с чёрной кромкой. Сразу и не заметишь."""
    s = canvas(18, 9)
    _shadow(s, 1, 6, 16, 3)
    rect(s, 2, 2, 14, 6, (228, 222, 200))
    rect(s, 2, 2, 14, 1, (244, 240, 224))
    rect(s, 2, 7, 14, 1, (168, 160, 140))
    rect(s, 13, 2, 3, 4, (54, 50, 44))                        # чёрная кромка
    pygame.draw.line(s, (120, 112, 96), (5, 4), (9, 4), 1)    # трещина
    return soft_outline(s)


def beer_taps():
    """Краны на стойке: три латунных, с сухой тряпкой под ними. Нед наливает из бочки, а не из бутылок."""
    s = canvas(32, 36)
    _shadow(s, 2, 31, 28, 4)
    rect(s, 3, 27, 26, 5, (92, 64, 38))                       # полка под кранами
    rect(s, 3, 27, 26, 1, (124, 90, 52))
    for x in (8, 16, 24):
        rect(s, x - 2, 12, 5, 15, (156, 124, 62))             # корпус крана
        rect(s, x - 2, 12, 1, 15, (196, 164, 92))
        rect(s, x + 1, 12, 1, 15, (120, 94, 48))
        rect(s, x - 4, 9, 9, 4, (178, 144, 74))               # Т-образная рукоять
        rect(s, x - 4, 9, 9, 1, (214, 182, 112))
        rect(s, x + 3, 15, 4, 3, (140, 110, 56))              # носик
        rect(s, x + 6, 16, 2, 2, (120, 94, 48))
        px(s, x + 6, 18, (86, 70, 42))                        # капля
        rect(s, x - 1, 26, 3, 2, (110, 86, 44))               # кран в полку
    rect(s, 5, 29, 22, 2, (66, 60, 48))                       # поддон
    return soft_outline(s)


def sign_swap():
    """Табличка «РЫБУ НЕ МЕНЯЕМ»: бумажка на гвозде, прибита криво — Роуз вешает её каждый раз заново,
    потому что каждый раз кто-то приносит светящегося карпа и просит обменять."""
    s = canvas(48, 44)
    board = pygame.Surface((42, 28), pygame.SRCALPHA)
    rect(board, 0, 0, 42, 28, (228, 220, 196))
    rect(board, 0, 0, 42, 1, (246, 240, 220))
    rect(board, 0, 27, 42, 1, (176, 166, 140))
    f = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 7)
    board.blit(f.render("РЫБУ НЕ", False, (150, 44, 34)), (7, 5))
    board.blit(f.render("МЕНЯЕМ", False, (150, 44, 34)), (5, 16))
    rot = pygame.transform.rotate(board, 5)
    s.blit(rot, (3, 8))
    pygame.draw.circle(s, (58, 54, 48), (23, 11), 2)          # гвоздь
    px(s, 22, 10, (128, 120, 110))
    return soft_outline(s)


def quilt():
    """Лоскутное одеяло Роуз: сшито из того, что было — сукно, фланель, кусок старого одеяла.
    Инвентарь в наборе лоскутного одеяла не нашёлся (west_2_070 — лопата), поэтому рисуем сами:
    сетка лоскутов 6×3, тёмные швы, светлая кромка сверху, волнистый низ — одеяло лежит, а не висит.
    Холст выше самого одеяла (33 против 26): нижняя прозрачная полоса поднимает одеяло к
    изголовью, не сдвигая прямоугольник спрайта (иначе одеяло уезжает за спинку кровати)."""
    QH = 26
    s = canvas(48, 33)
    soup = [(150, 92, 74), (128, 108, 74), (92, 104, 82), (108, 88, 100), (162, 138, 96),
            (122, 72, 70), (96, 96, 116)]
    sq = 8
    for j in range(3):
        for i in range(6):
            c = soup[(i * 3 + j * 2) % len(soup)]
            rect(s, i * sq, 2 + j * 8, sq, 8, c)
            rect(s, i * sq, 2 + j * 8, sq, 1, (min(255, c[0] + 22), min(255, c[1] + 20), min(255, c[2] + 18)))
            rect(s, i * sq, 2 + j * 8, 1, 8, (c[0] - 18, c[1] - 16, c[2] - 14))
            rect(s, i * sq, 9 + j * 8, sq, 1, (62, 50, 40))         # шов
            if (i + j) % 3 == 0:                                    # цветочек на лоскуте
                px(s, i * sq + 4, 2 + j * 8 + 4, (232, 214, 176))
                px(s, i * sq + 3, 2 + j * 8 + 3, (200, 180, 140))
                px(s, i * sq + 5, 2 + j * 8 + 3, (200, 180, 140))
    rect(s, 0, 1, 48, 1, (44, 36, 30))                              # тёмная кромка
    for x in range(48):
        wave = 25 if (x // 4) % 2 else 24
        px(s, x, wave, (64, 52, 42))
        px(s, x, 1, (44, 36, 30))
        for y in range(wave + 1, QH):
            s.set_at((x, y), (0, 0, 0, 0))
    for x in range(2, 46, 9):                                       # складки
        for y in range(3, 24):
            c = s.get_at((x, y))
            if c.a:
                s.set_at((x, y), (max(0, c[0] - 26), max(0, c[1] - 24), max(0, c[2] - 22)))
    return soft_outline(s)


def kidmask():
    """Детский противогаз с биркой «не продаётся»: маленький резиновый, но противогаз, а не рация —
    овальная лицевая часть, одно большое круглое стекло в металлической оправе, снизу гофрированный
    фильтр, тесёмки в стороны. Лежит на ящике у двери: Роуз держит его для сына, а не на продажу."""
    s = canvas(34, 38)
    _shadow(s, 2, 33, 30, 4)
    RUB, RUB_HI, RUB_SH = (86, 96, 72), (108, 118, 92), (62, 70, 52)
    # лицевая часть — овал, а не коробка: коробка читалась рацией
    pygame.draw.ellipse(s, RUB, (3, 7, 28, 21))
    pygame.draw.ellipse(s, RUB_HI, (6, 9, 22, 9))
    pygame.draw.ellipse(s, RUB_SH, (3, 22, 28, 6))
    # большое стекло в оправе
    pygame.draw.circle(s, (176, 180, 168), (13, 17), 6)
    pygame.draw.circle(s, (96, 104, 84), (13, 17), 6, 1)
    pygame.draw.circle(s, (58, 64, 56), (13, 17), 4)
    pygame.draw.circle(s, (226, 226, 214), (11, 15), 2)       # блик
    # второе стекло — треснувшее, заклеено пластырем
    pygame.draw.circle(s, (150, 152, 138), (24, 17), 4)
    pygame.draw.line(s, (70, 74, 62), (21, 15), (27, 19), 1)
    rect(s, 22, 15, 5, 2, (216, 206, 186))
    # фильтр снизу: гофра
    rect(s, 12, 26, 11, 6, (72, 78, 60))
    for yy in (27, 29, 31):
        rect(s, 12, yy, 11, 1, (92, 98, 76))
    rect(s, 12, 32, 11, 1, (54, 58, 46))
    # тесёмки: две верёвки в стороны, а не антенны
    pygame.draw.line(s, (76, 70, 58), (4, 12), (1, 6), 1)
    pygame.draw.line(s, (76, 70, 58), (30, 12), (33, 7), 1)
    pygame.draw.line(s, (76, 70, 58), (4, 24), (1, 29), 1)
    tag = canvas(13, 9)                                       # бирка «не продаётся»
    rect(tag, 0, 0, 13, 9, (226, 218, 192))
    pygame.draw.rect(tag, (150, 140, 116), (0, 0, 13, 9), 1)
    rect(tag, 2, 3, 9, 1, (128, 118, 98))
    rect(tag, 2, 5, 6, 1, (128, 118, 98))
    s.blit(tag, (19, 30))
    return soft_outline(s)


def gasmasks():
    """Доска с крючками и тремя противогазами — товар лавки: для тех, кто ловит ниже баржи."""
    W, H = 2 * 48, 46
    s = canvas(W, H)
    rect(s, 2, 4, W - 4, 6, (108, 78, 46))                    # доска
    rect(s, 2, 4, W - 4, 2, (140, 104, 62))
    for x in (18, 46, 74):                                    # крючки
        pygame.draw.line(s, (70, 62, 54), (x, 10), (x, 15), 2)
        pygame.draw.circle(s, (56, 50, 44), (x, 15), 1)
    for i, x in enumerate((8, 36, 64)):
        rect(s, x, 15, 20, 18, (82, 92, 70))                  # резина
        rect(s, x, 15, 20, 4, (100, 110, 86))
        rect(s, x, 31, 20, 2, (62, 70, 54))
        pygame.draw.circle(s, (170, 178, 158), (x + 6, 23), 5)
        pygame.draw.circle(s, (92, 100, 82), (x + 6, 23), 5, 1)
        pygame.draw.circle(s, (172, 180, 160), (x + 14, 23), 5)
        pygame.draw.circle(s, (92, 100, 82), (x + 14, 23), 5, 1)
        px(s, x + 5, 21, (232, 230, 220))
        px(s, x + 13, 21, (232, 230, 220))
        rect(s, x + 7, 32, 6, 5, (70, 76, 58))                # фильтр
        if i == 1:                                            # один без фильтра — сняли, примеряли
            rect(s, x + 7, 32, 6, 5, (82, 92, 70))
            rect(s, x + 8, 33, 4, 3, (52, 56, 46))
    return soft_outline(s)


def oar_rack():
    """Вёсла в стойке: два весла стоймя в бочонке-подставке. У стены лавки — так их и держат, чтобы
    не лежали поперёк пола и было видно, что тут продают."""
    s = canvas(40, 52)
    _shadow(s, 3, 47, 34, 5)
    rect(s, 6, 34, 28, 14, (96, 70, 42))                      # бочонок
    rect(s, 6, 34, 28, 2, (128, 96, 56))
    for y in (38, 43):
        rect(s, 6, y, 28, 1, (72, 52, 32))                    # обручи
    rect(s, 6, 34, 2, 14, (118, 88, 52))
    for x, tilt in ((14, -3), (24, 3)):                       # два весла стоймя
        pygame.draw.line(s, (150, 112, 64), (x + tilt, 8), (x, 36), 4)
        pygame.draw.line(s, (178, 138, 84), (x + tilt - 1, 9), (x - 1, 35), 1)
        blade = pygame.Surface((10, 20), pygame.SRCALPHA)
        rect(blade, 0, 0, 10, 20, (158, 120, 70))
        rect(blade, 0, 0, 10, 2, (188, 146, 92))
        rot = pygame.transform.rotate(blade, -10 if tilt < 0 else 10)
        s.blit(rot, (x + tilt - 6, 0))
        rect(s, x + tilt - 3, 4, 6, 2, (120, 88, 50))         # вальок
    return soft_outline(s)


# ------------------------------------------------------------ мост: пулемёт, генератор, венок, щит «АРИЗОНА»
# В наборах нет ни пулемёта, ни генератора, а на блокпосту они — половина чтения места: гнездо из мешков
# без ствола читается кучей песка, прожектор без генератора — брошенным фонарём.
def mg():
    """Пулемёт на сошках: ствол на восток, лента в коробке сбоку. Две клетки в длину, одна в глубину."""
    s = canvas(48, 24)
    _shadow(s, 2, 18, 44, 6)
    for a, b in (((24, 13), (14, 23)), ((24, 13), (24, 23)), ((24, 13), (35, 23))):   # сошки
        pygame.draw.line(s, (74, 62, 46), a, b, 1)
    rect(s, 14, 7, 22, 6, (60, 62, 66))                                            # ствольная коробка
    rect(s, 14, 7, 22, 2, (110, 112, 114))
    rect(s, 14, 12, 22, 1, (38, 40, 42))
    rect(s, 36, 8, 10, 3, (48, 50, 52))                                            # ствол
    rect(s, 36, 8, 10, 1, (98, 100, 102))
    rect(s, 44, 7, 2, 5, (34, 36, 38))                                             # пламегаситель
    rect(s, 18, 13, 6, 4, (44, 46, 48))                                            # приёмник
    rect(s, 30, 5, 3, 2, (88, 90, 92))                                             # прицел
    rect(s, 2, 8, 11, 7, (86, 84, 52))                                             # коробка с лентой
    rect(s, 2, 8, 11, 1, (118, 116, 72))
    rect(s, 2, 14, 11, 1, (62, 60, 38))
    for x in range(13, 18):
        px(s, x, 11, (156, 130, 72))                                               # лента
    for x in range(3, 13, 3):                                                      # рёбра коробки
        pygame.draw.line(s, (70, 68, 42), (x, 9), (x, 13), 1)
    return s


def rope_rail():
    """Перила мостков: два столба и провисшая верёвка в два ряда — доски держатся на тросах."""
    s = canvas(48, 24)
    for x in (1, 43):
        rect(s, x, 4, 3, 18, (96, 74, 48))
        rect(s, x, 4, 3, 1, (128, 102, 66))
        px(s, x + 1, 9, (70, 52, 34))
    for base in (7, 13):                                                           # две верёвки провисают
        for i in range(4, 44):
            y = base + int(3.2 * math.sin(math.pi * (i - 4) / 40))
            px(s, i, y, (146, 126, 92))
            if i % 3 == 0:
                px(s, i, y + 1, (112, 96, 70))
    return soft_outline(s)


def generator():
    """Полевой генератор: кожух с рёбрами, выхлоп вверх, кабель уходит вбок."""
    s = canvas(24, 24)
    _shadow(s, 2, 18, 20, 5)
    rect(s, 3, 8, 18, 11, (96, 96, 78))                                            # кожух
    rect(s, 3, 8, 18, 1, (124, 124, 102))
    rect(s, 3, 18, 18, 2, (68, 68, 54))
    for y in range(10, 17, 2):                                                     # рёбра
        rect(s, 5, y, 11, 1, (76, 76, 60))
    rect(s, 17, 9, 3, 5, (120, 120, 96))                                           # щиток
    px(s, 18, 11, (220, 190, 70))
    rect(s, 19, 3, 2, 5, (58, 56, 50))                                             # выхлоп
    px(s, 19, 2, (40, 38, 34))
    for x in (4, 8):                                                               # салазки
        rect(s, x, 20, 3, 1, (54, 52, 46))
    pygame.draw.line(s, (40, 40, 36), (21, 16), (23, 20), 1)                       # кабель
    return soft_outline(s)


def wreath():
    """Венок из сухих веток и выцветших цветов с лентой — память о том, кто ушёл под воду."""
    s = canvas(24, 24)
    _shadow(s, 3, 17, 18, 6)
    pygame.draw.circle(s, (58, 74, 44), (12, 11), 8, 3)                            # ветки
    pygame.draw.circle(s, (44, 58, 34), (12, 11), 8, 1)
    for a in range(0, 360, 24):                                                    # хвоя
        x = 12 + int(7.4 * math.cos(math.radians(a)))
        y = 11 + int(7.4 * math.sin(math.radians(a)))
        px(s, x, y, (78, 96, 56))
    for x, y in ((9, 6), (14, 7), (16, 12), (10, 14)):                             # выцветшие цветы
        px(s, x, y, (198, 192, 164))
        px(s, x + 1, y, (176, 168, 140))
        px(s, x, y + 1, (166, 158, 132))
    rect(s, 10, 18, 4, 3, (128, 44, 44))                                           # лента
    rect(s, 10, 18, 4, 1, (156, 62, 56))
    return s


def note():
    """Приколотый к стене лист: карандашные строки и гвоздь. На будке — «фургон — без досмотра»."""
    s = canvas(48, 54)
    rect(s, 6, 4, 36, 44, (216, 210, 192))                                         # бумага
    rect(s, 6, 4, 36, 1, (234, 230, 214))
    pygame.draw.rect(s, (150, 142, 124), (6, 4, 36, 44), 1)
    rect(s, 35, 7, 6, 6, (202, 196, 178))                                          # загнутый угол
    pygame.draw.circle(s, (152, 46, 36), (13, 8), 2)                               # кнопка
    f0 = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 5)
    s.blit(f0.render("ФУРГОН", False, (74, 72, 66)), (12, 13))
    s.blit(f0.render("— БЕЗ —", False, (100, 96, 88)), (12, 21))
    s.blit(f0.render("ДОСМОТРА", False, (74, 72, 66)), (8, 29))
    for y in (40, 44):                                                             # карандашные строки
        pygame.draw.line(s, (120, 116, 106), (12, y), (36, y), 1)
    return s


def sign_arizona():
    """Щит на границе: «АРИЗОНА» белым по зелёному — штат начинается за мостом."""
    W = 2 * 48
    s = canvas(W, 76)
    for x in (10, W - 16):
        _shadow(s, x - 4, 68, 15, 6)
        rect(s, x, 44, 6, 26, (98, 96, 90))
        rect(s, x, 44, 1, 26, (132, 130, 122))
        for yy in (50, 60):
            pygame.draw.circle(s, (58, 56, 52), (x + 3, yy), 1)
    pygame.draw.rect(s, (32, 78, 50), (2, 2, W - 4, 44))                           # зелёное поле
    pygame.draw.rect(s, (216, 220, 208), (4, 4, W - 8, 40), 1)
    pygame.draw.rect(s, (32, 78, 50), (6, 6, W - 12, 36))
    f0 = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 14)
    f1 = pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), 6)
    t = f0.render("АРИЗОНА", False, (238, 240, 232))
    s.blit(t, t.get_rect(center=(W // 2, 17)))
    t = f1.render("ПРОЕЗД · 50 КРЫШЕК", False, (206, 214, 200))
    s.blit(t, t.get_rect(center=(W // 2, 33)))
    for x, y, h in ((18, 50, 8), (W - 26, 54, 6)):                                 # ржавые потёки
        rect(s, x, y, 2, h, (146, 92, 58))
    pygame.draw.circle(s, (92, 84, 72), (W - 20, 36), 2)                           # пробоина
    pygame.draw.circle(s, (40, 38, 34), (W - 20, 36), 1)
    return soft_outline(s)


def _boom(up):
    """Шлагбаум блокпоста, вид сверху: бетонная тумба у будки, стрела на четыре клетки поперёк проезда.
    Опущена — полосатая стрела лежит поперёк полос вниз по кадру; поднята (пошлина уплачена) — торчит
    вверх над тумбой, противовес опустился. Обе картинки одного размера: карта меняет одну на другую."""
    s = canvas(24, 120)
    top = 24                                                                       # над тумбой — место для поднятой стрелы
    if up:
        rect(s, 13, top + 8, 3, 6, (38, 34, 32, 70))                               # короткая тень поднятой стрелы
        for i in range(7):                                                         # стрела вверх: полосы через 4
            y = top + 4 - (i + 1) * 4
            col = (196, 52, 42) if i % 2 == 0 else (232, 226, 208)
            rect(s, 9, y, 4, 4, col)
            rect(s, 9, y, 1, 4, (222, 96, 82) if i % 2 == 0 else (250, 246, 236))
            rect(s, 12, y, 1, 4, (120, 34, 28) if i % 2 == 0 else (168, 162, 148))
        pygame.draw.rect(s, (58, 52, 48), (8, top + 4 - 28, 6, 30), 1)
        wy = top + 11                                                              # противовес опущен к земле
    else:
        rect(s, 13, top + 10, 2, 84, (38, 34, 32, 70))                             # тень стрелы на асфальте
        for i in range(21):
            y = top + 10 + i * 4
            col = (196, 52, 42) if i % 2 == 0 else (232, 226, 208)
            rect(s, 9, y, 4, 4, col)
            rect(s, 9, y, 1, 4, (222, 96, 82) if i % 2 == 0 else (250, 246, 236))
            rect(s, 12, y, 1, 4, (120, 34, 28) if i % 2 == 0 else (168, 162, 148))
        pygame.draw.rect(s, (58, 52, 48), (8, top + 9, 6, 85), 1)
        rect(s, 9, top + 92, 4, 4, (60, 56, 52))                                   # резиновый наконечник
        wy = top + 2
    rect(s, 15, wy, 8, 8, (86, 78, 66))                                            # противовес — чушка
    pygame.draw.rect(s, (52, 46, 40), (15, wy, 8, 8), 1)
    rect(s, 16, wy + 1, 7, 1, (116, 106, 90))
    for x in range(17, 22, 2):
        pygame.draw.line(s, (66, 60, 50), (x, wy + 1), (x, wy + 6), 1)
    rect(s, 4, top + 1, 16, 10, (150, 146, 138))                                   # бетонная тумба
    pygame.draw.rect(s, (72, 68, 62), (4, top + 1, 16, 10), 1)
    rect(s, 4, top + 1, 16, 2, (184, 180, 170))
    rect(s, 4, top + 9, 16, 2, (104, 100, 94))
    rect(s, 6, top + 4, 12, 3, (128, 124, 116))
    for x in range(7, 19, 4):
        px(s, x, top + 5, (196, 52, 42))
    pygame.draw.circle(s, (52, 48, 44), (11, top + 10), 2)                         # ось вращения
    px(s, 5, top + 2, (204, 198, 186))
    return soft_outline(s)


def boom():
    return _boom(False)


def boom_up():
    return _boom(True)


def autopanel():
    """Дверь, сорванная с машины и брошенная на песок: краска, проём стекла, ручка, вмятина, обломок петли.
    Лежит плашмя — слой floor, чтобы по ней ходили."""
    s = canvas(36, 28)
    _shadow(s, 3, 21, 30, 6)
    pygame.draw.polygon(s, (38, 54, 66), [(3, 6), (32, 2), (34, 21), (6, 25)])     # тень по кромке
    pygame.draw.polygon(s, (64, 92, 108), [(3, 4), (32, 1), (33, 19), (5, 23)])    # полотно двери
    pygame.draw.polygon(s, (88, 120, 136), [(4, 5), (31, 2), (32, 17), (6, 21)])
    pygame.draw.line(s, (32, 46, 56), (3, 4), (32, 1), 1)                          # верхняя кромка
    pygame.draw.polygon(s, (28, 40, 48), [(6, 7), (18, 4), (19, 12), (7, 15)])     # проём стекла — пусто
    pygame.draw.polygon(s, (150, 196, 214), [(7, 7), (16, 5), (16, 8), (7, 10)])   # осколок стекла
    pygame.draw.line(s, (44, 62, 72), (20, 4), (21, 20), 1)                        # шов рамки
    rect(s, 24, 12, 6, 2, (202, 204, 200))                                         # ручка
    rect(s, 24, 15, 3, 1, (120, 122, 118))
    for x, y in ((25, 5), (28, 8), (27, 16), (31, 6), (10, 18), (14, 20)):         # ржавые пятна
        px(s, x, y, (150, 96, 58))
    pygame.draw.polygon(s, (44, 66, 80), [(9, 19), (13, 16), (16, 21)])            # вмятина
    rect(s, 1, 12, 3, 6, (74, 66, 58))                                             # обломок петли
    px(s, 2, 14, (40, 36, 32))
    return soft_outline(s)


# ------------------------------------------------------------ церковь Нидлса: неф, алтарь, ризница, каморка Ноа
# В наборах нет ни одной скамьи, повёрнутой к алтарю: все нарисованы лицом к камере, то есть в церкви они
# смотрели бы в стену за алтарём (замечание автора «скамейки смотрят в стену»). Нет и алтаря, кафедры,
# доски с именами утонувших, иконы. Церковь маленькая и деревянная: тёмное дерево, белое полотно, свечи.
# Рисуется в полный размер (48 px = клетка), поэтому все функции — в _mark_full.
WOOD_D = (74, 52, 32)
WOOD_M = (104, 74, 44)
WOOD_L = (134, 100, 60)
CLOTH = (226, 220, 202)
GOLD = (184, 148, 68)


def _font(n):
    return pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), n)


def _fit_text(text, size, maxw, color, min_size=5):
    """Строка, ужатая по ширине доски: шрифт уменьшается, пока не влезет (как в sign_painted)."""
    while size > min_size:
        f = _font(size)
        if f.size(text)[0] <= maxw:
            return f.render(text, False, color)
        size -= 1
    return _font(min_size).render(text, False, color)


def pew():
    """Скамья лицом к алтарю: спинка к нам, за ней сиденье, на полочке — молитвенник.
    Ключевое отличие от наборных скамей: человек на ней сидит спиной к камере, лицом к алтарю."""
    s = canvas(96, 54)
    _shadow(s, 3, 48, 90, 5)
    rect(s, 4, 16, 88, 15, WOOD_M)                            # сиденье (дальний план)
    rect(s, 4, 16, 88, 3, WOOD_L)
    rect(s, 38, 8, 20, 9, CLOTH)                              # молитвенник на полке для коленей
    rect(s, 38, 8, 20, 2, (242, 236, 218))
    rect(s, 47, 8, 2, 9, (150, 140, 118))
    rect(s, 2, 31, 92, 6, WOOD_L)                             # верхняя планка спинки — к нам
    rect(s, 2, 31, 92, 2, (158, 120, 72))
    rect(s, 4, 37, 88, 12, WOOD_D)                            # спинка
    for x in range(8, 90, 9):
        rect(s, x, 38, 2, 10, (88, 62, 38))
    rect(s, 3, 44, 90, 3, (58, 40, 26))
    rect(s, 4, 30, 4, 14, WOOD_M)                             # торцы
    rect(s, 88, 30, 4, 14, WOOD_M)
    return soft_outline(s)


def station_bench():
    """Скамья зала ожидания лицом к перрону: спинка к залу, чугунные ножки, номер на спинке.
    Люди садятся спиной к нам — так и стоят скамьи в зале: лицом к путям."""
    s = canvas(96, 52)
    _shadow(s, 3, 46, 90, 5)
    rect(s, 4, 17, 88, 14, (126, 96, 62))                     # сиденье
    rect(s, 4, 17, 88, 3, (152, 118, 78))
    rect(s, 2, 30, 92, 4, (66, 60, 54))                       # чугунная рама
    for x in (8, 84):
        rect(s, x, 34, 4, 14, (58, 54, 50))
    rect(s, 4, 38, 88, 8, (78, 64, 50))                       # спинка (к нам)
    for x in range(7, 90, 11):
        rect(s, x, 38, 3, 8, (100, 84, 64))
    rect(s, 2, 34, 92, 5, (110, 92, 68))                      # верхняя планка
    rect(s, 2, 34, 92, 2, (138, 116, 86))
    rect(s, 42, 35, 12, 4, (168, 148, 110))                   # номерок
    s.blit(_font(5).render("7", False, (54, 46, 34)), (46, 35))
    return soft_outline(s)


def altar():
    """Алтарь: стол под белым полотном до полу, чаша, два подсвечника, красная кайма по подолу."""
    s = canvas(96, 74)
    _shadow(s, 2, 68, 92, 5)
    rect(s, 2, 12, 92, 10, (150, 112, 70))                    # столешница
    rect(s, 2, 12, 92, 3, (182, 142, 92))
    rect(s, 2, 21, 92, 2, (112, 82, 50))
    rect(s, 4, 22, 88, 44, (208, 200, 180))                   # полотно до полу
    rect(s, 4, 22, 88, 2, (238, 232, 214))
    for y in range(28, 66, 10):                               # складки
        pygame.draw.line(s, (188, 180, 160), (7, y), (88, y + 1), 1)
    rect(s, 4, 22, 3, 44, (176, 168, 148))
    rect(s, 89, 22, 3, 44, (176, 168, 148))
    rect(s, 5, 62, 86, 4, (146, 62, 48))                      # кайма
    pygame.draw.circle(s, GOLD, (48, 8), 5)                   # чаша
    rect(s, 46, 3, 5, 6, GOLD)
    pygame.draw.circle(s, (234, 208, 126), (47, 6), 2)
    for x in (20, 74):                                        # подсвечники со свечами
        rect(s, x - 3, 15, 6, 2, GOLD)
        rect(s, x - 2, 4, 4, 12, (198, 190, 160))
        px(s, x - 1, 2, (255, 224, 150))
        px(s, x, 1, (255, 240, 190))
    return soft_outline(s)


def pulpit():
    """Кафедра: узкий корпус на ступеньке, наклонная столешница, раскрытая Библия.
    Стоит сбоку от алтаря, лицом в неф: с неё Эли читает «Река — это граница»."""
    s = canvas(46, 88)
    _shadow(s, 3, 82, 40, 5)
    rect(s, 8, 24, 30, 58, WOOD_M)                            # корпус
    rect(s, 8, 24, 3, 58, WOOD_L)
    rect(s, 34, 24, 4, 58, WOOD_D)
    for y in range(32, 78, 12):                               # филёнки
        rect(s, 12, y, 22, 8, (92, 64, 40))
        rect(s, 12, y, 22, 1, (118, 86, 52))
    rect(s, 6, 18, 34, 8, WOOD_L)                             # наклонная столешница
    rect(s, 6, 18, 34, 3, (160, 122, 76))
    rect(s, 10, 9, 26, 11, CLOTH)                             # Библия
    rect(s, 22, 9, 2, 11, (150, 140, 118))
    rect(s, 12, 11, 9, 1, (122, 114, 96))
    rect(s, 25, 12, 8, 1, (122, 114, 96))
    rect(s, 4, 80, 38, 5, WOOD_D)                             # ступенька
    return soft_outline(s)


def names_board():
    """Дощечки с именами утонувших на переправе: доска в тёмной раме, имена краской и мелом.
    Река — граница, и она забирает: у этой доски ставят свечи вместо поминального стола."""
    W, H = 96, 58
    s = canvas(W, H)
    rect(s, 0, 0, W, H, (88, 60, 38))
    rect(s, 1, 1, W - 2, 2, (122, 88, 54))
    rect(s, 4, 4, W - 8, H - 8, (54, 42, 32))
    s.blit(_fit_text("УТОНУЛИ НА ПЕРЕПРАВЕ", 7, W - 16, (212, 204, 182)), (7, 6))
    pygame.draw.line(s, (128, 116, 96), (7, 16), (88, 16), 1)
    rows = ("ДЖО КАРР, ПАРОМЩИК", "МЭРИ ЭШЛИ", "ТИММИ, 9 ЛЕТ", "БИЛЛ ХОК", "САРА, ДОЧЬ САРЫ")
    for i, line in enumerate(rows):
        s.blit(_fit_text(line, 7, W - 16, (198, 192, 174) if i % 2 == 0 else (172, 166, 150)),
               (8, 18 + i * 7))
    for x in (3, W - 4):
        for y in (3, H - 4):
            pygame.draw.circle(s, (46, 40, 34), (x, y), 1)
    return soft_outline(s)


def river_map():
    """Карта реки с крестиками у бродов: лист на доске, Колорадо синим, у перекатов — крестики.
    Эли отмечает, где река забрала человека, — и где её можно перейти."""
    W, H = 96, 62
    s = canvas(W, H)
    rect(s, 0, 0, W, H, (96, 68, 42))
    rect(s, 3, 3, W - 6, H - 6, (214, 202, 172))
    rect(s, 3, 3, W - 6, 2, (234, 224, 198))
    for y in range(8, H - 8, 6):                               # сетка карты
        pygame.draw.line(s, (198, 186, 158), (4, y), (W - 5, y), 1)
    for x in range(10, W - 6, 14):
        pygame.draw.line(s, (198, 186, 158), (x, 5), (x, H - 6), 1)
    pts = [(8, 48), (22, 40), (30, 24), (46, 20), (58, 30), (72, 26), (88, 14)]
    pygame.draw.lines(s, (86, 118, 150), False, pts, 3)
    pygame.draw.lines(s, (54, 84, 116), False, pts, 1)
    for (x, y) in ((22, 40), (46, 20), (72, 26)):
        pygame.draw.line(s, (150, 46, 34), (x - 3, y - 3), (x + 3, y + 3), 1)
        pygame.draw.line(s, (150, 46, 34), (x + 3, y - 3), (x - 3, y + 3), 1)
    s.blit(_font(6).render("КОЛОРАДО", False, (66, 92, 120)), (34, 8))
    s.blit(_font(5).render("МОСТ", False, (126, 80, 58)), (60, 34))
    s.blit(_font(5).render("ПАРОМ", False, (126, 80, 58)), (8, 53))
    return soft_outline(s)


def icon():
    """Икона на стене: тёмная доска в киоте, лик с нимбом, трещина по низу.
    Под ней оставляют обувь и колыбели тех, кого забрала вода."""
    s = canvas(44, 58)
    rect(s, 0, 0, 44, 58, (78, 54, 34))
    rect(s, 2, 2, 40, 54, (108, 78, 46))
    rect(s, 5, 5, 34, 48, (58, 46, 38))
    pygame.draw.circle(s, (150, 126, 68), (22, 20), 10)       # нимб
    pygame.draw.circle(s, (206, 184, 128), (22, 20), 10, 1)
    pygame.draw.circle(s, (196, 176, 140), (22, 24), 5)       # лик
    rect(s, 15, 31, 14, 18, (116, 74, 58))                    # одежды
    rect(s, 15, 31, 14, 2, (146, 100, 74))
    pygame.draw.line(s, (42, 32, 26), (12, 12), (10, 46), 1)  # трещина
    pygame.draw.line(s, (42, 32, 26), (10, 46), (14, 52), 1)
    rect(s, 36, 6, 3, 3, (198, 150, 62))                      # гвоздик оклада
    rect(s, 5, 6, 3, 3, (198, 150, 62))
    return soft_outline(s)


def cradle():
    """Пустая колыбель у иконы: качалка, борта, внутри свёрнутое одеяльце. Её принесли и не унесли —
    дети болеют от реки, и эту колыбель ждали на «после»."""
    s = canvas(46, 42)
    _shadow(s, 3, 37, 40, 4)
    rect(s, 8, 14, 30, 15, WOOD_M)                            # борта
    rect(s, 8, 14, 30, 3, WOOD_L)
    for x in range(12, 36, 6):
        rect(s, x, 18, 1, 9, (84, 58, 36))
    rect(s, 10, 20, 26, 7, (206, 196, 176))                   # одеяльце
    rect(s, 10, 20, 26, 2, (228, 220, 202))
    rect(s, 12, 8, 22, 7, (150, 116, 74))                     # изголовье
    rect(s, 12, 8, 22, 2, (176, 138, 90))
    pygame.draw.arc(s, WOOD_D, (5, 27, 36, 14), 0.15, 2.95, 3)  # качалка
    pygame.draw.arc(s, (58, 40, 26), (5, 27, 36, 14), 0.15, 2.95, 1)
    return soft_outline(s)


def cult_robe():
    """Белая роба «Детей Единства», брошенная на пол каморки. Не разложена, а СКОМКАНА: неровная куча
    ткани, из-под неё торчит рукав с манжетой и выпростан край подола, в заломах — тень, у ворота
    бурый след, рядом брошен поясок. В этом её везли через мост — Эли не выбросил, но и не повесил."""
    s = canvas(96, 44)
    _shadow(s, 6, 37, 84, 5)
    BASE, HI, SH, IN = (205, 200, 185), (232, 227, 212), (172, 166, 150), (140, 134, 120)
    # куча: неровный холм, а не разложенная рубаха (разложенная читалась мёртвой птицей)
    heap = [(8, 34), (14, 24), (26, 16), (40, 12), (54, 15), (66, 20), (80, 26),
            (88, 32), (84, 38), (64, 40), (44, 41), (24, 40), (10, 39)]
    pygame.draw.polygon(s, BASE, heap)
    pygame.draw.polygon(s, HI, [(26, 17), (40, 13), (54, 16), (50, 25), (36, 27), (26, 24)])
    pygame.draw.polygon(s, SH, [(13, 26), (24, 22), (31, 31), (17, 36)])
    pygame.draw.polygon(s, SH, [(62, 21), (75, 27), (71, 37), (57, 32)])
    pygame.draw.polygon(s, IN, [(44, 30), (55, 28), (59, 35), (47, 38)])   # глубокая складка
    # рукав, торчащий из кучи влево, с отвисшей манжетой
    pygame.draw.polygon(s, BASE, [(15, 22), (2, 15), (0, 22), (12, 29)])
    pygame.draw.polygon(s, SH, [(2, 15), (0, 22), (7, 25), (8, 18)])
    # выпростанный край подола справа, с оборванной кромкой
    pygame.draw.polygon(s, HI, [(74, 27), (92, 23), (94, 30), (76, 34)])
    for x in range(78, 94, 4):
        pygame.draw.line(s, (162, 156, 140), (x, 29), (x + 1, 32), 1)
    # заломы: короткие тени поперёк кучи
    for pts in ([(30, 22), (34, 30), (32, 37)], [(50, 18), (48, 27), (46, 35)],
                [(60, 24), (58, 31), (55, 38)]):
        pygame.draw.lines(s, (190, 184, 168), False, pts, 1)
    rect(s, 40, 20, 7, 3, (126, 78, 58))                      # бурый след у ворота
    pygame.draw.line(s, (186, 166, 130), (18, 41), (40, 41), 2)   # поясок, брошенный рядом
    return soft_outline(s)


def bundle():
    """Котомка: узел из платка с лямкой — всё, что у неё было с собой, когда она прыгнула из фургона."""
    s = canvas(28, 32)
    _shadow(s, 2, 27, 24, 4)
    pygame.draw.ellipse(s, (140, 116, 88), (3, 9, 22, 19))
    pygame.draw.ellipse(s, (162, 136, 104), (6, 11, 16, 10))
    rect(s, 10, 4, 8, 8, (150, 124, 92))                      # узел
    rect(s, 11, 3, 6, 2, (174, 148, 112))
    pygame.draw.line(s, (96, 78, 58), (13, 4), (23, 1), 2)    # лямка
    return soft_outline(s)


def blanket():
    """Одеяло на полу каморки: свёрнуто в валик, край отвернулся, под голову — свёрнутая куртка.
    Постель беглянки: спать на полу, но не на голых досках."""
    s = canvas(58, 36)
    _shadow(s, 2, 31, 54, 4)
    pygame.draw.ellipse(s, (96, 84, 76), (2, 10, 54, 20))     # одеяло, свёрнутое вдвое
    pygame.draw.ellipse(s, (112, 98, 88), (5, 12, 48, 15))
    pygame.draw.ellipse(s, (86, 74, 68), (8, 18, 42, 9))
    for x in range(12, 50, 9):                                # складки
        pygame.draw.line(s, (78, 68, 62), (x, 14), (x + 3, 25), 1)
    pygame.draw.ellipse(s, (150, 132, 112), (3, 8, 15, 9))    # отвернувшийся край
    pygame.draw.ellipse(s, (168, 150, 128), (5, 9, 11, 5))
    pygame.draw.ellipse(s, (60, 54, 52), (2, 27, 54, 4))      # тень под ним
    pygame.draw.ellipse(s, (206, 198, 182), (42, 6, 14, 10))  # куртка под голову
    pygame.draw.ellipse(s, (222, 214, 198), (44, 7, 10, 5))
    return soft_outline(s)


def harmonium():
    """Фисгармония на две клетки, лицом в неф: корпус, в нижней половине — клавиатура с белыми
    и чёрными клавишами, над ней пюпитр с раскрытым сборником, внизу педальная колодка.
    Стоит у северной стены за первыми скамьями, клавишами к залу."""
    s = canvas(96, 78)
    _shadow(s, 6, 72, 84, 5)
    rect(s, 10, 24, 76, 46, WOOD_M)                           # корпус
    rect(s, 10, 24, 3, 46, WOOD_L)
    rect(s, 83, 24, 3, 46, WOOD_D)
    rect(s, 10, 20, 76, 6, WOOD_L)                            # крышка над клавиатурой
    rect(s, 10, 20, 76, 2, (166, 128, 80))
    for x in (14, 78):                                        # боковые стойки
        rect(s, x, 26, 4, 42, (104, 72, 44))
    rect(s, 18, 30, 60, 14, (54, 42, 30))                     # тень под клавишами
    rect(s, 18, 31, 60, 11, (240, 236, 222))                  # белые клавиши
    for i in range(9):                                        # чёрные клавиши
        rect(s, 21 + i * 6, 31, 3, 6, (46, 40, 34))
    rect(s, 18, 42, 60, 2, (88, 60, 36))
    rect(s, 16, 46, 64, 16, (92, 64, 40))                     # панель под клавиатурой
    rect(s, 16, 46, 64, 1, (120, 88, 54))
    rect(s, 30, 48, 36, 12, (78, 54, 34))                     # филёнка
    rect(s, 46, 48, 2, 12, (64, 44, 28))
    rect(s, 20, 64, 56, 7, WOOD_D)                            # педальная колодка
    rect(s, 20, 64, 56, 1, (78, 54, 34))
    rect(s, 28, 2, 40, 18, CLOTH)                             # раскрытый сборник на пюпитре
    rect(s, 47, 2, 2, 18, (150, 140, 118))
    rect(s, 30, 6, 15, 1, (122, 114, 96))
    rect(s, 30, 10, 15, 1, (122, 114, 96))
    rect(s, 52, 6, 14, 1, (122, 114, 96))
    rect(s, 52, 10, 14, 1, (122, 114, 96))
    rect(s, 24, 17, 48, 3, WOOD_M)                            # полка пюпитра
    return soft_outline(s)


# ------------------------------------------------------------ вокзал Санта-Фе: русские вывески, касса, чемоданы
# Набор railway-station английский: STATION и DELAYED в русском городе читаются как чужая наклейка.
# Поэтому вывески, табло, окошко кассы, компостер и билет рисуются здесь — с русским текстом (автор 29.10).
def carpet_run():
    """Ковровая дорожка в неф: одна полоса 2×11 клеток от порога до алтаря. Раньше клали кусками
    2×2, и на стыках были видны швы (замечание автора 29.10 — «дорожка без разрыва»).
    Тёмно-красное поле, светлая кромка, крестик по центру каждой клетки."""
    W, H = 96, 11 * 48
    s = canvas(W, H)
    rect(s, 0, 0, W, H, (110, 48, 42))
    for y in range(0, H, 4):                                  # ворс: поперечные полосы
        rect(s, 0, y, W, 2, (118, 54, 46) if (y // 4) % 2 == 0 else (102, 44, 40))
    rect(s, 0, 0, W, 6, (172, 146, 104))                      # торцы дорожки
    rect(s, 0, H - 6, W, 6, (172, 146, 104))
    rect(s, 2, 6, 3, H - 12, (172, 146, 104))                 # кромка вдоль
    rect(s, W - 5, 6, 3, H - 12, (172, 146, 104))
    rect(s, 7, 6, 2, H - 12, (86, 34, 32))
    rect(s, W - 9, 6, 2, H - 12, (86, 34, 32))
    for i in range(1, 10):                                    # крестик по центру клетки
        cy = i * 48 + 24
        rect(s, 44, cy - 7, 8, 3, (176, 146, 100))
        rect(s, 46, cy - 11, 4, 11, (176, 146, 100))
        rect(s, 32, cy - 2, 4, 4, (148, 116, 76))
        rect(s, 60, cy - 2, 4, 4, (148, 116, 76))
    return s

def sign_hall():
    """Эмалированная вывеска в зале: «СТАНЦИЯ» и «САНТА-ФЕ · 2077» под ней."""
    W, H = 96, 40
    s = canvas(W, H)
    rect(s, 1, 3, W - 2, H - 6, (54, 78, 62))
    rect(s, 1, 3, W - 2, 2, (88, 114, 94))
    rect(s, 3, 5, W - 6, H - 10, (238, 236, 226))
    t = _fit_text("СТАНЦИЯ", 18, W - 16, (38, 58, 46))
    s.blit(t, ((W - t.get_width()) // 2, 7))
    t = _fit_text("САНТА-ФЕ · 2077", 7, W - 16, (120, 96, 62))
    s.blit(t, ((W - t.get_width()) // 2, 27))
    return soft_outline(s)


def board_delayed():
    """Табло отправления: «ЗАДЕРЖАН» жёлтым по чёрному. Поезд 24.10.2077 так и не пришёл."""
    W, H = 96, 44
    s = canvas(W, H)
    rect(s, 0, 0, W, H, (58, 62, 66))
    rect(s, 1, 1, W - 2, 2, (86, 90, 94))
    rect(s, 2, 2, W - 4, H - 4, (26, 28, 30))
    t = _fit_text("ЗАДЕРЖАН", 16, W - 12, (232, 214, 120))
    s.blit(t, ((W - t.get_width()) // 2, 4))
    t = _fit_text("САНТА-ФЕ — БАРСТОУ", 7, W - 12, (204, 200, 186))
    s.blit(t, ((W - t.get_width()) // 2, 23))
    t = _fit_text("24.10.2077", 7, W - 12, (166, 162, 150))
    s.blit(t, ((W - t.get_width()) // 2, 32))
    return soft_outline(s)


def board_arrivals():
    """Табло прибытия: три строки с временем и городом, четвёртая — прочерк.
    Слева — расписание, справа — то, что от него осталось."""
    W, H = 96, 58
    s = canvas(W, H)
    rect(s, 0, 0, W, H, (56, 58, 62))
    rect(s, 2, 2, W - 4, H - 4, (22, 24, 26))
    s.blit(_font(7).render("ПРИБЫТИЕ", False, (188, 186, 176)), (5, 4))
    pygame.draw.line(s, (70, 72, 76), (5, 14), (W - 5, 14), 1)
    rows = (("12:40", "ФЛАГСТАФ", (214, 214, 200)), ("14:05", "КИНГМАН", (196, 196, 184)),
            ("06:10", "БАРСТОУ", (150, 150, 140)), ("--:--", "————", (92, 94, 90)))
    for i, (t, city, col) in enumerate(rows):
        y = 17 + i * 9
        s.blit(_font(7).render(t, False, col), (5, y))
        s.blit(_fit_text(city, 7, W - 42, col), (40, y))
        rect(s, 6, y + 8, W - 12, 1, (48, 50, 52))
    return soft_outline(s)


def ticket_window():
    """Окошко кассы: проём в стене, латунная решётка, полка-подоконник, табличка «КАССА».
    Через него видно стол кассира — и то, что кассир за ним остался."""
    W, H = 96, 74
    s = canvas(W, H)
    rect(s, 3, 14, W - 6, 44, (28, 22, 18))                   # тёмный проём
    rect(s, 3, 14, W - 6, 3, (58, 46, 38))
    rect(s, 5, 17, W - 10, 8, (52, 44, 36))                   # дальней стены чуть видно
    for x in range(14, W - 10, 12):                           # прутья решётки
        rect(s, x, 16, 2, 40, (128, 104, 58))
        rect(s, x, 16, 1, 40, (166, 138, 80))
    rect(s, 1, 56, W - 2, 7, (122, 90, 56))                   # подоконник
    rect(s, 1, 56, W - 2, 2, (154, 116, 72))
    rect(s, 1, 62, W - 2, 3, (86, 62, 38))
    rect(s, 8, 0, 44, 13, (196, 192, 180))                    # табличка
    pygame.draw.rect(s, (120, 116, 106), (8, 0, 44, 13), 1)
    s.blit(_font(9).render("КАССА", False, (58, 54, 48)), (12, 1))
    return soft_outline(s)


def composter():
    """Компостер: чугунный пресс с ручкой и щелью для билета. Бил даты, пока было что бить."""
    s = canvas(30, 26)
    _shadow(s, 2, 21, 26, 4)
    rect(s, 4, 11, 22, 10, (74, 74, 78))                      # корпус
    rect(s, 4, 11, 22, 2, (104, 104, 108))
    rect(s, 5, 20, 20, 1, (52, 52, 56))
    rect(s, 12, 4, 6, 7, (60, 60, 64))                        # головка
    rect(s, 12, 1, 3, 4, (102, 102, 106))                     # ручка
    rect(s, 16, 1, 9, 2, (102, 102, 106))
    rect(s, 8, 14, 14, 3, (30, 30, 34))                       # щель
    rect(s, 10, 13, 8, 2, (222, 206, 168))                    # билет в щели
    return soft_outline(s)


def ticket():
    """Билет до Барстоу, пробитый компостером: дата 24.10.2077, прокол у края. Поезд не пришёл."""
    s = canvas(28, 18)
    rect(s, 1, 3, 26, 13, (222, 206, 168))
    rect(s, 1, 3, 26, 1, (240, 228, 196))
    rect(s, 1, 15, 26, 1, (186, 170, 136))
    s.blit(_font(7).render("2077", False, (98, 66, 46)), (3, 6))
    pygame.draw.circle(s, (60, 44, 32), (23, 9), 2)           # прокол
    return soft_outline(s)


def clerk():
    """Кассир за окошком: скелет в форменном сюртуке на стуле, билет так и остался в руке.
    Он ждал поезд вместе со всеми — и дождался только нас."""
    s = canvas(44, 66)
    _shadow(s, 3, 60, 38, 5)
    rect(s, 6, 26, 32, 26, (52, 52, 58))                      # сюртук на стуле
    rect(s, 6, 26, 32, 3, (74, 74, 82))
    rect(s, 8, 30, 28, 1, (40, 40, 46))
    for y in (34, 38):                                        # лацканы
        pygame.draw.line(s, (70, 70, 80), (14, y), (30, y), 1)
    pygame.draw.circle(s, (208, 202, 180), (22, 20), 7)       # череп
    pygame.draw.circle(s, (176, 170, 150), (22, 20), 7, 1)
    px(s, 19, 19, (38, 34, 30))
    px(s, 25, 19, (38, 34, 30))
    rect(s, 19, 24, 7, 2, (178, 172, 152))                    # челюсть
    for y in (30, 33, 36):                                    # рёбра
        rect(s, 14, y, 16, 1, (200, 194, 172))
    rect(s, 11, 33, 4, 13, (208, 202, 180))                   # рука
    rect(s, 7, 44, 9, 3, (208, 202, 180))
    rect(s, 3, 42, 9, 6, (226, 210, 172))                     # билет в руке
    rect(s, 4, 44, 7, 1, (180, 166, 132))
    rect(s, 13, 54, 5, 7, (208, 202, 180))                    # кости ног
    rect(s, 22, 54, 5, 7, (208, 202, 180))
    return soft_outline(s)


def doll():
    """Тряпичная кукла, забытая на скамье: лицо стёрто, платье выцвело. Хозяйка так и не вернулась."""
    s = canvas(22, 28)
    _shadow(s, 2, 24, 18, 3)
    rect(s, 6, 14, 10, 10, (176, 122, 104))                   # платье
    rect(s, 6, 14, 10, 2, (196, 142, 120))
    pygame.draw.circle(s, (224, 200, 172), (11, 8), 5)        # голова
    rect(s, 7, 3, 8, 3, (150, 110, 70))                       # волосы
    px(s, 9, 8, (60, 50, 44))
    px(s, 13, 8, (60, 50, 44))
    rect(s, 9, 11, 4, 1, (150, 100, 90))                      # рот
    rect(s, 4, 16, 2, 5, (224, 200, 172))                     # руки
    rect(s, 16, 16, 2, 5, (224, 200, 172))
    return soft_outline(s)


def letters():
    """Связка писем, перевязанная шпагатом: адресат уехал, письма вернулись на скамью."""
    s = canvas(30, 20)
    rect(s, 2, 5, 26, 13, (220, 212, 188))
    rect(s, 4, 2, 22, 12, (230, 224, 202))
    rect(s, 4, 2, 22, 1, (244, 238, 218))
    pygame.draw.line(s, (120, 92, 60), (14, 1), (16, 16), 1)  # шпагат
    pygame.draw.line(s, (120, 92, 60), (6, 8), (24, 8), 1)
    rect(s, 7, 4, 8, 1, (122, 116, 98))
    rect(s, 7, 9, 12, 1, (122, 116, 98))
    return soft_outline(s)


def conductor_cap():
    """Фуражка проводника на скамье: суконная тулья, светлый околыш, козырёк, латунный знак дороги."""
    s = canvas(32, 22)
    _shadow(s, 3, 18, 26, 3)
    pygame.draw.ellipse(s, (52, 62, 82), (4, 2, 24, 11))      # тулья
    pygame.draw.ellipse(s, (68, 80, 104), (7, 3, 16, 6))
    rect(s, 4, 8, 24, 5, (38, 46, 62))                        # околыш
    rect(s, 4, 12, 24, 2, (138, 122, 88))                     # кант
    pygame.draw.ellipse(s, (20, 24, 32), (7, 13, 20, 6))      # козырёк
    pygame.draw.ellipse(s, (60, 66, 78), (8, 13, 18, 3), 1)
    rect(s, 13, 5, 7, 5, (186, 154, 74))                      # знак
    px(s, 16, 6, (228, 200, 122))
    px(s, 16, 8, (140, 112, 54))
    return soft_outline(s)


def lizard_nest():
    """Гнездо речных ящеров в багажном: тряпьё, солома, три яйца в середке.
    Чемоданы они разодрали — им нужна была подстилка, а не вещи."""
    W, H = 96, 58
    s = canvas(W, H)
    pygame.draw.ellipse(s, (104, 90, 74), (4, 10, W - 8, H - 18))
    pygame.draw.ellipse(s, (124, 108, 88), (10, 16, W - 20, H - 30))
    for x, y, w, h, c in ((8, 22, 18, 12, (168, 150, 128)), (70, 18, 20, 12, (150, 146, 132)),
                          (12, 38, 22, 10, (138, 112, 98)), (62, 40, 24, 10, (172, 160, 138)),
                          (36, 8, 24, 8, (146, 136, 120))):
        pygame.draw.ellipse(s, c, (x, y, w, h))
    for x, y in ((22, 30), (30, 26), (46, 18), (58, 32), (40, 40)):   # лоскуты
        pygame.draw.line(s, (140, 128, 108), (x, y), (x + 8, y + 4), 1)
    for _ in range(46):                                       # солома
        px(s, rnd.randrange(8, W - 8), rnd.randrange(12, H - 10), (158, 140, 98))
    for x, y in ((40, 26), (52, 30), (45, 35)):               # яйца
        pygame.draw.ellipse(s, (198, 194, 168), (x - 4, y - 3, 9, 7))
        pygame.draw.ellipse(s, (170, 164, 136), (x - 4, y - 3, 9, 7), 1)
    return soft_outline(s)


def luggage_torn():
    """Разорванный чемодан: крышка откинута, бельё вывалилось, замок выломан.
    В багажном таких три — и все раскрыты изнутри."""
    W, H = 96, 50
    s = canvas(W, H)
    _shadow(s, 2, 44, 92, 5)
    rect(s, 6, 18, 56, 26, (92, 62, 42))                      # корпус
    rect(s, 6, 18, 56, 4, (118, 82, 54))
    rect(s, 8, 22, 52, 1, (70, 46, 30))
    rect(s, 20, 5, 46, 14, (108, 74, 48))                     # откинутая крышка
    rect(s, 20, 5, 46, 3, (134, 98, 62))
    for x, y, w, h, c in ((12, 20, 12, 8, (188, 172, 146)), (26, 24, 14, 7, (152, 128, 102)),
                          (40, 20, 10, 9, (174, 152, 126))):
        rect(s, x, y, w, h, c)                                # бельё
    for x, y in ((60, 30), (66, 34)):                         # выломанный замок
        rect(s, x, y, 5, 3, (150, 138, 96))
    pygame.draw.line(s, (72, 46, 30), (58, 20), (72, 12), 2)  # ремень
    return soft_outline(s)


def luggage_torn_b():
    """Второй разорванный чемодан: зелёный фибровый, крышка откинута назад и наискось, из щели торчит
    рукав рубахи, на полу рассыпаны бумаги: ящеры выпотрошили и его."""
    W, H = 96, 46
    s = canvas(W, H)
    _shadow(s, 2, 41, 92, 4)
    rect(s, 10, 20, 52, 20, (74, 84, 62))                     # корпус
    rect(s, 10, 20, 52, 3, (98, 108, 82))
    rect(s, 12, 23, 48, 1, (58, 66, 48))
    lid = canvas(48, 16)                                      # крышка откинута назад
    rect(lid, 0, 0, 48, 16, (86, 96, 70))
    rect(lid, 0, 0, 48, 3, (110, 120, 88))
    lid = pygame.transform.rotate(lid, 12)
    s.blit(lid, (16, 2))
    pygame.draw.polygon(s, (196, 186, 160), [(30, 22), (44, 18), (52, 24), (36, 27)])   # рукав
    for x, y in ((14, 26), (22, 28), (18, 33)):               # бумаги
        rect(s, x, y, 7, 5, (222, 216, 198))
        pygame.draw.rect(s, (176, 168, 148), (x, y, 7, 5), 1)
    rect(s, 56, 26, 5, 3, (150, 138, 96))                     # выломанный замок
    pygame.draw.line(s, (52, 60, 44), (54, 20), (66, 14), 2)  # ремень
    return soft_outline(s)


def luggage_torn_c():
    """Третий чемодан лежит на боку: чёрный дерматиновый, шов разодран, из него вывалилась солома и
    тряпьё. Три чемодана в багажном — три разных, а не один спрайт трижды."""
    W, H = 96, 44
    s = canvas(W, H)
    _shadow(s, 2, 39, 92, 4)
    rect(s, 8, 14, 30, 24, (58, 56, 58))                      # корпус на боку
    rect(s, 8, 14, 30, 3, (78, 76, 78))
    rect(s, 10, 18, 26, 1, (44, 42, 44))
    rect(s, 8, 34, 30, 4, (46, 44, 46))
    pygame.draw.arc(s, (76, 72, 68), (18, 8, 10, 10), 3.14, 6.28, 2)   # ручка
    pygame.draw.polygon(s, (34, 32, 34), [(38, 16), (46, 20), (44, 30), (38, 34)])  # разодранный шов
    for x, y in ((46, 24), (52, 28), (58, 22), (46, 32)):     # солома
        pygame.draw.circle(s, (196, 176, 128), (x, y), 3)
        pygame.draw.line(s, (168, 148, 104), (x, y), (x + 4, y - 3), 1)
    rect(s, 52, 31, 12, 6, (150, 144, 130))                   # тряпьё
    rect(s, 62, 26, 9, 5, (176, 168, 150))
    rect(s, 30, 20, 4, 2, (150, 138, 96))                     # болтается язык замка
    return soft_outline(s)


def wet_patch():
    """Влажный угол багажного: тёмное пятно с блеском и потёк вдоль стены. Река подошла под пол."""
    W, H = 96, 46
    s = canvas(W, H)
    pygame.draw.ellipse(s, (52, 48, 44, 220), (4, 6, W - 8, H - 12))
    pygame.draw.ellipse(s, (66, 62, 56, 200), (14, 12, W - 34, H - 26))
    pygame.draw.ellipse(s, (44, 42, 40, 210), (28, 18, 34, 14))
    for x, y in ((30, 20), (52, 24), (44, 14)):               # блики
        pygame.draw.line(s, (96, 104, 100, 190), (x, y), (x + 7, y + 1), 1)
    pygame.draw.ellipse(s, (58, 54, 48, 120), (8, 4, W - 16, H - 10), 2)   # кромка воды
    for x, y in ((26, 12), (48, 10), (62, 16)):               # капли с потолка
        px(s, x, y, (74, 82, 78, 170))
        px(s, x, y + 1, (64, 72, 68, 150))
    return soft_outline(s)


# ------------------------------------------------------------ Узел: то, чем живёт торговая столица
# У оазиса всё считается и всё переписывается: цена воды, рейсы караванов, фургоны культа, кто в розыске.
# В наборах есть доски, но на них нет ни одной надписи, а в Узле надпись — это и есть место: доску цен
# переписывали столько раз, что под последней цифрой видно все прежние. Рисуется в полный размер (48 px =
# клетка), поэтому все функции — в _mark_full.
def _board_frame(W, H, board=(206, 194, 166), posts=34, legs=26):
    """Доска на двух столбах: общая основа для уличных объявлений Узла (как sign_painted, но без текста)."""
    s = canvas(W, H)
    for x in (8, W - 15):
        _shadow(s, x - 5, H - 8, 17, 7)
        rect(s, x, posts, 8, legs, (108, 76, 44))
        rect(s, x, posts, 1, legs, (148, 112, 70))
        rect(s, x + 7, posts, 1, legs, (72, 48, 30))
        for yy in range(posts + 4, H - 6, 6):
            px(s, x + 2, yy, (92, 64, 38))
            px(s, x + 5, yy + 3, (130, 98, 60))
        pygame.draw.circle(s, (54, 52, 50), (x + 4, posts + 5), 1)
    rect(s, 3, 2, W - 6, posts, board)
    dither(s, 6, 5, W - 12, posts - 6, board, (board[0] - 10, board[1] - 10, board[2] - 10), 2)
    rect(s, 3, 2, W - 6, 2, (min(255, board[0] + 22), min(255, board[1] + 22), min(255, board[2] + 20)))
    rect(s, 3, posts, W - 6, 2, (max(0, board[0] - 46), max(0, board[1] - 46), max(0, board[2] - 44)))
    pygame.draw.rect(s, (120, 84, 48), (3, 2, W - 6, posts), 1)
    return s


def board_water():
    """Доска цен на воду: ценовая война Веги и Блэквелла. Каждую неделю цифру замазывают и пишут новую —
    под свежей краской видны все прежние, а рядом приписка мелом: «у культа — даром»."""
    W, H = 96, 62
    s = _board_frame(W, H, board=(198, 190, 168), posts=36, legs=26)
    font = _font
    s.blit(font(8).render("ЦЕНА ВОДЫ", False, (62, 58, 50)), (9, 7))
    pygame.draw.line(s, (150, 44, 34), (8, 18), (W - 9, 18), 1)
    # старые цены: каждая замазана и перечёркнута, последняя — свежая, поверх заплатки
    for i, (val, col) in enumerate((("5", (150, 44, 34)), ("7", (58, 66, 96)), ("9", (72, 62, 48)))):
        x = 11 + i * 21
        rect(s, x - 2, 22, 18, 16, (186, 178, 156) if i % 2 else (200, 192, 170))   # заплатка
        s.blit(font(13).render(val, False, col), (x, 22))
        pygame.draw.line(s, (128, 42, 34), (x - 1, 29), (x + 14, 31), 2)            # перечёркнуто
    rect(s, 73, 20, 20, 20, (212, 204, 182))
    pygame.draw.rect(s, (120, 84, 48), (73, 20, 20, 20), 1)
    s.blit(font(16).render("12", False, (150, 44, 34)), (77, 21))
    s.blit(font(6).render("за ведро", False, (74, 68, 58)), (75, 40))
    s.blit(font(6).render("ВЕГА · ХЛАМТАУН", False, (86, 80, 68)), (9, 43))
    s.blit(font(6).render("у культа — даром", False, (74, 68, 58)), (9, 50))    # мел
    for x, y, h0 in ((16, 30, 10), (58, 24, 9), (88, 22, 12)):
        rect(s, x, y + 14, 2, h0, (146, 92, 58))                                # потёки краски
    return soft_outline(s)


def board_trips():
    """Доска рейсов во дворе Красного каравана: три рейса в месяц, и два перечёркнуты — караваны не вернулись.
    Мелом дописано «НЕ ВЕРНУЛИСЬ», и это не расписание, а список потерь."""
    W, H = 96, 62
    s = _board_frame(W, H, board=(74, 62, 48), posts=36, legs=26)
    font = lambda n: pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), n)
    s.blit(font(9).render("РЕЙСЫ", False, (228, 220, 198)), (9, 5))
    pygame.draw.line(s, (128, 108, 80), (8, 18), (60, 18), 1)
    rows = (("НИДЛС", (206, 200, 180), True),
            ("БАРСТОУ", (206, 200, 180), True),
            ("ВЕГАС", (186, 178, 160), False),
            ("ХЛАМТАУН", (186, 178, 160), False))
    for i, (line, col, back) in enumerate(rows):
        y = 21 + i * 10
        s.blit(font(8).render(line, False, col), (10, y))
        if not back:
            pygame.draw.line(s, (196, 84, 62), (8, y + 6), (62, y + 8), 2)      # перечёркнуто
            s.blit(font(6).render("НЕТ", False, (206, 138, 116)), (68, y + 1))
    pygame.draw.circle(s, (52, 46, 40), (14, 24), 1)                            # гвоздь
    rect(s, 60, 30, 2, 12, (150, 96, 60))                                       # потёк
    return soft_outline(s)


def board_wanted():
    """Розыскные листы у поста стражи: три бумаги на гвоздях, на одной нарисовано лицо.
    Нижний лист снят и приколот криво — того, кто на нём, уже поймали, но доску не переделали."""
    W, H = 96, 62
    s = _board_frame(W, H, board=(96, 72, 46), posts=36, legs=26)
    font = lambda n: pygame.font.Font(os.path.join(ROOT, "assets", "fonts", "DejaVuSans-Bold.ttf"), n)
    s.blit(font(7).render("РАЗЫСКИВАЕТСЯ", False, (214, 206, 184)), (10, 6))
    for i, (x, y, w, h, tilt) in enumerate(((10, 17, 24, 18, 0), (38, 16, 22, 20, 0), (64, 20, 24, 16, 1))):
        rect(s, x, y, w, h, (224, 217, 198))
        pygame.draw.rect(s, (150, 132, 104), (x, y, w, h), 1)
        for k in range(2):                                             # строки «текста»
            rect(s, x + 3, y + 4 + k * 3, w - 8, 1, (176, 168, 148))
        if i == 1:                                                     # лицо на среднем листе
            pygame.draw.circle(s, (150, 132, 108), (x + w // 2, y + 12), 5, 1)
            px(s, x + w // 2 - 2, y + 11, (108, 92, 74))
            px(s, x + w // 2 + 2, y + 11, (108, 92, 74))
        else:
            for k in range(2):
                rect(s, x + 3, y + 10 + k * 3, w - 9, 1, (176, 168, 148))
        pygame.draw.circle(s, (58, 52, 46), (x + w // 2, y + 2), 1)    # гвоздь
    s.blit(font(5).render("ЗА ВОДУ · ЗА КРАЖУ", False, (150, 44, 34)), (10, 40))
    return soft_outline(s)


def post_tally():
    """Столб у заставы Рыцарства: зарубки на фургоны культа. Каждая пятая — косой, чтобы считать десятками;
    ниже — цифра, вырезанная ножом. Разведчица обновляет её каждый вечер."""
    s = canvas(48, 74)
    _shadow(s, 8, 66, 30, 7)
    rect(s, 18, 8, 13, 62, (112, 80, 46))                     # столб
    rect(s, 18, 8, 2, 62, (148, 112, 70))
    rect(s, 29, 8, 2, 62, (78, 54, 32))
    for y in range(12, 62, 5):                                # зарубки: 4 вертикальные + косой
        rect(s, 21, y, 1, 3, (58, 40, 26))
        rect(s, 23, y, 1, 3, (58, 40, 26))
        rect(s, 25, y, 1, 3, (58, 40, 26))
        rect(s, 27, y, 1, 3, (58, 40, 26))
        pygame.draw.line(s, (58, 40, 26), (20, y + 3), (28, y), 1)
    rect(s, 21, 62, 7, 1, (58, 40, 26))
    f = _font(9)
    s.blit(f.render("23", False, (226, 214, 190)), (21, 48))  # цифра поверх зарубок
    rect(s, 20, 47, 9, 12, (96, 68, 40))
    rect(s, 20, 47, 9, 1, (138, 102, 62))
    return soft_outline(s)


def gauge():
    """Мерная рейка артели у кромки оазиса: узкий шест с редкими зарубками и крупными цифрами,
    ниже тёмная полоса — мокрая отметка, до которой вода стояла месяц назад."""
    s = canvas(30, 84)
    pygame.draw.ellipse(s, (86, 72, 52, 150), (4, 74, 22, 9))     # тень на песке
    rect(s, 12, 4, 8, 74, (198, 186, 158))                        # шест
    rect(s, 12, 4, 2, 74, (226, 216, 190))                        # светлая грань
    rect(s, 18, 4, 2, 74, (156, 144, 120))                        # тень
    pygame.draw.rect(s, (104, 84, 56), (12, 4, 8, 74), 1)
    rect(s, 12, 0, 8, 5, (120, 92, 58))                           # железный колпачок
    rect(s, 10, 42, 12, 4, (74, 76, 64))                          # мокрая отметка — выше воды
    rect(s, 10, 46, 12, 2, (96, 99, 84))
    f = _font(7)
    for i, y in enumerate(range(10, 74, 13)):                     # зарубки короткие, цифры крупные
        rect(s, 12, y, 4, 2, (52, 48, 42))
        if i % 2 == 0:
            s.blit(f.render(str(8 - i), False, (52, 48, 42)), (20, y - 3))
    rect(s, 11, 74, 10, 3, (128, 112, 84))                        # след воды у основания
    return soft_outline(s)


def hb_pipe():
    """Труба водной артели: вертикальный отрезок, стыкуется клетка в клетку — от бака к окну выдачи.
    Ржавая, с фланцами на стыках, у основания подтёк."""
    s = canvas(48, 48)
    rect(s, 18, 0, 12, 48, (96, 84, 66))                      # тело трубы
    rect(s, 20, 0, 3, 48, (128, 114, 92))                     # блик
    rect(s, 27, 0, 3, 48, (74, 64, 50))                       # тень
    for y in (0, 21, 43):                                     # фланцы на стыках
        rect(s, 15, y, 18, 5, (74, 78, 74))
        rect(s, 15, y, 18, 1, (104, 108, 102))
        rect(s, 16, y + 4, 16, 1, (54, 58, 56))
    for y in (7, 13, 30, 37):                                 # ржавые пятна
        pygame.draw.line(s, (122, 82, 54), (19, y), (22, y + 3), 1)
    for y in (9, 33):                                         # подтёки
        pygame.draw.line(s, (86, 70, 52), (26, y), (26, y + 6), 1)
    return s


def bowls():
    """Глиняная миска с лепёшкой у ног нищего в очереди культа: в масштабе к герою (~0,4 клетки).
    После «святой воды» не хочется есть — еду оставляют рядом, и она стоит нетронутой."""
    s = canvas(22, 14)
    pygame.draw.ellipse(s, (70, 56, 40, 120), (1, 8, 20, 6))         # тень
    pygame.draw.ellipse(s, (150, 92, 58), (1, 4, 20, 9))             # глина, бок
    pygame.draw.ellipse(s, (184, 118, 74), (2, 3, 18, 6))            # кромка
    pygame.draw.ellipse(s, (226, 196, 140), (4, 3, 14, 5))           # каша
    pygame.draw.ellipse(s, (206, 160, 96), (7, 1, 9, 4))             # лепёшка сверху, целая
    px(s, 9, 2, (238, 210, 160)); px(s, 13, 2, (180, 130, 76))
    return s


def wheel():
    """Колесо в починке: снято с телеги и прислонено к чурбаку, одна спица треснула и подвязана.
    Во дворе каравана чинят то, что доехало."""
    s = canvas(48, 48)
    _shadow(s, 4, 38, 40, 8)
    rect(s, 6, 30, 14, 10, (108, 76, 44))                    # чурбак
    rect(s, 6, 30, 14, 2, (146, 110, 68))
    pygame.draw.circle(s, (96, 66, 38), (28, 26), 17, 4)
    pygame.draw.circle(s, (140, 102, 60), (28, 26), 17, 1)
    pygame.draw.circle(s, (86, 60, 34), (28, 26), 5)
    pygame.draw.circle(s, (60, 54, 46), (28, 26), 2)
    for a in (0.3, 1.1, 1.9, 2.7, 3.5, 4.3, 5.1):
        pygame.draw.line(s, (128, 92, 54), (28 + math.cos(a) * 5, 26 + math.sin(a) * 5),
                         (28 + math.cos(a) * 15, 26 + math.sin(a) * 15), 2)
    pygame.draw.line(s, (58, 46, 34), (30, 39), (34, 44), 3)   # треснувшая спица
    pygame.draw.line(s, (186, 168, 130), (29, 40), (33, 44), 1)  # подвязана ремнём
    return soft_outline(s)


def mark():
    """Метка Шаффла: красно-чёрный знак на стене или на земле. В Узле их видно у базара и у караванного
    двора — Шаффл берёт деньги со всех, и все об этом знают."""
    s = canvas(48, 40)
    for i in range(22):                                        # грубая кисть
        a = i / 22 * 6.28
        pygame.draw.circle(s, (128, 40, 34), (24 + int(math.cos(a) * (7 + 3 * math.sin(a * 3))),
                                              20 + int(math.sin(a) * (6 + 2 * math.cos(a * 2)))), 3)
    pygame.draw.circle(s, (58, 34, 30), (24, 20), 4)
    for x, y in ((12, 34), (36, 33), (24, 37)):                # три капли
        rect(s, x, y, 2, 3, (118, 38, 32))
    for x, y in ((8, 12), (38, 10)):                           # штрихи по краям
        pygame.draw.line(s, (96, 32, 28), (x, y), (x + 5, y + 3), 2)
    return soft_outline(s)


def worn():
    """Утоптанная земля: мягкое пятно с рваным краем и прозрачной кромкой — им и рисуются тропы,
    чтобы пол города не превращался в плиты со ступеньками. 2×2 клетки, кладётся внахлёст."""
    s = canvas(96, 96)
    rnd = random.Random(41)
    for _ in range(26):
        cx, cy = rnd.randint(20, 76), rnd.randint(20, 76)
        r = rnd.randint(14, 30)
        pygame.draw.ellipse(s, (126, 106, 78, 26), (cx - r, cy - r, r * 2, int(r * 1.7)))
    for _ in range(18):
        cx, cy = rnd.randint(30, 66), rnd.randint(30, 66)
        r = rnd.randint(10, 22)
        pygame.draw.ellipse(s, (138, 118, 88, 34), (cx - r, cy - r, r * 2, int(r * 1.6)))
    for _ in range(7):                                        # камешки и соломинки
        x, y = rnd.randint(26, 70), rnd.randint(26, 70)
        px(s, x, y, (108, 92, 68, 90))
        px(s, x + 1, y + 1, (150, 132, 100, 70))
    for _ in range(5):                                        # трещинки
        x, y = rnd.randint(28, 68), rnd.randint(28, 68)
        pygame.draw.line(s, (104, 88, 64, 60), (x, y), (x + 4, y + 2), 1)
    return s


def worn_b():
    """Второе пятно утоптанной земли — другой рисунок, чтобы тропа не повторялась."""
    s = canvas(96, 96)
    rnd = random.Random(77)
    for _ in range(22):
        cx, cy = rnd.randint(18, 78), rnd.randint(18, 78)
        r = rnd.randint(16, 32)
        pygame.draw.ellipse(s, (120, 100, 74, 24), (cx - r, cy - r, r * 2, int(r * 1.8)))
    for _ in range(16):
        cx, cy = rnd.randint(28, 68), rnd.randint(28, 68)
        r = rnd.randint(10, 20)
        pygame.draw.ellipse(s, (134, 114, 84, 32), (cx - r, cy - r, r * 2, int(r * 1.5)))
    for _ in range(6):
        x, y = rnd.randint(24, 72), rnd.randint(24, 72)
        px(s, x, y, (112, 96, 70, 80))
    return s


def _silt_tex(seed, base, tones, size=96):
    """Корка высохшей глины: пятна разных тонов, светлая пыль, ветвящиеся трещины, камешки."""
    s = canvas(size, size)
    s.fill(base)
    rnd = random.Random(seed)
    for _ in range(90):
        x, y = rnd.randint(-2, size), rnd.randint(-2, size)
        pygame.draw.circle(s, rnd.choice(tones), (x, y), rnd.randint(3, 8))
    for _ in range(28):
        x, y = rnd.randint(0, size - 2), rnd.randint(0, size - 2)
        pygame.draw.circle(s, (182, 164, 132), (x, y), rnd.randint(1, 3))
    for i in range(12):                                       # трещины: длинные и ветвящиеся
        x, y = rnd.randint(8, size - 8), rnd.randint(8, size - 8)
        pts = [(x, y)]
        for _ in range(rnd.randint(3, 6)):
            x += rnd.randint(-8, 8)
            y += rnd.randint(-7, 7)
            pts.append((max(0, min(size - 1, x)), max(0, min(size - 1, y))))
        pygame.draw.lines(s, (106, 90, 68), False, pts, 1)
    for _ in range(6):
        x, y = rnd.randint(10, size - 10), rnd.randint(10, size - 10)
        pygame.draw.circle(s, (192, 176, 150), (x, y), 2)
        pygame.draw.circle(s, (146, 132, 112), (x + 1, y + 1), 1)
    return s


def _feather(s, seed):
    """Рваный мягкий край: пятна кладутся внахлёст, и полоса ила не складывается в ступеньки по сетке."""
    w, h = s.get_size()
    rnd = random.Random(seed)
    k = [rnd.uniform(0, 6.3) for _ in range(3)]
    c = (w - 1) / 2
    for y in range(h):
        for x in range(w):
            dx, dy = (x - c) / c, (y - c) / c
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            edge = 0.90 + 0.06 * math.sin(3 * a + k[0]) + 0.04 * math.sin(5 * a + k[1]) + 0.03 * math.sin(9 * a + k[2])
            if r >= edge:
                al = 0
            elif r > edge - 0.12:
                al = int(255 * (edge - r) / 0.12)
            else:
                al = 255
            col = s.get_at((x, y))
            s.set_at((x, y), (col.r, col.g, col.b, min(col.a, al)))
    return s


def silt():
    """Высохшая глина на бывшем дне оазиса: мягкое пятно 80 px с рваным краем. Кладётся на каждую клетку
    полосы со сдвигом к центру клетки (dy +16), пятна перекрываются — полоса сплошная, а край неровный."""
    return _feather(_silt_tex(11, (176, 156, 122), [(184, 164, 128), (168, 149, 116), (190, 170, 134)]), 3)


def silt_b():
    """Второе пятно ила — другой рисунок трещин и другой край, чтобы полоса не повторялась."""
    return _feather(_silt_tex(29, (172, 152, 118), [(180, 160, 124), (164, 145, 112), (186, 166, 130)]), 8)


def _mudwall_strip(h, y0=0):
    """Саманная стенка север—юг сверху: верх — фактура верха низкой стенки набора desert-town (p3, ряд 8),
    повёрнутая вдоль, 16 px; тёмный контур и падающая тень на землю справа — стенка стоит, а не лежит доской."""
    s = canvas(48, h)
    page = pygame.image.load(os.path.join(ROOT, "assets/packs/destown/pages/p3.png")).convert_alpha()
    top = page.subsurface((6 * 48, 8 * 48 + 6, 48, 8)).copy()             # верх стенки: 48×8
    strip = pygame.transform.scale(pygame.transform.rotate(top, 90), (16, 48))
    x0 = 15
    sh = canvas(9, h - y0)
    sh.fill((40, 28, 18, 70))
    s.blit(sh, (x0 + 16, y0 + 4))                                          # тень на землю (к востоку)
    yy = y0
    while yy < h:
        s.blit(strip, (x0, yy), (0, 0, 16, min(48, h - yy)))
        yy += 48
    rect(s, x0 - 1, y0, 1, h - y0, (92, 70, 58))                           # контур
    rect(s, x0 + 16, y0, 1, h - y0, (92, 70, 58))
    rect(s, x0 + 13, y0, 3, h - y0, (214, 170, 108))                       # скат к тени
    return s


def mudwall_v():
    """Саманная стенка двора, север—юг, средний кусок."""
    return _mudwall_strip(48)


def mudwall_v_top():
    """Северный конец: верх начинается там же, где верх горизонтальной стенки (6 px от верха клетки)."""
    s = _mudwall_strip(48, 6)
    rect(s, 14, 5, 18, 1, (92, 70, 58))
    return s


def mudwall_v_end():
    """Южный конец: верх полосы и под ним лицо стенки — тот же саман, что у горизонтальной стенки."""
    s = canvas(48, 48)
    s.blit(_mudwall_strip(14), (0, 0))
    page = pygame.image.load(os.path.join(ROOT, "assets/packs/destown/pages/p3.png")).convert_alpha()
    face = page.subsurface((6 * 48 + 14, 8 * 48 + 14, 18, 30)).copy()
    s.blit(face, (14, 14))
    return s


def hb_van_cult():
    """Белый фургон «Детей Единства»: тот самый, что прошёл мост в Нидлсе без досмотра. Стоит на песке
    за шатром, борт в пыли, сзади — бочки, которые он привёз и которые возницы культа не пьют."""
    s = canvas(240, 96)
    _shadow(s, 8, 78, 224, 12)
    rect(s, 14, 20, 150, 58, (226, 222, 210))                 # кузов
    rect(s, 14, 20, 150, 4, (242, 238, 228))
    rect(s, 14, 74, 150, 4, (188, 184, 172))
    rect(s, 16, 40, 148, 2, (206, 202, 190))
    rect(s, 164, 34, 58, 44, (214, 210, 198))                 # кабина
    rect(s, 166, 36, 30, 18, (96, 108, 116))                  # лобовое
    rect(s, 168, 38, 26, 14, (130, 146, 152))
    rect(s, 200, 38, 20, 16, (96, 108, 116))
    rect(s, 12, 28, 4, 50, (198, 194, 182))
    for x in (30, 62, 94, 126):                               # рёбра кузова
        rect(s, x, 24, 3, 50, (208, 204, 192))
    rect(s, 40, 52, 60, 12, (176, 170, 152))                  # выцветшая наклейка
    s.blit(_font(8).render("ЕДИНСТВО", False, (150, 108, 76)), (46, 54))
    for x in (44, 142, 186):                                  # колёса
        pygame.draw.circle(s, (44, 40, 38), (x, 78), 15)
        pygame.draw.circle(s, (72, 66, 60), (x, 78), 15, 3)
        pygame.draw.circle(s, (96, 90, 82), (x, 78), 5)
    for x, y in ((28, 62), (78, 66), (120, 58), (160, 70), (196, 62), (216, 72)):   # пыль и потёртости
        rect(s, x, y, 10, 3, (188, 184, 168))
    rect(s, 100, 20, 8, 4, (150, 146, 138))                   # вмятина на крыше
    return soft_outline(s)



_mark_full(pew, station_bench, altar, pulpit, names_board, river_map, icon, cradle, cult_robe, bundle,
           blanket, harmonium, carpet_run, sign_hall, board_delayed, board_arrivals, ticket_window, composter, ticket,
           clerk, doll, letters, conductor_cap, lizard_nest, luggage_torn, luggage_torn_b, luggage_torn_c,
           wet_patch)
_mark_full(flag, flag_vt, sign_fuel, outhouse, wallbars, climb_rope, globe, kids_drawings, jail_cell,
           steps, glow_fish, charred_boat, barge, board_train, rail_buffer, board_watch, board_queue, wall_lamp,
           sign_arizona, note)
_mark_full(sign_painted, hb_pipe, sign_nailed, board_debts, ferry_photo, piano_key, beer_taps, sign_swap, kidmask, gasmasks,
           oar_rack)
_mark_full(mudwall_v, mudwall_v_top, mudwall_v_end, board_water, board_trips, board_wanted, post_tally, gauge, bowls, wheel, mark, hb_van_cult, silt, silt_b, worn, worn_b)

# имя -> (рисунок, описание в каталоге)
PROPS = {
    "x_grave": (grave, {"foot": [1, 1], "search": "grave", "title": "могила"}),
    "x_cross": (cross, {"foot": [1, 1]}),
    "x_tombstone": (tombstone, {"foot": [1, 1]}),
    "x_vault_door": (vault_door, {"foot": [4, 2], "sight": True}),
    "x_vault_gear": (vault_gear, {"foot": [2, 1], "sight": True}),
    "x_vault_gear12": (lambda: vault_gear("12"), {"foot": [2, 1], "sight": True}),   # Убежище 24 (Мертвоград)
    "x_manhole": (manhole, {"block": False, "layer": "floor"}),
    "x_ladder": (ladder, {"block": False, "layer": "floor"}),
    "x_pendant": (pendant, {"block": False}),
    "x_part_h": (partition_h, {"foot": [1, 1], "sight": False}),
    "x_part_v": (partition_v, {"foot": [1, 1], "sight": False}),
    "x_part_v_low": (partition_v_low, {"foot": [1, 1], "sight": False}),
    "x_wall_cap": (wall_cap, {"block": False}),
    "x_wall_cap_v": (wall_cap_v, {"foot": [1, 1], "sight": True}),
    "x_ladder_wall": (lambda: ladder(64), {"block": False, "layer": "floor"}),   # во всю стену подвала, до люка
    "x_board": (board, {"foot": [2, 1]}),
    "x_sandbags": (sandbags, {"foot": [2, 1]}),
    "x_cliff": (cliff, {"foot": [2, 1], "sight": True}),
    "x_pipe": (pipe, {"foot": [1, 1]}),
    "x_puddle": (puddle, {"block": False, "layer": "floor"}),
    "x_vault_sign": (vault_sign, {"foot": [1, 1]}),
    "x_mesa_vault": (mesa_vault, {"foot": [14, 3], "sight": True}),
    "x_barrel_boom": (barrel_boom, {"foot": [1, 1], "explosive": True}),
    "x_thermometer": (thermometer, {"foot": [2, 1], "sight": True}),
    # новые — только в конец: рисунки берут случайность из общего генератора, порядок не менять
    "x_rocket": (rocket, {"foot": [2, 1], "sight": True}),
    # Убежища 30 и 4: дверь снаружи (в скале), шестерня изнутри, табличка
    **{f"x_vault_door{n}": (lambda n=n: vault_door_cliff(n), {"foot": [4, 2], "sight": True}) for n in ("15", "4", "22")},
    "x_vault_door0": (lambda: vault_door("0"), {"foot": [4, 2], "sight": True}),
    **{f"x_vault_gear{n}": (lambda n=n: vault_gear(n), {"foot": [2, 1], "sight": True}) for n in ("15", "4", "22", "0")},
    **{f"x_vault_sign{n}": (lambda n=n: vault_sign(n), {"foot": [1, 1]}) for n in ("15", "4", "22", "0")},
    # особые встречи в пустоши (src/encounters.py)
    "x_police_box": (police_box, {"foot": [1, 1], "sight": True, "search": "junk", "title": "телефонная будка"}),
    "x_saucer": (saucer, {"foot": [4, 1], "sight": True, "scale": 1.5}),
    "x_whale": (whale, {"foot": [5, 1], "sight": True, "scale": 1.7}),
    "x_petunia": (petunia, {"foot": [1, 1], "search": "junk", "title": "горшок с цветами"}),
    "x_planks": (planks, {"block": False, "layer": "floor"}),
    # Убежище 17 (жребий): дверь в скале, шестерня изнутри, табличка
    "x_vault_door11": (lambda: vault_door_cliff("11"), {"foot": [4, 2], "sight": True}),
    "x_vault_gear11": (lambda: vault_gear("11"), {"foot": [2, 1], "sight": True}),
    "x_vault_sign11": (lambda: vault_sign("11"), {"foot": [1, 1]}),
    # Пятнадцатая, шаг 4 (docs/furnish/fifteen.md §2.2): своих картинок осталось восемь — того,
    # чего в бандле SCKR нет. Остальные 17 предметов берутся из наборов (REPLACED выше).
    "x_jail_cell": (jail_cell, {"foot": [2, 1], "sight": True, "title": "камера"}),   # участок шерифа
    "x_flag": (flag, {"foot": [1, 1]}),                                    # флаг ратуши
    "x_flag_vt": (flag_vt, {"foot": [1, 1]}),                               # флаг Safe-Tec
    "x_sign_fuel": (sign_fuel, {"foot": [2, 1]}),                           # «НЕТ БЕНЗИНА»
    "x_outhouse": (outhouse, {"foot": [1, 1], "sight": True, "search": "junk", "title": "сортир"}),
    "x_wallbars": (wallbars, {"foot": [1, 1]}),                             # шведская стенка
    "x_climb_rope": (climb_rope, {"foot": [1, 1], "block": False}),          # канат в спортзале
    "x_globe": (globe, {"foot": [1, 1]}),                                   # глобус у стола учителя
    "x_kids_drawings": (kids_drawings, {"foot": [1, 1]}),                   # детский рисунок на стене
    # Нидлс (tools/build_needles.py): вывески города, ступени, светящаяся рыба, баржа, обгоревшая лодка
    "nd_sign_ferry": (lambda: sign_painted(3, [("ПОСЛЕДНИЙ ПАРОМ", 17), ("салун · эль и переправа", 9)]),
                      {"foot": [3, 1], "title": "вывеска салуна"}),
    "nd_sign_shop": (lambda: sign_painted(3, [("ВСЁ ДЛЯ РЕКИ", 17), ("сети · верёвки · смола", 9)],
                                          board=(198, 186, 158)),
                     {"foot": [3, 1], "title": "вывеска лавки"}),
    "nd_sign_watch": (lambda: sign_painted(2, [("РЕЧНАЯ", 12), ("СТРАЖА", 12)], board=(186, 194, 186)),
                      {"foot": [2, 1], "title": "вывеска стражи"}),
    "nd_sign_church": (lambda: sign_painted(2, [("ЦЕРКОВЬ", 12), ("река — это граница", 8)],
                                           board=(232, 226, 206)),
                       {"foot": [2, 1], "title": "вывеска церкви"}),
    "nd_sign_station": (lambda: sign_painted(4, [("САНТА-ФЕ", 18), ("станция · 2077", 9)], board=(196, 200, 208)),
                        {"foot": [4, 1], "title": "вывеска вокзала"}),
    "nd_board_train": (board_train, {"foot": [2, 1], "title": "расписание поездов"}),
    "nd_board_prices": (lambda: sign_nailed(2, "ПАРОМ 5 · МОСТ 50", 9),
                        {"foot": [2, 1], "title": "дощечка с ценой"}),
    "nd_sign_nofish": (lambda: sign_nailed(1, "НЕ БЕРЁМ", 8), {"foot": [1, 1], "title": "дощечка"}),
    "nd_steps": (steps, {"foot": [2, 1], "block": False, "layer": "floor"}),
    "nd_glow_fish": (glow_fish, {"foot": [1, 1], "block": False, "layer": "floor",
                                 "light": {"r": 70, "color": [150, 240, 160], "at": [0.5, 0.35], "flicker": 0.06}}),
    "nd_charred_boat": (charred_boat, {"foot": [2, 1], "block": False, "layer": "floor"}),
    "nd_barge": (barge, {"foot": [5, 2], "sight": True, "block": False, "layer": "floor"}),
    "nd_buffer": (rail_buffer, {"foot": [1, 1], "title": "тупиковый упор"}),
    "nd_board_watch": (board_watch, {"foot": [2, 1], "title": "доска досмотра"}),
    "nd_board_queue": (board_queue, {"foot": [2, 1], "title": "список очереди на паром"}),
    # фонарь на наружной стене: висит на кронштейне над дверью (карта ставит его флагом "facade")
    "nd_wall_lamp": (wall_lamp, {"foot": [1, 1], "block": False, "title": "фонарь на стене",
                                 "light": {"r": 130, "color": [255, 186, 108], "at": [0.66, 0.62], "flicker": 0.16}}),
    # мост Эрли: пулемёт в гнезде, генератор у прожектора, венок на мостках, щит «АРИЗОНА», лист на будке
    "nd_mg": (mg, {"foot": [2, 1], "title": "пулемёт"}),
    "nd_generator": (generator, {"foot": [1, 1], "title": "генератор"}),
    "nd_wreath": (wreath, {"foot": [1, 1], "block": False, "layer": "floor", "title": "венок"}),
    "nd_sign_arizona": (sign_arizona, {"foot": [2, 1], "title": "щит «АРИЗОНА»"}),
    "nd_note": (note, {"foot": [1, 1], "block": False, "title": "лист на стене"}),
    "nd_rope_rail": (rope_rail, {"foot": [2, 1], "title": "перила мостков"}),
    # шлагбаум поста: опущенный — гермодверь карты (флаг bridge_paid), поднятый — её вид после оплаты
    "nd_boom": (boom, {"foot": [1, 4], "title": "шлагбаум"}),
    "nd_boom_up": (boom_up, {"foot": [1, 4], "block": False, "title": "поднятый шлагбаум"}),
    "nd_autopanel": (autopanel, {"foot": [1, 1], "block": False, "layer": "floor", "title": "сорванная дверь"}),
    # салун и лавка изнутри: доска долгов, фото парома, клавиша, краны, детский противогаз, противогазы на доске
    "nd_board_debts": (board_debts, {"foot": [2, 1], "block": False, "title": "доска долгов"}),
    "nd_ferry_photo": (ferry_photo, {"foot": [2, 1], "block": False, "title": "фото парома"}),
    "nd_piano_key": (piano_key, {"foot": [1, 1], "block": False, "layer": "floor", "title": "сломанная клавиша"}),
    "nd_beer_taps": (beer_taps, {"block": False, "title": "краны"}),
    "nd_sign_swap": (sign_swap, {"foot": [1, 1], "block": False, "title": "табличка «рыбу не меняем»"}),
    "nd_quilt": (quilt, {"foot": [2, 1], "block": False, "layer": "obj", "title": "лоскутное одеяло"}),
    "nd_kidmask": (kidmask, {"block": False, "title": "детский противогаз"}),
    "nd_gasmasks": (gasmasks, {"foot": [2, 1], "block": False, "title": "противогазы на доске"}),
    "nd_oar_rack": (oar_rack, {"foot": [1, 1], "title": "вёсла в стойке"}),
    # церковь: скамья к алтарю, алтарь, кафедра, доски, икона, колыбель, вещи Ноа, фисгармония
    "nd_pew": (pew, {"foot": [2, 1], "title": "скамья"}),
    "nd_bench_n": (station_bench, {"foot": [2, 1], "title": "скамья ожидания"}),
    "nd_altar": (altar, {"foot": [2, 1], "title": "алтарь"}),
    "nd_pulpit": (pulpit, {"foot": [1, 1], "title": "кафедра"}),
    "nd_names_board": (names_board, {"foot": [2, 1], "block": False, "title": "доска с именами"}),
    "nd_river_map": (river_map, {"foot": [2, 1], "block": False, "title": "карта реки"}),
    "nd_icon": (icon, {"foot": [1, 1], "block": False, "title": "икона"}),
    "nd_cradle": (cradle, {"foot": [1, 1], "title": "пустая колыбель"}),
    "nd_robe_cult": (cult_robe, {"foot": [2, 1], "block": False, "layer": "floor", "title": "роба культа"}),
    "nd_bundle": (bundle, {"foot": [1, 1], "block": False, "title": "котомка"}),
    "nd_blanket": (blanket, {"foot": [1, 1], "block": False, "layer": "floor", "title": "одеяло"}),
    "nd_harmonium": (harmonium, {"foot": [2, 1], "title": "фисгармония"}),
    # вокзал: русские вывески, табло, окошко кассы, компостер, билет, вещи, гнездо ящеров
    "nd_sign_hall": (sign_hall, {"foot": [2, 1], "block": False, "title": "вывеска «СТАНЦИЯ»"}),
    "nd_board_delayed": (board_delayed, {"foot": [2, 1], "block": False, "title": "табло «ЗАДЕРЖАН»"}),
    "nd_board_arrivals": (board_arrivals, {"foot": [2, 1], "block": False, "title": "табло прибытия"}),
    "nd_ticket_window": (ticket_window, {"foot": [2, 1], "block": False, "title": "окошко кассы"}),
    "nd_composter": (composter, {"foot": [1, 1], "block": False, "title": "компостер"}),
    "nd_ticket": (ticket, {"foot": [1, 1], "block": False, "title": "билет 24.10.2077"}),
    "nd_clerk": (clerk, {"foot": [1, 1], "title": "кассир"}),
    "nd_doll": (doll, {"foot": [1, 1], "block": False, "title": "кукла"}),
    "nd_letters": (letters, {"foot": [1, 1], "block": False, "title": "связка писем"}),
    "nd_cap": (conductor_cap, {"foot": [1, 1], "block": False, "title": "фуражка проводника"}),
    "nd_nest": (lizard_nest, {"foot": [2, 1], "block": False, "layer": "floor", "title": "гнездо ящеров"}),
    "nd_luggage_torn": (luggage_torn, {"foot": [2, 1], "title": "разорванный чемодан"}),
    "nd_luggage_torn_b": (luggage_torn_b, {"foot": [2, 1], "title": "разорванный чемодан"}),
    "nd_luggage_torn_c": (luggage_torn_c, {"foot": [2, 1], "title": "разорванный чемодан"}),
    # ковровая дорожка в неф — одна полоса на 11 клеток (стыки кусков 2×2 были видны)
    "nd_carpet_run": (carpet_run, {"foot": [2, 11], "block": False, "layer": "floor",
                                    "title": "ковровая дорожка"}),
    "nd_wet": (wet_patch, {"foot": [2, 1], "block": False, "layer": "floor", "title": "влажный угол"}),
    # штабель труб лёжа (30.10): стоячие x_pipe в ряд читались как столбы, ни к чему не подключённые
    "x_pipe_stack": (pipe_stack, {"foot": [2, 1], "title": "штабель труб"}),
    # Узел (акт II): вода — валюта, и всё, что с ней связано, здесь написано на досках. В наборах таких
    # надписей нет: доска цен переписана поверх прежних, рейсы перечёркнуты, на столбе — зарубки.
    "hb_board_water": (board_water, {"foot": [2, 1], "title": "доска цен на воду"}),
    "hb_board_trips": (board_trips, {"foot": [2, 1], "title": "доска рейсов"}),
    "hb_board_wanted": (board_wanted, {"foot": [2, 1], "title": "розыскные листы"}),
    "hb_post_tally": (post_tally, {"foot": [1, 1], "title": "столб с зарубками"}),
    "hb_gauge": (gauge, {"foot": [1, 1], "title": "мерная рейка артели"}),
    "hb_pipe": (hb_pipe, {"foot": [1, 1], "block": False, "layer": "floor", "title": "труба артели"}),
    "hb_bowls": (bowls, {"foot": [1, 1], "block": False, "title": "миски с нетронутой едой"}),
    "hb_wheel": (wheel, {"foot": [1, 1], "title": "колесо в починке"}),
    "hb_mark": (mark, {"foot": [1, 1], "block": False, "layer": "floor", "title": "метка Шаффла"}),
    "hb_van_cult": (hb_van_cult, {"foot": [5, 1], "sight": True, "title": "белый фургон культа"}),
    "hb_mudwall_v": (mudwall_v, {"foot": [1, 1], "title": "саманная стенка двора"}),
    "hb_mudwall_v_top": (mudwall_v_top, {"foot": [1, 1], "title": "саманная стенка двора"}),
    "hb_mudwall_v_end": (mudwall_v_end, {"foot": [1, 1], "title": "саманная стенка двора"}),
    "hb_silt": (silt, {"foot": [1, 1], "block": False, "layer": "floor", "title": "полоса ила"}),
    "hb_silt_b": (silt_b, {"foot": [1, 1], "block": False, "layer": "floor", "title": "полоса ила"}),
    "hb_worn": (worn, {"foot": [1, 1], "block": False, "layer": "floor", "title": "утоптанная земля"}),
    "hb_worn_b": (worn_b, {"foot": [1, 1], "block": False, "layer": "floor", "title": "утоптанная земля"}),
    # Вывески — по одной на здание, чтобы дверь читалась без стрелки (docs/furnish/logic.md).
    # sign_painted рисует 48 px на клетку, а лямбда не помечена full_size — картинка выходит вдвое крупнее,
    # поэтому scale 0.5, как у вывесок Нидлса (nd_sign_ferry).
    "hb_sign_water": (lambda: sign_painted(3, [("ВОДА", 17), ("артель Долорес Веги", 8)],
                                           board=(198, 206, 214)),
                      {"foot": [3, 1], "scale": 0.5, "title": "вывеска «ВОДА»"}),
    "hb_sign_falcon": (lambda: sign_painted(3, [("МАЛЬТИЙСКИЙ", 13), ("СОКОЛ · бар", 9)],
                                            board=(188, 168, 132)),
                       {"foot": [3, 1], "scale": 0.5, "title": "вывеска «Каирский сокол»"}),
    "hb_sign_guard": (lambda: sign_painted(2, [("СТРАЖА", 13), ("ХАБ", 9)], board=(186, 194, 186)),
                      {"foot": [2, 1], "scale": 0.5, "title": "вывеска «СТРАЖА»"}),
    "hb_sign_warehouse": (lambda: sign_painted(3, [("КРАСНЫЙ", 13), ("КАРАВАН · склад", 8)],
                                               board=(196, 188, 168)),
                          {"foot": [3, 1], "scale": 0.5, "title": "вывеска склада"}),
    "hb_sign_cult": (lambda: sign_painted(2, [("ЕДИНСТВО", 11), ("вода — даром", 8)],
                                          board=(230, 228, 220), ink=(88, 108, 132)),
                     {"foot": [2, 1], "scale": 0.5, "title": "вывеска культа"}),
    "hb_sign_hub": (lambda: sign_painted(3, [("ХАБ", 20), ("вода · караваны · торг", 8)],
                                         board=(206, 190, 160)),
                    {"foot": [3, 1], "scale": 0.5, "title": "въездной щит «ХАБ»"}),
}


# объекты набора «War ruins»: имя -> (картинка, масштаб, пятно [ширина, глубина], доп. поля)
B, V, S = 1.5, 1.25, 1.2   # масштаб: постройки, машины, мелочь (герой в игре — 74 px)
RUINS = {
    # лачуги, хижины, палатки
    "r_shack": ("r21_034", B, [4, 2], {"sight": True}), "r_shack_ruin": ("r21_035", B, [5, 2], {"sight": True}),
    "r_shack_tin": ("r21_037", B, [5, 2], {"sight": True}), "r_house_wood": ("r22_018", B, [3, 2], {"sight": True}),
    "r_shed_tin": ("r22_024", B, [3, 2], {"sight": True}), "r_shed_tin_b": ("r22_025", B, [3, 2], {"sight": True}),
    "r_cabin": ("r22_041", B, [2, 2], {"sight": True}), "r_cabin_b": ("r22_055", B, [2, 2], {"sight": True}),
    "r_cabin_c": ("r27_023", B, [2, 2], {"sight": True}), "r_cabin_d": ("r27_024", B, [3, 2], {"sight": True}),
    "r_shack_e": ("r27_029", B, [2, 2], {"sight": True}), "r_shack_blue": ("r27_008", B, [2, 1], {"sight": True}),
    "r_shack_f": ("r27_007", B, [3, 2], {"sight": True}), "r_shack_g": ("r27_021", B, [3, 1], {"sight": True}),
    "r_shanty": ("r27_030", B, [3, 2], {"sight": True}), "r_shanty_big": ("r27_026", B, [5, 3], {"sight": True}),
    "r_hut": ("r22_069", B, [3, 2], {"sight": True}),
    "r_tent_big": ("r21_038", S, [4, 1], {"sight": True}), "r_tent_yellow": ("r22_034", S, [2, 1], {}),
    "r_tent_beige": ("r22_053", S, [2, 1], {}), "r_tent_purple": ("r22_054", S, [2, 1], {}),
    "r_tent_green": ("r22_067", S, [2, 1], {"sight": True}), "r_tent_orange": ("r22_068", S, [2, 1], {"sight": True}),
    "r_tent_low": ("r22_070", S, [2, 1], {}), "r_awning": ("r22_073", S, [2, 1], {"block": False, "layer": "floor"}),
    # большие постройки
    "r_bunker": ("r26_000", B, [5, 2], {"sight": True}), "r_bunker_small": ("r26_012", B, [3, 2], {"sight": True}),
    "r_hangar": ("r26_001", B, [6, 2], {"sight": True}), "r_barn": ("r26_015", B, [4, 2], {"sight": True}),
    "r_water_tower": ("r26_006", B, [1, 1], {}), "r_water_tower_b": ("r26_007", B, [1, 1], {}),
    "r_water_tower_tall": ("r26_016", B, [2, 1], {"sight": True}), "r_derrick": ("r27_002", B, [2, 1], {"sight": True}),
    "r_silo": ("r27_018", B, [2, 2], {"sight": True}),
    # деревья и сухая трава (трава — проходимая)
    **{f"r_dtree_{c}": (img, 1.3, [1, 1], {}) for c, img in zip("abcdefg", ("r21_011", "r21_012", "r21_013", "r21_014",
                                                                           "r21_016", "r21_020", "r21_022"))},
    "r_dry_grass": ("r21_004", S, [1, 1], {"block": False}), "r_dry_grass_b": ("r21_005", S, [1, 1], {"block": False}),
    "r_dry_bush": ("r21_006", S, [1, 1], {"block": False}),
    # хлам и мелочь
    "r_junk_mound": ("r21_044", S, [4, 2], {"sight": True, "search": "junk", "title": "гора хлама"}),
    "r_dumpster": ("r21_045", S, [2, 1], {"search": "junk", "title": "мусорный бак"}),
    "r_dumpster_b": ("r21_050", S, [2, 1], {"search": "junk", "title": "мусорный бак"}),
    "r_trash_can": ("r21_046", 0.7, [1, 1], {"search": "junk", "title": "урна"}),   # при S урна была с человека
    "r_billboard": ("r21_040", S, [1, 1], {}), "r_pole_broken": ("r21_041", S, [1, 1], {}),
    "r_pole_wire": ("r21_049", S, [1, 1], {}),
    "r_trash": ("r21_024", S, [2, 1], {"block": False, "layer": "floor"}),
    "r_bones": ("r21_027", S, [2, 1], {"block": False, "layer": "floor"}),
    "r_rocks": ("r21_026", S, [2, 1], {}), "r_planks": ("r21_031", S, [2, 1], {}), "r_planks_b": ("r21_033", S, [2, 1], {}),
    "r_barrels": ("r22_032", S, [1, 1], {"search": "junk", "title": "бочка"}),
    "r_bin": ("r22_042", S, [1, 1], {}), "r_bin_b": ("r22_043", S, [1, 1], {}),
    "r_logs": ("r22_051", S, [1, 1], {}), "r_logs_b": ("r22_065", S, [1, 1], {}),
    # свет (ночные карты, src/lighting.py): фонари, бочки с огнём, горящие обломки
    "r_streetlamp": ("r12_033", B, [1, 1], {"light": {"r": 210, "color": [255, 165, 85], "at": [0.82, 0.1]}}),
    "r_streetlamp_b": ("r12_035", B, [1, 1], {"light": {"r": 210, "color": [255, 165, 85], "at": [0.18, 0.1]}}),
    "x_fire_barrel": ("r12_052", B, [1, 1], {"title": "бочка с огнём",
                      "light": {"r": 170, "color": [255, 140, 60], "at": [0.5, 0.12], "flicker": 1, "flame": True}}),
    "r_burning_rubble": ("r12_022", B, [2, 1], {"light": {"r": 190, "color": [255, 120, 50], "at": [0.5, 0.45],
                                                         "flicker": 1, "flame": True}}),
    "r_sandbags": ("r24_048", S, [1, 1], {}), "r_sandbags_b": ("r24_049", S, [1, 1], {}),
    "r_sandbag_row": ("r24_057", S, [2, 1], {}), "r_sandbag_row_b": ("r24_060", S, [2, 1], {}),
    # машины
    "r_car_wreck": ("r21_051", V, [4, 1], {"search": "junk", "title": "остов машины"}),
    "r_car_a": ("r22_037", V, [2, 1], {}), "r_car_b": ("r22_038", V, [2, 1], {}),
    "r_car_c": ("r22_039", V, [2, 1], {}), "r_pickup": ("r22_040", V, [2, 1], {}),
    "r_car_red": ("r24_043", V, [2, 1], {}), "r_taxi": ("r24_034", V, [2, 1], {}),
    "r_car_d": ("r24_035", V, [2, 1], {}), "r_car_e": ("r24_050", V, [2, 1], {}),
    "r_moto": ("r21_052", S, [2, 1], {}), "r_moto_b": ("r24_030", S, [2, 1], {}),
    "r_rv": ("r24_018", V, [5, 1], {"sight": True, "search": "cloth", "title": "трейлер"}),
    "r_rv_b": ("r24_025", V, [5, 1], {"sight": True}), "r_rv_c": ("r24_026", V, [5, 1], {"sight": True}),
    "r_camper": ("r24_003", V, [4, 1], {"sight": True}),
    "r_army_truck": ("r24_005", V, [5, 1], {"sight": True, "search": "military", "title": "армейский грузовик"}),
    "r_tanker": ("r24_006", V, [5, 1], {"sight": True}), "r_van": ("r24_012", V, [5, 1], {"sight": True}),
}


# Набор «west» (Wild West, SCKR) — мебель и улица для ручной расстановки городов (docs/furnish/logic.md).
# Имена w_*; след — по ширине спрайта (48 px — клетка); настенное — block False (вешается на стену).
W = "pk:west/west_"
WEST = {
    # дом и контора
    "w_desk": (W + "2_000", {"foot": [2, 1], "title": "письменный стол"}),
    "w_chair": (W + "2_001", {"block": False}),
    "w_chair_b": (W + "2_002", {"block": False}),
    "w_sofa": (W + "2_003", {"foot": [2, 1]}),
    "w_rocker": (W + "2_004", {}),
    "w_bed": (W + "2_005", {"foot": [2, 1], "title": "кровать"}),
    "w_wardrobe": (W + "2_006", {"search": "cloth", "title": "платяной шкаф"}),
    "w_dresser": (W + "2_007", {"foot": [2, 1], "search": "drawer", "title": "комод"}),
    "w_nightstand": (W + "2_008", {}),
    "w_fireplace": (W + "2_010", {"foot": [2, 1], "light": {"r": 140, "color": [255, 150, 70], "at": [0.5, 0.75], "flicker": 0.4}}),
    "w_wall_clock": (W + "2_011", {"block": False}),
    "w_armchair": (W + "2_013", {}),
    "w_bench": (W + "2_015", {"foot": [2, 1]}),
    "w_stove": (W + "2_018", {"title": "печка"}),
    "w_grand_clock": (W + "2_019", {}),
    "w_poker": (W + "8_043", {"foot": [3, 1]}),                             # стол на ножках (2_021 — столешница на полу)
    "w_bathtub": (W + "2_023", {"foot": [2, 1]}),
    "w_curtains": (W + "2_026", {"foot": [2, 1], "block": False}),
    "w_window": (W + "2_027", {"foot": [2, 1], "block": False}),
    "w_mirror": (W + "2_028", {"block": False}),
    "w_painting": (W + "2_030", {"foot": [2, 1], "block": False}),
    "w_plant": (W + "2_031", {}),
    "w_plant_b": (W + "2_042", {}),
    "w_hay": (W + "2_045", {}),
    "w_lamp": (W + "2_050", {"block": False, "light": {"r": 90, "color": [255, 190, 110], "at": [0.5, 0.3], "flicker": 0.3}}),
    "w_rug_red": (W + "2_060", {"foot": [2, 2], "block": False, "layer": "floor"}),
    "w_rug_green": (W + "2_061", {"foot": [2, 2], "block": False, "layer": "floor"}),
    "w_rug_quilt": (W + "2_062", {"foot": [2, 2], "block": False, "layer": "floor"}),
    "w_shelf": (W + "2_106", {"foot": [2, 1], "search": "shelf", "title": "полки"}),
    "w_wine_rack": (W + "2_107", {"foot": [2, 1]}),
    "w_bar_stools": (W + "2_108", {"foot": [3, 1], "title": "стойка"}),
    "w_sideboard": (W + "2_109", {"foot": [2, 1], "search": "drawer", "title": "буфет"}),
    "w_liquor": (W + "2_110", {"foot": [2, 1], "search": "shelf", "title": "шкаф с бутылками"}),
    "w_bookcase": (W + "2_116", {"foot": [2, 1], "search": "shelf", "title": "книжный шкаф"}),
    "w_bookcase_b": (W + "2_117", {"foot": [2, 1], "search": "shelf", "title": "книжный шкаф"}),
    "w_newspaper": (W + "2_111", {"block": False, "layer": "floor"}),
    "w_mailbox": (W + "2_114", {}),
    # салун
    "w_backbar": (W + "8_019", {"foot": [4, 1], "title": "полки с бутылками"}),
    "w_bar": (W + "8_046", {"foot": [4, 1], "title": "стойка"}),
    "w_bar_b": (W + "8_049", {"foot": [4, 1], "title": "стойка"}),
    "w_jukebox": (W + "8_054", {"title": "музыкальный автомат"}),
    "w_wanted": (W + "8_040", {"block": False}),
    "w_saloon_sign": (W + "8_015", {"foot": [2, 1], "block": False}),
    "w_table_set": (W + "8_025", {"foot": [2, 1]}),
    "w_round_table": (W + "8_037", {"foot": [2, 1]}),
    "w_poker_big": (W + "8_043", {"foot": [3, 1]}),
    "w_pool": (W + "8_048", {"foot": [2, 1]}),
    "w_stool_red": (W + "8_073", {"block": False, "scale": 1.25}),
    "w_stool_grey": (W + "8_075", {"block": False, "scale": 1.25}),
    "w_portrait": (W + "8_018", {"foot": [2, 1], "block": False}),
    "w_wine_tall": (W + "8_058", {}),
    "w_oil_lamp": (W + "8_072", {"block": False, "light": {"r": 90, "color": [255, 190, 110], "at": [0.5, 0.35], "flicker": 0.3}}),
    "w_candelabra": (W + "8_055", {"light": {"r": 110, "color": [255, 180, 90], "at": [0.5, 0.15], "flicker": 0.5}}),
    "w_stairs": (W + "8_068", {"foot": [2, 1]}),
    # улица и двор
    "w_jail": (W + "7_020", {"foot": [2, 2], "title": "камера"}),
    "w_well": (W + "7_024", {"title": "колодец"}),
    "w_pump": (W + "7_025", {"title": "колонка"}),
    "w_hitch": (W + "7_017", {"foot": [2, 1]}),
    "w_hitch_b": (W + "7_018", {"foot": [2, 1]}),
    "w_wagon": (W + "7_040", {"foot": [3, 1], "search": "junk", "title": "фургон"}),
    "w_forge": (W + "7_043", {"light": {"r": 120, "color": [255, 130, 60], "at": [0.5, 0.6], "flicker": 0.6}}),
    "w_outhouse": (W + "7_019", {"title": "сортир"}),
    "w_fence": (W + "7_046", {"foot": [2, 1]}),
    "w_fence_b": (W + "7_054", {"foot": [2, 1]}),
    "w_fence_stakes": (W + "7_055", {"foot": [2, 1]}),
    "w_fence_post": (W + "7_047", {}),
    "w_street_lamp": (W + "7_053", {"light": {"r": 170, "color": [255, 175, 95], "at": [0.6, 0.15]}}),
    "w_crates": (W + "7_030", {"search": "crate", "title": "ящики"}),
    "w_barrels": (W + "7_014", {"foot": [2, 1]}),
    # участок шерифа, кухня, кладовая
    "w_gun_rack": (W + "5_014", {"foot": [2, 1], "title": "оружейная стойка"}),
    "w_desk_b": (W + "5_017", {"foot": [2, 1]}),
    "w_desk_c": (W + "5_018", {"foot": [2, 1], "search": "drawer", "title": "стол"}),
    "w_cabinet": (W + "5_000", {"foot": [2, 1], "search": "drawer", "title": "шкаф"}),
    "w_glass_cabinet": (W + "5_003", {"foot": [2, 1], "search": "shelf", "title": "шкаф со стеклом"}),
    "w_cupboard": (W + "5_004", {"foot": [2, 1], "search": "drawer", "title": "кухонный шкаф"}),
    "w_locker": (W + "5_007", {"search": "locker", "title": "шкафчик"}),
    "w_cookstove": (W + "5_026", {"foot": [2, 1], "title": "плита"}),
    "w_oil_drum": (W + "5_012", {}),
    "w_lantern": (W + "5_046", {"block": False, "light": {"r": 90, "color": [255, 190, 110], "at": [0.5, 0.4], "flicker": 0.3}}),
    "w_sacks": (W + "5_043", {}),
    "w_table_long": (W + "5_006", {"foot": [2, 1], "title": "стол"}),        # прямой стол — для рядов
    "w_table_plain": (W + "5_001", {"foot": [2, 1], "title": "стол"}),
    "w_chair_r": (W + "8_024", {"block": False}),                           # стул в профиль: сидят лицом вправо
    "w_chair_l": (W + "8_024", {"block": False, "flip": True}),             # зеркало w_chair_r: 8_050 тоже смотрел вправо
    "w_crate_sacks": (W + "5_041", {"foot": [2, 1], "search": "crate", "title": "ящик"}),
    "w_junk_pile": (W + "5_036", {"foot": [2, 1], "search": "junk", "title": "куча хлама"}),
}
# стеллажи старого каталога с картинкой в две клетки и следом в одну — двойники со следом [2, 1]:
# ставить вплотную рядами, не проходить сквозь край картинки (docs/furnish/logic.md)
WEST.update({
    # настольные лампы — мельче напольных: на столе лампа не может быть размером со стул
    "w_table_lamp": (W + "8_072", {"block": False, "scale": 0.6, "light": {"r": 80, "color": [255, 190, 110], "at": [0.5, 0.35], "flicker": 0.3}}),
    "w_table_lantern": (W + "5_046", {"block": False, "scale": 0.6, "light": {"r": 80, "color": [255, 190, 110], "at": [0.5, 0.4], "flicker": 0.3}}),
    "table_lantern": ("p2_088", {"block": False, "scale": 0.45, "light": {"r": 80, "color": [255, 180, 90], "at": [0.5, 0.4], "flicker": 0.4}}),
    "rack_goods": ("p2_006", {"scale": 0.75, "sight": True, "search": "shelf", "title": "стеллаж", "foot": [2, 1]}),   # shelf_goods со следом по ширине картинки
    "rack_stuff": ("p2_051", {"scale": 0.75, "sight": True, "search": "shelf", "title": "стеллаж с барахлом", "foot": [2, 1]}),   # shelf_stuff_3 со следом по ширине картинки
    "rack_tools": ("p2_052", {"scale": 0.75, "sight": True, "search": "shelf", "title": "стеллаж с барахлом", "foot": [2, 1]}),   # shelf_stuff_4 со следом по ширине картинки
    "rack_parts": ("p2_053", {"scale": 0.75, "sight": True, "search": "shelf", "title": "стеллаж с барахлом", "foot": [2, 1]}),   # shelf_stuff_5 со следом по ширине картинки
    "rack_metal": ("p2_021", {"scale": 0.75, "search": "shelf", "title": "железный стеллаж", "foot": [2, 1]}),   # metal_shelf со следом по ширине картинки
    "rack_tall": ("p2_038", {"scale": 0.75, "sight": True, "foot": [2, 1]}),   # shelf_metal_tall со следом по ширине картинки
    "rack_empty": ("p2_005", {"scale": 0.75, "sight": True, "foot": [2, 1]}),   # shelf_empty со следом по ширине картинки
    "rack_rust": ("p2_039", {"scale": 0.75, "sight": True, "foot": [2, 1]}),   # shelf_rust со следом по ширине картинки
})
REPLACED.update(WEST)


def register_pack_props(catalog):
    """Предметы, взятые из наборов SCKR (REPLACED выше): картинка «pk:…» уже есть, рисовать нечего —
    в каталог пишутся только поля. Поля не перетираются: правка в data/props.json остаётся главной."""
    added = 0
    for name, (img, fields) in REPLACED.items():
        entry = catalog["props"].setdefault(name, {})
        if not entry:
            added += 1
        entry.setdefault("img", img)
        for k, v in fields.items():
            entry.setdefault(k, v)
    return added


def main():
    catalog_only = "--catalog-only" in sys.argv      # только регистрация наборных предметов
    pygame.init()
    pygame.display.set_mode((1, 1))
    with open(INDEX, "r", encoding="utf-8") as f:
        index = json.load(f)
    with open(CATALOG, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    if catalog_only:
        print(f"зарегистрировано наборных предметов: {register_pack_props(catalog)} -> {CATALOG}")
        with open(CATALOG, "w", encoding="utf-8") as f:
            json.dump(catalog, f, ensure_ascii=False, indent=1)
        return
    register_pack_props(catalog)
    for name, (draw, desc) in PROPS.items():
        img = draw()
        if not getattr(draw, "full_size", False) and "vault_door_cliff" not in getattr(draw, "__code__", draw.__call__).co_names:
            img = pygame.transform.scale(img, (img.get_width() * 2, img.get_height() * 2))
        pygame.image.save(img, os.path.join(OUT, name + ".png"))
        # made_by у уже нарисованных не переписываем: у дверей убежищ там пометка про vault_door_cliff
        old = index.get(name, {}).get("made_by", "")
        index[name] = {"page": None, "rect": None, "size": list(img.get_size()),
                       "made_by": old if old.startswith("tools/make_props.py ") else "tools/make_props.py"}
        entry = catalog["props"].setdefault(name, {})
        entry.setdefault("img", name)
        for k, v in desc.items():
            entry.setdefault(k, v)
    # свет у объектов «wasteland town»
    for name, light in {"lamp_post": {"r": 200, "color": [255, 170, 90], "at": [0.5, 0.06]},
                        "lantern_lit": {"r": 120, "color": [255, 180, 90], "at": [0.5, 0.4], "flicker": 0.4},
                        "candles": {"r": 80, "color": [255, 170, 80], "at": [0.5, 0.3], "flicker": 0.6},
                        "terminal": {"r": 70, "color": [90, 220, 120], "at": [0.5, 0.3]}}.items():
        catalog["props"][name].setdefault("light", light)
    catalog["props"].setdefault("campfire", {"img": "p2_079", "scale": 0.75, "light": {
        "r": 190, "color": [255, 140, 60], "at": [0.5, 0.35], "flicker": 1, "flame": True}})
    for name, (img, scale, foot, extra) in RUINS.items():
        entry = catalog["props"].setdefault(name, {})
        for k, v in {"img": img, "scale": scale, "foot": foot, **extra}.items():
            entry.setdefault(k, v)
    catalog["loot_tables"].setdefault("grave", {"крышки": [3, 15, 60], "бинт": [1, 1, 20], "патроны": [2, 5, 25],
                                                "ткань": [1, 2, 40]})
    with open(INDEX, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    with open(CATALOG, "w", encoding="utf-8") as f:
        # формат — как у закоммиченного data/props.json (indent=1): одна правка не должна
        # переформатировать весь каталог на четыре тысячи строк
        json.dump(catalog, f, ensure_ascii=False, indent=1)
    print(f"нарисовано объектов: {len(PROPS)} -> {OUT}")


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
