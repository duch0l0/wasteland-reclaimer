"""Стандартные разделы города по образцу 01_Пятнадцатая: помещения-истории, враги с ТЗ анимаций и оружием,
механика и карты из данных игры."""
import collections
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def R(name, sub, whose, story, sense, find):
    return (name, sub, [("Чьё это место", whose), ("История в предметах", story),
                        ("Свет, звук, запах", sense), ("Что найти", find)])


def rooms(D, items):
    D.p("Каждое помещение рассказывает свою историю. Детали, которых ещё нет на картах, — **предложения** "
        "для художника и расстановки.")
    for name, sub, rows in items:
        D.card(name, sub, rows, fill="E3D7C4")


def _region(title):
    from beasts import act1, act2, act3
    for m in (act1, act2, act3):
        for t, _, xs in m.REGIONS:
            if t.startswith(title):
                return xs
    return []


def enemies(D, h1, region_titles, newpage=False):
    from beasts import anim, arms
    D.h1(h1, newpage=newpage)
    D.p("Полные карточки с **ТЗ на анимации** и **оружием из арсенала** (что в руках — то и в луте). "
        "Стандарт кадров — «90_Враги_НПС_и_фракции», раздел 3.")
    E = json.load(open(os.path.join(ROOT, "data", "enemies.json"), encoding="utf-8"))
    for title in region_titles:
        for x in _region(title):
            e = E.get(x["id"])
            nums = (f"в игре · ур. {e.get('level')} · HP {e['hp']} · урон {e['damage']} · защита {e['ac']}"
                    if e and not x["new"] else f"новый · плановый ур. {x['lvl']}")
            tags = (" ★" if x["boss"] else "") + (" ☮" if x["peace"] else "")
            D.card(x["name"] + tags, x["id"], [
                ("История", x["story"]), ("Облик", x["look"]), ("Размер", x["size"]), ("Повадка", x["behave"]),
                ("Сильное", x["strong"]), ("Слабое", x["weak"]), ("Бой и оружие", arms.arms_text(x["id"])),
                ("Анимации для художника", anim.anim_text(x)), ("Цвета", x["colors"]),
                ("Где", x["where"]), ("Статус", nums)])


def mechanics(D, h1, quests, maps):
    D.h1(h1)
    D.p("Что игрок делает здесь и какие места и предметы для этого должны быть нарисованы заметно.")
    D.table(["Квест / ветка", "Маршрут", "Что должно читаться в кадре"], [list(q) for q in quests],
            [4.2, 5.0, 7.8], size=9)
    D.h2("Карты — из данных игры")
    names = {k: v.get("name", k) for k, v in json.load(open(os.path.join(ROOT, "data", "enemies.json"),
                                                            encoding="utf-8")).items()}
    rows = []
    for mid, title in maps:
        try:
            m = json.load(open(os.path.join(ROOT, "data", "maps", mid + ".json"), encoding="utf-8"))
        except Exception:
            continue
        cont = collections.Counter((c.get("name") if isinstance(c, dict) else str(c)) for c in m.get("containers", []))
        en = collections.Counter((e[0] if isinstance(e, (list, tuple)) else e.get("type")) for e in m.get("enemies", []))
        rows.append([title, f"{m['w']}×{m['h']}",
                     ", ".join(k + (f" ×{v}" if v > 1 else "") for k, v in cont.most_common(12) if k) or "—",
                     ", ".join(f"{names.get(k, k)} ×{v}" for k, v in en.items()) or "—",
                     str(len(m.get("terminals", []))), str(len(m.get("npcs", [])))])
    D.table(["Карта", "Размер", "Контейнеры", "Враги", "Терм", "Люди"], rows, [3.0, 1.8, 6.4, 3.6, 1.1, 1.1], size=8)


class Upgrade:
    """Доводка старых экспликаций (акты I–II) до стандарта 01 без переписывания прозы.

    rooms:    {"начало заголовка h1/h2": R(...)} — карточка истории встаёт в конце этого раздела;
    charisma: {"имя героя": {"Своя история": ..., "Чего боится": ..., ...}} — строки встают после «Кто и где».
    Старые строки «Голос» и «Пластика» переименовываются в «Голос и манера» и «Жест / привычка».
    """
    RENAME = {"Голос": "Голос и манера", "Пластика": "Жест / привычка"}

    def __init__(self, D, rooms=None, charisma=None):
        self._D, self._rooms, self._char = D, dict(rooms or {}), dict(charisma or {})
        self._pending = None

    def __getattr__(self, k):
        return getattr(self._D, k)

    def _flush(self):
        if self._pending:
            name, sub, rows = self._pending
            self._D.card(name, sub, rows, fill="E3D7C4")
            self._pending = None

    def _arm(self, t):
        for key in list(self._rooms):
            if t.startswith(key):
                self._pending = self._rooms.pop(key)
                return

    def h1(self, t, newpage=True):
        self._flush(); self._D.h1(t, newpage=newpage); self._arm(t)

    def h2(self, t):
        self._flush(); self._D.h2(t); self._arm(t)

    def card(self, name, sub, rows, fill="EADBC4"):
        rows = [(self.RENAME.get(k, k), v) for k, v in rows]
        extra = self._char.pop(name, None)
        if extra:
            have = {k for k, _ in rows}
            add = [(k, v) for k, v in extra.items() if k not in have]
            i = next((n + 1 for n, (k, _) in enumerate(rows) if k == "Кто и где"), 0)
            rows = rows[:i] + add + rows[i:]
        self._D.card(name, sub, rows, fill)

    def finish(self):
        self._flush()
        left = list(self._rooms) + list(self._char)
        if left:
            print("  ! не нашлось места для:", ", ".join(left))
