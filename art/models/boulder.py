"""Boulder: rough round stone, radius 1.45 m, centre at the origin (its lower half is under z = 0), with flats, cracks and chips."""
import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *
from forge import _skin
from mathutils import Vector, Quaternion

m = Model('boulder', 'Boulder', height=2.9, static=True)
R, ROCK, ROCK2, CRACK, CORE = 1.45, '#8a7a60', '#5f5240', '#2e2318', '#b3a089'
FLATS = [Vector(n).normalized() for n in ((0.6, 0.5, 0.62), (-0.7, 0.3, 0.65), (0.1, -0.8, 0.6), (-0.2, 0.2, -0.95))]
PLANE = 1.3


def rock_r(d):
    r = R * (1 + 0.08 * nz(d.x, d.y, d.z, 1.4) + 0.04 * nz(d.x, d.y, d.z, 4.0) + 0.015 * nz(d.x, d.y, d.z, 11.0))
    for n in FLATS:
        dt = d.dot(n)
        if dt > 0: r = min(r, PLANE / dt)
    return r


rings_n, seg = 26, 40
verts = [(0.0, 0.0, -1.0)]
for i in range(1, rings_n):
    a = math.pi * i / rings_n
    for j in range(seg):
        verts.append((math.sin(a) * math.cos(TAU * j / seg), math.sin(a) * math.sin(TAU * j / seg), -math.cos(a)))
verts.append((0.0, 0.0, 1.0))
verts = [tuple(Vector(v) * rock_r(Vector(v))) for v in verts]
m.raw(verts, _skin(rings_n - 1, seg), 'root', ROCK, color2=ROCK2)

rng = random.Random(7)


def unit_rand():
    return Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()


for c in range(3):                                     # three cracks: thin dark grooves walking over the surface
    d = unit_rand(); path = []
    for k in range(16):
        d = (d + 0.09 * unit_rand()).normalized()
        path.append(d * rock_r(d) * 0.985)
    rings = []
    for p in path:
        nrm = p.normalized(); u = nrm.cross(Vector((0, 0, 1))); u = u.normalized() if u.length > 1e-4 else Vector((1, 0, 0))
        v = nrm.cross(u)
        rings.append([tuple(p + (u * math.cos(TAU * j / 6) + v * math.sin(TAU * j / 6)) * 0.022) for j in range(6)])
    loft(m, 'root', rings, CRACK)

for n in FLATS:                                        # pale fresh rock on each broken face
    m.ball('root', tuple(n * (PLANE - 0.005)), (0.16, 0.16, 0.012), CORE, seg=10, rings=4,
           rot=Pose(q=Vector((0, 0, 1)).rotation_difference(n)))
m.done()
