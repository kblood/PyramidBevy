"""Clay shard B: curved rim fragment of a jar with a lip. 0.2 m, centred on the origin."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('shard_b', 'Clay shard B', height=0.2, static=True)
CLAY, LIP = '#c06f3c', '#d07a45'
K = 15
zb = [-0.07 + 0.008 * math.sin(0.7 * k) for k in range(K)]
zt = [0.05 + 0.012 * math.sin(0.6 * k + 0.3) for k in range(K)]
main = arc_rings(0.1, 0.011, -30, 80, zb, zt)
lip = arc_rings(0.113, 0.008, -30, 80, [0.03] * K, [0.05] * K)
c = bbox_centre([main, lip])
loft(m, 'root', shift(main, c), CLAY, color2='#e09a5c')
loft(m, 'root', shift(lip, c), LIP)
m.done()
