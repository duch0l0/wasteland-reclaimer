"""«ПУЛЬС» (J) — наручный терминал героя: задания, репутация, персонаж.

Прибор: стальная рамка окна (skin), слева панель с табличкой «ПУЛЬС», кнопками-вкладками с лампочками,
часами и кассой; справа утопленный в гнездо зелёный экран с развёрткой.
  задания    — слева список по разделам (главное · в работе · выполнено), справа карточка задания:
               «сейчас» в рамке и хроника прошлых стадий на линии времени;
  репутация  — шкала кармы, города с полосками отношения, звания;
  персонаж   — навыки с полосками (до потолка skills.CAP) и пояснениями, справа перки и подсказки.
"""
import pygame

from .. import settings as S
from . import skin
from .common import hotspot, wrap_text, close_button, panel, PANEL_H
from .terminal_ui import _mono, GREEN, GREEN_DIM, BG

AMBER = (235, 200, 110)
RED = (225, 110, 90)
GREEN_FAINT = (30, 70, 40)
TABS = (("quests", "ЗАДАНИЯ"), ("rep", "РЕПУТАЦИЯ"), ("char", "ПЕРСОНАЖ"))
RAIL_W = 196
_BG_CACHE = {}


def journal_list(game):
    """Задания в порядке показа: сначала главное и активные, потом выполненные."""
    from ..game.quests import QUESTS
    ids = [q for q in game.quests if q in QUESTS]

    def order(q):
        d = QUESTS[q]
        done = game.stage(q) >= d.get("done", 10 ** 9)
        return (done, not d.get("main"), q)
    return sorted(ids, key=order)


def _layout():
    box = pygame.Rect(48, 14, S.SCREEN_W - 96, S.SCREEN_H - PANEL_H - 24)
    screen = pygame.Rect(box.x + RAIL_W, box.y + 14, box.w - RAIL_W - 14, box.h - 28)
    return box, screen


