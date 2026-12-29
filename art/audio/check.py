"""Checks every file in assets/audio by numbers and draws spectrograms into art/previews/audio.png.

Prints per file: length, peak, RMS (dBFS), spectral centroid, DC offset. For loops (music_* and *_loop)
also the jump between the last and first sample and the level difference across the join.
Run: python art/audio/check.py
"""
import glob
import os
import struct
import sys
import zlib

import numpy as np
import soundfile as sf
from scipy import signal as sg

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
AUDIO = os.path.join(ROOT, "assets", "audio")
PREVIEW = os.path.join(ROOT, "art", "previews", "audio.png")

CELL_W, CELL_H, COLS = 220, 110, 8
PALETTE = np.array([[0, 0, 0], [59, 35, 88], [232, 167, 92], [255, 240, 190]], dtype=float)


def db(x):
    return 20.0 * np.log10(max(float(x), 1e-9))


def colormap(t):
    """t in [0, 1] to RGB through the palette (violet shadow to warm torch)."""
    pos = np.clip(t, 0, 1) * (len(PALETTE) - 1)
    i0 = np.floor(pos).astype(int)
    i0 = np.clip(i0, 0, len(PALETTE) - 2)
    f = (pos - i0)[..., None]
    return (PALETTE[i0] * (1 - f) + PALETTE[i0 + 1] * f).astype(np.uint8)


def spectrogram_cell(mono, fs):
    nper = int(min(1024, max(64, len(mono) // 4)))
    f, t, sxx = sg.spectrogram(mono, fs, nperseg=nper, noverlap=nper * 3 // 4)
    keep = f <= 12000
    sxx = sxx[keep][::-1]  # high frequencies on top
    level = 10 * np.log10(sxx + 1e-12)
    top = np.max(level)
    norm = np.clip((level - (top - 80)) / 80.0, 0, 1)
    return colormap(norm)  # (freq, time, 3)


def resize_nearest(img, h, w):
    ys = (np.arange(h) * img.shape[0] / h).astype(int)
    xs = (np.arange(w) * img.shape[1] / w).astype(int)
    return img[ys][:, xs]


def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    files = sorted(glob.glob(os.path.join(AUDIO, "*.ogg")))
    if not files:
        print("no files in", AUDIO)
        return 1
    cells = []
    total = 0
    print(f"{'file':24s} {'sec':>6s} {'peak':>7s} {'rms':>7s} {'centr':>7s} {'dc':>8s}  loop")
    for path in files:
        name = os.path.basename(path)[:-4]
        data, fs = sf.read(path, always_2d=True)
        total += os.path.getsize(path)
        mono = data.mean(axis=1)
        peak = db(np.max(np.abs(data)))
        rms = db(np.sqrt(np.mean(data ** 2)))
        spec = np.abs(np.fft.rfft(mono * np.hanning(len(mono))))
        freqs = np.fft.rfftfreq(len(mono), 1.0 / fs)
        centroid = float(np.sum(freqs * spec) / max(np.sum(spec), 1e-12))
        dc = float(np.mean(data))
        loop_info = ""
        if name.startswith("music_") or name.endswith("_loop"):
            jump = float(np.max(np.abs(data[0] - data[-1])))
            diffs = np.abs(np.diff(mono))
            typical = float(np.percentile(diffs, 99.9))
            n = int(0.1 * fs)
            lvl = db(np.sqrt(np.mean(mono[-n:] ** 2))) - db(np.sqrt(np.mean(mono[:n] ** 2)))
            loop_info = f"seam jump {jump:.5f} (99.9% step {typical:.5f}) level last-vs-first {lvl:+.2f} dB"
        print(f"{name:24s} {len(mono) / fs:6.2f} {peak:7.2f} {rms:7.2f} {centroid:7.0f} {dc:8.5f}  {loop_info}")
        cells.append((name, spectrogram_cell(mono, fs)))
    print(f"total size {total / 1e6:.2f} MB in {len(files)} files")

    rows = (len(cells) + COLS - 1) // COLS
    canvas = np.full((rows * CELL_H, COLS * CELL_W, 3), 20, dtype=np.uint8)
    for k, (_, img) in enumerate(cells):
        r, c = divmod(k, COLS)
        canvas[r * CELL_H:(r + 1) * CELL_H, c * CELL_W:(c + 1) * CELL_W] = resize_nearest(img, CELL_H, CELL_W)
    os.makedirs(os.path.dirname(PREVIEW), exist_ok=True)
    write_png(PREVIEW, canvas)
    print("order (row by row, 8 per row):", ", ".join(n for n, _ in cells))
    print("spectrograms written to", PREVIEW)
    return 0


if __name__ == "__main__":
    sys.exit(main())
