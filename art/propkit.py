"""Prop kit for The Hollow Pyramid 3D: helpers on top of art/forge.py for the static props (relics, seal, door, rubble, bones, shards).

A model file in art/models/ does:
    import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from propkit import *
Every part sits on the bone 'root'. Every solid's winding is checked against its own geometry, so the order of the
points in a ring does not matter.
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import *
from forge import _skin
from mathutils import Vector, noise

TAU = 2 * math.pi
GOLD = '#f2b632'
TURQ = '#2fb5a6'
DARKPIT = '#2a1a10'


# ---------- outlines (lists of (x, y) or (x, z) points) ----------
def circle(r, n=32, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(TAU * k / n), cy + r * math.sin(TAU * k / n)) for k in range(n)]


def ellipse(rx, ry, n=36, cx=0.0, cy=0.0):
    return [(cx + rx * math.cos(TAU * k / n), cy + ry * math.sin(TAU * k / n)) for k in range(n)]


def regular(n, r, rot=0.0):
    a0 = math.radians(rot)
    return [(r * math.cos(a0 + TAU * k / n), r * math.sin(a0 + TAU * k / n)) for k in range(n)]


def star(n, r_out, r_in, rot=0.0):
    a0 = math.radians(rot); out = []
    for k in range(2 * n):
        a = a0 + math.pi * k / n
        r = r_out if k % 2 == 0 else r_in
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


def rounded_square(h, r, K=5):
    c = h - r; out = []
    for cx, cy, a0 in ((c, c, 0), (-c, c, 90), (-c, -c, 180), (c, -c, 270)):
        for k in range(K):
            a = math.radians(a0 + 90.0 * k / K)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def xform(pts, s=1.0, dx=0.0, dy=0.0, rot=0.0):
    """Scale, turn (degrees) and move a 2D outline."""
    a = math.radians(rot); c, si = math.cos(a), math.sin(a)
    return [(s * (x * c - y * si) + dx, s * (x * si + y * c) + dy) for x, y in pts]


def centroid(ring):
    return [sum(p[k] for p in ring) / len(ring) for k in range(3)]


def _orient(verts, quad, centre, faces):
    """Turns all faces round when the quad (its first four indices) faces inwards from centre."""
    a, b, c, d = (Vector(verts[i]) for i in quad)
    n = (b - a).cross(d - a)
    if n.dot((a + b + c + d) / 4 - Vector(centre)) < 0:
        return [list(reversed(f)) for f in faces]
    return faces


# ---------- solids ----------
def loft(m, bone, rings, color, **kw):
    """Closed solid through rings: lists of 3D points, all the same length, in order round the shape.
    The first and last ring are capped by their centroids. Use it for tiles, tapered limbs, shards, pillars."""
    n = len(rings[0])
    assert all(len(r) == n for r in rings), 'loft: rings must have the same length'
    verts = [tuple(centroid(rings[0]))] + [tuple(p) for r in rings for p in r] + [tuple(centroid(rings[-1]))]
    faces = _skin(len(rings), n)
    centre = [(a + b) / 2 for a, b in zip(centroid(rings[0]), centroid(rings[1]))]
    faces = _orient(verts, faces[n], centre, faces)     # faces[n] is the first side quad
    m.raw(verts, faces, bone, color, **kw)


def skin_loop(m, bone, rings, color, **kw):
    """Closed surface that wraps round in both directions: a torus, a bezel, a ring of beads.
    rings: a closed loop of cross-section rings (each a list of points, same length)."""
    nr, k = len(rings), len(rings[0])
    verts = [tuple(p) for r in rings for p in r]
    idx = lambda i, j: (i % nr) * k + (j % k)
    faces = [[idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)] for i in range(nr) for j in range(k)]
    centre = [(a + b) / 2 for a, b in zip(centroid(rings[0]), centroid(rings[1]))]
    faces = _orient(verts, faces[0], centre, faces)
    m.raw(verts, faces, bone, color, **kw)


def torus(m, bone, c, R, r, color, rz=None, axis='z', n=32, k=12, **kw):
    """Ring of centre radius R and tube radius r (rz: half-height of the tube across the ring plane, default r).
    axis 'z': the ring lies flat on the table (XY). axis 'y': the ring stands in the XZ plane (faces -Y)."""
    rz = r if rz is None else rz
    e1 = Vector((1, 0, 0))
    e2, e3 = (Vector((0, 1, 0)), Vector((0, 0, 1))) if axis == 'z' else (Vector((0, 0, 1)), Vector((0, 1, 0)))
    c = Vector(c); rings = []
    for i in range(n):
        th = TAU * i / n; u = e1 * math.cos(th) + e2 * math.sin(th); mid = c + u * R
        rings.append([tuple(mid + u * (r * math.cos(TAU * j / k)) + e3 * (rz * math.sin(TAU * j / k))) for j in range(k)])
    skin_loop(m, bone, rings, color, **kw)


def extrude(m, bone, pts, z0, z1, color, **kw):
    """A flat outline (x, y) pushed up from z0 to z1. Fine for convex or star-shaped outlines."""
    loft(m, bone, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], color, **kw)


def slab_y(m, bone, pts, y0, y1, color, **kw):
    """A flat outline in the XZ plane (faces -Y), thick from y0 to y1. Seal wings, sun rays, relief shapes."""
    loft(m, bone, [[(x, y0, z) for x, z in pts], [(x, y1, z) for x, z in pts]], color, **kw)


def lathe_y(m, bone, at, profile, color, **kw):
    """Turned shape whose axis is Y (a disc standing upright). profile: (radius, y) from low to high y."""
    m.lathe(bone, at, profile, color, rot=rx(90), **kw)


TILE_PROFILE = [(0.0, 0.86), (0.08, 0.92), (0.24, 0.985), (0.76, 1.0), (0.92, 0.985), (1.0, 0.94)]


def tile(m, bone, outline, color, z0=0.0, z1=0.05, prof=TILE_PROFILE, **kw):
    """Chunky slab with bevelled edges from an outline round the origin: the outline is scaled in at the edges."""
    loft(m, bone, [[(x * s, y * s, z0 + f * (z1 - z0)) for x, y in outline] for f, s in prof], color, **kw)


def block(m, bone, c, size3, color, rz_deg=0.0, rx_deg=0.0, bevel=0.18, **kw):
    """A cut block, turned about Z then X. For rubble and carved glyphs."""
    m.box(bone, c, size3, color, rot=rz(rz_deg) * rx(rx_deg), bevel=bevel, **kw)


def nz(x, y, z, f=1.0):
    return noise.noise(Vector((x * f, y * f, z * f)))


# ---------- curved wall pieces (shards) ----------
def arc_rings(R, t, a0, a1, zb, zt):
    """Rings for a curved wall piece: the arc from angle a0 to a1 (degrees) at radius R, wall thickness t.
    zb[k], zt[k]: bottom and top heights at the K stations along the arc. Feed to loft()."""
    K = len(zb); rings = []
    for k in range(K):
        a = math.radians(a0 + (a1 - a0) * k / (K - 1)); ca, sa = math.cos(a), math.sin(a)
        rings.append([(R * ca, R * sa, zb[k]), (R * ca, R * sa, zt[k]),
                      ((R - t) * ca, (R - t) * sa, zt[k]), ((R - t) * ca, (R - t) * sa, zb[k])])
    return rings


def bbox_centre(rings_list):
    pts = [p for rings in rings_list for r in rings for p in r]
    return [(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)]


def shift(rings, c):
    return [[tuple(p[i] - c[i] for i in range(3)) for p in r] for r in rings]
