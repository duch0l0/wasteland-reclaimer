"""Approved Reed study: matte leather and Dale's cheek midtone, before rigging."""
from PIL import Image, ImageDraw, ImageFilter

# Face/neck and exposed forearms in the eight tightly cropped source drawings.
# Coordinates are percentages. These masks subsequently move with the cutout limbs.
SKIN = [
    [(38,9,62,18),(7,40,21,48),(78,40,91,48)],
    [(46,8,73,18),(16,44,32,52),(83,38,96,46)],
    [(55,7,85,18),(47,44,70,53)],
    [(60,9,73,17),(73,43,94,52),(10,39,23,46)],
    [(42,14,59,17),(8,42,24,49),(77,42,93,49)],
    [(22,9,36,17),(6,42,25,51),(76,39,89,45)],
    [(10,6,47,18),(31,44,54,53)],
    [(32,7,58,18),(4,39,19,46),(69,43,84,51)],
]


def matte_leather(image, row):
    w,h=image.size
    mask=Image.new("L",image.size)
    pen=ImageDraw.Draw(mask)
    for x0,y0,x1,y1 in SKIN[row]:
        pen.rounded_rectangle((x0*w/100,y0*h/100,x1*w/100,y1*h/100),
                              radius=max(1,w*.023),fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(h*.003))
    alpha=image.getchannel("A")
    inside=alpha.filter(ImageFilter.MinFilter(3))
    rgb=image.convert("RGB")
    soft=rgb.filter(ImageFilter.MedianFilter(5))
    result=rgb.copy()
    src,blur,dst=rgb.load(),soft.load(),result.load()
    coverage,skin=inside.load(),mask.load()
    for y in range(h):
        for x in range(w):
            if coverage[x,y]==0:
                continue
            r,g,b=src[x,y]
            face=skin[x,y]/255 if r-b>10 else 0
            lum=.299*r+.587*g+.114*b
            if face:
                # Chroma of the approved townsperson swatch (179,125,100).
                k=min(1.15,max(.58,lum/123))
                target=[lum+11+(v-138.3)*k for v in (179,125,100)]
                mix=face*min(1,max(0,(lum-32)/52))
            elif y>=h*.218:
                v=[.5*(s+t) for s,t in zip((r,g,b),blur[x,y])]
                l=.30*v[0]+.59*v[1]+.11*v[2]
                m=.80*l+17-10*min(1,max(0,(l-118)/72))
                chroma=1-.38*min(1,max(0,(v[0]-v[2]-8)/60))
                target=[m+(c-l)*chroma+d for c,d in zip(v,(2,1,-1))]
                mix=1
            else:
                continue
            mix*=coverage[x,y]/255
            dst[x,y]=tuple(max(0,min(255,round(s+(t-s)*mix))) for s,t in zip((r,g,b),target))
    result.putalpha(alpha)
    return result
