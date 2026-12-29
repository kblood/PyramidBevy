"""Relic stone: ankh in gold on carnelian red, square tile."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('relic_ankh', 'Relic: ankh', height=0.06, static=True)
tile(m, 'root', rounded_square(0.09, 0.03), '#b8381f', gloss=True)
Z = 0.0545   # the symbol stands on the tile top (z 0.05) and reaches 0.06
torus(m, 'root', (0, 0.032, Z), 0.024, 0.0085, GOLD, rz=0.0055, metal=True)          # loop
m.box('root', (0, -0.026, Z), (0.02, 0.08, 0.011), GOLD, bevel=0.2, metal=True)      # stem
m.box('root', (0, -0.012, Z), (0.07, 0.018, 0.011), GOLD, bevel=0.2, metal=True)     # crossbar
m.done()
