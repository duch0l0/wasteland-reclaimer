"""Жёсткие швы мозаики: край куска непрозрачен, а под ним уже есть картина. Запуск: python3.13 -I tools/godot/seams.py [--чинить]
Чинит сам: растворяет край альфы (70 px) только там, где под ним нарисовано. Вещь, разрезанную швом, убрать сдвигом (ШИРЕ)."""
import json,os,subprocess,sys,numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'))
FIX='--чинить' in sys.argv; F=70
ШИРЕ={('market','лев'):(770,905,85)}     # (от, до, сдвиг) px куска: полбочки у левого края
P='godot/painted/'
def gray(p,w,h):
    r=subprocess.run(["ffmpeg","-loglevel","error","-i",p,"-vf",f"scale={w}:{h},format=gray","-f","rawvideo","-"],capture_output=True,check=True).stdout
    return np.frombuffer(r,np.uint8).reshape(h,w)/255
d=json.load(open(P+'fifteen.json'))
W,H=12390,6740; cov=np.zeros((H,W),np.float32)
def put(x,y,w,h): cov[max(0,y+130):y+130+h,max(0,x+5200):x+5200+w]=1
cx=lambda a,b:((a-b)*53.033,(a+b+1)*26.5165)
for s,c in (('laundry',None),('saloon',[199,0,2521,1530])):
    j=json.load(open(P+s+'.json')); w,h=j.get('size',[1600,900]); gx,gy=cx(*j['at']); x,y=round(gx-w/2),round(gy-h/2)
    c=c or [0,0,w,h]; put(x+c[0],y+c[1],c[2],c[3]); print(s,x,y,w,h)
def fix(k,side,r,t):
    v=k if side in('верх','низ') else k.T; v=v if side in('верх','лев') else v[::-1]      # v[глубина, вдоль]
    n=v.shape[1]; i=np.arange(n); e=np.clip(np.minimum(i-r[0],r[1]-1-i)/50+1,0,1)           # сила вдоль края
    rg=np.random.default_rng(1); wob=np.interp(i,np.arange(0,n+60,60),rg.uniform(0,30,len(np.arange(0,n+60,60))))
    if (t,side) in ШИРЕ:
        p,q,o=ШИРЕ[t,side]; wob=wob+o*np.clip(np.minimum(i-p,q-i)/30+1,0,1)
    u=np.clip((np.arange(v.shape[0])[:,None]-wob)/F,0,1); u=u*u*(3-2*u); v*=1-e*(1-u)
def runs(v):
    o=[];i=0
    while i<len(v):
        if v[i]:
            k=i
            while k<len(v) and v[k]: k+=1
            if k-i>15: o.append((i,k))
            i=k
        else: i+=1
    return o
for t in d['tiles']:
    j=json.load(open(P+t+'.json')); x,y,w,h=j['rect']; a=gray(P+j['alpha'],w,h); X,Y=x+5200,y+130; k=np.ones_like(a); z0=np.pad(cov,((0,0),(0,0)))[max(0,Y):Y+h,max(0,X):X+w]
    for side,al,ox,oy in (('лев',a[:,0],X-2,Y),('прав',a[:,-1],X+w+1,Y),('верх',a[0],X,Y-2),('низ',a[-1],X,Y+h+1)):
        if side in('лев','прав'):
            if not 0<=ox<W: continue
            c=cov[Y:Y+h,ox]
            for r in runs((al>.15)&(c[:h]>.5)): print(t,side,'G x',x if side=='лев' else x+w,'y',y+r[0],y+r[1]); fix(k,side,r,t)
        else:
            if not 0<=oy<H: continue
            c=cov[oy,X:X+w]
            for r in runs((al>.15)&(c>.5)): print(t,side,'G y',y if side=='верх' else y+h,'x',x+r[0],x+r[1]); fix(k,side,r,t)
    if k.min()<1 and FIX:
        under=np.ones_like(a); under[:z0.shape[0],:z0.shape[1]]=z0
        a=a*np.maximum(k,1-under); r=(a*255+.5).astype(np.uint8).tobytes()
        subprocess.run(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","gray","-s",f"{w}x{h}","-i","-",P+j['alpha']],input=r,check=True)
    if 'layers' not in j: z=cov[Y:Y+h,X:X+w]; z[:]=np.maximum(z,a)
