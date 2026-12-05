"""Bake the static bestiary turnarounds in document order with Pillow."""
from collections import namedtuple
from math import cos, sin, tau, pi, sqrt
from pathlib import Path
import random
import re
import sys
from PIL import Image, ImageDraw, ImageFont, ImageColor, ImageFilter
from art_brief.beasts import act1, act2, act3, act3_tail

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'art_source/bestiary'
PREVIEW = ROOT / 'docs/previews/bestiary'
IRON, WOOD, HIDE, IVORY = '#77766c', '#76553a', '#593e32', '#c2b49a'
DARK, SKIN, BRASS = '#393432', '#ba9175', '#ae8a55'
Face = namedtuple('Face', 'points normal color')


def unit(v):
    length = sqrt(sum(a*a for a in v)) or 1
    return tuple(a/length for a in v)


def cross(a,b):
    return a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]


class Figure:
    def __init__(self, key):
        self.faces = []
        self.rng = random.Random(key)

    def skin(self, rings, color):
        base = ImageColor.getrgb(color)
        for a,b in zip(rings,rings[1:]):
            for i in range(len(a)):
                j=(i+1)%len(a)
                poly=(a[i],a[j],b[j],b[i])
                u=tuple(x-y for x,y in zip(a[j],a[i]))
                v=tuple(x-y for x,y in zip(b[i],a[i]))
                normal=unit(cross(u,v))
                grain=self.rng.uniform(.91,1.08)
                self.faces.append(Face(poly,normal,tuple(k*grain for k in base)))

    def profile(self,x,y,z,levels,color,n=12):
        rings=[[(x+a*cos(i*tau/n),y+b*sin(i*tau/n),z+h) for i in range(n)] for h,a,b in levels]
        self.skin(rings,color)

    def oval(self,x,y,z,a,b,h,color,n=12):
        self.profile(x,y,z,[(h*sin(v*pi/12),max(.01,a*cos(v*pi/12)),max(.01,b*cos(v*pi/12))) for v in range(-6,7,2)],color,n)

    def box(self,x,y,z,a,b,h,color):
        levels=[(z-h,.92),(z-h+.4,1),(z+h-.4,1),(z+h,.92),(z+h+.02,.001)]
        self.skin([[(x+i*a*k,y+j*b*k,t) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]] for t,k in levels],color)

    def limb(self,p,q,a,b,color,n=8):
        axis=unit(tuple(j-i for i,j in zip(p,q)))
        side=unit(cross((0,0,1) if abs(axis[2])<.9 else (0,1,0),axis))
        up=cross(axis,side)
        rings=[]
        for t,r in [(0,a*.75),(.10,a),(.83,b),(1,b*.72),(1.001,.01)]:
            rings.append([tuple(p[k]+(q[k]-p[k])*t+r*(side[k]*cos(v*tau/n)+up[k]*sin(v*tau/n)) for k in range(3)) for v in range(n)])
        self.skin(rings,color)

    def path(self,points,r,color):
        for a,b in zip(points,points[1:]):
            self.limb(a,b,r,r,color,6)

    def hoop(self,x,y,z,a,b,color,r=.45):
        self.path([(x+a*cos(i*tau/16),y,z+b*sin(i*tau/16)) for i in range(17)],r,color)


