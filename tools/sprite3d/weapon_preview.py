"""Гифки: герой (3D-набор) стреляет и бьёт разным оружием в игровой сцене, с эффектами боя движка.

  python3 tools/sprite3d/weapon_preview.py render pistol10,shotgun [--dirs se]   # Blender: атака + стойка
  .venv/bin/python tools/sprite3d/weapon_preview.py gif pistol10,shotgun         # сцена игры → GIF
  python3 tools/sprite3d/weapon_preview.py render all --dirs se,right; ... gif all --vs   # против второго Рида

render — tools/sprite3d/render.py по плану build_city (тот же клип атаки, что получит герой с этим оружием),
только клипы attack_* и idle_armed, одна сторона; кадры, цветокоррекция grade — в art_source/3d/hero/reed/_preview.
gif — стартовая карта игры, вместо героя — эти кадры (ступни в точке героя), выстрел от дула (render.py пишет
meta.muzzle), попадание и эффекты — настоящий движок боя (src/combat.py, src/ui/fx_styles.py); всегда попадание.
Выход: docs/previews/reed_guns/<оружие>.gif (увеличено вдвое).
"""
import glob
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
WORK = ROOT / "art_source/3d/hero/reed/_preview"
OUT = ROOT / "docs/previews/reed_guns"
OUT_VS = ROOT / "docs/previews/reed_vs"     # режим --vs: напротив — второй Рид, он ранен и убит (движок: кровь, куски)
# куда бьёт смертельный крит в --vs (combat.BODY_PARTS: 0 торс, 1 голова, 3 руки) — чтобы показать разные смерти
VS_PART = {"knife": 1, "sledge": 1, "pistol": 1, "pistol10": 1, "sniper": 1, "boathook": 3, "spear": 0}
# миг выстрела/удара в клипе, с (build_city.CONTACT, deaths.py): очередь — 5 выстрелов через 0.08 с
SHOT = {"shotgun": [.22], "sawedoff": [.22], "smg": [.22 + i * .08 for i in range(5)],
        "lmg": [.22 + i * .08 for i in range(5)],
        "assault_rifle": [.22 + i * .08 for i in range(5)], "hunting_rifle": [.45], "sniper": [.45], "flamer": [.22]}
GAME_ID = {"hunting_rifle": "rifle", "assault_rifle": "assault", "fist": "melee", "sharp_scrap": "crowbar"}
# 3D-модель (icon в items.json) → id в src/weapons.py; кулак — без модели
MELEE = {"knife": .28, "sharp_scrap": .28, "sledge": .47, "fist": .31}
THROWN = {"grenade": "grenade", "pulse_grenade": "pulse", "bottle": "molotov"}   # граната: дуга и взрыв
# метательные нож и копьё убраны 08.12 (копьё — рукопашное)
THROW_AT = .36                                                    # миг броска (build_city.CONTACT["throw"])
ORDER = ["fist", "sharp_scrap", "knife", "machete", "sledge", "boathook", "spear", "pistol",
         "pistol10", "sawedoff", "shotgun", "hunting_rifle", "smg", "assault_rifle", "sniper", "lmg",
         "laser_pistol", "flamer", "grenade", "pulse_grenade", "bottle"]   # оружие акта I: от кулака до гранат


def clips_of(w, ranged_set):
    attack = "attack_ranged" if w in ranged_set or w in THROWN else "attack_melee"
    return attack, ("idle" if w == "fist" else "idle_armed")


