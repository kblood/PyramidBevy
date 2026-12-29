"""Relic stone: turquoise scarab beetle on dark violet, oval tile."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('relic_scarab', 'Relic: scarab', height=0.06, static=True)
BEETLE, DEEP = '#2fb5a6', '#1f8f85'
tile(m, 'root', ellipse(0.09, 0.068, 40), '#3b2358', gloss=True)
m.ball('root', (0, 0.0, 0.0525), (0.036, 0.046, 0.0078), BEETLE, gloss=True, seg=24, rings=9)     # body
m.ball('root', (0, -0.05, 0.0525), (0.02, 0.015, 0.0068), DEEP, gloss=True)    # head
for s in (1, -1):
    m.ball('root', (s * 0.008, -0.052, 0.058), (0.0035, 0.0035, 0.0025), '#15121c', gloss=True)   # eyes
    for y, k in ((-0.02, 0), (0.0, 1), (0.02, 2)):
        m.tube([(s * 0.03, y, 0.05), (s * (0.05 + 0.004 * k), y + 0.012, 0.046)], [0.006, 0.0045], DEEP, 'root')  # legs
m.done()
