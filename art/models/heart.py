"""Heart: ruby heart 0.35 m wide in a gold setting, slightly glowing. Tip at z 0, faces -Y."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('heart', 'Ruby heart', height=0.33, static=True)
RUBY = '#8a0c20'
raw = []
for k in range(72):
    t = TAU * k / 72
    raw.append((16 * math.sin(t) ** 3, 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
ymin = min(y for _, y in raw); ymax = max(y for _, y in raw)
s = 0.35 / 32.0
pts = [(x * s, (y - ymin) * s) for x, y in raw]        # (x, z): width 0.35, tip at z 0
zc = (ymax - ymin) * s * 0.55                            # the scaling centre of the heart


def at_scale(sc, yo):
    return [(x * sc, yo, zc + (z - zc) * sc) for x, z in pts]


# the gem: a thick lens, scaled in towards both faces
gem = [(-0.035, 0.62), (-0.03, 0.86), (-0.02, 0.97), (0.0, 1.0), (0.02, 0.97), (0.03, 0.86), (0.035, 0.62)]
loft(m, 'root', [at_scale(sc, yo) for yo, sc in gem], RUBY, glow=0.4)
# gold bezel round the edge: a flattened tube along the outline
rings = []
for i, (x, z) in enumerate(pts):
    px, pz = pts[i - 1]; nx, nz_ = pts[(i + 1) % len(pts)]
    tx, tz = nx - px, nz_ - pz; L = math.hypot(tx, tz) or 1.0; tx, tz = tx / L, tz / L
    ox, oz = -tz * 1.03, tx * 1.03
    cx, cz = x * 1.03, zc + (z - zc) * 1.03
    rings.append([(cx + 0.011 * math.cos(TAU * j / 10) * ox, 0.036 * math.sin(TAU * j / 10), cz + 0.011 * math.cos(TAU * j / 10) * oz)
                  for j in range(10)])
skin_loop(m, 'root', rings, GOLD, metal=True)
# gold back plate behind the gem
loft(m, 'root', [at_scale(1.04, 0.03), at_scale(1.04, 0.05)], GOLD, metal=True)
m.done()
