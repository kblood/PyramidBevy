"""Relic stone: white feather on sky-teal, diamond tile."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('relic_feather', 'Relic: feather', height=0.06, static=True)
tile(m, 'root', [(0, 0.092), (0.092, 0), (0, -0.092), (-0.092, 0)], '#43b7c4', gloss=True)
n = 12
right = [(0.012 * t + 0.02 * math.sin(math.pi * t) ** 0.6, -0.068 + 0.136 * t) for t in [k / n for k in range(n)]]
left = [(0.012 * t - 0.018 * math.sin(math.pi * t) ** 0.6, -0.068 + 0.136 * t) for t in [k / n for k in range(n, 0, -1)]]
vane = xform(right + left, rot=-25)
extrude(m, 'root', vane, 0.049, 0.055, '#fbf7ea', gloss=True)                 # the vane, white
quill = [(0.0, -0.08), (0.004, -0.08), (0.004, 0.08), (0.0, 0.08)]
quill = xform([(0.0, -0.08), (0.0035, -0.08), (0.0035, 0.07), (0.0, 0.07)], rot=-25)
extrude(m, 'root', quill, 0.052, 0.058, '#e8d9ae')                            # the quill, on top
m.done()
