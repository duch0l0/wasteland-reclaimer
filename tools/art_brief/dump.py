# dump.py <out> <story_section_heading_substring|-> <build_file|-> loc1 loc2 ...
import json, re, sys, collections
R = "/home/duch/dev/wasteland_reclaimer/game_project/"
out, sec, build, locs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
L = json.load(open(R + "data/locations.json")); F = json.load(open(R + "data/folks.json"))
D = json.load(open(R + "data/dialogues.json")); E = json.load(open(R + "data/enemies.json"))
T = json.load(open(R + "data/terminals.json"))
o = open(out, "w")
w = lambda *a: print(*a, file=o)
if sec != "-":
    s = open(R + "docs/story.md").read()
    for part in re.split(r"\n(?=## )", s):
        if any(x in part.split("\n")[0] for x in sec.split("|")):
            w(part[:14000]); w("-----")
seen_en = collections.Counter()
for loc in locs:
    li = L.get(loc, {}); w(f"\n######## {loc}: {li.get('name')}  world={li.get('world_name','')}")
    try:
        m = json.load(open(R + f"data/maps/{loc}.json"))
    except Exception as e:
        w("no map", e); continue
    w(f"size {m['w']}x{m['h']} night={m.get('night')} tint={m.get('tint')}")
    w("portals:", [(p.get('to') or p.get('target'), p.get('label')) for p in m.get('portals', [])][:20])
    en = collections.Counter(e[0] for e in m.get('enemies', [])); seen_en.update(en); w("enemies:", dict(en))
    w("containers:", sorted({c.get('name') for c in m.get('containers', [])})[:60])
    for t in m.get('terminals', []):
        tid = t.get('id'); k_ = tid.split(":")[-1]; td = T["terminals"].get(k_) or T["docs"].get(k_)
        w("terminal:", tid, (json.dumps(td, ensure_ascii=False)[:700] if td else ''))
    for f in F.get(loc, []):
        w("FOLK", f["name"], "|", " ".join(f.get("bio", [])), "| мечта:", f.get("dream"), "| ищет:", f.get("seek"),
          "| слух:", (f.get("news") or [""])[0])
    for n in m.get('npcs', []):
        nid = n[0]; d = D.get(nid)
        if not d: w("NPC", nid, "(no dialogue)"); continue
        txt = []
        for k, node in d.get('nodes', {}).items():
            txt.append(f"[{k}] " + node.get('text', '').replace("\n", " "))
        j = " ".join(txt)
        w(f"NPC {nid}: {j[:1900]}")
w("\n######## ENEMY TYPES")
for k in seen_en:
    e = E.get(k, {}); w(k, e.get('name'), 'lvl', e.get('level'), '|', e.get('hit_verb'), '|', e.get('note', ''))
if build != "-":
    w("\n######## BUILD COMMENTS", build)
    for line in open(R + build):
        st = line.strip()
        if st.startswith("#") and len(st) > 12 and not st.startswith("#!") and not any(
                x in st for x in ("клетк", "place", "dy=", "BFS", "audit", "аудит", "furnish", "helper", "помощник")):
            w(st[:220])
o.close()
import os; print(out, os.path.getsize(out))
