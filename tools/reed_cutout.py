"""Animate the eight gouache drawings at print resolution before sampling game pixels."""
from math import cos, sin, pi, tau, degrees, atan2, acos, hypot
from src import reed_motion as motion
from reed_palette import matte_leather
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ART = Path(__file__).resolve().parents[1] / "docs/previews/reed/painted-turnaround.png"

# Contours in percentages of each drawing's tight bounding box. Arms are in
# anatomical order (right, left); a profile has one visible arm.
ARMS = (
    ([(16,20),(32,24),(28,35),(21,43),(26,54),(23,59),(8,58),(8,44),(0,39),(3,28)],
     [(76,20),(91,23),(99,32),(99,42),(89,46),(90,56),(84,60),(74,58),(77,45),(72,37)]),
    ([(20,20),(37,23),(32,34),(27,41),(39,52),(40,59),(28,61),(19,56),(12,44),(2,40),(7,30)],
     [(79,22),(93,25),(99,39),(94,55),(85,58),(82,53),(87,40),(81,34)]),
    ([(34,21),(62,23),(66,34),(58,42),(75,50),(77,58),(65,60),(53,56),(43,46),(25,40),(20,34)], None),
    ([(71,19),(90,22),(97,35),(94,41),(98,51),(99,57),(86,60),(77,56),(80,45),(65,39),(61,28)],
     [(9,22),(21,24),(18,36),(24,49),(19,53),(10,50),(5,40),(0,34)]),
    ([(76,21),(89,23),(99,36),(90,44),(94,56),(86,60),(76,55),(78,45),(71,36)],
     [(10,21),(29,21),(30,28),(22,38),(20,44),(19,54),(12,58),(4,55),(7,43),(0,38),(3,27)]),
    (None, [(11,21),(31,20),(39,26),(31,36),(24,43),(21,53),(18,59),(3,60),(2,55),(8,44),(2,39),(5,30)]),
    (None, [(34,22),(67,20),(73,26),(69,36),(60,44),(55,55),(47,60),(32,59),(29,54),(35,43),(28,39),(26,29)]),
    ([(4,23),(17,22),(26,27),(20,36),(14,43),(15,53),(11,58),(2,57),(1,50),(4,42),(0,38)],
     [(73,19),(90,22),(99,29),(98,37),(91,43),(82,51),(78,59),(65,61),(62,56),(66,50),(75,42),(70,37),(67,27)]),
)

# Horizontal position of the inside trouser seam at hip, knee and sole.
SEAMS = ((49,49,49),(58,53,64),(61,56,52),(49,41,46),
         (49,49,49),(46,43,43),(40,44,48),(50,56,57))
# Where one shin masks the other, borrow the near leg for the hidden silhouette.
SOLE_Y = (86,87,85,84,85,86,85,85)


def ramp(t):
    return min(1., max(0., t))


def gait(phase, side):
    """Return foot travel and lift for one leg; hold the foot still in stance."""
    cycle = ((phase / (2*pi)) + (0.5 if side > 0 else 0.0)) % 1.0
    stance = motion.STANCE
    half_step = motion.HALF_STEP
    if cycle < stance:
        # A planted foot moves back relative to the hips while the body advances.
        t = cycle / stance
        return half_step * (1 - 2*t), 0.0, 0.0
    # Swing the unloaded foot forward on a smooth arc.
    t = (cycle - stance) / (1 - stance)
    smooth = t*t*(3 - 2*t)
    return -half_step + 2*half_step*smooth, 5.6 * sin(pi*t)**1.25, sin(pi*t)


def deform(img, joints):
    """Piecewise affine strips with a shared edge at each joint."""
    w, h = img.size
    result = Image.new("RGBA", (w,h))
    for (y0,x0,v0),(y1,x1,v1) in zip(joints,joints[1:]):
        top, bottom = round(y0+v0), round(y1+v1)
        if bottom <= top:
            continue
        band = img.transform((w,bottom-top), Image.Transform.QUAD,
                             (-x0,y0,-x1,y1,w-x1,y1,w-x0,y0),Image.Resampling.BICUBIC)
        result.paste(band,(0,top))
    return result


