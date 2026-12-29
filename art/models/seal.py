"""Seal: gold disc 0.7 m standing upright, a winged sun in relief, turquoise inlay."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('seal', 'Seal of the winged sun', height=0.7, static=True)
C = (0, 0, 0.35)                      # disc centre: 0.35 up, faces -Y
lathe_y(m, 'root', C, [(0.30, -0.04), (0.335, -0.036), (0.35, -0.02), (0.35, 0.02), (0.335, 0.036), (0.30, 0.04)], GOLD, metal=True)
# sun disc in relief, rays round it
lathe_y(m, 'root', C, [(0.13, -0.04), (0.145, -0.058), (0.13, -0.078), (0.07, -0.086)], GOLD, metal=True)
for k in range(12):
    a = TAU * k / 12
    tri = [(0.135 * math.cos(a - 0.09), 0.35 + 0.135 * math.sin(a - 0.09)), (0.135 * math.cos(a + 0.09), 0.35 + 0.135 * math.sin(a + 0.09)),
           (0.175 * math.cos(a), 0.35 + 0.175 * math.sin(a))]
    slab_y(m, 'root', tri, -0.036, -0.06, GOLD, metal=True)
# wings: four feathers each side, fanned up and out
for sign in (1, -1):
    for k in range(4):
        A = math.radians(8 + 16 * k)
        d = (sign * math.cos(A), math.sin(A)); p = (-d[1], d[0])
        a, b = 0.13, 0.045
        cx, cz = sign * 0.10 + d[0] * a * 0.9, 0.36 + d[1] * a * 0.9
        pts = [(cx + a * math.cos(TAU * j / 20) * d[0] + b * math.sin(TAU * j / 20) * p[0],
                cz + a * math.cos(TAU * j / 20) * d[1] + b * math.sin(TAU * j / 20) * p[1]) for j in range(20)]
        slab_y(m, 'root', pts, -0.04, -0.066, GOLD, metal=True)
# turquoise inlay: a ring on the face, with beads
torus(m, 'root', (0, -0.04, 0.35), 0.25, 0.011, TURQ, rz=0.006, axis='y', gloss=True)
for j in range(16):
    a = TAU * j / 16
    m.ball('root', (0.25 * math.cos(a), -0.044, 0.35 + 0.25 * math.sin(a)), (0.016, 0.008, 0.016), TURQ, gloss=True, seg=8, rings=5)
m.done()
