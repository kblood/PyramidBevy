"""Sphinx: a lying sphinx on a plinth, 6 m long, the face towards -Y, on the ground at z = 0, centred on x = y = 0.

Striped nemes in turquoise and gold, a broken nose, kohl eyes, a false beard.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('sphinx', 'Sphinx', height=4.5, static=True)
STONE, MID, DARK, TOP = '#e8a75c', '#c07a3e', '#7d4a35', '#f2b46e'
TURQ, TURQ2, GOLD, EYE = '#2f8f8a', '#48a9a3', '#f2b632', '#24160f'


def box(at, size, color=STONE, **kw):
    kw.setdefault('color2', TOP)
    m.box('root', at, size, color, **kw)


def tube(path, radii, color=STONE, flat=0.8, **kw):
    kw.setdefault('color2', TOP)
    m.tube(path, radii, color, 'root', flat=flat, **kw)


def ball(at, r, color=STONE, **kw):
    kw.setdefault('color2', TOP)
    m.ball('root', at, r, color, **kw)


# plinth: a cut block with a darker cornice and a band of carving at its foot
box((0, 0, 0.5), (4.6, 6.8, 1.0), MID, bevel=.06)
box((0, 0, 1.08), (4.8, 7.0, 0.16), DARK, bevel=.05)
for y in (-2.9, 2.9):
    box((0, y, 0.25), (4.7, 0.18, 0.2), DARK, bevel=.03)

# body: the long couchant torso, the chest forward, the haunches back
ball((0, 0.5, 2.3), (1.45, 2.3, 1.25))
ball((0, -1.3, 2.2), (1.35, 1.0, 1.3))
for s in (-1, 1):
    ball((s * 0.95, 1.9, 2.05), (0.75, 1.25, 1.0))                       # hind haunches
    tube([(s * 0.65, -1.8, 1.4), (s * 0.7, -2.6, 0.9), (s * 0.7, -3.0, 0.45)], [0.5, 0.46, 0.4], STONE, flat=0.9)   # fore legs
    box((s * 0.7, -3.25, 0.32), (0.7, 0.8, 0.64), STONE, bevel=.14)     # paws, flat on the plinth
    for k in range(3):
        ball((s * (0.55 + 0.15 * k), -3.7, 0.14), (0.06, 0.06, 0.06), GOLD, metal=True, seg=8, rings=5)   # claws
    tube([(s * 1.0, 2.9, 1.35), (s * 1.2, 3.5, 0.9), (s * 0.7, 3.8, 0.6)], [0.4, 0.3, 0.25], STONE, flat=0.9)   # the tail, curled

# head: the nemes falls behind the ears and over the shoulders, stripes of turquoise and gold
ball((0, -1.55, 3.55), (0.86, 0.96, 0.9), STONE)                       # the head
ball((0, -1.4, 3.7), (1.02, 1.08, 0.96), TURQ, color2=TURQ2)          # the nemes cloth
ball((0, -2.25, 3.5), (0.58, 0.32, 0.62), STONE)                       # the face
for s in (-1, 1):
    box((s * 1.0, -1.45, 2.75), (0.3, 1.8, 1.8), TURQ, color2=TURQ2, bevel=.06)     # the flaps
    for z in (2.2, 2.55, 2.9):
        box((s * 1.02, -1.45, z), (0.34, 1.82, 0.08), GOLD, metal=True, bevel=.02)   # gold stripes
    ball((s * 0.34, -2.46, 3.75), (0.2, 0.08, 0.1), EYE, gloss=True, seg=10, rings=6)   # kohl eyes
    ball((s * 0.34, -2.47, 3.78), (0.12, 0.05, 0.05), '#1c1c24', seg=10, rings=6)
# the broken nose: a flat stump, nothing sticks out
box((0, -2.5, 3.45), (0.12, 0.08, 0.16), DARK, bevel=.02)
box((0, -2.62, 3.82), (0.9, 0.1, 0.14), GOLD, metal=True, bevel=.03)      # gold band over the brow
# a braided false beard, curved, under the chin
tube([(0, -2.3, 3.0), (0, -2.65, 2.55), (0, -2.55, 2.05), (0, -2.35, 1.75)], [0.12, 0.11, 0.1, 0.08], GOLD, flat=1.0, metal=True)
m.spike('root', (0, -2.55, 4.1), (0, -2.6, 4.45), 0.08, GOLD, metal=True)    # uraeus

m.done()
