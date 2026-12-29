"""Sconce: a bronze wall torch holder. Back plate on the wall at y = 0, the bracket sticks out towards -Y by 0.35 m.
Origin at the wall point behind the cup. The cup rim is at z 0.3 above the origin. The torch is not included."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('sconce', 'Sconce', height=.30, static=True)
BRONZE, BRONZE_LIT, BRONZE_DARK = '#9a6a2a', '#d49a48', '#5e3d16'
GOLD = '#f2b632'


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


# back plate on the wall, with rivets
m.box('root', (0, -.01, 0), (.14, .02, .26), BRONZE, color2=BRONZE_LIT, metal=True, bevel=.2)
for x in (-.05, .05):
    for z in (-.08, .08):
        m.ball('root', (x, -.024, z), .012, GOLD, metal=True, seg=8, rings=5)
# bracket: an arm from the plate to the cup, and a strut below
m.tube([(0, -.02, .08), (0, -.12, .13), (0, -.20, .15), (0, -.26, .16)], [.03, .02, .02, .022], BRONZE, 'root', metal=True)
m.tube([(0, -.02, -.07), (0, -.08, .02), (0, -.16, .12)], [.02, .018, .022], BRONZE_DARK, 'root', metal=True)   # strut, joins the arm
# cup: outside from the foot up to the rim at z 0.30, inside back down to a floor at z 0.20
CUP = [(.05, .00), (.07, .02), (.085, .07), (.088, .12), (.09, .14), (.08, .14), (.07, .10), (.055, .05), (.045, .04)]
m.lathe('root', (0, -.27, .16), CUP, BRONZE, color2=BRONZE_LIT, metal=True)
torus(m, 'root', (0, -.27, .30), .086, .012, GOLD, metal=True)
m.done()
