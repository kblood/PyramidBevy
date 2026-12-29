"""The portal: the temple entrance in the pyramid's recess. 14 m wide, 10 m high.

Coordinates: origin on the ground at the middle of the facade's front face (y = 0). The facade is y 0..1.6, the
steps reach out to y -8 (8 treads down to z 0), the corridor goes back to y 9.8 (8.2 m deep, 3.2 m wide, 5 m high),
with its glowing end at y 9.7. In the pyramid, put the origin at (0, -19, 0): the recess back wall.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('portal', 'Portal', height=10, static=True)
STONE, DARK, EDGE, TOP = '#e8a75c', '#c07a3e', '#7d4a35', '#f2b46e'
TURQ, GOLD = '#2f8f8a', '#f2b632'
DOOR_X, DOOR_Z, LINTEL_Z = 1.6, 7.4, 9.3          # doorway 3.2 wide, sill z 2.4, top 7.4 (height 5 m)
SILL = 2.4


def box(at, size, color=STONE, top=TOP, taper=1.0, **kw):
    m.box('root', at, size, color, taper=taper, color2=top, **kw)


def sheet(points, color, glow=0):
    """A flat quad (or fan) of the given (x, y, z) points, for glow and for panels."""
    v = [Vector(p) for p in points]
    n = len(v)
    faces = [list(range(n))] if n == 4 else [[0, i, i + 1] for i in range(1, n - 1)]
    m.raw(v, faces, 'root', color, glow=glow, shade=0.0)


# steps: 8 broad treads from the ground up to the sill
for i in range(8):
    top = SILL * (i + 1) / 8
    box((0, -7.5 + i, top / 2), (12.0, 1.0, top), DARK if i % 2 else STONE, top=TOP, bevel=.08)

# base below the door, the doorway piers, the lintel
box((0, 0.8, SILL / 2), (6.0, 1.6, SILL), STONE)
for s in (-1, 1):
    box((s * 2.3, 0.8, (SILL + DOOR_Z) / 2), (1.4, 1.6, DOOR_Z - SILL), STONE)
box((0, 0.8, (DOOR_Z + LINTEL_Z) / 2), (6.0, 1.6, LINTEL_Z - DOOR_Z), STONE)

# sloped pylons with relief figures on their fronts
for s in (-1, 1):
    box((s * 5.0, 0.8, LINTEL_Z / 2), (4.0, 1.6, LINTEL_Z), STONE, taper=0.84, bevel=.1)
    x = s * 5.0
    box((x, -0.12, 4.4), (0.9, 0.22, 2.4), DARK, bevel=.05)           # body
    m.ball('root', (x, -0.14, 6.1), (0.36, 0.2, 0.4), DARK)          # head
    box((x + s * .5, -0.14, 4.6), (0.7, 0.2, 0.5), DARK, bevel=.05)   # arm

# cornice, the top band of the front
box((0, 0.6, 9.65), (14.0, 2.2, 0.7), STONE, bevel=.12)
box((0, 0.6, 9.12), (13.6, 2.0, 0.3), DARK, bevel=.08)

# winged sun disc in gold, above the doorway
m.ball('root', (0, -0.15, 8.35), (0.75, 0.22, 0.75), GOLD, metal=True)
wing = [(0.8, 8.5), (1.5, 8.95), (2.4, 9.0), (3.3, 8.6), (2.6, 8.2), (1.6, 8.0), (0.8, 8.2)]
for s in (-1, 1):
    m.plate('root', [(s * x, z) for x, z in wing], 0.16, GOLD, at=(0, -0.25, 0), metal=True)

# papyrus columns: shaft with turquoise bands, a bell capital
for s in (-1, 1):
    x = s * 2.35
    box((x, -0.2, SILL + 0.2), (1.5, 1.2, 0.4), STONE, bevel=.1)
    m.tube([(x, -0.2, SILL + 0.4), (x, -0.2, 5.5), (x, -0.2, LINTEL_Z - 0.6)], [0.52, 0.45, 0.5], STONE, 'root', seg=18)
    for z in (3.0, 5.4, 7.6):
        m.tube([(x, -0.2, z), (x, -0.2, z + .25)], [0.56, 0.56], TURQ, 'root', seg=18)
    m.lathe('root', (x, -0.2, LINTEL_Z - 0.6), [(0.5, 0), (0.7, .2), (0.95, .45), (1.0, .6), (0.85, .75), (0.5, .85)], TOP, seg=18,
            color2=STONE)

# the corridor: floor, ceiling, walls, eight metres deep, with four frames one behind the other
for y0, y1 in ((1.6, 9.8),):
    box((0, (y0 + y1) / 2, SILL - 0.4), (DOOR_X * 2 + 1.6, y1 - y0, 0.8), EDGE, top=DARK)
    box((0, (y0 + y1) / 2, DOOR_Z + 0.4), (DOOR_X * 2 + 1.6, y1 - y0, 0.8), EDGE, top=DARK)
    for s in (-1, 1):
        box((s * (DOOR_X + 0.4), (y0 + y1) / 2, (SILL + DOOR_Z) / 2), (0.8, y1 - y0, DOOR_Z - SILL), EDGE, top=DARK)
for y in (3.2, 5.4, 7.6):
    for s in (-1, 1):
        box((s * 1.3, y, (SILL + DOOR_Z) / 2), (0.6, 0.5, DOOR_Z - SILL), DARK, top=TOP, bevel=.08)
    box((0, y, DOOR_Z - 0.35), (3.2, 0.5, 0.7), DARK, top=TOP, bevel=.08)
box((0, 10.1, 4.9), (6.0, 0.6, 6.0), EDGE, top=DARK)                       # back wall of the hall

# the glow at the far end of the corridor, two layers for a soft warm light
sheet([(-1.2, 9.7, SILL + 0.6), (1.2, 9.7, SILL + 0.6), (1.2, 9.7, DOOR_Z - 0.4), (-1.2, 9.7, DOOR_Z - 0.4)], '#e8833a', glow=1.1)
sheet([(-0.6, 9.5, SILL + 1.6), (0.6, 9.5, SILL + 1.6), (0.6, 9.5, DOOR_Z - 1.2), (-0.6, 9.5, DOOR_Z - 1.2)], '#ffb45a', glow=1.6)

m.done()
