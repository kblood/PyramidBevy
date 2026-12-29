"""Colossus: a seated pharaoh on a throne, 6 m high, facing -Y. Ground z = 0, centred on x = y = 0."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('colossus', 'Colossus', height=6.0, static=True)
STONE, MID, DARK, TOP = '#e8a75c', '#c07a3e', '#7d4a35', '#f2b46e'
TURQ, LAPIS, GOLD, EYE = '#2f8f8a', '#2b4fa8', '#f2b632', '#24160f'


def box(at, size, color=STONE, **kw):
    kw.setdefault('color2', TOP)
    m.box('root', at, size, color, **kw)


def tube(path, radii, color=STONE, flat=0.8, **kw):
    kw.setdefault('color2', TOP)
    m.tube(path, radii, color, 'root', flat=flat, **kw)


# plinth and throne
box((0, 0, 0.6), (3.6, 3.2, 1.2), MID, bevel=.06)
box((0, 0.0, 1.25), (3.0, 2.4, 0.3), DARK, bevel=.05)           # the plinth's top step
box((0, 1.05, 2.9), (2.9, 0.55, 3.4), STONE, bevel=.08)          # back slab, z 1.2..4.6
box((0, 0.7, 4.7), (2.2, 0.2, 0.5), MID, bevel=.08)              # the carved top rail of the slab
box((-1.35, -0.2, 1.9), (0.35, 2.2, 1.4), MID, bevel=.08)        # arms of the throne
box((1.35, -0.2, 1.9), (0.35, 2.2, 1.4), MID, bevel=.08)
box((0, -0.2, 1.5), (2.7, 2.0, 0.6), STONE, bevel=.08)           # seat, z 1.2..1.8

# legs: thighs forward over the seat, shins down to the feet
for s in (-1, 1):
    x = s * 0.8
    tube([(x, -0.1, 1.9), (x, -1.0, 2.0), (x, -1.7, 1.5), (x, -1.9, 0.9), (x, -1.9, 0.45)], [0.62, 0.6, 0.5, 0.44, 0.4], STONE, flat=0.9)
    box((x, -2.05, 0.2), (0.78, 1.1, 0.4), MID, bevel=.12)      # feet
    m.tube([(x, -1.9, 1.2), (x, -1.9, 0.95)], [0.6, 0.6], TURQ, 'root', flat=0.9)   # anklet

# torso, belt, shoulders, collar
tube([(0, 0.1, 2.2), (0, 0.0, 3.2), (0, -0.1, 4.2)], [1.02, 0.98, 0.9], STONE, flat=0.58)
m.tube([(0, 0.1, 2.5), (0, -0.1, 2.5)], [1.06, 1.1], GOLD, 'root', flat=0.6, metal=True)   # belt
for s in (-1, 1):
    m.ball('root', (s * 1.02, -0.1, 3.95), (0.5, 0.42, 0.46), STONE, color2=TOP)
arc = [-math.pi * 0.95 + i * math.pi * 0.8 / 12 for i in range(13)]          # the front half of the collar
m.tube([(0.78 * math.cos(a), -0.1 + 0.6 * math.sin(a), 4.3) for a in arc], [0.1] * 13, TURQ, 'root', seg=10, flat=1.0)   # usekh, turquoise
m.tube([(0.78 * math.cos(a), -0.1 + 0.6 * math.sin(a), 4.2) for a in arc], [0.05] * 13, GOLD, 'root', seg=8, metal=True)  # gold rim

# arms: upper arm down the side, forearm forward to the knee, hand on the knee
for s in (-1, 1):
    tube([(s * 1.1, -0.1, 3.9), (s * 1.2, -0.35, 3.0), (s * 0.95, -0.9, 2.5), (s * 0.85, -1.4, 2.2)],
         [0.36, 0.3, 0.27, 0.27], STONE, flat=0.9)
    m.ball('root', (s * 0.85, -1.6, 2.15), (0.3, 0.34, 0.26), STONE, color2=TOP)
    for k in range(3):                                           # fingers on the knee
        m.ball('root', (s * (0.72 + k * 0.1), -1.92, 2.02), (0.07, 0.1, 0.09), STONE, seg=8, rings=5)
    m.tube([(s * 1.2, -0.35, 3.45), (s * 1.2, -0.35, 3.2)], [0.42, 0.42], GOLD, 'root', seg=14, metal=True)   # armlet

# neck and head: the nemes headdress with turquoise and gold stripes falling to the shoulders
tube([(0, -0.1, 4.1), (0, -0.1, 4.6)], [0.42, 0.36], STONE, flat=0.9)
m.ball('root', (0, -0.12, 5.2), (0.5, 0.52, 0.58), STONE, color2=TOP)           # the head
m.ball('root', (0, -0.5, 5.12), (0.36, 0.22, 0.44), STONE, color2=TOP)          # the broad face
m.ball('root', (0, 0.0, 5.36), (0.66, 0.66, 0.64), TURQ, color2='#48a9a3')      # the nemes cloth, wrapped over the skull
m.ball('root', (0, -0.36, 5.3), (0.5, 0.36, 0.52), STONE, color2=TOP)           # the face, in front of the cloth
m.ball('root', (0, -0.62, 5.2), (0.22, 0.1, 0.3), STONE, color2=TOP)            # the brow and cheeks
m.box('root', (0, -0.62, 5.56), (0.9, 0.12, 0.1), GOLD, metal=True, bevel=.03)  # gold band across the brow
for s in (-1, 1):
    box((s * 0.66, -0.12, 4.75), (0.3, 0.34, 1.55), TURQ, color2='#48a9a3', bevel=.06)   # lappet
    for z in (4.2, 4.5, 4.8, 5.1):
        box((s * 0.66, -0.3, z), (0.34, 0.05, 0.07), GOLD, metal=True, bevel=.02)           # gold stripes
    m.ball('root', (s * 0.2, -0.66, 5.24), (0.1, 0.05, 0.07), EYE, gloss=True, seg=10, rings=6)   # eyes
    m.ball('root', (s * 0.2, -0.68, 5.27), (0.14, 0.035, 0.1), '#1c1c24', seg=10, rings=6)       # kohl line
m.box('root', (0, -0.5, 5.52), (0.4, 0.2, 0.12), GOLD, metal=True, bevel=.03)
m.spike('root', (0, -0.52, 5.5), (0, -0.52, 5.95), 0.07, GOLD, metal=True)                        # uraeus
tube([(0, -0.58, 4.85), (0, -0.7, 4.6), (0, -0.66, 4.45)], [0.075, 0.07, 0.06], GOLD, flat=1.0, metal=True)   # false beard
m.ball('root', (0, -0.68, 4.9), (0.15, 0.08, 0.12), GOLD, metal=True, seg=10, rings=6)            # beard tip

m.done()
