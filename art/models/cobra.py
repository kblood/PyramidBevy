"""King cobra: a cartoon villain. It coils on the floor, rears up, spreads its hood and strikes.

cobra_king.py builds the great guardian from this same code: make(id, name, scale, king).

Bones: 's00' (tail tip) to 's15' (neck top) is the spine, 16 bones along 2.3 m; 'hood' hangs from 's14';
'head' from 's15'; 'jaw' from 'head'; 'tongue' from 'jaw' (the forked tongue).
Clips: idle 2.4 (loop), slither 1.0 (loop, speed 1.2 m/s), windup 0.7, strike 0.45 (hit at 0.12 s), hit 0.35,
death 1.1, sleep 3.0 (loop).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *
from forge import _along
from mathutils import Vector

NB = 16                                              # spine bones
BONES = [f's{i:02d}' for i in range(NB)]
SPINE = 2.3                                          # metres of spine; the head adds about 0.1
OLIVE, DARK, CREAM = '#8f7a2e', '#3a2c14', '#f1e2b8'
CARN, LAPIS, GOLD, BLACK = '#c8452c', '#2b4fa8', '#f2b632', '#1c1a1f'
AMBER, FANG, TONGUE, SCAR, MOUTH = '#ffb000', '#f4ead0', '#b3262e', '#c9b8a0', '#3a0c10'
VENTRAL = Vector((0, -.5, -1))                       # down and forward: where the belly faces
RAD = [(0, .022), (.06, .05), (.14, .078), (.80, .080), (.93, .074), (1, .066)]   # radius by spine fraction
HOOD = [(0, .62), (.09, .64), (.17, .72), (.24, .84), (.26, .95), (.22, 1.04), (.12, 1.10), (0, 1.12),
        (-.12, 1.10), (-.22, 1.04), (-.26, .95), (-.24, .84), (-.17, .72), (-.09, .64)]    # (x, z), counter-clockwise from the front


# ---------- the spine: a coil on the floor, then the neck rising to the head ----------
def _curve(phi0):
    """Spiral from the tail tip (angle phi0, radius .56) inwards to (0, .30) at pi/2, then a cubic neck up to the head."""
    pts = []
    for i in range(241):
        t = i / 240; phi = phi0 + (math.pi / 2 - phi0) * t; r = .56 + (.30 - .56) * t
        pts.append(Vector((r * math.cos(phi), r * math.sin(phi), .08)))
    P = [Vector((0, .30, .08)), Vector((0, .22, .55)), Vector((0, .06, .86)), Vector((0, -.04, .96))]
    for i in range(1, 241):
        t = i / 240; u = 1 - t
        pts.append(P[0] * u ** 3 + P[1] * (3 * u * u * t) + P[2] * (3 * u * t * t) + P[3] * t ** 3)
    return pts


def _arc(pts):
    ln = [0.0]
    for a, b in zip(pts, pts[1:]): ln.append(ln[-1] + (b - a).length)
    return ln


def _point(pts, ln, s):
    s = min(max(s, 0.0), ln[-1])
    for i in range(len(pts) - 1):
        if ln[i + 1] >= s:
            k = (s - ln[i]) / max(ln[i + 1] - ln[i], 1e-9)
            return pts[i].lerp(pts[i + 1], k)
    return pts[-1].copy()


def _solve_phi0():
    lo, hi = -4.0, 1.5                               # longer spine for smaller phi0: bisect to SPINE metres
    for _ in range(60):
        mid = (lo + hi) / 2
        if _arc(_curve(mid))[-1] > SPINE: lo = mid
        else: hi = mid
    return (lo + hi) / 2


CURVE = _curve(_solve_phi0()); LN = _arc(CURVE); L = LN[-1]
JOINT = [_point(CURVE, LN, i / NB * L) for i in range(NB + 1)]     # bone i: JOINT[i] to JOINT[i+1]
TF = [j / 47 for j in range(48)]                                    # 48 tube points, equal steps of arc
TP = [_point(CURVE, LN, f * L) for f in TF]


def _rad(f):
    for (a, ra), (b, rb) in zip(RAD, RAD[1:]):
        if f <= b: return ra + (rb - ra) * (f - a) / (b - a)
    return RAD[-1][1]


# ---------- building helpers ----------
def shell(m, pts, fr, radii, color, arc=None, seg=18, **kw):
    """A ring band or a belly scute around the spine. arc=(a0, a1) degrees around the belly (0 = down and forward),
    None for a full ring. fr: spine fraction of each point, for the skin weights."""
    n = len(pts); verts, wts = [], []
    angs = [2 * math.pi * j / seg for j in range(seg)] if arc is None else \
           [math.radians(arc[0] + (arc[1] - arc[0]) * j / (seg - 1)) for j in range(seg)]
    for i, p in enumerate(pts):
        T = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        V = (VENTRAL - T * VENTRAL.dot(T)).normalized(); W = T.cross(V)
        w = _along(BONES, fr[i], .5)
        for a in angs:
            verts.append(p + (V * math.cos(a) + W * math.sin(a)) * radii[i]); wts.append(w)
    faces = []
    for i in range(n - 1):
        for j in range(seg):
            if arc is None: j2 = (j + 1) % seg
            elif j == seg - 1: continue
            else: j2 = j + 1
            faces.append([i * seg + j, i * seg + j2, (i + 1) * seg + j2, (i + 1) * seg + j])
    m.raw(verts, faces, wts, color, **kw)


def bend(x=None, z=None):
    """Per-bone bends in degrees for the spine. x tips it back (+) or forward (-); z turns it sideways on the floor."""
    out = {}
    for i, b in enumerate(BONES):
        p = Pose()
        if x and x[i]: p = p * rx(x[i])
        if z and z[i]: p = p * rz(z[i])
        out[b] = p
    return out


def neck(total):
    """Spread a total bend (degrees) over the upper spine (bones 8 to 15)."""
    return [total / 8 if i >= 8 else 0.0 for i in range(NB)]


def _scaled(fn, s):
    if s == 1: return fn
    def g(t):
        return {b: Pose(p.q, p.loc * s, p.s) for b, p in fn(t).items()}
    return g


# ---------- poses ----------
REST = {}
WINDUP = merge(bend(x=neck(35)), {'hood': size(1.6, 1, 1), 'jaw': rx(-38)})       # rears back, hood wide, mouth open
LUNGE = merge(bend(x=neck(-69)), {'s12': move(0, -.3, 0), 'jaw': rx(-38)})       # neck flat and forward, mouth open
SLEEP = bend(x=neck(-62))                                                          # head down on the coils


def idle(t):
    z = [1.1 * wave(t, -.05 * i) for i in range(NB)]
    x = [.5 * wave(t, .25 - .04 * i) for i in range(NB)]
    f = bump(t, .62, .66, .74)                                                     # tongue flick
    return merge(bend(x=x, z=z), {'head': rx(3 * wave(t, .2)), 'tongue': rx(-45 * f) * move(0, -.05 * f, 0)})


def slither(t):
    z = [13 * wave(t, -.09 * i) for i in range(NB)]                                # S-wave runs along the body
    return merge(bend(x=neck(-66), z=z), {'jaw': rx(-4), 'hood': size(.35, 1, 1)})  # hood folded flat along the neck


def windup(t):
    return blend(REST, WINDUP, smooth(t))


def strike(t):
    if t < .27: return blend(WINDUP, LUNGE, smooth(t / .27))                    # hit at 0.12 s
    return blend(LUNGE, REST, smooth((t - .27) / .73))


def hit(t):
    e = bump(t, 0, .2, 1)                                                          # flinch back, then a shake
    return merge(bend(x=neck(30 * e), z=[0 if i < 8 else 4 * (1 - t) * math.sin(2 * math.pi * 3 * t) for i in range(NB)]),
                 {'jaw': rx(-14 * e)})


def death(t):
    lie = merge(bend(x=neck(-80)), {'head': move(0, 0, .03), 'jaw': rx(-8), 'hood': size(.35, 1, 1)})
    return blend(REST, lie, smooth(t))


def sleep(t):
    z = [wave(t, -.03 * i) for i in range(NB)]
    return merge(blend(REST, SLEEP, .9), bend(z=z), {'head': rx(3 * wave(t, .25)), 'hood': size(.5, 1, 1)})


# ---------- the model ----------
def make(mid, name, scale=1.0, king=False):
    body = BLACK if king else OLIVE
    band = GOLD if king else DARK
    belly = GOLD if king else CREAM
    hoodc = BLACK if king else OLIVE
    kw = dict(metal=True) if king else {}
    m = Model(mid, name, height=1.0 * scale, about='king cobra' if not king else 'great cobra guardian', static=False)
    m.bone('root', (0, 0, 0), (0, 0, .2))
    for i, b in enumerate(BONES):
        m.bone(b, JOINT[i], JOINT[i + 1], 'root' if i == 0 else BONES[i - 1])
    m.bone('hood', (0, .07, .80), (0, .07, .92), 's14')
    m.bone('head', JOINT[NB], (0, -.14, .96), 's15')
    m.bone('jaw', (0, -.10, .92), (0, -.25, .90), 'head')
    m.bone('tongue', (0, -.16, .915), (0, -.30, .91), 'jaw')

    # body: one tube along the spine, then dark bands and cream (or gold) belly scutes on top
    m.tube(TP, [_rad(f) for f in TF], body, BONES, seg=18)
    for c in (.12, .20, .28, .36, .44, .52, .60, .68, .76, .84):
        fr = [c - .015, c, c + .015]
        shell(m, [_point(CURVE, LN, f * L) for f in fr], fr, [_rad(f) + .004 for f in fr], band, **kw)
    for i in range(0, 45, 3):
        fr = TF[i:i + 2]
        shell(m, TP[i:i + 2], fr, [_rad(f) + .006 for f in fr], belly, arc=(-70, 70), seg=8, **kw)

    # hood: a wide flat fan in front of the neck, with marks on the front and a spectacle on the back
    m.plate('hood', HOOD, .035, hoodc, at=(0, .07, 0))
    for x, z in ((.23, .80), (.255, .92), (.23, 1.02), (.12, 1.085), (-.12, 1.085), (-.23, 1.02), (-.255, .92), (-.23, .80)):
        m.ball('hood', (x, .05, z), (.024, .012, .03), GOLD if king else CARN, seg=10, rings=6, **kw)
    m.ball('hood', (0, .05, .90), (.05, .012, .07), GOLD if king else LAPIS, seg=12, rings=6, **kw)
    m.ball('hood', (0, .05, .72), (.03, .012, .03), GOLD if king else LAPIS, seg=10, rings=5, **kw)
    for s in (1, -1):                                                   # spectacle, on the back (+Y) of the hood
        m.ball('hood', (s * .085, .085, .88), (.07, .012, .085), GOLD if king else LAPIS, seg=14, rings=6, **kw)
        m.ball('hood', (s * .085, .093, .88), (.038, .010, .05), BLACK if king else CREAM, seg=12, rings=6, **kw)
        m.ball('hood', (s * .085, .100, .88), (.012, .010, .02), GOLD if king else DARK, seg=8, rings=4, **kw)

    # head: wedge with brow ridges, amber slit eyes, fangs, open jaw, forked tongue
    m.ball('head', (0, -.06, .97), (.085, .115, .072), body, seg=18, rings=10)
    m.ball('head', (0, -.17, .955), (.068, .08, .052), body, seg=16, rings=9)
    m.ball('head', (0, -.14, 1.02), (.105, .07, .035), body, seg=16, rings=8)
    m.ball('head', (0, -.14, .93), (.05, .07, .03), MOUTH, seg=12, rings=6)
    for s in (1, -1):
        m.ball('head', (s * .06, -.12, 1.03), (.05, .035, .022), DARK, seg=12, rings=6)           # brow ridge
        m.ball('head', (s * .062, -.115, .99), (.03, .03, .028), AMBER, seg=12, rings=7, glow=3, gloss=True)
        m.ball('head', (s * .062, -.14, .99), (.007, .006, .024), '#140c04', seg=8, rings=4, gloss=True)
        m.spike('head', (s * .035, -.19, .945), (s * .035, -.205, .84), .011, FANG, seg=10)
    m.ball('jaw', (0, -.15, .915), (.052, .10, .028), belly, seg=16, rings=8)
    m.tube([(0, -.16, .915), (0, -.27, .91), (0, -.33, .905)], [.011, .008, .008], TONGUE, 'tongue', seg=8)
    for s in (1, -1):
        m.tube([(0, -.33, .905), (s * .02, -.40, .90)], [.006, .003], TONGUE, 'tongue', seg=8)
    if king:                                                            # gold uraeus crown and guardian's scars
        m.lathe('head', (0, -.06, 1.06), [(.08, 0), (.09, .012), (.06, .03), (.02, .045)], GOLD, metal=True, seg=20)
        m.spike('head', (0, -.06, 1.09), (0, -.06, 1.17), .014, GOLD, metal=True)
        m.spike('head', (0, -.14, 1.05), (0, -.17, 1.13), .012, GOLD, metal=True)
        for s in (1, -1):
            m.spike('head', (s * .05, -.06, 1.08), (s * .08, -.06, 1.14), .010, GOLD, metal=True)
        m.tube([(.07, -.12, .95), (-.02, -.18, .97)], [.004, .004], SCAR, 'head', seg=8)
        p = _point(CURVE, LN, .70 * L)
        m.tube([p + Vector((.05, -.085, .02)), p + Vector((-.04, -.09, -.02))], [.005, .005], SCAR, 's11', seg=8)
        p = _point(CURVE, LN, .84 * L)
        m.tube([p + Vector((-.06, -.08, .0)), p + Vector((.02, -.085, .03))], [.005, .005], SCAR, 's13', seg=8)
        m.tube([(-.16, .05, .74), (.10, .07, .92)], [.004, .004], SCAR, 'hood', seg=8)

    # clips and what the game does with them
    def C(name_, secs, fn, **k): m.clip(name_, secs, _scaled(fn, scale), **k)
    C('idle', 2.4, idle, loop=True)
    C('slither', 1.0, slither, loop=True, speed=1.2 * scale)
    C('windup', .7, windup)
    C('strike', .45, strike)
    C('hit', .35, hit)
    C('death', 1.1, death)
    C('sleep', 3.0, sleep, loop=True)
    m.attack('strike', 'Bite', 'melee', .12, 1.3 * scale, CARN, effect='poison',
             about='lunges from the windup and bites at 0.12 s')

    if scale != 1:                                                      # scale the rest shape; poses scale with loc
        m.v = [v * scale for v in m.v]
        for b, (h, t, par) in list(m.bones.items()): m.bones[b] = (h * scale, t * scale, par)
    m.done()


if __name__ == '__main__':
    make('cobra', 'King cobra')
