"""Render Reed's modular locomotion sheets. Run with python3 tools/render_reed.py (Pillow)."""
from math import cos, sin, pi, tau, sqrt
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageChops, ImageFilter
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src import reed_motion as motion
from reed_cutout import ART, Drawing, gait

OUT = Path(__file__).resolve().parents[1] / "assets/hero/reed"
W,H = motion.CELL_SIZE
SS = 4
FOOT = motion.ANCHOR
# Local coordinates: right, forward, up. A row is one camera angle.
DIRS = ("s", "se", "e", "ne", "n", "nw", "w", "sw")
LEATHER, SEAM, TRIM = (148, 83, 54), (68, 51, 42), (177, 130, 84)
BLUE, DENIM, BOOT = (91, 128, 119), (87, 85, 78), (135, 99, 65)
SKIN, HAIR, METAL = (218, 159, 111), (61, 46, 37), (171, 183, 166)
LINEN, CANVAS = (205, 179, 137), (166, 143, 96)

# Small colour studies sampled from the jacket, shirt, trousers, boots and satchel
# in the approved illustration. Brush marks follow the mesh around every turn.
CONCEPT = OUT.parents[2] / "docs/previews/reed/painted-concept.png"
SWATCHES = {LEATHER: (591, 367, 665, 466), DENIM: (560, 902, 634, 989),
            LINEN: (444, 391, 480, 469), BOOT: (671, 1388, 719, 1460),
            CANVAS: (236, 711, 289, 785), BLUE: (401, 241, 482, 301)}


@lru_cache(maxsize=1)
def paint_tiles():
    with Image.open(CONCEPT) as art:
        return {key: art.crop(box).convert("RGB").resize((16, 8), Image.Resampling.BOX)
                for key, box in SWATCHES.items()}


