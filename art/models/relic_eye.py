"""Relic stone: eye of Horus in white and black on lapis blue, round tile."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('relic_eye', 'Relic: eye of Horus', height=0.06, static=True)
WHITE, BLACK, LAPIS = '#f4efe0', '#15121c', '#2b4fa8'
tile(m, 'root', circle(0.09, 40), LAPIS, gloss=True)
N = 40
almond = [(0.047 * math.cos(TAU * k / N), 0.028 * math.sin(TAU * k / N) * (1 - 0.4 * abs(math.cos(TAU * k / N)))) for k in range(N)]
extrude(m, 'root', almond, 0.049, 0.056, WHITE)                                    # white of the eye
extrude(m, 'root', circle(0.0135, 24, 0.002, 0.0), 0.054, 0.06, BLACK, gloss=True)  # iris
m.box('root', (0.0, 0.037, 0.0535), (0.06, 0.005, 0.007), BLACK, bevel=0.4)       # brow stroke above the eye
m.box('root', (0.036, -0.012, 0.0525), (0.02, 0.006, 0.006), BLACK, rot=rz(-30), bevel=0.4)  # falcon's tear
m.done()