def render(weapons, dirs):
    sys.path.insert(0, str(HERE))
    import build_city as B
    from pack import load_cell
    spec0 = json.loads((ROOT / "data/city_art/hero.json").read_text())["cast"]["reed"]
    for w in weapons:
        t0 = time.time()
        spec = dict(spec0, weapon=w) if w != "fist" else dict(spec0)
        home, args, _, _ = B.plan("hero", "reed", spec)
        clip, idle = clips_of(w, B.RANGED)
        if w in THROWN:             # метательное и гранаты — движение броска (в игре пока выстрел)
            i = next(i for i in range(0, len(args), 2) if args[i] == "--anim" and args[i + 1].startswith(clip + "="))
            f, span = B.MIXAMO["mx_throw"]
            args[i + 1] = f"{clip}={B.LIB / 'mixamo' / (f + '.fbx')}:mx_throw@{span.format(stance=idle)}"
        common = ["--model", home / "rig.glb", "--height", B.height3d(spec)] + B.style_args(spec)
        extra = ["--prop", B.LIB / "weapons" / f"{w}.glb"] if w != "fist" else []
        raw = WORK / "raw" / w
        import shutil       # кадры прошлого рендера (клип был длиннее) иначе доклеиваются в хвост гифки
        shutil.rmtree(raw, ignore_errors=True)
        shutil.rmtree(WORK / "cells" / w, ignore_errors=True)
        B.render_parallel(common + ["--dirs", dirs, "--gore", "--fps", B.FPS] + extra, args, [clip, idle],
                          raw, 2, False)
        for p in glob.glob(f"{raw}/*/*/*.png"):         # цветокоррекция и размер — как у упаковщика (pack.py)
            q = WORK / "cells" / w / Path(p).relative_to(raw)
            q.parent.mkdir(parents=True, exist_ok=True)
            load_cell(p).save(q)
        (WORK / "cells" / w / "meta.json").write_text((raw / "meta.json").read_text())
        B.set_contact(WORK / "cells" / w / "meta.json", args)      # миг удара/выстрела — как в игровом наборе
        print(w, clip, "готово", round(time.time() - t0), "с", flush=True)


# сторона 3D-кадров → шаг в мире (iso.screen_dir: right = экранный восток = (1, −1)) и обратная сторона
STEP = {"right": (1, -1), "se": (1, 0), "down": (1, 1), "sw": (0, 1),
        "left": (-1, 1), "nw": (-1, 0), "up": (-1, -1), "ne": (0, -1)}
OPP = {"right": "left", "left": "right", "se": "nw", "nw": "se", "down": "up", "up": "down", "sw": "ne", "ne": "sw"}


