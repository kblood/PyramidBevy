"""Bat: a small cartoon bat, 0.7 m span. Front towards -Y, wings in the XZ plane.
Origin: fly loop at the body centre; hang loop has the feet (grip) at the origin and the body hanging 0.07 m below it."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from forge import *

m = Model('bat', 'Bat', height=.22, about='Small cartoon bat, 0.7 m span. Flies in loops, hangs upside down.')
BODY, MEMBRANE, EYE, EAR, BONE = '#6e4a6e', '#5a3576', '#ffe27a', '#3b2358', '#2a1838'
K = {'l': 1.0, 'r': -1.0}

m.bone('root', (0, 0, 0), (0, 0, .05))
m.bone('body', (0, 0, 0), (0, 0, .08), 'root')
m.bone('head', (0, -.06, .02), (0, -.09, .04), 'body')
m.bones_lr('arm', (.03, 0, .03), (.20, 0, .09), 'body')
m.bones_lr('forearm', (.20, 0, .09), (.36, 0, .04), 'arm')
m.bones_lr('finger', (.36, 0, .04), (.44, 0, -.09), 'forearm')
m.bones_lr('leg', (.02, 0, -.03), (.03, 0, -.08), 'body')

m.ball('body', (0, 0, 0), (.05, .09, .06), BODY, seg=14, rings=9)        # body
m.ball('head', (0, -.085, .02), (.05, .043, .045), BODY, seg=14, rings=9)   # head
m.spike('head', (.025, -.09, .04), (.04, -.09, .13), .025, EAR, mirror=True)   # ears
m.ball('head', (.02, -.128, .03), .012, EYE, gloss=True, mirror=True, seg=10, rings=6)    # eyes
m.tube([(.02, 0, -.03), (.03, 0, -.08)], .01, BODY, 'leg_l', mirror=True)   # legs and feet

# wing membrane: from the shoulder over the arm, scalloped trailing edge, back to the body
OUT = [(.03, .04), (.20, .11), (.36, .04), (.44, -.09), (.36, -.07), (.33, -.14), (.24, -.08), (.18, -.17), (.12, -.09), (.06, -.14), (.03, -.04)][::-1]
def wing_bones(x, z):
    if x < .18: return {'arm_l': 1.0}
    if x < .34: return {'forearm_l': 1.0}
    return {'finger_l': 1.0}
m.plate('arm_l', OUT, .01, MEMBRANE, bones=wing_bones, mirror=True)
m.tube([(.36, 0, .04), (.44, 0, -.09)], .007, BONE, 'finger_l', mirror=True, seg=8)       # wing fingers show through the membrane
m.tube([(.20, 0, .09), (.33, 0, -.14)], .006, BONE, 'forearm_l', mirror=True, seg=8)

def fly(t):
    f = wave(4 * t)                                                      # four flaps per loop
    p = {'root': move(0, 0, .01 * wave(4 * t)), 'body': rx(4 * f)}
    for s in 'lr':
        k = K[s]
        p[f'arm_{s}'] = ry(-40 * k * f)
        p[f'forearm_{s}'] = ry(-25 * k * f)
        p[f'finger_{s}'] = ry(-15 * k * f)
    return p

def hang(t):
    breathe = wave(t)
    p = {'root': move(0, 0, -.07), 'body': rx(180) * size(1, 1, 1 + .02 * breathe), 'head': rx(6 * wave(t, .5))}
    for s in 'lr':                                                       # wings drape loosely round the body, body stays visible
        k = K[s]
        p[f'arm_{s}'] = ry(35 * k + 4 * breathe)
        p[f'forearm_{s}'] = ry(45 * k)
        p[f'finger_{s}'] = ry(15 * k)
    return p

m.clip('fly', .4, fly, loop=True)
m.clip('hang', 2.0, hang, loop=True)
m.done()
