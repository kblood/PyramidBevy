"""Icons of the HUD: 8 x 2 pictures of 128 px, drawn four times as large and made smaller. Run: python art/textures/icons.py"""
import math, os
from PIL import Image, ImageDraw, ImageFilter
S, K = 128, 4
N = S * K
INK = (43, 22, 32, 255)
sheet = Image.new('RGBA', (S * 8, S * 2))


def put(i, draw):
    """draw(d) paints flat shapes; all of it gets a dark outline and a light from above."""
    im = Image.new('RGBA', (N, N)); draw(ImageDraw.Draw(im))
    a = im.getchannel('A')
    line = a.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(3))
    out = Image.new('RGBA', (N, N), INK[:3] + (0,)); out.putalpha(line)
    shine = Image.new('L', (N, N)); ImageDraw.Draw(shine).ellipse([N * .1, -N * .35, N * .9, N * .5], fill=46)
    shine = Image.composite(shine, Image.new('L', (N, N)), a)
    white = Image.new('RGBA', (N, N), (255, 255, 255, 0)); white.putalpha(shine)
    out = Image.alpha_composite(Image.alpha_composite(out, im), white)
    sheet.paste(out.resize((S, S), Image.LANCZOS), (i % 8 * S, i // 8 * S))


def P(*xy): return [(x * N, y * N) for x, y in xy]
def ring(d, x, y, r, c): d.ellipse([(x - r) * N, (y - r) * N, (x + r) * N, (y + r) * N], fill=c)
def curve(f, n=60): return P(*[f(i / n) for i in range(n + 1)])
def heart(c):
    def f(t):
        a = t * 2 * math.pi
        return .5 + .025 * 16 * math.sin(a) ** 3, .47 - .025 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
    return lambda d: d.polygon(curve(f), fill=c)
def seal(gold, stone):
    def go(d):
        ring(d, .5, .5, .38, gold); ring(d, .5, .5, .29, stone); ring(d, .5, .5, .13, gold)
        for s in (-1, 1): d.polygon(P((.5 + s * .1, .44), (.5 + s * .3, .38), (.5 + s * .27, .52), (.5 + s * .1, .57)), fill=gold)
    return go
def beetle(shell, wing, leg):
    def go(d):
        for s in (-1, 1):
            for y0, y1 in ((.42, .28), (.55, .56), (.66, .84)): d.line(P((.5, y0), (.5 + s * .3, (y0 + y1) / 2), (.5 + s * .37, y1)), fill=leg, width=int(N * .05), joint='curve')
        ring(d, .5, .22, .11, leg); d.ellipse([.26 * N, .27 * N, .74 * N, .88 * N], fill=shell); d.chord([.26 * N, .27 * N, .74 * N, .88 * N], 205, 335, fill=wing)
        d.line(P((.5, .45), (.5, .87)), fill=leg, width=int(N * .022))
    return go
def flame(d):
    d.polygon(curve(lambda t: (.5 + .27 * math.sin(t * 2 * math.pi) * (1 - (1 - math.cos(t * 2 * math.pi)) / 2 * .0) * (math.sin(t * math.pi) ** 1.5), .1 + .4 * (1 - math.cos(t * 2 * math.pi)))), fill=(240, 96, 28, 255))
    d.polygon(curve(lambda t: (.5 + .16 * math.sin(t * 2 * math.pi) * (math.sin(t * math.pi) ** 1.5), .42 + .22 * (1 - math.cos(t * 2 * math.pi)))), fill=(255, 214, 92, 255))
def clock(d):
    ring(d, .5, .52, .36, (240, 190, 75, 255)); ring(d, .5, .52, .28, (250, 238, 210, 255))
    d.line(P((.5, .52), (.5, .32)), fill=INK, width=int(N * .05)); d.line(P((.5, .52), (.64, .6)), fill=INK, width=int(N * .05))
def arrow(d): d.polygon(P((.5, .08), (.82, .86), (.5, .68), (.18, .86)), fill=(226, 74, 44, 255))
GOLD, WHITE = (244, 186, 66, 255), (252, 244, 228, 255)
def ankh(d):
    d.rounded_rectangle([.06 * N, .06 * N, .94 * N, .94 * N], .12 * N, fill=(178, 50, 40, 255))
    d.ellipse([.35 * N, .14 * N, .65 * N, .52 * N], outline=GOLD, width=int(N * .085)); d.rectangle([.455 * N, .48 * N, .545 * N, .86 * N], fill=GOLD); d.rectangle([.25 * N, .50 * N, .75 * N, .59 * N], fill=GOLD)
def eye(d):
    ring(d, .5, .5, .45, (38, 74, 168, 255))
    d.polygon(P((.12, .48), (.32, .33), (.52, .3), (.72, .36), (.88, .48), (.7, .58), (.5, .62), (.3, .58)), fill=WHITE); ring(d, .5, .46, .125, INK)
    d.line(P((.14, .3), (.4, .2), (.82, .3)), fill=WHITE, width=int(N * .055), joint='curve'); d.line(P((.48, .62), (.46, .84)), fill=WHITE, width=int(N * .055)); d.line(P((.6, .6), (.7, .76), (.82, .74)), fill=WHITE, width=int(N * .05), joint='curve')
def lotus(d):
    d.polygon(curve(lambda t: (.5 + .47 * math.cos((t + .0625) * 2 * math.pi), .5 + .47 * math.sin((t + .0625) * 2 * math.pi)), 8), fill=(44, 128, 78, 255))
    for a, c in ((-.95, (240, 130, 168, 255)), (.95, (240, 130, 168, 255)), (-.5, (250, 176, 200, 255)), (.5, (250, 176, 200, 255)), (0, WHITE)):
        dx, dy = math.sin(a), -math.cos(a); b = (.5, .74); t = (.5 + dx * .52, .74 + dy * .52); m = ((b[0] + t[0]) / 2, (b[1] + t[1]) / 2)
        d.polygon(P(b, (m[0] - dy * .11, m[1] + dx * .11), t, (m[0] + dy * .11, m[1] - dx * .11)), fill=c)
def sun(d):
    d.polygon(P(*[(.5 + (.47 if i % 2 else .33) * math.cos(i * math.pi / 12), .5 + (.47 if i % 2 else .33) * math.sin(i * math.pi / 12)) for i in range(24)]), fill=(250, 226, 160, 255)); ring(d, .5, .5, .26, (240, 120, 30, 255)); ring(d, .5, .5, .15, (255, 190, 60, 255))
def scarab(d):
    d.ellipse([.1 * N, .03 * N, .9 * N, .97 * N], fill=(74, 40, 120, 255))
    im = Image.new('RGBA', (N, N)); beetle((56, 196, 184, 255), (120, 230, 214, 255), (18, 88, 92, 255))(ImageDraw.Draw(im)); im = im.resize((int(N * .74),) * 2)
    d._image.paste(im, (int(N * .13), int(N * .13)), im)
def feather(d):
    d.polygon(P((.5, .02), (.98, .5), (.5, .98), (.02, .5)), fill=(70, 158, 190, 255))
    d.polygon(curve(lambda t: (.5 + .15 * math.sin(t * 2 * math.pi), .18 + .27 * (1 - math.cos(t * 2 * math.pi)))), fill=WHITE); d.line(P((.5, .24), (.5, .84)), fill=(70, 158, 190, 255), width=int(N * .03))
def sunstone(d):
    for i in range(12): a = i * math.pi / 6; d.line(P((.5, .5), (.5 + .46 * math.cos(a), .5 + .46 * math.sin(a))), fill=GOLD, width=int(N * .06))
    ring(d, .5, .5, .3, (255, 160, 40, 255)); ring(d, .5, .5, .2, (255, 240, 190, 255))
grey = (110, 88, 92, 150)
for i, f in enumerate([heart((214, 40, 52, 255)), heart(grey), seal(GOLD, (42, 160, 160, 255)), seal(grey, (80, 66, 74, 150)), beetle(GOLD, (255, 220, 120, 255), (150, 92, 24, 255)), flame, clock, arrow,
                       ankh, eye, lotus, sun, scarab, feather, sunstone]): put(i, f)
sheet.save(os.path.join(os.path.dirname(__file__), '../../assets/textures/icons.png'), optimize=True)
