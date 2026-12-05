"""Pack a transparent front/right/back turnaround into a native-size city animation atlas."""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
FILTER = Image.Resampling.BICUBIC


def step(image, phase, rig, side):
    if rig == "fixed":
        return image
    w, h = image.size
    hip = {"biped": .56, "quadruped": .65, "flock": .76}[rig]
    stride = math.sin(phase)
    lift = (1 - math.cos(2 * phase)) / 2
    # Inverse mesh skews the feet in opposite phases while the torso stays continuous.
    def sample(x, y):
        leg = max(0, (y / h - hip) / (1 - hip))
        limb = max(-1, min(1, (x / w - .5) * 5))
        sway = .009 * h * stride * (1 - y / h)
        reach = (.073 if side else .019) * h * stride * leg * limb
        rise = h * (.012 * lift * (1 - leg) + .043 * leg * max(0, limb * stride))
        return x - sway - reach, y + rise

    mesh = []
    xs = sorted({round(w*t) for t in (0, .28, .5, .72, 1)})
    ys = sorted({round(h*t) for t in (0, hip, (1+hip)/2, 1)})
    for a,b in zip(xs,xs[1:]):
        for c,d in zip(ys,ys[1:]):
            quad = [v for x,y in ((a,c),(a,d),(b,d),(b,c)) for v in sample(x,y)]
            mesh.append(((a,c,b,d),quad))
    return image.transform(image.size,Image.Transform.MESH,mesh,FILTER)


def matte_views(source):
    """Extract the three poses from the original grey-background paintings."""
    rgb = source.convert("RGB")
    background = Image.new("RGB", rgb.size, rgb.getpixel((0, 0)))
    r, g, b = ImageChops.difference(rgb, background).split()
    distance = ImageChops.lighter(r, ImageChops.lighter(g, b))
    alpha = distance.point(lambda value: max(0, min(255, (value - 10) * 16)))
    source.putalpha(alpha)
    occupied, _ = alpha.getprojection()
    cuts = [0]
    for column in (1, 2):
        center = round(source.width * column / 3)
        margin = source.width // 8
        gaps = [x for x in range(center - margin, center + margin) if not occupied[x]]
        if not gaps:
            raise ValueError("No clear gutter between painted poses")
        cuts.append(min(gaps, key=lambda x: abs(x - center)))
    cuts.append(source.width)
    return [source.crop((left, 0, right, source.height)) for left, right in zip(cuts, cuts[1:])]


def build(city, key, path):
    actor = json.loads((ROOT/'data/city_art'/f'{city}.json').read_text())['cast'][key]
    if actor.get("format") == "painted_clips":
        from build_painted_actor import build as build_painted
        return build_painted(city,key)
    source = Image.open(path).convert('RGBA')
    if actor.get("format") == "turnaround8":
        target = ROOT/"assets/cities"/city/"actors"
        target.mkdir(parents=True,exist_ok=True)
        poses=[]
        for i in range(8):
            x,y=i%4,i//4
            region=(round(x*source.width/4),round(y*source.height/2),
                    round((x+1)*source.width/4),round((y+1)*source.height/2))
            pose=source.crop(region)
            bounds=pose.getchannel("A").point(lambda a: 255 if a>35 else 0).getbbox()
            if not bounds:
                raise ValueError(f"{key}: empty direction {i}")
            poses.append(pose.crop(bounds))
        heights=sorted(p.height for p in poses)
        ratio=min(actor["height"]/((heights[3]+heights[4])/2), 160/max(p.width for p in poses))
        atlas=Image.new("RGBA",(4*179,2*179))
        gait=Image.new("RGBA",(32*179,8*179))
        for i,pose in enumerate(poses):
            pose=pose.resize(tuple(max(1,round(n*ratio)) for n in pose.size),Image.Resampling.LANCZOS)
            cell=Image.new("RGBA",(179,179))
            cell.alpha_composite(pose,(89-pose.width//2,141-pose.height))
            atlas.paste(cell,(i%4*179,i//4*179))
            # Warp a close-fitting padded pose so the knee/hip bands scale with the creature.
            pad=max(3,round(pose.height*.12))
            body=ImageOps.expand(pose,border=(pad,2,pad,0),fill=(0,0,0,0))
            for j in range(32):
                moved=step(body,j*math.tau/32,actor["rig"],i not in (0,4))
                gait.paste(moved,(j*179+89-body.width//2,i*179+141-body.height))
        atlas.save(target/f"{key}.png")
        gait.save(target/f"{key}_walk.png")
        return
    if actor["kind"] == "archive":
        portrait = source.crop((0, 0, source.width//3, source.height))
        portrait = portrait.crop(portrait.getbbox())
        portrait.thumbnail((146,162),Image.Resampling.LANCZOS)
        ink = ImageOps.colorize(portrait.convert("L"), "#322b22", "#cfc3a2")
        card = Image.new("RGB",(162,180),"#c3b28e")
        ImageDraw.Draw(card).rectangle((4,4,157,175),outline="#786b53",width=2)
        card.paste(ink,((162-ink.width)//2,(180-ink.height)//2),portrait.getchannel("A"))
        out = ROOT/"assets/cities"/city/"archive"
        out.mkdir(parents=True,exist_ok=True)
        card.save(out/f"{key}.png")
        return
    height = actor['height']
    views = []
    if actor.get('format') == 'matted_turnaround':
        parts = matte_views(source)
    else:
        parts = [source.crop((round(i*source.width/3),0,round((i+1)*source.width/3),source.height))
                 for i in range(3)]
    for part in parts:
        bounds = part.getchannel('A').point(lambda a: 255 if a>28 else 0).getbbox()
        if not bounds:
            raise ValueError(f'{key}: empty view {i}')
        part = part.crop(bounds)
        views.append(part.resize((max(1,round(height*part.width/part.height)),height),Image.Resampling.LANCZOS))
    views.append(ImageOps.mirror(views[1]))
    w = max(im.width for im in views) + max(8, height//5)
    h = height + 4
    sheet = Image.new('RGBA',(10*w,4*h))
    for row,im in enumerate(views):
        still=Image.new('RGBA',(w,h))
        still.alpha_composite(im,((w-im.width)//2,h-im.height))
        sheet.paste(still,(0,row*h))
        breath=im if actor['rig']=='fixed' else im.resize((im.width,max(1,height-round(height*.009))),FILTER)
        sheet.paste(breath,(w+(w-breath.width)//2,(row+1)*h-breath.height))
        for i in range(8):
            sheet.paste(step(still,i*math.tau/8,actor['rig'],row in (1,3)),((2+i)*w,row*h))
    out=ROOT/'assets/cities'/city/'actors'
    out.mkdir(parents=True,exist_ok=True)
    sheet.save(out/f'{key}.png')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('city')
    parser.add_argument('actor')
    parser.add_argument('turnaround',type=Path,help='One row, three equal cells on transparent background.')
    args=parser.parse_args()
    build(args.city,args.actor,args.turnaround)
