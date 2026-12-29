"""Anubis: a seated jackal-headed guardian on a plinth, 2.6 m high. Black stone with gold trim and glowing amber eyes.
Stands on z = 0, centred on x = y = 0, front towards -Y."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('anubis', 'Anubis', height=2.6, static=True)
BLACK, BLACK_LIT = '#2a2033', '#43354f'
GOLD, GOLD_LIT, AMBER, NOSE = '#f2b632', '#ffd46a', '#ffb02e', '#120d18'


def torus(mm, bone, c, R, r, color, n=28, k=8, **kw):
    """Ring around the vertical axis at point c, major radius R, tube radius r."""
    v = []
    for i in range(n):
        a = 2 * pi * i / n
        for j in range(k):
            b = 2 * pi * j / k; rr = R + r * cos(b)
            v.append(Vector(c) + Vector((cos(a) * rr, sin(a) * rr, r * sin(b))))
    f = []
    for i in range(n):
        for j in range(k):
            i1, j1 = (i + 1) % n, (j + 1) % k
            f.append([i * k + j, i * k + j1, i1 * k + j1, i1 * k + j])
    mm.raw(v, f, bone, color, **kw)


# plinth with a gold edge and gold frieze
m.box('root', (0, 0, .18), (1.6, 1.2, .36), BLACK, color2=BLACK_LIT, bevel=.1)
m.box('root', (0, 0, .375), (1.64, 1.24, .03), GOLD, metal=True, bevel=.3)
m.box('root', (0, -.605, .20), (1.3, .02, .16), GOLD, metal=True, bevel=.3)
# throne: seat, high back with a gold panel, and armrests ending in lion paws
m.box('root', (0, .05, .53), (1.0, .9, .30), BLACK, color2=BLACK_LIT, bevel=.12)
m.box('root', (0, .42, 1.30), (.96, .18, 1.46), BLACK, color2=BLACK_LIT, bevel=.12)
m.box('root', (0, .33, 1.28), (.66, .02, 1.14), GOLD, metal=True, bevel=.2)
m.box('root', (0, .33, 1.78), (.96, .04, .06), GOLD, metal=True, bevel=.2)
for x in (-.50, .50):
    m.box('root', (x, -.02, .74), (.16, .78, .16), BLACK, color2=BLACK_LIT, bevel=.2)
    m.ball('root', (x, -.40, .70), (.10, .11, .09), BLACK, color2=BLACK_LIT)
    m.box('root', (x, -.46, .58), (.14, .02, .14), GOLD, metal=True, bevel=.2)
# body: broad chest, shoulders, kilt across the lap, gold collar
m.box('root', (0, .04, 1.14), (.68, .50, .92), BLACK, color2=BLACK_LIT, bevel=.20)
m.box('root', (0, -.22, .78), (.70, .10, .30), BLACK, color2=BLACK_LIT, bevel=.3)
m.box('root', (0, -.24, .62), (.56, .02, .16), GOLD, metal=True, bevel=.3)
for s in (1, -1):
    m.ball('root', (s * .34, .02, 1.50), (.14, .14, .12), BLACK, color2=BLACK_LIT)
torus(m, 'root', (0, .0, 1.56), .19, .035, GOLD, metal=True)
torus(m, 'root', (0, .0, 1.50), .21, .02, GOLD, metal=True)
m.tube([(0, .02, 1.48), (0, .00, 1.78)], .115, BLACK, 'root', color2=BLACK_LIT)   # neck
# arms: from the shoulders, hands resting on the knees, gold armlets
for s in (1, -1):
    m.tube([(s * .36, .02, 1.46), (s * .42, -.28, 1.22), (s * .38, -.52, .94)], [.115, .10, .085], BLACK, 'root', color2=BLACK_LIT)
    m.ball('root', (s * .38, -.58, .90), (.10, .11, .09), BLACK, color2=BLACK_LIT)
    torus(m, 'root', (s * .38, -.52, .97), .092, .018, GOLD, metal=True)
# legs: thighs forward, shins down to feet on the plinth
for s in (1, -1):
    m.tube([(s * .22, .0, .72), (s * .24, -.56, .66)], [.17, .15], BLACK, 'root', color2=BLACK_LIT)
    m.tube([(s * .24, -.56, .66), (s * .24, -.74, .44)], [.15, .13], BLACK, 'root', color2=BLACK_LIT)
    m.box('root', (s * .24, -.84, .40), (.24, .46, .16), BLACK, color2=BLACK_LIT, bevel=.3)
# jackal head: skull, long snout, tall pointed ears
m.ball('root', (0, -.03, 1.97), (.22, .25, .21), BLACK, color2=BLACK_LIT)
m.tube([(0, -.12, 1.94), (0, -.48, 1.87)], [.15, .075], BLACK, 'root', color2=BLACK_LIT)
m.ball('root', (0, -.51, 1.86), (.04, .04, .04), NOSE, gloss=True)
for s in (1, -1):
    m.spike('root', (s * .11, .0, 2.14), (s * .14, .05, 2.60), .08, BLACK, color2=BLACK_LIT)
    m.ball('root', (s * .11, -.20, 2.02), .055, AMBER, glow=3, seg=10, rings=6)      # glowing eye
m.box('root', (0, -.02, 2.20), (.12, .06, .03), GOLD, metal=True, bevel=.3)          # gold brow band
m.done()
