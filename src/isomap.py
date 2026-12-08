"""
Изометрическая карта (data/maps/*.json с "iso": true, собирается tools/build_iso_town.py).

Для остальной игры это та же сетка клеток, что и у прямых карт: is_wall, контейнеры,
терминалы, выходы, порталы, трупы, предметы. Отличается только отрисовка:
  floor    — тайл пола в каждой клетке (id из assets/iso/tiles), рисуется ромбами сзади вперёд;
  objs     — всё, что стоит на клетках: стены на рёбрах клеток, машины, бочки, фонари…
             {t: тайл, x, y, k: сдвиг глубины, b: непроходимо, s: закрывает обзор,
              front: номер крыши, чья это передняя стена (изнутри она прозрачнеет),
              floor: плоское (рисуется с полом), dx/dy: сдвиг картинки};
  roofs    — крыши зданий: поднятые на высоту стен плиты, тают, когда герой внутри.

Нарисованный дом (ТЗ 01б) — слои-объекты с меткой своей крыши i (tests/test_house_layers.py):
  roof, walls (стены во весь рост)        — {"roof": i}: гаснут, когда герой внутри;
  room, мебель, walls_low (срез стен:
  дальние 1.8 м, ближние 0.9 м), rim       — {"interior": i}: проявляются вместо них;
  стены и срез ещё "occludes": true — у героя за ними вырезается окно.

Порядок рисования — по «глубине» u + v (сумма координат клетки): что дальше от
зрителя, то раньше. Персонажи встают в тот же порядок по своей точке ног.

Вокруг ромба карты рисуется кайма шириной RIM_K клеток: пол ближайшей клетки карты,
гаснущий к цвету фона кадра. Это только картинка — логика, коллизии и пути считают
край карты так же, как раньше (за краем is_wall = True).
"""
from functools import lru_cache
import json
import math
import os

import pygame

from . import settings as S
from . import loader
from .iso import (w2i, i2w, tile_center_iso, tile_image, tile_image_dark, TILE_ANCHOR, HW, HH,
                  RIM_LEVELS, RIM_EASE)
from .tilemap import MapBase

T = S.TILE
ROOF_LIFT = 132      # на сколько пикселей экрана крыша выше пола (высота стены набора)
RIM_K = 20           # ширина каймы вокруг ромба карты, в клетках
RIM_TILE = "ground_d1_n_dust"   # пол каймы, если у стороны карты нет ни одной клетки с полом


# край крыши -> вариант плиты набора: A1 — парапет по стороне, A2 — угловой
ROOF_EDGE = {"n": "N", "e": "E", "w": "W", "s": "S"}
ROOF_CORNER = {("n", "w"): "W", ("n", "e"): "N", ("s", "e"): "E", ("s", "w"): "S"}


def _roof_tile(r, x, y):
    t = r["tiles"]
    side = {"n": y == r["y0"], "s": y == r["y1"], "w": x == r["x0"], "e": x == r["x1"]}
    for (a, b), v in ROOF_CORNER.items():
        if side[a] and side[b]:
            return t[f"corner_{v}"]
    for s_, v in ROOF_EDGE.items():
        if side[s_]:
            return t[f"edge_{v}"]
    return t["mid"]


