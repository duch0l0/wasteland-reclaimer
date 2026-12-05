"""Гифки для просмотра набора из 3D-конвейера: бой, смерти, ошмётки, движения на месте.

  python3 tools/sprite3d/gifs.py FRAMES_DIR OUT_DIR [--actor ID] [--dir se] [--prop-frames DIR]

FRAMES_DIR — кадры render.py (клип/направление/NNN.png) и листы pieces.py (ID_parts.png, ID_halves.png).
Полёт кусков — как в движке (src/gore.py): дуга, кувырок по фазам 0–3, на земле — фаза 4.
"""
import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CELL, FOOT, MS = 179, (89, 141), 55
PAD = (80, 30)       # поля вокруг клетки: голова и куски падают дальше клетки персонажа — не обрезать
SAND = (150, 128, 100, 255)
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
DIRECTIONS = ("down", "se", "right", "ne", "up", "nw", "left", "sw")
TITLES = {
    "idle": "стоит", "walk": "идёт", "attack_melee": "удар", "attack_ranged": "выстрел", "hit": "попадание",
    "hit_heavy": "сильное попадание", "dodge": "уклон", "die": "смерть", "die_head": "крит: голова",
    "die_arm": "крит: рука", "die_half": "крит: пополам", "die_riddled": "изрешечён", "die_fire": "огонь",
    "die_explosion": "взрыв", "die_laser": "лазер", "die_plasma": "плазма",
    "die_side_l": "вырван левый бок", "die_side_r": "вырван правый бок",
    "die_head_burst": "голова в клочья", "die_arm_burst": "рука в клочья", "die_half_burst": "пол туловища в клочья",
    "fidget_scratch": "почесал затылок", "fidget_stretch": "потянулся", "fidget_hat": "поправил шляпу",
    "fidget_wipe": "протирает стакан", "fidget_smoke": "затянулся", "fidget_neck": "размял шею",
}
# какие куски летят — как в src/creature_battle.HUMAN_PIECES: (строка, задержка мс, высота доля роста, быстрые)
SHREDS = [(6, 0, .86, True)] * 8 + [(5, 0, .86, True)] * 3 + [(3, 0, .86, True)] * 2
PIECES = {
    "die_head": [(0, 0, .86, False)], "die_head_burst": SHREDS,
    "die_arm": [(1, 0, .75, False)], "die_arm_burst": [(6, 0, .75, True)] * 6 + [(5, 0, .75, True)] * 2,
    "die_half": [],                       # верхняя половина падает в 3D прямо в клипе
    "die_side_l": [(6, 0, .62, True)] * 8 + [(3, 0, .62, True)] * 4 + [(5, 0, .62, True)],
    "die_side_r": [(6, 0, .62, True)] * 8 + [(3, 0, .62, True)] * 4 + [(5, 0, .62, True)],
    "die_half_burst": [(6, 0, .6, True)] * 10 + [(3, 0, .6, True)] * 5 + [(5, 0, .6, True)] * 3 + [(1, 0, .6, True)],
    "die_riddled": [(6, -80, .6, True), (6, 10, .55, True), (7, 10, .58, False), (6, 100, .65, True),
                    (3, 100, .6, True), (6, 190, .62, True), (5, 190, .6, True), (6, 290, .5, True)],
    "die_explosion": [(0, 0, .6, True), (1, 0, .6, True), (1, 0, .6, True), (2, 0, .5, True)]
                     + [(3, 0, .55, True)] * 3 + [(6, 0, .55, True)] * 6 + [(5, 0, .55, True)] * 2,
}
DECALS = {k: [Image.open(f).convert("RGBA") for f in sorted((Path(__file__).resolve().parents[2] / "assets/fx/blood")
                                                             .glob(f"{k}_*.png"))] for k in ("pool", "splat")}
POOLS = {"hit": 22, "hit_heavy": 32, "die": 46, "die_head": 60, "die_arm": 56, "die_half": 66, "die_half_burst": 70, "die_head_burst": 62,
         "die_arm_burst": 58, "die_riddled": 62, "die_explosion": 66, "die_side_l": 66, "die_side_r": 66}  # = движок
