"""Кусок north: убрать призрак столба, обрубок столба у рынка, пёструю пачку и повтор одинаковых бурых пятен.
Штампы песка с мягким краем: (центр x, y, радиусы, сдвиг источника). Запуск: .venv/bin/python -I … (из корня проекта)."""
import pygame
P = "godot/painted/.src/north_"
im = pygame.image.load(P + "out.png")
src = im.copy()
ROOF = lambda x, y: y > 207 + (x - 680) * 0.5075 - 6 and x < 1760      # крышу склада не трогаем
for cx, cy, rx, ry, dx, dy in [(1520, 535, 250, 115, 590, -25), (1478, 360, 34, 125, -75, -38), (1580, 70, 150, 110, 730, 15),
                               (83, 281, 50, 30, 80, 38), (1408, 1362, 48, 52, -105, 0)]:
    for y in range(max(0, cy - ry), min(1530, cy + ry)):
        for x in range(max(0, cx - rx), min(2720, cx + rx)):
            d = (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) ** .5
            sx, sy = x + dx, y + dy
            if d >= 1 or ROOF(x, y) and y < 1000 and x > 600 or not (0 <= sx < 2720 and 0 <= sy < 1530):
                continue
            t = min(1, (1 - d) / .3)
            a, b = im.get_at((x, y)), src.get_at((sx, sy))
            im.set_at((x, y), tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3)))
pygame.image.save(im, P + "fix.png")
z = pygame.image.load(P + "zone.png")
z.fill((255, 255, 255), (1370, 1320, 80, 85))      # обрубок столба лежит уже в куске рынка
pygame.image.save(z, P + "zone.png")