def _paint_sign(img, r, origin):
    """Надпись белой краской по крыше, как на крышах в Fallout 2 («САЛУН», «КЛИНИКА»…),
    сжатая по вертикали вдвое и повёрнутая вдоль оси x — лежит на плоскости крыши."""
    text = r["sign"]
    mark = text[0] if text[0] in "+★" else None
    text = text[1:] if mark else text
    font = pygame.font.Font(None, 64)
    t = font.render(("✚ " if mark == "+" else "") + text, True, (225, 218, 196))
    # на плоскость: вдоль оси x клетки — это направление (64, 32) на экране (≈ 26.6°), высота букв сжата
    flat = pygame.transform.smoothscale(t, (t.get_width(), max(1, t.get_height() // 2)))
    flat = pygame.transform.rotate(flat, -26.57)
    flat.set_alpha(150)
    cx = (r["x0"] + r["x1"] + 1) / 2
    cy = (r["y0"] + r["y1"] + 1) / 2
    px, py = w2i(cx * T, cy * T)
    img.blit(flat, flat.get_rect(center=(px - origin[0], py - ROOF_LIFT - origin[1])))


@lru_cache(maxsize=1)
def _wall_mask():
    """Soft elliptical aperture, centred slightly above the player's feet."""
    mask = pygame.Surface((220, 202), pygame.SRCALPHA)
    mask.fill((255, 255, 255, 255))
    for radius in range(100, 0, -1):
        t = max(0.0, (radius - 53) / 47)
        alpha = round(32 + 223 * t * t * (3 - 2 * t))
        rect = mask.get_rect().scale_by(radius / 100)
        pygame.draw.ellipse(mask, (255, 255, 255, alpha), rect)
    return mask


class IsoMap(MapBase):
    parallax = False
    iso = True

    def __init__(self, path):
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        self.width, self.height = d["w"], d["h"]
        self.dark = d.get("dark", False)
        self.night = d.get("night")                   # ночь: цвет темноты (src/lighting.py), свет — lights и огонь анимаций
        self.lights = [tuple(L[:5]) + ((tuple(L[5]) if len(L) > 5 else None),) + tuple(L[6:8]) for L in d.get("lights", [])]
        pal = d["palette"]
        self.floor = [[pal[i] if i >= 0 else None for i in row] for row in d["floor"]]
        self.ground = ["".join("." for _ in row) for row in d["floor"]]  # для миникарты и проверок
        self.blocked = {tuple(t) for t in d.get("blocked", [])}
        self.sight = {tuple(t) for t in d.get("sight", [])}
        self.exits = {tuple(t) for t in d.get("exits", [])}
        self.portals = [{"tiles": {tuple(t) for t in p["tiles"]}, "to": p["to"], "at": tuple(p["at"]),
                         "label": p.get("label", ""), "requires": p.get("requires")} for p in d.get("portals", [])]
        self.doors, self.gates = [], []
        self.pickups = []
        self.player_spawn = (d["player"][0] * T, d["player"][1] * T)
        self.enemy_spawns = [((e[1] * T, e[2] * T), e[0], e[3] if len(e) > 3 else None) for e in d.get("enemies", [])]
        self.npc_spawns = [((x * T, y * T), nid) for nid, x, y in d.get("npcs", [])]
        for item, count, x, y in d.get("pickups", []):
            self.add_pickup((x * T, y * T), item, count)

        self.objects = []
        self.entry_hits = []
        self.workstations = []
        for o in d["objs"]:
            img = tile_image(o["t"])
            cx, cy = tile_center_iso(o["x"], o["y"])
            rect = img.get_rect(topleft=(cx - TILE_ANCHOR[0] + o.get("dx", 0), cy - TILE_ANCHOR[1] + o.get("dy", 0)))
            anim = o.get("anim")
            obj = {"name": o["t"], "anim": ([tile_image(t) for t in anim["frames"]], anim["ms"], anim.get("phase", 0))
                   if anim else None, "img": img, "rect": rect, "tile": (o["x"], o["y"]), "foot": [(o["x"], o["y"])],
                   "key": o["x"] + o["y"] + o.get("k", 1.0), "floor": o.get("floor", False),
                   "occludes": o.get("occludes", False), "interior": o.get("interior"), "front": o.get("front"), "roof": o.get("roof"), "container": None}
            if "resident" in o:
                obj["resident"] = True
                self.workstations.append((*o["resident"], obj["tile"], img,
                                          (round(cx - rect.x), round(cy - rect.y))))
            if "entry_hit" in o:
                area = pygame.Rect(o["entry_hit"]).move(rect.topleft)
                self.entry_hits.append((area, tuple(o["entry_tile"]), o["roof"]))
            if "depth_strips" in o:
                # A long facade or rope has a different ground contact at each end.
                offsets = o["depth_strips"]
                obj["strips"] = [(o["x"] + o["y"] + offset,
                                  img.subsurface((x, 0, min(16, img.get_width()-x), img.get_height())), x)
                                 for x, offset in zip(range(0, img.get_width(), 16), offsets)]
            if o.get("b"):
                self.blocked.add((o["x"], o["y"]))
            if o.get("s"):
                self.sight.add((o["x"], o["y"]))
            self.objects.append(obj)

        self.containers = []
        for c in d.get("containers", []):
            obj = self.objects[c["obj"]]
            box = {"tile": obj["tile"], "tiles": [obj["tile"]], "name": c["name"], "loot": dict(c["loot"]),
                   "owner": c.get("owner"), "requires": c.get("requires"), "opened": False, "obj": obj,
                   "on_put": c.get("on_put")}
            obj["container"] = box
            self.containers.append(box)
        self.map_id = os.path.basename(path)[:-5]
        from . import lootfill
        lootfill.fill(self.map_id, self.containers, d.get("style"))   # пустые ящики → хлам
        self.terminals = []
        for t in d.get("terminals", []):
            obj = self.objects[t["obj"]]
            term = {"id": t["id"], "tiles": [obj["tile"]], "obj": obj}
            obj["terminal"] = term
            self.terminals.append(term)

        # толпы гулей в домах (экшен): подошёл к зоне — из двери вываливаются
        self.hordes = [{**h, "done": False} for h in d.get("hordes", [])]

        self.roofs = []
        for i, r in enumerate(d.get("roofs", [])):
            self.roofs.append({**r, "alpha": 255.0, "img": None, "pos": None,
                               "key": r["x1"] + r["y1"] + 2.2})

        # своя земля за краем (tools/iso3d): тайлы «<rim_tiles><u>_<v>» на rim_margin клеток вокруг,
        # дальше — они же вперемешку (повтор крайней клетки дал бы полосы)
        self.rim_tiles = d.get("rim_tiles")
        self.rim_margin = d.get("rim_margin", 0)
        self._rim_fallback = {}   # клетка каймы -> тайл, когда у края карты пола нет
        self._rim_level = {}      # расстояние до края -> уровень затемнения

    # ------------------------------------------------------------ клетки
    def is_wall(self, x, y):
        if not (0 <= x < self.width and 0 <= y < self.height):
            return True
        return (x, y) in self.blocked or self.floor[y][x] is None

    def blocks_sight(self, x, y):
        return not (0 <= x < self.width and 0 <= y < self.height) or (x, y) in self.sight

    def is_exit(self, x, y):
        return (x, y) in self.exits

    def portal_at(self, x, y):
        return next((p for p in self.portals if (x, y) in p["tiles"]), None)

    def tile_at(self, x, y):
        return "#" if self.is_wall(x, y) else "."

    def gate_at(self, tile):
        return None

    def remove_object(self, obj):
        obj["hidden"] = True
        self.blocked.discard(obj["tile"])
        self.sight.discard(obj["tile"])

    # ------------------------------------------------------------ крыши
    def roof_over(self, tile):
        x, y = tile
        return next((r for r in self.roofs if r["x0"] <= x <= r["x1"] and r["y0"] <= y <= r["y1"]), None)

    def update_roofs(self, player_tile, dt_ms):
        inside = self.roof_over(player_tile)
        self._active_roof = inside
        for r in self.roofs:
            target = 0.0 if r is inside else 255.0
            step = dt_ms * 1.4
            r["alpha"] = min(target, r["alpha"] + step) if r["alpha"] < target else max(target, r["alpha"] - step)

    def _roof_image(self, r):
        """Крыша целиком: плиты по всем клеткам здания, на высоте стен; парапет по краю."""
        cells = [(x, y) for y in range(r["y0"], r["y1"] + 1) for x in range(r["x0"], r["x1"] + 1)]
        pts = [tile_center_iso(x, y) for x, y in cells]
        x0 = min(p[0] for p in pts) - TILE_ANCHOR[0]
        y0 = min(p[1] for p in pts) - TILE_ANCHOR[1] - ROOF_LIFT
        x1 = max(p[0] for p in pts) + TILE_ANCHOR[0]
        y1 = max(p[1] for p in pts) + (256 - TILE_ANCHOR[1]) - ROOF_LIFT
        img = pygame.Surface((int(x1 - x0) + 2, int(y1 - y0) + 2), pygame.SRCALPHA)
        for (x, y), (cx, cy) in sorted(zip(cells, pts), key=lambda c: c[0][0] + c[0][1]):
            tile = tile_image(_roof_tile(r, x, y))
            img.blit(tile, (cx - TILE_ANCHOR[0] - x0, cy - TILE_ANCHOR[1] - ROOF_LIFT - y0))
        if r.get("sign"):   # надпись краской по крыше, вдоль длинной стороны
            _paint_sign(img, r, (x0, y0))
        r["pos"] = (x0, y0)
        return img

    # ------------------------------------------------------------ отрисовка
    def _visible(self, rect, cam, size):
        return rect.colliderect(pygame.Rect(cam.x - 20, cam.y - 20, size[0] + 40, size[1] + 40))

    def _rim_tile(self, u, v):
        """Тайл клетки каймы: пол ближайшей клетки карты (u,v прижаты к краю). Если там
        пусто — ближайший непустой тайл по той же стороне карты, иначе RIM_TILE."""
        w, h = self.width, self.height
        if self.rim_tiles:
            m = self.rim_margin
            if not (-m <= u < w + m and -m <= v < h + m):
                k = (u * 7919 + v * 104729) % 9973          # дальняя кайма: своя клетка, но не по порядку
                u, v = -m + k % (w + 2 * m), -m + (k // 7) % (h + 2 * m)
            return f"{self.rim_tiles}{u}_{v}"
        xu = 0 if u < 0 else (w - 1 if u >= w else u)
        yv = 0 if v < 0 else (h - 1 if v >= h else v)
        tid = self.floor[yv][xu]
        if tid is not None:
            return tid
        if (u, v) in self._rim_fallback:
            return self._rim_fallback[(u, v)]
        found = None
        if u < 0 or u >= w:       # запад/восток: ищем вдоль той же боковой стороны
            col = 0 if u < 0 else w - 1
            found = next((self.floor[y][col] for y in sorted(range(h), key=lambda y: abs(y - yv))
                          if self.floor[y][col] is not None), None)
        if found is None and (v < 0 or v >= h):   # север/юг (и угол, если бок пустой)
            row = 0 if v < 0 else h - 1
            found = next((self.floor[row][x] for x in sorted(range(w), key=lambda x: abs(x - xu))
                          if self.floor[row][x] is not None), None)
        found = found or RIM_TILE
        self._rim_fallback[(u, v)] = found
        return found

    def _rim_shade(self, u, v):
        """Уровень затемнения каймы: Чебышёв до края карты d, t = min(d,K)/K,
        яркость 1 − 0.85·t^RIM_EASE (при RIM_EASE = 1.0 — линейно),
        квантуется в RIM_LEVELS ступеней (0 — без затемнения)."""
        d = max(-u, u - (self.width - 1), -v, v - (self.height - 1))
        lvl = self._rim_level.get(d)
        if lvl is None:
            # доля затемнения (0..1) -> номер ступени из RIM_LEVELS
            lvl = int((RIM_LEVELS - 1) * (min(d, RIM_K) / RIM_K) ** RIM_EASE + 0.5)
            self._rim_level[d] = lvl
        return lvl

    GROUND_CHUNK = 512      # пол и кайма запекаются кусками (экранные px изометрии): кадр — ~9 blit вместо ~1300
    GROUND_CACHE = 48       # кусков в памяти (≈50 МБ), дальние вытесняются

    def draw(self, surf, cam):
        """Кайма и пол (из запечённых кусков), плоские объекты, предметы на земле."""
        sw, sh = surf.get_size()
        view = pygame.Rect(cam.x - 130, cam.y - 260, sw + 260, sh + 520)
        C = self.GROUND_CHUNK
        for j in range(math.floor(cam.y / C), math.floor((cam.y + sh) / C) + 1):
            for i in range(math.floor(cam.x / C), math.floor((cam.x + sw) / C) + 1):
                surf.blit(self._ground_chunk(i, j), (i * C - cam.x, j * C - cam.y))
        if not hasattr(self, "_floor_objs"):
            self._floor_objs = [o for o in self.objects if o["floor"]]
        for o in self._floor_objs:
            if not o.get("hidden") and o["rect"].colliderect(view):
                surf.blit(o["img"], (o["rect"].x - cam.x, o["rect"].y - cam.y))
        self._draw_ways(surf, cam)
        self.draw_pickups(surf, cam)

    def _ground_chunk(self, i, j):
        cache = self.__dict__.setdefault("_ground", {})
        img = cache.pop((i, j), None)
        if img is None:
            C = self.GROUND_CHUNK
            img = pygame.Surface((C, C), pygame.SRCALPHA)
            self._draw_ground(img, pygame.Rect(i * C, j * C, C, C))
            if len(cache) >= self.GROUND_CACHE:
                cache.pop(next(iter(cache)))
        cache[(i, j)] = img          # в конец: недавно нужный
        return img

    def _draw_ground(self, surf, area):
        """Пол и кайма сзади вперёд (по диагоналям u+v) в кусок surf, area — его место в экранных px изометрии."""
        class _Cam:
            x, y = area.x, area.y
        cam = _Cam
        sw, sh = area.size
        view = pygame.Rect(cam.x - 130, cam.y - 260, sw + 260, sh + 520)
        # какие клетки (u, v) попадают в кадр: четыре угла области -> обратно в мир, с запасом в клетку
        us, vs = [], []
        for px, py in ((view.left, view.top), (view.right, view.top),
                       (view.left, view.bottom), (view.right, view.bottom)):
            wx, wy = i2w(px, py)
            us.append(wx / T)
            vs.append(wy / T)
        umin = max(-RIM_K, math.floor(min(us)) - 1)
        umax = min(self.width - 1 + RIM_K, math.ceil(max(us)) + 1)
        vmin = max(-RIM_K, math.floor(min(vs)) - 1)
        vmax = min(self.height - 1 + RIM_K, math.ceil(max(vs)) + 1)
        for s in range(umin + vmin, umax + vmax + 1):
            for u in range(max(umin, s - vmax), min(umax, s - vmin) + 1):
                v = s - u
                cx, cy = tile_center_iso(u, v)
                if cx + HW < view.left or cx - HW > view.right or cy + HH < view.top or cy - HH > view.bottom:
                    continue        # ромб вне кадра
                if 0 <= u < self.width and 0 <= v < self.height:
                    tid = self.floor[v][u]
                    if tid is None:
                        continue
                    img = tile_image(tid)
                else:               # кайма: пол края карты, гаснущий к фону
                    img = tile_image_dark(self._rim_tile(u, v), self._rim_shade(u, v))
                surf.blit(img, (cx - TILE_ANCHOR[0] - cam.x, cy - TILE_ANCHOR[1] - cam.y))

    def draw_arrows(self, surf, cam):
        """Ночью ромбы выходов рисуются поверх темноты, чтобы не терялись."""
        self._draw_ways(surf, cam)

    def _draw_ways(self, surf, cam):
        """Выходы на карту мира и переходы в другие районы — жёлтые ромбы на земле со стрелкой."""
        cells = [(t, True) for t in self.exits] + [(t, not p.get("requires")) for p in self.portals for t in p["tiles"]]
        for (x, y), open_ in cells:
            pts = [cam.p(x * T + a, y * T + b) for a, b in ((6, 6), (T - 6, 6), (T - 6, T - 6), (6, T - 6))]
            color = (240, 200, 90) if open_ else (150, 120, 170)
            pygame.draw.polygon(surf, color, pts, 2)
            cx, cy = cam.p(x * T + T / 2, y * T + T / 2)
            pygame.draw.circle(surf, color, (int(cx), int(cy)), 4)

    def drawables(self, cam, size=None, player=None):
        size = size or (S.SCREEN_W, S.SCREEN_H)
        aperture = None
        if player is not None:
            fx, fy = cam.foot(player)
            mask = _wall_mask()
            aperture = mask.get_rect(center=(round(fx), round(fy - 66)))
            player_depth = self.entity_key(player)
        out = []
        for o in self.objects:
            if o["floor"] or o.get("resident") or o.get("hidden") or not self._visible(o["rect"], cam, size):
                continue
            alpha = 255
            if o["roof"] is not None:
                alpha = int(self.roofs[o["roof"]]["alpha"])
            elif o["interior"] is not None:
                alpha = 255 - int(self.roofs[o["interior"]]["alpha"])
            if alpha <= 0:
                continue
            if "strips" in o:
                left, top = o["rect"].x - cam.x, o["rect"].y - cam.y
                for key, strip, x in o["strips"]:
                    if alpha < 255:
                        strip = strip.copy()
                        strip.set_alpha(alpha)
                    if o["occludes"] and aperture and key >= player_depth:
                        bounds = strip.get_rect(topleft=(left + x, top))
                        if bounds.colliderect(aperture):
                            strip = strip.copy()
                            strip.blit(mask, (aperture.x - bounds.x, aperture.y - bounds.y),
                                       special_flags=pygame.BLEND_RGBA_MULT)
                    out.append((key, strip, (left + x, top)))
                continue
            img = o["img"]
            if o.get("anim"):
                frames, ms, phase = o["anim"]
                img = frames[(pygame.time.get_ticks() // ms + phase) % len(frames)]
            c = o["container"]
            if c is not None and c["opened"] and not c["loot"]:
                img = img.copy()
                img.fill((150, 140, 130, 255), special_flags=pygame.BLEND_RGBA_MULT)
            if alpha < 255:
                img = img.copy()
                img.set_alpha(alpha)
            if o["front"] is not None:   # передняя стена здания, где стоит герой, — полупрозрачная
                a = self.roofs[o["front"]]["alpha"]
                if a < 255:
                    img = img.copy()
                    img.set_alpha(int(70 + 185 * a / 255))
            out.append((o["key"], img, (o["rect"].x - cam.x, o["rect"].y - cam.y)))
        for r in self.roofs:
            if r.get("shell") or r["alpha"] <= 1:
                continue
            if r["img"] is None:
                r["img"] = self._roof_image(r)
            img = r["img"]
            if r["alpha"] < 255:
                img = img.copy()
                img.set_alpha(int(r["alpha"]))
            out.append((r["key"], img, (r["pos"][0] - cam.x, r["pos"][1] - cam.y)))
        return out

    @staticmethod
    def entity_key(ent):
        """Глубина персонажа — как у клетки, где его ноги (u + v)."""
        return (ent.rect.centerx + ent.rect.bottom - T // 2) / T

    def iso_bounds(self):
        """Прямоугольник всей карты в изометрическом пространстве."""
        xs = [w2i(0, self.height * T)[0], w2i(self.width * T, 0)[0]]
        return pygame.Rect(xs[0] - HW, -300, xs[1] - xs[0] + 2 * HW, w2i(self.width * T, self.height * T)[1] + 400)

    # ------------------------------------------------------------ предметы, тела, клики
    def draw_pickups(self, surf, cam):
        for p in self.pickups:
            icon = loader.item_icon(p["kind"])
            surf.blit(icon, icon.get_rect(center=cam.p(*p["rect"].center)))

    def pickup_screen_rect(self, p, cam):
        return loader.item_icon(p["kind"]).get_rect(center=cam.p(*p["rect"].center))

    DIE_FRAME_MS = 70       # кадр анимации падения
    SLIDE_MS = 260          # за сколько тело доезжает, куда его отбросило

    def draw_corpses(self, surf, cam):
        now = pygame.time.get_ticks()
        for c in self.corpses:
            cc = c["corpse"]
            fx, fy = cam.p(*cc["foot"])
            img = cc["img"]
            if cc.get("frames"):   # только что убит: падает и отлетает по направлению выстрела
                el = max(0, now - cc["born"])
                ms = getattr(cc["frames"], "frame_ms", self.DIE_FRAME_MS)
                img = cc["frames"][min(len(cc["frames"]) - 1, el // ms)]
                if now < cc["born"] and cc.get("alive") is not None:    # удар ещё не пришёл — стоит живой
                    img = cc["alive"]
                k = min(1.0, el / self.SLIDE_MS)
                k = 1 - (1 - k) ** 2
                px, py = cam.p(cc["foot"][0] + cc["push"][0] * k, cc["foot"][1] + cc["push"][1] * k)
                fx, fy = px, py
                if el >= ms * len(cc["frames"]) and k >= 1:
                    cc["foot"] = (cc["foot"][0] + cc["push"][0], cc["foot"][1] + cc["push"][1])
                    cc["frames"] = None
            surf.blit(img, (fx - cc["anchor"][0], fy - cc["anchor"][1]))

    def add_corpse(self, enemy, loot):
        box = super().add_corpse(enemy, loot)
        anim = enemy.anim
        foot = getattr(anim, "foot", None)
        cc = box["corpse"]
        cc["foot"] = (enemy.rect.centerx, enemy.rect.bottom - T // 2 + 2)
        if foot:   # изометрический персонаж: последний кадр смерти, стоит там же, где стоял
            frames = anim.frames_by_action.get(getattr(enemy,"death_action","die")+"_"+anim.direction)
            if frames:
                cc["img"] = frames[-1]
                push = getattr(enemy, "death_push", None)
                if push is not None:   # убит только что (не загрузка сохранения) — падение проигрывается
                    cc["frames"], cc["born"], cc["push"] = frames, pygame.time.get_ticks()+getattr(enemy,"death_delay",0), push
                    from .tilemap import _alive_frame
                    cc["alive"] = _alive_frame(enemy)
            cc["anchor"] = foot
        else:
            cc["anchor"] = (cc["img"].get_width() // 2, cc["img"].get_height() // 2 + 6)
        return box

    def corpse_at(self, world_pos):
        tile = (int(world_pos[0]) // T, int(world_pos[1]) // T)
        return next((c for c in reversed(self.corpses) if c["tile"] == tile), None)

    def corpse_screen_rect(self, c, cam):
        cc = c["corpse"]
        fx, fy = cam.p(*cc["foot"])
        return cc["img"].get_rect(topleft=(fx - cc["anchor"][0], fy - cc["anchor"][1]))

    def entry_at(self, world_pos):
        point = w2i(*world_pos)
        for area, tile, idx in self.entry_hits:
            if area.collidepoint(point) and self.roofs[idx]["alpha"] > 128:
                return tile
        return None

    def container_accessible(self, box):
        interior = (box.get("obj") or {}).get("interior")
        return interior is None or self.roofs[interior] is getattr(self, "_active_roof", None)

    def _sprite_hit(self, world_pos, key):
        ix, iy = w2i(*world_pos)
        hits = [o for o in self.objects if o.get(key) and not o.get("hidden") and o["rect"].collidepoint(ix, iy)]
        for o in sorted(hits, key=lambda o: -o["key"]):
            if key == "container" and not self.container_accessible(o[key]):
                continue
            if o["img"].get_at((int(ix - o["rect"].x), int(iy - o["rect"].y))).a > 40:
                return o[key]
        return None

    def container_sprite_at(self, world_pos):
        return self._sprite_hit(world_pos, "container")

    def terminal_sprite_at(self, world_pos):
        return self._sprite_hit(world_pos, "terminal")