BURSTS = {"hit": [(0, .5, 12)], "hit_heavy": [(0, .5, 20)],      # попадание: брызги (gore.hit)
          "die_head": [(0, .86, 30)], "die_arm": [(0, .75, 30)], "die_half": [(0, .6, 30)],
          "die_head_burst": [(0, .86, 30)], "die_arm_burst": [(0, .75, 30)], "die_half_burst": [(0, .6, 30)],
          "die_explosion": [(0, .55, 30)], "die_side_l": [(0, .62, 30)], "die_side_r": [(0, .62, 30)], "die_riddled": [(t, .6, 8) for t in (-80, 10, 100, 190, 290)]}
CLIP_OF = {"die_head_burst": "die_head", "die_arm_burst": "die_arm", "die_half_burst": "die_half"}
HEIGHT = 100        # рост фигуры в клетке, px (≈ --height рендера × cos 30°)


def frames(root, clip, d):
    folder = Path(root) / clip / d
    if not folder.is_dir():
        return []
    out = []
    for p in sorted(folder.glob("*.png")):
        im = Image.open(p).convert("RGBA")
        out.append(im if im.size == (CELL, CELL) else im.resize((CELL, CELL), Image.LANCZOS))  # рендер — ×2
    return out


class Pieces:
    def __init__(self, root, actor):
        p, h = Path(root) / f"{actor}_parts.png", Path(root) / f"{actor}_halves.png"
        self.parts = Image.open(p).convert("RGBA") if p.exists() else None
        self.halves = Image.open(h).convert("RGBA") if h.exists() else None

    def image(self, piece, phase, d):
        if piece == "half":
            r = DIRECTIONS.index(d)
            return self.halves.crop((phase * 96, r * 96, phase * 96 + 96, r * 96 + 96))
        return self.parts.crop((phase * 64, piece * 64, phase * 64 + 64, piece * 64 + 64))


G = 900 / 2        # гравитация движка (px мира/с²), в клетке спрайта — вдвое мельче


# откуда стреляли (для вида se): «от стрелка», радианы экрана; None — во все стороны (взрыв)
# справа от смотрящего на se — экранный юго-запад, слева — северо-восток, спереди — юго-восток
AWAY = {"die_side_r": -math.pi / 4, "die_side_l": 3 * math.pi / 4, "die_explosion": None,
        "die_head": -.25, "die_arm": -.35}     # стрелок слева: видно, как кусок слетает с тела
FRONT = -3 * math.pi / 4


def angle(rnd, away, spread):
    """Как gore.Gore._angle в движке: конус от стрелка, каждый седьмой — назад."""
    if away is None:
        return rnd.uniform(0, math.tau)
    if rnd.random() < .14:
        return away + math.pi + rnd.uniform(-spread, spread)
    return away + rnd.gauss(0, spread * .6)


def fly(pieces, which, d, seed=1, away=None):
    """Полёты кусков: функция t(мс от вылета) → (dx, dy экрана, картинка) или None (ещё не вылетел)."""
    rnd = random.Random(seed)
    out = []
    for piece, delay, zf, fast in which:
        ang = angle(rnd, away, .55)
        heavy = piece == "half"              # как в src/gore.dislodge
        sp = rnd.uniform(100, 200) if fast else rnd.uniform(120, 160) if heavy else rnd.uniform(75, 120)
        vx, vy = math.cos(ang) * sp / 2, math.sin(ang) * sp * .65 / 2
        vz = (rnd.uniform(80, 200) if fast else rnd.uniform(70, 100) if heavy else rnd.uniform(95, 150)) / 2
        z0, spin = HEIGHT * zf, rnd.randrange(260)

        def at(t, vx=vx, vy=vy, vz=vz, z0=z0, spin=spin, piece=piece, delay=delay):
            t -= delay
            if t < 0:
                return None
            s = t / 1000
            land = (vz + math.sqrt(vz * vz + 2 * G * z0)) / G
            s2 = min(s, land)
            z = max(0, z0 + vz * s2 - G * s2 * s2 / 2)
            phase = 4 if s >= land else (int((t + spin) / 90) % 4)
            return vx * s2, vy * s2 - z, pieces.image(piece, phase, d), s >= land
        out.append(at)
    return out


