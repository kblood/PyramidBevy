"""Golden scarab amulet: a stylised treasure, 0.35 m tall, standing upright. Wings spread with a scalloped edge,
inlaid with turquoise, lapis and carnelian. Front towards -Y, feet on z = 0."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('scarab_gold', 'Golden scarab', height=.35, static=True,
          about='Treasure hidden in dead ends. Wings inlaid with turquoise, lapis and carnelian.')
GOLD = '#f2b632'
TURQ, LAPIS, CARNELIAN = '#2f8f8a', '#2b4fa8', '#c8452c'
SMALL = dict(seg=10, rings=6)                                     # gems and eyes: few triangles

m.ball('root', (0, 0, .17), (.035, .045, .095), GOLD, seg=14, rings=9, metal=True)       # abdomen
m.ball('root', (0, -.03, .20), (.05, .03, .05), GOLD, seg=14, rings=9, metal=True)       # thorax front
m.ball('root', (0, -.01, .285), (.04, .035, .035), GOLD, seg=14, rings=9, metal=True)    # head
m.ball('root', (-.02, -.045, .295), .011, LAPIS, gloss=True, **SMALL)                    # eyes
m.ball('root', (.02, -.045, .295), .011, LAPIS, gloss=True, **SMALL)

# horned shield with a toothed lower edge, over the head
SHIELD = [(-.05, .31), (-.04, .265), (-.03, .25), (-.02, .265), (-.01, .25), (0, .265), (.01, .25), (.02, .265), (.03, .25), (.04, .265), (.05, .31)]
m.plate('root', SHIELD, .02, GOLD, at=(0, -.05, 0), metal=True)
m.tube([(.03, -.03, .31), (.05, -.04, .345), (.06, -.05, .36)], [.008, .005, .002], GOLD, 'root', metal=True, mirror=True, seg=8)

# spread wings: a scalloped fan on each side, a flat plate with its thickness in Y
def wing_outline(cx=.02, cz=.20, ax=.21, az=.14):
    pts = []
    for k in range(25):
        th = -90 + 180 * k / 24                                   # bottom to top, counter-clockwise on the right
        f = 1 + .05 * math.cos(math.radians(th * 6))             # six scallops
        pts.append((cx + ax * f * math.cos(math.radians(th)), cz + az * f * math.sin(math.radians(th))))
    return pts
m.plate('root', wing_outline(), .03, GOLD, metal=True, mirror=True)
for x, z, c in ((.09, .26, TURQ), (.13, .22, LAPIS), (.17, .25, CARNELIAN),
                (.19, .17, TURQ), (.13, .13, CARNELIAN), (.09, .17, LAPIS)):
    m.ball('root', (x, -.026, z), (.022, .007, .03), c, gloss=True, mirror=True, **SMALL)   # inlays on the wing face

# six legs, three pairs, standing on the ground
for z0, y0 in ((.14, -.02), (.12, .01), (.10, .04)):
    m.tube([(.03, y0, z0), (.11, y0 - .01, z0 / 2), (.14, y0 - .02, .004)], [.012, .009, .005], GOLD, 'root', metal=True, mirror=True, seg=8)

# sun disc on the chest, with a lapis centre
m.lathe('root', (0, -.035, .20), [(.035, 0), (.04, .005), (.02, .01), (0, .012)], GOLD, metal=True, seg=16)
m.ball('root', (0, -.035, .214), (.012, .006, .012), LAPIS, gloss=True, **SMALL)

# loop at the top to hang it
m.tube([(.02 * math.cos(a), 0, .33 + .02 * math.sin(a)) for a in [k * math.pi / 8 for k in range(17)]], .004, GOLD, 'root', metal=True, seg=8)

m.done()
