"""
Wasteland Reclaimer — прототип 2D RPG в духе Fallout 2: исследование в
реальном времени, пошаговый бой с ОД и прицельными ударами, перки,
торговля, квесты с несколькими решениями, карта мира и случайные встречи.

Запуск:  python main.py   (нужен pygame-ce, см. README.md)
Сборка exe: см. README.md, раздел «Сборка».
Код игры — в src/ (где что лежит — см. src/game/__init__.py и README.md).
"""
import os
import sys

if getattr(sys, "frozen", False):
    # собранный exe (PyInstaller): данные игры распакованы во временную папку,
    # а сохранения — рядом с самим exe, чтобы не пропадали
    BASE_DIR = sys._MEIPASS
    USER_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    USER_DIR = BASE_DIR
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)  # относительные пути к assets/ и data/ работают при запуске из любой папки

from src.game import Game, saveload  # noqa: E402 — импорт после chdir: модули читают data/ при загрузке

saveload.SAVE_DIR = os.path.join(USER_DIR, "saves")


def smoke():
    """Проверка сборки без участия человека (--smoke): город, кадры, сохранение, карта мира, окна."""
    import tempfile
    saveload.SAVE_DIR = tempfile.mkdtemp()   # быстрое сохранение и настройки игрока в saves/ не трогаем
    g = Game(intro=False)
    for _ in range(120):
        g.update(16)
        g.draw()
    g.quick_save()
    g.go_world_map()                     # карта мира, меню, терминал, журнал — всё рисуется
    g.draw()
    g.open_menu("pause")
    g.draw()
    g.close_menu()
    g.enter_location("ruins")
    g.open_terminal("grandpa")
    g.draw()
    g.close_terminal()
    g.journal_open = True
    g.draw()
    ok = os.path.isfile(os.path.join(saveload.SAVE_DIR, "quick.json"))
    print("SMOKE OK" if ok else "SMOKE FAIL", g.loc.name, len(g.level.objects), saveload.SAVE_DIR)
    sys.exit(0 if ok else 1)


def spawn_mannequin(game, folder):
    """Отладка tools/sprite3d: набор painted_clips из папки folder — житель рядом с героем.
    Если в наборе есть боевые клипы — Shift+клик по нему: отстреливается (роль brawler), умирает
    крит-смертями, разлетается кусками (*_parts.png / *_halves.png из pieces.py)."""
    from pathlib import Path
    from src import creature_battle
    from src.creature_motion import DIRECTIONS
    from src.entities import NPC
    from src.game import crime
    from src import settings as S
    folder = Path(folder)
    actor = next(p for p in folder.glob("*.json") if not p.stem.endswith("_meta")).stem
    creature_battle.EXTRA_DIRS[actor] = folder
    frames = {}
    creature_battle.load(frames, actor, DIRECTIONS)
    frames["idle"] = frames["idle_down"]
    crime.ROLES.setdefault("mannequin", "brawler")
    T = S.TILE
    px, py = game.player.rect.centerx // T, game.player.rect.centery // T
    for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (2, 2), (3, 1)):
        if not game.level.is_wall(px + dx, py + dy):
            break
    npc = NPC(((px + dx) * T, (py + dy) * T), frames, "mannequin", "Манекен")
    npc.stroll = 4
    game.loc.npcs.append(npc)


def main():
    if "--smoke" in sys.argv:
        smoke()
    try:
        game = Game(intro="--iso" not in sys.argv and "--loc" not in sys.argv)
        if "--hero3d" in sys.argv:   # проба: герой — новый Рид из 3D-конвейера (без слоёв брони и оружия)
            game.hero3d = True
            game.apply_view()
        if "--iso" in sys.argv:   # сразу в изометрический Барстоу
            game.menu = None
            game.slides = None
            game.merc_start()     # за наёмника Дэкса, как по квесту «Контракт на Барстоу»
        elif "--loc" in sys.argv:   # сразу в локацию для проверки карты: main.py --loc station
            i = sys.argv.index("--loc")
            game.menu = None
            game.slides = None
            game.enter_location(sys.argv[i + 1] if i + 1 < len(sys.argv) else "ruins")
        if "--mannequin" in sys.argv:   # проба 3D-конвейера: манекен гуляет рядом с героем
            spawn_mannequin(game, sys.argv[sys.argv.index("--mannequin") + 1]
                            if len(sys.argv) > sys.argv.index("--mannequin") + 1 else ".scratch/sprite3d/packed")
        game.run()
    except Exception:
        # в exe без консоли ошибку не видно — пишем её в файл рядом с игрой
        import traceback
        with open(os.path.join(USER_DIR, "crash.log"), "w", encoding="utf-8") as f:
            traceback.print_exc(file=f)
        raise


if __name__ == "__main__":
    main()
