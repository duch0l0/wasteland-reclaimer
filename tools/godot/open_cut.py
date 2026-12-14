"""«Всё открывается»: режет заплатки из правок «то же самое, но всё открыто» и заводит их в сцены.

  ~/opt/blender-5.3.0-linux-x64/5.3/python/bin/python3.13 -I tools/godot/open_cut.py
Пары godot/painted/.src/open/<комната>_{in,out}.png (вырез комнаты и его правка нейросетью, 16:9, ложатся без сдвига).
Рамки ниже — в px вида шириной 1700 (так удобно снимать с просмотра). Пишет godot/painted/<сцена>_open/<id>.png и
«patches» (двери), «shut» (закрытая дверь на фасаде, где нарисован открытый проём), «containers» в <сцена>.json.
"""
import json
import os
import subprocess

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../godot/painted/")
# комната: сцена, левый верх выреза в кадре сцены
ROOMS = {"sheriff": ("sheriffin", 0, 70), "clinic": ("clinicin", 0, 80), "council": ("councilin", 950, 535),
         "store": ("storein", 480, 300), "water": ("waterin", 830, 405), "office": ("officein", 200, 165),
         "lodge": ("lodgein", 200, 165), "saloon": ("saloon", 330, 140),
         "fifteen_cellar": ("cellars/fifteen_cellar", 0, 0), "fifteen_saloon_cellar": ("cellars/fifteen_saloon_cellar", 0, 0)}
