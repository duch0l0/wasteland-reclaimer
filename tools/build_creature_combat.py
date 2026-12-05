"""Bake first-city combat strips from registered turnaround, contact and fallen paintings."""
import json
import math
import random
import sys
from pathlib import Path
from statistics import median

from PIL import Image, ImageChops, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets/cities/fifteen/actors'
SOURCE = ROOT / 'art_source/cities/fifteen/combat'
OUT = ASSETS / 'combat'
ACTORS = ('rat', 'radroach', 'mutant', 'beetle', 'ratman')
INSECTS = ('radroach', 'beetle')
GROUND = 141
LANCZOS = Image.Resampling.LANCZOS


def resize(im, w, h):
    return im.resize((max(1, round(w)), max(1, round(h))), LANCZOS)


def cut(im, x, y, cols, rows):
    return im.crop((round(x*im.width/cols), round(y*im.height/rows),
                    round((x+1)*im.width/cols), round((y+1)*im.height/rows)))


def trim(im):
    box = im.getchannel('A').point(lambda a: 255 if a > 55 else 0).getbbox()
    return im.crop(box) if box else im


def register(sheet, columns, rows):
    # Find transparent gutters near each nominal division, excluding neighbouring silhouettes.
    alpha = sheet.getchannel('A').point(lambda a: 255 if a > 65 else 0)
    def cuts(mask, count):
        projection = mask.resize((mask.width, 1), Image.Resampling.BOX)
        return [0]+[min(range(round((i-.26)*mask.width/count), round((i+.26)*mask.width/count)),
                        key=lambda x: (projection.getpixel((x,0)), abs(x-i*mask.width/count)))
                    for i in range(1,count)]+[mask.width]
    ys = cuts(alpha.transpose(Image.Transpose.TRANSPOSE), rows)
    result = []
    for top, bottom in zip(ys, ys[1:]):
        xs = cuts(alpha.crop((0,top,sheet.width,bottom)), columns)
        result.append([trim(sheet.crop((l,top,r,bottom))) for l,r in zip(xs,xs[1:])])
    return result