def _screen_bg(size):
    """Стекло: тёмно-зелёное с лёгким свечением к центру (один раз на размер)."""
    if size not in _BG_CACHE:
        w, h = size
        s = pygame.Surface(size)
        s.fill(BG)
        glow = pygame.Surface((w // 4, h // 4), pygame.SRCALPHA)
        for i in range(12):
            a = 5 + i
            pygame.draw.ellipse(glow, (40, 110, 60, a), glow.get_rect().inflate(-i * w // 60, -i * h // 60))
        s.blit(pygame.transform.smoothscale(glow, size), (0, 0))
        _BG_CACHE[size] = s
    return _BG_CACHE[size]


def _vignette(size):
    """Развёртка и мягкое затемнение к краям стекла (без видимых ступенек)."""
    key = ("v", size)
    if key not in _BG_CACHE:
        w, h = size
        o = pygame.Surface(size, pygame.SRCALPHA)
        for y in range(0, h, 3):
            pygame.draw.line(o, (0, 0, 0, 40), (0, y), (w, y))
        edge = 28
        for i in range(edge):
            a = int(110 * (1 - i / edge) ** 2)
            pygame.draw.rect(o, (0, 0, 0, a), (i, i, w - 2 * i, h - 2 * i), 1)
        _BG_CACHE[key] = o
    return _BG_CACHE[key]


def _tab_note(game, tab):
    """Сводка под названием вкладки на кнопке."""
    from ..game.quests import QUESTS
    if tab == "quests":
        qs = journal_list(game)
        n = sum(game.stage(q) < QUESTS[q].get("done", 10 ** 9) for q in qs)
        return f"в работе {n}" if qs else "пусто"
    if tab == "rep":
        return game.karma_title().lower()
    lvl = getattr(getattr(game.player, "level_sys", None), "level", None)
    return f"уровень {lvl}" if lvl else ""


def _hud_font(size, bold=False):
    from .hud import _f
    return _f(size, bold)


def _rail(surf, game, box):
    """Левая панель прибора: табличка, кнопки-вкладки, часы и касса, клавиши."""
    from .hud import TXT, MUTE
    x = box.x + 16
    w = RAIL_W - 30
    name = _hud_font(30, True).render("ПУЛЬС", True, AMBER)
    sh = _hud_font(30, True).render("ПУЛЬС", True, (25, 18, 10))
    surf.blit(sh, (x + 2, box.y + 18))
    surf.blit(name, (x, box.y + 16))
    surf.blit(_hud_font(12).render("наручный терминал", True, MUTE), (x + 1, box.y + 54))
    y = box.y + 92
    for tab, label in TABS:
        r = pygame.Rect(x, y, w, 46)
        on = game.journal_tab == tab
        hover = hotspot(r, lambda tab=tab: (setattr(game, "journal_tab", tab), setattr(game, "journal_scroll", 0)))
        if not skin.slot(surf, r, dim=not on):
            pygame.draw.rect(surf, (30, 28, 24), r, border_radius=6)
        lamp = (r.x + 18, r.centery)
        if on:
            glow = pygame.Surface((30, 30), pygame.SRCALPHA)
            for rad, a in ((14, 40), (10, 70), (7, 120)):
                pygame.draw.circle(glow, (*GREEN, a), (15, 15), rad)
            surf.blit(glow, (lamp[0] - 15, lamp[1] - 15))
        pygame.draw.circle(surf, GREEN if on else (40, 52, 42), lamp, 5)
        pygame.draw.circle(surf, (20, 18, 14), lamp, 5, 1)
        col = TXT if on or hover else MUTE
        surf.blit(_hud_font(14, True).render(label, True, col), (r.x + 34, r.y + 8))
        surf.blit(_hud_font(11).render(_tab_note(game, tab), True, MUTE), (r.x + 34, r.y + 26))
        y = r.bottom + 10
    y += 14
    pygame.draw.line(surf, (70, 62, 50), (x, y), (x + w, y))
    y += 12
    if hasattr(game, "clock_text"):
        day, _, time = game.clock_text().partition(" · ")
        surf.blit(_hud_font(13).render(day, True, MUTE), (x, y))
        surf.blit(_hud_font(22, True).render(time, True, TXT), (x, y + 18))
        y += 52
    surf.blit(_hud_font(13).render("Крышки", True, MUTE), (x, y))
    surf.blit(_hud_font(18, True).render(str(game.inventory.count("крышки")), True, AMBER), (x, y + 17))


def _skin():
    """Нарисованный корпус (tools/build_puls_skin.py): (мета, корпус, кнопка) или None."""
    if "skin" not in _BG_CACHE:
        try:
            import json
            with open("assets/ui/puls.json") as f:
                meta = json.load(f)
            _BG_CACHE["skin"] = (meta, pygame.image.load("assets/ui/puls_body.png").convert_alpha(),
                                 pygame.image.load("assets/ui/puls_button.png").convert_alpha())
        except Exception:
            _BG_CACHE["skin"] = None
    return _BG_CACHE["skin"]


ENGRAVE, ENGRAVE_HI = (40, 32, 24), (205, 200, 190)


def _engrave(surf, font, text, pos, col=ENGRAVE):
    """Надпись, выбитая на металле: тёмная с бликом снизу-справа."""
    surf.blit(font.render(text, True, ENGRAVE_HI), (pos[0] + 1, pos[1] + 1))
    surf.blit(font.render(text, True, col), pos)


def _rail_skin(surf, game, box, meta, button):
    """Плита прибора: табличка, кнопки с лампочками, часы и касса — выбиты на металле."""
    nx0, ny0, nx1, ny1 = meta["name"]
    plate = pygame.Rect(box.x + nx0, box.y + ny0, nx1 - nx0, ny1 - ny0)
    f = _hud_font(19, True)
    t = f.render("ПУЛЬС", True, (70, 45, 15))
    pos = (plate.centerx - t.get_width() // 2, plate.centery - t.get_height() // 2)
    surf.blit(f.render("ПУЛЬС", True, (250, 225, 150)), (pos[0] + 1, pos[1] + 1))
    surf.blit(t, pos)
    bw, bh = button.get_size()
    cx = plate.centerx - 6
    y = plate.bottom + 22
    for tab, label in TABS:
        r = pygame.Rect(cx - bw // 2, y, bw, bh)
        on = game.journal_tab == tab
        hover = hotspot(r, lambda tab=tab: (setattr(game, "journal_tab", tab), setattr(game, "journal_scroll", 0)))
        surf.blit(button, r.move(0, 1) if on else r)
        face = r.move(0, 1) if on else r
        lamp = (face.x + 22, face.centery)
        if on:
            glow = pygame.Surface((26, 26), pygame.SRCALPHA)
            for rad, a in ((12, 45), (8, 80), (6, 140)):
                pygame.draw.circle(glow, (*GREEN, a), (13, 13), rad)
            surf.blit(glow, (lamp[0] - 13, lamp[1] - 13))
        pygame.draw.circle(surf, GREEN if on else (34, 46, 36), lamp, 4)
        lf = _hud_font(11, True)
        col = (240, 225, 190) if on else (215, 200, 160) if hover else (150, 135, 110)
        surf.blit(lf.render(label, True, col), (face.x + 31, face.centery - lf.get_height() // 2))
        y = r.bottom + 8
    x = box.x + nx0 - 4
    y += 18
    if hasattr(game, "clock_text"):
        day, _, time = game.clock_text().partition(" · ")
        _engrave(surf, _hud_font(12, True), day.upper(), (x, y))
        _engrave(surf, _hud_font(22, True), time, (x, y + 15))
        y += 50
    _engrave(surf, _hud_font(12, True), "КРЫШКИ", (x, y))
    _engrave(surf, _hud_font(20, True), str(game.inventory.count("крышки")), (x, y + 15))


HINT = "J, Esc — закрыть · Tab — вкладка · колесо, ↑↓ — листать"


def draw_journal(surf, game):
    dim = pygame.Surface((S.SCREEN_W, S.SCREEN_H), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 170))
    surf.blit(dim, (0, 0))
    sk = _skin()
    if sk:
        meta, body, button = sk
        box = pygame.Rect((S.SCREEN_W - meta["size"][0]) // 2, max(0, (S.SCREEN_H - PANEL_H - meta["size"][1]) // 2),
                          *meta["size"])
        gx0, gy0, gx1, gy1 = meta["glass"]
        glass = pygame.Rect(box.x + gx0, box.y + gy0, gx1 - gx0, gy1 - gy0)
        under = glass.inflate(24, 24)
        surf.blit(_screen_bg(under.size), under)
        scr = glass.inflate(-14, -8)
    else:
        box, scr = _layout()
        panel(surf, box)
        _rail(surf, game, box)
        bezel = scr.inflate(14, 14)
        if not skin.slot(surf, bezel):
            pygame.draw.rect(surf, (20, 18, 14), bezel, border_radius=10)
        surf.blit(_screen_bg(scr.size), scr)
    content = pygame.Rect(scr.x, scr.y, scr.w, scr.h - 22)
    clip = surf.get_clip()
    surf.set_clip(scr)
    {"rep": draw_reputation, "char": draw_character}.get(game.journal_tab, draw_quests)(surf, game, content)
    ft = _mono(12)
    surf.blit(ft.render(HINT, True, GREEN_DIM), (scr.x + 22, scr.bottom - 22))
    surf.set_clip(clip)
    if sk:
        surf.blit(_vignette(under.size), under)
        surf.blit(body, box)
        _rail_skin(surf, game, box, meta, button)
    else:
        surf.blit(_vignette(scr.size), scr)
    close_button(surf, box)


def _header(surf, scr, title, info=""):
    f, ft = _mono(20), _mono(14)
    surf.blit(f.render(title, True, GREEN), (scr.x + 22, scr.y + 14))
    if info:
        t = ft.render(info, True, GREEN_DIM)
        surf.blit(t, (scr.right - 22 - t.get_width(), scr.y + 19))
    pygame.draw.line(surf, GREEN_DIM, (scr.x + 18, scr.y + 46), (scr.right - 18, scr.y + 46))
    return scr.y + 60


def _scroll_marks(surf, x, top, bottom, up, down):
    ft = _mono(14)
    if up:
        surf.blit(ft.render("▲", True, GREEN_DIM), (x, top))
    if down:
        surf.blit(ft.render("▼", True, GREEN_DIM), (x, bottom - 18))


def _bar(surf, rect, frac, col, center=False):
    """Полоска на экране: рамка, деления, заливка (center — от середины, для ±)."""
    pygame.draw.rect(surf, GREEN_FAINT, rect)
    frac = max(-1.0, min(1.0, frac))
    if center:
        mid = rect.centerx
        w = int(rect.w / 2 * abs(frac))
        pygame.draw.rect(surf, col, (mid if frac >= 0 else mid - w, rect.y, w, rect.h))
        pygame.draw.line(surf, GREEN, (mid, rect.y - 2), (mid, rect.bottom + 1))
    else:
        pygame.draw.rect(surf, col, (rect.x, rect.y, int(rect.w * max(0.0, frac)), rect.h))
    for i in range(1, 10):
        xx = rect.x + rect.w * i // 10
        pygame.draw.line(surf, BG, (xx, rect.y), (xx, rect.bottom - 1))
    pygame.draw.rect(surf, GREEN_DIM, rect.inflate(2, 2), 1)


# ---------------------------------------------------------------- задания

def draw_quests(surf, game, scr):
    from ..game.quests import QUESTS
    quests = journal_list(game)
    done_of = lambda q: game.stage(q) >= QUESTS[q].get("done", 10 ** 9)
    n_done = sum(done_of(q) for q in quests)
    y0 = _header(surf, scr, "ЗАДАНИЯ", f"в работе {len(quests) - n_done} · выполнено {n_done}")
    fs, ft = _mono(16), _mono(13)
    if not quests:
        surf.blit(fs.render("Заданий пока нет. Поговорите с людьми.", True, GREEN_DIM), (scr.x + 22, y0 + 6))
        return
    if game.journal_sel not in quests:
        game.journal_sel = quests[0]

    # список по разделам
    rows, last = [], None
    for q in quests:
        sec = "ВЫПОЛНЕНО" if done_of(q) else "ГЛАВНОЕ" if QUESTS[q].get("main") else "В РАБОТЕ"
        if sec != last:
            rows.append(("sec", sec))
            last = sec
        rows.append(("q", q))
    list_w = 330
    lx = scr.x + 16
    step = 28
    fit = max(1, (scr.bottom - 16 - y0) // step)
    game.journal_scroll = max(0, min(game.journal_scroll, len(rows) - fit))
    _scroll_marks(surf, lx + list_w - 14, y0 - 4, scr.bottom - 6, game.journal_scroll,
                  game.journal_scroll + fit < len(rows))
    y = y0
    for kind, v in rows[game.journal_scroll:game.journal_scroll + fit]:
        if kind == "sec":
            t = ft.render(v, True, AMBER if v == "ГЛАВНОЕ" else GREEN_DIM)
            surf.blit(t, (lx + 6, y + 8))
            pygame.draw.line(surf, GREEN_FAINT, (lx + 14 + t.get_width(), y + 16), (lx + list_w - 20, y + 16))
            y += step
            continue
        d = QUESTS[v]
        done = done_of(v)
        r = pygame.Rect(lx, y + 1, list_w - 24, step - 3)
        hover = hotspot(r, lambda q=v: setattr(game, "journal_sel", q))
        sel = v == game.journal_sel
        col = GREEN_DIM if done else (AMBER if d.get("main") else GREEN)
        if sel:
            pygame.draw.rect(surf, col, r)
            col = BG
        elif hover:
            pygame.draw.rect(surf, GREEN_FAINT, r)
        mark = "✓" if done else ("★" if d.get("main") else "›")
        title = d["title"]
        while fs.size(title)[0] > r.w - 34 and len(title) > 4:
            title = title[:-2].rstrip() + "…" if not title.endswith("…") else title[:-2] + "…"
        surf.blit(fs.render(mark, True, col), (r.x + 8, r.y + 3))
        surf.blit(fs.render(title, True, col), (r.x + 26, r.y + 3))
        y += step
    sep = scr.x + list_w + 8
    pygame.draw.line(surf, GREEN_FAINT, (sep, y0 - 4), (sep, scr.bottom - 14))
    _quest_card(surf, game, pygame.Rect(sep + 22, y0, scr.right - sep - 44, scr.bottom - y0 - 14))


def _quest_card(surf, game, area):
    from ..game.quests import QUESTS
    q = game.journal_sel
    d = QUESTS[q]
    f, fs, ft = _mono(20), _mono(16), _mono(13)
    cur = game.stage(q)
    done = cur >= d.get("done", 10 ** 9)
    x, y, w = area.x, area.y, area.w
    tcol = AMBER if d.get("main") else GREEN
    for line in wrap_text(f, d["title"].upper(), w)[:2]:
        surf.blit(f.render(line, True, tcol), (x, y))
        y += 26
    kind = "выполнено" if done else ("главное задание" if d.get("main") else "побочное задание")
    surf.blit(ft.render(kind, True, GREEN_DIM), (x, y + 2))
    y += 28
    left = game.deadline_left(q) if hasattr(game, "deadline_left") else None
    if left is not None and not done:          # медленное последствие: сколько осталось (src/game/clock.py)
        days, hours = left // 1440, left % 1440 // 60
        surf.blit(fs.render(f"⏳ Осталось {days} дн. {hours} ч. — потом мир решит сам.", True, AMBER), (x, y))
        y += 28
    stages = sorted((int(k), v) for k, v in d["stages"].items() if int(k) <= cur)
    if not stages:
        return
    # «сейчас» — в рамке
    now = wrap_text(fs, stages[-1][1], w - 44)
    box = pygame.Rect(x, y + 8, w, len(now) * 21 + 22)
    pygame.draw.rect(surf, GREEN_FAINT, box)
    pygame.draw.rect(surf, GREEN if not done else GREEN_DIM, box, 1)
    lab = ft.render(" ИТОГ " if done else " СЕЙЧАС ", True, BG)
    pygame.draw.rect(surf, GREEN if not done else GREEN_DIM, (x + 12, box.y - 8, lab.get_width(), 16))
    surf.blit(lab, (x + 12, box.y - 8))
    yy = box.y + 13
    for line in now:
        surf.blit(fs.render(line, True, GREEN), (x + 18, yy))
        yy += 21
    y = box.bottom + 20
    past = list(reversed(stages[:-1]))
    if not past:
        return
    surf.blit(ft.render("ХРОНИКА", True, GREEN_DIM), (x, y))
    y += 24
    line_x = x + 6
    top = y
    for _, text in past:
        if y > area.bottom - 24:
            surf.blit(ft.render("…", True, GREEN_DIM), (x + 22, y))
            break
        pygame.draw.circle(surf, GREEN_DIM, (line_x, y + 8), 4)
        for line in wrap_text(ft, text, w - 26):
            if y > area.bottom - 20:
                break
            surf.blit(ft.render(line, True, GREEN_DIM), (x + 22, y))
            y += 18
        y += 10
    pygame.draw.line(surf, GREEN_FAINT, (line_x, top + 8), (line_x, max(top + 8, y - 20)))


# ---------------------------------------------------------------- репутация

def draw_reputation(surf, game, scr):
    """Карма и звание, отношение городов (только где герой бывал), особые звания."""
    from ..game.reputation import TOWNS, REP_RANKS, rank, town_of
    y = _header(surf, scr, "РЕПУТАЦИЯ")
    f, fs, ft = _mono(20), _mono(16), _mono(13)
    x, w = scr.x + 26, scr.w - 52
    k = game.karma
    kcol = AMBER if k >= 100 else RED if k <= -100 else GREEN
    surf.blit(ft.render("КАРМА", True, GREEN_DIM), (x, y))
    surf.blit(f.render(game.karma_title().upper(), True, kcol), (x, y + 18))
    kv = fs.render(f"{k:+d}", True, kcol)
    surf.blit(kv, (x + w - kv.get_width(), y + 20))
    _bar(surf, pygame.Rect(x, y + 50, w, 10), k / 500, kcol, center=True)
    for txt, ax in (("подлец", x), ("праведник", x + w)):
        t = ft.render(txt, True, GREEN_DIM)
        surf.blit(t, (ax - (t.get_width() if ax > x else 0), y + 66))
    y += 100

    seen = {town_of(lid) for lid in game.locations} - {None}
    towns = [t for t in TOWNS if t in seen]
    surf.blit(ft.render("ГОРОДА", True, GREEN_DIM), (x, y))
    y += 24
    col_w = (w - 40) // 2
    for i, t in enumerate(towns):
        cx = x + (i % 2) * (col_w + 40)
        cy = y + (i // 2) * 34
        v = game.rep(t)
        col = AMBER if v >= 50 else GREEN if v >= 15 else RED if v < -14 else GREEN_DIM
        surf.blit(fs.render(TOWNS[t][0], True, GREEN), (cx, cy))
        rt = fs.render(f"{rank(v, REP_RANKS)}  {v:+d}", True, col)
        surf.blit(rt, (cx + col_w - rt.get_width(), cy))
        _bar(surf, pygame.Rect(cx, cy + 22, col_w, 5), v / 100, col, center=True)
    if not towns:
        surf.blit(fs.render("Вас пока нигде не знают.", True, GREEN_DIM), (x, y))
        y += 24
    y += ((len(towns) + 1) // 2) * 34 + 16

    surf.blit(ft.render("ЗВАНИЯ", True, GREEN_DIM), (x, y))
    y += 24
    titles = game.titles()
    if not titles:
        surf.blit(fs.render("Пока никто не придумал про вас прозвища.", True, GREEN_DIM), (x, y))
    for _, name, desc in titles:
        if y > scr.bottom - 30:
            break
        surf.blit(fs.render(f"★ {name}", True, AMBER), (x, y))
        lines = wrap_text(ft, desc, w - 300)
        for j, line in enumerate(lines[:2]):
            surf.blit(ft.render(line, True, GREEN_DIM), (x + 300, y + 2 + j * 17))
        y += max(26, len(lines[:2]) * 17 + 9)


# ---------------------------------------------------------------- персонаж

def character_lines(game):
    """Строки вкладки «Персонаж»: навыки с пояснениями, перки с описаниями, как делать главное."""
    from ..skills import SKILLS
    from ..perks import PERKS_BY_ID
    p = game.player
    vals = {"guns": p.guns_skill, "heavy": p.weapon_skill("heavy"), "energy": p.weapon_skill("energy"),
            "melee": p.melee_skill}
    out = [("head", "НАВЫКИ")]
    for s in SKILLS:
        out.append(("skill", (s["name"], vals.get(s["id"], p.skill(s["id"])))))
        out.append(("desc", s["desc"]))
    out.append(("gap", ""))
    out.append(("head", "ПЕРКИ"))
    if not p.perks:
        out.append(("desc", "Пока нет. Перк выбирается на каждом чётном уровне."))
    for pid, r in p.perks.items():
        d = PERKS_BY_ID[pid]
        out.append(("name", d["name"] + (f" ×{r}" if r > 1 else "")))
        out.append(("desc", d["desc"]))
    out.append(("gap", ""))
    out.append(("head", "КАК ЭТО ДЕЛАЕТСЯ"))
    for line in ("ПКМ по жителю, ящику, двери, предмету — меню действий: говорить, осмотреть, обокрасть, напасть.",
                 "Кража: подойти к жителю и нажать K (или ПКМ → «Обокрасть»). Взять из карманов — украсть, "
                 "положить — подбросить. Со спины легче, при свидетелях — труднее; ценные вещи стерегут.",
                 "Shift + ЛКМ по жителю — напасть. Город это увидит.",
                 "В бою ПКМ по врагу — прицельная атака: голова, глаза, руки, ноги."):
        out.append(("desc", line))
    return out


def _column(lines, font_for, w):
    """Строки колонки → [(вид, значение, высота)] с переносом описаний."""
    rows = []
    for kind, v in lines:
        if kind == "desc":
            for line in wrap_text(font_for("desc"), v, w - 18):
                rows.append(("desc", line, 17))
            rows.append(("gap", "", 8))
        elif kind == "skill":
            rows.append(("skill", v, 30))
        elif kind == "head":
            rows.append(("head", v, 30))
        elif kind == "gap":
            rows.append(("gap", "", 14))
        else:
            rows.append((kind, v, 21))
    return rows


def draw_character(surf, game, scr):
    from ..skills import CAP
    p = game.player
    lvl = getattr(getattr(p, "level_sys", None), "level", None)
    y0 = _header(surf, scr, "ПЕРСОНАЖ", f"уровень {lvl}" if lvl else "")
    fs, ft = _mono(16), _mono(13)
    font_for = lambda k: ft if k == "desc" else fs
    lines = character_lines(game)
    cut = next(i for i, (k, v) in enumerate(lines) if k == "head" and v == "ПЕРКИ")
    gap = 40
    lw = (scr.w - 44 - gap) * 11 // 20
    rw = scr.w - 44 - gap - lw
    cols = [(scr.x + 22, lw, _column(lines[:cut], font_for, lw)),
            (scr.x + 22 + lw + gap, rw, _column(lines[cut:], font_for, rw))]
    pygame.draw.line(surf, GREEN_FAINT, (scr.x + 22 + lw + gap // 2, y0), (scr.x + 22 + lw + gap // 2, scr.bottom - 14))
    # прокрутка по 20 px; каждая колонка останавливается на своём конце
    view = scr.bottom - 14 - y0
    offs = [max(0, (sum(h for *_, h in rows) - view + 19) // 20) for *_, rows in cols]
    max_off = max(offs)
    game.journal_scroll = max(0, min(game.journal_scroll, max_off))
    _scroll_marks(surf, scr.right - 22, y0 - 4, scr.bottom - 6, game.journal_scroll, game.journal_scroll < max_off)
    for (x, w, rows), col_max in zip(cols, offs):
        y = y0 - min(game.journal_scroll, col_max) * 20
        for kind, v, h in rows:
            if y < y0 - 2 or y + h > scr.bottom - 12:
                y += h
                continue
            if kind == "head":
                t = ft.render(v, True, AMBER)
                surf.blit(t, (x, y + 4))
                pygame.draw.line(surf, GREEN_FAINT, (x + t.get_width() + 8, y + 12), (x + w, y + 12))
            elif kind == "skill":
                name, val = v
                surf.blit(fs.render(name, True, GREEN), (x, y + 2))
                vt = fs.render(str(val), True, AMBER if val >= 100 else GREEN)
                surf.blit(vt, (x + w - vt.get_width(), y + 2))
                bx = x + 210
                _bar(surf, pygame.Rect(bx, y + 9, max(40, w - 260), 6), val / CAP, GREEN_DIM if val < 60 else GREEN)
            elif kind == "name":
                surf.blit(fs.render("◆ " + v, True, GREEN), (x, y))
            elif kind == "desc":
                surf.blit(ft.render(v, True, GREEN_DIM), (x + 18, y))
            y += h
