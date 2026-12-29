"""Pillar: a papyrus-bundle column, 3.4 m high, 0.75 m thick, with a painted capital (abacus and papyrus flare) and base.
Stands on z = 0, centred on x = y = 0."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('pillar', 'Pillar', height=3.4, static=True)
SAND_LIT, SAND_MID, SAND_DARK = '#e8a75c', '#c07a3e', '#7d4a35'
GOLD, TURQ, LAPIS = '#f2b632', '#2f8f8a', '#2b4fa8'
PAPYRUS, PAPYRUS_LIT = '#8a7a3e', '#b89a52'


def torus(mm, bone, c, R, r, color, n=32, k=8, **kw):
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


# base: a painted plinth with a turquoise band
m.box('root', (0, 0, .11), (.84, .84, .22), SAND_DARK, color2=SAND_MID, bevel=.12)
m.box('root', (0, 0, .245), (.78, .78, .05), TURQ, bevel=.2)
m.box('root', (0, 0, .29), (.74, .74, .04), SAND_MID, color2=SAND_LIT, bevel=.2)

# shaft: six papyrus stalks bound around a core
R_STALK = .22
for k in range(6):
    a = 2 * pi * k / 6 + pi / 6
    x, y = R_STALK * cos(a), R_STALK * sin(a)
    m.tube([(x, y, .26), (x * .98, y * .98, 1.5), (x * .95, y * .95, 2.9)], [.14, .13, .12], PAPYRUS, 'root', color2=PAPYRUS_LIT)
m.tube([(0, 0, .26), (0, 0, 2.95)], .26, PAPYRUS, 'root', color2=PAPYRUS_LIT)
# binding rings
for z, col in ((.62, TURQ), (1.5, LAPIS), (2.42, TURQ)):
    torus(m, 'root', (0, 0, z), .365, .04, col)
    torus(m, 'root', (0, 0, z), .372, .012, GOLD, metal=True)

# capital: papyrus flare, then the abacus
m.lathe('root', (0, 0, 0), [(.24, 2.90), (.30, 2.98), (.38, 3.08), (.44, 3.18), (.46, 3.25)], TURQ, color2=TURQ)
# papyrus umbel: fronds spread out from under the abacus, drooping at the tips
for k in range(10):
    a = 2 * pi * k / 10 + .1
    c, s = cos(a), sin(a)
    m.tube([(.30 * c, .30 * s, 3.13), (.48 * c, .48 * s, 3.22), (.60 * c, .60 * s, 3.18)], [.035, .03, .02], PAPYRUS_LIT, 'root', color2=PAPYRUS)
m.box('root', (0, 0, 3.33), (.86, .86, .15), LAPIS, color2=LAPIS, bevel=.15)
m.box('root', (0, 0, 3.27), (.90, .90, .02), GOLD, metal=True, bevel=.3)
m.done()
