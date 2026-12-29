"""Rock C: a rounded desert rock of about 3 m, stacked slabs. Violet in the shade below, orange on top.

Each slab is an ellipsoid: violet at the bottom, fading to orange on top (color2); the slabs leave the violet sides showing. Ground z = 0, centred on x = y = 0.
Static: everything on the bone 'root'.
"""
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('rock_c', 'Rock C', height=2.5, static=True)
rng = random.Random(13)
VIO, VIO2, ORG, ORG2 = '#5a3576', '#3b2358', '#e8a75c', '#f2b46e'
S = 3.0                  # width in metres
SLABS = 3
for i in range(SLABS):
    k = i / SLABS
    rx = S * 0.5 * (1 - 0.12 * k) * rng.uniform(0.75, 1.1)
    ry = S * 0.45 * (1 - 0.12 * k) * rng.uniform(0.75, 1.05)
    rz = S * 0.26 * rng.uniform(0.9, 1.1)
    ox, oy = rng.uniform(-0.16, 0.16) * S * (k + 0.3), rng.uniform(-0.16, 0.16) * S * (k + 0.3)
    z = i * S * 0.18 + rz
    if i == 0:   # the foot slab stays violet: the shade side
        m.ball('root', (ox, oy, z), (rx * 1.08, ry * 1.08, rz * 1.1), VIO, color2=VIO2, seg=16, rings=9)
    else:        # the slabs above fade from violet at the joint to orange on top
        m.ball('root', (ox, oy, z), (rx, ry, rz), '#9a5a86', color2=ORG, seg=16, rings=9)

m.done()
