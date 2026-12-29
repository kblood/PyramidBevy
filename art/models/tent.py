"""Tent: a small canvas expedition tent with crates, a lantern and a rolled map. About 1.5 m high, on the ground at z = 0.

The tent is 2.4 m wide (x), 1.8 m deep (y), with its door in the front (-Y). Centred on x = y = 0 for the tent itself;
the crates are to the right (+X), the lantern to the left, the map in front.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('tent', 'Tent', height=1.5, static=True)
CANVAS, CANVAS2 = '#ead9b0', '#cbb385'
TEAL, DOOR = '#2f8f8a', '#24160f'
WOOD, WOOD2, WOOD_D = '#8a4b2b', '#c07a3e', '#6b2f2a'
BRASS, PAPER, ROPE = '#f2b632', '#ead9b0', '#7d4a35'
W, D, RIDGE = 1.2, 0.9, 1.4          # half width, half depth, ridge height


def quad(pts, color, color2=None, both=True, **kw):
    """A piece of canvas, seen from both sides."""
    v = [Vector(p) for p in pts]
    faces = [[0, 1, 2, 3]] if len(v) == 4 else [[0, 1, 2]]
    if both: faces = faces + [list(reversed(f)) for f in faces]
    m.raw(v, faces, 'root', color, color2=color2 or color, shade=.08, **kw)


# the tent: two long roof panels meeting at the ridge, two gable ends
quad([(-W, -D, 0), (-W, D, 0), (0, D, RIDGE), (0, -D, RIDGE)], CANVAS, CANVAS2)
quad([(W, -D, 0), (0, -D, RIDGE), (0, D, RIDGE), (W, D, 0)], CANVAS, CANVAS2)
quad([(-W, D, 0), (W, D, 0), (0, D, RIDGE)], CANVAS2)                      # back gable
# front gable with the door: a dark opening in front of it
quad([(-W, -D, 0), (W, -D, 0), (0, -D, RIDGE)], CANVAS2)
quad([(-0.42, -D - 0.01, 0), (0.42, -D - 0.01, 0), (0.42, -D - 0.01, 1.0), (-0.42, -D - 0.01, 1.0)], DOOR, both=False)
for s in (-1, 1):                                                                     # teal hem along the base of each roof panel
    m.tube([(s * W, -D - 0.01, 0.04), (s * W, D + 0.01, 0.04)], [0.035, 0.035], TEAL, 'root', seg=6)
m.tube([(0, -D - 0.02, RIDGE), (0, D + 0.02, RIDGE)], [0.035, 0.035], ROPE, 'root', seg=6)            # ridge pole
for s in (-1, 1):
    m.tube([(s * W, -D, 0.0), (s * (W + 0.55), -D - 0.1, 0.0)], [0.02, 0.02], ROPE, 'root', seg=6)   # guy ropes
    m.ball('root', (s * (W + 0.55), -D - 0.1, 0.0), (0.05, 0.05, 0.03), BRASS, metal=True, seg=8, rings=5)  # pegs

# crates to the right: two stacked, one small beside
m.box('root', (1.9, -0.3, 0.3), (0.6, 0.6, 0.6), WOOD, color2=WOOD2, bevel=.05)
m.box('root', (1.9, -0.3, 0.8), (0.56, 0.56, 0.42), WOOD2, color2=WOOD2, bevel=.05)
m.box('root', (1.9, 0.2, 0.15), (0.42, 0.45, 0.3), WOOD_D, color2=WOOD, bevel=.05)
m.box('root', (1.62, -0.3, 0.16), (0.05, 0.62, 0.05), BRASS, metal=True, bevel=.01)     # brass bands
m.tube([(1.9, -0.6, 0.0), (1.9, -0.6, 1.1)], [0.012, 0.012], ROPE, 'root', seg=5)

# lantern on the left: a brass cage with a warm flame
m.tube([(-2.0, 0.2, 0.0), (-2.0, 0.2, 0.9)], [0.03, 0.03], WOOD_D, 'root', seg=6)
m.box('root', (-2.0, 0.2, 0.98), (0.2, 0.2, 0.22), BRASS, metal=True, bevel=.04)
m.ball('root', (-2.0, 0.2, 1.0), (0.07, 0.07, 0.09), '#ffd27a', glow=4, seg=10, rings=6)
m.lathe('root', (-2.0, 0.2, 1.12), [(0.14, 0.0), (0.04, 0.08), (0.0, 0.14)], BRASS, seg=12, metal=True)   # top cap

# the rolled map in front, with a band of teal
m.tube([(-0.45, -1.25, 0.1), (0.45, -1.25, 0.1)], [0.1, 0.1], PAPER, 'root', seg=10, color2=CANVAS2)
m.tube([(-0.2, -1.25, 0.1), (-0.17, -1.25, 0.1)], [0.105, 0.105], TEAL, 'root', seg=10)
m.tube([(0.2, -1.25, 0.1), (0.23, -1.25, 0.1)], [0.105, 0.105], TEAL, 'root', seg=10)

m.done()
