"""Scarab: a big cartoon scarab beetle that hunts in the dark. Front towards -Y, about 0.55 m long, 0.3 m high.
Wing cases are iridescent teal to violet with a gold sun disc; a toothed horned head shield; glowing red eyes; six jointed legs.
Clips: idle, walk (two tripod steps per loop, speed 2.2 m/s), windup, leap (hit at 0.25 s), hit, death, shy."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('scarab', 'Scarab', height=.3, about='Hunts in the dark, backs off from braziers. Glowing red eyes.')
SHELL, SHELL2 = '#1f7f7e', '#6a3fb0'            # wing cases: teal low down, violet on top
PRONOTUM, HEAD = '#1f5a5c', '#2c2540'
LEG, LEG2 = '#24504f', '#3b2358'
GOLD, MANDIBLE, RIDGE, PLATE = '#f2b632', '#6b2f2a', '#2b1a4a', '#4a2c6b'
TURQ, LAPIS, RED, HWING = '#2f8f8a', '#2b4fa8', '#ff3b1f', '#c9b88a'

# ---------- skeleton ----------
m.bone('root', (0, 0, 0), (0, 0, .1))
m.bone('body', (0, 0, .12), (0, 0, .2), 'root')                   # pivot of the whole body
m.bone('head', (0, -.20, .13), (0, -.30, .12), 'body')
m.bones_lr('wing', (.01, -.10, .16), (.12, .12, .16), 'body')     # wing cases hinge on the midline
m.bones_lr('hwing', (.02, -.02, .12), (.14, .14, .09), 'body', hidden=True)   # hind wings: only when the cases open
m.bones_lr('feeler', (.03, -.26, .15), (.11, -.36, .20), 'head')
LEGS = {1: [(.07, -.10, .13), (.13, -.13, .13), (.20, -.19, .16), (.23, -.25, .06), (.25, -.27, .005)],
        2: [(.08, 0, .13), (.14, 0, .13), (.22, 0, .17), (.25, .01, .06), (.27, .02, .005)],
        3: [(.07, .12, .13), (.13, .14, .13), (.20, .20, .16), (.23, .24, .06), (.25, .27, .005)]}
for i, H in LEGS.items():                                          # coxa, femur, tibia, tarsus; left side, mirrored on the right
    m.bones_lr(f'leg{i}_coxa', H[0], H[1], 'body')
    m.bones_lr(f'leg{i}_femur', H[1], H[2], f'leg{i}_coxa')
    m.bones_lr(f'leg{i}_tibia', H[2], H[3], f'leg{i}_femur')
    m.bones_lr(f'leg{i}_tarsus', H[3], H[4], f'leg{i}_tibia')

# ---------- body ----------
m.ball('body', (0, .04, .13), (.12, .22, .10), PRONOTUM, metal=True)              # abdomen core, hidden under the cases
m.ball('body', (0, -.12, .13), (.105, .085, .075), PRONOTUM, metal=True)         # pronotum, behind the head
m.ball('body', (0, .235, .105), (.045, .03, .045), PRONOTUM, metal=True)         # pygidium, tail end
m.ball('wing_l', (.05, .03, .15), (.10, .20, .11), SHELL, metal=True, color2=SHELL2, mirror=True)   # wing case dome
m.ball('head', (0, -.25, .125), (.09, .05, .075), HEAD, metal=True)

def dome(x, y):          # height of the left wing case at (x, y), to lay ridges on it
    q = 1 - ((x - .05) / .10) ** 2 - ((y - .03) / .20) ** 2
    return .15 + .11 * math.sqrt(max(q, 0))
for x in (.03, .07, .11):                                          # elytral ridges running front to back
    m.tube([(x, y, dome(x, y) + .004) for y in (-.13 + .04 * k for k in range(9))], .005, RIDGE, 'wing_l', mirror=True)

# gold sun disc set in the wing cases, over the seam, with a lapis centre
m.lathe('body', (0, .10, .225), [(.075, 0), (.082, .010), (.07, .024), (.04, .032), (0, .036)], GOLD, metal=True)
m.ball('body', (0, .10, .258), (.022, .022, .012), LAPIS, gloss=True)

# hind wings, shown when the cases open: a fan lying flat, the hinge at the top
m.plate('hwing_l', [(.02, -.04), (.10, -.06), (.15, 0), (.16, .10), (.12, .19), (.05, .22), (.02, .12)], .004, HWING,
        at=(0, 0, .10), rot=rx(90), mirror=True)

# head shield: horned, with a toothed lower edge
shield = [(-.12, .17), (-.10, .075)]
for k in range(5):
    shield += [(-.10 + (k + .5) * .04, .025), (-.10 + (k + 1) * .04, .075)]
shield += [(.12, .17)]
m.plate('head', shield, .035, PLATE, at=(0, -.29, 0))
m.tube([(-.12, -.29, .17), (0, -.295, .175), (.12, -.29, .17)], .006, GOLD, 'head', metal=True)   # gold rim on the shield
m.tube([(.085, -.22, .19), (.10, -.30, .23), (.10, -.36, .22)], [.02, .013, .003], MANDIBLE, 'head', mirror=True)   # horns
m.tube([(.035, -.30, .09), (.04, -.335, .10), (.02, -.36, .115)], [.018, .013, .003], MANDIBLE, 'head', mirror=True)  # mandibles
m.spike('head', (.03, -.33, .10), (.012, -.345, .11), .006, GOLD, metal=True, mirror=True)                       # mandible tooth
m.ball('head', (.07, -.24, .13), .024, RED, glow=3, mirror=True, seg=12, rings=7)                                  # eyes

# feelers with fans at the tips
m.tube([(.03, -.27, .15), (.07, -.33, .185), (.11, -.37, .20)], [.007, .005, .0045], LEG2, 'feeler_l', mirror=True)
for a in (-35, -12, 12, 35):
    m.ball('feeler_l', (.11, -.37, .212), (.006, .004, .022), TURQ, rot=rx(a), mirror=True)

# ---------- legs ----------
for i, H in LEGS.items():
    L = {n: f'leg{i}_{n}_l' for n in ('coxa', 'femur', 'tibia', 'tarsus')}
    m.tube([H[0], H[1]], [.024, .021], LEG, L['coxa'], seg=10, mirror=True)
    m.tube([H[1], H[2]], [.021, .016], LEG, L['femur'], seg=10, mirror=True)
    m.tube([H[2], H[3]], [.016, .011], LEG, L['tibia'], seg=10, mirror=True)
    m.tube([H[3], H[4]], [.011, .006], LEG, L['tarsus'], seg=8, mirror=True)
    m.ball(L['femur'], H[1], .022, LEG, seg=12, rings=7, mirror=True)               # hip
    m.ball(L['tibia'], H[2], .018, LEG, seg=12, rings=7, mirror=True)               # knee
    m.ball(L['tarsus'], H[3], .012, LEG, seg=10, rings=6, mirror=True)              # ankle
    top = Vector(H[1]).lerp(Vector(H[2]), .5) + Vector((0, 0, .02))
    m.spike(L['femur'], top, top + Vector((0, .02, .045)), .008, GOLD, metal=True, mirror=True)   # spike on the thigh
    tip = Vector(H[4])
    m.spike(L['tarsus'], Vector(H[3]).lerp(tip, .5), tip + Vector((.012, -.004, .004)), .005, LEG2, mirror=True)   # claw

# ---------- poses ----------
K = {'l': 1.0, 'r': -1.0}
TRIPOD = [(1, 'l', 0), (2, 'r', 0), (3, 'l', 0), (1, 'r', .5), (2, 'l', .5), (3, 'r', .5)]
def leg_dict(i, s, phase=0):
    return dict(u=f'leg{i}_femur_{s}', l=f'leg{i}_tibia_{s}', f=f'leg{i}_tarsus_{s}', bend=(.6 * K[s], 0, 1), phase=phase)
WALK = [leg_dict(i, s, ph) for i, s, ph in TRIPOD]
REST = [leg_dict(i, s) for i in (1, 2, 3) for s in 'lr']
REST_MH = [leg_dict(i, s) for i in (2, 3) for s in 'lr']
def ank(i, s):                                                      # rest ankle of a leg, model space
    x, y, z = LEGS[i][3]; return Vector((x * K[s], y, z))
def to(p, i, s, target):                                            # reach one leg to a point
    g = leg_dict(i, s); m.reach(p, g['u'], g['l'], target, g['bend'], last=g['f'])

def idle(t):
    p = {'root': move(0, 0, .003 * wave(t)), 'head': rx(4 * wave(t, .5))}
    p['feeler_l'] = rz(12 * wave(t, .25)); p['feeler_r'] = rz(-12 * wave(t, .25))
    m.plant(p, REST)
    return p

def walk(t):                                                        # two tripod steps per loop: each leg 4 steps in 0.5 s
    tt = 4 * t
    p = {'root': move(0, 0, .004 * (1 - cos(2 * pi * tt)) / 2), 'body': rz(2.5 * wave(tt))}
    m.step(p, tt % 1.0, WALK, stride=.1375, lift=.035, duty=.5)
    return p

def windup(t):
    op, rear = ramp(t, .05, .55), ramp(t, 0, .45)
    p = {'body': rx(26 * rear), 'head': rx(-14 * rear),
         'wing_l': ry(-62 * op), 'wing_r': ry(62 * op),
         'hwing_l': size(op) * ry(-70 * op) * rx(6 * wave(t, 0, 16)), 'hwing_r': size(op) * ry(70 * op) * rx(-6 * wave(t, 0, 16))}
    m.plant(p, REST_MH)
    for s in 'lr':
        to(p, 1, s, ank(1, s) + Vector((0, .03, .13)) * rear)       # front paws lifted
    return p

def leap(t):
    ext, coil = bump(t, .3, .5, .8), bump(t, 0, .3, .4)
    p = {'root': move(0, 0, -.03 * coil + .02 * ext), 'body': rx(-14 * ext + 6 * coil), 'head': rx(-16 * ext)}
    p['feeler_l'] = rx(-25 * ext); p['feeler_r'] = rx(-25 * ext)
    for s in 'lr':
        to(p, 1, s, ank(1, s) + Vector((0, -.06, .09)) * ext)       # front claws reach first
        to(p, 2, s, ank(2, s) + Vector((0, .02, .07)) * ext)
        to(p, 3, s, ank(3, s) + Vector((0, .08, .07)) * ext)        # hind legs push
    return p

def hit(t):
    b = bump(t, 0, .25, 1)
    p = {'root': move(0, 0, .01 * b), 'body': rx(12 * b), 'head': rx(10 * b)}
    p['feeler_l'] = rz(-35 * b); p['feeler_r'] = rz(35 * b)
    m.plant(p, REST)
    return p

def death(t):
    flip, twitch = ramp(t, .12, .55), 1 - ramp(t, .6, 1)
    p = {'body': ry(180 * flip), 'head': rx(-20 * flip)}
    for i in (1, 2, 3):
        for s in 'lr':
            p[f'leg{i}_femur_{s}'] = rx(-55 * flip * (1 - .3 * twitch) + 8 * twitch * wave(t, i * .1, 3))   # legs curl in
            p[f'leg{i}_tibia_{s}'] = rx(70 * flip + 10 * twitch * wave(t, .3, 4))
    return p

def shy(t):
    sh = .5 - .5 * cos(2 * pi * t)
    p = {'root': move(0, .025 * sh, 0), 'head': rx(-10 * sh)}
    m.plant(p, REST_MH)
    for s in 'lr':
        to(p, 1, s, ank(1, s) * (1 - sh) + Vector((K[s] * .03, -.25, .21)) * sh)   # forelegs over the eyes
    return p

m.clip('idle', 1.6, idle, loop=True)
m.clip('walk', .5, walk, loop=True, speed=2.2)
m.clip('windup', .45, windup)
m.clip('leap', .5, leap)
m.clip('hit', .3, hit)
m.clip('death', 1.0, death)
m.clip('shy', .6, shy, loop=True)
m.attack('leap', 'Leap', 'leap', .25, .6, '#c8452c', radius=.25)
m.done()
