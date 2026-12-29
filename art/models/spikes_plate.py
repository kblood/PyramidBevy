"""Spikes plate: bronze plate 2.0 x 2.0 m, top flush at z 0, 5 x 5 holes painted dark where the spikes stand."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('spikes_plate', 'Spikes plate', height=0.04, static=True)
BRONZE = '#b07a3a'
m.box('root', (0, 0, -0.02), (2.0, 2.0, 0.04), BRONZE, metal=True, bevel=0.1)
for ix in range(5):
    for iy in range(5):
        extrude(m, 'root', circle(0.07, 20, -0.8 + 0.4 * ix, -0.8 + 0.4 * iy), 0.0, 0.002, DARKPIT)
m.done()
