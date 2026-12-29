"""Sarcophagus lid: sits on the sarcophagus rim. Origin at the middle of the lid's underside (z 0 = underside).
A gilded pharaoh asleep in relief on top: striped nemes headdress, crossed arms with crook and flail. Head at -Y."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('sarcophagus_lid', 'Sarcophagus lid', height=.25, static=True)
SAND_LIT, SAND_MID = '#e8a75c', '#c07a3e'
GOLD, GOLD_LIT, TURQ, LAPIS, DARK = '#f2b632', '#ffd46a', '#2f8f8a', '#2b4fa8', '#24160f'

# the lid slab, underside at z 0
m.box('root', (0, 0, .07), (1.18, 2.58, .14), SAND_MID, color2=SAND_LIT, bevel=.12)
# turquoise border with lapis dots
for s in (1, -1):
    m.box('root', (s * .53, 0, .145), (.07, 2.44, .012), TURQ, bevel=.3)
    m.box('root', (0, s * 1.22, .145), (1.02, .07, .012), TURQ, bevel=.3)
for y in (-1.0, -.5, 0, .5, 1.0):
    for x in (-.53, .53):
        m.box('root', (x, y, .15), (.05, .05, .014), LAPIS, bevel=.3)

# the gilded sleeping figure in relief (about 1.9 m long, head at -Y)
m.box('root', (0, .14, .215), (.60, 1.70, .13), GOLD, metal=True, color2=GOLD_LIT, bevel=.25)   # shroud
m.box('root', (0, .14, .10), (.66, 1.74, .04), GOLD, metal=True, bevel=.3)                     # shroud hem
m.ball('root', (0, -.80, .27), (.155, .17, .16), GOLD, metal=True)                                # head
m.box('root', (0, -.80, .30), (.44, .36, .14), GOLD, metal=True, bevel=.3)                        # nemes cap
for x in (-.18, -.09, 0, .09, .18):                                                              # stripes on the cap
    m.box('root', (x, -.80, .375), (.04, .36, .014), LAPIS if x in (-.18, 0, .18) else GOLD_LIT, bevel=.2)
for x in (-.25, .25):                                                                            # nemes lappets down the shoulders
    m.box('root', (x, -.70, .22), (.12, .46, .12), GOLD, metal=True, bevel=.3)
    for y in (-.86, -.76, -.66):
        m.box('root', (x, y, .285), (.12, .02, .012), LAPIS, bevel=.2)
for x in (-.07, .07):                                                                            # closed eyes
    m.box('root', (x, -.955, .28), (.07, .014, .014), DARK, bevel=.3)
m.ball('root', (0, -.97, .24), (.06, .05, .05), GOLD, metal=True)                                 # nose
m.box('root', (0, -.93, .19), (.10, .03, .03), DARK, bevel=.3)                                    # mouth
# crossed arms over the chest
m.tube([(.26, -.60, .26), (.03, -.30, .30)], .065, GOLD, 'root', metal=True)
m.tube([(-.26, -.60, .26), (-.03, -.30, .30)], .065, GOLD, 'root', metal=True)
m.ball('root', (.03, -.27, .33), (.085, .08, .07), GOLD, metal=True)
m.ball('root', (-.03, -.25, .34), (.085, .08, .07), GOLD, metal=True)
# crook (right hand) and flail (left hand) lie along the body
m.tube([(.05, -.42, .36), (.05, .55, .28)], .03, GOLD, 'root', metal=True)
m.tube([(.05, -.42, .36), (.03, -.52, .42), (.09, -.50, .46)], .027, GOLD, 'root', metal=True)
m.tube([(-.05, -.40, .36), (-.05, .48, .28)], .028, GOLD, 'root', metal=True)
for k in range(3):
    m.ball('root', (-.05 + .025 * k, .55 + .06 * k, .27 - .02 * k), .03, GOLD_LIT, metal=True, seg=8, rings=5)
# feet
m.ball('root', (0, .98, .22), (.14, .11, .09), GOLD, metal=True)
m.done()