def gif(weapons, direction="se", vs=False, tag=False):
    import random
    import tempfile
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    import pygame
    pygame.mouse.get_pos = lambda: (-50, -50)
    pygame.mouse.get_focused = lambda: True
    from src.game import Game, saveload
    from src.combat import tile_of, rect_pos_for_tile
    from src import weapon_fx
    sys.path.insert(0, str(HERE))
    from build_city import RANGED
    saveload.SAVE_DIR = tempfile.mkdtemp()
    DT = 33
    out_dir = OUT_VS if vs else OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    clock = [0]                    # падение трупа и кровь идут по get_ticks: превью — своё, кадровое время
    pygame.time.get_ticks = lambda: clock[0]
    for w in weapons:
        random.seed(3)                     # каждому оружию — чистая сцена: без крови и состояния прошлого боя
        g = Game(intro=False)
        g.player.max_hp = g.player.hp = 10 ** 6
        e = next(x for x in g.enemies if x.alive)
        e.max_hp = e.hp = 10 ** 6
        if vs:                                       # мишень — Рид из игрового набора (смерти, попадания, куски)
            from src.creature_battle import load as load_set, BLOOD
            from src.creature_motion import DIRECTIONS
            from src.entities import npc_animator
            frs = {}
            load_set(frs, "reed", DIRECTIONS)
            frs["idle"] = frs["idle_down"]
            e.anim = npc_animator(frs, getattr(g.player, "iso", None) or getattr(e.anim, "iso", None))
            if getattr(e, "type_id", None) in BLOOD:
                e.type_id = "reed"
        real = g.player.anim

        class Fake:      # кадры рендера вместо набора героя; остальное — у настоящего проигрывателя
            def __init__(self):
                self.img, self.foot, self.action, self.busy = None, (89, 141), "idle", False

            def current_frame(self, flip=False):
                return self.img

            def update(self, dt):
                pass

            def __getattr__(self, k):
                return getattr(real, k)
        ranged = w in RANGED or w in THROWN
        cells = WORK / "cells" / w
        meta = json.loads((cells / "meta.json").read_text())
        clip, idle_clip = clips_of(w, RANGED)
        load = lambda c: [pygame.image.load(p).convert_alpha() for p in sorted(glob.glob(f"{cells}/{c}/{direction}/*.png"))]
        atk, idle = load(clip), load(idle_clip)
        mz = meta.get("muzzle", {}).get(clip, {}).get(direction, [])
        fps = meta.get("fps", {}).get(clip, 30)
        hx, hy = tile_of(g.player)
        if vs:      # 08.12: строго друг напротив друга по стороне кадров, стрелок — чуть подальше; ищем чистую линию
            step = {}                    # сторона → шаг в мире — как поворачивает сама игра (face), карта может быть не изо
            for sx_ in (-1, 0, 1):
                for sy_ in (-1, 0, 1):
                    if sx_ or sy_:
                        e.anim.face(sx_, sy_)
                        step.setdefault(e.anim.direction, (sx_, sy_))
            ux, uy = step.get(direction, STEP[direction])
            k = 3 if ranged else 1
            free = lambda x, y: not g.level.is_wall(x, y)
            base = next(((hx + bx, hy + by) for r in range(12) for bx in range(-r, r + 1) for by in range(-r, r + 1)
                         if max(abs(bx), abs(by)) == r
                         and all(free(hx + bx + i * ux, hy + by + i * uy) for i in range(-1, k + 2))), (hx, hy))
            g.player.rect.topleft = rect_pos_for_tile(g.player, base)
            e.rect.topleft = rect_pos_for_tile(e, (base[0] + k * ux, base[1] + k * uy))
            e.anim.direction = OPP[direction]
        else:
            off = (4, 3) if ranged else (1, 1)
            for dx, dy in (off, (off[0], off[1] - 1), (off[0] + 1, off[1])):
                if not g.level.is_wall(hx + dx, hy + dy):
                    e.rect.topleft = rect_pos_for_tile(e, (hx + dx, hy + dy))
                    break
        g.snap_camera()
        if not g.combat.active:
            g.combat.start(player_first=True)
        g.combat.shots.clear()
        g.combat.kicks.clear()
        g.combat.floaters.clear()
        g.combat.throws.clear()
        g.combat.blasts.clear()
        fake = Fake()
        g.player.anim = fake
        gid = GAME_ID.get(w, w)
        fx = weapon_fx.for_weapon(gid)
        prof = None
        if not THROWN.get(w):                  # граната/бутылка — не оружие в руке, профиля стрельбы нет
            g.player.weapon = gid
            prof = dict(g.combat.profile(g.player))
            prof["fx"] = fx
        g.combat.hit_chance = lambda *a, **k: 1000          # для показа — всегда попадание
        tail = 40 if w in THROWN and THROWN[w] else 14          # граната летит и рвётся — подольше
        seq = [idle[i % len(idle)] for i in range(8)] + atk + [idle[i % len(idle)] for i in range(tail)]
        t_atk = 8 * DT
        t_kill = None
        if vs:                                       # два удара: ранить (попадание), потом убить критом
            gap = 14
            t_kill = (8 + len(atk) + gap) * DT
            seq = ([idle[i % len(idle)] for i in range(8)] + atk + [idle[i % len(idle)] for i in range(gap)]
                   + atk + [idle[i % len(idle)] for i in range(70)])
            phase = {"kill": False}
            g.combat.crit_chance = lambda *a, **k: 100 if phase["kill"] else 0
        c = meta.get("contact", {}).get(clip)          # из сборки (build_city.CONTACT); нет — старые числа
        if c is not None and not (ranged and w in SHOT and len(SHOT[w]) > 1):
            times = [c / 1000]
        elif c is not None:                                  # очередь: 5 выстрелов через 0.08 с от первого
            times = [c / 1000 + i * .08 for i in range(5)]
        else:
            times = [THROW_AT] if w in THROWN else SHOT.get(w, [.22]) if ranged else [MELEE.get(w, .31)]
        events = [(t_atk + s * 1000, k) for k, s in enumerate(times)]
        if t_kill is not None:
            events += [(t_kill + s * 1000, 100 + k) for k, s in enumerate(times)]
        name = f"{w}_{direction}" if tag else w
        fdir = WORK / "gif" / name
        if fdir.exists():
            for p in fdir.glob("*.png"):
                p.unlink()
        fdir.mkdir(parents=True, exist_ok=True)
        n, fired, t = 0, set(), 0
        for img in seq:
            fake.img = img
            for te, k in events:
                bomb = THROWN.get(w)
                if k in fired or t < te - DT / 2 - (g.combat.BULLET_DELAY if ranged and not bomb else 0):
                    continue
                fired.add(k)
                if k == 0:                                  # кадр первого выстрела — для листа проверки вспышки
                    (fdir / "shot.txt").write_text(str(n))
                if vs and k == 100:                         # второй удар — смертельный
                    phase["kill"] = True
                    e.hp = 1
                if vs and not e.alive:
                    continue
                part = VS_PART.get(w, 0) if vs and k >= 100 else 0
                hand = None
                if mz:                                      # дуло / кончик предмета на кадре выстрела → мир
                    fi = min(len(mz) - 1, int((te - (t_kill if k >= 100 else t_atk)) / 1000 * fps))
                    fx_, fy_ = g.cam.foot(g.player) if hasattr(g.cam, "foot") else \
                        (g.player.rect.centerx - g.cam.x, g.player.rect.bottom - g.cam.y)
                    # дуло на холсте; в мир — обратной проекцией камеры (cam.p изометрический: экранные
                    # координаты + cam.x как «мир» уносили вспышку вперёд ствола — жалоба автора 08.12)
                    hand = pygame.Vector2(g.cam.inv(fx_ - 89 + mz[fi][0], fy_ - 141 + mz[fi][1]))
                if bomb:                                    # граната/бутылка: дуга, по прилёте — взрыв движка
                    from src.combat import tile_center
                    a = hand or pygame.Vector2(g.player.rect.centerx, g.player.rect.top + 10)
                    b = pygame.Vector2(tile_center(tile_of(e)))
                    g.combat.throws.append({"from": a, "to": b, "tile": tile_of(e), "t": 0, "kind": bomb,
                                            "by": g.player, "dur": g.combat.THROW_MS + int(a.distance_to(b) * 0.4)})
                elif ranged:
                    imp = g.combat._fire_bullet(g.player, e, fx=fx, burst_i=k if len(times) > 1 else None)
                    if hand is not None:                        # как в игре: дуло от ступней (combat_ui)
                        g.combat.shots[-1]["mz"] = (mz[fi][0] - 89, mz[fi][1] - 141,
                                                    mz[fi][2] if len(mz[fi]) > 2 else None)
                        g.combat.shots[-1]["ent"] = g.player
                        g.combat.shots[-1]["own"] = True        # дуло — по показанному кадру (ниже, перед draw)
                    g.combat._resolve_hit(g.player, e, part, prof, imp)
                else:
                    g.combat._resolve_hit(g.player, e, part, prof, 0)
            j = n - 8 if n - 8 < len(atk) else n - 8 - len(atk) - (gap if vs else 0)
            if mz and 0 <= j < len(mz):             # вспышка за дулом показанного кадра (в игре — по времени клипа)
                for sh in g.combat.shots:
                    if sh.get("own"):
                        sh["mz"] = (mz[j][0] - 89, mz[j][1] - 141, mz[j][2] if len(mz[j]) > 2 else None)
            g.draw()
            scr, z = g.screen, g.zoom
            pc, ec = g.cam.p(*g.player.rect.center), g.cam.p(*e.rect.center)
            r = pygame.Rect(0, 0, 330, 230)
            r.center = (int((pc[0] + ec[0]) / 2 * z), int((pc[1] + ec[1]) / 2 * z) - 25)
            r = r.clamp(scr.get_rect())
            pygame.image.save(scr.subsurface(r), str(fdir / f"{n:03d}.png"))
            n += 1
            g.combat.update(DT)
            if vs:
                if e.alive:
                    e.update(DT)
                g.gore.update(DT)
            clock[0] += DT
            if not g.combat.active:           # бой в сцене уже кончился — гранаты двигаем сами (update выходит раньше)
                g.combat._update_throws(DT)
            t += DT
        g.player.anim = real
        import subprocess                       # в .venv нет PIL — GIF собирает системный python
        try:                                    # свой python, если в нём есть PIL (сервер), иначе системный
            import PIL  # noqa: F401
            py = sys.executable
        except ImportError:
            py = "/usr/bin/python3"
        subprocess.run([py, __file__, "assemble", name] + (["--vs"] if vs else []), check=True)
        print(w, n, "кадров, дуло:", "есть" if mz else "НЕТ", flush=True)


