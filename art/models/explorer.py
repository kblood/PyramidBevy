"""Explorer: the hero of The Hollow Pyramid. A chunky film-cartoon adventurer seen mostly from behind: brown fedora with a
curved brim, open teal jacket with collar and pockets, cream shirt, gold belt buckle, teal trousers rolled over brown boots,
and a leather satchel on the left hip. The right hand holds a torch: bone 'torch' (child of hand_r) runs from the grip to
where the flame begins; the game draws the flame. Left side of the model is +X, right is -X, front is -Y."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

SKIN, SKIN_D = '#e2a070', '#cc8556'
HAIR, BROW = '#3b2416', '#2e1b10'
WHITE, IRIS, PUPIL = '#f4f1e8', '#6b4a2a', '#1a120c'
LIPS = '#8a3a34'
TEAL, TEAL_D, TEAL_L = '#2f8f8a', '#1f6b6d', '#3aa39e'
CREAM = '#f4e6c8'
HAT, BAND = '#8a4b2b', '#4a2412'
BOOT, BOOT_D, SOLE = '#6b2f2a', '#3e1a16', '#2a1410'
LEATHER = '#5a3420'
GOLD = '#f2b632'
BAG, BAG_FLAP = '#8a4b2b', '#6f3a22'
WOOD, CLOTH, IRON = '#7a4a2a', '#c9b07a', '#2b2a30'

m = Model('explorer', 'Explorer', height=1.75, side='player', about='The explorer: the player. Torch in the right hand.')

# ---------- skeleton (metres, feet on z = 0)
m.bone('root', (0, 0, 0), (0, 0, .2))
m.bone('hips', (0, 0, .92), (0, 0, 1.02), 'root')
m.bone('chest', (0, 0, 1.02), (0, 0, 1.27), 'hips')
m.bone('neck', (0, 0, 1.27), (0, 0, 1.34), 'chest')
m.bone('head', (0, 0, 1.34), (0, 0, 1.62), 'neck')
m.bone('hat', (0, 0, 1.60), (0, 0, 1.68), 'head')
m.bones_lr('eye', (.058, -.14, 1.49), (.058, -.16, 1.49), 'head')
m.bones_lr('brow', (.058, -.17, 1.55), (.058, -.20, 1.56), 'head')
m.bones_lr('arm', (.19, 0, 1.27), (.22, 0, 1.0), 'chest')
m.bones_lr('fore', (.22, 0, 1.0), (.23, -.03, .77), 'arm')
m.bones_lr('hand', (.23, -.03, .77), (.234, -.043, .67), 'fore')
m.bones_lr('leg', (.12, 0, .92), (.12, 0, .52), 'hips')
m.bones_lr('shin', (.12, 0, .52), (.12, 0, .13), 'leg')
m.bones_lr('foot', (.12, 0, .13), (.12, -.24, .13), 'shin')
m.bone('bag', (.25, .03, .92), (.25, .03, .74), 'hips')

# Torch: the forearm line continues past the fist. Left-side numbers, mirrored for the right hand.
EL, WR = Vector((.22, 0, 1.0)), Vector((.23, -.03, .77))
D = (WR - EL).normalized()                  # forearm direction, away from the elbow
HOLD = WR + D * .05                         # fist centre: the stick passes through it
def mirror_x(v): return Vector((-v.x, v.y, v.z))
DR, HR = mirror_x(D), mirror_x(HOLD)
m.bone('torch', tuple(HR), tuple(HR + DR * .5), 'hand_r')   # tail = where the flame begins

# ---------- torso: jacket shell with an open front, shirt under it
def smoothw(z, a, b): return smooth((z - a) / (b - a))
def torso_w(x, y, z):
    k = smoothw(z, 1.02, 1.14)
    return {'chest': k, 'hips': 1 - k}

def shell(rings, color, weight=torso_w, seg=32, skip=None, caps=(True, False), **kw):
    """Rings of (x, y, z, half width, half depth): a closed loft. skip(angle) drops the quads at the front opening."""
    v = [(x + a * cos(2 * pi * j / seg), y + b * sin(2 * pi * j / seg), z) for x, y, z, a, b in rings for j in range(seg)]
    f = []
    for i in range(len(rings) - 1):
        for j in range(seg):
            if skip and skip(2 * pi * (j + .5) / seg): continue
            f.append([i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j])
    n = len(rings) * seg
    if caps[0]:
        v.append(rings[0][:3]); f += [[n, (j + 1) % seg, j] for j in range(seg)]
    if caps[1]:
        v.append(rings[-1][:3]); f += [[n + (1 if caps[0] else 0), n - seg + j, n - seg + (j + 1) % seg] for j in range(seg)]
    m.raw(v, f, [weight(*p) for p in v], color, **kw)

def front_gap(a, half=.42):
    d = (a - 1.5 * pi + pi) % (2 * pi) - pi            # 0 at the front (-Y)
    return abs(d) < half

JACKET = [(0, 0, .86, .165, .105), (0, 0, .93, .18, .118), (0, 0, 1.02, .17, .112), (0, 0, 1.12, .188, .122),
          (0, 0, 1.22, .205, .128), (0, 0, 1.28, .2, .118), (0, 0, 1.31, .11, .095)]
shell(JACKET, TEAL_D, color2=TEAL, skip=front_gap, caps=(True, False))
SHIRT = [(0, 0, 1.00, .175, .112), (0, 0, 1.12, .182, .116), (0, 0, 1.22, .199, .122), (0, 0, 1.30, .194, .112)]
shell(SHIRT, CREAM, skip=lambda a: not front_gap(a, .6), caps=(False, False))

# collar: rises at the back, so the nape is covered
pts = [(.116 * cos(th), .10 * sin(th), 1.30 + .07 * (sin(th) + 1) / 2) for th in [-.5 * pi + i * 2 * pi / 9 for i in range(10)]]
m.tube(pts, .022, TEAL, 'chest', seg=8)
m.tube([(0, 0, 1.22), (0, 0, 1.33)], [.078, .07], SKIN, 'neck', seg=12)              # neck

# belt and buckle over the jacket, visible round the back
shell([(0, 0, .955, .188, .134), (0, 0, .99, .188, .134)], LEATHER, caps=(False, False))
m.box('hips', (0, -.143, .972), (.09, .03, .075), GOLD, metal=True, bevel=.25)

# front pockets with flaps (on the right side of the model's left mirror)
m.box('chest', (.13, -.132, 1.06), (.10, .02, .10), TEAL_D, mirror=True, bevel=.2)
m.box('chest', (.13, -.15, 1.11), (.105, .014, .03), TEAL_L, mirror=True, bevel=.25)
# back: pockets, yoke seam, centre seam
m.box('hips', (.10, .126, .93), (.12, .02, .10), TEAL_D, mirror=True, bevel=.2)
m.box('hips', (.10, .137, .975), (.125, .014, .03), TEAL_L, mirror=True, bevel=.25)
m.tube([(-.2, .06, 1.25), (-.1, .12, 1.25), (0, .13, 1.24), (.1, .12, 1.25), (.2, .06, 1.25)], .006, TEAL_L, 'chest', seg=6)
m.tube([(0, .134, 1.20), (0, .136, 1.0), (0, .13, .87)], .005, TEAL_D, ['chest', 'hips'], seg=6)

# satchel on the left hip, its strap crossing the chest to the right shoulder
m.box('bag', (.25, .03, .84), (.085, .16, .19), BAG, bevel=.25)
m.box('bag', (.25, .03, .935), (.095, .18, .035), BAG_FLAP, bevel=.3)
m.ball('bag', (.25, -.05, .915), (.014, .01, .014), GOLD, seg=8, rings=5, metal=True)
STRAP = [(.25, .02, .93), (.22, -.06, 1.0), (.15, -.075, 1.08), (.06, -.13, 1.16), (-.06, -.13, 1.23), (-.15, -.09, 1.28),
         (-.20, -.04, 1.31), (-.20, .03, 1.31), (-.16, .10, 1.27), (-.06, .13, 1.20), (.06, .13, 1.14), (.14, .11, 1.07), (.20, .07, 1.0), (.25, .03, .93)]
m.tube(STRAP, [(.016, .007)] * len(STRAP), LEATHER, ['hips', 'chest'], seg=8)

# ---------- arms: teal sleeves, rolled cuffs, mitten hands (left side, mirrored for the right)
m.ball('arm_l', (.19, 0, 1.27), (.10, .105, .10), TEAL, seg=16, rings=9, mirror=True)               # shoulder cap
m.tube([(.19, 0, 1.27), (.22, 0, 1.0), (.23, -.03, .77)], [.09, .072, .062], TEAL, ['arm_l', 'fore_l'], seg=14, mirror=True)
def ring_(c, axis, r, tr, color, bone, n=14):
    a = Vector(axis).normalized(); u = a.orthogonal().normalized(); v = a.cross(u)
    pts = [Vector(c) + (u * cos(2 * pi * i / n) + v * sin(2 * pi * i / n)) * r for i in range(n + 1)]
    m.tube(pts, tr, color, bone, seg=6, cap=False, mirror=True)
ring_(EL.lerp(WR, .86), WR - EL, .068, .016, TEAL_L, ['fore_l'])                                     # rolled sleeve
ring_(EL.lerp(WR, .95), WR - EL, .061, .012, CREAM, ['fore_l'])                                      # shirt cuff

ex = D.orthogonal().normalized(); ey = D.cross(ex)
def ang(v): return math.atan2(v.dot(ey), v.dot(ex))
A_FRONT, A_INNER = ang(Vector((0, -1, 0))), ang(Vector((-1, 0, 0)))
def tp(d): return HR + DR * d                           # point along the torch, from the fist (d = 0) to the flame (d = .5)
TQ = Pose(q=Vector((0, 0, 1)).rotation_difference(DR))  # turns the local z of a lathe onto the torch axis
m.tube([tp(-.05), tp(.10), tp(.30), tp(.40)], [.017, .017, .016, .016], WOOD, 'torch', seg=8)      # wooden stick
for d in (-.01, .05, .11):                                                                          # cloth wrapped round the grip
    m.lathe('torch', tp(d), [(.021, 0), (.029, .006), (.029, .024), (.021, .03)], CLOTH, seg=12, rot=TQ)
m.lathe('torch', tp(.36), [(.026, 0), (.034, .02), (.05, .07), (.046, .11), (.036, .13), (.03, .14)], IRON, seg=16, rot=TQ, metal=True)  # iron cup, rim at d = .5
m.ball('hand_l', tuple(HOLD), (.062, .066, .07), SKIN, seg=14, rings=9, mirror=True)               # fist
def arc(off, a0, a1, R, tr, n=6):
    pts = [HOLD + D * off + (ex * cos(a) + ey * sin(a)) * R for a in [a0 + (a1 - a0) * i / (n - 1) for i in range(n)]]
    m.tube(pts, tr, SKIN, 'hand_l', seg=6, mirror=True)
for off in (-.03, 0, .03):                                                                          # three fingers round the grip
    arc(off, A_FRONT - 1.1, A_FRONT + .5, .066, .02)
arc(.035, A_INNER - .5, A_FRONT - .6, .068, .02)                                                    # thumb

# ---------- legs: teal trousers rolled over brown boots
m.tube([(.12, 0, .94), (.12, 0, .52), (.12, 0, .28)], [.125, .10, .095], TEAL, ['leg_l', 'shin_l'], seg=14, mirror=True)
ring_(Vector((.12, 0, .29)), (0, 0, 1), .098, .016, TEAL_L, ['shin_l'])
m.tube([(.12, 0, .26), (.12, 0, .135)], [.088, .09], BOOT, ['shin_l'], seg=14, mirror=True)
m.ball('foot_l', (.12, -.10, .085), (.092, .165, .08), BOOT, seg=16, rings=9, mirror=True)
m.ball('foot_l', (.12, .045, .08), (.085, .075, .085), BOOT_D, seg=12, rings=7, mirror=True)
m.box('foot_l', (.12, -.09, .025), (.19, .36, .05), SOLE, bevel=.3, mirror=True)

# ---------- head: big friendly face
m.ball('head', (0, -.01, 1.47), (.145, .155, .165), SKIN, seg=20, rings=13)
m.ball('head', (0, -.05, 1.345), (.10, .108, .075), SKIN_D, color2=SKIN, seg=16, rings=9)         # stubble shade on the jaw
m.ball('head', (0, -.11, 1.31), (.06, .05, .04), SKIN, seg=12, rings=7)                             # chin
m.ball('head', (.085, -.12, 1.40), (.05, .05, .05), SKIN, seg=12, rings=7, mirror=True)           # cheeks
m.ball('head', (.146, 0, 1.46), (.03, .045, .055), SKIN, seg=12, rings=7, mirror=True)           # ears
m.ball('head', (0, -.175, 1.445), (.03, .038, .04), SKIN, seg=12, rings=7)                         # nose
m.tube([(-.055, -.15, 1.395), (0, -.163, 1.37), (.055, -.15, 1.395)], .011, LIPS, 'head', seg=8)   # smile
m.ball('head', (0, .09, 1.52), (.13, .10, .11), HAIR, seg=14, rings=9)                             # hair at the back
m.ball('head', (.135, .02, 1.49), (.03, .05, .08), HAIR, seg=10, rings=7, mirror=True)           # sideburns
m.ball('eye_l', (.058, -.14, 1.49), (.044, .026, .046), WHITE, seg=14, rings=8, gloss=True, mirror=True)
m.ball('eye_l', (.058, -.158, 1.49), (.024, .012, .026), IRIS, seg=12, rings=7, gloss=True, mirror=True)
m.ball('eye_l', (.058, -.169, 1.49), (.011, .006, .012), PUPIL, seg=10, rings=5, gloss=True, mirror=True)
m.ball('eye_l', (.066, -.173, 1.50), (.005, .003, .005), WHITE, seg=6, rings=4, gloss=True, mirror=True)
m.box('brow_l', (.058, -.178, 1.555), (.085, .03, .024), BROW, mirror=True, bevel=.3)

# ---------- fedora: crown, dark band, curved brim that droops at the front
CROWN = [(.15, -.02), (.163, 0), (.167, .05), (.16, .10), (.14, .13), (.10, .145), (.05, .15), (.02, .145)]
m.lathe('hat', (0, 0, 1.60), CROWN, HAT, seg=24)
m.lathe('hat', (0, 0, 1.60), [(.166, 0), (.169, .012), (.169, .04), (.166, .05)], BAND, seg=24)
BR, NA = (.15, .20, .25), 40
def brim_pt(r, a, dz=0.0):
    w, t = (r - .15) / .10, -sin(a)                   # t = 1 at the front
    return (r * cos(a), r * sin(a) * .95, 1.60 - .03 * w * t + .008 * w * cos(a) ** 2 + dz)
top = [brim_pt(r, 2 * pi * j / NA) for r in BR for j in range(NA)]
bot = [brim_pt(r, 2 * pi * j / NA, -.012) for r in BR for j in range(NA)]
N = len(top); F = []
for i in range(2):
    for j in range(NA):
        jn = (j + 1) % NA
        F.append([i * NA + j, (i + 1) * NA + j, (i + 1) * NA + jn, i * NA + jn])               # upper face
        F.append([N + i * NA + j, N + i * NA + jn, N + (i + 1) * NA + jn, N + (i + 1) * NA + j])  # underside
for j in range(NA):
    jn = (j + 1) % NA
    F.append([2 * NA + j, N + 2 * NA + j, N + 2 * NA + jn, 2 * NA + jn])                     # rim
m.raw(top + bot, F, 'hat', HAT)
m.plate('hat', [(-.03, 0), (.035, .05), (.045, .13), (.0, .19), (-.04, .12), (-.03, .04)], .012, TEAL_L, at=(.168, 0, 1.62), rot=rz(-12))   # feather tucked in the band

# ---------- clips
LEGS = [dict(u='leg_l', l='shin_l', f='foot_l', phase=0.0), dict(u='leg_r', l='shin_r', f='foot_r', phase=0.5)]
TORCH_IDLE = (-.36, -.34, 1.24)                       # wrist of the torch hand, model space: torch up and out
REST_L = (.25, -.05, .82)                             # wrist of the free hand, relaxed

def P(*ps):
    out = Pose()
    for p in ps: out = out * p
    return out
def lin(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return tuple(a + (b - a) * k for a, b in zip(v0, v1)) if isinstance(v0, tuple) else v0 + (v1 - v0) * k
    return keys[-1][1]
def mix(a, b, k): return tuple(lerp(x, y, k) for x, y in zip(a, b))
def arm(p, s, W, bend=(.3, .7, -1.0)):
    k = 1 if s == 'l' else -1
    m.reach(p, 'arm_' + s, 'fore_' + s, Vector(W), Vector((bend[0] * k, bend[1], bend[2])))
    return p

def idle(t):
    p = {}
    p['hips'] = P(rz(1.2 * wave(t)), move(.008 * wave(t), 0, .004 * wave(t, 0, 2)))
    p['chest'] = rx(1.2 * wave(t, 0, 2))
    p['head'] = P(rz(3.5 * wave(t, .25)), rx(-1.5 * wave(t, 0, 2)))
    p['eye_l'] = p['eye_r'] = size(1, 1, 1 - .92 * bump(t, .66, .70, .76))                       # blink
    arm(p, 'r', (-.36, -.34 + .01 * wave(t, .25), 1.24 + .015 * wave(t, 0, 2)))
    arm(p, 'l', (REST_L[0], REST_L[1] + .02 * wave(t, .5), REST_L[2] + .01 * wave(t, .25)))
    m.plant(p, LEGS)
    return p

def walk(t):
    dip = (1 - cos(4 * pi * t)) / 2
    p = {}
    p['hips'] = P(rz(3 * wave(t)), move(0, 0, -.02 * dip))
    p['chest'] = P(rx(-4), rz(-2 * wave(t)))
    p['head'] = P(rx(3), rz(-1.5 * wave(t)))
    arm(p, 'r', (-.36, -.34 + .02 * wave(t), 1.24 + .02 * wave(t, 0, 2)))
    arm(p, 'l', (.25, -.02 + .10 * wave(t, .25), .84 + .02 * wave(t, 0, 2)))
    m.step(p, t, LEGS, stride=.76, lift=.09, duty=.6)
    return p

def run(t):
    dip = (1 - cos(4 * pi * t)) / 2
    p = {}
    p['hips'] = P(rz(4 * wave(t)), move(0, 0, -.05 * dip))
    p['chest'] = P(rx(-12), rz(-4 * wave(t)))
    p['head'] = rx(8)
    arm(p, 'r', (-.40, -.38 + .03 * wave(t), 1.20 + .03 * wave(t, 0, 2)))
    arm(p, 'l', (.30, -.05 + .22 * wave(t, .25), .92 + .04 * wave(t, 0, 2)), bend=(.3, .4, -1.0))
    m.step(p, t, LEGS, stride=.81, lift=.16, duty=.4)
    return p

SW_R = [(0, (-.36, -.34, 1.24)), (.10, (-.46, .10, 1.26)), (.40, (.06, -.40, 1.20)), (.62, (.20, -.24, 1.12)),
        (.85, (-.10, -.30, 1.20)), (1, (-.36, -.34, 1.24))]
SW_L = [(0, (.25, -.05, .82)), (.10, (.30, .16, 1.02)), (.40, (.22, -.22, 1.00)), (.62, (.25, -.10, .95)), (1, (.25, -.05, .82))]
SW_TURN = [(0, 0), (.10, -26), (.40, 30), (.62, 34), (.85, 0), (1, 0)]
SW_SHIFT = [(0, 0), (.10, -.04), (.40, .03), (1, 0)]
def swing(t):
    p = {}
    turn = lin(t, SW_TURN)
    p['chest'] = rz(turn)
    p['hips'] = P(rz(.4 * turn), move(lin(t, SW_SHIFT), 0, 0))
    p['head'] = rz(-.3 * turn)
    arm(p, 'r', lin(t, SW_R))
    arm(p, 'l', lin(t, SW_L))
    m.plant(p, LEGS)
    return p

def hurt(t):
    a = bump(t, 0, .18, 1)
    p = {}
    p['chest'] = rx(20 * a)
    p['head'] = P(rx(14 * a), rz(-6 * a))
    p['hips'] = move(0, .03 * a, 0)
    p['eye_l'] = p['eye_r'] = size(1, 1, 1 - .45 * a)
    p['brow_l'] = p['brow_r'] = move(0, 0, .02 * a)
    arm(p, 'r', mix(TORCH_IDLE, (-.42, -.14, 1.32), a))
    arm(p, 'l', mix(REST_L, (.40, -.12, 1.12), a))
    m.plant(p, LEGS)
    return p

def fall(t):
    ts = t * 1.3
    k = clamp((ts - .30) / .45)                        # gravity: the fall starts slowly
    A = 88 * k * k                                     # degrees, backwards
    drop = -.80 * A / 88
    settle = .02 * bump(ts, .75, .82, .95)
    p = {}
    p['hips'] = P(rz(6 * sin(2 * pi * ts * 2) * (1 - k)), rx(A), move(0, 0, drop + settle))
    p['chest'] = rx(4 * bump(ts, 0, .2, .3))
    p['head'] = rx(10 * k)
    return p

def jump(t):
    ts = t * .7
    if ts < .22:
        dz = -.10 * ramp(ts, 0, .18) * (1 - ramp(ts, .18, .22))
    elif ts < .57:
        dz = .15 * (1 - ((ts - .395) / .175) ** 2)
    else:
        dz = -.10 * (1 - ramp(ts, .57, .70))
    air = bump(ts, .22, .395, .57)
    crouch = max(ramp(ts, 0, .18) * (1 - ramp(ts, .18, .22)), 1 - ramp(ts, .57, .70))
    p = {}
    p['hips'] = move(0, 0, dz)
    p['chest'] = rx(-6 * crouch + 4 * air)
    arm(p, 'r', mix(TORCH_IDLE, (-.42, -.22, 1.40), air))
    arm(p, 'l', mix(REST_L, (.42, -.22, 1.36), air))
    for s in ('l', 'r'):                                # tuck the feet in the air, plant them otherwise
        m.reach(p, 'leg_' + s, 'shin_' + s, m.bones['shin_' + s][1] + Vector((0, 0, .14 * air)), Vector((0, -1, 0)), last='foot_' + s)
    return p

def cheer(t):
    p = {}
    p['hips'] = P(rz(3 * wave(t)), move(0, 0, .03 * (1 - cos(2 * pi * t)) / 2))
    p['chest'] = rx(5)
    p['head'] = rx(8)
    arm(p, 'l', (.32, 0, 1.68 + .08 * wave(t)))
    arm(p, 'r', (-.34, -.12, 1.56 + .05 * wave(t, .5)))
    m.plant(p, LEGS)
    return p

def reach_(t):
    p = {}
    p['hips'] = move(0, 0, .006 * wave(t, 0, 2))
    p['chest'] = rx(-10 + wave(t, 0, 2))
    p['head'] = rx(-14)
    arm(p, 'l', (.20 + .02 * wave(t), -.58, 1.00 + .01 * wave(t, 0, 2)))
    arm(p, 'r', (-.30, -.38, 1.12 + .02 * wave(t, 0, 2)))
    m.plant(p, LEGS)
    return p

m.clip('idle', 2.6, idle, loop=True)
m.clip('walk', .70, walk, loop=True, speed=1.8)
m.clip('run', .44, run, loop=True, speed=4.6)
m.clip('swing', .45, swing)
m.clip('hurt', .4, hurt)
m.clip('fall', 1.3, fall)
m.clip('jump', .7, jump)
m.clip('cheer', 1.2, cheer, loop=True)
m.clip('reach', 2.0, reach_, loop=True)
m.attack('swing', 'Torch blow', 'melee', hit_at=.18, reach=1.2, color='#ffb040', bone='torch',
         at=tuple(float(c) for c in tp(.5)), about='Broad torch blow from the right, across the front.')
m.done()
