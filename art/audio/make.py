"""Writes every sound of The Hollow Pyramid 3D into assets/audio/ as OGG Vorbis.

Music: original pieces, rendered as loops. Every event is wrapped modulo the loop length and
the reverb is a circular convolution, so the reverb tail folds into the start and the join is seamless.
Effects: mono. Run: python art/audio/make.py   (uses a pool of at most 4 processes)
"""
import multiprocessing as mp
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from synth import (  # noqa: E402
    EFFECTS, INSTRUMENTS, SR, circ_conv, lin_conv, mtof, nsamp, soft_limit, stone_ir,
    peak_norm,
)

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "audio"))

SCALES = {
    "hijaz": [0, 1, 4, 5, 7, 8, 10],   # D Eb F# G A Bb C: hijaz / phrygian dominant
    "dh": [0, 1, 4, 5, 7, 8, 11],      # double harmonic
    "mix": [0, 2, 4, 5, 7, 9, 10],     # mixolydian
    "maj": [0, 2, 4, 5, 7, 9, 11],     # major, for the dawn
}

RMS_MUSIC = 0.10    # -20 dBFS
RMS_FX = 0.20       # -14 dBFS while sounding
RMS_STING = 0.13    # about -18 dBFS
REVERB_MIX = 0.28


class Score:
    """Notes in beats. Beat b starts at b * 60 / bpm seconds."""

    def __init__(self, bpm, beats, root, scale):
        self.bpm = bpm
        self.beats = beats
        self.root = root
        self.scale = scale
        self.L = int(round(beats * 60.0 / bpm * SR))
        self.ev = []

    def sec(self, b):
        return b * 60.0 / self.bpm

    def midi(self, idx, octave=0):
        return self.root + 12 * octave + self.scale[idx % 7] + 12 * (idx // 7)

    def note(self, b, inst, midi, beats, vel=0.5, pan=0.0, **kw):
        kw.setdefault("seed", len(self.ev) + 1)
        self.ev.append(dict(t=self.sec(b), inst=inst, midi=midi, dur=self.sec(beats),
                            vel=vel, pan=pan, kw=kw))

    def line(self, b, seq, inst, vel=0.5, pan=0.0, octave=0, fit=None, **kw):
        """seq: list of (scale index or None for rest, beats). fit stretches it to that many beats."""
        k = 1.0 if fit is None else fit / sum(d for _, d in seq)
        t = b
        for idx, d in seq:
            if idx is not None:
                self.note(t, inst, self.midi(idx, octave), d * k * 0.95, vel, pan, **kw)
            t += d * k
        return t

    def chord(self, b, idxs, beats, inst, vel=0.3, pan=0.0, octave=0, **kw):
        for i in idxs:
            self.note(b, inst, self.midi(i, octave), beats, vel, pan, **kw)


def edges(sig, ms=6.0):
    """Short linear fades at both ends of an event: no click where events start, stop or meet the seam."""
    k = min(len(sig) // 2, int(ms * SR / 1000.0))
    ramp = np.linspace(0.0, 1.0, k)
    sig = sig.copy()
    sig[:k] *= ramp
    sig[len(sig) - k:] *= ramp[::-1]
    return sig


def add_wrapped(bl, br, sig, t_sec, pan, L):
    i0 = int(round(t_sec * SR))
    idx = (i0 + np.arange(len(sig))) % L
    th = (pan + 1.0) * np.pi / 4.0
    bl[idx] += sig * np.cos(th)
    br[idx] += sig * np.sin(th)


def render_loop(sc):
    """Render a score as a seamless loop: circular events, circular stone-hall reverb."""
    L = sc.L
    bl = np.zeros(L)
    br = np.zeros(L)
    for e in sc.ev:
        freq = mtof(e["midi"]) if e["midi"] is not None else None
        sig = edges(INSTRUMENTS[e["inst"]](freq, e["dur"], **e["kw"]) * e["vel"])
        add_wrapped(bl, br, sig, e["t"], e["pan"], L)
    irl = stone_ir(11)
    irr = stone_ir(12)
    wl = circ_conv(bl, irl, L)
    wr = circ_conv(br, irr, L)
    m = REVERB_MIX
    out = np.stack([(1 - m) * bl + m * wl, (1 - m) * br + m * wr], axis=1)
    return finish_music(out)


def render_linear(sc, total_sec):
    """Render a one-shot (sting): linear reverb, faded out and trimmed to total_sec."""
    n = nsamp(total_sec + 2.5)
    bl = np.zeros(n)
    br = np.zeros(n)
    for e in sc.ev:
        freq = mtof(e["midi"]) if e["midi"] is not None else None
        sig = edges(INSTRUMENTS[e["inst"]](freq, e["dur"], **e["kw"]) * e["vel"])
        i0 = int(round(e["t"] * SR))
        m = min(len(sig), n - i0)
        th = (e["pan"] + 1.0) * np.pi / 4.0
        bl[i0:i0 + m] += sig[:m] * np.cos(th)
        br[i0:i0 + m] += sig[:m] * np.sin(th)
    wl = lin_conv(bl, stone_ir(11))
    wr = lin_conv(br, stone_ir(12))
    m = REVERB_MIX
    out = np.stack([(1 - m) * bl + m * wl[:n], (1 - m) * br + m * wr[:n]], axis=1)
    keep = nsamp(total_sec)
    out = out[:keep].copy()
    fade = nsamp(0.4)
    out[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    rms = np.sqrt(np.mean(out[: keep - fade] ** 2))
    out *= RMS_STING / rms
    return soft_limit(out)


def finish_music(out):
    rms = np.sqrt(np.mean(out ** 2))
    out = out * (RMS_MUSIC / rms)
    return soft_limit(out)


# ---------------------------------------------------------------- shared melody material

THEME_A = [(0, 2), (2, 1), (3, 1), (4, 3), (3, 1), (2, 1), (1, 2), (2, 2), (0, 5)]
THEME_AP = [(4, 2), (3, 1), (2, 1), (1, 2), (0, 1), (1, 1), (2, 2), (3, 2), (4, 2), (5, 2), (4, 2)]
THEME_B = [(7, 2), (9, 1), (10, 1), (9, 2), (7, 1), (6, 1), (5, 2), (4, 2), (3, 2), (2, 2), (1, 2)]
THEME_C = [(4, 3), (3, 2), (2, 2), (1, 3), (0, 8)]


def theme_phrases(fit=18):
    return [THEME_A, THEME_AP, THEME_B, THEME_C]


def shifted(seq, s):
    return [(None if i is None else i + s, d) for i, d in seq]


def music_title():
    sc = Score(72, 72, 50, SCALES["hijaz"])
    sc.note(0, "drone", 38, 72, vel=0.22, pan=0.0, fade=False)
    roots = [0, 5, 4, 0]
    triads = [[0, 2, 4], [5, 7, 9], [4, 6, 8], [0, 2, 4]]
    phr = theme_phrases()
    for k in range(4):
        b = 18 * k
        sc.note(b, "low", sc.midi(roots[k], -1), 18, vel=0.45, pan=0.0, cutoff=260, fade=False)
        for j, i in enumerate(triads[k]):
            sc.note(b, "choir", sc.midi(i, 1), 18, vel=0.16, pan=(-0.3, 0.0, 0.3)[j], fade=False)
        sc.line(b, phr[k], "ney", vel=0.6, pan=-0.15, fit=18)
        sc.line(b + 3, phr[(k + 1) % 4][:3], "oud", vel=0.4, pan=0.35)
        sc.note(b, "bell", sc.midi(0, 1), 6, vel=0.28, pan=0.35)
    sc.note(9, "bell", sc.midi(4, 1), 5, vel=0.2, pan=-0.35)
    sc.note(45, "bell", sc.midi(0, 2), 6, vel=0.18, pan=0.2)
    return sc


def music_tomb():
    sc = Score(72, 108, 50, SCALES["hijaz"])
    sc.note(0, "drone", 38, 108, vel=0.26, pan=0.0, fade=False)
    sc.note(0, "drone", 39, 108, vel=0.10, pan=0.2, fade=False)
    frags = [(0, THEME_A[:3]), (12, THEME_AP[:3]), (27, THEME_A[2:5]), (40, THEME_B[:3]),
             (55, THEME_A[:3]), (63, THEME_AP[3:6]), (80, THEME_C[:3]), (96, THEME_A[:3])]
    for k, (b, seg) in enumerate(frags):
        sc.line(b, seg, "oud", vel=0.48, pan=(-0.4, 0.3)[k % 2])
    for b in (20, 60, 90):
        sc.note(b, "low", sc.midi(0, -1), 14, vel=0.34, pan=0.0, cutoff=300, fade=False)
        sc.note(b, "low", sc.midi(1, -1), 14, vel=0.12, pan=0.25, cutoff=300, fade=False)
    sc.note(45, "bell", sc.midi(0, 1), 4, vel=0.2, pan=-0.4)
    sc.note(100, "bell", sc.midi(4, 1), 4, vel=0.18, pan=0.4)
    sc.line(72, THEME_C, "ney", vel=0.38, pan=0.1, fit=28)
    return sc


def music_danger():
    sc = Score(72, 36, 50, SCALES["hijaz"])
    sc.note(0, "drone", 38, 36, vel=0.22, pan=0.0, fade=False)
    sc.note(0, "low", sc.midi(0, -1), 36, vel=0.26, pan=-0.1, cutoff=300, fade=False)
    sc.note(0, "low", sc.midi(1, -1), 36, vel=0.14, pan=0.2, cutoff=300, fade=False)
    pattern = [("dum", 0.0, 0.9), ("tek", 1.0, 0.55), ("ka", 1.5, 0.45),
               ("dum", 2.5, 0.8), ("tek", 3.0, 0.55), ("ka", 3.5, 0.4)]
    for bar in range(9):
        for name, pos, vel in pattern:
            sc.note(4 * bar + pos, name, None, 0.5, vel=vel, pan=(-0.2, 0.2)[bar % 2])
    for b in (8, 20, 32):
        sc.note(b, "riq", None, 1.0, vel=0.3, pan=0.3)
    for b in (0, 18):
        sc.note(b, "stab", sc.midi(0, -1), 0.5, vel=0.26, pan=0.0)
    return sc


def music_altar():
    sc = Score(96, 72, 55, SCALES["dh"])
    puzzle = [(0, 0.5), (2, 0.5), (4, 0.5), (None, 0.5), (3, 0.5), (1, 0.5), (2, 1),
              (4, 1), (None, 1), (6, 0.5), (5, 0.5), (4, 1), (2, 1), (0, 2)]
    variants = [puzzle, shifted(puzzle, 1), shifted(puzzle, -2), puzzle]
    for k, seq in enumerate(variants):
        b = 18 * k
        sc.line(b, seq, "harp", vel=0.5, pan=0.2, fit=18)
        sc.line(b + 9, [(4, 4), (2, 5)], "ney", vel=0.3, pan=-0.3)
        sc.note(b, "bell", sc.midi(0, 1), 3, vel=0.18, pan=0.3)
    for b in range(0, 72, 8):
        sc.note(b, "oud", sc.midi((0, 3)[(b // 8) % 2], -1), 4, vel=0.38, pan=-0.2)
    return sc


def music_rush():
    sc = Score(132, 96, 50, SCALES["mix"])
    for beat in range(96):
        sc.note(beat, "dum" if beat % 2 == 0 else "tek", None, 0.5,
                vel=0.8 if beat % 2 == 0 else 0.5, pan=-0.1)
        sc.note(beat + 0.5, "ka", None, 0.5, vel=0.32, pan=0.15)
    roots = [0, 3, 6, 0]
    for beat in range(96):
        sc.note(beat, "oud", sc.midi(roots[(beat // 8) % 4], -1), 0.9, vel=0.45, pan=-0.25)
    M = [(4, 0.5), (5, 0.5), (6, 1), (4, 0.5), (2, 0.5), (3, 1), (4, 1), (2, 0.5), (0, 0.5),
         (1, 1), (2, 1), (4, 1), (5, 1), (4, 1), (0, 2)]
    N = [(7, 1), (6, 1), (5, 0.5), (4, 0.5), (5, 1), (6, 1), (7, 1), (5, 1), (4, 1), (2, 1),
         (4, 1), (6, 1), (7, 2)]
    phr = [M, shifted(M, 2), N, M]
    for k, seq in enumerate(phr):
        b = 24 * k
        sc.line(b, seq, "oud", vel=0.55, pan=0.25, fit=24)
        sc.note(b, "bell", sc.midi(0, 2), 2, vel=0.2, pan=-0.3)
    for beat in range(0, 96, 2):
        sc.note(beat + 1, "riq", None, 1.0, vel=0.22, pan=0.3)
    return sc


def music_escape():
    sc = Score(150, 128, 52, SCALES["hijaz"])
    roots = [0, 0, 5, 4]
    for bar in range(32):
        r = roots[bar % 4]
        for pos in (0.0, 2.5, 3.0):
            sc.note(4 * bar + pos, "stab", sc.midi(r, 0), 0.3, vel=0.3, pan=0.15)
    for beat in range(128):
        sc.note(beat, "dum" if beat % 2 == 0 else "tek", None, 0.5,
                vel=0.85 if beat % 2 == 0 else 0.55, pan=-0.15)
        sc.note(beat + 0.5, "ka", None, 0.5, vel=0.3, pan=0.2)
    for half in range(256):
        b = half * 0.5
        octv = -1 if half % 2 == 0 else 0
        sc.note(b, "low", sc.midi(roots[(half // 16) % 4], octv), 0.45, vel=0.26, pan=0.0, cutoff=380)
    for bar in range(8, 32, 4):
        sc.line(4 * bar, THEME_A, "stab", vel=0.34, pan=0.1, octave=1, fit=8)
    return sc


def music_dawn():
    sc = Score(80, 64, 50, SCALES["maj"])
    sc.note(0, "drone", 38, 64, vel=0.22, pan=0.0, fade=False)
    triads = [[0, 2, 4], [3, 5, 7], [5, 7, 9], [0, 2, 4]]
    phr = theme_phrases()
    for k in range(4):
        b = 16 * k
        for j, i in enumerate(triads[k]):
            sc.note(b, "choir", sc.midi(i, 1), 16, vel=0.16, pan=(-0.3, 0.0, 0.3)[j], fade=False)
        sc.line(b, phr[k], "ney", vel=0.6, pan=-0.12, fit=16)
        sc.line(b + 3, phr[(k + 1) % 4][:3], "oud", vel=0.38, pan=0.35)
        sc.note(b, "bell", sc.midi(0, 2), 4, vel=0.26, pan=0.3)
    for k, idx in enumerate((0, 2, 4, 0)):
        for j in range(4):
            sc.note(16 * k + 2 * j, "harp", sc.midi(idx + (j % 3), 1), 1.5, vel=0.22, pan=0.2)
    return sc


def sting_win():
    sc = Score(60, 4.5, 50, SCALES["maj"])
    sc.note(0.0, "drone", 38, 4.0, vel=0.2, pan=0.0)
    for t, idx, v in ((0.0, 0, 0.5), (0.25, 2, 0.4), (0.5, 4, 0.4), (0.75, 0, 0.45)):
        sc.note(t, "bell", sc.midi(idx, 1 if idx != 0 or t < 0.7 else 2), 3.0, vel=v, pan=0.2)
    for idx in (0, 2, 4):
        sc.note(0.0, "choir", sc.midi(idx, 1), 3.5, vel=0.22, pan=0.0)
    return sc


def sting_lose():
    sc = Score(60, 4.5, 50, SCALES["hijaz"])
    sc.note(0.0, "drone", 38, 4.0, vel=0.16, pan=0.0)
    sc.note(0.0, "low", sc.midi(0, -1), 2.5, vel=0.5, pan=0.0, cutoff=260)
    sc.note(0.7, "low", sc.midi(1, -1), 2.0, vel=0.4, pan=0.2, cutoff=260)
    sc.note(1.4, "low", sc.midi(0, -2), 2.5, vel=0.35, pan=-0.2, cutoff=200)
    sc.line(0.2, [(4, 0.5), (3, 0.5), (2, 0.5), (1, 0.5), (0, 1.5)], "ney", vel=0.45, pan=0.1)
    return sc


MUSIC = {
    "music_title": (music_title, "loop"),
    "music_tomb": (music_tomb, "loop"),
    "music_danger": (music_danger, "loop"),
    "music_altar": (music_altar, "loop"),
    "music_rush": (music_rush, "loop"),
    "music_escape": (music_escape, "loop"),
    "music_dawn": (music_dawn, "loop"),
    "sting_win": (sting_win, "sting"),
    "sting_lose": (sting_lose, "sting"),
}


# ---------------------------------------------------------------- effects


def effect_jobs():
    jobs = {}
    for i in range(1, 5):
        jobs[f"sfx_step_{i}"] = ("step", dict(k=i - 1, seed=100 + i))
    for name in ("swing", "hit", "hurt", "die", "fire_loop", "ignite", "hiss", "bite", "scuttle",
                 "chitter", "squash", "jar", "coin", "heart", "pick", "swap", "reject"):
        jobs[f"sfx_{name}"] = (name, {})
    for k in range(1, 6):
        jobs[f"sfx_match_{k}"] = ("match", dict(k=k))
    for name in ("special", "seal", "rumble", "door", "spike", "jump", "land", "boulder_loop",
                 "crash", "wind_loop"):
        jobs[f"sfx_{name}"] = (name, {})
    for i, base in enumerate((150.0, 175.0, 200.0), start=1):
        jobs[f"sfx_mummy_{i}"] = ("mummy", dict(base=base, seed=60 + i))
    for name in ("click", "tick", "gong"):
        jobs[f"sfx_{name}"] = (name, {})
    return jobs


def render_effect(name, fn_key, kwargs):
    x = EFFECTS[fn_key](**kwargs)
    mag = np.max(np.abs(x))
    if name.endswith("_loop"):
        rms = np.sqrt(np.mean(x ** 2))
    else:
        act = np.abs(x) > 0.05 * mag
        rms = np.sqrt(np.mean(x[act] ** 2))
    x = x * (RMS_FX / rms)
    return soft_limit(x)


def build(name):
    """Render one file and write it. Runs in a worker process."""
    if name in MUSIC:
        fn, kind = MUSIC[name]
        sc = fn()
        data = render_loop(sc) if kind == "loop" else render_linear(sc, 4.2 if name == "sting_win" else 4.0)
    else:
        fn_key, kwargs = EFFECT_JOBS[name]
        data = render_effect(name, fn_key, kwargs)
    path = os.path.join(OUT, name + ".ogg")
    write_ogg(path, data)
    return name, len(data) / SR


def write_ogg(path, data):
    """Vorbis at libsndfile's default quality (about 0.4). Written in blocks: one big write crashed libsndfile."""
    data = np.asarray(data, dtype=np.float64)
    channels = 1 if data.ndim == 1 else data.shape[1]
    with sf.SoundFile(path, "w", SR, channels, format="OGG", subtype="VORBIS") as fh:
        for i in range(0, len(data), 32768):
            fh.write(data[i:i + 32768])


EFFECT_JOBS = effect_jobs()
ALL = list(MUSIC.keys()) + list(EFFECT_JOBS.keys())


def main():
    os.makedirs(OUT, exist_ok=True)
    with mp.Pool(4) as pool:
        for name, secs in pool.imap_unordered(build, ALL):
            print(f"{name}.ogg  {secs:.2f} s", flush=True)
    print(f"wrote {len(ALL)} files to {OUT}")


if __name__ == "__main__":
    main()
