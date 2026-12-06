"""Магазин и режим огня оружия игрока.

Патроны из рюкзака сначала заряжаются в магазин (WEAPONS[k]["mag"]), стреляет оружие из магазина.
В бою перезарядка стоит S.AP_RELOAD ОД (клавиша E или выстрел с пустым магазином); вне боя
перезаряжаемся бесплатно: в начале и в конце боя и при смене оружия.
Патроны в магазине уже вынуты из рюкзака — они лежат в player.mags[ключ оружия].

Режим огня (B): у автоматического оружия (burst > 1) есть одиночный — на 1 ОД дешевле, и только
одиночным можно целиться в часть тела. auto_only — пулемёты и миниганы, только очередью.
"""
from .weapons import WEAPONS


def size(key):
    """Ёмкость магазина или None (рукопашное, метательное — без магазина)."""
    w = WEAPONS.get(key, {})
    return w.get("mag") if w.get("ranged") and not w.get("thrown") else None


def loaded(player, key=None):
    key = key or player.weapon
    return player.mags.get(key, 0)


def spare(game, key=None):
    w = WEAPONS[key or game.player.weapon]
    return game.inventory.count(w["ammo"]) if w.get("ammo") else 0


def needs_reload(game, key=None):
    key = key or game.player.weapon
    cap = size(key)
    return bool(cap) and loaded(game.player, key) < cap and spare(game, key) > 0


def reload(game, key=None):
    """Дозарядить магазин из рюкзака. Сколько патронов вошло."""
    p = game.player
    key = key or p.weapon
    cap = size(key)
    if not cap:
        return 0
    n = min(cap - loaded(p, key), spare(game, key))
    if n > 0:
        game.inventory.remove(WEAPONS[key]["ammo"], n)
        p.mags[key] = loaded(p, key) + n
    return max(0, n)


def take(player, n=1, key=None):
    """Выстрелить n патронов из магазина; сколько реально вышло."""
    key = key or player.weapon
    n = min(n, loaded(player, key))
    player.mags[key] = loaded(player, key) - n
    return n


def modes(key):
    """Режимы огня оружия: ("single",), ("burst",) или ("single", "burst")."""
    w = WEAPONS.get(key, {})
    if w.get("burst", 1) <= 1:
        return ("single",)
    return ("burst",) if w.get("auto_only") else ("single", "burst")


def mode(player, key=None):
    m = modes(key or player.weapon)
    return player.fire_mode if player.fire_mode in m else m[-1]


def cycle_mode(player):
    m = modes(player.weapon)
    player.fire_mode = m[(m.index(mode(player)) + 1) % len(m)]
    return player.fire_mode
