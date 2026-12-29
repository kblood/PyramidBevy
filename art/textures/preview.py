"""Preview of the texture sets, lit the way the game lights them.

Run after make.py:  python art/textures/preview.py
Writes art/previews/textures.png: each set shown 2 x 2 times (seams show here),
lit by one warm point light from the side, with the normal map and roughness
from the same JPEGs the game loads. A raw colour sheet of the glyph wall is
added at the end, unlit, to check the hieroglyphs.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TEX = os.path.join(ROOT, "assets", "textures")
OUT_DIR = os.path.join(ROOT, "art", "previews")
OUT = os.path.join(OUT_DIR, "textures.png")
CELL = 512                      # px per set in the sheet (2 x 2 repeats of 256 each)

# light: warm point light, to the left and above, 1.1 m off the wall plane
LIGHT_POS = np.array([-0.7, 1.5, 1.1])
LIGHT_COL = np.array([1.0, 0.66, 0.34]) * 2.6
AMBIENT = np.array([0.10, 0.075, 0.15])          # violet fill, shadows stay violet

SETS = [("wall", 3.2), ("glyphs", 3.2), ("floor", 3.2), ("ceiling", 3.2),
        ("trim", None), ("sand", 4.0), ("limestone", 3.2)]


def load(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float64) / 255.0


def shade(name, size_m):
    col = load(os.path.join(TEX, f"{name}_color.jpg"))
    nrm = load(os.path.join(TEX, f"{name}_normal.jpg")) * 2.0 - 1.0
    orm = load(os.path.join(TEX, f"{name}_orm.jpg"))
    ao, rough, metal = orm[..., 0], orm[..., 1], orm[..., 2]
    H, W = col.shape[:2]
    if size_m is None:                       # trim: 3.2 m wide, 1024 x 256 picture
        sx, sy = 3.2, 3.2 * H / W
    else:
        sx, sy = size_m, size_m
    xs = (np.arange(W) + 0.5) / W * sx
    ys = (H - np.arange(H) - 0.5) / H * sy   # up = towards the top of the picture
    X, Y = np.meshgrid(xs, ys)
    P = np.stack([X, Y, np.zeros_like(X)], -1)
    lp = LIGHT_POS * np.array([sx / 3.2, sy / 3.2, 1.0])
    Lv = lp - P
    dist2 = np.sum(Lv * Lv, -1)
    Ld = Lv / np.sqrt(dist2)[..., None]
    att = 1.0 / (1.0 + 0.5 * dist2)
    V = np.array([0.0, 0.0, 1.0])
    Hv = Ld + V
    Hv /= np.linalg.norm(Hv, axis=-1, keepdims=True)
    ndl = np.clip(np.sum(nrm * Ld, -1), 0, 1)
    ndh = np.clip(np.sum(nrm * Hv, -1), 0, 1)
    # roughness to a Blinn exponent; very rough surfaces get a wide, dim lobe
    e = 2.0 / np.maximum(rough ** 4, 0.002) - 2.0
    spec_norm = (e + 2.0) / (2.0 * np.pi)
    D = spec_norm * ndh ** e
    F0 = 0.04 * (1 - metal[..., None]) + col * metal[..., None]
    diffuse = col * (1 - metal[..., None]) * ndl[..., None]
    specular = F0 * (D * ndl * 0.35)[..., None]
    light = LIGHT_COL * att[..., None]
    ambient = col * AMBIENT * ao[..., None]
    rgb = ambient + (diffuse + specular) * light
    # gentle roll-off so flames never clip, then sRGB-ish encode
    rgb = 1.0 - np.exp(-rgb * 1.1)
    rgb = np.clip(rgb, 0, 1) ** (1 / 2.2)
    return (rgb * 255 + 0.5).astype(np.uint8)


def tile_2x2(img):
    return np.tile(img, (2, 2, 1))


def fit(img, w, h):
    return np.asarray(Image.fromarray(img).resize((w, h), Image.Resampling.LANCZOS))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    cells = []
    for name, size_m in SETS:
        lit = shade(name, size_m)
        if name == "trim":
            strip = np.tile(lit, (1, 2, 1))             # two repeats side by side
            cell = np.zeros((CELL, CELL, 3), np.uint8)
            cell[:CELL // 2] = fit(strip, CELL, CELL // 2)
            cell[CELL // 2:] = fit(strip, CELL, CELL // 2)
        else:
            cell = fit(tile_2x2(lit), CELL, CELL)
        cells.append(cell)
    raw = load(os.path.join(TEX, "glyphs_color.jpg"))
    raw8 = (raw * 255 + 0.5).astype(np.uint8)
    cells.append(fit(tile_2x2(raw8), CELL, CELL))
    # the packed sheet: 4 across, 2 down
    sheet = np.zeros((2 * CELL, 4 * CELL, 3), np.uint8)
    for i, c in enumerate(cells):
        r, k = divmod(i, 4)
        sheet[r * CELL:(r + 1) * CELL, k * CELL:(k + 1) * CELL] = c
    Image.fromarray(sheet).save(OUT, optimize=True)
    print("wrote", OUT, sheet.shape[1], "x", sheet.shape[0])


if __name__ == "__main__":
    main()
