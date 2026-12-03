"""Pack a transparent front/right/back turnaround into a native-size city animation atlas."""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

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


def build(city, key, path):
    actor = json.loads((ROOT/'data/city_art'/f'{city}.json').read_text())['cast'][key]
    source = Image.open(path).convert('RGBA')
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
    for i in range(3):
        part = source.crop((round(i*source.width/3),0,round((i+1)*source.width/3),source.height))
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
