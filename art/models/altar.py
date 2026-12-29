"""Altar: a sandstone altar 1.5 m wide, 1.1 m deep, 0.95 m high, with a stepped base, carved panels and gold corners.
The top is flat and free (the game lays a board on it). Two small gold cobras stand at the back corners (back is +Y).
Stands on z = 0, centred on x = y = 0, front towards -Y."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('altar', 'Altar', height=.95, static=True)
SAND_LIT, SAND_MID, SAND_DARK = '#e8a75c', '#c07a3e', '#7d4a35'
GOLD, TURQ, LAPIS, CARN = '#f2b632', '#2f8f8a', '#2b4fa8', '#c8452c'

# stepped base
m.box('root', (0, 0, .06), (1.5, 1.1, .12), SAND_DARK, color2=SAND_MID)
m.box('root', (0, 0, .17), (1.36, .98, .10), SAND_MID, color2=SAND_DARK)
# body
m.box('root', (0, 0, .54), (1.26, .90, .64), SAND_MID, color2=SAND_LIT, bevel=.08)
# carved panels on the front and back, turquoise and lapis bands
for x in (-.40, 0, .40):
    m.box('root', (x, -.455, .54), (.30, .03, .48), SAND_MID, color2=SAND_LIT, bevel=.05)
    m.box('root', (x, -.47, .54), (.20, .02, .34), SAND_DARK, color2=SAND_MID, bevel=.05)
    m.box('root', (x, -.47, .40), (.10, .02, .05), LAPIS, bevel=.05)
m.box('root', (0, -.462, .80), (1.2, .02, .05), TURQ, bevel=.05)
m.box('root', (0, -.462, .28), (1.2, .02, .05), LAPIS, bevel=.05)
# gold corners
for x in (-.63, .63):
    for y in (-.45, .45):
        m.box('root', (x, y, .54), (.08, .08, .66), GOLD, metal=True, bevel=.2)
# flat top slab, slight overhang
m.box('root', (0, 0, .905), (1.5, 1.1, .09), SAND_LIT, color2=SAND_LIT, bevel=.1)

# two small gold cobras at the back corners, rising from the top
for x in (-.52, .52):
    # coiled body rising from the top, then a flat hood that faces the front
    m.tube([(x, .32, .95), (x, .31, 1.02), (x, .28, 1.10), (x, .22, 1.17)], [.06, .055, .05, .045], GOLD, 'root', metal=True)
    m.ball('root', (x, .20, 1.22), (.09, .025, .105), GOLD, metal=True, seg=16, rings=8)     # hood, flat across X
    m.ball('root', (x, .15, 1.24), (.045, .045, .04), GOLD, metal=True)                      # head
    m.spike('root', (x, .12, 1.23), (x, .02, 1.20), .018, GOLD, metal=True)                 # tongue
    for s in (-.028, .028):
        m.ball('root', (x + s, .10, 1.265), .016, CARN, gloss=True, seg=8, rings=5)          # carnelian eyes
m.done()
