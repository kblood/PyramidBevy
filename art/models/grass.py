"""Grass: a tuft of desert grass, 0.7 m high, teal-green, on the ground at z = 0, centred on x = y = 0.

Blades are tapered tubes that leave the ground straight and bend over at the tips. Static: bone 'root'.
"""
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('grass', 'Grass', height=0.7, static=True)
rng = random.Random(4)
BASE, TIP = '#1f6b6d', '#6fd0b4'

for i in range(40):
    a = rng.uniform(0, 2 * pi)                                  # where the blade stands in the tuft
    r = rng.uniform(0, 1) ** 0.7 * 0.2                          # outer blades are the longest and lean out most
    x, y = r * math.cos(a), r * math.sin(a)
    lean = (0.08 + 0.3 * r / 0.2) * rng.uniform(0.8, 1.2)
    h = rng.uniform(0.4, 0.66) * (1.0 - 0.35 * r / 0.2)
    dx, dy = math.cos(a) * lean, math.sin(a) * lean
    path = []
    for k in range(6):
        s = k / 5                                               # rises, then arcs over at the tip
        path.append((x + dx * s * s, y + dy * s * s, h * (1 - (1 - s) ** 2)))
    m.tube(path, [0.015, 0.012, 0.009, 0.006, 0.003, 0.0015], BASE, 'root', seg=3, flat=0.6, color2=TIP, shade=.2)

m.done()
