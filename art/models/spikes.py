"""Spikes: 5 x 5 bronze spikes, each 0.75 m long, base at z 0 (they stand on the spikes plate)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('spikes', 'Bronze spikes', height=0.75, static=True)
BRONZE = '#b07a3a'
for ix in range(5):
    for iy in range(5):
        x, y = -0.8 + 0.4 * ix, -0.8 + 0.4 * iy
        m.spike('root', (x, y, 0.0), (x, y, 0.75), 0.055, BRONZE, metal=True)
m.done()
