"""Palm: a curved, ringed trunk, eleven arched fronds of many leaflets, a cluster of dates. About 6 m high, ground z = 0.

The trunk leans towards +X. The crown is at (0.9, 0, 5.5). Static: everything on the bone 'root'.
"""
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('palm', 'Palm', height=6.0, static=True)
rng = random.Random(21)
TRUNK, TRUNK_T, RING = '#8a5a36', '#b98050', '#5a3a24'
LEAF, LEAF_T, RACH = '#2f8f8a', '#55b0a8', '#1f6b6d'
DATE, DATE_T = '#8a4b2b', '#c46a3a'
H, LEAN, FRONDS, L, TRUNK_R = 5.5, 0.9, 11, 2.9, 0.31       # trunk height, lean, number of fronds, frond length, base radius


def P(t):
    """Point on the trunk axis, t 0 at the ground, 1 at the crown."""
    return Vector((LEAN * t * t, 0.0, H * t))


def R(t):
    return TRUNK_R - 0.09 * t


# trunk, then the rings, a little proud of the bark
m.tube([P(i / 12) for i in range(13)], [R(i / 12) for i in range(13)], TRUNK, 'root', seg=14, color2=TRUNK_T)
for k in range(18):
    t = (k + 0.5) / 18
    p = P(t); tan = (P(t + 0.01) - P(t - 0.01)).normalized(); r = R(t) * 1.12
    m.tube([p - tan * 0.04, p + tan * 0.04], [r, r], RING, 'root', seg=14)
C = P(1.0)

# fronds: a rachis that arches out and down, leaflets on both sides, pointing out and down
for i in range(FRONDS):
    a = 2 * pi * i / FRONDS + rng.uniform(-0.18, 0.18)
    u = Vector((math.cos(a), math.sin(a), 0.0))
    side = u.cross(Vector((0, 0, 1))).normalized()
    ln = L * rng.uniform(0.9, 1.05)
    rach = [C + u * (ln * s) + Vector((0, 0, 0.25 + 0.7 * s - 1.55 * s * s)) for s in [k / 8 for k in range(9)]]
    m.tube(rach, [0.035 * (1 - k / 12) + 0.01 for k in range(9)], RACH, 'root', seg=6, color2=LEAF)
    for k in range(1, 9):
        s = k / 8
        base = rach[k]; tan = (rach[min(k + 1, 8)] - rach[max(k - 1, 0)]).normalized()
        for sg in (-1, 1):
            for tier in (0, 1):
                d = (side * sg * (0.9 - 0.3 * tier) + Vector((0, 0, -0.55 - 0.2 * tier)) + tan * 0.45).normalized()
                ll = ln * 0.3 * (1.05 - 0.45 * s) * rng.uniform(0.85, 1.15)
                b = base + Vector((0, 0, 0.02 * tier))
                b2 = b + tan * 0.1
                tip = b + d * ll
                mid = b + d * (ll * 0.5) + tan * 0.05 + Vector((0, 0, 0.04))
                m.raw([b, b2, mid, tip], [[0, 1, 2, 3], [3, 2, 1, 0]], 'root', LEAF, color2=LEAF_T, shade=.25)

# dates in a cluster under the crown
for x, y, z in ((0.1, -0.1, -0.1), (-0.1, 0.12, -0.2), (0.15, 0.15, -0.3), (-0.08, -0.14, -0.35), (0.02, 0.0, -0.45)):
    m.ball('root', C + Vector((x, y, z)), 0.13, DATE, color2=DATE_T)

m.done()
