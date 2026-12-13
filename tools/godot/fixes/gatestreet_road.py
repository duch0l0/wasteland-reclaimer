# соединить боковую дорогу с главной (x 84..88, z 52..54): асфальт с этой же улицы. uncartoon.py вход выход зона.png
import sys,subprocess,numpy as np
exec(open(sys.argv[1]).read().split("def main()")[0])
a=load(sys.argv[2],"rgb24",3).copy()
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
gx,gy=(xx-430)/53.033,(yy+2640)/26.5165     # x-z, x+z
X,Z=(gx+gy)/2,(gy-gx)/2
def sh(dx,dz): # взять из точки (x+dx, z+dz)
    return np.roll(a,(-round((dx+dz)*26.5165),-round((dx-dz)*53.033)),(0,1))
n=noise(3)[...,0]*.05+noise(9)[...,0]*.09
ss=lambda v,w: np.clip(v/w+.5,0,1)
fl=np.clip(53.2-Z,0,1.2)**2*.7              # скругление к главной
left,right=84-fl,88+fl
inside=ss(X-left+n,.05)*ss(right-X+n,.05)
tank=(((xx-(1600+711/1.5))/(169/1.5))**2+((yy-(800+418/1.5))/(86/1.5))**2<1)|((np.abs(xx-(1600+711/1.5))<152/1.5)&(yy>800+418/1.5))
s1,s2,s3=sh(4,-1.5),sh(2.6,-3.2),sh(0,3)
k=ss(Z-53.4+n*2,.3)[...,None]; t=s1*(1-k)+s2*k
k=(ss(Z-54.3+n*2,.3)*(X<86))[...,None]; t=t*(1-k)+s3*k
m=inside*ss(Z-51.75+n*2,.25)*np.where(X<86,ss(56.2-Z,.4),ss(55+n*2-Z,.3))
m=m*(1-tank)
# тон: к асфальту боковой дороги по мере удаления от главной
ref=np.median(a[(X>84.5)&(X<86)&(Z>58)&(Z<61)],0); cur=np.median(t[(m>.9)],0); print(ref,cur)
t=t*(1+(ref/cur-1)*np.clip((Z-52)/3,0,1)[...,None])
# тень фонаря снова на асфальте
sx,sy=(xx-1600)*1.5,(yy-800)*1.5
line=291-(sx-640)*.066
w=np.clip(6-np.abs(sy-line),0,3)/3*((sx>640)&(sx<925))
t=t*(1-.38*w[...,None])
m=blur(m.astype(np.float32)[...,None],1)*(1-tank[...,None])
a=a*(1-m)+t*m
raw=lambda v:(np.clip(v,0,1)*255+.5).astype(np.uint8).tobytes()
def save(v,p): subprocess.run(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-i","-",p],input=raw(v),check=True)
save(a,sys.argv[3])
z=load(sys.argv[4],"rgb24",3); z=np.maximum(z,((X>82.5)&(X<89.5)&(Z>51)&(Z<56.6))[...,None].astype(np.float32)); save(z,sys.argv[4])