def pigment(color, side, band, sides):
    if color not in SWATCHES:
        return color
    brush = paint_tiles()[color].getpixel((side * 16 // sides, band % 8))
    return tuple(round(.58 * ground + .42 * paint) for ground, paint in zip(color, brush))


class Mesh:
    def __init__(self):
        self.faces = []
        self.layer = "base"

    def rings(self, levels, color, sides=14):
        """Connect elliptical cross sections. Each section is (x,y,z,rx,ry)."""
        rings = [[(x + rx*sin(t*tau/sides), y + ry*cos(t*tau/sides), z)
                  for t in range(sides)] for x, y, z, rx, ry in levels]
        for band, (lo, hi) in enumerate(zip(rings, rings[1:])):
            for i in range(sides):
                j = (i+1) % sides
                self.faces.append((self.layer, (lo[i], hi[i], hi[j], lo[j]),
                                   pigment(color, i, band, sides)))
        # Top and bottom have opposite winding.
        self.faces.extend([(self.layer, tuple(reversed(rings[-1])), color),
                           (self.layer, tuple(rings[0]), color)])

    def form(self, x, y, z, profile, color, sides=14):
        self.rings([(x, y, z+h, a, b) for h, a, b in profile], color, sides)

    def oval(self, x, y, z, a, b, h, color):
        self.form(x, y, z, [(h*sin(t*pi/10), a*cos(t*pi/10), b*cos(t*pi/10))
                             for t in range(-5, 6)], color)

    def strip(self, a, b, width, color):
        # A rectangular ribbon on the front or back panel.
        x,y,z = a
        u,v,w = b
        self.faces.append((self.layer, ((x-width,y,z),(x+width,y,z),
                                        (u+width,v,w),(u-width,v,w)), color))


def model(phase):
    m = Mesh()
    stride = 0 if phase is None else sin(phase)
    bob = 0 if phase is None else 1.05*(.5-.5*cos(2*phase))
    z = bob
    for side in (-1, 1):
        x = side*4.65
        step, lift, knee_flex = (side*.30, 0, 0) if phase is None else gait(phase, side)
        ankle = step
        knee = step*.55 + lift*.20 + knee_flex*.7 + 1
        m.rings([(x,ankle,4+lift,3,3), (x,ankle,12+lift,3.8,4),
                 (x,knee,20+lift*.7+knee_flex*1.1,4.2,4.3),
                 (x,knee+.2,22+lift*.7+knee_flex*1.1,4,4),
                 (x,step*2,30+z,4.6,4.6), (x*.86,0,38+z,4.9,5)], DENIM)
        m.form(x,ankle+1.6,lift,[(0,3.8,6),(1.6,4.1,6.6),(3.4,4,6.4),
                                (5.4,3.6,5),(7,3.3,3.5),(11,3.8,3.8)],BOOT)
        m.form(x,ankle+2.0,lift,[(0,4.0,6.6),(1.6,4.25,7.1),(2.3,4.1,7.0)],SEAM,10)
        m.oval(x,ankle+5.25,3.8+lift,3.55,3.6,1.9,(122,94,77))
        m.form(x,ankle,10+lift,[(-.5,3.9,4),(.5,4,4),(1.4,3.8,3.8)],SEAM)
        m.form(x,knee+3.7,18+lift*.5,[(0,2.1,1.25),(1.3,3.2,1.75),
                                           (5,3.4,1.8),(6.1,2.6,1.4)],(142,128,100),8)
        for band in (5,8):
            m.form(x,ankle,band+lift,[(0,3.75,4.2),(.85,3.9,4.3)],(111,83,60))
        m.oval(x+side*3.35,step*2,30+z,1.65,3,3.9,(92,98,88))
        m.strip((x-1,knee+4.0,18+lift*.5),(x+1,knee+4.3,18.75+lift*.5),.55,TRIM)
    m.form(0,0,z,[(33,8,5),(38,8.5,5.5),(42,8,5.3),(48,9,5.6),
                    (55,10.8,6),(58,9.5,5.2),(60,4.3,3.5)],LEATHER)
    m.rings([(0,4.65,40+z,4.6,1.5),(0,5.1,45+z,5.1,1.7),
             (0,5.0,52+z,5.2,1.5),(0,4.1,58+z,3.6,1.9)], LINEN)
    for h in (43,47,51):
        m.oval(.2,6.45,h+z,.48,.28,.52,SEAM)
    # Upturned jacket collar and folded lapels expose the pale shirt.
    m.rings([(0,-.8,57+z,6.6,4.3),(0,-1.7,60+z,6.2,4.1),
             (0,-2.5,62.2+z,6.5,3.5)],LEATHER)
    for side in (-1,1):
        m.strip((side*3.1,6.3,50+z),(side*6.4,4.6,60.9+z),1.2,LEATHER)
    for s in (-1,1):
        m.strip((s*2.9,6.15,48+z),(s*5.6,5.35,57+z),1.25,TRIM)
    m.form(0,0,38+z,[(-1,8.5,5.6),(0,8.9,5.9),(2.6,8.7,5.8)],SEAM)
    m.oval(0,5.8,39+z,2,.8,1.45,METAL)
    # Diagonal satchel strap, flap, brass stud and back seam.
    for sign in (-1,1):
        path = [(-6,4.7,58.8),(-4.3,5.95,56.1),(-2.2,6.65,53),(.1,6.8,49.5),
                (2.4,6.05,46),(4.5,5.35,43),(6.1,4.85,40.5)]
        for (x,y,h),(u,v,k) in zip(path,path[1:]):
            m.strip((x,sign*y,z+h),(u,sign*v,z+k),1.25,SEAM)
            m.strip((x-.92,sign*(y+.08),z+h),(u-.92,sign*(v+.08),z+k),.22,TRIM)
    m.oval(-2.0,6.85,53+z,1.48,.65,1.08,(166,151,117))
    # Stitched shoulder yoke, centre seam and two patch pockets.
    m.oval(0,-4.65,55+z,8.7,1.7,2.7,(150,102,69))
    m.strip((0,-5.65,42+z),(0,-5.88,54+z),.38,SEAM)
    for s in (-1,1):
        m.oval(s*6.05,4.65,46+z,2.25,1.2,3.1,SEAM)
        m.oval(s*6.05,5.25,48+z,2.35,.95,1.05,TRIM)
        m.oval(s*6.05,6.12,47.7+z,.48,.42,.48,METAL)
    # The concept's patched courier bag hangs at the hip opposite the pauldron.
    bag_z = 30 + z + abs(stride)*.65
    m.form(8.2,-2.1,bag_z,[(0,3.5,4.5),(1.4,4.1,5.3),(8.2,4.2,5.6),
                             (10.4,3.9,5.1)],CANVAS,10)
    m.form(8.7,-2.1,bag_z+6,[(0,4,5.2),(1,4.2,5.6),(4.5,4,5.3)],(186,159,112),10)
    m.oval(12.5,-1.7,bag_z+8.1,.42,1.5,1.25,BLUE)
    m.oval(12.35,.8,bag_z+8.0,.38,1.0,1.0,LEATHER)
    for tab in (-4.2,.7):
        m.oval(12.45,tab,bag_z+5.4,.55,.72,2.4,SEAM)
        m.oval(12.95,tab,bag_z+5.3,.28,.72,.72,METAL)
    hands = {}
    for s in (-1,1):
        x=s*10.0
        swing=-s*(.16 if phase is None else stride)
        elbow=swing*4.6-.4
        hand=swing*7+3.5+(1.6 if s==1 else 0)
        # Sleeves bunch below the elbow and reveal a narrow band of forearm.
        # The glove follows the same hand joint as the equipment layers.
        m.rings([(x*1.17,hand,36+z,2.9,3.2),(x*1.22,elbow,43+z,4.0,4.3),
                 (x*1.16,elbow,49+z,3.7,3.9)], SKIN, 10)
        m.rings([(x*1.16,elbow,47+z,4.1,4.3),(x*1.13,0,53+z,4.6,4.7),
                 (x*.93,0,58+z,4.8,4.6),(x*.89,0,59+z,2,2.6)], LEATHER)
        m.rings([(x*1.19,elbow,43.2+z,3.7,3.9),(x*1.20,elbow-.5,44.5+z,4.4,4.4),
                 (x*1.15,elbow+.5,46+z,3.9,4.1),(x*1.18,elbow,47.5+z,4.5,4.65),
                 (x*1.16,elbow,49.5+z,4.1,4.3)], LEATHER,10)
        m.form(x*1.19,elbow,43+z,[(0,3.75,3.95),(.9,4.15,4.3),(1.8,4,4.15)],LINEN,10)
        if s == -1:
            # One salvaged fender, with a turquoise enamel stripe across the crown.
            m.form(x,0,52+z,[(0,5,5),(1,5.9,6.1),(4.5,6.1,6.2),(7.5,4.4,4.9),
                               (8.4,2.9,3.4)],(152,172,160),10)
            m.form(x,0,53+z,[(0,6.0,6.2),(1,6.1,6.35)],SEAM,10)
            m.strip((x-1,5.7,56+z),(x-1,2.9,60.1+z),1.2,BLUE)
            m.strip((x+.9,6.0,54.8+z),(x+.25,4.8,58.4+z),1.0,(190,144,99))
            m.strip((x-.6,5.9,55.6+z),(x-1.6,4.2,59.2+z),.52,(111,86,71))
            m.oval(x-5.8,0,55.8+z,.65,1,1,(224,193,129))
        m.form(x*1.17,hand,35+z,[(0,3.1,3.15),(3.8,3.4,3.6),(5,3.3,3.3)],SEAM,10)
        m.form(x*1.17,hand,38+z,[(0,3.5,3.7),(1.15,3.54,3.7)],BOOT,10)
        m.form(x*1.17,hand,30.5+z,[(0,2.7,2.8),(1.6,3.6,3.6),(4.6,3.9,3.6),
                                      (6,3,3)],BOOT,8)
        hands[s]=(x*1.17,hand,34+z)
    m.oval(0,0,60+z,3.4,3.6,4,SKIN)
    # Folded teal neckerchief and the short knot at the back.
    m.form(0,0,58+z,[(0,4.6,4.6),(1,5.15,4.7),(3.2,4.0,3.9)],BLUE)
    m.faces.append(("base", ((-4.1,5.6,59+z),(4.4,5.8,58.3+z),
                             (2.1,6.9,54+z),(-1.3,6.95,50.7+z)), BLUE))
    m.strip((-2,5.85,58+z),(-.3,7.05,53+z),.95,(112,147,135))
    m.strip((-.3,6.7,52+z),(1,6.5,49+z),1.1,(40,116,124))
    m.oval(-2,-4,57+z,1.5,1.3,3.2,BLUE)
    m.form(0,.35,61+z,[(0,2.4,3),(2,3.8,4.2),(5,5.1,4.7),(8,5.25,4.8),
                         (11,4.5,4.2),(12,2.6,3)],SKIN)
    m.oval(0,4.95,66.5+z,1.18,1.7,1.65,SKIN)
    m.oval(.1,4.52,63.9+z,1.5,.43,.42,(139,84,66))
    for s in (-1,1):
        m.oval(s*4.8,.15,67+z,1.15,1.4,1.9,SKIN)
        m.oval(s*2.24,4.56,68.1+z,1.28,.45,.48,(62,49,41))
        m.oval(s*2.25,4.45,69.2+z,1.6,.65,.47,HAIR)
    m.form(0,-.55,68.8+z,[(0,5.1,4.6),(2.4,5.65,5.3),(4.4,5.0,4.8),
                             (6,3.45,3.65),(6.5,1.2,1.75)],HAIR)
    m.oval(-3.7,2.6,69.9+z,1.6,1.9,2.5,HAIR)
    m.oval(0,-3.3,68.3+z,4.6,2.65,4.1,HAIR)
    for i in range(7):
        a=i*.83
        m.oval(3.7*sin(a),3.7*cos(a)-.5,71.8+z+.8*sin(a),2.2,2.5,2.5,
               (76+i%3*3,55+i%3*2,43))
    # Wind goggles have a continuous headband and two copper-rimmed lenses.
    m.form(0,-.1,70.8+z,[(0,5.4,5.0),(1.9,5.4,5.0)],SEAM)
    for side in (-1,1):
        m.oval(side*2.35,4.85,71.8+z,2.45,1.35,1.85,(159,127,81))
        m.oval(side*2.35,5.85,71.95+z,1.87,.85,1.28,(76,120,119))
        m.oval(side*2.35-.5,6.39,72.4+z,.8,.36,.48,(211,226,194))
    # Swept forelock rises above the band and angles back in profile.
    m.rings([(-.6,.6,72+z,4.9,4.1),(-1.0,.4,74.7+z,4.1,3.3),
             (-1.9,-1.7,76.4+z,2.8,2.4),(-3.2,-3.7,75.9+z,.85,1.0)],HAIR,9)
    m.rings([(-1.6,2.7,73.6+z,2.65,2.5),(-2.1,1.1,75.5+z,2.15,1.9),
             (-3.15,-1.0,75.8+z,.8,.85)],(106,62,47),9)
    # Modular equipment is rendered against the same animated mesh for occlusion.
    for name,color in [('body_tire',(69,72,65)),('body_signs',(154,132,87)),('body_robe',(179,168,135))]:
        m.layer=name
        bottom=26 if name=='body_robe' else 41
        m.form(0,0,z,[(bottom,9.8,6.8),(45,9.8,6.3),(54,11,6.6),(57,10.5,6.1),(59,5.2,4.3)],color)
        if name=='body_signs':
            m.oval(0,6.2,51+z,5,1.35,4.9,(165,66,47))
            for h in (47,52): m.strip((-5,-6.4,h+z),(5,-6.4,h+4+z),1.8,SEAM)
        elif name=='body_tire':
            for h in (46,50,54): m.form(0,0,z+h,[(0,10.6,6.7),(1,10.6,6.8)],SEAM)
    m.layer='head_hardhat'
    m.form(0,.2,z+69,[(0,6.2,6.1),(.9,6.7,6.6),(2,5.9,5.75),(5.3,5.1,5.3),(8.8,2.8,3.4)],(211,162,63))
    m.layer='head_moto'
    m.oval(0,0,69.7+z,6.4,6.5,8.5,(89,92,86))
    m.oval(0,4.8,69+z,5.25,2.0,3.05,(49,71,77))
    m.grip = hands[1]
    x,y,h=m.grip
    m.layer='weapon_melee'
    m.rings([(x,y-8,h-16,.85,1.0),(x,y+2.6,h+5,1.05,1.1),
             (x,y+4,h+6.4,1.1,1.15),(x,y+6.2,h+6.5,1.05,1.4)],(159,72,48),8)
    m.oval(x,y+7.0,h+5.7,1.1,1.4,1.5,METAL)
    for name,length in [('pistol',7),('pistol10',8.5),('rifle',21),('shotgun',18),('assault',16)]:
        m.layer='weapon_'+name
        m.oval(x,y,h+.5,1.25,1.9,2.4,BOOT)
        m.oval(x,y+length*.35,h+2.3,1.35,length*.69,1.4,METAL)
        if length>10: m.oval(x,y-4,h+2.2,1.65,5.2,2.25,LEATHER)
    return m


def courier_proportions(x, y, z):
    # Anatomical left pauldron, right hip bag. Keep the sole plane at zero.
    return -x * 1.05, y * 1.04, z * 1.055


def project(mesh, angle):
    faces=[]
    ca,sa=cos(angle),sin(angle)
    tilt=.42
    ct,st=cos(tilt),sin(tilt)
    for layer, poly, color in mesh.faces:
        pts=[(x*ca+y*sa,y*ca-x*sa,z) for x,y,z in (courier_proportions(*p) for p in reversed(poly))]
        a,b,c=pts[:3]
        u=[p-q for p,q in zip(b,a)]
        v=[p-q for p,q in zip(c,a)]
        nx,ny,nz=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        norm=sqrt(nx*nx+ny*ny+nz*nz)
        if norm<1e-8: continue
        # The illuminated side stays screen-left as the figure turns.
        light=(-.52*nx+.40*ny+.75*nz)/norm
        # Broad transitions, warm highlights, cool reflected light along the far edge.
        value = .79 + .38 * light
        rim = max(0, (.64*nx - .58*ny + .46*nz)/norm - .53)
        tint = tuple(min(255, max(0, round(k*value + cold*rim + warm*max(light,0))))
                     for k, cold, warm in zip(color,(36,51,60),(10,5,0)))
        xy=[((FOOT[0]+x)*SS,(FOOT[1]+st*y-ct*z)*SS) for x,y,z in pts]
        depth=sum(ct*y+st*z for _,y,z in pts)/len(pts)
        faces.append((depth, layer, xy, tint))
    return sorted(faces,key=lambda f:f[0])


def align_weapon(img, drawing, phase, angle, painted, grip):
    # The mesh defines the weapon geometry; the drawn fist defines its pivot.
    x,y,z = courier_proportions(*grip)
    hand_x = SS*(FOOT[0]+x*cos(angle)+y*sin(angle))
    hand_y = SS*(FOOT[1]+sin(.42)*(y*cos(angle)-x*sin(angle))-cos(.42)*z)
    grip_x,grip_y = drawing.grip(phase)
    registered = Image.new("RGBA",img.size)
    registered.alpha_composite(img,(round(grip_x-hand_x),round(grip_y-hand_y)))
    alpha = registered.getchannel("A")
    if drawing.row in (4,5,6):
        alpha = ImageChops.subtract(alpha,painted.getchannel("A"))
    else:
        ImageDraw.Draw(alpha).ellipse((grip_x-1.6*SS,grip_y-1.6*SS,
                                      grip_x+1.4*SS,grip_y+1.3*SS),fill=0)
    registered.putalpha(alpha)
    return registered


def render(base_only=False):
    OUT.mkdir(parents=True,exist_ok=True)
    sheets={}
    fw, fh = motion.FRAME_SIZE
    with Image.open(ART) as art:
        drawings = [Drawing(art,row,SS,(W,H),FOOT) for row in range(len(DIRS))]
    neutral = {}

    def store(layer, row, col, img):
        if layer not in sheets:
            sheets[layer] = Image.new("RGBA", (motion.COLUMNS * fw, len(DIRS) * fh))
        frame = img.resize((fw, fh), Image.Resampling.LANCZOS)
        if layer == "base":
            # Sharpen pigment only, keeping the antialiased silhouette intact.
            alpha = frame.getchannel("A")
            frame = frame.convert("RGB").filter(ImageFilter.UnsharpMask(1.0, 65, 3))
            frame.putalpha(alpha)
        frame.putalpha(frame.getchannel("A").point(lambda a: a if a >= 6 else 0))
        sheets[layer].paste(frame, (col * fw, row * fh))

    for col in range(motion.WALK + 1):
        phase = None if col == 0 else tau * (col - 1) / motion.WALK
        mesh = None if base_only else model(phase)
        for row, d in enumerate(DIRS):
            faces = [] if base_only else project(mesh, row * pi / 4)
            painted = drawings[row].frame(phase)
            for layer in (["base"] if base_only else sorted({f[1] for f in faces})):
                if layer == "base":
                    img = painted
                else:
                    img = Image.new("RGBA", (W * SS, H * SS))
                    draw = ImageDraw.Draw(img)
                    for _, part, poly, color in faces:
                        if part == layer:
                            draw.polygon(poly, fill=color + (255,))
                        elif part == "base" and not layer.startswith("weapon_"):
                            draw.polygon(poly, fill=(0, 0, 0, 0))
                    if layer.startswith("weapon_"):
                        img = align_weapon(img, drawings[row], phase, row * pi / 4, painted, mesh.grip)
                if col == 0:
                    neutral[row, layer] = img
                else:
                    store(layer, row, col - 1, img)
    for row, drawing in enumerate(drawings):
        start = motion.WALK
        for clip, count in (("breath", motion.BREATH), ("look", motion.LOOK), ("scratch", motion.SCRATCH)):
            for i in range(count):
                t = i / count if clip == "breath" else i / (count - 1)
                painted, breath, lean, head_shift = drawing.idle(clip, t, drawings[(row + 1) % 8])
                for (direction, layer), image in neutral.items():
                    if direction != row:
                        continue
                    if layer == "base":
                        frame = painted
                    else:
                        frame = drawing.idle_warp(image, breath, lean)
                        if layer.startswith("head_") and head_shift:
                            frame = ImageChops.offset(frame, round(head_shift * SS), 0)
                    store(layer, row, start + i, frame)
            start += count
    for layer, sheet in sheets.items():
        sheet.save(OUT / (layer + ".png"))


if __name__ == "__main__":
    render(base_only="--base-only" in sys.argv)
