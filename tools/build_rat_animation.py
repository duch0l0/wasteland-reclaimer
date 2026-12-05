"""Pack individually painted rat poses. Only registration and uniform downsampling."""
import math
from pathlib import Path
from statistics import median


from build_painted_actor import area, read_rows, register_pose, pack_clips

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art_source/cities/fifteen/rat_animation"
TARGET = ROOT / "assets/cities/fifteen/actors"
VIEWS = ("down","se","right","ne","up","ne","right","se")
FATAL = ("head","riddled","laser","plasma","fire","explosion")
# Each entry is (painted row, column). Timing holds are intentional.
GAIT = [(0,i) for i in range(6)]
REST = (2,0)
CROUCH, LOAD, PUSH, BITE, LAND, RECOVER = [(1,i) for i in range(6)]
ALERT, GROOM, FLINCH, DODGE, SKID = [(2,i) for i in range(1,6)]
FALL = [(3,i) for i in range(6)]
TIMING = {
    "idle": [REST]*5+[ALERT]*3+[REST]*4+[GROOM]*3+[ALERT]*2+[REST]*3,
    "walk": [GAIT[i*6//32] for i in range(32)],
    "run": [GAIT[0],CROUCH,LOAD,PUSH,BITE,LAND,GAIT[4],RECOVER]*2+[GAIT[5]]*4,
    "attack_melee": [CROUCH,LOAD,LOAD,PUSH,BITE,BITE,LAND,LAND,RECOVER,RECOVER,
                     GAIT[4],GAIT[5],REST,REST,REST,REST],
    "miss": [CROUCH,LOAD,LOAD,PUSH,BITE,DODGE,SKID,SKID,LAND,RECOVER,REST,REST],
    "hit": [REST,FLINCH,FLINCH,LAND,RECOVER,ALERT,REST,REST],
    "hit_heavy": [REST,FLINCH,FALL[1],FALL[2],FALL[3],FALL[4],FALL[3],FALL[2],LAND,RECOVER,ALERT,REST],
    "dodge": [ALERT,CROUCH,PUSH,DODGE,DODGE,LAND,SKID,RECOVER,REST,REST],
    "die": [FALL[i] for i in [0,0,1,1,1,2,2,2,3,3,3,4,4,3,4,4,5,5,5,5]],
}
for row,name in enumerate(FATAL,4):
    TIMING["die_"+name] = [REST]+[(row,i) for i in [0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,4,4]]


def build():
    poses = {}
    for view in VIEWS[:5]:
        rows = read_rows(SOURCE/f"{view}.png",6,4)
        deaths = read_rows(SOURCE/f"{view}_fatal.png",5,6)
        # Match the mass of the living animal across views, keeping one uniform
        # scale per painting. The puddle, leap and prone body keep their own shapes.
        normal_scale = math.sqrt(900 / median(area(im) for im in rows[0]))
        death_scale = math.sqrt(900 / median(area(row[0]) for row in deaths[:4]))
        poses[view] = [[register_pose(im,normal_scale) for im in row] for row in rows]
        poses[view] += [[register_pose(im,death_scale) for im in row] for row in deaths]

    views = ("down","se","right","ne","up","-ne","-right","-se")
    pack_clips(TARGET,"rat",poses,views,TIMING,112,False)


if __name__=="__main__":
    build()
