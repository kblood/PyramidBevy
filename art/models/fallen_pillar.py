"""Fallen pillar: a broken papyrus column lying along X, 2.8 m long, 0.75 m thick, with a flared base and rubble."""
import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('fallen_pillar', 'Fallen pillar', height=0.75, static=True)
ZC, SAND, SAND2 = 0.375, '#d99a52', '#e8a75c'
NT = 36


def radius(x):
    if x < -1.3: return 0.44                                   # flared base of the column
    if x < -1.22: return 0.44 - 0.065 * (x + 1.3) / 0.08
    if -0.03 < x < 0.03: return 0.39                           # drum joint
    if x > 1.2: return 0.375 - 0.04 * (x - 1.2) / 0.2
    return 0.375


def ring(x, r, jag=0.0, seed=0.0):
    pts = []
    for j in range(NT):
        th = TAU * j / NT
        flute = 1 - 0.035 * abs(math.cos(6 * th))             # twelve flutes
        g = max(0.0, nz(math.cos(th), math.sin(th), seed, 2.0))   # ragged break
        xx = x - jag * g
        rr = r * flute * (1 - 0.12 * jag * g)
        pts.append((xx, rr * math.cos(th), ZC + rr * math.sin(th)))
    return pts


xs = [-1.4, -1.3, -1.22, -0.8, -0.4, -0.03, 0.03, 0.4, 0.8, 1.2]
rings = [ring(x, radius(x)) for x in xs]
rings.append(ring(1.3, radius(1.3), jag=0.1, seed=0.4))   # broken top: the last three rings are jagged
rings.append(ring(1.4, 0.33, jag=0.22, seed=0.9))
loft(m, 'root', rings, SAND, color2=SAND2)

# rubble round the foot of the column
rng = random.Random(5)
COLS = ['#e8a75c', '#c07a3e', '#d99a52', '#7d4a35']
for k in range(9):
    x = rng.uniform(-1.3, 1.5); s = rng.uniform(0.16, 0.3); side = 1 if k % 2 else -1
    y = side * rng.uniform(0.42, 0.62)
    block(m, 'root', (x, y, s * 0.4), (s * 1.4, s, s * 0.8), COLS[k % 4], rz_deg=rng.uniform(0, 180), rx_deg=rng.uniform(-8, 8), bevel=0.2)
m.done()
