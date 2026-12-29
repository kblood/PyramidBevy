"""Relic stone: radiant sun in orange on cream, sunburst outline."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('relic_sun', 'Relic: sun', height=0.06, static=True)
ORANGE, RAY = '#e8701a', '#ffa23a'
tile(m, 'root', star(12, 0.092, 0.074), '#f3e3b5', gloss=True)
extrude(m, 'root', circle(0.03, 28), 0.049, 0.06, ORANGE, gloss=True)          # the sun disc
for k in range(12):
    a = math.radians(30 * k)
    tri = [(0.036 * math.cos(a - 0.2), 0.036 * math.sin(a - 0.2)), (0.036 * math.cos(a + 0.2), 0.036 * math.sin(a + 0.2)),
           (0.07 * math.cos(a), 0.07 * math.sin(a))]
    extrude(m, 'root', tri, 0.049, 0.055, RAY)                                 # the rays
m.done()
