"""Сюжет для Godot: разговоры, терминалы, записки и задания из общих data/*.json → godot/data/story.json.

  python3 tools/godot/story_export.py
Тексты правятся в data/dialogues.json и data/terminals.json; здесь — только кто и где стоит, где экран, чем заперт люк.
Координаты: pos, at, zone — метры карты; hit — общие px G (как rect у сцен): от рамки кадра + место на картине.
"""
import json
import os

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
rd = lambda p: json.load(open(os.path.join(R, p), encoding="utf-8"))  # noqa: E731

# сцена → жители: где ходят [x0, z0, x1, z1]
PEOPLE = {
    "fifteen": [{"id": "mo", "name": "Мо «Ведро»", "height": 143, "at": [54.6, 27.3], "zone": [53.6, 26.7, 55.4, 27.7]}],
    "fifteen_saloon_cellar": [{"id": "tess", "name": "Тесс", "height": 115, "at": [11.2, 6.9], "zone": [10.7, 6.6, 11.5, 7.3]}]}
THINGS = {
    "fifteen": [{"id": "term_grandpa", "name": "Терминал деда", "term": "grandpa", "pos": [6.2, 29.2], "hit": [-1216, 822, 84, 66]}],
    "fifteen_cellar": [{"id": "term_cellar", "name": "Терминал в погребе", "term": "amos_cellar", "pos": [7.6, 2.3], "hit": [250, 164, 66, 64]}],
    # школа: hit — от рамки кадра (-1201, -83) + место на картине ×1.0783 (картина 2720 → 2933, tools/godot/school_paint.py)
    "fifteen_school_in": [{"id": "term_school", "name": "Терминал директора", "term": "school_office", "pos": [4.4, 14.6], "hit": [-554, 402, 108, 75]},
                          {"id": "doc_drawings", "name": "Детские рисунки", "doc": "doc_kids_drawings", "pos": [18.8, 2.3], "hit": [832, 381, 140, 140]}]}
LOCKS = {
    "amos_safe": {"flag": "safe_code", "msg": "Сейф с кодовым замком: три колёсика по две цифры. Код должен быть где-то у деда."},
    "cellar_hatch": {"flag": "cellar_found", "msg": "Чугунная крышка вровень с полом — без ручки и без замка. Как открыть — знает только дед."},
    "saloon_hatch": {"flag": "mo_cellar", "msg": "Мо, не оборачиваясь: «Это мой подвал. Даже не думай»."},
    "school_janitor": {"item": "ключ-карта школы", "msg": "Железный ящик с табличкой «ЗАВХОЗ». Замок с прорезью для карты."}}
# пока не на что: торговли в Godot нет, Лен не стоит на кладбище — эти реплики прячем, чтобы не вели в тупик
HIDE = {"mo": {"debt", "debt_done"}}

talks, terms, docs, quests = {}, {}, {}, set()
D, T, Q = rd("data/dialogues.json"), rd("data/terminals.json"), rd("data/quests.json")


def effects(o):
    if isinstance(o, dict):
        if "type" in o:
            assert o["type"] in {"set_flag", "xp", "quest", "give", "take", "caps"}, f"story.gd не умеет {o['type']}"
        if o.get("type") == "quest":
            quests.add(o["id"])
        for v in o.values():
            effects(v)
    elif isinstance(o, list):
        for v in o:
            effects(v)


for ps in PEOPLE.values():
    for p in ps:
        d = json.loads(json.dumps(D[p["id"]]))
        for n in d["nodes"].values():
            n["options"] = [o for o in n["options"] if o.get("next") not in HIDE.get(p["id"], ()) and
                            not any(e["type"] == "trade" for e in o.get("effects", []))]
        talks[p["id"]] = d
for ts in THINGS.values():
    for t in ts:
        if "doc" in t:                  # записка на стене: экран с одной записью (своего окна для бумаги пока нет)
            t["term"] = "doc:" + t["doc"]
            T["terminals"][t["term"]] = {"header": [T["docs"][t["doc"]]["title"].upper()], "entries": [{"label": "Читать", "doc": t["doc"]}]}
        terms[t["term"]] = T["terminals"][t["term"]]
        for e in terms[t["term"]]["entries"]:
            if "doc" in e:
                docs[e["doc"]] = T["docs"][e["doc"]]
effects([talks, terms, docs])
out = {"_doc": "собирает tools/godot/story_export.py — руками не править", "people": PEOPLE, "things": THINGS, "locks": LOCKS, "talks": talks,
       "terms": terms, "docs": docs, "hack": T["hack_words"], "quests": {q: {k: Q[q][k] for k in ("title", "done")} for q in sorted(quests)}}
json.dump(out, open(os.path.join(R, "godot/data/story.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("разговоров", len(talks), "терминалов", len(terms), "записок", len(docs), "заданий", sorted(quests))
