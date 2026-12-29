"""The pyramid: stepped sandstone courses of jittered cut blocks, a recess at the front for the portal, sand at the foot.

Coordinates: base centred on x = y = 0, ground z = 0, front (recess) towards -Y. The recess is x -7..7, z 0..10, and it
goes back to y = -19, where the portal's facade stands (portal origin at x 0, y -19, z 0). The recess is empty of blocks.
The shell is 3 m thick (the inside is hollow: it is never seen from outside).
"""
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('pyramid', 'Pyramid', height=40, static=True)
rng = random.Random(11)
BASE, TOP = 31.0, 40.0                     # half width at the ground, height
REC_X, REC_Z, REC_Y = 7.0, 10.0, -19.0     # recess: x -7..7, up to z 10, back wall at y -19
DEPTH = 3.0                                # shell thickness of the blocks
TONES = ['#e8a75c', '#e8a75c', '#dc9550', '#c98348', '#c07a3e', '#a96a3a', '#7d4a35']
TOPS = ['#f2b46e', '#eeaa62', '#f0bb7c', '#e8a75c']
# outward faces of a box; vertex k = (x bit 0, y bit 1, z bit 2)
FACES = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]


def stone(x0, x1, y0, y1, z0, z1, color=None, top=None, jit=0.06, chip=False, joint=0.04):
    """One cut block with jittered corners, so no two are alike. chip: one top corner broken off.
    joint: each face is set in by this much, so the dark mortar line shows between blocks."""
    g = min(joint, (x1 - x0) / 4, (y1 - y0) / 4, (z1 - z0) / 4)
    x0, x1, y0, y1, z0, z1 = x0 + g, x1 - g, y0 + g, y1 - g, z0 + g, z1 - g
    xs, ys, zs = (x0, x1), (y0, y1), (z0, z1)
    v = [[xs[k & 1] + rng.uniform(-jit, jit), ys[(k >> 1) & 1] + rng.uniform(-jit, jit), zs[(k >> 2) & 1] + rng.uniform(-jit, jit)]
         for k in range(8)]
    if chip:
        v[rng.choice((4, 5, 6, 7))][2] -= rng.uniform(0.25, 0.5)
    m.raw(v, FACES, 'root', color or rng.choice(TONES), color2=top or rng.choice(TOPS))


def course_heights():
    """Courses of 1.3 to 1.8 m. One course line falls on the recess ceiling (z 10); the last one is not a sliver."""
    hs, z = [], 0.0
    while z < TOP - 1e-3:
        h = rng.uniform(1.3, 1.8)
        if z < REC_Z < z + h: h = REC_Z - z
        if TOP - (z + h) < 0.7: h = TOP - z
        hs.append(h); z += h
    return hs


def runs(lo, hi, cuts=()):
    """Splits lo..hi into blocks of 0.9 to 2.4 m; cuts are extra joints (the recess edges)."""
    pts, s = [lo], lo
    while True:
        s += rng.uniform(0.9, 2.4)
        if s >= hi - 0.6: break
        pts.append(s)
    pts.append(hi)
    pts += [c for c in cuts if lo < c < hi]
    pts = sorted(set(pts))
    return list(zip(pts, pts[1:]))


z = 0.0
for h in course_heights():
    z0, z1 = z, z + h; z = z1
    half = max(BASE * (1 - z0 / TOP) + rng.uniform(-0.12, 0.12), 0.8)
    d = min(DEPTH, half * 0.9)
    low = z0 < REC_Z
    # front (-Y) and back (+Y): full width, with the recess cut out of the front course
    for a, b in runs(-half, half, (-REC_X, REC_X) if low else ()):
        if low and -REC_X < (a + b) / 2 < REC_X: continue
        if z0 < 16 and rng.random() < 0.05: continue                 # a missing block
        stone(a, b, -half, -half + d, z0, z1, chip=rng.random() < 0.06)
    for a, b in runs(-half, half):
        if z0 < 16 and rng.random() < 0.05: continue
        stone(a, b, half - d, half, z0, z1, chip=rng.random() < 0.06)
    # left and right (-X, +X): between the front and back courses
    for a, b in runs(-(half - d), half - d):
        if z0 < 16 and rng.random() < 0.05: continue
        stone(-half, -half + d, a, b, z0, z1, chip=rng.random() < 0.06)
        stone(half - d, half, a, b, z0, z1, chip=rng.random() < 0.06)

