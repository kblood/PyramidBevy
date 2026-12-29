"""Sarcophagus: an open stone box, 2.6 m long along Y, 1.2 m wide, 0.95 m high, with a real hollow inside.
The bed (top of the bedding) is at z 0.35. Painted bands turquoise, lapis and gold. The head end is at -Y.
Stands on z = 0, centred on x = y = 0. The lid is a separate model (sarcophagus_lid)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('sarcophagus', 'Sarcophagus', height=.95, static=True)
SAND_LIT, SAND_MID, SAND_DARK = '#e8a75c', '#c07a3e', '#7d4a35'
LINEN = '#ead9b0'
GOLD, TURQ, LAPIS = '#f2b632', '#2f8f8a', '#2b4fa8'

# solid base under the bed
m.box('root', (0, 0, .15), (1.22, 2.62, .30), SAND_DARK, color2=SAND_MID, bevel=.12)
# bed inside the hollow, top at z 0.35
m.box('root', (0, 0, .325), (.90, 2.26, .05), LINEN, color2=LINEN, bevel=.04)
# walls from z 0.30 up to the rim at z 0.95
WALL_H, WALL_Z = .65, .625
m.box('root', (.53, 0, WALL_Z), (.14, 2.6, WALL_H), SAND_MID, color2=SAND_LIT, bevel=.1)
m.box('root', (-.53, 0, WALL_Z), (.14, 2.6, WALL_H), SAND_MID, color2=SAND_LIT, bevel=.1)
m.box('root', (0, 1.23, WALL_Z), (1.2, .14, WALL_H), SAND_MID, color2=SAND_LIT, bevel=.1)
m.box('root', (0, -1.23, WALL_Z), (1.2, .14, WALL_H), SAND_MID, color2=SAND_LIT, bevel=.1)
# painted bands on the outside of the walls: gold low, lapis middle, turquoise at the rim
for s in (1, -1):
    m.box('root', (s * .61, 0, .37), (.03, 2.5, .04), GOLD, metal=True, bevel=.3)
    m.box('root', (s * .61, 0, .62), (.03, 2.5, .08), LAPIS, bevel=.2)
    m.box('root', (s * .61, 0, .86), (.03, 2.5, .07), TURQ, bevel=.2)
for s in (1, -1):
    m.box('root', (0, s * 1.31, .37), (1.1, .03, .04), GOLD, metal=True, bevel=.3)
    m.box('root', (0, s * 1.31, .62), (1.1, .03, .08), LAPIS, bevel=.2)
    m.box('root', (0, s * 1.31, .86), (1.1, .03, .07), TURQ, bevel=.2)
# head end (-Y): a carved panel with a gold sun disc and hieroglyph dots
m.box('root', (0, -1.315, .60), (.66, .02, .44), SAND_LIT, color2=SAND_MID, bevel=.06)
m.ball('root', (0, -1.33, .62), (.13, .03, .13), GOLD, metal=True, seg=16, rings=8)
for x in (-.24, .24):
    for z in (.42, .78):
        m.box('root', (x, -1.335, z), (.05, .02, .05), LAPIS, bevel=.2)
# gold pins at the corners of the rim
for x in (-.6, .6):
    for y in (-1.3, 1.3):
        m.box('root', (x, y, .93), (.06, .06, .05), GOLD, metal=True, bevel=.3)
m.done()
