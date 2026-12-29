"""Walls, picture writing, floor and limestone, painted from a height field: rounded blocks with dark joints, worn light edges, cracks and
chips. Everything repeats at the border. Run: python art/textures/stones.py"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter, distance_transform_edt

N = 1024
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../assets/textures')
Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
blur = lambda a, s: gaussian_filter(a, s, mode='wrap')


def noise(rng, size):
    """Soft noise of about this grain, -1 to 1, without a border."""
    a = blur(rng.standard_normal((N, N)).astype(np.float32), size)
    return a / (np.abs(a).max() + 1e-9)


def fbm(rng, size, n=4):
    return sum(noise(rng, size / 2 ** i) * .55 ** i for i in range(n)) / 1.6


def blocks(rng, rows, across, gap, warp):
    """For every point: how far inside its stone (pixels), and the number of the stone."""
    wx, wy = X + noise(rng, 22) * warp + noise(rng, 7) * warp * .35, Y + noise(rng, 22) * warp + noise(rng, 7) * warp * .35
    wx, wy = wx % N, wy % N
    high = N / rows
    row = np.minimum((wy / high).astype(int), rows - 1)
    inside, number = np.zeros((N, N), np.float32), np.zeros((N, N), int)
    k = 0
    for r in range(rows):
        w = rng.uniform(.75, 1.3, across); w = w / w.sum() * N
        edges = np.concatenate([[0], np.cumsum(w)]); shift = rng.uniform(0, N)
        x = (wx + shift) % N
        i = np.clip(np.searchsorted(edges, x, side='right') - 1, 0, across - 1)
        left, right = edges[i], edges[i + 1]
        dx = (right - left) / 2 - np.abs(x - (left + right) / 2) - gap
        dy = high / 2 - np.abs(wy - (r + .5) * high) - gap
        c = 26.
        # Rounded corners.
        d = np.where((dx < c) & (dy < c), c - np.hypot(c - dx, c - dy), np.minimum(dx, dy))
        m = row == r
        inside[m] = d[m]; number[m] = (k + i)[m]; k += across
    return inside, number, k


def cracks(rng, n, long):
    """Dark lines that wander, thinner to their end. Drawn nine times so that they go over the border."""
    im = Image.new('L', (N, N)); d = ImageDraw.Draw(im)
    for _ in range(n):
        p = rng.uniform(0, N, 2); a = rng.uniform(0, 6.28); steps = int(rng.integers(5, long))
        for s in range(steps):
            a += rng.normal(0, .55); q = p + np.array([np.cos(a), np.sin(a)]) * rng.uniform(8, 20)
            for ox in (-N, 0, N):
                for oy in (-N, 0, N): d.line([p[0] + ox, p[1] + oy, q[0] + ox, q[1] + oy], fill=255, width=max(1, int(4 * (1 - s / steps))))
            p = q
    return blur(np.asarray(im, np.float32) / 255, .8)


def save(name, colour, height, rough, metal=None, strength=1.0):
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength / 2; gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength / 2
    n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    # What lies deeper than its surroundings gets less light.
    ao = np.clip(1 + (height - blur(height, 14)) * .055, .25, 1)
    orm = np.dstack([ao, np.clip(rough, .05, 1), metal if metal is not None else np.zeros_like(rough)])
    put = lambda part, a, q: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, f'{name}_{part}.jpg'), quality=q, subsampling=0)
    put('color', colour, 90); put('normal', n * .5 + .5, 92); put('orm', orm, 88)


def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def mix(a, b, t): return a + (b - a) * np.clip(t, 0, 1)[..., None]


def masonry(rng, rows, across, tints, joint, gap=5, warp=9, round_=20, chips=.55, split=9, long=16):
    inside, number, k = blocks(rng, rows, across, gap, warp)
    bite = fbm(rng, 26)
    inside = inside - np.clip(bite - (1 - chips), 0, 1) * 60 * (inside < 34)
    t = np.clip(inside / round_, 0, 1)
    dome = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    lift = rng.uniform(-3, 3, k)[number]; tilt = rng.uniform(-1, 1, (k, 2)) * .012
    crack = cracks(rng, split, long) * (inside > 4)
    height = dome * 13 + (lift + tilt[number, 0] * (X - N / 2) * 0) * t + fbm(rng, 60) * 3.2 * t + fbm(rng, 9, 3) * .9 * t - crack * 7
    pits = np.clip(noise(rng, 5) - .45, 0, 1) * 9 * t; height -= pits
    # Paint: every stone its own tint, brushed light and dark, light where the edge is worn, dark in the joints.
    tint = np.stack([rgb(c) for c in tints])[rng.integers(0, len(tints), k)] * rng.uniform(.93, 1.06, (k, 1))
    c = tint[number]
    brush = blur(rng.standard_normal((N, N)).astype(np.float32), (5, 38)); brush /= np.abs(brush).max()
    c = c * (1 + fbm(rng, 48)[..., None] * .22 + brush[..., None] * .10)
    high = (np.arange(N)[:, None] % (N / rows)) / (N / rows)
    c = c * (1.06 - .16 * high)[..., None]
    edge = np.exp(-((inside - 8) / 6) ** 2) * np.clip(.65 + fbm(rng, 20), 0, 1)
    c = mix(c, np.minimum(c * 1.45 + .05, 1), edge * .75)
    c = mix(c, rgb(joint), 1 - np.clip((inside + 3) / 8, 0, 1))
    c = mix(c, c * .42, crack); c = mix(c, c * .6, pits / 5)
    rough = .84 + fbm(rng, 30) * .10 - edge * .12
    return c, height.astype(np.float32), rough.astype(np.float32), inside


WARM = ['c99a62', 'bf8c55', 'd3a76e', 'b88654', 'c6945c', 'ad7b4e']


def wall():
    rng = np.random.default_rng(3)
    c, h, r, _ = masonry(rng, 5, 3, WARM, '4a2c22')
    save('wall', c, h, r, strength=.85)


def glyphs():
    rng = np.random.default_rng(11)
    # Large smooth stones, carved over the joints.
    c, h, r, inside = masonry(rng, 3, 2, ['d2a870', 'c99d66', 'd8b07a', 'c49660'], '55352a', gap=3, warp=6, round_=11, chips=.35, split=7)
    font = os.path.join(HERE, '../fonts/NotoSansEgyptianHieroglyphs-Regular.ttf')
    signs = [0x13000, 0x13080, 0x13153, 0x13171, 0x1319D, 0x131CB, 0x13216, 0x13254, 0x132B9, 0x132F9, 0x1337F, 0x1339B, 0x133CF, 0x133E1, 0x1308B, 0x13079, 0x130C0, 0x13191, 0x13193, 0x131A3, 0x131ED, 0x1320E, 0x13283, 0x13391, 0x130ED, 0x13146, 0x1314C, 0x1315A, 0x13187, 0x133E4]
    K = 2
    line, lines = Image.new('L', (N * K, N * K)), Image.new('L', (N * K, N * K))
    d, dl = ImageDraw.Draw(line), ImageDraw.Draw(lines)
    paint = np.zeros((N, N), int)
    cols, step = 6, N / 6
    f = ImageFont.truetype(font, int(118 * K))
    for x in range(cols):
        dl.line([x * step * K, 0, x * step * K, N * K], fill=255, width=5 * K)
        y = rng.uniform(0, 40)
        if x == 2:  # the name of a king in its ring
            for oy in (-N, 0, N): d.rounded_rectangle([(x * step + 12) * K, (150 + oy) * K, ((x + 1) * step - 12) * K, (720 + oy) * K], 60 * K, outline=255, width=9 * K)
        while y < N - 100:
            box = f.getbbox(chr(signs[rng.integers(len(signs))]) if 0 else (s := chr(signs[int(rng.integers(len(signs)))])))
            w, hh = box[2] - box[0], box[3] - box[1]
            fit = min(1, (step - 40) * K / max(w, 1), 120 * K / max(hh, 1))
            g = f if fit == 1 else ImageFont.truetype(font, int(118 * K * fit)); box = g.getbbox(s); w, hh = box[2] - box[0], box[3] - box[1]
            if y + hh / K > N - 8: break
            d.text((((x + .5) * step) * K - w / 2 - box[0], (y + 8) * K - box[1]), s, fill=255, font=g, stroke_width=3 * K, stroke_fill=255)
            ya, yb = int(y), int(min(N, y + hh / K + 20)); paint[ya:yb, int(x * step):int((x + 1) * step)] = rng.integers(0, 5)
            y += hh / K + 26
    small = lambda im: np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255
    m, ml = small(line), small(lines)
    worn = np.clip(1.25 + fbm(rng, 50) * 1.5, 0, 1)
    colours = np.stack([rgb(q) for q in ['27607f', '9c3a28', '2f7f74', 'c98a24', '3a3f7d']])[paint]
    soft = blur(m, 1.6)
    h = h - soft * 6.5 - blur(ml, 1.2) * 3
    c = mix(c, colours * (1 + fbm(rng, 18)[..., None] * .25), m * worn * .86)
    # Dark under the upper edge, light on the lower one: carved also without a lamp.
    rim = np.roll(soft, 3, 0) - np.roll(soft, -3, 0)
    c = c * (1 + np.clip(rim, -1, 1) * .30)[..., None]
    c = mix(c, c * .55, ml * .8)
    save('glyphs', c, h, r, strength=.85)


def floor():
    rng = np.random.default_rng(21)
    c, h, r, inside = masonry(rng, 4, 4, ['a98058', 'b58a5e', '9c744f', 'ba9167', '94694a'], '35211d', gap=4, warp=7, round_=13, chips=.5, split=12, long=22)
    # Sand has drifted into the joints and lies in thin veils.
    veil = np.clip(fbm(rng, 90) * 2.2 - .35, 0, 1) * np.clip(1.15 - inside / 90, .25, 1)
    c = mix(c, rgb('d9b27c') * (1 + noise(rng, 2)[..., None] * .10), veil * .85)
    h = h * (1 - veil * .6) + veil * 5
    save('floor', c, h, r - .10 * np.clip(inside / 40, 0, 1) + veil * .12, strength=.75)


def limestone():
    rng = np.random.default_rng(33)
    c, h, r, _ = masonry(rng, 2, 2, ['e9ddc4', 'e2d3b6', 'efe4cd', 'dccbac'], '8d745c', gap=2, warp=5, round_=9, chips=.45, split=10, long=20)
    save('limestone', c, h, r, strength=.8)


def rock():
    """For the models of stone: only the grain, without joints. Bright, since it is multiplied with their own colours."""
    rng = np.random.default_rng(44)
    crack = cracks(rng, 10, 18); pits = np.clip(noise(rng, 6) - .42, 0, 1)
    brush = blur(rng.standard_normal((N, N)).astype(np.float32), (6, 46)); brush /= np.abs(brush).max()
    h = fbm(rng, 70) * 9 + fbm(rng, 14, 3) * 2.4 + brush * 2.5 - crack * 6 - pits * 12
    v = .90 + fbm(rng, 60) * .16 + brush * .11 + fbm(rng, 12, 3) * .05 - crack * .42 - pits * .5
    warm = fbm(rng, 120)
    c = np.dstack([v * (1 + warm * .03), v, v * (1 - warm * .06)])
    save('rock', c, h, .82 + fbm(rng, 30) * .12, strength=.75)


def over(size, draw, k=3):
    """Something drawn smooth on a picture that repeats at its border."""
    im = Image.new('L', (N * k, size * k)); d = ImageDraw.Draw(im); draw(d, k)
    return np.asarray(im.resize((N, size), Image.LANCZOS), np.float32) / 255


def ceiling():
    """Night-blue plaster with the thin stars of the old tombs; where it has fallen off one sees the slabs."""
    rng = np.random.default_rng(52)
    c, h, r, inside = masonry(rng, 2, 1, ['a98a66', 'b5946c'], '35231f', gap=5, warp=7, round_=14, chips=.4, split=16, long=26)
    off = np.clip((fbm(rng, 70) + fbm(rng, 14) * .35 - .27) * 9, 0, 1)
    blue = rgb('1f3f86') * (1 + fbm(rng, 60)[..., None] * .35 + fbm(rng, 10)[..., None] * .10)
    stars = []
    for j in range(8):
        for i in range(8): stars.append(((i + .5 * (j % 2) + .25) * 128 + rng.uniform(-7, 7), (j + .5) * 128 + rng.uniform(-7, 7), rng.uniform(0, 1.2), rng.uniform(25, 33)))
    def draw(d, k):
        for x, y, a, s in stars:
            for ox in (-N, 0, N):
                for arm in range(5):
                    t = a + arm * 1.2566; ux, uy = np.cos(t), np.sin(t)
                    d.polygon([((x + ox - uy * 4) * k, (y + ux * 4) * k), ((x + ox + ux * s - uy * 1.5) * k, (y + uy * s + ux * 1.5) * k), ((x + ox + ux * s + uy * 1.5) * k, (y + uy * s - ux * 1.5) * k), ((x + ox + uy * 4) * k, (y - ux * 4) * k)], fill=255)
    m = over(N, draw)
    plaster = mix(blue, rgb('e7b84e') * (1 + fbm(rng, 16)[..., None] * .2), m)
    rim = np.clip(blur(off, 5) * 4 * (1 - off), 0, 1)
    plaster = plaster * (1 + rim * .35)[..., None]
    joint = np.clip((inside + 2) / 6, 0, 1)
    c = mix(plaster * (.45 + .55 * joint)[..., None], c, off)
    h = h * (.35 + .65 * off) + (1 - blur(off, 1.2)) * 7
    save('ceiling', c, h, r, strength=.8)


def trim():
    """The frieze: lotus flowers and buds between bands of colour. A quarter as high as it is long."""
    rng = np.random.default_rng(61); H = 256
    y = np.arange(H, dtype=np.float32)[:, None] * np.ones((1, N), np.float32)
    grain = lambda s: fbm(rng, s)[:H]
    c = np.ones((H, N, 1), np.float32) * rgb('d9b27a'); h = np.zeros((H, N), np.float32)
    def band(a, b, colour, up):
        nonlocal c, h
        m = ((y >= a) & (y < b)).astype(np.float32); c = mix(c, np.ones_like(c) * rgb(colour), m); h = h + m * up
    band(0, 16, 'c9973f', 9); band(16, 22, '3b211d', -3); band(22, 46, '27607f', 3); band(46, 52, '3b211d', -3)
    band(204, 210, '3b211d', -3); band(210, 234, '9c3a28', 3); band(234, 240, '3b211d', -3); band(240, 256, 'c9973f', 9)
    # Little blocks in the coloured bands.
    for a, b, one, two in ((22, 46, '2f8f80', 'e6d3a4'), (210, 234, 'e6d3a4', '27607f')):
        i = (X[:H] // 32).astype(int) % 4
        for k, col in ((1, one), (3, two)):
            m = ((y >= a) & (y < b) & (i == k)).astype(np.float32); c = mix(c, np.ones_like(c) * rgb(col), m)
        j = ((X[:H] % 32 < 3) & (y >= a) & (y < b)).astype(np.float32); c = mix(c, np.ones_like(c) * rgb('3b211d'), j); h = h - j * 3
    def petals(x0, foot, spread, long, wide, n):
        def draw(d, k):
            for ox in (-N, 0, N):
                for x in range(x0, N, 128):
                    for p in range(n):
                        a = (p - (n - 1) / 2) * spread; ux, uy = np.sin(a), -np.cos(a); q = []
                        for t in np.linspace(0, 1, 12): w = wide * np.sin(np.pi * t ** .8) ; q.append((t * long, w))
                        pts = [(x + ox + ux * l - uy * w, foot + uy * l + ux * w) for l, w in q] + [(x + ox + ux * l + uy * w, foot + uy * l - ux * w) for l, w in q[::-1]]
                        d.polygon([(u * k, v * k) for u, v in pts], fill=255)
        return over(H, draw)
    def arcs(d, k):
        for x in range(-128, N + 128, 128): d.arc([(x + 0) * k, 150 * k, (x + 128) * k, 236 * k], 200, 340, fill=255, width=6 * k)
    m = over(H, arcs) * (y < 204); c = mix(c, np.ones_like(c) * rgb('2f7f5c'), m); h += m * 3
    for args, col, up in (((64, 192, .44, 108, 15, 5), '2f7f5c', 4), ((64, 192, .38, 122, 11, 5), 'b8452f', 4), ((64, 192, .33, 104, 8, 3), 'f0dcae', 3), ((0, 190, .3, 72, 10, 3), '27607f', 4), ((0, 190, .1, 80, 7, 1), 'f0dcae', 3)):
        m = petals(*args); line = np.clip(blur(m, 1.6) * 3 * (1 - m), 0, 1)
        c = mix(c, np.ones_like(c) * rgb('3b211d'), line * .8); c = mix(c, np.ones_like(c) * rgb(col), m); h += blur(m, 1.2) * up
    worn = np.clip(grain(46) * 4 - 1.0, 0, 1)
    c = c * (1 + grain(50)[..., None] * .22 + grain(9)[..., None] * .07)
    c = mix(c, rgb('c99a66') * (1 + grain(20)[..., None] * .2), worn * .8)
    ck = cracks(rng, 9, 14)[:H]; c = mix(c, c * .45, ck); h = h - ck * 5 + grain(30) * 2
    save('trim', c, h.astype(np.float32), (.80 + grain(24) * .12).astype(np.float32), strength=.8)


if __name__ == '__main__':
    import sys
    for f in (wall, glyphs, floor, limestone, rock, ceiling, trim):
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: f(); print(f.__name__)