# recess walls and ceiling, so the empty pocket has edges
stone(REC_X, REC_X + 0.6, -28.5, REC_Y + 0.5, 0, REC_Z, '#c07a3e', '#dc9550', jit=0.04)
stone(-REC_X - 0.6, -REC_X, -28.5, REC_Y + 0.5, 0, REC_Z, '#c07a3e', '#dc9550', jit=0.04)
stone(-REC_X - 0.6, REC_X + 0.6, -31.5, REC_Y + 0.5, REC_Z, REC_Z + 1.0, '#c98348', '#e8a75c', jit=0.04)


def sand_h(x, y):
    """Height of the drift at (x, y): piled against the base, wind-shaped, with a ragged outer edge. 0 inside and far out."""
    d = max(abs(x), abs(y)) - BASE
    if d < 0: return 0.0
    if abs(x) < REC_X + 0.6 and y < REC_Y + 0.5: return min(0.35, 0.35 * (1 - d / 3))   # the recess stays clear
    edge = 9.0 + 3.5 * noise.noise(Vector((x * 0.06, y * 0.06, 3.1)))
    if d > edge: return 0.0
    ridge = 0.75 + 0.35 * noise.noise(Vector((x * 0.13, y * 0.07, 7.3))) + 0.2 * noise.noise(Vector((x * 0.4, y * 0.31, 1.9)))
    return 2.1 * (1 - d / edge) ** 1.7 * max(ridge, 0.15)


def sand():
    """The drift at the foot, as one grid over the ground around the base."""
    s, R = 1.5, 46.0
    n = int(2 * R / s) + 1
    idx, V, F = {}, [], []

    def vid(i, j):
        if (i, j) not in idx:
            x, y = -R + i * s, -R + j * s
            hgt = sand_h(x, y)
            V.append([x, y, hgt + (rng.uniform(-0.04, 0.04) if hgt > 0 else 0.0)])
            idx[(i, j)] = len(V) - 1
        return idx[(i, j)]

    lit, shade = [], []                          # two tones of sand: wind-swept sun-side and older, darker drift
    for i in range(n - 1):
        for j in range(n - 1):
            x, y = -R + (i + .5) * s, -R + (j + .5) * s
            if max(abs(x), abs(y)) - BASE > 16: continue
            if max(sand_h(-R + i * s, -R + j * s), sand_h(-R + (i + 1) * s, -R + j * s),
                   sand_h(-R + (i + 1) * s, -R + (j + 1) * s), sand_h(-R + i * s, -R + (j + 1) * s)) < 0.02: continue
            quad = [vid(i, j), vid(i + 1, j), vid(i + 1, j + 1), vid(i, j + 1)]
            (lit if noise.noise(Vector((x * 0.2, y * 0.2, 5.5))) > -0.05 else shade).append(quad)
    m.raw(V, lit, 'root', '#e0a060', color2='#f2c283')
    m.raw(V, shade, 'root', '#b8793f', color2='#d9a163')


def rubble():
    """Fallen blocks and chips lying in the sand near the foot."""
    for _ in range(18):
        side = rng.random()
        for _ in range(20):
            x, y = rng.uniform(-40, 40), rng.uniform(-40, 40)
            dd = max(abs(x), abs(y)) - BASE
            if 0.8 < dd < 8 and sand_h(x, y) > 0.2 and not (abs(x) < REC_X + 2 and y < REC_Y + 2): break
        s = rng.uniform(0.5, 1.3); z = max(sand_h(x, y) - 0.25, 0.0)
        stone(x - s / 2, x + s / 2, y - s * 0.4, y + s * 0.4, z, z + s * 0.55, rng.choice(TONES[3:]), jit=0.08, joint=0.0)


sand()
rubble()
m.done()
