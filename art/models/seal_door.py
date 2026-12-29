"""Seal door: sandstone slab 3.2 m wide, 0.4 thick, 3.4 high, two carved guardians, a round recess with a gold rim, hieroglyph bands."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('seal_door', 'Seal door', height=3.4, static=True)
SAND, SAND_LIT, STONE_DARK = '#c07a3e', '#e8a75c', '#7d4a35'
FRONT = -0.2                                         # the carved face
m.box('root', (0, 0, 1.7), (3.2, 0.4, 3.4), SAND, color2=SAND_LIT, bevel=0.18)
RC = (0, FRONT, 1.8)                                 # the recess centre
torus(m, 'root', RC, 0.40, 0.035, GOLD, rz=0.03, axis='y', metal=True)              # gold rim
slab_y(m, 'root', [(0.37 * math.cos(TAU * k / 40), 1.8 + 0.37 * math.sin(TAU * k / 40)) for k in range(40)],
       FRONT - 0.004, FRONT + 0.002, DARKPIT, gloss=True)                           # the dark recess


def guardian(cx):
    Y = FRONT - 0.04
    m.box('root', (cx, Y, 0.62), (0.46, 0.08, 1.2), '#d99a52', color2='#c07a3e', bevel=0.2)     # kilt and legs
    m.box('root', (cx, Y, 1.2), (0.52, 0.1, 0.07), GOLD, metal=True, bevel=0.3)                 # belt
    m.box('root', (cx, Y, 1.66), (0.5, 0.09, 0.9), '#d99a52', color2='#e8a75c', taper=0.9, bevel=0.2)  # torso
    m.tube([(cx - 0.27, Y, 2.0), (cx - 0.32, Y - 0.02, 1.2)], [0.07, 0.06], '#d99a52', 'root')          # arm, bent
    m.tube([(cx + 0.27, Y, 2.0), (cx + 0.34, Y - 0.04, 1.6)], [0.07, 0.06], '#d99a52', 'root')          # staff arm
    m.tube([(cx + 0.36, Y - 0.05, 0.2), (cx + 0.36, Y - 0.05, 2.7)], [0.028, 0.028], GOLD, 'root', metal=True)   # staff
    m.box('root', (cx, Y, 2.5), (0.36, 0.1, 0.28), '#e8a75c', color2='#d99a52', bevel=0.2)            # headdress
    for s in (1, -1):
        m.box('root', (cx + s * 0.16, Y, 2.22), (0.1, 0.1, 0.42), GOLD, metal=True, bevel=0.2)       # gold lappets
    m.ball('root', (cx, Y, 2.62), (0.12, 0.11, 0.14), '#d99a52', color2='#c07a3e')                   # jackal head
    m.box('root', (cx, Y - 0.12, 2.56), (0.12, 0.16, 0.08), '#d99a52', taper=0.6, bevel=0.3)         # snout
    for s in (1, -1):
        m.spike('root', (cx + s * 0.07, Y, 2.72), (cx + s * 0.1, Y, 3.0), 0.045, '#d99a52')          # ears
        m.ball('root', (cx + s * 0.05, Y - 0.1, 2.66), (0.02, 0.018, 0.02), GOLD, gloss=True, metal=True)  # eyes


guardian(-1.0)
guardian(1.0)
# hieroglyph bands: rows of small carved glyph blocks across the door, low and high
for z in (0.22, 3.1):
    for k in range(30):
        x = -1.45 + k * 0.1
        h = 0.05 + 0.03 * ((k * 7 + int(z * 10)) % 3)
        block(m, 'root', (x, FRONT - 0.012, z), (0.06, 0.03, h), STONE_DARK, bevel=0.3)
m.done()