# дверь: рамка заплатки [x0, y0, x1, y1]
DOORS = {
    "sheriff": {"sheriff_door": [896, 80, 1094, 312], "cell_w": [698, 422, 872, 592], "cell_e": [966, 554, 1126, 732]},
    "clinic": {"clinic_door": [751, 60, 931, 300]},
    "council": {"council_door": [693, 36, 906, 269]},
    "store": {"store_door": [398, 546, 591, 721]},
    "water": {"water_door": [378, 546, 657, 782], "water_side": [378, 206, 541, 447]},
    "office": {"office_door": [609, 255, 768, 392], "office_side": [655, 50, 753, 183]},
    "lodge": {"lodge_door": [573, 762, 735, 889]},
}
# контейнер: имя, рамка заплатки (None — и так открыт), куда щёлкать, точка опоры на полу, добыча
BOXES = {
    "sheriff": {
        "sheriff_guns": ("Шкаф под винтовками", [1000, 320, 1200, 458], [1040, 325, 1185, 415], [1112, 404], {"патроны": 6, "дробь": 4}),
        "sheriff_cabinet": ("Белый шкаф", [1254, 414, 1426, 562], [1292, 408, 1385, 525], [1340, 512], {"сигареты": 1, "бинт": 1}),
        "sheriff_safe": ("Сейф шерифа", [1422, 526, 1522, 632], [1470, 525, 1546, 605], [1500, 600], {"крышки": 35, "патроны": 5}),
        "sheriff_desk": ("Стол шерифа", [950, 418, 1042, 510], [905, 350, 1060, 475], [985, 462], {"спички": 1, "крышки": 6})},
    "clinic": {
        "clinic_fridge": ("Холодильник", [431, 246, 624, 394], [415, 245, 495, 385], [458, 378], {"антирадин": 1, "чистая вода": 1}),
        "clinic_sink": ("Шкафчик под раковиной", [338, 347, 456, 439], [320, 325, 395, 415], [358, 408], {"ткань": 1, "химикаты": 1}),
        "clinic_cabinet": ("Аптечный шкаф", [931, 190, 1114, 412], [945, 195, 1105, 405], [1015, 392], {"бинт": 2, "стимулятор": 1}),
        "clinic_desk": ("Стол врача", [908, 436, 1004, 536], [865, 370, 1035, 500], [945, 492], {"сигареты": 1})},
    "council": {
        "council_clock": ("Напольные часы", [1174, 346, 1256, 474], [1212, 310, 1258, 465], [1235, 456], {"пружина": 1}),
        "council_case": ("Чемодан", [228, 356, 344, 454], [262, 360, 320, 440], [290, 436], {"ткань": 1, "крышки": 4}),
        "council_ballot": ("Урна для голосования", [995, 535, 1092, 628], [1003, 575, 1062, 665], [1032, 655], {}),
        "council_desk": ("Стол секретаря", [1180, 578, 1262, 662], [1205, 570, 1360, 670], [1275, 650], {"сигареты": 1, "крышки": 5}),
        "council_boxes": ("Коробки с бумагами", [1002, 778, 1107, 871], [1008, 788, 1101, 865], [1045, 845], {"спички": 1})},
    "store": {
        "store_gate_cart": ("Верстак на колёсах", [622, 534, 832, 717], [665, 540, 805, 690], [735, 675], {"гаечный ключ": 1, "изолента": 1}),
        "store_crates": ("Ящик с консервами", [349, 245, 466, 342], [340, 255, 480, 395], [408, 388], {"консервы": 2}),
        "store_desk": ("Стол кладовщика", [608, 257, 690, 338], [560, 180, 710, 310], [640, 292], {"крышки": 8}),
        "store_army": ("Армейский ящик", [374, 392, 551, 524], [385, 405, 490, 495], [440, 482], {"ткань": 2, "верёвка": 1}),
        "store_night": ("Тумбочка сторожа", [964, 786, 1045, 848], [985, 765, 1035, 835], [1010, 826], {"сигареты": 1, "спички": 1})},
    "water": {
        "water_panel": ("Электрощит", [876, 297, 1090, 502], [945, 300, 1070, 480], [1000, 462], {"предохранитель Safe-Tec": 0, "изолента": 1}),
        "water_desk": ("Стол механика", [738, 302, 835, 463], [665, 250, 865, 415], [770, 408], {"батарейки": 1}),
        "water_boxes": ("Коробки с мелочёвкой", [1013, 638, 1175, 744], [1020, 650, 1150, 740], [1088, 772], {"пружина": 2}),
        "water_tools": ("Ящик с инструментами", None, [850, 705, 925, 780], [888, 772], {"гаечный ключ": 1})},
    "office": {
        "office_safe": ("Сейф скупщика", [1078, 264, 1192, 355], [1122, 258, 1187, 328], [1152, 322], {"крышки": 45, "револьвер .44": 0}),
        "office_desk": ("Стол скупщика", [962, 304, 1017, 370], [932, 268, 1048, 355], [990, 346], {"крышки": 7, "сигареты": 1})},
    "lodge": {
        "lodge_crate": ("Ящик у койки", [534, 668, 627, 762], [540, 680, 620, 750], [580, 746], {"ткань": 1}),
        "lodge_cabinet": ("Кухонный шкаф", [723, 658, 817, 756], [750, 662, 822, 735], [786, 728], {"консервы": 1, "вяленое мясо": 1})},
    "saloon": {
        "saloon_crates": ("Ящик с бутылками", [807, 252, 934, 358], [812, 262, 920, 375], [862, 362], {"самогон": 1}),
        "saloon_hatch": ("Люк в подпол", [694, 298, 791, 400], [698, 302, 787, 396], [745, 385], {"самогон": 1, "консервы": 1}),
        "saloon_till": ("Касса", [804, 395, 882, 489], [808, 399, 878, 470], [850, 480], {"крышки": 12}),
        "saloon_gramophone": ("Тумба с граммофоном", [1240, 530, 1321, 589], [1250, 495, 1305, 580], [1277, 574], {}),
        "saloon_yard_crate": ("Ящик у крыльца", [87, 591, 178, 657], [91, 595, 174, 653], [125, 640], {"ткань": 2})},
}
OUT = {"saloon_yard_crate"}                       # стоит снаружи — виден и на фасаде
# фасады: вырезы 640×360 коллажа ext: (комната, дверь, левый верх выреза в кадре сцены, клетка, рамка двери в px коллажа)
SHUT = [("store", "store_door", (961 - 270, 806 - 90), (0, 0), [262, 108, 378, 292]),
        ("water", "water_door", (1178 - 270, 751 - 90), (1, 0), [902, 124, 1022, 290]),
        ("office", "office_door", (1071 - 270, 445 - 90), (0, 1), [264, 484, 382, 642]),
        ("lodge", "lodge_door", (1018 - 270, 1108 - 90), (1, 1), [904, 484, 1026, 646])]


def cellar(*rows):
    """подвалы: рамки сняты с вида шириной 2000, опора — сразу в метрах карты"""
    s = lambda r: r and [round(v * .85) for v in r]  # noqa: E731
    foot = lambda x, z: [((x - z) * 53.033 + 574) * 1.25, ((x + z) * 26.5165 + 91) * 1.25]  # noqa: E731
    return {i: (name, s(r), s(hit), foot(*p), loot) for i, name, r, hit, p, loot in rows}