def parts(actors=ACTORS):
    rows = register(Image.open(SOURCE/'parts.png').convert('RGBA'), 5, 5)
    sizes = ((16,12,28,14,10),(10,9,10,6,8),(20,30,18,48,13),(15,14,15,12,10),(15,13,27,13,52))
    for actor, row, limits in zip(ACTORS, rows, sizes):
        if actor not in actors:
            continue
        extras=[]
        if actor=='mutant':
            jaw=row[0].crop((row[0].width//4,row[0].height*2//3,row[0].width,row[0].height))
            extras=[(jaw,11),(rows[0][4].copy(),14)]
        elif actor=='ratman':
            extras=[(rows[2][4].copy(),9)]
        sheet = Image.new('RGBA',(5*64,(5+len(extras))*64))
        for index,(piece,size) in enumerate(list(zip(row,limits))+extras):
            piece = piece.copy()
            piece.thumbnail((size,size),LANCZOS)
            for phase in range(5):
                if phase == 4:
                    pose=resize(piece,piece.width,piece.height*.68)
                else:
                    pose=piece.rotate(phase*90,expand=True)
                sheet.paste(pose,(phase*64+(64-pose.width)//2,index*64+(64-pose.height)//2))
        sheet.save(OUT/f'{actor}_parts.png')


def ink(im, dark, light):
    result=ImageOps.colorize(im.convert('L'), dark, light).convert('RGBA')
    result.putalpha(im.getchannel('A'))
    return result


def frame(actor, action, direction, i, count, poses):
    idle, attack, fallen = poses
    t=i/(count-1)
    dx,dy=math.sin(direction*math.pi/4), math.cos(direction*math.pi/4)
    h=idle.height
    face=1 if dx>=0 else -1
    pulse=math.sin(math.pi*t)
    im=idle
    x=y=angle=0
    sy=sx=1
    out=Image.new('RGBA',(179,179))
    draw=ImageDraw.Draw(out)
    insect=actor in INSECTS
    if action=='run':
        stride=math.sin(math.tau*i/count)
        im=attack if stride>.15 else idle
        y=-max(2,h*.11)*max(0,stride)
        sy=1+.09*stride
        angle=-face*5*stride
    elif action in ('attack_melee','miss'):
        contact=4
        reach=min(23,max(7,h*.23))
        if i<contact:
            f=i/contact
            sy=1-.18*f
            angle=-face*9*f
            x=-dx*reach*.32*f
        elif i<count-3:
            im=attack
            f=(i-contact)/(count-3-contact)
            amplitude=(1-f)**.65
            x=dx*reach*amplitude
            y=dy*reach*.48*amplitude
            if actor in ('rat','radroach'):
                y-=reach*.65*amplitude
            if action=='miss':
                x+=face*reach*.52*math.sin(math.pi*f)
                sy-=.19*math.sin(math.pi*f)
                angle=-face*13*math.sin(math.pi*f)
                if f>.45:
                    for j in range(4):
                        px=89+x+face*(j*2+2)
                        draw.point((px,GROUND+y-j%2),fill='#b89c73')
    elif action in ('hit','hit_heavy','dodge','ricochet'):
        f=math.sin(math.pi*t)**.75
        if action=='dodge':
            x=face*f*min(17,h*.21+5)
            y=-f*(1 if actor=='mutant' else 5)
            sy=1-(.24 if actor=='mutant' else .09)*f
        elif action=='ricochet':
            x=-dx*f*2
            for j in range(5):
                a=j*1.1+2
                px=89+dx*h*.22+math.cos(a)*t*16
                py=GROUND-h*.65+math.sin(a)*t*13
                if .05<t<.8:
                    draw.line((px,py,px+math.cos(a)*4,py+math.sin(a)*4),fill='#ffdc8a')
        else:
            heavy=action=='hit_heavy'
            angle=face*f*(16 if heavy else 4)
            x=-dx*f*(12 if heavy else 3)
            y=-f*(6 if heavy else 1)
            sy=1-.11*f
            if heavy and (insect or actor=='rat') and .25<t<.76:
                im=fallen
                angle=face*14*math.sin(t*math.tau)
    else:
        variant=action.removeprefix('die_')
        p=min(1,max(0,(t-.09)/.65))
        if p<.58:
            angle=face*(32 if not insect else 15)*p
            sy=1-.47*p
            x=-dx*p*8
        else:
            im=fallen
            y=-3*abs(math.sin(p*math.pi*3))*(1-p)
            angle=face*10*(1-p)
        if variant in ('laser','plasma','explosion','squash'):
            melt=min(1,max(0,(t-.14)/.65))
            sy*=1-melt*(.89 if variant!='squash' else .76)
            sx+=melt*(.38 if variant=='plasma' else .12)
            colors={'laser':('#211b18','#8e8171'),'plasma':('#163f29','#a9fb6b'),
                    'explosion':('#301a13','#795342'),'squash':('#595627','#adb84a')}
            if melt:
                im=Image.blend(im,ink(im,*colors[variant]),melt)
            if melt>.35 and variant in ('laser','plasma','explosion'):
                rng=random.Random(545+direction)
                span=max(4,fallen.width*(.29 if variant=='laser' else .45))
                depth=max(2,span*.24)
                palette={'laser':('#39332d','#61584c','#84796b','#a99782'),
                         'plasma':('#244634','#426d3d','#73aa53','#bade74'),
                         'explosion':('#472825','#62332b','#703d31','#985840')}[variant]
                for j in range(40):
                    u,v=rng.uniform(-1,1),rng.uniform(-1,1)
                    if u*u+v*v>1: continue
                    px=89+u*span*melt
                    py=GROUND-1+v*depth-(1-abs(u))*depth*.4
                    radius=max(1,(1-abs(u))*(.13 if variant=='plasma' else .07)*span*melt)
                    draw.ellipse((px-radius,py-radius*.5,px+radius,py+radius*.5),fill=palette[j%4])
            if variant=='laser' and 0<melt<1:
                for j in range(13):
                    draw.point((89+math.sin(j*31)*im.width*.38,GROUND-j*1.2-melt*13),fill='#d7995c')
        elif variant=='fire':
            im=Image.blend(im,ink(im,'#171514','#55473a'),min(1,t*1.7))
            x+=math.sin(t*math.pi*5)*5*(1-t)
            if 0<t<.85:
                for j in range(11):
                    px=89+math.sin(j*43)*im.width*.34
                    py=GROUND-im.height*(.15+.4*abs(math.sin(j*21)))
                    length=(3+h*.15)*abs(math.sin(t*14+j))*(1-t)
                    draw.polygon([(px-2,py),(px+1,py-length),(px+3,py)],fill='#f39036')
        elif variant in ('head','arm','half','riddled') and t>.18:
            im=im.copy()
            pen=ImageDraw.Draw(im)
            w,hh=im.size
            if variant=='half':
                split=w//2
                if p>=.58:
                    # Opposite half flies independently, keeping the correct view.
                    im.paste((0,0,0,0),(split,0,w,hh))
                    for yy in range(hh):
                        if im.getpixel((split-1,yy))[3]>100:
                            im.putpixel((split-1,yy),(146,123,62,255) if insect else (104,42,37,255))
                else:
                    pen.line((split,hh*.23,split-1,hh*.78),fill='#725447',width=1)
            elif variant=='riddled':
                x+=math.sin(t*36)*4*(1-t)
                rng=random.Random(direction)
                for j in range(min(9,i)):
                    px,py=rng.uniform(.25,.75)*w,rng.uniform(.3,.72)*hh
                    if im.getpixel((int(px),int(py)))[3]>80:
                        pen.ellipse((px-1,py-1,px+1,py+1),fill='#391e17')
            else:
                # The leading end of a prone body faces along its view vector.
                px=w*(.5+(.48 if variant=='head' else -.42)*dx)
                py=hh*((.46+.40*dy) if im.size==fallen.size or insect else .20)
                rx=max(2,w*(.14 if variant=='head' else .09))
                ry=max(2,hh*(.25 if variant=='head' else .20))
                pen.ellipse((px-rx,py-ry,px+rx,py+ry),fill=(0,0,0,0))
    im=resize(im,im.width*sx,im.height*sy) if sx!=1 or sy!=1 else im
    if abs(angle)>.3:
        im=im.rotate(angle,Image.Resampling.BICUBIC,expand=True)
    out.alpha_composite(im,(round(89+x-im.width/2),round(GROUND+y-im.height)))
    return out


def build(actor):
    cast = json.loads((ROOT/"data/city_art/fifteen.json").read_text())["cast"]
    if cast[actor].get("format") == "painted_clips":
        from build_painted_actor import build as build_painted
        return build_painted("fifteen",actor)
    base=Image.open(ASSETS/f'{actor}.png').convert('RGBA')
    idle=[trim(cut(base,d%4,d//4,4,2)) for d in range(8)]
    painting=Image.open(SOURCE/f'{actor}.png').convert('RGBA')
    if painting.getchannel('A').histogram()[0] < painting.width*painting.height*.02:
        painting.putalpha(painting.getchannel('A').point(lambda a: min(255,max(0,(a-155)*4))))
    contact,fallen=register(painting,8,2)
    # A single scale across all views preserves foreshortening of prone bodies.
    for row,desired in ((contact,median(p.height for p in idle)),(fallen,median(max(p.size) for p in idle))):
        scale=desired/median((p.height if row is contact else max(p.size)) for p in row)
        for j,p in enumerate(row):
            factor=min(scale,150/p.width,132/p.height)
            row[j]=resize(p,p.width*factor,p.height*factor)
    if actor in INSECTS or actor=='ratman':
        halves=Image.new('RGBA',(5*96,8*96))
        for d,body in enumerate(fallen):
            half=body.crop((body.width//2,0,body.width,body.height))
            half.thumbnail((90,90),LANCZOS)
            for phase in range(5):
                piece=half.rotate(90*(phase%4),expand=True)
                halves.paste(piece,(phase*96+(96-piece.width)//2,d*96+(96-piece.height)//2))
        halves.save(OUT/f'{actor}_halves.png')
    counts=dict(attack_melee=16,miss=12,hit=8,hit_heavy=12,dodge=10,die=20)
    if actor in ("rat","ratman"): counts["run"]=20
    variants=['head','riddled','laser','plasma','fire','explosion']
    if actor in INSECTS or actor=='ratman': variants.append('half')
    if actor in ('mutant','ratman'): variants.append('arm')
    if actor=='radroach': variants.append('squash')
    if actor=='beetle': counts['ricochet']=8
    counts.update({'die_'+v:22 for v in variants})
    meta={}
    for action,n in counts.items():
        rows=[[frame(actor,action,d,i,n,(idle[d],contact[d],fallen[d])) for i in range(n)] for d in range(8)]
        boxes=[f.getbbox() for row in rows for f in row]
        x,y=min(b[0] for b in boxes),min(b[1] for b in boxes)
        w,h=max(b[2] for b in boxes)-x,max(b[3] for b in boxes)-y
        atlas=Image.new('RGBA',(w*n,h*8))
        for d,row in enumerate(rows):
            for i,f in enumerate(row):
                atlas.paste(f.crop((x,y,x+w,y+h)),(i*w,d*h))
        atlas.save(OUT/f'{actor}_{action}.png')
        meta[action]=[n,x,y,w,h]
    (OUT/f'{actor}.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    parts()
    for actor in sys.argv[1:] or ACTORS:
        build(actor)