def sheet(weapons, dirs):
    """Лист проверки вспышки: ряд — оружие, столбец — сторона; кадр сразу после первого выстрела."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    rows = []
    for w in weapons:
        cells = []
        for d in dirs:
            fd = WORK / "gif" / f"{w}_{d}"
            if not (fd / "shot.txt").exists():
                continue
            n = int((fd / "shot.txt").read_text()) + 5          # вспышка — через BULLET_DELAY после спуска
            im = Image.open(fd / f"{n:03d}.png").convert("RGB")
            ImageDraw.Draw(im).text((4, 2), f"{w} {d}", fill=(255, 255, 255), font=font)
            cells.append(im)
        if cells:
            row = Image.new("RGB", (sum(c.width for c in cells), cells[0].height))
            x = 0
            for c in cells:
                row.paste(c, (x, 0))
                x += c.width
            rows.append(row)
    out = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    OUT_VS.mkdir(parents=True, exist_ok=True)
    out.save(OUT_VS / "_muzzle_check.png")


def assemble(w, dt=33, vs=False):
    from PIL import Image
    fr = [Image.open(p).convert("RGB") for p in sorted(glob.glob(f"{WORK}/gif/{w}/*.png"))]
    fr = [f.resize((f.width * 2, f.height * 2), Image.NEAREST) for f in fr]
    q = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in fr]
    out = OUT_VS if vs else OUT
    out.mkdir(parents=True, exist_ok=True)
    q[0].save(out / f"{w}.gif", save_all=True, append_images=q[1:], duration=dt, loop=0)


if __name__ == "__main__":
    cmd, ws = sys.argv[1], (ORDER if sys.argv[2] == "all" else sys.argv[2].split(","))
    vs = "--vs" in sys.argv          # гиф: напротив — второй Рид (ранен, убит); кадры стрелка — сторона right
    dirs = sys.argv[sys.argv.index("--dirs") + 1] if "--dirs" in sys.argv else ("right" if vs else "se")
    if cmd == "render":
        render(ws, dirs)
    elif cmd == "sheet":
        sheet(ws, dirs.split(","))
    elif cmd == "assemble":
        assemble(ws[0], vs=vs)
    else:
        ds = dirs.split(",")
        for d in ds:            # несколько сторон — гифки <оружие>_<сторона> (проверка вспышки по кругу)
            gif(ws, d, vs=vs, tag=len(ds) > 1)