BOXES["fifteen_cellar"] = cellar(
    ("cellar_up", "Лестница наверх", None, [735, 85, 790, 335], (2.2, 3.0), {}),
    ("cellar_lockers", "Армейские шкафчики", [552, 198, 728, 432], [562, 208, 686, 422], (2.3, 4.8), {"ткань": 2}),
    ("cellar_tools", "Ящик с инструментами", [930, 278, 1035, 398], [945, 300, 1020, 390], (4.0, 2.2), {"лом": 1, "гаечный ключ": 1}),
    ("cellar_desk", "Стол с терминалом", [1230, 440, 1352, 560], [1160, 385, 1345, 550], (7.8, 2.4), {"сигареты": 1}),
    ("cellar_cans", "Полка с консервами", None, [1352, 385, 1515, 630], (9.75, 2.2), {"консервы": 4, "крышки": 15, "химикаты": 1, "патроны": 1}),
    ("cellar_cupboard", "Шкаф деда", [1480, 515, 1660, 692], [1522, 520, 1655, 655], (11.6, 2.3), {"патроны": 4, "крышки": 10}),
    ("cellar_crate", "Армейский ящик", [868, 698, 1032, 857], [880, 752, 1014, 845], (9.45, 8.1), {"патроны": 9, "бинт": 1, "порох": 1}),
    ("cellar_trunk", "Армейский сундук деда", [1116, 748, 1306, 947], [1134, 830, 1276, 935], (12.2, 7.65),
     {"армейский бронежилет": 1, "патроны": 20, "стимулятор": 2, "фотография": 1}))
BOXES["fifteen_saloon_cellar"] = cellar(
    ("mo_up", "Лестница наверх", None, [735, 85, 790, 335], (2.2, 3.0), {}),
    ("mo_stash", "Тайник Мо", [545, 262, 748, 452], [552, 218, 713, 435], (2.3, 4.9), {"самогон": 3, "крышки": 60, "сигареты": 2}),
    ("mo_bottles", "Ящик с бутылками", [368, 452, 482, 542], [380, 462, 470, 530], (2.3, 7.5), {"самогон": 2, "спички": 1}),
    ("mo_goods", "Готовый товар", [572, 592, 727, 737], [600, 648, 720, 727], (6.3, 8.6), {"самогон": 2}),
    ("mo_cupboard", "Шкаф с бутылками", [1480, 515, 1662, 707], [1522, 520, 1655, 690], (11.6, 2.3), {"самогон": 1}),
    ("mo_toolcrate", "Ящик", [1602, 636, 1728, 737], [1612, 645, 1720, 733], (12.7, 2.4), {"лом": 1, "химикаты": 1, "консервы": 1, "таблетки для очистки воды": 1}),
    ("mo_empties", "Пустая тара", [1383, 732, 1562, 842], [1395, 752, 1510, 837], (12.6, 4.9), {}),
    ("mo_tess", "Чемоданчик Тесс", [1168, 772, 1258, 852], [1185, 782, 1252, 842], (11.35, 6.5), {"крышки": 12, "патроны": 2, "отмычка": 1, "вяленое мясо": 1}))
# люки и лестницы: куда ведут и где герой окажется (метры карты)
LINKS = {"cellar_up": {"scene": "fifteen", "start": [8.5, 33.5]}, "mo_up": {"scene": "fifteen", "start": [54.1, 27.8]},
         "saloon_hatch": {"scene": "cellars/fifteen_saloon_cellar", "start": [2.9, 3.4]}}


def load(p, size=None):
    q = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.split(",")
    w, h = size or (int(q[0]), int(q[1]))
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p, "-vf", f"scale={w}:{h}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(h, w, 3).astype(np.float32) / 255


def box(a, r):
    a = np.pad(a, [(r, r), (r, r)] + [(0, 0)] * (a.ndim - 2), mode="edge")
    for ax in (0, 1):
        a = sum(np.roll(a, d, ax) for d in range(-r, r + 1)) / (2 * r + 1)
    return a[r:-r, r:-r]


def big(m):
    """мелкие острова вдали от вещи — дрожь нейросети (у ящика салуна остался обрывок старой стены), их не берём"""
    lab, n = np.zeros(m.shape, int), [0]
    for y, x in zip(*np.nonzero(m)):
        if lab[y, x]:
            continue
        n.append(0)
        st = [(y, x)]
        lab[y, x] = len(n) - 1
        while st:
            v, u = st.pop()
            n[-1] += 1
            for p in ((v + 1, u), (v - 1, u), (v, u + 1), (v, u - 1)):
                if 0 <= p[0] < m.shape[0] and 0 <= p[1] < m.shape[1] and m[p] and not lab[p]:
                    lab[p] = len(n) - 1
                    st.append(p)
    return m & (np.array(n)[lab] > max(n) * .1)


