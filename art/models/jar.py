"""Jar: a clay storage jar that the player can break."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('jar', 'Jar', height=.9, static=True)
CLAY, BAND, DARK = '#c06f3c', '#2f8f8a', '#3a1d12'
m.lathe('root', (0, 0, 0), [(.15, 0), (.17, .03), (.25, .16), (.31, .34), (.32, .46), (.27, .60), (.17, .70), (.13, .75), (.14, .80), (.19, .84), (.19, .87), (.13, .87)], CLAY, color2='#e09a5c')
m.lathe('root', (0, 0, 0), [(.318, .40), (.330, .42), (.330, .50), (.306, .52)], BAND)
m.lathe('root', (0, 0, 0), [(.13, .860), (.128, .872)], DARK)
for a in range(12):
    t = a * pi / 6; m.ball('root', (.328 * cos(t), .328 * sin(t), .46), (.02, .02, .025), '#f0c24b', seg=8, rings=5, metal=True)
m.done()
