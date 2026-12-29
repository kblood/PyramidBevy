"""The Hollow Pyramid: the mummy, a friendly bandaged companion. Beige wraps in many tilted bands over a chunky body, a dark gap
across the face with two big glowing eyes that squint, loose bandage ends that swing from the wrist, the hip and the head, and a
broad gold-and-turquoise collar. Stands 1.65 m, feet on z = 0 when standing. Lies on its back with the origin under the body's middle."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *
import numpy as np

WRAP, WRAP2, WRAP3 = '#ead9b0', '#cbb385', '#e3cd9c'
DARK, GLOW, GOLD, TURQ, LAPIS = '#24160f', '#ffe27a', '#f2b632', '#2f8f8a', '#2b4fa8'
HIP = Vector((0, 0, .78))

m = Model('mummy', 'Mummy', height=1.65, about='A friendly mummy in beige wraps, with two glowing eyes and a gold and turquoise collar.')

# ---- bones: standing rest pose, left is +X, front is -Y
m.bone('root', (0, 0, 0), (0, 0, .2))
m.bone('hips', (0, 0, .78), (0, 0, .95), 'root')
m.bone('chest', (0, 0, .95), (0, 0, 1.22), 'hips')
m.bone('neck', (0, 0, 1.20), (0, 0, 1.28), 'chest')
m.bone('head', (0, 0, 1.28), (0, 0, 1.62), 'neck')
m.bones_lr('eye', (.09, -.20, 1.42), (.09, -.22, 1.42), 'head')
m.bones_lr('arm', (.22, 0, 1.16), (.30, 0, .92), 'chest')
m.bones_lr('fore', (.30, 0, .92), (.31, -.01, .70), 'arm')
m.bones_lr('hand', (.31, -.01, .70), (.32, -.04, .58), 'fore')
m.bones_lr('leg', (.13, 0, .80), (.14, -.01, .42), 'hips')
m.bones_lr('shin', (.14, -.01, .42), (.14, 0, .12), 'leg')
m.bones_lr('foot', (.14, 0, .12), (.14, -.20, .05), 'shin')
m.bones_lr('ragw', (.36, .03, .66), (.37, .03, .52), 'fore')
m.bones_lr('ragw2', (.37, .03, .52), (.38, .03, .36), 'ragw')
m.bone('raghip', (.10, .14, .80), (.12, .18, .58), 'hips')
m.bone('raghip2', (.12, .18, .58), (.13, .20, .40), 'raghip')
m.bone('ragh', (.05, .19, 1.52), (.09, .22, 1.30), 'head')
m.bone('ragh2', (.09, .22, 1.30), (.12, .24, 1.12), 'ragh')

# ---- helpers for the wraps
def prof(*keys):
    """keys (fraction along the part, width, depth) -> function of the fraction giving (width, depth)."""
    xs = [k[0] for k in keys]; ws = [k[1] for k in keys]; ds = [k[2] for k in keys]
    return lambda s: (float(np.interp(s, xs, ws)), float(np.interp(s, xs, ds)))

def base_tube(a, b, keys, color, bones, seg=12):
    a, b = Vector(a), Vector(b)
    m.tube([a.lerp(b, k[0]) for k in keys], [(k[1], k[2]) for k in keys], color, bones, seg=seg)

def wrap(a, b, size, start, span, turns, phase, color, bones, per_turn=10, seg=4, skin=.012):
    """One bandage: a strip wound round a part from a to b, lying from start to start+span (fractions of the part)."""
    a, b = Vector(a), Vector(b); D = (b - a).normalized()
    e1 = (Vector((1, 0, 0)) - D * D.x).normalized(); e2 = D.cross(e1)
    up = Vector((0, 0, 1)) if abs(D.z) < .8 else Vector((1, 0, 0))     # the strip stands up along its own width
    n = max(3, round(per_turn * turns)); path, rad = [], []
    for k in range(n + 1):
        u = k / n; s = start + span * u; w, d = size(s); th = 2 * pi * turns * u + phase
        path.append(a.lerp(b, s) + e1 * (cos(th) * (w + skin)) + e2 * (sin(th) * (d + skin))); rad.append((.03, .009))
    m.tube(path, rad, color, bones, seg=seg, cap=False, up=up)

def wraps(a, b, size, nb, span, turns, bones_of, per_turn=10, seg=4):
    """nb bandages spread evenly over the part; bones_of(mid fraction) gives the bones that move them."""
    for i in range(nb):
        st = i * (1 - span) / max(nb - 1, 1); mid = st + span / 2
        wrap(a, b, size, st, span, turns, 1.9 * i, (WRAP, WRAP2, WRAP3)[i % 3], bones_of(mid), per_turn, seg)

def head_wraps(nb=8):
    """Bandages round the head, from cheek to cheek over the back: the front is left for the face."""
    C = Vector((0, -.01, 1.40)); R = (.225 + .012, .225 + .012, .235 + .012)
    th0, th1 = -pi / 2 + .8, 3 * pi / 2 - .8
    for i in range(nb):
        lat0 = -1.0 + 2.05 * i / (nb - 1); path, rad, n = [], [], 18
        for k in range(n + 1):
            u = k / n; th = th0 + (th1 - th0) * u; la = lat0 + .3 * (u - .5)
            path.append(C + Vector((R[0] * cos(la) * cos(th), R[1] * cos(la) * sin(th), R[2] * sin(la)))); rad.append((.03, .009))
        m.tube(path, rad, (WRAP3, WRAP, WRAP2)[i % 3], 'head', seg=4, cap=False, up=(0, 0, 1))

# ---- body: the base under the wraps
TORSO = prof((0, .21, .14), (.2, .23, .16), (.45, .25, .18), (.7, .25, .18), (1, .20, .14))
TORSO_K = [(0, .21, .14), (.2, .23, .16), (.45, .25, .18), (.7, .25, .18), (1, .20, .14)]
LEG = prof((0, .13, .12), (.5, .11, .105), (1, .085, .08))
LEG_K = [(0, .13, .12), (.5, .11, .105), (1, .085, .08)]
UARM = prof((0, .095, .095), (1, .085, .085))
FARM = prof((0, .085, .085), (1, .075, .075))
TA, TB = Vector((0, 0, .64)), Vector((0, 0, 1.26))
base_tube(TA, TB, TORSO_K, WRAP2, ['hips', 'chest'], seg=14)
m.ball('chest', (.22, 0, 1.16), .10, WRAP2, seg=12, rings=7); m.ball('chest', (-.22, 0, 1.16), .10, WRAP2, seg=12, rings=7)
m.tube([(0, 0, 1.18), (0, 0, 1.34)], .10, WRAP2, ['neck', 'head'], seg=12)
m.ball('head', (0, -.01, 1.40), (.225, .225, .235), WRAP2, seg=20, rings=12, color2=WRAP)

for k in (1, -1):
    s = 'l' if k > 0 else 'r'
    base_tube(Vector((k * .13, 0, .80)), Vector((k * .14, 0, .14)), LEG_K, WRAP2, ['leg_' + s, 'shin_' + s], seg=12)
    base_tube(Vector((k * .22, 0, 1.16)), Vector((k * .30, 0, .92)), [(0, .095, .095), (1, .085, .085)], WRAP2, ['arm_' + s], seg=10)
    base_tube(Vector((k * .30, 0, .92)), Vector((k * .31, -.01, .70)), [(0, .085, .085), (1, .075, .075)], WRAP2, ['fore_' + s], seg=10)
    m.ball('foot_' + s, (k * .14, -.07, .085), (.115, .17, .085), WRAP2, seg=14, rings=8, color2=WRAP)

# ---- wraps: many tilted bands, two or three beige tones
def torso_bones(f): return ['hips'] if f < .35 else ['chest'] if f > .65 else ['hips', 'chest']
wraps(TA, TB, TORSO, 10, .40, 2, torso_bones, per_turn=10)
for k in (1, -1):
    s = 'l' if k > 0 else 'r'
    def leg_bones(f, s=s): return ['leg_' + s] if f < .5 else ['shin_' + s] if f > .6 else ['leg_' + s, 'shin_' + s]
    wraps(Vector((k * .13, 0, .80)), Vector((k * .14, 0, .14)), LEG, 7, .5, 1.5, leg_bones)
    wraps(Vector((k * .22, 0, 1.16)), Vector((k * .30, 0, .92)), UARM, 4, .5, 1.2, lambda f, s=s: ['arm_' + s])
    wraps(Vector((k * .30, 0, .92)), Vector((k * .31, -.01, .70)), FARM, 4, .5, 1.2, lambda f, s=s: ['fore_' + s])
    wraps(Vector((k * .315, -.02, .66)), Vector((k * .32, -.06, .55)), lambda f: (.09, .10), 2, .6, 1.0, lambda f, s=s: ['hand_' + s], per_turn=8)
    wraps(Vector((k * .14, 0, .12)), Vector((k * .14, -.19, .06)), lambda f: (.11, .085), 3, .6, 1.0, lambda f, s=s: ['foot_' + s], per_turn=8)
head_wraps(8)

# ---- face: a dark gap across the face, two big glowing eyes, a nose and a smile
m.ball('head', (0, -.17, 1.42), (.20, .09, .07), DARK, seg=24, rings=10)
for k in (1, -1):
    s = 'l' if k > 0 else 'r'; eb = 'eye_' + s
    m.ball(eb, (k * .09, -.225, 1.42), .065, GLOW, seg=16, rings=9, glow=2.5)
    m.ball(eb, (k * .09, -.29, 1.42), (.026, .015, .03), DARK, seg=8, rings=5, gloss=True)
m.ball('head', (0, -.23, 1.33), (.04, .05, .045), WRAP3, seg=10, rings=6)
m.tube([(x, -.205, 1.27 + 2.5 * x * x) for x in (-.09, -.045, 0, .045, .09)], .012, DARK, 'head', seg=5)

# ---- broad gold-and-turquoise collar on the chest
COLLAR = [(.17, 1.10), (.21, 1.12), (.26, 1.15), (.285, 1.19), (.27, 1.23), (.20, 1.255), (.12, 1.255)]
m.lathe('chest', (0, 0, 0), COLLAR, GOLD, seg=28, squash=.75, metal=True)
m.lathe('chest', (0, 0, 0), [(.265, 1.17), (.295, 1.185), (.292, 1.20), (.262, 1.205)], TURQ, seg=28, squash=.75)
for i in range(16):
    a = 2 * pi * i / 16
    at = (.31 * cos(a), .31 * sin(a) * .75, 1.18)
    if i % 2: m.ball('chest', at, .022, LAPIS, seg=6, rings=4)
    else: m.ball('chest', at, .022, GOLD, seg=6, rings=4, metal=True)

# ---- loose bandage ends with their own bones: wrists, hip, head
for k in (1, -1):
    s = 'l' if k > 0 else 'r'
    m.tube([(k * .36, .03, .66), (k * .37, .03, .52), (k * .38, .03, .36)], [(.05, .014), (.055, .014), (.04, .01)], WRAP3, ['ragw_' + s, 'ragw2_' + s], seg=6)
m.tube([(.10, .15, .80), (.12, .18, .58), (.13, .20, .40)], [(.05, .012), (.05, .012), (.03, .008)], WRAP2, ['raghip', 'raghip2'], seg=5)
m.tube([(.05, .19, 1.52), (.09, .22, 1.30), (.12, .24, 1.12)], [(.04, .012), (.04, .012), (.03, .008)], WRAP2, ['ragh', 'ragh2'], seg=5)

# ---- mitten hands: palm, three fused fingers and a thumb, wrapped
for k in (1, -1):
    s = 'l' if k > 0 else 'r'; hb = 'hand_' + s
    m.ball(hb, (k * .315, -.03, .63), (.085, .10, .10), WRAP, seg=14, rings=8, color2=WRAP2)
    for dx in (-.06, 0, .06):
        m.tube([(k * (.315 + dx), -.05, .62), (k * (.315 + dx * 1.1), -.12, .555), (k * (.315 + dx * 1.1), -.145, .50)], [.036, .034, .03], WRAP, hb, seg=7)
    m.tube([(k * .36, -.03, .66), (k * .40, -.08, .62), (k * .41, -.13, .57)], [.042, .038, .032], WRAP3, hb, seg=7)

# ---- poses
LEGS = [dict(u='leg_l', l='shin_l', f='foot_l', phase=0, bend=(.1, -1, 0)), dict(u='leg_r', l='shin_r', f='foot_r', phase=.5, bend=(-.1, -1, 0))]

def root_pose(a, hw):
    """Turns the whole body by a degrees about the hips (rx), with the hips point at world hw."""
    q = rx(a).q
    return Pose(q, Vector(hw) - q @ HIP)

LIE_ROOT = root_pose(90, (0, -.045, .16))                                    # on its back: the body's middle at the origin
LIE_FOOT = {k: LIE_ROOT.q @ Vector((k * .14, 0, .12)) + LIE_ROOT.loc for k in (1, -1)}

def tgt(p, x, y, z):
    """A hand target that moves with the chest, in its rest coordinates."""
    return m.point(p, 'chest', (x, y, z))

def arms(p, L, R, bl=(1, 0, -.2), br=(-1, 0, -.2)):
    m.reach(p, 'arm_l', 'fore_l', L, bl, last='hand_l')
    m.reach(p, 'arm_r', 'fore_r', R, br, last='hand_r')
    return p

def idle(t):
    b = wave(t); look = track(t, (0, 0), (.25, 0), (.35, 1), (.55, 1), (.65, -1), (.85, -1), (.95, 0), (1, 0))
    blink = bump(t, .86, .92, .98)
    p = {'hips': move(0, 0, .012 * wave(t, 0, 2)) * rz(1.5 * b),
         'chest': rx(-1.5 * b) * rz(2 * look), 'neck': rz(3 * look),
         'head': rz(14 * look) * rx(2 * wave(t, .2)),
         'eye_l': size(1, 1, 1 - .85 * blink), 'eye_r': size(1, 1, 1 - .85 * blink),
         'raghip': rx(4 * wave(t, .3)), 'raghip2': rx(6 * wave(t, .4)), 'ragh': rx(6 * wave(t, .2)), 'ragh2': rx(8 * wave(t, .35)),
         'ragw_l': rx(5 * wave(t, .1)), 'ragw_r': rx(5 * wave(t, .6)), 'ragw2_l': rx(8 * wave(t, .3)), 'ragw2_r': rx(8 * wave(t, .8))}
    return m.plant(p, LEGS)

def walk(t):
    s = wave(t, .25); c2 = wave(t, 0, 2)
    p = {'hips': move(0, 0, .018 * c2) * rz(6 * s) * rx(-3), 'chest': rx(-6) * rz(-6 * s), 'neck': rz(-3 * s),
         'head': rx(6) * rz(5 * wave(t, .1)),
         'raghip': rx(14 * wave(t, .25)), 'ragh': rx(8 * wave(t, .25)),
         'ragw_l': rx(18 * wave(t, .25)), 'ragw_r': rx(18 * wave(t, .75)), 'ragw2_l': rx(10 * wave(t, .3)), 'ragw2_r': rx(10 * wave(t, .8))}
    m.step(p, t, LEGS, .648, .07, .6)
    return arms(p, tgt(p, .30, -.28 + .04 * s, .92 + .02 * c2), tgt(p, -.30, -.28 - .04 * s, .92 + .02 * c2))

def run(t):
    s = wave(t, .25); c2 = wave(t, 0, 2)
    p = {'hips': move(0, 0, .05 * abs(c2)) * rx(-12) * rz(6 * s), 'chest': rx(-14) * rz(-6 * s), 'neck': rx(-4), 'head': rx(14) * rz(8 * wave(t)),
         'raghip': rx(30 * s), 'raghip2': rx(20 * s), 'ragh': rx(30 * wave(t, .3)), 'ragh2': rx(20 * wave(t, .4)),
         'ragw_l': rx(40 * wave(t, .5)), 'ragw_r': rx(40 * wave(t, 0)), 'ragw2_l': rx(25 * wave(t, .5)), 'ragw2_r': rx(25 * wave(t, 0))}
    m.step(p, t, LEGS, .736, .14, .4)
    L = tgt(p, .42 + .05 * wave(t, .25, 2), -.03, 1.46 + .12 * wave(t, 0, 2))
    R = tgt(p, -.42 - .05 * wave(t, .25, 2), -.03, 1.46 - .12 * wave(t, 0, 2))
    return arms(p, L, R, bl=(1, 0, 0), br=(-1, 0, 0))

def scared(t):
    sh = wave(t, 0, 2); sh2 = wave(t, .25, 3)
    p = {'hips': move(0, 0, .008 * sh), 'chest': rx(8 + 2 * sh) * rz(3 * sh2), 'neck': rx(4), 'head': rx(-10) * rz(7 * sh2),
         'eye_l': size(1.25, 1.25, 1.25), 'eye_r': size(1.25, 1.25, 1.25),
         'raghip': rx(10 * sh), 'ragh': rx(14 * sh2), 'ragw_l': rx(12 * sh2), 'ragw_r': rx(12 * sh2)}
    m.plant(p, LEGS)
    return arms(p, tgt(p, .22, -.22, 1.30 + .02 * sh), tgt(p, -.22, -.22, 1.30 - .02 * sh), bl=(1, 0, -.2), br=(-1, 0, -.2))

def cheer(t):
    b = abs(wave(t, 0, 2))
    p = {'hips': move(0, 0, .05 * b), 'chest': rx(-4 * b) * rz(4 * wave(t)), 'neck': rz(3 * wave(t)), 'head': rx(-6 * b) * rz(8 * wave(t)),
         'raghip': rx(10 * wave(t)), 'ragw_l': rx(20 * wave(t, .5)), 'ragw_r': rx(20 * wave(t, 0))}
    m.plant(p, LEGS)
    return arms(p, tgt(p, .36, -.04, 1.42 + .08 * wave(t, 0, 2)), tgt(p, -.36, -.04, 1.42 - .08 * wave(t, 0, 2)), bl=(1, 0, .3), br=(-1, 0, .3))

def c_jump(t):
    cr = track(t, (0, 0), (.28, 1), (.42, 1), (.55, 0), (1, 0))
    air = bump(t, .40, .56, .82)
    p = {'hips': move(0, 0, -.20 * cr + .26 * air) * rx(-14 * cr), 'chest': rx(-8 * cr - 6 * air), 'neck': rx(-4 * cr),
         'head': rx(-8 * cr + 6 * air), 'eye_l': size(1 + .2 * air, 1 + .2 * air, 1 + .2 * air), 'eye_r': size(1 + .2 * air, 1 + .2 * air, 1 + .2 * air),
         'raghip': rx(20 * air), 'ragh': rx(20 * air)}
    for k in (1, -1):
        s = 'l' if k > 0 else 'r'
        m.reach(p, 'leg_' + s, 'shin_' + s, Vector((k * .14, -.02 * cr, .12 + .30 * air)), (k * .1, -1, 0), last='foot_' + s)
    A = smooth(ramp(t, .3, .45)) * (1 - smooth(ramp(t, .8, 1)))
    L = Vector(tgt(p, .32, -.04, .58)).lerp(Vector(tgt(p, .36, -.02, 1.55)), A)
    R = Vector(tgt(p, -.32, -.04, .58)).lerp(Vector(tgt(p, -.36, -.02, 1.55)), A)
    return arms(p, L, R)

def c_wave(t):
    base = idle(t); w = idle(t)
    k = smooth(ramp(t, .08, .22)) * (1 - smooth(ramp(t, .84, 1)))
    L = tgt(w, .34 + .05 * wave(t, 0, 3), -.06, 1.40 + .03 * wave(t, 0, 3))
    m.reach(w, 'arm_l', 'fore_l', L, (1, 0, 0), last='hand_l')
    return blend(base, w, k)

def c_lie(t):
    b = wave(t)
    p = {'root': LIE_ROOT, 'chest': rx(1.2 * b), 'raghip': rx(3 * b), 'ragh': rx(2 * b),
         'eye_l': size(1, 1, .45), 'eye_r': size(1, 1, .45)}
    return arms(p, tgt(p, -.08, -.22, 1.08), tgt(p, .08, -.22, 1.08), bl=(1, 0, 0), br=(-1, 0, 0))

def c_rise(t):
    a = track(t, (0, 90), (.3, 72), (.55, 38), (.8, 10), (1, 0))
    S = smooth(ramp(t, .35, .95)); S2 = smooth(ramp(t, .45, 1)); S3 = smooth(ramp(t, .3, 1))
    hw = Vector((0, lerp(-.045, 0, S), lerp(.16, .78, S)))
    p = {'root': root_pose(a, hw),
         'head': rz(track(t, (0, 0), (.25, 0), (.45, 28), (.7, -24), (.9, 0), (1, 0))),
         **{'eye_l': size(1, 1, track(t, (0, .45), (.12, .45), (.3, 1), (1, 1))), 'eye_r': size(1, 1, track(t, (0, .45), (.12, .45), (.3, 1), (1, 1)))}}
    for k in (1, -1):
        s = 'l' if k > 0 else 'r'
        m.reach(p, 'leg_' + s, 'shin_' + s, Vector(LIE_FOOT[k]).lerp(Vector((k * .14, 0, .12)), S2), (k * .1, -1, 0), last='foot_' + s)
    L = Vector(tgt(p, -.08, -.22, 1.08)).lerp(Vector(tgt(p, .32, -.04, .58)), S3)
    R = Vector(tgt(p, .08, -.22, 1.08)).lerp(Vector(tgt(p, -.32, -.04, .58)), S3)
    arms(p, L, R, bl=(1, 0, 0), br=(-1, 0, 0))
    return blend(p, idle(0), smooth(ramp(t, .9, 1)))

m.clip('lie', 3.0, c_lie, loop=True)
m.clip('rise', 2.6, c_rise)
m.clip('idle', 2.8, idle, loop=True)
m.clip('walk', .6, walk, loop=True, speed=1.8)
m.clip('run', .4, run, loop=True, speed=4.6)
m.clip('jump', .7, c_jump)
m.clip('scared', .8, scared, loop=True)
m.clip('wave', 1.4, c_wave)
m.clip('cheer', 1.0, cheer, loop=True)
m.done()
