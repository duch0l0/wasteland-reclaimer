"""Compile directional paintings and shared playback timings into native game PNGs."""
import argparse
import json
import math
from pathlib import Path
from statistics import median

from PIL import Image, ImageFilter, ImageOps

from build_creature_combat import register

ROOT = Path(__file__).resolve().parents[1]
def read_rows(path, cols, rows):
    sheet = Image.open(path).convert("RGBA")
    alpha = sheet.getchannel("A")
    # Some source sheets contain a translucent white matte outside the artwork.
    threshold = 175 if alpha.getextrema()[0] > 45 else 42
    sheet.putalpha(alpha.point(lambda v: max(0,min(255,(v-threshold)*255/(235-threshold)))))
    return register(sheet,cols,rows)


def area(pose):
    return sum(i*n for i,n in enumerate(pose.getchannel("A").histogram()))/255


def register_pose(pose, scale):
    # Centre the mass of the torso, so a sweeping tail cannot shift the animal's feet.
    alpha = pose.getchannel("A")
    core = alpha.filter(ImageFilter.MinFilter(9))
    weights = core.resize((core.width,1),Image.Resampling.BOX).tobytes()
    cx = sum((x+.5)*w for x,w in enumerate(weights))/sum(weights) if sum(weights) else pose.width/2
    size = tuple(max(1,round(n*scale)) for n in pose.size)
    return pose.resize(size,Image.Resampling.LANCZOS),round(cx*scale)



def pack_clips(target, actor, poses, views, timing, cell, lateral_dodge):
    foot_x,foot_y = cell//2, round(cell*.7)
    (target/"combat").mkdir(parents=True,exist_ok=True)
    manifest = {}
    for action,timeline in timing.items():
        sheet = Image.new("RGBA",(cell*len(timeline),cell*8))
        for d,view in enumerate(views):
            toward = math.sin(math.pi*d/4), math.cos(math.pi*d/4)
            for i,(r,c) in enumerate(timeline):
                im,cx = poses[view.lstrip("-")][r][c]
                if view.startswith("-"):
                    im,cx = ImageOps.mirror(im), im.width-cx
                reach = lift = 0
                if action in ("attack_melee","miss","dodge") and 2 <= i <= 8:
                    reach = (0,3,9,10,7,3,1)[i-2]
                    lift = (0,2,5,4,1,0,0)[i-2]
                side = 0
                if action=="dodge":
                    if lateral_dodge:
                        side,reach = reach,0
                    else:
                        reach *= -1
                px = round(foot_x+toward[0]*reach+toward[1]*side-cx)
                py = round(foot_y+(toward[1]*reach-toward[0]*side)*.55-lift-im.height)
                if px<0 or py<0 or px+im.width>cell or py+im.height>cell:
                    raise ValueError((view,action,i,im.size,px,py))
                sheet.paste(im,(i*cell+px,d*cell+py))
        sheet.save(target/"combat"/f"{actor}_{action}.png")
        manifest[action] = [len(timeline),89-foot_x,141-foot_y,cell,cell]
    (target/f"combat/{actor}.json").write_text(json.dumps(manifest,indent=2)+"\n")
    # Keep the canonical turnaround and gait exports used by the city's art tools.
    neutral=Image.open(target/f"combat/{actor}_idle.png")
    walk=Image.open(target/f"combat/{actor}_walk.png")
    still=Image.new("RGBA",(4*179,2*179))
    gait=Image.new("RGBA",(32*179,8*179))
    for d in range(8):
        still.paste(neutral.crop((0,d*cell,cell,(d+1)*cell)),(d%4*179+89-foot_x,d//4*179+141-foot_y))
        for i in range(32):
            gait.paste(walk.crop((i*cell,d*cell,(i+1)*cell,(d+1)*cell)),(i*179+89-foot_x,d*179+141-foot_y))
    still.save(target/f"{actor}.png")
    gait.save(target/f"{actor}_walk.png")



def build(city, actor):
    if (city,actor)==("fifteen","rat"):
        from build_rat_animation import build as original_rat
        return original_rat()
    root = ROOT/"art_source/cities"/city/f"{actor}_animation"
    card = json.loads((root/"recipe.json").read_text())
    profile = json.loads((ROOT/"tools/animation_profiles"/(card["profile"]+".json")).read_text())
    view_names = card["drawn_views"]
    views = card["playback_views"]
    if len(views)!=8 or any(v.lstrip("-") not in view_names for v in views):
        raise ValueError(f"{actor}: invalid direction map")
    poses = {v: {} for v in view_names}
    for sheet_name, columns in profile["sheets"].items():
        rows = read_rows(root/(sheet_name+".png"),len(columns),len(view_names))
        for view,row in zip(view_names, rows):
            scale = math.sqrt(card["body_area"] / median(area(row[i]) for i in profile["scale_columns"][sheet_name]))
            poses[view][sheet_name] = {name:register_pose(im,scale) for name,im in zip(columns,row)}
    timing = {}
    for action,sequence in profile["actions"].items():
        timeline = []
        for hold in sequence.split():
            key, _, count = hold.partition("*")
            sheet, pose = key.split(".")
            timeline.extend([(sheet, pose)] * int(count or 1))
        timing[action] = timeline
    if len(timing["walk"])!=32:
        raise ValueError("City gait export requires 32 timing slots")
    pack_clips(ROOT/"assets/cities"/city/"actors",actor,poses,views,timing,card["cell"],profile.get("lateral_dodge",False))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("city")
    parser.add_argument("actor")
    args=parser.parse_args()
    build(args.city,args.actor)