def build(key,kind,flags,colors):
    m=Figure(key)
    o,l,box,path,prof=m.oval,m.limb,m.box,m.path,m.profile
    primary,accent,detail=(colors+[HIDE,BRASS,IRON])[:3]
    f=set(flags)
    organic=kind in ('human','ghoul','giant','rat','alien','crowd','hologram')
    if organic:
        body=primary
        skin=SKIN if kind in ('human','crowd') else primary
        if key in ('feral_marine','feral_conductor','vault12_dweller','set_guard','miner_ghoul','cooper_boss','overseer_12'):skin='#a09270'
        if 'glow' in f:skin='#aaba79'
        if 'pale' in f:skin='#c2b49c'
        if key in ('brother_job','night_procession','white_palm','palm_chef'):body='#d9d4c6'
        if key in ('jackal_roper','griz'):body='#526982'
        if key in ('groom','groom_roper','kal','slither_dicer'):body='#695344'
        if key=='mutant_flamer':skin='#798267'
        if key=='adapted':body=accent
        if key=='nova_avatar':skin=body
        wide=1.48 if kind=='giant' or 'wide' in f else .83 if 'thin' in f else 1
        shoulder=9*wide
        pants=body if 'suit' in f else '#594f44'
        for s in (-1,1):
            x=s*5.2*wide
            l((x*.85,0,37),(x,s*2.7+1,19),5*wide,3.8*wide,pants)
            l((x,s*2.7+1,19),(x*1.14,s*3-1,4),3.7*wide,2.7*wide,pants)
            o(x*1.14,s*3+1.5,3.2,3.8*wide,6,3,HIDE)
            l((x*1.14,s*3-1,5),(x*1.1,s*3,11),3.6,3.5,HIDE)
        shoulder_z=55
        chest=skin if 'bare' in f or kind=='giant' else body
        prof(0,0,0,[(31,7*wide,5),(37,8*wide,5.2),(43,7.5*wide,5),(51,10*wide,6.6),(55,shoulder+1,5.3),(58,4,3.6)],chest)
        prof(0,0,36,[(0,8.2*wide,5.5),(2,8.4*wide,5.6)],HIDE)
        box(.3,5.7,37.3,1.5,.4,.9,BRASS)
        for s in (-1,1):
            elbow=(s*(shoulder+3),1.2,43)
            hand=(s*(shoulder+2),6+(s==1)*3,34+(s==1)*3)
            l((s*shoulder,0,54),elbow,4.2*wide,3.3*wide,body if 'bare' not in f else skin)
            l(elbow,hand,3*wide,2.1*wide,skin)
            o(*hand,2.5*wide,2.4,3.3,skin)
        o(0,1,58,3.5,3.6,5,skin)
        hy=3 if kind in ('ghoul','giant','rat') else 1
        o(0,hy,65,5.2*wide,5,6.6,skin)
        o(0,hy+2,61.8,4.1*wide,3.9,3.5,skin)
        for s in (-1,1):
            o(s*2.25,hy+4.4,65,1.45,.65,.85,DARK)
            o(s*2.25,hy+4.95,65,.58,.35,.47,IVORY if 'blind' in f else '#695645')
            o(s*5*wide,hy,65,1,1.5,1.9,skin)
        o(0,hy+4.9,63.9,1.1,1.55,1.65,skin)
        l((-1.7,hy+5.25,61.5),(1.6,hy+5.3,61.4),.37,.32,HIDE)
        if kind=='human' and key not in ('boss','khan','tagar','convict','arizona_chief','brother_t'):
            o(0,hy-.5,68.4,5.25,4.9,3.5,'#c7af86' if 'blond' in f else '#59483e')
        if kind=='rat':
            o(0,7,64,4,8,3.5,skin)
            for s in (-1,1):o(s*4.8,1,69,2.4,1.1,3.5,'#b78d7e')
            path([(0,-4,34),(3,-13,27),(7,-23,14),(12,-34,5),(16,-39,6)],1.2,'#af8477')
        if kind=='alien':
            o(0,1,68,8.2,7.4,9,skin)
            for s in (-1,1):o(s*3.1,7.3,68,2.4,1.2,2,DARK)
        if 'robe' in f or 'coat' in f or 'cloak' in f or 'skirt' in f:
            hem=8 if 'robe' in f else 18
            cloth=body if key!='firstborn' else '#c6c2b0'
            prof(0,-.8,0,[(hem,11*wide,7.8),(hem+1,11*wide,7.9),(32,8.5*wide,6),(40,8.1*wide,5.9)],cloth,16)
            for s in (-1,1):l((s*6,2,56),(s*1.9,6.5,43),1.7,.6,accent if 'robe' in f else HIDE)
        if f & {'hood','mask','bandana','visor','power','helmet','cap','cowboy','chef','crown','crest','headlamp'}:
            if 'hood' in f:
                o(0,-.6,66,6.3,5.7,7.5,body)
                for s in (-1,1): l((s*4.8,3.6,68),(s*4.1,4,59),1.7,2.2,body)
            if 'mask' in f or 'bandana' in f:o(0,hy+3,62.5,4.9,3.3,2.8,detail if 'bandana' in f else DARK)
            if f & {'power','helmet','cap','cowboy','chef','crown','headlamp'}:
                hat=IVORY if 'chef' in f else BRASS if 'crown' in f else body
                if 'cowboy' in f:o(0,.3,68.4,10,8.3,1.1,HIDE)
                prof(0,hy,68,[(0,5.8,5.6),(1,6,5.9),(5 if 'chef' not in f else 11,4.4,4.5),(5.5 if 'chef' not in f else 12,.2,.2)],hat)
                if 'cap' in f:o(0,5.3,68.7,5.1,3.6,.7,hat)
                if 'headlamp' in f or 'lamp' in f:o(0,7,69,2.1,1.2,2,'#f3d982')
            if 'visor' in f:box(0,6,66,5.2,1.2,1.7,accent)
            if 'crest' in f:prof(0,.3,70,[(0,1,4.6),(5,1.8,3.6),(7,.5,2)],primary)
        if 'horns' in f:
            for s in (-1,1):
                l((s*4,2,68),(s*10,3,71),2.6,1.6,IVORY);l((s*10,3,71),(s*12,6,76),1.6,.15,IVORY)
        if 'extraarm' in f or 'triple' in f:
            l((-8,0,48),(-16,6,42),3,2.3,'#93987c');l((-16,6,42),(-18,10,48),2.3,1.8,skin)
            if 'triple' in f:
                for s in (-1,1):o(s*7,0,61+s*2,4.6,4.8,6,skin)
        if 'plate' in f or 'power' in f or 'sign' in f:
            armor=accent if 'plate' in f else body
            box(0,4.7,49,7*wide,1.8,6,armor)
            for s in (-1,1):o(s*shoulder,-.1,54.7,5.4,5.7,3.2,armor)
            for x in (-5,5):o(x,6.6,53,.65,.45,.65,BRASS)
        if f & {'tire','pelt'}:o(-shoulder,-.2,54.5,6,6.7,4.4,accent if 'pelt' in f else DARK)
        if f & {'vest','jacket','suit','apron','tie'}:
            box(0,5.6,47,5.2,.65,7,IVORY if 'apron' in f else body)
            for z in (42,46,50,53):o(.4,6.5,z,.55,.42,.55,BRASS)
            if 'tie' in f:l((0,6.4,54),(.5,7,46),1,1.25,accent)
        if 'glasses' in f:
            for s in (-1,1):m.hoop(s*2.3,6.4,65,2.1,1.6,IRON)
        if 'beard' in f:o(0,4.6,61,4,2.3,3.7,'#8e8879')
        if 'eyepatch' in f:o(-2.6,5.5,65,2.3,.8,1.6,BRASS)
        if f & {'rope','net','quiver','bag','cargo'}:
            if 'quiver' in f:
                l((-4,-5,37),(5,-7,59),3,3.2,HIDE)
                for j in range(3):l((4+j,-7,56),(7+j,-7,66+j),.4,.4,IVORY)
            elif 'bag' in f:box(-8,0,33,3,4,4,HIDE)
            else:
                for j in range(4):m.hoop(-6,-5.5-j*.4,48,5+j*.35,7+j*.4,'#a79471',.7)
        if f & {'circle','chain','teeth','pendant','badge','whistle','flower','dice','book','ribbon','tattoo','flask','bottles','grenade','cuff','scars','comb','pip','collar','chains'}:
            path([(-4,4,57),(-2.5,6,52),(0,7,50),(3,6,52),(4,4,57)],.55,BRASS)
            if 'flower' in f:
                for j in range(5):o(-5+cos(j*tau/5),6.1,54+sin(j*tau/5),1,.6,1,IVORY)
            elif 'circle' in f:m.hoop(0,7,49,2,2,IVORY)
            elif 'teeth' in f:
                for j in range(-2,3):l((j*1.5,6.5,51+abs(j)),(j*1.5,7,48+abs(j)),.85,.1,IVORY)
            else:o(0,7,49,1.5,.6,2,accent)
            if f & {'cuff','ribbon','chains'}:o(-shoulder-2,5.6,36,3.1,3,2,IVORY if 'ribbon' in f else IRON)
            if f & {'flask','bottles','grenade','dice','book'}:
                for j in (-1,1):o(j*6,4.2,35,1.9,1.9,3.1,accent)
        if 'crystal' in f or 'spores' in f:
            for j in range(17):
                x=m.rng.uniform(-12,12);y=m.rng.uniform(-4,1);z=55-abs(x)*.13+m.rng.uniform(0,3)
                l((x,y,z),(x*1.18,y,z+5),1.4,.7,accent)
                if 'spores' in f:o(x*1.18,y,z+5,2.4,2,1.3,IVORY)
        gx,gy,gz=shoulder+2,9,37
    elif kind in ('machine','walker','emplacement','drone','apparatus','wall'):
        gx,gy,gz=16,8,33
        if kind in ('apparatus','wall','emplacement','drone'):
            if kind=='emplacement':
                prof(0,0,0,[(0,15,12),(3,16,13),(6,11,9),(23,8,7),(27,12,9)],primary)
                box(0,0,31,11,8,6,primary)
                for x in (-4,4):l((x,5,31),(x,24,31),2,1.8,IRON)
                o(0,1,39,4,4,3,detail)
            elif kind=='drone':
                o(0,0,19,12,11,10,primary);o(0,9,20,6,3,6,DARK);o(0,11,20,4,1.5,4,accent)
                l((-6,-3,26),(-9,-7,41),.65,.23,IRON)
                for s in (-1,1):o(s*8,-4,13,3,4,3,DARK)
            elif kind=='wall':
                box(0,0,28,30,6,25,DARK)
                for x in (-18,0,18):
                    for z in (16,33,49):
                        box(x,7,z,8,2,7,IRON);box(x,9.3,z,6.8,.5,5.5,primary)
                for s in (-1,1):l((s*26,6,23),(s*26,18,23),2,1.8,IRON)
            else:
                box(0,0,60,15,10,4,IRON);l((0,0,60),(0,0,44),3,3,IRON)
                o(0,0,39,11,9,8,primary);o(0,7,39,4,3,4,accent)
                count=6 if 'surgical' in f else 4
                for j in range(count):
                    a=j*tau/count;xx,yy=cos(a),sin(a)
                    path([(xx*8,yy*7,39),(xx*19,yy*15,33),(xx*24,yy*18,16),(xx*19,yy*16,10+j%3)],1.5,IRON)
                    l((xx*19,yy*16,11+j%3),(xx*18,yy*17,4+j%3),1.4,.2,accent)
        else:
            heavy= 'heavy' in f or kind=='walker'
            w=15 if heavy else 10
            if 'tracks' in f or 'wheels' in f:
                for s in (-1,1):
                    box(s*8,0,5,4,11,4,DARK)
                    for j in (-6,0,6):o(s*11,j,5,1.5,2.8,2.8,IRON)
                l((0,0,7),(0,0,26),5,4,IRON)
            else:
                for s in (-1,1):
                    x=s*w*.66
                    box(x,s+2,3,4.5,6.5,2.9,DARK)
                    l((x,s,5),(x,s*3+2,17),2.8,3.4,IRON)
                    o(x,s*3+2,17,4,4,4,DARK)
                    l((x,s*3+2,19),(s*6,0,31),4.4,5,primary)
            o(0,0,31,8,6,5,IRON)
            if 'skeleton' in f:
                l((0,0,30),(0,0,51),2.5,2.8,IRON)
                for j in range(4):box(0,0,37+j*3,7+j*.4,3,1,IRON)
            else:
                prof(0,0,0,[(32,w*.7,6),(36,w,8),(47,w+2,9),(52,w,7),(54,6,5)],primary,10)
                for j in range(4):box(-3,8.6,40+j*1.6,3,.4,.4,DARK)
            for s in (-1,1):
                o(s*w,0,49,4.7,4.8,4.5,primary)
                l((s*w,0,49),(s*(w+4),2,39),2.7,2,IRON)
                o(s*(w+4),2,39,2.9,3,3,DARK)
                l((s*(w+4),2,39),(s*(w+5),7,32),3.4,2.5,primary)
                for k in (-1,1):path([(s*(w+5)+k,7,32),(s*(w+5)+k*2,9,29),(s*(w+5)+k,10,28)],.85,IRON)
            if 'school' in f:
                prof(0,-1,0,[(22,13,8),(25,12.5,8),(47,11,8),(52,10,7)],accent,14)
                o(0,.5,56,8,7.3,9,primary);o(0,-5,62,3.5,3.5,3,accent)
                for s in (-1,1):m.hoop(s*3,7.45,57.5,2.7,2.1,DARK,.62)
                l((-1,7.5,58),(1,7.5,58),.5,.5,DARK)
                box(0,7.5,44,4.1,.5,1.6,IVORY)
                l((16,8,30),(23,22,55),.9,.45,IRON);o(23,22,55,.8,.8,1.5,detail)
            else:
                o(0,0,56,7,6.1,5.8,primary)
                box(0,5.5,57,5,1.1,1.8,DARK)
                for x in ((-2.5,2.5) if 'twinlens' in f else (0,)):
                    o(x,6.8,57,2 if 'scanner' not in f else 3.6,1.2,1.7,accent)
            if 'cockpit' in f:
                box(0,7.8,48,5.5,2,5.5,DARK);o(0,9.8,50,2.7,2,3,IVORY)
            if f & {'cap','horn','shoulderpod','arc'}:
                if 'cap' in f:o(0,1,61,7.6,7,2.8,accent);o(0,6,60,5.7,3,1,DARK)
                if 'horn' in f:l((0,6,55),(0,13,54),2.1,4,IRON)
                if 'shoulderpod' in f:
                    box(-w,-1,55,5,6,5,IRON)
                    for x in (-2,2):
                        for z in (-2,2):o(-w+x,5,55+z,1.4,.4,1.4,DARK)
                if 'arc' in f:path([(-8,7,46),(-4,9,49),(-5,9,46),(1,10,50)],.65,'#a4d6ef')
            if f & {'screen','smile','ballot','badge','shield','towel','tie'}:
                box(2,8.4,45,5.4,.8,4.1,accent)
                if 'ballot' in f:box(2,9.4,46,3.4,.2,.55,DARK)
                if 'shield' in f:o(-w-5,8,38,7.2,1.5,11,detail)
                if 'smile' in f:path([(-2,7,55),(0,7.5,54),(2,7,55)],.55,DARK)
                if 'towel' in f:box(-w,1,47,2.4,5,5.3,IVORY)
    elif kind in ('dog','cattle','reptile','fish'):
        low=kind in ('reptile','fish')
        z=9 if low else 24
        girth=10 if kind=='cattle' or 'moss' in f else 7
        o(0,-2,z,girth,17,girth*.9,primary)
        o(0,8,z+1,girth*.9,9,girth,primary)
        for s in (-1,1):
            for end in (-1,1):
                y=end*10+s*2;x=s*girth*.68
                knee=(x*(1.9 if low else 1.05),y-end*2,z*.56)
                if kind=='fish':
                    l((x,y,z),(x*2.7,y-4,z-3),2,.3,accent)
                else:
                    l((x,y,z),knee,3.8,2.4,primary)
                    l(knee,(x*(2.5 if low else 1.2),y+1,2),2.3,1.35,primary)
                    o(x*(2.5 if low else 1.2),y+2,1.5,2,3,1.5,DARK)
        for side in ((-1,1) if 'twin' in f else (0,)):
            x=4.8*side
            l((0,10,z+2),(x,16,z+6),4.8,4,primary)
            o(x,17,z+7,5.2,6.2,5,primary)
            o(x,22,z+6,4.7 if low else 3.6,6,2.9,primary)
            o(x,26,z+6,3,.9,1.3,DARK)
            for s in (-1,1):
                o(x+s*3.8,20.8,z+8.8,.85,1,.85,accent if low else DARK)
                if not low:l((x+s*3.3,15,z+9),(x+s*4.4,14,z+16),2.3,.28,primary)
                if kind=='cattle':l((x+s*3,17,z+11),(x+s*8,18,z+15),1.6,.2,IVORY)
                if kind=='fish':path([(x+s*3,24,z+5),(x+s*10,28,z+6),(x+s*15,31,z+3)],.55,IVORY)
        path([(0,-15,z),(2,-24,z-3),(5,-28,z*.47),(9,-34,z*.34)],2.3 if low else 1.8,primary)
        if 'chain' in f or 'collar' in f:
            o(0,12,z+3,4.7,2.3,4.8,HIDE)
            for j in range(5):m.hoop(3+j*.6,14,z-j*2.1,1.05,1.5,IRON,.35)
        if 'cargo' in f:box(0,-2,z+8,7.3,7,4.3,HIDE)
        if low:
            for j in range(10):
                y=j*3-16
                o(sin(j)*1.6,y,z+6,1.9,2,1.5,accent)
        if 'harpoon' in f:l((6,2,z),(17,-8,z+12),.65,.5,IRON)
        if 'eggs' in f:
            for j in range(4):o(7+j*2,-9+j,2,2,2.5,2,IVORY)
    elif kind in ('crab','scorpion','roach'):
        o(0,-3,8,9,13,6,primary)
        for j in range(4):o(0,2-j*4,10,8.8-j*.4,3.3,4.6,primary)
        for s in (-1,1):
            for j in range(4):
                y=8-j*5
                path([(s*6,y,8),(s*(13+j*.55),y-2,7),(s*(17+j*.5),y-4,.7)],1.35,primary)
            if kind!='roach':
                l((s*6,7,9),(s*13,14,9),2.3,2,primary)
                o(s*13,17,9,3.9,4.8,2.9,accent if 'tyre' in f else primary)
                for k in (-1,1):l((s*13+k*2,19,9),(s*13+k*1.9,24,10.5),1.8,.28,primary)
            path([(s*3,9,10),(s*4,13,13),(s*5,15,14)],.75,primary);o(s*5,15,14,1.05,1.05,1.05,DARK)
        if kind=='scorpion':
            points=[(0,-12,9),(0,-18,13),(0,-21,20),(0,-19,27),(0,-13,30),(0,-8,28)]
            for a,b in zip(points,points[1:]):l(a,b,3,2.6,primary)
            l(points[-1],(0,-6,23),2,.1,accent)
        if 'tyre' in f:
            for j in range(12):o(8*cos(j*tau/12),-5,11+8*sin(j*tau/12),3,5.5,3,DARK)
        if 'eggs' in f or 'shells' in f:
            for j in range(16):
                x=m.rng.uniform(-6,6);y=m.rng.uniform(-12,1)
                o(x,y,13.2-abs(x)*.25,2.6,2.8,1.8,accent)
        if kind=='roach':
            for s in (-1,1):path([(s*2,9,11),(s*4,18,16),(s*6,30,18)],.55,HIDE)
    elif kind in ('fungus','plant','flesh'):
        count=28 if 'nucleus' in f or 'faces' in f else 9
        o(0,0,9,12,10,8,primary)
        for j in range(count):
            angle=j*2.4;radius=sqrt(j/count)*15
            x,y=cos(angle)*radius,sin(angle)*radius
            z=11+10*(1-j/count)
            path([(x*.45,y*.45,8),(x,y,z),(x*1.18,y*1.2,z+4)],1.45,primary)
            if kind=='fungus':
                prof(x*1.18,y*1.2,z+4,[(-.3,4,3.8),(1,4.2,4.1),(3,2.9,2.8),(4,.4,.4)],primary)
            elif kind=='flesh':
                o(x,y,z,4.6,4.3,5,primary)
                if j%3==0:
                    for s in (-1,1):o(x+s*1.3,y+3.8,z+1,.65,.5,.75,DARK)
        if kind=='plant':
            l((0,0,9),(2,0,30),3,3.8,primary)
            for s in (-1,1):
                l((2,0,30),(2+s*9,2,42),6,4,accent)
                for j in range(5):l((2+s*(3+j),1,34+j),(2+s*(1+j),2,37+j),.65,.12,IVORY)
        if 'nucleus' in f:o(0,9,13,5,4,5,accent)
        if 'pipes' in f:
            for s in (-1,1):path([(s*11,0,8),(s*18,0,11),(s*18,0,25)],2,IRON)
        if 'hands' in f:
            for s in (-1,1):l((s*7,0,12),(s*14,6,24),2.8,1.7,primary);o(s*14,6,25,2.5,1.8,3,primary)
    elif kind=='bird':
        o(0,0,13,5,10,6,primary)
        path([(0,7,15),(0,9,21),(0,12,23)],2.2,accent)
        o(0,12,23,2.8,3,3,accent);l((0,14,23),(0,18,21),1.7,.3,IVORY)
        for s in (-1,1):
            l((s*3,1,16),(s*16,-1,22),4.4,3.2,primary)
            for j in range(8):l((s*(6+j*1.5),-1,18+j*.45),(s*(12+j*2.6),-10+j*.55,16+j*.82),2.3,.3,primary)
            path([(s*2,0,9),(s*2,-1,4),(s*3,2,2)],.85,IVORY)
    elif kind=='swarm':
        for j in range(57):
            x,y,z=m.rng.gauss(0,6),m.rng.gauss(0,5),m.rng.gauss(21,8)
            o(x,y,z,.6,.85,.55,DARK,6)
            for s in (-1,1):o(x+s*.8,y-.3,z+.5,.8,.55,.3,primary,6)
    else:
        raise ValueError(kind)

    if organic or kind in ('machine','walker'):
        if 'fuel' in f:
            for s in (-1,1):
                prof(s*3.5,-8,0,[(36,2,2),(38,3.1,3.3),(53,3.2,3.3),(56,1.5,1.5)],'#b3984c')
            path([(3,-9,54),(9,-9,46),(14,-4,34),(gx,gy,gz)],.85,DARK)
        if f & {'rifle','scattergun','gun','smg','gatling','pistol','pistols','blaster','nozzle'}:
            short=bool(f & {'pistol','pistols','blaster'})
            reach=9 if short else 19
            for s in ((-1,1) if 'pistols' in f else (1,)):
                x=gx*s
                box(x,gy+4,gz+1,1.55,4,1.5,DARK)
                for j in range(3 if 'gatling' in f else 2 if 'scattergun' in f else 1):
                    l((x+j*1.2,gy+6,gz+1),(x+j*1.2,gy+reach,gz+2),1,.8,IRON)
                if not short:l((x,gy,gz+1),(x,gy-6,gz+2),1.5,2,HIDE)
        if f & {'blade','knives','shiv','cleaver','baton','pick','wrench','hammer','comb'}:
            for s in ((-1,1) if 'knives' in f else (1,)):
                tip=(s*(gx+4),gy+5,gz-9)
                l((s*gx,gy,gz),tip,.9,.9,HIDE)
                l(tip,(s*(gx+8),gy+9,gz-18),2.2,.35,IRON)
                if f & {'pick','hammer','wrench'}:box(*tip,4,.9,1.7,IRON)
        if f & {'spear','staff','lamp','lanterns'}:
            l((gx-2,gy+1,4),(gx+2,gy,67),.8,.75,WOOD)
            if 'spear' in f:l((gx+2,gy,65),(gx+2,gy,74),1.4,.15,IRON)
            if f & {'lamp','lanterns'}:box(gx+2,gy,66,2.1,2.2,3,'#e7b968')
        if 'bow' in f:
            path([(gx,gy,17),(gx+3,gy+5,28),(gx,gy+6,37),(gx-2,gy+5,47),(gx,gy,56)],.95,WOOD)
            l((gx,gy,17),(gx,gy,56),.26,.26,IVORY)
        if 'throne' in f:
            box(0,-8,35,13,2.5,19,HIDE);box(0,0,24,13,10,2,WOOD)
        if 'bike' in f:
            for y in (-15,18):
                for j in range(14):o(0,y+7*cos(j*tau/14),8+7*sin(j*tau/14),2.3,2.6,2.6,DARK)
            box(0,0,13,4,11,4,IRON);o(0,8,21,4.8,6,3.6,primary)
            path([(0,17,10),(0,16,24),(5,13,27)],1.2,IRON)
    if kind=='crowd':
        base=m.faces[:]
        for x,y in [(-16,-11),(17,-9),(-26,-25),(0,-24),(26,-26)]:
            m.faces.extend(Face(tuple((a+x,b+y,c) for a,b,c in face.points),face.normal,face.color) for face in base)
    if kind=='hologram':
        for x in (-17,17):
            for y in (-11,11):prof(x,y,0,[(0,3.5,3.5),(2,4,4),(5,1,1)],IRON)
    if 'prone' in f:
        m.faces=[Face(tuple((x,.96*z+.27*y,5+.27*z-.96*y) for x,y,z in face.points),
                     (face.normal[0],.96*face.normal[2]+.27*face.normal[1],.27*face.normal[2]-.96*face.normal[1]),face.color) for face in m.faces]
    return m


