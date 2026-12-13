import sys,subprocess,numpy as np
src=open(sys.argv[1]).read().split("def main()")[0]; exec(src)
a=load(sys.argv[2],"rgb24",3).copy()
yy,xx=np.mgrid[0:H,0:W]
# белые пятна на стене: копия соседней доски вдоль стены
for x0,x1,yt,yb,dx in ((1290,1392,360,475,-112),(822,950,570,718,-128),(368,430,822,958,74)):
    X0,X1=1120+x0/4,1120+x1/4; d=round(dx/4); e=-round(d/2)
    sl=-(xx-X0)*0.5
    m=((xx>=X0)&(xx<=X1)&(yy>=960+yt/4+sl)&(yy<=960+yb/4+sl)).astype(np.float32)[...,None]
    m=blur(m,1)
    a=a*(1-m)+np.roll(a,(-e,-d),(0,1))*m
# шов y=379: тон под швом подтянуть к тону над ним, затухает вниз
Y=379
def row(y0,y1):
    r=np.median(a[y0:y1],0)[None]
    return blur(np.repeat(r,3,0),1)[1] if 0 else r[0]
up,dn=row(Y-60,Y-6),row(Y+6,Y+60)
def sm(v,r=70):
    p=np.pad(v,((r,r),(0,0)),'edge'); k=np.hanning(2*r+1);k/=k.sum()
    return np.stack([np.convolve(p[:,c],k,'valid') for c in range(3)],1)
q=np.clip(sm(up)/sm(dn),0.55,1.6)[None].astype(np.float32)
fx=np.clip((np.arange(W)-1130)/60,0,1)[None,:,None]
d=np.clip(yy-Y,0,None)[...,None]
w=np.where(yy[...,None]>=Y,np.exp(-d/170.0),0)*fx
wob=noise(16)*0.10+1
a=a*(1+(q-1)*np.clip(w*wob,0,1)).astype(np.float32)
# галька и мусор с верхнего песка поверх шва, рваным краем
sh=112
src2=np.roll(a,(sh,0),(0,1))
h=np.clip(1-np.abs(yy-(Y+42))/62.0,0,1)[...,None]
m=np.clip((h+noise(9)*0.22-0.35)*4,0,1)*np.clip((np.arange(W)-1500)/40,0,1)[None,:,None]
for c,r in ((1815,120),(2030,65)):
    m=m*np.clip((np.abs(np.arange(W)-c)-r)/25,0,1)[None,:,None]
m=blur((m*(h>0)).astype(np.float32),2)
a=a*(1-m)+src2*m
n=blur((np.abs(yy-(Y-1)+noise(5)[...,0]*1.5)<6).astype(np.float32)[...,None],2)*(np.clip((np.arange(W)-1135)/20,0,1)*np.clip((np.abs(np.arange(W)-1268)-22)/8,0,1))[None,:,None]
a=a*(1-n)+np.roll(a,(22,44),(0,1))*n   # сама линия: копия вдоль дороги
subprocess.run(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-i","-",sys.argv[3]],input=(np.clip(a,0,1)*255+.5).astype(np.uint8).tobytes(),check=True)
