"""Relic stone: pink-white lotus on green, octagon tile."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('relic_lotus', 'Relic: lotus', height=0.06, static=True)
PINK, WHITE, CENTRE = '#f2a7bd', '#fff2f5', GOLD


def petal(length, width, angle, n=10):
    right = [(width * math.sin(math.pi * k / n) ** 0.7, length * k / n) for k in range(n)]
    left = [(-width * math.sin(math.pi * k / n) ** 0.7, length * k / n) for k in range(n, 0, -1)]
    return xform(right + left, rot=angle)


tile(m, 'root', regular(8, 0.0965, rot=22.5), '#3d8a4c', gloss=True)
for a in (-60, -30, 0, 30, 60):
    extrude(m, 'root', petal(0.066, 0.026, a), 0.049, 0.055, PINK)
for a in (-16, 16, 0):
    extrude(m, 'root', petal(0.046, 0.017, a), 0.054, 0.058, WHITE)
extrude(m, 'root', circle(0.011, 20), 0.057, 0.06, CENTRE, metal=True)
m.done()
