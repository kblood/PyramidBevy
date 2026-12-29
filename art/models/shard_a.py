"""Clay shard A: curved wall piece of a jar with a turquoise band. 0.2 m, centred on the origin."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('shard_a', 'Clay shard A', height=0.2, static=True)
CLAY, BAND = '#c06f3c', '#2f8f8a'
K = 15
zb = [-0.06 + 0.012 * math.sin(0.9 * k) for k in range(K)]
zt = [0.05 + 0.02 * math.cos(0.8 * k + 0.5) for k in range(K)]
main = arc_rings(0.105, 0.011, -55, 55, zb, zt)
band = arc_rings(0.107, 0.004, -55, 55, [-0.035] * K, [-0.018] * K)
c = bbox_centre([main, band])
loft(m, 'root', shift(main, c), CLAY, color2='#e09a5c')
loft(m, 'root', shift(band, c), BAND, metal=False)
m.done()
