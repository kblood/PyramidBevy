"""Relic stone: the sunstone, a glowing golden orb with rays, six-point star tile (glow 3)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('relic_sunstone', 'Relic: sunstone', height=0.06, static=True)
ORB, RAY = '#ffd24a', '#ffe27a'
tile(m, 'root', star(6, 0.092, 0.06), '#6a3d12', gloss=True)
torus(m, 'root', (0, 0, 0.05), 0.03, 0.007, GOLD, rz=0.005, metal=True)         # gold ring round the orb
m.ball('root', (0, 0, 0.05), (0.028, 0.028, 0.0095), ORB, glow=3)               # the orb
for k in range(12):
    a = math.radians(30 * k)
    tri = [(0.034 * math.cos(a - 0.16), 0.034 * math.sin(a - 0.16)), (0.034 * math.cos(a + 0.16), 0.034 * math.sin(a + 0.16)),
           (0.07 * math.cos(a), 0.07 * math.sin(a))]
    extrude(m, 'root', tri, 0.049, 0.055, RAY, glow=3)                         # glowing rays
m.done()