class Drawing:
    def __init__(self, source, row, scale, cell, foot):
        self.row = row
        self.scale = scale
        w,h = source.size
        cx,cy = row%4,row//4
        tile = source.crop((round(cx*w/4),round(cy*h/2),round((cx+1)*w/4),round((cy+1)*h/2)))
        bounds = tile.getchannel('A').point(lambda a: 255 if a>80 else 0).getbbox()
        tight = tile.crop(bounds)
        self.w = round(80*scale*tight.width/tight.height)
        self.h = 80*scale
        tight = tight.resize((self.w,self.h),Image.Resampling.LANCZOS)
        tight = matte_leather(tight, row)
        self.x = foot[0]*scale-self.w//2
        self.y = SOLE_Y[row]*scale-self.h
        self.size = (cell[0]*scale,cell[1]*scale)
        self.original = Image.new("RGBA", self.size)
        self.original.paste(tight,(self.x,self.y))
        self.arms = []
        trunk = tight.copy()
        for polygon in ARMS[row]:
            if polygon is None:
                self.arms.append(None)
                continue
            mask=Image.new("L",tight.size)
            ImageDraw.Draw(mask).polygon([(x*self.w/100,y*self.h/100) for x,y in polygon],fill=255)
            arm=tight.copy()
            arm.putalpha(ImageChops.multiply(tight.getchannel('A'),mask))
            self.arms.append(self.on_canvas(arm))
            trunk.putalpha(ImageChops.subtract(trunk.getchannel('A'),mask))

        # Paint the narrow parts of the jacket that a swinging arm uncovers
        # from adjacent cloth in that same row. Do not copy the resting hand.
        pixels=trunk.load()
        for y in range(int(.22*self.h),int(.62*self.h)):
            occupied=[x for x in range(self.w) if pixels[x,y][3]>100]
            if not occupied:
                continue
            for x in range(round(.24*self.w),round(.77*self.w)):
                if pixels[x,y][3]<32:
                    near=min(occupied,key=lambda k:abs(k-x))
                    pixels[x,y]=pixels[near,y]
        seam=SEAMS[row]
        split=[]
        for y in range(self.h):
            t=y/self.h
            a=ramp((t-.52)/.23)
            b=ramp((t-.75)/.25)
            split.append(round(self.w*(seam[0]+a*(seam[1]-seam[0])+b*(seam[2]-seam[1]))/100))
        self.legs=[]
        for side in (0,1):
            leg=trunk.copy()
            mask=Image.new("L",leg.size)
            draw=ImageDraw.Draw(mask)
            for y in range(int(.51*self.h),self.h):
                x=split[y]
                draw.line((0 if side==0 else x,y,x-1 if side==0 else self.w-1,y),fill=255)
            leg.putalpha(ImageChops.multiply(leg.getchannel('A'),mask))
            self.legs.append(self.on_canvas(leg))
        ImageDraw.Draw(trunk).rectangle((0,round(.58*self.h),self.w,self.h),fill=(0,0,0,0))
        self.torso=self.on_canvas(trunk)
        if row in (2,6):
            # The near shin covers its mate in the profile drawing. Give both feet
            # a whole boot to reveal during the passing pose.
            leg = tight.copy()
            # Trace the near leg's outside edge, especially the ankle where the
            # far toe is visible above it. Duplicating that toe yields four boots.
            edge = (
                (0, 0.51),
                (0.77, 0.51),
                (0.77, 0.64),
                (0.73, 0.73),
                (0.71, 0.81),
                (0.66, 0.84),
                (0.64, 0.90),
                (0.70, 0.927),
                (0.79, 0.943),
                (1, 0.951),
                (1, 1),
                (0, 1),
            )
            mask = Image.new("L", leg.size)
            ImageDraw.Draw(mask).polygon(
                [((x if row == 2 else 1 - x) * self.w, y * self.h) for x, y in edge], fill=255
            )
            leg.putalpha(ImageChops.multiply(leg.getchannel("A"), mask))
            near = self.on_canvas(leg)
            far = ImageChops.multiply(near, Image.new("RGBA", near.size, (210, 207, 204, 255)))
            self.legs = [near, far] if row == 2 else [far, near]

        self.boots = []
        cut = round(self.y + 0.855 * self.h)
        for leg in self.legs:
            boot = leg.copy()
            ImageDraw.Draw(boot).rectangle((0, 0, boot.width, cut), fill=0)
            ImageDraw.Draw(leg).rectangle((0, cut + 2 * scale, leg.width, leg.height), fill=0)
            bounds = boot.getchannel("A").getbbox()
            self.boots.append((boot, bounds))

    def on_canvas(self, img):
        result = Image.new("RGBA", self.size)
        result.paste(img, (self.x, self.y))
        return result

    def travel_angle(self):
        # The keys specify a screen direction. Invert the depth compression
        # before posing the legs so a diagonal planted sole tracks the map.
        screen = self.row * pi / 4
        return atan2(sin(screen) * motion.DEPTH, cos(screen))

    def grip(self, phase):
        # Centre of the right fist in each painting, including the hidden hand
        # on the two left-facing views. Match the wrist's deformation in frame().
        anchors = (
            (0.157, 0.55),
            (0.326, 0.558),
            (0.675, 0.555),
            (0.90, 0.54),
            (0.864, 0.544),
            (0.728, 0.526),
            (0.29, 0.539),
            (0.093, 0.537),
        )
        u, v = anchors[self.row]
        x, y = self.x + u * self.w, self.y + v * self.h
        if phase is not None:
            angle = self.travel_angle()
            swing, roll, bob = self.arm_motion(phase, 0, v)
            x += (roll + swing * sin(angle)) * self.scale
            y += (bob + swing * motion.DEPTH * cos(angle)) * self.scale
        return x, y

    def arm_motion(self, phase, arm, height):
        swing = (1 if arm == 0 else -1) * cos(phase - pi * 0.06)
        reach = 3.6 * ramp((height - 0.22) / 0.18) + 3.9 * ramp((height - 0.40) / 0.21)
        roll = -0.92 * cos(phase - 0.22)
        bob = 0.95 * cos(2 * phase - 0.6)
        return reach * swing, roll, bob

    def frame(self, phase):
        if phase is None:
            return self.original
        angle = self.travel_angle()
        stride = sin(phase)
        scale = self.scale
        bob = 0.95 * cos(2 * phase - 0.6) * scale
        sway = sin(phase)
        shoulder_roll = sin(phase + 0.45)
        head_lag = sin(phase - 0.55)
        hip_sway = cos(phase)
        result = Image.new("RGBA", self.size)

        def joint(f, dx, dy):
            return self.y + f * self.h, dx * scale, dy * scale

        # Which physical leg projects on the left changes when facing away.
        right_on_left = self.row in (0, 1, 2, 7)
        legs = []
        for i, img in enumerate(self.legs):
            sign = 1 if (i == 0) == right_on_left else -1
            step, lift, knee_flex = gait(phase, sign)
            hip_x = -0.28 * hip_sway * cos(angle)
            hip_y = 0.12 * hip_sway * sin(angle)

            def offset(k, forward, up):
                fade = max(0, 1 - k / 0.82)
                return joint(
                    k,
                    forward * sin(angle) + hip_x * fade,
                    forward * motion.DEPTH * cos(angle) - up + hip_y * fade,
                )

            shin = deform(
                img,
                [
                    offset(0, 0, 0),
                    offset(0.52, 0, 0),
                    offset(0.74, step * 0.46 + knee_flex * 6.8, lift * 0.42 + knee_flex * 1.9),
                    offset(0.855, step, lift),
                    offset(1.05, step, lift),
                ],
            )
            boot, bounds = self.boots[i]
            cycle = (phase / tau + (0.5 if sign > 0 else 0)) % 1
            # Heel strike, full sole, then toe-off. Roll about the point still
            # touching the ground so the entire boot cannot slide through it.
            toe_off = sin(pi * ramp((cycle - 0.32) / 0.54))
            heel_strike = max(0, 1 - min(cycle, 1 - cycle) / 0.15)
            pitch = (13 * heel_strike - 23 * toe_off) * sin(angle)
            left, _, right, bottom = bounds
            toe = right if sin(angle) > 0 else left
            heel = left + right - toe
            pivot = (toe if toe_off > heel_strike else heel, bottom - scale)
            boot = boot.rotate(pitch, Image.Resampling.BICUBIC, center=pivot)
            shin.alpha_composite(
                boot,
                (round(step * sin(angle) * scale), round((step * motion.DEPTH * cos(angle) - lift) * scale)),
            )
            legs.append(shin)
        if self.row in (0, 4):
            near = 0 if stride >= 0 else 1
        else:
            near = 0 if self.row in (1, 2, 3) else 1
        result.alpha_composite(legs[1 - near])
        result.alpha_composite(legs[near])
        arms = []
        for i, img in enumerate(self.arms):
            if img is None:
                arms.append(None)
                continue

            def arm_joint(f):
                swing, roll, dip = self.arm_motion(phase, i, f)
                return joint(f, roll + swing * sin(angle), dip + swing * motion.DEPTH * cos(angle))

            arms.append(deform(img, [arm_joint(f) for f in (0, 0.22, 0.40, 0.61, 1)]))
        front = 0 if sin(angle) > 0 else 1
        if arms[1 - front] is not None:
            result.alpha_composite(arms[1 - front])
        # A gentle counter-sway travels from the hips through the shoulders;
        # the head lags half a beat, which keeps the silhouette from reading rigid.
        torso = deform(
            self.torso,
            [
                joint(0, -0.55 * sway, bob / scale - 1.10 * head_lag),
                joint(0.18, -1.30 * shoulder_roll, bob / scale - 0.55 * head_lag),
                joint(0.38, -1.05 * shoulder_roll, bob / scale),
                joint(0.55, 0.32 * hip_sway, bob / scale),
                joint(0.70, 0.16 * hip_sway, bob / scale),
                joint(1, 0, bob / scale),
            ],
        )
        result.alpha_composite(torso)
        if arms[front] is not None:
            result.alpha_composite(arms[front])
        return result

    def neck(self):
        # Centre of the head just above the scarf on each painted view.
        y = int(self.y + 0.173 * self.h)
        left, _, right, _ = self.original.getchannel("A").crop((0, y, self.size[0], y + 1)).getbbox()
        return (left + right) / 2, y

    def idle_warp(self, img, breath, lean):
        # Feet and belt stay anchored. Chest rises first, chin follows.
        s = self.scale
        keys = (
            (0, lean, -breath),
            (0.20, lean, -breath * 1.15),
            (0.39, lean * 0.65, -breath * 0.8),
            (0.56, lean * 0.18, -breath * 0.16),
            (0.72, 0, 0),
            (1.1, 0, 0),
        )
        return deform(img, [(self.y + k * self.h, x * s, y * s) for k, x, y in keys])

    def scratch(self, progress):
        # Fold the free arm with a two-link IK solve, retaining its painted sleeve.
        arm = self.arms[1]
        if arm is None:
            arm = self.arms[0]
        alpha = arm.getchannel("A")
        top, bottom = alpha.getbbox()[1::2]

        def centre(f):
            y = max(top + 1, min(bottom - 3, int(self.y + f * self.h)))
            row = alpha.crop((0, y, self.size[0], y + 1)).getbbox()
            return ((row[0] + row[2]) / 2, y)

        shoulder, elbow, wrist = [centre(f) for f in (0.27, 0.407, 0.54)]
        sx, sy = shoulder
        ex, ey = elbow
        wx, wy = wrist
        a, b = hypot(ex - sx, ey - sy), hypot(wx - ex, wy - ey)
        rise = min(1.0, progress / 0.32, (1.0 - progress) / 0.28)
        ease = rise * rise * (3.0 - 2.0 * rise)
        rub = sin(tau * progress * 4) * ease
        nx, ny = self.neck()
        side = 1 if ex > nx else -1
        tx = wx + ease * (nx + side * 2.7 * self.scale - wx)
        ty = wy + ease * (ny + (0.8 * rub + 1.6) * self.scale - wy)
        dx, dy = tx - sx, ty - sy
        d = max(abs(a - b) + 0.01, min(a + b - 0.01, hypot(dx, dy)))
        base = atan2(dy, dx)
        fold = acos(max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d))))
        candidates = [base - fold, base + fold]
        # Choose the outward elbow and blend from the exact authored rest pose.
        angle = max(candidates, key=lambda v: side * cos(v))
        target = (sx + a * cos(angle), sy + a * sin(angle))
        rot1 = degrees(atan2(ey - sy, ex - sx) - angle)
        rot2 = degrees(atan2(wy - ey, wx - ex) - atan2(ty - target[1], tx - target[0]))
        upper = arm.copy()
        lower = arm.copy()
        ImageDraw.Draw(upper).rectangle((0, ey + self.scale, self.size[0], self.size[1]), fill=0)
        ImageDraw.Draw(lower).rectangle((0, 0, self.size[0], ey - self.scale), fill=0)
        upper = upper.rotate(rot1, Image.Resampling.BICUBIC, center=shoulder)
        lower = lower.rotate(rot2, Image.Resampling.BICUBIC, center=elbow)
        upper.alpha_composite(lower, (round(target[0] - ex), round(target[1] - ey)))
        return upper

    def idle(self, clip, t, neighbour):
        breath = (1 - cos(tau * t)) * 0.62
        lean = 0.65 * sin(tau * t)
        pose = self.original
        head_shift = 0
        if clip == "look":
            # Use the actual neighbouring painted face, aligned at the neck.
            amount = sin(pi * t) ** 2
            nx, ny = self.neck()
            ox, oy = neighbour.neck()
            turned = neighbour.original.copy()
            ImageDraw.Draw(turned).rectangle((0, oy + 1, turned.width, turned.height), fill=0)
            moved = self.original.copy()
            ImageDraw.Draw(moved).rectangle((0, 0, moved.width, ny), fill=0)
            head_shift = 1.2 * amount
            moved.alpha_composite(turned, (round(nx - ox + head_shift * self.scale), round(ny - oy)))
            pose = Image.blend(
                self.original.convert("RGBa"), moved.convert("RGBa"), min(1, amount * 1.6)
            ).convert("RGBA")
            lean += amount * 1.2
        elif clip == "scratch":
            amount = min(1, t / 0.12, (1 - t) / 0.12)
            pose = self.original.copy()
            if self.arms[1] is not None:
                # Restore only the patch under the lifted sleeve; keep the
                # standing boots, satchel and opposite hand exactly registered.
                mask = self.arms[1].getchannel("A")
                pose.paste(self.torso, (0, 0), mask)
            raised = self.scratch(t)
            if self.arms[1] is None:
                # The free arm is hidden in this profile until it reaches the face.
                mask = raised.getchannel("A")
                raised.putalpha(ImageChops.subtract(mask, self.original.getchannel("A")))
            pose.alpha_composite(raised)
            pose = Image.blend(self.original, pose, max(0, amount))
        return self.idle_warp(pose, breath, lean), breath, lean, head_shift
