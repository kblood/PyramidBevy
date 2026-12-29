"""Pharaoh: a standing carved sandstone statue, 3.0 m, cracked. Its right arm (the -X side) is broken off and lies at its feet.
Stands on z = 0 on a plinth, centred on x = y = 0, front towards -Y."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('pharaoh', 'Pharaoh', height=3.0, static=True)
SAND_LIT, SAND_MID, SAND_DARK = '#e8a75c', '#c07a3e', '#7d4a35'
CRACK = '#3b2358'
GOLD, TURQ = '#f2b632', '#2f8f8a'

# plinth, chipped at one corner
m.box('root', (0, 0, .15), (1.0, .8, .30), SAND_DARK, color2=SAND_MID, bevel=.1)
m.box('root', (.42, -.32, .30), (.10, .10, .04), SAND_DARK, bevel=.5)
# legs and feet: the left leg (+X) a little forward
for s, fwd in ((1, -.04), (-1, 0)):
    m.tube([(s * .16, 0, 1.6), (s * .16, fwd, .9), (s * .16, fwd - .02, .44)], [.155, .13, .125], SAND_MID, 'root', color2=SAND_LIT)
    m.box('root', (s * .16, -.14 + fwd, .37), (.22, .44, .14), SAND_MID, color2=SAND_LIT, bevel=.3)
# kilt (shendyt) with a pleated front apron and belt
m.box('root', (0, -.02, 1.17), (.70, .36, .86), SAND_MID, color2=SAND_LIT, bevel=.12)
for x in (-.18, -.06, .06, .18):
    m.box('root', (x, -.205, 1.08), (.03, .03, .66), SAND_DARK, color2=SAND_MID, bevel=.3)
m.box('root', (0, -.02, 1.62), (.74, .42, .07), GOLD, metal=True, bevel=.3)
m.box('root', (0, -.22, 1.62), (.10, .03, .08), TURQ, bevel=.2)                             # belt buckle
# torso with a chest and shoulders
m.box('root', (0, 0, 2.07), (.72, .42, .90), SAND_MID, color2=SAND_LIT, bevel=.15)
for s in (1, -1):
    m.ball('root', (s * .38, 0, 2.38), (.15, .15, .14), SAND_MID, color2=SAND_LIT)
m.box('root', (0, -.20, 2.30), (.46, .04, .20), SAND_MID, color2=SAND_LIT, bevel=.3)       # collar
for k in range(5):
    m.box('root', (-.16 + .08 * k, -.24, 2.20 - .03 * abs(k - 2)), (.06, .03, .05), GOLD, metal=True, bevel=.3)
# left arm (+X) hangs at the side, right arm (-X) broken off at the shoulder
m.tube([(.40, 0, 2.35), (.47, -.02, 1.90), (.47, -.06, 1.55)], [.115, .105, .095], SAND_MID, 'root', color2=SAND_LIT)
m.box('root', (.47, -.09, 1.44), (.17, .22, .24), SAND_MID, color2=SAND_LIT, bevel=.3)
m.tube([(-.40, 0, 2.35), (-.47, -.02, 2.00)], [.115, .115], SAND_MID, 'root', color2=SAND_LIT)
# the broken arm, lying on the ground in front of the feet
m.tube([(-.85, -.95, .09), (-.45, -1.00, .09), (-.10, -1.02, .09)], .09, SAND_MID, 'root', color2=SAND_LIT)
m.box('root', (.02, -1.02, .09), (.16, .18, .16), SAND_MID, color2=SAND_LIT, bevel=.3)
# neck, head with cheeks and chin, nemes headdress with wings over the shoulders
m.tube([(0, 0, 2.48), (0, 0, 2.62)], .105, SAND_MID, 'root', color2=SAND_LIT)
m.ball('root', (0, -.02, 2.76), (.23, .25, .25), SAND_MID, color2=SAND_LIT)
m.ball('root', (.14, -.14, 2.72), (.07, .07, .07), SAND_MID, color2=SAND_LIT)
m.ball('root', (-.14, -.14, 2.72), (.07, .07, .07), SAND_MID, color2=SAND_LIT)
m.box('root', (0, 0, 2.94), (.52, .46, .22), SAND_MID, color2=SAND_LIT, bevel=.2)
for s in (1, -1):
    m.box('root', (s * .29, 0, 2.52), (.11, .42, .68), SAND_MID, color2=SAND_LIT, bevel=.2)
for x in (-.12, 0, .12):                                                                  # stripes on the nemes
    m.box('root', (x, -.23, 2.90), (.035, .02, .24), SAND_DARK, color2=SAND_MID, bevel=.3)
# face: nose and false beard
m.spike('root', (0, -.22, 2.78), (0, -.34, 2.72), .04, SAND_MID, color2=SAND_LIT)
m.tube([(0, -.22, 2.58), (0, -.28, 2.40)], .032, SAND_MID, 'root', color2=SAND_LIT)
m.box('root', (0, -.29, 2.38), (.05, .04, .15), GOLD, metal=True, bevel=.3)
# cracks and a chip
m.box('root', (.10, -.215, 1.95), (.012, .03, .42), CRACK, rot=rz(14), bevel=.3)
m.box('root', (-.22, -.215, 2.25), (.012, .03, .30), CRACK, rot=rz(-22), bevel=.3)
m.box('root', (.02, -.23, 2.84), (.22, .03, .012), CRACK, rot=rz(8), bevel=.3)
m.box('root', (-.30, -.10, 1.30), (.05, .05, .05), CRACK, rot=rz(30), bevel=.4)
m.done()
