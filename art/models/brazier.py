"""Brazier: a bronze fire bowl on three lion legs. Charred wood and embers inside, glow from below. NO flame: the game adds that.
Rim at z 0.95. Stands on z = 0, centred, front towards -Y."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('brazier', 'Brazier', height=.95, static=True)
BRONZE, BRONZE_LIT, BRONZE_DARK = '#9a6a2a', '#d49a48', '#5e3d16'
CHAR, EMBER, GLOW = '#2a1a10', '#ff8a2a', '#ff6a1a'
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


# bowl: outside up to the rim at z 0.95, inside back down to a floor at z 0.62
BOWL = [(0.13, 0.40), (0.19, 0.43), (0.28, 0.55), (0.36, 0.76), (0.40, 0.88), (0.42, 0.93), (0.42, 0.95),
        (0.38, 0.95), (0.36, 0.90), (0.33, 0.80), (0.27, 0.70), (0.18, 0.63), (0.10, 0.62)]
m.lathe('root', (0, 0, 0), BOWL, BRONZE, color2=BRONZE_LIT, metal=True)
torus(m, 'root', (0, 0, 0.93), 0.41, 0.03, BRONZE_DARK, metal=True)           # rim band
torus(m, 'root', (0, 0, 0.55), 0.285, 0.024, BRONZE_DARK, metal=True)         # low band
torus(m, 'root', (0, 0, 0.79), 0.375, 0.022, GOLD, metal=True)                # gold band under the rim

# three lion legs at -90, 30 and 150 degrees (one faces the front)
for a in (-90, 30, 150):
    t = a * pi / 180
    d = (cos(t), sin(t)); tg = (-d[1], d[0])
    p = lambda r, z: (r * d[0], r * d[1], z)
    m.tube([p(.30, .0), p(.28, .12), p(.25, .26), p(.21, .38), p(.19, .44)], [.085, .065, .07, .085, .10], BRONZE, 'root', metal=True)
    m.ball('root', p(.33, .05), (.10, .10, .06), BRONZE_LIT, metal=True)                       # paw
    for k in (-1, 0, 1):                                                                        # three toes
        m.ball('root', (p(.37, .03)[0] + tg[0] * k * .045, p(.37, .03)[1] + tg[1] * k * .045, .03), .034, BRONZE_LIT, metal=True, seg=8, rings=5)
    m.ball('root', p(.24, .48), (.095, .10, .09), BRONZE_LIT, metal=True)                       # lion head
    torus(m, 'root', p(.23, .47), .10, .035, BRONZE_DARK, metal=True)                          # mane ruff
    m.ball('root', p(.31, .45), (.05, .05, .04), BRONZE_LIT, metal=True)                        # muzzle
    for k in (-1, 1):
        m.ball('root', (p(.31, .50)[0] + tg[0] * k * .03, p(.31, .50)[1] + tg[1] * k * .03, .52), .016, GOLD, metal=True, seg=6, rings=4)

# charred logs on the floor, a glowing bed under them and embers
m.tube([(-.20, -.10, .66), (.22, .05, .71)], .06, CHAR, 'root', color2='#3a2a1a')
m.tube([(-.05, .14, .68), (.20, -.12, .67)], .05, CHAR, 'root', color2='#3a2a1a')
m.ball('root', (0, 0, .64), (.27, .27, .03), GLOW, glow=3, seg=20, rings=6)
for x, y, z, r in ((-.10, .02, .74, .05), (.08, .08, .73, .04), (.02, -.09, .72, .045), (-.16, .10, .71, .035),
                   (.14, -.02, .72, .035), (-.02, .16, .71, .03)):
    m.ball('root', (x, y, z), r, '#ff5a10', glow=3, seg=8, rings=5)
m.done()