def drops(which, seed=2, away=None):
    """Капли крови и плоти фонтаном (gore.burst): t → [(x, y, размер, цвет)]."""
    rnd = random.Random(seed)
    ps = []
    for delay, zf, n in which:
        for i in range(n):
            ang, v = angle(rnd, away, .7), rnd.uniform(40, 210) / 2
            col = rnd.choice([(170, 60, 60), (140, 40, 45)]) if i % 4 == 0 else \
                rnd.choice([(150, 14, 12), (178, 22, 18), (120, 8, 8), (200, 30, 24)])
            ps.append((delay, HEIGHT * zf, math.cos(ang) * v, math.sin(ang) * v * .6, rnd.uniform(60, 260) / 2,
                       rnd.choice((1, 2, 2, 3)), col))

    def at(t):
        out = []
        for delay, z0, vx, vy, vz, size, col in ps:
            s = (t - delay) / 1000
            if s < 0:
                continue
            land = (vz + math.sqrt(vz * vz + 2 * G * z0)) / G
            s2 = min(s, land)
            z = max(0, z0 + vz * s2 - G * s2 * s2 / 2)
            out.append((vx * s2, vy * s2 - z, size + (1 if s >= land else 0), col))
        return out
    return at


def card(img, title, scale):
    im = Image.new("RGBA", (img.width, img.height + 18), SAND)
    im.alpha_composite(img, (0, 0))
    ImageDraw.Draw(im).text((6, img.height), title, font=FONT, fill=(40, 28, 18, 255))
    return im.resize((im.width * scale, im.height * scale), Image.LANCZOS) if scale != 1 else im


def clip_track(root, clip, d, pieces, hold=14, lead=6):
    """Кадры клипа: пара кадров стойки, клип, задержка на последнем; куски летят с начала смерти."""
    idle = frames(root, "idle", d)[:1] or []
    fs = frames(root, clip, d) or frames(root, CLIP_OF.get(clip, clip), d)
    if not fs:
        return []
    seq = idle * lead + fs + [fs[-1]] * (hold if clip.startswith("die") else 10 if clip.startswith("hit") else 2)
    away = AWAY.get(clip, FRONT) if d == "se" else None
    flights = fly(pieces, PIECES.get(clip, []), d, away=away) if pieces and pieces.parts else []
    blood = drops(BURSTS.get(clip, []), away=away)
    out = []
    for i, f in enumerate(seq):
        im = Image.new("RGBA", (CELL + 2 * PAD[0], CELL + PAD[1]), (0, 0, 0, 0))
        fx, fy = FOOT[0] + PAD[0], FOOT[1] + PAD[1]
        t = (i - lead) * MS - 160             # куски вылетают на 160 мс позже начала смерти (как в движке)
        flying = [r for r in (at(t) for at in flights) if r]
        if clip in POOLS and t > 250:          # лужа растекается под телом (как gore.pool)
            k = 1 - (1 - min(1.0, (t - 250) / 2500)) ** 2.2
            rr = POOLS[clip] * HEIGHT / 100 * k / 2 * 2      # в клетке гифки рост HEIGHT ≈ 100 px
            ax, ay = (math.cos(away) * HEIGHT * .38, math.sin(away) * HEIGHT * .22) if away is not None else (0, 0)
            px, py = fx + ax, fy + ay
            # рисованная лужа (assets/fx/blood, как gore.decal в движке): попадание — брызги, смерть — лужа
            dec = DECALS["splat" if clip.startswith("hit") else "pool"]
            src = dec[sum(map(ord, clip)) % len(dec)]
            dw = max(2, int(rr * 2))
            pd = src.resize((dw, max(1, round(src.height * dw / src.width))), Image.LANCZOS)
            im.alpha_composite(pd, (int(px - pd.width / 2), int(py - pd.height / 2)))
        # упавшее лежит на земле под телом (как в движке), летящее — поверх
        for x, y, p, landed in flying:
            if landed:
                im.alpha_composite(p, (int(fx + x - p.width / 2), int(fy + y - p.height / 2)))
        im.alpha_composite(f, PAD)
        dr = ImageDraw.Draw(im)
        for x, y, size, col in blood(t):
            cx, cy = fx + x, fy + y
            dr.ellipse((cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2), fill=col + (255,))
        for x, y, p, landed in flying:
            if not landed:
                im.alpha_composite(p, (int(fx + x - p.width / 2), int(fy + y - p.height / 2)))
        out.append(im)
    return out


