"""Двери комнат → "doors" в painted/<комната>.json: отрезок проёма в мире → прямоугольник клика в px кадра.
Створки (закрытый вид) заданы в rooms_fifteen.py с пометкой "shot"; заплатки «открыто» — поле patches, не трогаем.
Запуск: .venv/bin/python -I tools/godot/room_doors.py"""
import json
import os

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../godot/painted")
K, KY, KH = 53.03, 26.5165, 64.95
# комната: [(id, название, x0, z0, x1, z1, высота)]
DOORS = {
    "sheriffin": [("sheriff_door", "Двери участка", 24, 55.5, 26, 55.5, 2.1),
                  ("cell_w", "Дверь камеры", 29.05, 62.7, 29.95, 62.7, 2.0),
                  ("cell_e", "Дверь камеры", 34.05, 62.7, 34.95, 62.7, 2.0)],
    "clinicin": [("clinic_door", "Двери клиники", 43, 55.5, 45, 55.5, 2.1)],
    "councilin": [("council_door", "Двери совета", 62, 54.5, 64, 54.5, 2.1)],
    "storein": [("store_door", "Ворота склада", 56, 14.5, 58, 14.5, 2.1)],
    "waterin": [("water_door", "Двери насосной", 139, 32.5, 141, 32.5, 2.1),
                ("water_side", "Боковая дверь", 135.5, 29, 135.5, 30, 2.1)],
    "officein": [("office_door", "Двери конторы", 126, 64.5, 128, 64.5, 2.1),
                 ("office_side", "Боковая дверь", 122.5, 60, 122.5, 61, 2.1)],
    "lodgein": [("lodge_door", "Дверь сторожки", 138, 77.5, 140, 77.5, 2.1)],
}

# двери на невидимых стенах (север, запад) не открыть — их не видно: распахнуты навсегда, не щёлкаются.
# Новые дома — двери только в южной или восточной стене (docs/furnish/painted_pipeline.md).
ALWAYS = {"sheriff_door", "clinic_door", "council_door", "water_side", "office_side"}

for name, ds in DOORS.items():
    f = os.path.join(P, name + ".json")
    if not os.path.exists(f):
        continue
    j = json.load(open(f))
    old = {d["id"]: d for d in j.get("doors", [])}
    out = []
    for i, t, x0, z0, x1, z1, h in ds:
        gx = [(x0 - z0) * K - j["rect"][0], (x1 - z1) * K - j["rect"][0]]
        gy = [(x0 + z0) * KY - j["rect"][1], (x1 + z1) * KY - j["rect"][1]]
        hit = [round(min(gx)), round(min(gy) - h * KH), round(max(gx) - min(gx)), round(max(gy) - min(gy) + h * KH)]
        d = {"id": i, "name": t, "a": [x0, z0], "b": [x1, z1], "hit": hit}
        if "patches" in old.get(i, {}):
            d["patches"] = old[i]["patches"]
        if i in ALWAYS:
            d["always"] = True
        out.append(d)
    j["doors"] = out
    json.dump(j, open(f, "w"), ensure_ascii=False, indent=1)
    print(name, len(out))
