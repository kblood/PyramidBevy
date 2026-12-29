"""Rubble: a heap of broken sandstone blocks, 1.4 m wide, 0.7 m high."""
import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('rubble', 'Rubble heap', height=0.7, static=True)
rng = random.Random(11)
COLS = ['#e8a75c', '#c07a3e', '#d99a52', '#7d4a35']
for k in range(16):                                    # blocks, heavier and lower in the middle
    r = rng.uniform(0.0, 0.42); a = rng.uniform(0, TAU)
    size = (rng.uniform(0.22, 0.38), rng.uniform(0.18, 0.3), rng.uniform(0.13, 0.2))
    z = size[2] / 2 + 0.3 * (1 - r / 0.5) * rng.uniform(0.6, 1.0)
    block(m, 'root', (r * math.cos(a), r * math.sin(a), z), size, COLS[k % 4],
          rz_deg=rng.uniform(0, 180), rx_deg=rng.uniform(-12, 12), bevel=0.2)
for k in range(10):                                    # chips on the ground
    r = rng.uniform(0.5, 0.66); a = rng.uniform(0, TAU); s = rng.uniform(0.06, 0.1)
    block(m, 'root', (r * math.cos(a), r * math.sin(a), s / 2), (s * 1.3, s, s * 0.8), COLS[k % 4],
          rz_deg=rng.uniform(0, 180), bevel=0.25)
m.done()
