"""Build an isometric district from a small layout and the approved painted reference buildings."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "data/maps/fifteen_yard.json"
BUILDINGS = {"washhouse": 0, "home": 1, "radio": 2}


def build(layout):
    ref = json.loads(REFERENCE.read_text())
    w,h = layout["size"]
    ground = ref["floor"]
    out = dict(iso=True, w=w, h=h, player=layout["player"], palette=ref["palette"],
               floor=[[ground[y % 8][x % 8] for x in range(w)] for y in range(h)],
               objs=[], roofs=[], containers=[], blocked=[], sight=[],
               npcs=layout.get("npcs", []), enemies=layout.get("enemies", []),
               portals=layout.get("portals", []))
    occupied=set()
    for building in layout["buildings"]:
        idx=BUILDINGS[building["type"]]
        src=ref["roofs"][idx]
        x,y=building["at"]
        dx,dy=x-src["x0"], y-src["y0"]
        dest=dict(src,x0=x,y0=y,x1=src["x1"]+dx,y1=src["y1"]+dy)
        area={(u,v) for u in range(x,dest["x1"]+1) for v in range(y,dest["y1"]+1)}
        if occupied & area or any(not(0<=u<w and 0<=v<h) for u,v in area):
            raise ValueError(f'overlapping or out-of-bounds building at {(x,y)}')
        occupied.update(area)
        roof=len(out["roofs"])
        out["roofs"].append(dest)
        objects={}
        for j,original in enumerate(ref["objs"]):
            wall=original.get("occludes") and (original["x"], original["y"])==(src["x0"],src["y0"])
            if not (wall or original.get("roof")==idx or original.get("interior")==idx):
                continue
            obj=deepcopy(original)
            obj["x"]+=dx
            obj["y"]+=dy
            for key in ("roof","interior"):
                if key in obj:
                    obj[key]=roof
            if "entry_tile" in obj:
                u,v=obj["entry_tile"]
                obj["entry_tile"]=[u+dx,v+dy]
            objects[j]=len(out["objs"])
            out["objs"].append(obj)
        for key in ("blocked","sight"):
            out[key].extend([u+dx,v+dy] for u,v in ref[key] if (u+dx,v+dy) in area)
        for c in ref["containers"]:
            if c["obj"] in objects:
                out["containers"].append(dict(c,obj=objects[c["obj"]]))
                if "loot" in building:
                    out["containers"][-1]["loot"]=building["loot"]
    blocked=set(map(tuple,out["blocked"])) | {(o["x"],o["y"]) for o in out["objs"] if o.get("b")}
    walk_tiles=[out["player"]]+[a[1:3] for a in out["npcs"]+out["enemies"]]
    walk_tiles.extend(t for p in out["portals"] for t in p["tiles"])
    for u,v in walk_tiles:
        if not (0<=u<w and 0<=v<h) or (u,v) in blocked:
            raise ValueError(f'blocked or out-of-bounds spawn/portal at {(u,v)}')
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=build(json.loads(args.layout.read_text()))
    args.output.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n")