def cut(a, b, r, path):
    """RGBA: видно только то, что правка изменила; края рамки сведены в ноль"""
    x0, y0, x1, y1 = r
    a, b = a[y0:y1, x0:x1], b[y0:y1, x0:x1]
    d = np.abs(box(a, 1) - box(b, 1)).max(-1)
    m = box((d > .055).astype(np.float32), 2) > .3
    m = box(m.astype(np.float32), 4) > .05                      # с запасом
    m = big(m)
    al = np.clip(box(m.astype(np.float32), 3) * 1.15, 0, 1)
    h, w = al.shape
    e = np.minimum.reduce([np.broadcast_to(np.arange(w), (h, w)), np.broadcast_to(np.arange(w)[::-1], (h, w)),
                           np.broadcast_to(np.arange(h)[:, None], (h, w)), np.broadcast_to(np.arange(h)[::-1, None], (h, w))])
    al = al * np.clip(e / 4, 0, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    o = (np.dstack([b, al]).clip(0, 1) * 255 + .5).astype(np.uint8)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-i", "-", path], input=o.tobytes(), check=True)


def main():
    pics = {}
    for room, (scene, ox, oy) in ROOMS.items():
        src = "office" if room == "lodge" else room
        if src not in pics:
            a = load(ROOT + f".src/open/{src}_in.png")
            pics[src] = a, load(ROOT + f".src/open/{src}_out.png", a.shape[1::-1])
        a, b = pics[src]
        k = a.shape[1] / 1700
        px = lambda r: [round(v * k) for v in r]  # noqa: E731
        f = ROOT + scene + ".json"
        j = json.load(open(f))
        if "rect" in j:
            gx, gy = j["rect"][:2]
        else:                                       # кадр по камере: центр в клетке at
            x, z = j["at"][0] + .5, j["at"][1] + .5
            gx, gy = (x - z) * 53.033 - j["size"][0] / 2, (x + z) * 26.5165 - j["size"][1] / 2
        doors = {d["id"]: d for d in j.get("doors", [])}
        for i, r in DOORS.get(room, {}).items():
            r = px(r)
            n = f"{scene}_open/{i}.png"
            cut(a, b, r, ROOT + n)
            doors[i]["patches"] = {"int": [n, r[0] + ox, r[1] + oy], "bare": [n, r[0] + ox, r[1] + oy]}
        cs = []
        for i, (name, r, hit, foot, loot) in BOXES.get(room, {}).items():
            h, p = px(hit), px(foot)
            u, v = (gx + ox + p[0]) / 53.033, (gy + oy + p[1]) / 26.5165
            c = {"id": i, "name": name, "pos": [round((u + v) / 2, 2), round((v - u) / 2, 2)],
                 "hit": [h[0] + ox, h[1] + oy, h[2] - h[0], h[3] - h[1]]}
            if r:
                r = px(r)
                c["open"] = f"{os.path.basename(scene)}_open/{i}.png"
                c["patch"] = [r[0] + ox, r[1] + oy]
                cut(a, b, r, os.path.join(os.path.dirname(f), c["open"]))
            if i in OUT:
                c["out"] = True
            c["loot"] = {n: q for n, q in loot.items() if q}
            if i in LINKS:
                c["to"] = LINKS[i]
                c["loot"] = {}
            cs.append(c)
        j["containers"] = [c for c in cs if c]
        for q, i, at, cell, r in SHUT:
            if q != room:
                continue
            if "ext" not in pics:
                e = load(ROOT + ".src/open/ext_in.png")
                pics["ext"] = e, load(ROOT + ".src/open/ext_out.png", e.shape[1::-1])
            n = f"{scene}_open/{i}_shut.png"
            cut(*pics["ext"], r, ROOT + n)
            doors[i]["shut"] = [n, at[0] + r[0] - cell[0] * 640, at[1] + r[1] - cell[1] * 360]
        json.dump(j, open(f, "w"), ensure_ascii=False, indent=1)
        print(scene, "дверей", len(DOORS.get(room, {})), "контейнеров", len(cs), [(c["id"], c["pos"]) for c in cs])


main()