def render(m, card):
    # Project the same assembly from eight angles, keeping light in screen space.
    size=card['size']
    zoom=1.84
    if 'полтора роста' in size:zoom*=1.5
    elif 'три роста' in size:zoom*=3
    elif 'два роста' in size or 'всю стену' in size or 'весь зал' in size or 'всю камеру' in size:zoom*=2.2
    elif 'два человека' in size:zoom*=2.8
    elif 'длиной в рост' in size or 'размах в рост' in size:zoom*=1.45
    if card['id']=='grotto_lizard':zoom=6.2
    if card['id'] in ('alien','tunnel_ratman'):zoom*=.74
    if card['id']=='eyebot':zoom*=.63
    sample=2
    views=[]
    tilt=.40
    ct,st=cos(tilt),sin(tilt)
    for i in range(8):
        ca,sa=cos(i*pi/4),sin(i*pi/4)
        polys=[]
        for points,normal,color in m.faces:
            nx=normal[0]*ca+normal[1]*sa
            ny=normal[1]*ca-normal[0]*sa
            nz=normal[2]
            if ct*ny+st*nz<-.02:continue
            light=-.48*nx+.34*ny+.77*nz
            value=.73+.38*light
            tint=tuple(max(0,min(255,round(k*value+max(0,light)*warm))) for k,warm in zip(color,(14,9,4)))
            verts=[];depth=0
            for x,y,z in points:
                d=y*ca-x*sa
                verts.append(((x*ca+y*sa)*zoom*sample,(st*d-ct*z)*zoom*sample))
                depth+=ct*d+st*z
            polys.append((depth/len(points),verts,tint))
        left=min(p[0] for _,pts,_ in polys for p in pts);right=max(p[0] for _,pts,_ in polys for p in pts)
        top=min(p[1] for _,pts,_ in polys for p in pts);bottom=max(p[1] for _,pts,_ in polys for p in pts)
        half=int(max(-left,right)/sample)+3
        height=int((bottom-top)/sample)+4
        img=Image.new('RGBA',(half*2*sample,height*sample))
        d=ImageDraw.Draw(img)
        for _,pts,col in sorted(polys,key=lambda v:v[0]):
            d.polygon([(x+half*sample,y-top+sample) for x,y in pts],fill=col)
        img=img.resize((half*2,height),Image.Resampling.LANCZOS)
        views.append(img)
    width=max(179,max(v.width for v in views)+4)
    h=max(179,max(v.height for v in views)+39)
    foot=h-38
    sheet=Image.new('RGBA',(width*4,h*2))
    for i,img in enumerate(views):
        bottom=img.getbbox()[3]
        sheet.alpha_composite(img,((i%4)*width+(width-img.width)//2,(i//4)*h+foot-bottom))
    return sheet


def main():
    cards=[c for module in (act1,act2,act3) for _,_,section in module.REGIONS for c in section]
    recipes=[line.split() for line in Path(__file__).with_name('bestiary_poses.txt').read_text().splitlines() if line.strip()]
    # Four later additions to the repository brief are outside the supplied 135-card edition.
    cards=[c for c in cards if c['id'] not in {'enclave_tech','enclave_hound','enclave_turret','dev_subject'}]
    assert [c['id'] for c in cards[7:]]==[recipe[0] for recipe in recipes]
    OUT.mkdir(exist_ok=True,parents=True);PREVIEW.mkdir(exist_ok=True,parents=True)
    for card,(key,kind,*flags) in zip(cards[7:],recipes):
        if len(sys.argv)>1 and key not in sys.argv[1:]:continue
        colors=re.findall(r'#[0-9A-Fa-f]{6}',card['colors'])
        sheet=render(build(key,kind,flags,colors),card)
        sheet.save(OUT/(key+'.png'))
    if len(list(OUT.glob('*.png'))) < len(recipes):return
    gallery(cards)


def gallery(cards):
    from html import escape
    import os
    font=ImageFont.truetype('DejaVuSans.ttf',14)
    overview=None
    links=[]
    for i,card in enumerate(cards):
        key=card['id'];name=card['name']
        if i<7:
            path=(ROOT/'assets/cities/fifteen/actors' if key!='ratman_boss' else ROOT/'art_source/cities/fifteen')/(key+'.png')
        else:path=OUT/(key+'.png')
        with Image.open(path) as sheet:
            w,h=sheet.width//4,sheet.height//2
            views=[sheet.crop((j%4*w,j//4*h,(j%4+1)*w,(j//4+1)*h)) for j in range(8)]
            assert all(v.getbbox() for v in views),key
            if i>=7:
                assert len({v.tobytes() for v in views})==8,key
                assert len({v.getbbox()[3] for v in views})==1,key
            im=views[1].crop(views[1].getbbox());im.thumbnail((126,109),Image.Resampling.LANCZOS)
            p=i%20
            if p==0:overview=Image.new('RGB',(800,568),'#524e46')
            x=p%5*160;y=p//5*142
            overview.paste(im,(x+(160-im.width)//2,y+112-im.height),im)
            label=f'{i+1}. {name}'
            if font.getlength(label)>156:label=label[:18]+'…'
            ImageDraw.Draw(overview).text((x+80,y+124),label,font=font,anchor='mm',fill='#f1e4ce')
            if p==19 or i==len(cards)-1:overview.save(PREVIEW/f'page_{i//20+1:02}.jpg',quality=90)
        url=os.path.relpath(path,PREVIEW)
        links.append(f'<figure><figcaption>{i+1}. {escape(name)}</figcaption><a href="{url}"><img loading="lazy" src="{url}" alt="{escape(name)}"></a></figure>')
    (PREVIEW/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Бестиарий — восемь направлений</title><style>body{background:#393730;color:#f1e4ce;font:16px system-ui;margin:1.5em}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:1em}figure{background:#524e46;margin:0;padding:1em}img{width:100%;height:auto}figcaption{font-weight:bold}</style><h1>Бестиарий</h1><p>Верхний ряд — Ю, ЮВ, В, СВ. Нижний — С, СЗ, З, ЮЗ. Нажмите на лист, чтобы открыть PNG.</p><main>'+''.join(links)+'</main></html>',encoding='utf-8')


if __name__=='__main__':
    main()
