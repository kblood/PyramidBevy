"""Skeleton: a cartoon explorer who sat down against the wall and never got up. Back against y = 0, facing -Y, hat on."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from propkit import *

m = Model('skeleton', 'Unlucky explorer', height=1.3, static=True)
BONE, BONE2, DARK = '#efe6cf', '#d8cdb0', '#1e1410'
BROWN, BAND = '#8a4b2b', '#2b1a10'

# spine, pelvis, ribs
m.box('root', (0, -0.12, 0.30), (0.30, 0.2, 0.14), BONE, color2=BONE2, bevel=0.3)
m.tube([(0, -0.10, 0.36), (0, -0.09, 0.5), (0, -0.09, 0.66), (0, -0.09, 0.84)], [0.03, 0.03, 0.032, 0.03], BONE, 'root')
for z in (0.42, 0.52, 0.62, 0.72):
    m.ball('root', (0, -0.095, z), (0.04, 0.035, 0.03), BONE)
for k in range(5):
    z = 0.55 + k * 0.06
    for s in (1, -1):
        m.tube([(0, -0.09, z), (s * 0.1, -0.11, z - 0.005), (s * 0.17, -0.17, z - 0.015), (s * 0.16, -0.24, z - 0.04), (s * 0.09, -0.27, z - 0.06)],
               [0.018, 0.02, 0.02, 0.018, 0.014], BONE, 'root')
m.tube([(0, -0.25, 0.55), (0, -0.27, 0.7), (0, -0.25, 0.85)], [0.02, 0.024, 0.02], BONE, 'root')   # breastbone
m.tube([(-0.12, -0.12, 0.84), (0, -0.1, 0.86), (0.12, -0.12, 0.84)], [0.02, 0.02, 0.02], BONE, 'root')  # collarbone
m.tube([(0, -0.09, 0.84), (0, -0.1, 0.93)], [0.03, 0.03], BONE, 'root')                               # neck

# skull with hollow eyes, nose and a row of teeth
m.ball('root', (0, -0.1, 1.0), (0.1, 0.11, 0.12), BONE, color2=BONE2)
m.ball('root', (0, -0.14, 0.915), (0.075, 0.08, 0.035), BONE)                                        # jaw
for s in (1, -1):
    m.ball('root', (s * 0.04, -0.2, 1.02), (0.03, 0.02, 0.03), DARK, gloss=True)
m.ball('root', (0, -0.2, 0.99), (0.012, 0.01, 0.02), DARK)
for k in range(5):
    m.box('root', (-0.04 + 0.02 * k, -0.19, 0.9), (0.016, 0.02, 0.025), BONE, bevel=0.3)

# arms resting on the knees, hands at rest
for s in (1, -1):
    m.tube([(s * 0.2, -0.1, 0.8), (s * 0.27, -0.28, 0.62), (s * 0.2, -0.42, 0.48)], [0.04, 0.032, 0.026], BONE, 'root')
    m.ball('root', (s * 0.27, -0.28, 0.62), (0.04, 0.04, 0.04), BONE)
    m.ball('root', (s * 0.2, -0.46, 0.46), (0.05, 0.04, 0.03), BONE)

# legs stretched out in front, feet on the ground
for s in (1, -1):
    m.tube([(s * 0.11, -0.12, 0.3), (s * 0.12, -0.5, 0.25), (s * 0.12, -0.78, 0.06)], [0.045, 0.04, 0.034], BONE, 'root')
    m.ball('root', (s * 0.12, -0.5, 0.25), (0.05, 0.05, 0.05), BONE)
    m.box('root', (s * 0.12, -0.86, 0.035), (0.1, 0.26, 0.07), BONE2, bevel=0.3)

# explorer's belt and satchel
m.box('root', (0, -0.12, 0.125), (0.36, 0.26, 0.25), '#c07a3e', color2='#e8a75c', bevel=0.2)   # the ledge he sits on
m.box('root', (0, -0.1, 0.4), (0.34, 0.24, 0.03), BROWN, bevel=0.3)
m.box('root', (0.16, -0.14, 0.32), (0.12, 0.08, 0.1), BROWN, bevel=0.2)

# hat, tipped a little
TILT = rx(6) * rz(-10)
m.lathe('root', (0, -0.1, 1.09), [(0.2, 0.0), (0.215, 0.012), (0.2, 0.024), (0.12, 0.026)], BROWN, rot=TILT)
m.lathe('root', (0, -0.1, 1.09), [(0.12, 0.026), (0.125, 0.05), (0.115, 0.13), (0.1, 0.15), (0.0, 0.155)], BROWN, rot=TILT)
m.lathe('root', (0, -0.1, 1.09), [(0.126, 0.04), (0.128, 0.05), (0.128, 0.065), (0.126, 0.075)], BAND, rot=TILT)
m.done()
