"""Desert rock: a lump cut by planes into broad faces with rounded edges, in layers of sandstone.

rock(id, name, wide, tall, seed): the ground is z = 0, the middle x = y = 0, everything on the bone 'root'.
"""
import math, random
from forge import *


def lump(rng, wide, deep, tall, lean, cuts, seg, rings, soft):
    """Points of one stone, ring by ring from the foot up. A ray meets the nearest of the planes (rounded off by `soft`)."""
    planes = []
    for i in range(cuts):
        a = 2 * pi * (i + rng.uniform(-.3, .3)) / cuts
        up = rng.uniform(-.05, .38)
        n = Vector((cos(a), sin(a), up)).normalized()
        planes.append((n, rng.uniform(.74, 1.0)))
    planes.append((Vector((rng.uniform(-.22, .22), rng.uniform(-.22, .22), 1)).normalized(), rng.uniform(.80, .92)))
    for _ in range(3):
        a = rng.uniform(0, 2 * pi)
        planes.append((Vector((cos(a), sin(a), rng.uniform(.8, 1.3))).normalized(), rng.uniform(.86, 1.0)))
    out = []
    for i in range(1, rings + 1):
        e = (pi / 2 + .12) * i / rings - .12          # from just under the ground to the top
        for j in range(seg):
            a = 2 * pi * j / seg
            d = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e)))
            s = sum((max(n.dot(d), 0) / r) ** soft for n, r in planes) ** (1 / soft)
            p = d / s
            layer = p.z * 5.2 + .22 * noise.noise(Vector((d.x * 1.5, d.y * 1.5, 3)))
            f = layer - math.floor(layer)
            groove = 1 - .055 * math.exp(-((f - .5) / .13) ** 2) * (1 - p.z * .5)   # softer layers worn back
            rough = 1 + .035 * noise.noise(p * 3.1 + Vector((wide, 5, 1)))
            out.append(Vector((p.x * wide * groove * rough + lean[0] * p.z, p.y * deep * groove * rough + lean[1] * p.z, p.z * tall)))
    return out


def stone(m, rng, at, wide, deep, tall, seg=34, rings=22):
    v = lump(rng, wide, deep, tall, (rng.uniform(-.12, .12) * tall, rng.uniform(-.12, .12) * tall), rng.randint(6, 8), seg, rings, 16)
    at = Vector(at)
    v = [at + p for p in v]
    faces = [[i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j] for i in range(rings - 1) for j in range(seg)]
    faces.append([(rings - 1) * seg + j for j in range(seg)])
    m.raw(v, faces, 'root', '#8a5648', color2='#e6a765', shade=.10)


def rock(id, name, wide, tall, seed):
    m = Model(id, name, height=tall, static=True)
    rng = random.Random(seed)
    stone(m, rng, (0, 0, -.03), wide * .40, wide * .34, tall)
    a = rng.uniform(0, 2 * pi)
    for k, big in ((0, .56), (1, .30)):               # smaller ones broken off and leaning on it
        b = a + k * rng.uniform(1.6, 2.6)
        stone(m, rng, (cos(b) * wide * .36, sin(b) * wide * .32, -.03), wide * .26 * (big + .35), wide * .24 * (big + .3), tall * big, seg=24, rings=14)
    m.done()
