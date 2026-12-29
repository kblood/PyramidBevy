"""Camel: a lying, saddled cartoon dromedary with two bags and a smug face. 1.7 m high, on the ground at z = 0.

Faces -Y: the head and neck are at the front, the tail at the back. Centred on x = y = 0.
The whole thing is built at full size and then scaled, so it reads well at its real height.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('camel', 'Camel', height=1.7, static=True)
SAND, SAND2 = '#e8a75c', '#f2c283'
COAT, COAT2 = '#e2b982', '#f4d9a8'          # the pale coat
DARK, LEG = '#a87444', '#c08a5a'
SADDLE, SADDLE2 = '#c8452c', '#e0a04a'      # carnelian blanket
LAPIS, GOLD, BAG, BAG2, EYE = '#2b4fa8', '#f2b632', '#8a4b2b', '#c07a3e', '#24160f'
SCALE = 0.78                                  # overall: the built camel is a bit too big


def ball(at, r, color=COAT, **kw):
    kw.setdefault('color2', COAT2)
    m.ball('root', at, r, color, **kw)


def box(at, size, color=COAT, **kw):
    kw.setdefault('color2', COAT2)
    m.box('root', at, size, color, **kw)


def tube(path, radii, color=COAT, flat=0.8, **kw):
    kw.setdefault('color2', COAT2)
    m.tube(path, radii, color, 'root', flat=flat, **kw)


# body: the barrel of the lying body, the chest forward, the hump behind the saddle
ball((0, 0.2, 0.78), (0.62, 1.05, 0.52))
ball((0, -0.85, 0.78), (0.6, 0.5, 0.56))
ball((0, 0.6, 1.3), (0.4, 0.42, 0.4))
# folded legs tucked under the body: front ones forward, back ones under the rump
for s in (-1, 1):
    tube([(s * 0.36, -0.7, 0.38), (s * 0.4, -1.0, 0.2), (s * 0.38, -1.12, 0.1)], [0.15, 0.13, 0.12], LEG, flat=0.8)
    box((s * 0.38, -1.18, 0.07), (0.3, 0.42, 0.14), LEG, bevel=.05)
    ball((s * 0.42, 0.85, 0.3), (0.22, 0.38, 0.22), LEG)
    box((s * 0.42, 1.12, 0.1), (0.3, 0.34, 0.16), LEG, bevel=.05)

# the saddle blanket with lapis edging, and the two bags that hang from it
box((0, 0.0, 1.24), (0.98, 1.1, 0.1), SADDLE, color2=SADDLE2, bevel=.05)
box((0, 0.0, 1.3), (1.04, 1.16, 0.03), LAPIS, bevel=.02)
box((0, -0.5, 1.33), (0.82, 0.1, 0.12), GOLD, metal=True, bevel=.03)     # gold tassels bar
for s in (-1, 1):
    box((s * 0.74, 0.05, 0.8), (0.22, 0.72, 0.62), BAG, color2=BAG2, bevel=.07)
    box((s * 0.74, 0.05, 1.04), (0.26, 0.76, 0.1), BAG2, bevel=.04)          # the flap
    box((s * 0.86, 0.05, 0.86), (0.04, 0.16, 0.12), GOLD, metal=True, bevel=.02)   # the buckle

# neck arching up and forward, the head turned a little, smug
tube([(0, -0.8, 0.98), (0, -1.05, 1.35), (0, -1.22, 1.68)], [0.36, 0.27, 0.23], COAT, flat=0.85)
ball((0, -1.3, 1.9), (0.25, 0.38, 0.25), COAT)                            # the head
ball((0, -1.66, 1.83), (0.2, 0.2, 0.19), COAT)                            # the muzzle
for s in (-1, 1):
    m.spike('root', (s * 0.16, -1.05, 2.12), (s * 0.2, -0.98, 2.38), 0.07, COAT, seg=8, color2=COAT2)   # ears
    ball((s * 0.19, -1.52, 1.98), (0.07, 0.04, 0.05), EYE, gloss=True, seg=10, rings=6)               # half-shut eyes
    box((s * 0.19, -1.5, 2.04), (0.18, 0.05, 0.05), DARK, bevel=.02, taper=1.0)                        # heavy lid
    ball((s * 0.1, -1.84, 1.8), (0.04, 0.03, 0.04), EYE, gloss=True, seg=8, rings=5)                   # nostrils
tube([(-0.12, -1.85, 1.74), (0.0, -1.89, 1.7), (0.12, -1.86, 1.75)], [0.028, 0.028, 0.028], EYE, flat=1.0)   # the smirk
ball((0, -1.3, 1.67), (0.18, 0.26, 0.2), DARK)                              # throat fold, a shade

# the tail at the back and a tuft at the end
tube([(0, 1.2, 0.85), (0.04, 1.38, 0.62), (0.08, 1.46, 0.42)], [0.05, 0.045, 0.04], DARK, flat=1.0)
ball((0.08, 1.48, 0.38), (0.06, 0.06, 0.09), DARK)

# scale the whole thing down to its size
m.v = [v * SCALE for v in m.v]
m.done()
