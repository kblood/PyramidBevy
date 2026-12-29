"""Procedural textures for The Hollow Pyramid 3D.

Run:  python art/textures/make.py      (numpy, scipy, Pillow; well under a minute)

Writes assets/textures/<set>_color.jpg, <set>_normal.jpg, <set>_orm.jpg for
wall, glyphs, floor, ceiling, trim, sand and limestone, and the particle PNGs.

Height field first; normal, occlusion, roughness and colour follow from it.
Every operation is periodic (FFT noise, wrapped distances, np.roll, wrapped
blurs), so the square sets tile seamlessly. seam_report() checks that numerically.
"""
import math
import os
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import scipy.fft as sfft
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "assets", "textures")
FONT = os.path.join(HERE, "..", "fonts", "NotoSansEgyptianHieroglyphs-Regular.ttf")

N = 1024              # square set size in pixels
TILE_M = 3.2          # metres covered by one wall-scale set
PX = TILE_M / N       # metres per pixel for height gradients
RNG = np.random.default_rng(1229)

SANDSTONE = ((125, 74, 53), (192, 122, 62), (232, 167, 92))   # dark, middle, lit (DESIGN.md)
SAND_JOINT = (206, 166, 116)
GOLD = (242, 182, 50)
PAINT = {
    "turquoise": (47, 143, 138),
    "lapis": (43, 79, 168),
    "carnelian": (200, 69, 44),
    "ochre": (214, 160, 60),
}


# ---------------------------------------------------------------- basics

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


_AMP = {}


def noise(sx, sy=None, shape=(N, N)):
    """Seamless band-limited noise, zero mean, unit std. sx, sy = feature size in px."""
    h, w = shape
    sy = sx if sy is None else sy
    key = (sx, sy, h, w)
    if key not in _AMP:
        fx = sfft.fftfreq(w)[None, :]
        fy = sfft.fftfreq(h)[:, None]
        _AMP[key] = np.exp(-0.5 * ((fx * sx) ** 2 + (fy * sy) ** 2)).astype(np.float32)
    white = RNG.standard_normal((h, w), dtype=np.float32)
    n = sfft.ifft2(sfft.fft2(white) * _AMP[key]).real.astype(np.float32)
    n -= n.mean()
    return n / (n.std() + np.float32(1e-12))


def fbm(s, octaves=4, shape=(N, N)):
    out = np.zeros(shape)
    a = 1.0
    for i in range(octaves):
        out += a * noise(s / 2 ** i, shape=shape)
        a *= 0.5
    return out / (out.std() + 1e-12)


def ramp(t, pal):
    """Tone 0..1 -> colour through dark, middle, lit of a palette. Returns (..., 3)."""
    dark, mid, lit = (np.array(c, float) for c in pal)
    a = np.clip(t * 2.0, 0, 1)[..., None]
    b = np.clip(t * 2.0 - 1.0, 0, 1)[..., None]
    return dark * (1 - a) + mid * a * (1 - b) + lit * b


def normal_map(h, px, strength=1.0):
    """OpenGL convention: red = +x (right), green = +y (up = towards smaller rows)."""
    hs = ndi.gaussian_filter(h, 0.8, mode="grid-wrap")
    gx = (np.roll(hs, -1, 1) - np.roll(hs, 1, 1)) / (2 * px)
    gy = (np.roll(hs, -1, 0) - np.roll(hs, 1, 0)) / (2 * px)
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / ln, ny / ln, nz / ln], -1)
    return np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)


def ao_map(h, jm):
    """Cavity occlusion from the height field, plus darker joints."""
    blur = ndi.gaussian_filter(h, 9, mode="grid-wrap")
    cav = np.clip(blur - h, 0, None)
    ao = 1.0 - 0.65 * np.clip(cav / 0.007, 0, 1)
    return np.clip(ao * (1.0 - 0.25 * jm), 0, 1)


def seam_report(name, arr, both=True):
    a = arr.astype(float)
    if a.ndim == 2:
        a = a[..., None]
    sx = np.abs(a[:, 0] - a[:, -1]).mean()
    ix = np.abs(np.diff(a, axis=1)).mean()
    msg = f"  seam {name:9s} x: {sx / (ix + 1e-9):.2f}"
    if both:
        sy = np.abs(a[0] - a[-1]).mean()
        iy = np.abs(np.diff(a, axis=0)).mean()
        msg += f"  y: {sy / (iy + 1e-9):.2f}"
    print(msg, "(1.0 = seam as smooth as the inside)")