def grid(tracks, titles, cols, scale, out):
    if not tracks:
        return
    n = max(len(t) for t in tracks)
    rows = math.ceil(len(tracks) / cols)
    w, h = (CELL + 2 * PAD[0]) * scale, (CELL + PAD[1] + 18) * scale
    pics = []
    for i in range(n):
        sheet = Image.new("RGBA", (cols * w, rows * h), SAND)
        for k, (tr, ti) in enumerate(zip(tracks, titles)):
            sheet.alpha_composite(card(tr[min(i, len(tr) - 1)], ti, scale), ((k % cols) * w, (k // cols) * h))
        pics.append(sheet.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=255))
    pics[0].save(out, save_all=True, append_images=pics[1:], duration=MS, loop=0, disposal=2)
    print(out, len(pics), "кадров")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames")
    ap.add_argument("out")
    ap.add_argument("--actor", default="mannequin")
    ap.add_argument("--dir", default="se")
    ap.add_argument("--prop-frames", help="кадры с оружием в руке (render.py --prop)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    global MS                            # шаг кадра: частота боевых клипов набора (meta.json render.py)
    meta = Path(a.frames) / "meta.json"
    if meta.exists():
        import json
        fps = json.loads(meta.read_text()).get("fps") or {}
        if fps.get("die"):
            MS = round(1000 / fps["die"])
    pieces = Pieces(a.frames, a.actor)
    d = a.dir

    def sets(names, root=a.frames):
        tr = [(clip_track(root, n, d, pieces), TITLES.get(n, n)) for n in names]
        return [t for t, _ in tr if t], [ti for t, ti in tr if t]

    deaths = ["die", "die_head", "die_arm", "die_half", "die_riddled", "die_fire", "die_explosion",
              "die_laser", "die_plasma"]
    grid(*sets(deaths), 3, 1, out / "deaths_all.gif")
    for n in deaths:                                    # каждая смерть крупно
        t, ti = sets([n])
        if t:
            grid(t, ti, 1, 2, out / f"{n}.gif")
    grid(*sets(["attack_melee", "hit", "hit_heavy", "dodge"]), 4, 2, out / "combat.gif")
    if a.prop_frames:
        t, ti = sets(["attack_ranged", "attack_melee", "idle_armed"], a.prop_frames)
        grid(t, [x + " (с пистолетом)" if x != "idle_armed" else "наготове" for x in ti], 3, 2,
             out / "armed.gif")
    grid(*sets(["die_head", "die_head_burst", "die_arm", "die_arm_burst", "die_half", "die_half_burst"]), 2, 2,
         out / "gibs.gif")
    grid(*sets(["die_side_l", "die_side_r", "die_half_burst"]), 3, 2, out / "side.gif")
    for n in ("die_head_burst", "die_arm_burst", "die_half_burst", "die_side_l", "die_side_r"):
        t, ti = sets([n])
        if t:
            grid(t, ti, 1, 2, out / f"{n}.gif")
    fid = sorted(p.name for p in Path(a.frames).iterdir() if p.name.startswith("fidget_"))
    if fid:
        grid(*sets(fid), len(fid), 2, out / "fidgets.gif")
    walk = [frames(a.frames, "walk", x) for x in ("down", "se", "right", "ne", "up")]
    walk = [w for w in walk if w]
    if walk:
        grid(walk, ["вниз", "вниз-вправо", "вправо", "вверх-вправо", "вверх"][:len(walk)], 5, 1, out / "walk.gif")


if __name__ == "__main__":
    main()
