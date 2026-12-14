"""Кусок camper: тон песка у левого края зоны подтянуть к готовой картине (шов x≈492), убрать повтор кучки кирпичей.
Запуск: .venv/bin/python -I tools/godot/fixes/camper_fix.py (из корня проекта)."""
import pygame
P = "godot/painted/.src/camper_"
im = pygame.image.load(P + "out.png")
X, Y0, Y1, STEP, FADE = 492, 300, 1200, 50, 420


def mean(x, y, w, h):
    c = pygame.transform.average_color(im, (x, y, w, h))
    return c[:3]


d = []
for y in range(Y0, Y1, STEP):
    a, b = mean(X - 60, y, 45, STEP), mean(X + 15, y, 45, STEP)
    d.append([max(-22, min(22, a[i] - b[i])) for i in range(3)])
d = [[sum(d[k][i] for k in range(max(0, j - 2), min(len(d), j + 3))) / len(range(max(0, j - 2), min(len(d), j + 3))) for i in range(3)] for j in range(len(d))]
print([tuple(round(v) for v in q) for q in d])
for y in range(Y0, Y1):
    t = (y - Y0) / STEP - .5
    j = max(0, min(len(d) - 2, int(t)))
    f = max(0, min(1, t - j))
    e = min(1, (y - Y0) / 120, (Y1 - y) / 120)
    for x in range(X - 8, X + FADE):
        k = e * (min(1, (x - X + 8) / 16) if x < X + 8 else (1 - (x - X - 8) / (FADE - 8)))
        c = im.get_at((x, y))
        im.set_at((x, y), tuple(max(0, min(255, round(c[i] + (d[j][i] * (1 - f) + d[j + 1][i] * f) * k))) for i in range(3)))
src = im.copy()
cx, cy, rx, ry, dx, dy = 2400, 208, 85, 50, -190, 20
for y in range(cy - ry, cy + ry):
    for x in range(cx - rx, cx + rx):
        q = (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) ** .5
        if q < 1:
            t = min(1, (1 - q) / .3)
            a, b = im.get_at((x, y)), src.get_at((x + dx, y + dy))
            im.set_at((x, y), tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3)))
pygame.image.save(im, P + "fix.png")