def save_set(name, col, h, rough, metal, ao, px=PX, strength=0.9, both=True):
    seam_report(name, col, both)
    seam_report(name + " nrm", h * 1000.0, both)
    col8 = np.clip(col + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(col8).save(os.path.join(OUT, f"{name}_color.jpg"), quality=90, optimize=True)
    Image.fromarray(normal_map(h, px, strength)).save(
        os.path.join(OUT, f"{name}_normal.jpg"), quality=95, subsampling=0, optimize=True)
    orm = np.stack([ao, np.clip(rough, 0, 1), np.clip(metal, 0, 1)], -1)
    orm8 = np.clip(orm * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(orm8).save(os.path.join(OUT, f"{name}_orm.jpg"), quality=88, subsampling=2, optimize=True)


def dents(h, count, rmin, rmax, depth, shape=(N, N)):
    """Round chips: dished holes at random places, wrapped at the edges."""
    H, W = shape
    for _ in range(count):
        cx, cy = RNG.uniform(0, W), RNG.uniform(0, H)
        r = RNG.uniform(rmin, rmax)
        ys = np.arange(int(cy - r), int(cy + r) + 1)
        xs = np.arange(int(cx - r), int(cx + r) + 1)
        yy, xx = np.meshgrid(ys, xs, indexing="ij")
        q = ((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)
        prof = depth * np.sqrt(np.clip(1 - q, 0, 1))
        h[np.ix_(ys % H, xs % W)] -= prof


def slab_maps(nx):
    """Square grid of nx x nx slabs. Returns joint distance d, slab id, slab-local u, v."""
    cw = N / nx
    t = np.arange(N, dtype=float)
    i = np.floor(t / cw)
    f = t - i * cw
    e = np.minimum(f, cw - f)
    d = np.minimum(e[None, :], e[:, None])
    slab = i[:, None] * nx + i[None, :]
    u = (f / cw)[None, :]
    v = (f / cw)[:, None]
    return d, slab.astype(np.int64), u, v


# ---------------------------------------------------------------- courses of blocks

def course_maps(rows, min_len, max_len):
    """Rows of sandstone blocks of uneven length, periodic in x. Returns block id, joint distance, dx, dy."""
    rowh = N / rows
    idx_all = np.zeros((rows, N), dtype=np.int64)
    dx_all = np.zeros((rows, N))
    xs = np.arange(N, dtype=float)
    for r in range(rows):
        cs = []
        x = RNG.uniform(0, max_len)
        while x < N:
            cs.append(x)
            x += RNG.uniform(min_len, max_len)
        cs = np.array(cs)
        if len(cs) > 2 and (cs[0] + N - cs[-1]) < min_len:
            cs = cs[:-1]
        ext = np.concatenate([[cs[-1] - N], cs, [cs[0] + N]])
        j = np.searchsorted(ext, xs, side="right") - 1
        left = ext[j]
        right = ext[j + 1]
        idx_all[r] = ((j - 1) % len(cs)) + r * 32
        dx_all[r] = np.minimum(xs - left, right - xs)
    ys = np.arange(N, dtype=float)
    r_of_y = np.minimum((ys / rowh).astype(np.int64), rows - 1)
    y_in = ys - r_of_y * rowh
    dy = np.minimum(y_in, rowh - y_in)
    block = idx_all[r_of_y]
    dx = dx_all[r_of_y]
    d = np.minimum(dx, dy[:, None])
    return block, d, dx, dy[:, None]


def stone_courses(rows, min_len, max_len, jw, rnd, jd):
    block, d, _dx, _dy = course_maps(rows, min_len, max_len)
    nid = rows * 32
    tone = RNG.uniform(0.25, 0.75, nid)[block]
    face = RNG.normal(0, 1, nid)[block]
    gate = RNG.uniform(0, 1, nid)[block]
    j = smooth(d, jw, rnd)                      # 0 in the joint, 1 on the faces
    return {"block": block, "d": d, "tone": tone, "face": face, "gate": gate,
            "j": j, "trench": -jd * (1.0 - j)}


def wall_surface(c, lift, chisel, grain, pits, chips, cracks):
    j = c["j"]
    h = c["trench"].copy()
    h += lift * c["face"] * j                   # faces sit at slightly different heights
    h += chisel * noise(70, 2.5) * j            # chisel streaks, long along the course
    h += grain * noise(3.0) * j                 # sandstone grain
    h += pits * noise(14) * j                   # weathering pits
    h += 0.004 * noise(220)                     # slow undulation of the whole face
    dents(h, chips, 5, 16, 0.0035)
    if cracks:
        line = np.exp(-(noise(80) / 0.035) ** 2)
        h -= 0.0035 * line * (c["gate"] < 0.45) * j
    return h


def wall_color(c, pal, mott=0.06, stain=0.10):
    col = ramp(c["tone"], pal)
    col *= (1 + mott * noise(24))[..., None]
    col *= (1 + 0.04 * noise(3))[..., None]
    st = smooth(noise(90) + 0.6 * noise(30), 0.6, 1.6)
    col *= (1 - stain * st)[..., None]
    jm = (1 - c["j"])[..., None]
    sand = np.array(SAND_JOINT, float) * (1 + 0.08 * noise(6))[..., None]
    col = col * (1 - jm) + sand * jm
    col *= (1 - 0.16 * (1 - c["j"]) * smooth(noise(12), -0.6, 1.0))[..., None]   # faint cavity dirt
    return col


def stone_rough(c, base=0.8, var=0.07):
    r = base + var * noise(30) + 0.03 * noise(5)
    jm = 1 - c["j"]
    r = r * (1 - jm) + 0.95 * jm
    return np.clip(r, 0.5, 0.97)


# ---------------------------------------------------------------- sets

def make_wall():
    c = stone_courses(5, 190, 400, jw=3, rnd=14, jd=0.02)
    h = wall_surface(c, lift=0.006, chisel=0.0016, grain=0.0007, pits=0.0022, chips=60, cracks=True)
    col = wall_color(c, SANDSTONE)
    rough = stone_rough(c)
    ao = ao_map(h, 1 - c["j"])
    return col, h, rough, np.zeros_like(h), ao


def glyph_image(font, cp):
    """Grey picture of one hieroglyph, cropped, and a key for its shape."""
    im = Image.new("L", (160, 160), 0)
    ImageDraw.Draw(im).text((20, 20), chr(cp), font=font, fill=255)
    bb = im.getbbox()
    if bb is None:
        return None, None
    g = im.crop(bb)
    return g, hash(g.tobytes())


def pick_glyphs(font, count):
    """Random real hieroglyphs. The font's missing-glyph box (code point 0x10FFFF) is skipped."""
    _g, notdef = glyph_image(font, 0x10FFFF)
    out = []
    while len(out) < count:
        cp = int(RNG.integers(0x13000, 0x13430))
        g, key = glyph_image(font, cp)
        if g is None or key == notdef:
            continue
        out.append(g)
    return out


def fit_glyph(g, w, h):
    sc = min(w / g.width, h / g.height)
    nw = max(1, int(round(g.width * sc)))
    nh = max(1, int(round(g.height * sc)))
    return np.asarray(g.resize((nw, nh), Image.Resampling.LANCZOS), float) / 255.0


def place_glyph(ink, pcol, pmask, g, box, colour):
    x0, y0, x1, y1 = box
    a = fit_glyph(g, x1 - x0, y1 - y0)
    nh, nw = a.shape
    px = x0 + (x1 - x0 - nw) // 2
    py = y0 + (y1 - y0 - nh) // 2
    reg = (slice(py, py + nh), slice(px, px + nw))
    ink[reg] = np.maximum(ink[reg], a)
    m = a > 0.3
    if colour is not None:
        sub = pcol[reg]
        sub[m] = colour
    pm = pmask[reg]
    pm[m] = 1.0


CART = (420, 150, 604, 560)        # x0, y0, x1, y1 of the gold cartouche


def make_glyphs():
    c = stone_courses(5, 180, 360, jw=3, rnd=12, jd=0.012)
    h = wall_surface(c, lift=0.002, chisel=0.0005, grain=0.0003, pits=0.0008, chips=8, cracks=False)
    col = wall_color(c, SANDSTONE, mott=0.035, stain=0.06)
    rough = stone_rough(c, base=0.82, var=0.04)
    metal = np.zeros_like(h)

    font = ImageFont.truetype(FONT, 120)
    pool = pick_glyphs(font, 150)
    colw = N / 10.0
    slot = N / 12.0
    ink = np.zeros((N, N))
    pcol = np.zeros((N, N, 3))
    pmask = np.zeros((N, N))
    gink = np.zeros((N, N))
    gcol = np.zeros((N, N, 3))
    gmask = np.zeros((N, N))
    names = list(PAINT.values())
    cx0, cy0, cx1, cy1 = CART
    for cc in range(10):
        colour = names[RNG.integers(len(names))]
        for k in range(12):
            x0 = int(cc * colw + 6)
            x1 = int((cc + 1) * colw - 6)
            y0 = int(k * slot + 5)
            y1 = int((k + 1) * slot - 5)
            if cx0 - 20 < x1 and x0 < cx1 + 20 and cy0 - 20 < y1 and y0 < cy1 + 20:
                continue                                       # the cartouche has its own column
            if RNG.uniform() < 0.06:
                continue                                       # an empty slot: the paint is gone
            g = pool[RNG.integers(len(pool))]
            place_glyph(ink, pcol, pmask, g, (x0, y0, x1, y1), colour)
    # four gold glyphs inside the cartouche
    for k in range(4):
        box = (436, 186 + k * 88, 588, 186 + k * 88 + 78)
        g = pool[RNG.integers(len(pool))]
        place_glyph(gink, gcol, gmask, g, box, None)

    # column lines, incised and painted ochre
    lines = np.zeros((N, N))
    for cc in range(1, 10):
        xc = int(round(cc * colw))
        lines[:, xc - 2:xc + 2] = 1.0
    lines[cy0:cy1, cx0:cx1] = 0.0
    pcol[lines > 0.5] = PAINT["ochre"]
    pmask[lines > 0.5] = 1.0

    # cartouche frame in gold
    fr = Image.new("L", (N, N), 0)
    ImageDraw.Draw(fr).rounded_rectangle((cx0, cy0, cx1, cy1), radius=60, outline=255, width=9)
    ring = ndi.gaussian_filter(np.asarray(fr, float) / 255.0, 0.7, mode="grid-wrap")

    carve = smooth(ndi.gaussian_filter(ink, 1.0, mode="grid-wrap"), 0.2, 0.7)
    gcarve = smooth(ndi.gaussian_filter(gink, 1.0, mode="grid-wrap"), 0.2, 0.7)
    h -= 0.0095 * carve + 0.006 * gcarve + 0.003 * ring + 0.003 * lines

    # paint: worn, with gaps (1 = paint stays)
    wear = smooth(0.9 * noise(4) + 0.6 * noise(40), -1.0, 0.1)
    pm_aa = ndi.gaussian_filter(pmask, 0.7, mode="grid-wrap")
    norm = np.maximum(ndi.gaussian_filter(pmask, 0.7, mode="grid-wrap"), 1e-3)
    pc_aa = ndi.gaussian_filter(pcol, (0.7, 0.7, 0), mode="grid-wrap") / norm[..., None]
    pa = np.clip(pm_aa * wear, 0, 1)
    col = col * (1 - pa[..., None]) + pc_aa * pa[..., None]
    rough = rough * (1 - pa) + 0.5 * pa

    gm = np.maximum(ndi.gaussian_filter(gmask + gink, 0.7, mode="grid-wrap"), ring)
    ga = np.clip(gm * (0.9 + 0.1 * noise(6)), 0, 1)
    col = col * (1 - ga[..., None]) + np.array(GOLD, float) * ga[..., None]
    rough = rough * (1 - ga) + 0.2 * ga
    metal = np.maximum(metal, ga)
    ao = ao_map(h, 1 - c["j"])
    return col, h, rough, metal, ao


def make_floor():
    d, slab, u, v = slab_maps(2)
    rc = np.hypot(u - 0.5, v - 0.5)
    j = smooth(d, 5, 26)                                     # 0 in the joints
    tone = RNG.uniform(0.2, 0.8, 4)[slab]
    polish = np.clip(np.exp(-(rc / 0.27) ** 2) * (0.7 + 0.5 * smooth(noise(90), -0.8, 0.8)), 0, 1)
    corner = (1 - smooth(np.minimum(d, 40), 6, 40))
    sandamt = np.clip(0.35 + 0.5 * noise(70) + 0.7 * corner, 0, 1)
    sandm = (1 - j) * sandamt

    h = -0.024 * (1 - j)                                     # joints 2.4 cm deep
    h += 0.004 * (1 - np.clip(rc * 1.6, 0, 1) ** 2) * j       # slabs slightly domed
    h -= 0.0025 * polish * j                                 # the middle is worn down
    h += 0.008 * sandm                                       # sand drifts into the joints
    h += 0.0009 * noise(5) * j + 0.0025 * noise(120) * j
    dents(h, 40, 6, 20, 0.004)

    col = ramp(tone, SANDSTONE)
    lit = np.array(SANDSTONE[2], float)
    col = col + (lit - col) * (0.5 * polish)[..., None]     # polished middle catches light
    col *= (1 - 0.14 * smooth(noise(60) + 0.4 * noise(20), 0.5, 1.5))[..., None]
    col *= (1 + 0.04 * noise(4))[..., None]
    sandc = np.array((222, 184, 128), float) * (1 + 0.05 * noise(4))[..., None]
    col = col * (1 - sandm[..., None]) + sandc * sandm[..., None]
    col *= (1 - 0.12 * (1 - j))[..., None]

    rough = 0.92 - 0.57 * polish + 0.05 * noise(20)
    rough = rough * (1 - sandm) + 0.95 * sandm
    rough = np.clip(rough, 0.35, 0.95)
    ao = ao_map(h, 1 - j)
    return col, h, rough, np.zeros_like(h), ao


def star_polygon(cx, cy, R=22.0, r=9.0):
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rad = R if k % 2 == 0 else r
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts


def make_ceiling():
    d, slab, u, v = slab_maps(2)
    face = smooth(d, 38, 50)                                 # 1 on the slab faces, 0 on beams
    beam = 1 - face
    h = 0.05 * beam + 0.003 * noise(30) * face
    dents(h, 30, 4, 14, 0.004)

    # stars on the lapis paint, in a 8 x 8 grid that keeps clear of the beams
    S = 2
    star_im = Image.new("L", (N * S, N * S), 0)
    sd = ImageDraw.Draw(star_im)
    for i in range(8):
        for k in range(8):
            cx, cy = 64 + 128 * i, 64 + 128 * k
            sd.polygon([(x * S, y * S) for x, y in star_polygon(cx, cy)], fill=255)
    stars = ndi.gaussian_filter(np.asarray(star_im.resize((N, N), Image.Resampling.BOX), float) / 255.0, 0.5,
                                mode="grid-wrap")

    wear = noise(50) + 0.5 * noise(12)
    fade = smooth(wear, -0.2, 1.4) * 0.55
    lapis = np.array(PAINT["lapis"], float)
    fadec = np.array((118, 138, 186), float)
    paint = lapis * (1 - fade[..., None]) + fadec * fade[..., None]
    beamc = ramp(0.22 + 0.2 * smooth(noise(30), -1, 1), SANDSTONE) * 0.55

    col = beamc * beam[..., None] + paint * face[..., None]
    star_on = stars * face * np.clip(0.75 + 0.25 * noise(4), 0, 1)
    col = col * (1 - star_on[..., None]) + np.array((232, 186, 74), float) * star_on[..., None]

    soot = smooth(0.4 * noise(140) + 0.5 * beam + 0.25, 0.25, 1.0)
    col *= (1 - 0.5 * soot)[..., None]
    col *= (1 + 0.05 * noise(4))[..., None]

    rough = 0.9 * beam + 0.72 * face
    rough = rough * (1 - star_on) + 0.55 * star_on + 0.04 * noise(12)
    rough = np.clip(rough, 0.4, 0.97)
    ao = ao_map(h, np.zeros_like(h))
    return col, h, rough, np.zeros_like(h), ao


def make_trim():
    H, W, S = 256, N, 3
    keys = ["turq", "carn", "gold", "lapis"]
    canv = {k: Image.new("L", (W * S, H * S), 0) for k in keys}
    dr = {k: ImageDraw.Draw(canv[k]) for k in keys}

    def rect(k, y0, y1):
        dr[k].rectangle((0, y0 * S, W * S, y1 * S), fill=255)

    rect("turq", 0, 14)
    rect("gold", 14, 18)
    rect("lapis", 18, 36)
    rect("gold", 36, 39)
    rect("gold", 200, 203)

    def petal(cx, cy, ang, L, hw):
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy, dx
        left, right = [], []
        for i in range(17):
            t = i / 16.0
            w = hw * (math.sin(math.pi * t) ** 0.6)
            ccx = cx + dx * L * t
            ccy = cy + dy * L * t
            left.append(((ccx + px * w) * S, (ccy + py * w) * S))
            right.append(((ccx - px * w) * S, (ccy - py * w) * S))
        return left + right[::-1]

    specs = [(-144, 62, 19, "carn"), (-36, 62, 19, "carn"), (-118, 76, 22, "turq"),
             (-62, 76, 22, "turq"), (-90, 90, 27, "carn")]
    for i in range(8):
        cx = 64 + 128 * i
        cy = 124
        for ang, L, hw, kind in specs:
            pts = petal(cx, cy + 26, math.radians(ang), L, hw)
            dr[kind].polygon(pts, fill=255)
            dr["gold"].line(pts + [pts[0]], fill=255, width=3 * S)
        r = 9
        dr["gold"].ellipse(((cx - r) * S, (cy + 26 - r) * S, (cx + r) * S, (cy + 26 + r) * S), fill=255)
        dm = [(cx + 64, cy - 12), (cx + 74, cy), (cx + 64, cy + 12), (cx + 54, cy)]
        dr["lapis"].polygon([(x * S, y * S) for x, y in dm], fill=255)

    masks = {k: np.asarray(canv[k].resize((W, H), Image.Resampling.BOX), float) / 255.0 for k in keys}
    turq, carn, gold, lapis = masks["turq"], masks["carn"], masks["gold"], masks["lapis"]
    Y = np.arange(H)[:, None]
    X = np.arange(W)[None, :]
    # bottom band: a checker of turquoise and carnelian squares, 16 px, period 64 across the tile
    in_band = ((Y >= 208) & (Y < 248)) & np.ones((1, W), bool)
    checker_on = ((X // 16) + (Y // 16)) % 2 == 0
    turq = np.maximum(turq, (in_band & checker_on).astype(float))
    carn = np.maximum(carn, (in_band & ~checker_on).astype(float))

    h = 0.0045 * ndi.gaussian_filter(np.maximum(turq, carn), 1.0, mode="grid-wrap")
    h += 0.0035 * ndi.gaussian_filter(gold, 1.0, mode="grid-wrap")
    h += 0.0025 * ndi.gaussian_filter(lapis, 1.0, mode="grid-wrap")
    h += 0.0012 * noise(5, shape=(H, W)) + 0.002 * noise(30, shape=(H, W))

    col = ramp(0.55 + 0.1 * noise(30, shape=(H, W)), SANDSTONE)
    wear = smooth(0.8 * noise(12, shape=(H, W)) + 0.5 * noise(50, shape=(H, W)), -0.4, 0.4)
    wm = np.clip(0.25 + 0.75 * wear, 0, 1)
    for mask, colour in ((turq, PAINT["turquoise"]), (carn, PAINT["carnelian"]), (lapis, PAINT["lapis"])):
        pa = np.clip(mask * wm, 0, 1)
        col = col * (1 - pa[..., None]) + np.array(colour, float) * pa[..., None]
    ga = np.clip(gold * (0.9 + 0.1 * noise(6, shape=(H, W))), 0, 1)
    col = col * (1 - ga[..., None]) + np.array(GOLD, float) * ga[..., None]

    rough = 0.82 + 0.05 * noise(20, shape=(H, W))
    pa_any = np.clip(np.maximum(np.maximum(turq, carn), lapis) * wm, 0, 1)
    rough = rough * (1 - pa_any) + 0.5 * pa_any
    rough = rough * (1 - ga) + 0.2 * ga
    metal = ga
    ao = ao_map(h, np.zeros_like(h))
    return col, h, rough, metal, ao


def make_sand():
    px = 4.0 / N
    ph1 = 2 * np.pi * (20 * XX + 5 * YY) / N + 1.2 * noise(120)
    ph2 = 2 * np.pi * (58 * XX + 15 * YY) / N + 1.5 * noise(60)
    rip1 = np.sin(ph1) + 0.25 * np.sin(2 * ph1)          # wide ripples, asymmetric crests
    rip2 = np.sin(ph2)                                   # fine ripples
    mix = 0.5 + 0.5 * smooth(noise(140), -0.5, 0.5)
    h = 0.012 * mix * rip1 + 0.0035 * (1 - mix) * rip2
    h += 0.02 * noise(400) + 0.0006 * noise(3)
    crest = np.clip(0.5 + 0.5 * (mix * rip1 + (1 - mix) * rip2) / 0.012, 0, 1)
    col = np.array((226, 190, 134), float)[None, None, :] * np.ones((N, N, 1))
    col *= (0.93 + 0.09 * crest)[..., None]
    col *= (1 + 0.05 * noise(3))[..., None]
    col *= (1 - 0.08 * smooth(noise(90), 0.6, 1.6))[..., None]
    col *= (1 - 0.1 * smooth(noise(20), 0.8, 1.6))[..., None]
    rough = 0.9 + 0.06 * noise(4) + 0.03 * noise(20)
    rough = np.clip(rough, 0.6, 0.97)
    ao = ao_map(h, np.zeros_like(h))
    return col, h, rough, np.zeros_like(h), ao, px


def make_limestone():
    c = stone_courses(4, 300, 560, jw=1.5, rnd=5, jd=0.006)
    h = wall_surface(c, lift=0.0015, chisel=0.0004, grain=0.0002, pits=0.0004, chips=3, cracks=False)
    base = np.array((236, 226, 198), float)[None, None, :] * np.ones((N, N, 1))
    col = base * (1 + 0.035 * noise(20))[..., None]
    col *= (1 + 0.02 * noise(4))[..., None]
    col *= (1 - 0.05 * smooth(noise(80), 0.3, 1.2))[..., None]
    jm = (1 - c["j"])[..., None]
    col = col * (1 - jm) + np.array((200, 185, 150), float) * jm
    rough = 0.5 + 0.12 * noise(25) + 0.04 * noise(6)
    jmm = 1 - c["j"]
    rough = rough * (1 - jmm) + 0.9 * jmm
    rough = np.clip(rough, 0.3, 0.95)
    ao = ao_map(h, jmm)
    return col, h, rough, np.zeros_like(h), ao


# ---------------------------------------------------------------- particles

def flame_sheet():
    C = 256
    v, u = np.meshgrid(np.linspace(-1, 1, C), np.linspace(-1, 1, C), indexing="ij")
    sheet = np.zeros((4 * C, 4 * C, 4))
    h = np.clip((0.9 - v) / 1.8, 0, 1)                       # 0 at the base, 1 at the tip
    reds = [200, 255, 255, 255]
    greens = [40, 110, 206, 250]
    blues = [18, 24, 70, 220]
    for f in range(16):
        t = f / 16.0
        w = 0.46 * (1 - h) ** 0.65
        sway = 0.07 * np.sin(2 * np.pi * (h + t)) * h + 0.04 * np.sin(2 * np.pi * (2 * h - t)) * h
        lobes = 0.05 * np.sin(2 * np.pi * (3 * u * (0.6 + h) + t)) * h
        flick = 1 + 0.08 * np.sin(2 * np.pi * (2 * t + 2 * h))
        val = w * flick - np.abs(u - sway) + lobes
        a = smooth(val, 0.0, 0.08) * smooth(h, -0.02, 0.1)
        g = np.clip(val / 0.28, 0, 1)
        stops = [0.0, 0.35, 0.7, 1.0]
        rgb = np.stack([np.interp(g, stops, reds), np.interp(g, stops, greens),
                        np.interp(g, stops, blues)], -1)
        r, c = divmod(f, 4)
        sheet[r * C:(r + 1) * C, c * C:(c + 1) * C, :3] = rgb
        sheet[r * C:(r + 1) * C, c * C:(c + 1) * C, 3] = a * 255
    return sheet


def smoke_puff(C=256):
    v, u = np.meshgrid(np.linspace(-1, 1, C), np.linspace(-1, 1, C), indexing="ij")
    th = np.arctan2(v, u)
    r = np.hypot(u, v)
    wob = 0.10 * np.sin(3 * th + 1.3) + 0.06 * np.sin(5 * th + 0.4) + 0.03 * np.sin(9 * th + 2.0)
    field = np.zeros((C, C))
    for cx, cy, rr in ((-0.2, 0.05, 0.5), (0.25, -0.1, 0.42), (0.0, 0.3, 0.4)):
        field = np.maximum(field, 1 - smooth(np.hypot(u - cx, v - cy), rr * 0.6, rr))
    body = np.maximum(1 - smooth(r + wob, 0.5, 0.98), field)
    n = ndi.gaussian_filter(RNG.standard_normal((C, C)), 6, mode="grid-wrap")
    n = n / (n.std() + 1e-9)
    a = np.clip(body * (0.92 + 0.08 * n), 0, 1) ** 1.3
    shade = 0.9 + 0.15 * (1 - (v + 1) / 2)
    rgb = np.stack([214 * shade, 204 * shade, 190 * shade], -1)
    out = np.zeros((C, C, 4))
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = a * 255
    return out


def dot_png(C=64):
    v, u = np.meshgrid(np.linspace(-1, 1, C), np.linspace(-1, 1, C), indexing="ij")
    r = np.hypot(u, v)
    a = (1 - smooth(r, 0.25, 1.0)) ** 1.2
    out = np.zeros((C, C, 4))
    out[..., 0] = 255
    out[..., 1] = 246
    out[..., 2] = 220
    out[..., 3] = a * 255
    return out


def dust_png(C=256):
    out = np.zeros((C, C, 4))
    yy, xx = np.mgrid[0:C, 0:C].astype(float)
    alpha = np.zeros((C, C))
    for _ in range(14):
        cx, cy = RNG.uniform(0, C, 2)
        rr = RNG.uniform(1.5, 4.5)
        alpha = np.maximum(alpha, np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (rr * rr)) * RNG.uniform(0.5, 1))
    out[..., 0] = 226
    out[..., 1] = 200
    out[..., 2] = 150
    out[..., 3] = alpha * 255
    return out


def star_glint(C=256):
    v, u = np.meshgrid(np.linspace(-1, 1, C), np.linspace(-1, 1, C), indexing="ij")
    core = np.exp(-(u * u + v * v) / 0.01)
    spike = np.exp(-np.abs(u) / 0.035) * np.exp(-(v * v) / 0.0015) + np.exp(-np.abs(v) / 0.035) * np.exp(-(u * u) / 0.0015)
    spike *= 1 - np.clip(np.hypot(u, v), 0, 1) ** 2
    a = np.clip(core + 0.9 * spike, 0, 1)
    out = np.zeros((C, C, 4))
    out[..., 0] = 255
    out[..., 1] = 250
    out[..., 2] = 225
    out[..., 3] = a * 255
    return out


def cloud(seed, nb=34):
    rng = np.random.default_rng(seed)
    H, W = 512, 1024
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    m = np.zeros((H, W))
    for _ in range(nb):
        cx = rng.uniform(60, W - 60)
        cy = rng.uniform(H * 0.40, H * 0.72)
        r = rng.uniform(40, 120) * (1.0 - 0.4 * abs(cy - H * 0.55) / (H * 0.2))
        bump = np.clip(1 - ((xx - cx) ** 2 + ((yy - cy) * 1.4) ** 2) / (r * r), 0, 1) ** 0.5
        m = np.maximum(m, bump)
    m *= smooth(H * 0.80 - yy, 0, 40)
    m = ndi.gaussian_filter(m, 5, mode="nearest")
    alpha = smooth(m, 0.2, 0.5)
    hgt = ndi.gaussian_filter(m, 6, mode="nearest")
    gy = np.gradient(hgt, axis=0)
    light = np.clip(0.5 + gy * 6, 0, 1)
    s1 = np.clip(0.15 + 0.85 * light + 0.25 * (1 - yy / H) - 0.2 * (yy / H), 0, 1)
    pink = np.array((255, 214, 214), float)
    violet = np.array((112, 84, 140), float)
    white = np.array((255, 244, 236), float)
    col = violet * (1 - s1[..., None]) + pink * s1[..., None]
    col = col + (white - col) * np.clip(light - 0.7, 0, 1)[..., None] * 2
    out = np.zeros((H, W, 4))
    out[..., :3] = np.clip(col, 0, 255)
    out[..., 3] = alpha * 255
    return out


def blob_png(C=256):
    v, u = np.meshgrid(np.linspace(-1, 1, C), np.linspace(-1, 1, C), indexing="ij")
    r = np.hypot(u, v)
    out = np.zeros((C, C, 4))
    out[..., 3] = (1 - smooth(r, 0.3, 1.0)) * 255
    return out


def papyrus_sheet():
    y, x = np.meshgrid(np.linspace(-1, 1, N), np.linspace(-1, 1, N), indexing="ij")
    sd = np.maximum(np.abs(x) - 0.88, np.abs(y) - 0.9)
    tear = 0.03 * noise(14) + 0.006 * noise(6)
    sdt = sd + tear
    alpha = 1 - smooth(sdt, -0.004, 0.004)
    col = np.array((216, 192, 138), float)[None, None, :] * np.ones((N, N, 1))
    col *= (1 + 0.07 * noise(70, 2.5))[..., None]         # long horizontal fibres
    col *= (1 + 0.03 * noise(3, 30))[..., None]           # fine cross fibres
    col *= (1 - 0.08 * (1 - smooth(-sdt, 0, 0.12)))[..., None]   # slightly darker edge
    col *= (1 - 0.08 * smooth(noise(120), 0.5, 1.5))[..., None]  # old stains
    out = np.zeros((N, N, 4))
    out[..., :3] = np.clip(col, 0, 255)
    out[..., 3] = alpha * 255
    return out


def save_png(arr, name):
    im = Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8))
    if name == "papyrus.png":                 # a soft sheet with few colours: 256-colour palette keeps alpha
        im = im.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
    im.save(os.path.join(OUT, name), optimize=True)


# ---------------------------------------------------------------- main

XX, YY = np.meshgrid(np.arange(N, dtype=float), np.arange(N, dtype=float))


SET_JOBS = {
    # name: (maker, seed, normal strength, both axes periodic)
    "wall": (make_wall, 101, 0.9, True),
    "glyphs": (make_glyphs, 102, 0.9, True),
    "floor": (make_floor, 103, 0.9, True),
    "ceiling": (make_ceiling, 104, 0.9, True),
    "trim": (make_trim, 105, 0.9, False),
    "sand": (make_sand, 106, 0.9, True),
    "limestone": (make_limestone, 107, 0.9, True),
}


def run_set(name):
    """One set in its own process, with its own seed so the sets do not share a pattern."""
    global RNG
    maker, seed, strength, both = SET_JOBS[name]
    RNG = np.random.default_rng(seed)
    out = maker()
    if name == "sand":
        col, h, r, m, ao, px = out
    else:
        col, h, r, m, ao = out
        px = PX
    save_set(name, col, h, r, m, ao, px=px, strength=strength, both=both)
    return name


def run_particle(name):
    global RNG
    RNG = np.random.default_rng(900 + len(name))
    makers = {
        "flame.png": flame_sheet,
        "smoke.png": smoke_puff,
        "dot.png": dot_png,
        "dust.png": dust_png,
        "star.png": star_glint,
        "cloud_a.png": lambda: cloud(11),
        "cloud_b.png": lambda: cloud(23),
        "cloud_c.png": lambda: cloud(37),
        "blob.png": blob_png,
        "papyrus.png": papyrus_sheet,
    }
    save_png(makers[name](), name)
    return name


def main():
    from concurrent.futures import ProcessPoolExecutor

    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    particles = ["flame.png", "smoke.png", "dot.png", "dust.png", "star.png",
                 "cloud_a.png", "cloud_b.png", "cloud_c.png", "blob.png", "papyrus.png"]
    with ProcessPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(run_set, n) for n in SET_JOBS] + [ex.submit(run_particle, p) for p in particles]
        for f in futs:
            f.result()
    total = sum(os.path.getsize(os.path.join(OUT, fn)) for fn in os.listdir(OUT))
    print(f"total {total / 1e6:.2f} MB in {OUT}")
    print(f"done in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
