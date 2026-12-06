"""Нарисованные рамки окон (Tripo banana_pro, art_source/ui/windows): сталь с заклёпками и ржавчиной.

frame(surf, rect)  — рамка окна вокруг rect (rect — внутренняя ниша, рамка ложится снаружи на FRAME_OUT px);
slot(surf, rect)   — утопленная ячейка (предмет, портрет).
Режем по правилу 9 частей: углы — как нарисованы (в масштабе k), края — повторяются плитками, а не
растягиваются (заклёпки не смазываются), середина — тянется. Готовые размеры кэшируются.
"""
import pygame

WINDOW = {"path": "assets/ui/window.png", "margins": (194, 183, 197, 191), "k": 0.111}
SLOT = {"path": "assets/ui/slot.png", "margins": (116, 116, 116, 116), "k": 0.078}
SLOT_DIM = dict(SLOT, path="assets/ui/slot_dim.png")    # приглушённая — для сеток (рюкзак, торговля)
FRAME_OUT = 8          # на столько рамка окна выходит за rect наружу (остальная её толщина — внутри)
_SRC, _CACHE = {}, {}


def _parts(spec):
    key = spec["path"]
    if key not in _SRC:
        try:
            img = pygame.image.load(spec["path"]).convert_alpha()
        except Exception:
            _SRC[key] = None
            return None
        k = spec["k"]
        img = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))))
        L, T, R, B = (max(1, round(m * k)) for m in spec["margins"])
        w, h = img.get_size()
        sub = lambda x, y, ww, hh: img.subsurface((x, y, max(1, ww), max(1, hh))).copy()
        _SRC[key] = {
            "m": (L, T, R, B),
            "tl": sub(0, 0, L, T), "tr": sub(w - R, 0, R, T), "bl": sub(0, h - B, L, B), "br": sub(w - R, h - B, R, B),
            "t": sub(L, 0, w - L - R, T), "b": sub(L, h - B, w - L - R, B),
            "l": sub(0, T, L, h - T - B), "r": sub(w - R, T, R, h - T - B),
            "c": sub(L, T, w - L - R, h - T - B),
        }
    return _SRC[key]


def _tile(dst, piece, rect, horizontal):
    x, y, w, h = rect
    if horizontal:
        piece = pygame.transform.smoothscale(piece, (piece.get_width(), h)) if piece.get_height() != h else piece
        pw = piece.get_width()
        for xx in range(x, x + w, pw):
            dst.blit(piece, (xx, y), (0, 0, min(pw, x + w - xx), h))
    else:
        piece = pygame.transform.smoothscale(piece, (w, piece.get_height())) if piece.get_width() != w else piece
        ph = piece.get_height()
        for yy in range(y, y + h, ph):
            dst.blit(piece, (x, yy), (0, 0, w, min(ph, y + h - yy)))


def nine(spec, size, center=True):
    """Поверхность размера size по спецификации spec (None — картинки нет)."""
    key = (spec["path"], size, center)
    if key in _CACHE:
        return _CACHE[key]
    p = _parts(spec)
    if p is None:
        return None
    w, h = size
    L, T, R, B = p["m"]
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    if center:
        out.blit(pygame.transform.smoothscale(p["c"], (max(1, w - L - R), max(1, h - T - B))), (L, T))
    _tile(out, p["t"], (L, 0, w - L - R, T), True)
    _tile(out, p["b"], (L, h - B, w - L - R, B), True)
    _tile(out, p["l"], (0, T, L, h - T - B), False)
    _tile(out, p["r"], (w - R, T, R, h - T - B), False)
    out.blit(p["tl"], (0, 0))
    out.blit(p["tr"], (w - R, 0))
    out.blit(p["bl"], (0, h - B))
    out.blit(p["br"], (w - R, h - B))
    if len(_CACHE) > 64:
        _CACHE.clear()
    _CACHE[key] = out
    return out


def frame(surf, rect, alpha=255):
    """Рамка окна; rect — область содержимого. False — картинки нет (рисуйте по-старому)."""
    rect = pygame.Rect(rect)
    outer = rect.inflate(FRAME_OUT * 2, FRAME_OUT * 2)
    img = nine(WINDOW, outer.size)
    if img is None:
        return False
    if alpha < 255:
        img = img.copy()
        img.set_alpha(alpha)
    surf.blit(img, outer.topleft)
    return True


def slot(surf, rect, dim=False):
    rect = pygame.Rect(rect)
    img = nine(SLOT_DIM if dim else SLOT, rect.size)
    if img is None:
        return False
    surf.blit(img, rect.topleft)
    return True
