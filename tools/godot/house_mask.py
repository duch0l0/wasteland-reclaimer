"""Маски домов (силуэт с крышей) для кадра комнат.  house_mask.py X,Y,W,H имя=ВЫВЕСКА …  → godot/painted/.src/<имя>_hard.png, <имя>_soft.png
имя@"x,y x,y …" — контур в px кадра, обведённый по нарисованной крыше: когда каркас шире картины и задевает соседний дом."""
import os
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mosaic  # noqa: E402
import mosaic_tile as T  # noqa: E402
import pygame  # noqa: E402

R = 10
x, y, w, h = map(int, sys.argv[1].split(","))
ax, az = (round(v) for v in mosaic.at_of(x + w / 2, y + h / 2))
cx, cy = mosaic.g(ax + .5, az + .5)
W, H = (int(v + 2 * abs(d) + 9) // 2 * 2 for v, d in ((w, cx - x - w / 2), (h, cy - y - h / 2)))
def save(name, out):
    pygame.image.save(out, os.path.join(T.SRC, name + "_hard.png"))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(T.SRC, name + "_hard.png"), "-vf", "format=gray,gblur=sigma=2.5",
                    os.path.join(T.SRC, name + "_soft.png")], check=True)
    print("маска:", name)


for a in sys.argv[2:]:
    if "@" in a:
        name, pts = a.split("@", 1)
        out = pygame.Surface((w, h))
        pygame.draw.polygon(out, (255, 255, 255), [tuple(map(float, q.split(","))) for q in pts.split()])
        save(name, out)
        continue
    name, sign = a.split("=", 1)
    with tempfile.TemporaryDirectory() as tmp:
        f = os.path.join(tmp, "m.png")
        T.godot(f"--shot={f}", f"--at={ax},{az}", f"--zoom={H / mosaic.K}", f"--shotsize={W}x{H}", "--noactors", f"--maskshot={sign}", "--maskhouse", "--hardmask")
        s = pygame.image.load(f).subsurface((round(x - (cx - W / 2)), round(y - (cy - H / 2)), w, h))
    # крыша на картине чуть шире каркаса: без запаса R её кромка висела бы в воздухе, когда крыша гаснет
    m = pygame.mask.from_threshold(s, (255, 255, 255), (90, 90, 90)).to_surface(setcolor=(255, 255, 255), unsetcolor=(0, 0, 0))
    m.set_colorkey((0, 0, 0))
    out = pygame.Surface((w, h))
    for dx in range(-R, R + 1, 2):
        for dy in range(-R, R + 1, 2):
            if dx * dx + dy * dy <= R * R:
                out.blit(m, (dx, dy))
    save(name, out)
