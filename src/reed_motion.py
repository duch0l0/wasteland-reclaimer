"""Frame layout and stride measurements shared by the artist tools and playback."""

WALK = 32
BREATH = 20
LOOK = 24
SCRATCH = 28
COLUMNS = WALK + BREATH + LOOK + SCRATCH
CELL_SIZE = (104, 104)
SPRITE_SCALE = 1.72
FRAME_SIZE = tuple(round(n * SPRITE_SCALE) for n in CELL_SIZE)
ANCHOR = (52, 82)
HALF_STEP = 17
STANCE = 0.56
DEPTH = 0.68
