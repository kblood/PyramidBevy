"""Clay shard C: curved base fragment of a jar with a foot band. 0.2 m, centred on the origin."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('shard_c', 'Clay shard C', height=0.2, static=True)
CLAY, BAND = '#c06f3c', '#2f8f8a'
K = 15
zb = [-0.05 + 0.01 * math.cos(0.8 * k) for k in range(K)]
zt = [-0.012 + 0.012 * math.sin(0.7 * k + 0.7) for k in range(K)]
main = arc_rings(0.085, 0.012, -80, 10, zb, zt)
foot = arc_rings(0.09, 0.006, -80, 10, [-0.05] * K, [-0.036] * K)
c = bbox_centre([main, foot])
loft(m, 'root', shift(main, c), CLAY, color2='#e09a5c')
loft(m, 'root', shift(foot, c), BAND)
m.done()
