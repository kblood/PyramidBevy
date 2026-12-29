"""Instruments, stone-hall reverb and sound effects for The Hollow Pyramid 3D.

numpy and scipy only. Every instrument takes (freq, dur, **kw) and returns a mono float
array with its tail included; percussion ignores freq. Loop effects are periodic by
construction (spectral masks, events wrapped modulo the loop length), so their seams match.
"""
import numpy as np
from scipy import signal as sg

SR = 44100
NYQ = SR / 2.0
CEIL = 10 ** (-1 / 20)  # -1 dBFS soft ceiling


def mtof(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def nsamp(sec):
    return max(1, int(round(sec * SR)))


def tvec(n):
    return np.arange(n) / SR


def rng(seed):
    return np.random.default_rng(seed)


def white(n, seed):
    return rng(seed).uniform(-1.0, 1.0, n)


def decay(n, t60):
    """Amplitude envelope that falls 60 dB in t60 seconds."""
    return 10.0 ** (-3.0 * tvec(n) / max(t60, 1e-3))


def env(n, a=0.01, d=0.2, s=0.6, r=0.1):
    """Attack, decay to sustain s, release over the last r seconds."""
    t = tvec(n)
    atk = np.clip(t / max(a, 1e-4), 0.0, 1.0)
    dec = s + (1.0 - s) * np.exp(-5.0 * t / max(d, 1e-4))
    e = np.where(t < a, atk, dec)
    rel = np.clip((n - np.arange(n)) / max(r * SR, 1.0), 0.0, 1.0)
    return e * rel


def peak_norm(x, peak=1.0):
    m = float(np.max(np.abs(x))) if x.size else 0.0
    return x * (peak / m) if m > 1e-12 else x


def bp(x, f1, f2, order=2):
    f1 = max(f1, 20.0)
    f2 = min(f2, NYQ * 0.95)
    sos = sg.butter(order, [f1 / NYQ, f2 / NYQ], btype="band", output="sos")
    return sg.sosfilt(sos, x)


def lp(x, fc, order=2):
    sos = sg.butter(order, min(fc, NYQ * 0.95) / NYQ, btype="low", output="sos")
    return sg.sosfilt(sos, x)


def hp(x, fc, order=2):
    sos = sg.butter(order, min(fc, NYQ * 0.95) / NYQ, btype="high", output="sos")
    return sg.sosfilt(sos, x)


def res(x, f, q):
    """Resonator: unity gain at its centre frequency f (Hz)."""
    b, a = sg.iirpeak(min(f, NYQ * 0.95) / NYQ, q)
    return sg.lfilter(b, a, x)


def sweep(n, f0, f1, tau):
    """Sine whose frequency falls from f0 to f1 with time constant tau seconds."""
    t = tvec(n)
    f = f1 + (f0 - f1) * np.exp(-t / max(tau, 1e-4))
    return np.sin(2.0 * np.pi * np.cumsum(f) / SR)


def burst(n, seed, f1, f2, t60):
    return bp(white(n, seed), f1, f2) * decay(n, t60)


def add_at(buf, t0, sig):
    """Add sig into buf starting at time t0 (clipped at the end of buf)."""
    i0 = int(round(t0 * SR))
    if i0 < 0 or i0 >= len(buf):
        return buf
    m = min(len(sig), len(buf) - i0)
    buf[i0:i0 + m] += sig[:m]
    return buf


def add_wrap(buf, t0, sig):
    """Add sig into a periodic buffer at time t0, wrapping past the end."""
    n = len(buf)
    idx = (int(round(t0 * SR)) + np.arange(len(sig))) % n
    buf[idx] += sig
    return buf


def periodic_noise(n, seed, shape):
    """White noise shaped in frequency; periodic over n samples, so it loops seamlessly."""
    f = np.fft.rfftfreq(n, 1.0 / SR)
    spec = np.fft.rfft(rng(seed).standard_normal(n)) * shape(f)
    y = np.fft.irfft(spec, n)
    return y / (np.std(y) + 1e-12)


# ---------------------------------------------------------------- plucked and struck


def ks(freq, n, t60=2.5, bright=0.4, seed=1):
    """Karplus-Strong string: comb IIR with a two-tap averaging low-pass in the loop."""
    period = SR / freq
    N = max(2, int(round(period - 0.5)))
    g = 10.0 ** (-3.0 / (t60 * freq))
    a = np.zeros(N + 2)
    a[0] = 1.0
    a[N] = -0.5 * g
    a[N + 1] = -0.5 * g
    x = np.zeros(n)
    exc = sg.lfilter([1.0 - bright], [1.0, -bright], white(N, seed))
    x[:N] = exc
    y = sg.lfilter([1.0], a, x)
    y -= y.mean()
    return peak_norm(y)


def oud(freq, dur, seed=1, **_):
    """Oud: plucked string with a plectrum attack and a wooden body (three body resonances)."""
    n = nsamp(dur + 1.6)
    dry = ks(freq, n, t60=3.2, bright=0.3, seed=seed)
    body = res(dry, 105.0, 14) + 0.6 * res(dry, 205.0, 12) + 0.35 * res(dry, 370.0, 10)
    return peak_norm(dry + 0.45 * peak_norm(body), 0.85) * env(n, a=0.002, d=2.0, s=1.0, r=0.6)


def harp(freq, dur, seed=3, **_):
    """Qanun or harp: two slightly detuned strings, bright, long ring."""
    n = nsamp(dur + 1.5)
    a = ks(freq, n, t60=3.4, bright=0.55, seed=seed)
    b = ks(freq * 1.002, n, t60=3.4, bright=0.55, seed=seed + 5)
    return peak_norm(0.6 * a + 0.4 * b, 0.8) * env(n, a=0.002, d=3.0, s=1.0, r=0.5)


def ney(freq, dur, seed=2, **_):
    """Ney flute: vibrato, breath noise, octave overblow in the partials."""
    n = nsamp(dur + 0.5)
    t = tvec(n)
    vib = 1.0 + 0.007 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - 0.25) / 0.5, 0.0, 1.0)
    ph = 2.0 * np.pi * np.cumsum(freq * vib) / SR
    tone = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.14 * np.sin(3 * ph) + 0.06 * np.sin(4 * ph)
    breath = bp(white(n, seed), freq * 1.6, min(freq * 5.0, 12000.0)) * (0.35 + 0.15 * np.sin(2 * np.pi * 5.2 * t))
    e = env(n, a=0.14, d=0.5, s=0.92, r=0.22)
    return peak_norm(0.9 * tone + 0.4 * breath, 0.8) * e


def dum(freq=None, dur=0.0, seed=4, pitch=92.0, **_):
    """Frame drum or darbuka low stroke: falling pitch, skin slap."""
    n = nsamp(0.6)
    body = sweep(n, pitch * 1.9, pitch, 0.02) * decay(n, 0.45)
    skin = burst(n, seed, 900, 3500, 0.02) * 0.4
    return peak_norm(body + skin, 0.9)


def tek(freq=None, dur=0.0, seed=5, **_):
    """Darbuka tek: higher, rim stroke."""
    n = nsamp(0.35)
    body = np.sin(2 * np.pi * 330 * tvec(n)) * decay(n, 0.14) * 0.8
    return peak_norm(body + burst(n, seed, 1800, 5000, 0.05) * 0.6, 0.85)


def ka(freq=None, dur=0.0, seed=6, **_):
    """Darbuka ka: sharp bright slap."""
    n = nsamp(0.2)
    body = np.sin(2 * np.pi * 1250 * tvec(n)) * decay(n, 0.03) * 0.5
    return peak_norm(body + burst(n, seed, 3500, 7000, 0.02) * 0.8, 0.7)


def riq(freq=None, dur=0.0, seed=7, **_):
    """Riq (tambourine): short jingle hits over a metallic ring."""
    n = nsamp(0.7)
    t = tvec(n)
    out = np.zeros(n)
    r = rng(seed)
    for k in range(5):
        seg = nsamp(0.09)
        add_at(out, k * 0.075 + r.uniform(0, 0.01), burst(seg, seed + k, 5500, 11000, 0.05))
    metal = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((3900, 0.25), (5230, 0.2), (7010, 0.12)))
    return peak_norm(out + 0.5 * metal * decay(n, 0.25), 0.8)


TAB = 4096


def saw_table(K):
    """One period of a band-limited saw with K harmonics, for fast table lookup."""
    x = np.arange(TAB) / TAB
    tab = sum(np.sin(2 * np.pi * k * x) / k for k in range(1, max(K, 1) + 1))
    return tab / np.max(np.abs(tab))


def table_read(tab, cyc):
    """Linear-interpolated lookup of a wavetable at phase cyc (in cycles)."""
    p = (cyc % 1.0) * len(tab)
    i0 = p.astype(np.int64)
    fr = p - i0
    i1 = (i0 + 1) % len(tab)
    return tab[i0] * (1.0 - fr) + tab[i1] * fr


def low(freq, dur, seed=8, cutoff=420.0, fade=True, **_):
    """Low strings: five detuned saws with a slow bow attack and a low-pass.
    fade=False for pads that run into the next note or across a loop seam (no swell, no dip)."""
    n = nsamp(dur + 0.9) if fade else nsamp(dur)
    t = tvec(n)
    tab = saw_table(int(min(11, cutoff * 1.6 / freq)))
    out = np.zeros(n)
    for det in (-11, -4, 0, 4, 11):
        out += table_read(tab, freq * 2.0 ** (det / 1200.0) * t)
    out = lp(out, cutoff, 2)
    e = env(n, a=0.5, d=0.6, s=0.9, r=0.8) if fade else np.ones(n)
    return peak_norm(out, 0.8) * e


def choir(freq, dur, seed=9, fade=True, **_):
    """Choir pad: a saw-like source through three vowel formants (ah). fade=False for loop-length pads."""
    n = nsamp(dur + 1.0) if fade else nsamp(dur)
    t = tvec(n)
    vib = 1.0 + 0.004 * np.sin(2 * np.pi * 5.0 * t)
    src = table_read(saw_table(int(min(24, 4000 / freq))), np.cumsum(freq * vib) / SR)
    out = bp(src, 630, 830) + 0.55 * bp(src, 1000, 1200) + 0.25 * bp(src, 2300, 2600)
    e = env(n, a=0.7, d=0.6, s=0.85, r=0.6) if fade else np.ones(n)
    return peak_norm(out, 0.7) * e


def drone(freq, dur, seed=10, fade=True, **_):
    """Deep drone: near-unison sines with a slow swell. fade=False for drones that fill a whole loop."""
    if fade:
        n = nsamp(dur + 0.5)
        snap = lambda f: f
    else:
        # loop-length drone: every partial is snapped to whole cycles per loop, so it joins seamlessly
        n = nsamp(dur)
        snap = lambda f: round(f * dur) / dur
    t = tvec(n)
    tone = sum(np.sin(2 * np.pi * snap(f) * t) for f in (freq, freq + 0.35, freq - 0.3))
    tone = tone + 0.5 * np.sin(2 * np.pi * snap(1.5 * freq) * t) + 0.25 * np.sin(2 * np.pi * snap(2.0 * freq) * t)
    cyc = max(1, round(0.09 * dur)) / dur if not fade else 0.09
    lfo = 0.85 + 0.15 * np.sin(2 * np.pi * cyc * t + seed)
    e = env(n, a=2.0, d=1.0, s=1.0, r=0.5) if fade else np.ones(n)
    return peak_norm(tone * lfo, 0.7) * e


BELL = [(1.0, 1.0, 1.0), (2.0, 0.45, 0.7), (2.76, 0.35, 0.5), (5.4, 0.2, 0.3), (8.93, 0.1, 0.15)]
STONE = [(1.0, 1.0, 1.0), (2.32, 0.55, 0.55), (4.25, 0.3, 0.35), (6.63, 0.12, 0.2)]
METAL = [(1.0, 1.0, 1.0), (2.76, 0.6, 0.6), (5.4, 0.35, 0.4), (8.1, 0.15, 0.2)]


def bell(freq, dur=0.0, seed=11, t60=3.5, spec=None, **_):
    """Inharmonic bell or stone chime: partials with their own decays and a strike."""
    spec = BELL if spec is None else spec
    n = nsamp(dur + 0.6 * t60)
    t = tvec(n)
    out = np.zeros(n)
    for ratio, amp, f60 in spec:
        if freq * ratio < NYQ * 0.95:
            out += amp * np.sin(2 * np.pi * freq * ratio * t) * decay(n, t60 * f60)
    out += 0.3 * burst(n, seed, 2000, 6000, 0.01)
    return peak_norm(out, 0.8)


def stab(freq, dur=0.25, seed=12, **_):
    """Brass-like stab: saw with a filter that opens fast and closes."""
    n = nsamp(dur + 0.4)
    t = tvec(n)
    ph = 2.0 * np.pi * freq * t
    kmax = int(min(16, 6000 / freq))
    src = sum(np.sin(k * ph) / k for k in range(1, kmax + 1))
    m = np.exp(-t * 9.0)
    out = lp(src, 520, 2) * (1.0 - m) + lp(src, 2400, 2) * m
    return peak_norm(out, 0.8) * env(n, a=0.012, d=0.25, s=0.55, r=0.1)


INSTRUMENTS = {
    "oud": oud, "harp": harp, "ney": ney, "dum": dum, "tek": tek, "ka": ka, "riq": riq,
    "low": low, "choir": choir, "drone": drone, "bell": bell, "stab": stab,
}


# ---------------------------------------------------------------- reverb and limiter


def stone_ir(seed, t60=2.5, sec=2.5):
    """Stone-hall impulse response: long low tail, shorter highs, sparse early reflections."""
    n = nsamp(sec)
    r = rng(seed)
    x = r.standard_normal(n)
    b_lo, a_lo = sg.butter(2, 1400 / NYQ, btype="low")
    b_hi, a_hi = sg.butter(2, 1400 / NYQ, btype="high")
    low_part = sg.lfilter(b_lo, a_lo, x) * decay(n, t60)
    high_part = sg.lfilter(b_hi, a_hi, x) * decay(n, 1.1)
    ir = low_part + 0.7 * high_part
    for _ in range(16):
        pos = int(r.uniform(0.006, 0.09) * SR)
        ir[pos] += r.choice([-1.0, 1.0]) * r.uniform(0.5, 1.0) * 30.0
    ir /= np.sqrt(np.sum(ir ** 2))
    return ir


def circ_conv(x, ir, L):
    """Circular convolution: the reverb tail wraps to the start, so a loop stays seamless."""
    return np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)


def lin_conv(x, ir):
    return sg.fftconvolve(x, ir)[: len(x) + len(ir) - 1]


def soft_limit(x):
    """Soft clip near -1 dBFS: linear for small levels, never above the ceiling."""
    return CEIL * np.tanh(x / CEIL)


# ---------------------------------------------------------------- sound effects (mono)


def sfx_step(seed=1, k=0, **_):
    """Boot on sand-covered stone: thump and grit."""
    n = nsamp(0.28)
    body = sweep(n, 120 + 10 * k, 52, 0.035) * decay(n, 0.12)
    return peak_norm(body + 0.45 * burst(n, seed, 1200, 4500, 0.04), 0.9)


def sfx_swing(seed=21, **_):
    """Torch whoosh with fire flutter."""
    n = nsamp(0.5)
    t = tvec(n)
    w1 = np.clip(1.0 - t / 0.25, 0.0, 1.0)
    w2 = np.clip(1.0 - np.abs(t - 0.25) / 0.25, 0.0, 1.0)
    w3 = np.clip((t - 0.25) / 0.25, 0.0, 1.0)
    s = (bp(white(n, seed), 300, 1000) * w1 + bp(white(n, seed + 1), 900, 2400) * w2
         + bp(white(n, seed + 2), 2000, 4500) * w3)
    flutter = 0.7 + 0.3 * np.sin(2 * np.pi * 22 * t) * np.sin(2 * np.pi * 7 * t)
    return peak_norm(s * flutter, 0.9) * env(n, a=0.08, d=0.3, s=0.3, r=0.15)


def sfx_hit(seed=22, **_):
    """Torch strikes a beast: thump, crack, ember spark."""
    n = nsamp(0.25)
    body = sweep(n, 170, 60, 0.03) * decay(n, 0.08)
    crack = burst(n, seed, 1800, 4000, 0.03) * 0.8
    spark = burst(n, seed + 1, 6000, 9000, 0.01) * 0.3
    return peak_norm(body + crack + spark, 0.9)


def voiced(n, ph, formants, seed):
    """Vowel-ish voice: harmonic source through parallel resonators, plus breath."""
    kmax = 12
    src = sum(np.sin(k * ph) / k for k in range(1, kmax + 1))
    out = sum(g * res(src, f, q) for f, g, q in formants)
    return peak_norm(out + 0.08 * bp(white(n, seed), 500, 3000), 0.8)


def sfx_hurt(seed=23, **_):
    """Explorer grunt of pain: falling voiced pitch."""
    n = nsamp(0.4)
    t = tvec(n)
    ph = 2.0 * np.pi * np.cumsum(260 - 70 * t / 0.4) / SR
    return voiced(n, ph, [(650, 1.0, 5), (1150, 0.6, 6)], seed) * env(n, a=0.02, d=0.2, s=0.6, r=0.1)


def sfx_die(seed=24, **_):
    """Explorer falls: long voiced fall and a low drone that fades."""
    n = nsamp(1.4)
    t = tvec(n)
    ph = 2.0 * np.pi * np.cumsum(240 - 150 * (t / 1.4) ** 0.7) / SR
    v = voiced(n, ph, [(500, 1.0, 4), (1000, 0.5, 5)], seed) * env(n, a=0.02, d=0.6, s=0.4, r=0.5)
    return peak_norm(v + 0.5 * np.sin(2 * np.pi * 60 * t) * env(n, a=0.01, d=1.0, s=0.2, r=0.8), 0.85)


def sfx_fire_loop(seed=25, sec=3.0, **_):
    """Brazier crackle, seamless: periodic roar plus crackles placed on the loop."""
    n = nsamp(sec)
    t = tvec(n)
    roar = periodic_noise(n, seed, lambda f: np.where(f > 20, 1.0 / np.maximum(f, 20.0), 0.0) * np.exp(-f / 2500.0))
    flick = 1.0 + 0.25 * np.sin(2 * np.pi * t / sec) + 0.15 * np.sin(2 * np.pi * 2 * t / sec + 1.3)
    crackle = np.zeros(n)
    r = rng(seed + 1)
    for _ in range(170):
        t0 = r.uniform(0, sec)
        m = nsamp(r.uniform(0.002, 0.012))
        click = white(m, int(r.integers(1, 10 ** 6))) * np.exp(-tvec(m) * r.uniform(300, 900))
        add_wrap(crackle, t0, click * r.uniform(0.3, 1.0))
    return peak_norm(roar * flick * 0.6 + crackle * 0.9, 0.9)


def sfx_ignite(seed=26, **_):
    """Brazier bursts into flame: pop, whoosh, then the roar comes up."""
    n = nsamp(0.9)
    t = tvec(n)
    pop = burst(n, seed, 1000, 4000, 0.02) * 1.5
    whoosh = hp(white(n, seed + 1), 800) * env(n, a=0.05, d=0.3, s=0.6, r=0.4) * 0.6
    roar = lp(white(n, seed + 2), 1800) * (1 - np.exp(-t * 6.0)) * 0.5
    return peak_norm(pop + whoosh + roar, 0.9)


def sfx_hiss(seed=27, **_):
    """Cobra warning: rising sibilant hiss with a flutter."""
    n = nsamp(0.7)
    t = tvec(n)
    sib = bp(white(n, seed), 5000, 9000) * (0.4 + 0.6 * np.sin(np.pi * 30 * t) ** 2)
    chirp = np.sin(2 * np.pi * np.cumsum(4000 + 2000 * t / 0.7) / SR) * 0.1
    return peak_norm(sib + chirp, 0.85) * env(n, a=0.2, d=0.2, s=0.9, r=0.2)


def sfx_bite(seed=28, **_):
    """Cobra strike: thump and a sharp snap."""
    n = nsamp(0.3)
    body = sweep(n, 200, 70, 0.02) * decay(n, 0.06)
    snap = burst(n, seed, 1500, 4000, 0.02) * 0.9
    return peak_norm(body + snap, 0.9)


def _clicks(n, seed, count, f1, f2, t60, times):
    out = np.zeros(n)
    r = rng(seed)
    for t0 in times:
        m = nsamp(0.012)
        add_at(out, t0, burst(m, int(r.integers(1, 10 ** 6)), f1, f2, t60) * r.uniform(0.5, 1.0))
    return out


def sfx_scuttle(seed=29, **_):
    """Scarab legs: a quick irregular rattle of ticks."""
    r = rng(seed)
    times = np.sort(r.uniform(0.0, 0.42, 9))
    return peak_norm(_clicks(nsamp(0.5), seed, 9, 3000, 6000, 0.004, times), 0.85)


def sfx_chitter(seed=30, **_):
    """Scarab chitter: a fast trill of high clicks."""
    times = [0.04 * k for k in range(14)]
    out = np.zeros(nsamp(0.6))
    for k, t0 in enumerate(times):
        f1, f2 = (4000, 6500) if k % 2 == 0 else (3000, 5000)
        add_at(out, t0, burst(nsamp(0.012), seed + k, f1, f2, 0.004))
    return peak_norm(out, 0.85)


def sfx_squash(seed=31, **_):
    """Squelch under a foot: wet low noise with pops."""
    n = nsamp(0.35)
    t = tvec(n)
    squelch = lp(white(n, seed), 700) * np.exp(-t * 9.0)
    pops = burst(n, seed + 1, 300, 900, 0.02) * 0.6
    return peak_norm(squelch + pops, 0.9)


def sfx_jar(seed=32, **_):
    """Clay jar breaks: shards hitting the floor and a short ceramic ring."""
    n = nsamp(0.7)
    out = np.zeros(n)
    for k, t0 in enumerate((0.0, 0.05, 0.12, 0.3, 0.42)):
        add_at(out, t0, burst(nsamp(0.08), seed + k, 3000, 9000, 0.03) * (1.0 - 0.15 * k))
    t = tvec(n)
    ring = np.sin(2 * np.pi * 1800 * t) * decay(n, 0.15) * 0.5 + np.sin(2 * np.pi * 2700 * t) * decay(n, 0.1) * 0.3
    return peak_norm(out + ring, 0.85)


def sfx_coin(seed=33, **_):
    """Golden scarab found: bright gold ping."""
    return bell(mtof(86), dur=0.0, seed=seed, t60=1.6)


def sfx_heart(seed=34, **_):
    """Heart jar: two warm soft notes rising."""
    n = nsamp(0.7)
    out = np.zeros(n)
    for f, t0 in ((659.26, 0.0), (880.0, 0.2)):
        m = nsamp(0.5)
        tt = tvec(m)
        out_note = (np.sin(2 * np.pi * f * tt) + 0.2 * np.sin(4 * np.pi * f * tt)) * decay(m, 0.8)
        add_at(out, t0, out_note)
    return peak_norm(out, 0.7)


def sfx_pick(seed=35, **_):
    """Pick-up: a small rising arpeggio."""
    n = nsamp(0.3)
    out = np.zeros(n)
    for f, t0 in ((523.25, 0.0), (659.26, 0.06), (784.0, 0.12)):
        m = nsamp(0.2)
        add_at(out, t0, np.sin(2 * np.pi * f * tvec(m)) * decay(m, 0.2))
    return peak_norm(out, 0.7)


def sfx_swap(seed=36, **_):
    """Two stone tiles slide: two soft taps."""
    n = nsamp(0.25)
    out = np.zeros(n)
    add_at(out, 0.0, burst(nsamp(0.04), seed, 300, 1200, 0.02))
    add_at(out, 0.1, burst(nsamp(0.04), seed + 1, 300, 1200, 0.02) * 0.8)
    return peak_norm(out, 0.7)


def sfx_reject(seed=37, **_):
    """Refused: a low buzz that drops in pitch."""
    n = nsamp(0.35)
    t = tvec(n)
    f = 130 - 35 * t / 0.35
    ph = 2 * np.pi * np.cumsum(f) / SR
    buzz = np.tanh(3 * np.sin(ph)) + 0.5 * np.tanh(3 * np.sin(ph * 1.06))
    return peak_norm(buzz, 0.75) * decay(n, 0.3)


def sfx_match(seed=40, k=1, **_):
    """Chain step k (1..5): rising stone chime, one note higher each time."""
    freq = mtof(62 + [0, 1, 4, 5, 7][min(max(k, 1), 5) - 1])
    return bell(freq, dur=0.0, seed=seed + k, t60=1.6, spec=STONE)


def sfx_special(seed=41, **_):
    """Sun stone: shimmering chimes with an airy sweep."""
    n = nsamp(1.6)
    t = tvec(n)
    out = np.zeros(n)
    for f, t0 in ((523.25, 0.0), (784.0, 0.15), (1046.5, 0.3)):
        add_at(out, t0, bell(f, dur=0.0, seed=seed, t60=2.0))
    air = hp(white(n, seed), 6000) * env(n, a=0.5, d=0.5, s=0.4, r=0.6) * 0.25
    return peak_norm(out + air, 0.8)


def sfx_gong(seed=42, sec=4.0, f=95.0, **_):
    """Gong: inharmonic partials with a long ring and a soft strike."""
    n = nsamp(sec)
    t = tvec(n)
    spec = [(1.0, 1.0, 1.0), (1.46, 0.7, 0.8), (2.0, 0.5, 0.6), (2.63, 0.4, 0.45), (3.4, 0.3, 0.35), (4.8, 0.2, 0.25)]
    out = sum(a * np.sin(2 * np.pi * f * r_ * t) * decay(n, 4.5 * f60) for r_, a, f60 in spec)
    return peak_norm(out + 0.6 * burst(n, seed, 600, 4000, 0.02), 0.85)


def sfx_seal(seed=43, **_):
    """Big gold seal broken: gong, choir chord and sparkle."""
    n = nsamp(2.5)
    out = sfx_gong(seed=seed, sec=2.5, f=110.0)
    chord = np.zeros(n)
    for f in (146.83, 220.0, 293.66):
        add_at(chord, 0.0, choir(f, 1.5, seed=seed))
    sparkle = np.zeros(n)
    for k, f in enumerate((1046.5, 1318.5, 1568.0)):
        add_at(sparkle, 0.2 + 0.25 * k, bell(f, dur=0.0, seed=seed + k, t60=1.6))
    tot = np.zeros(n)
    tot[: len(out)] += out
    return peak_norm(tot * 0.9 + chord * 0.5 + sparkle * 0.5, 0.9)


def sfx_rumble(seed=44, **_):
    """Stone walls move: deep rumble, grinding and a slow swell."""
    n = nsamp(3.0)
    t = tvec(n)
    deep = sum(np.sin(2 * np.pi * f * t) for f in (32.0, 41.0, 49.0)) * (0.7 + 0.3 * np.sin(2 * np.pi * 3 * t))
    grind = lp(white(n, seed), 180) * 0.9 + bp(white(n, seed + 1), 300, 900) * 0.3 * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t))
    e = env(n, a=0.8, d=1.0, s=0.8, r=0.8)
    return peak_norm(deep * 0.6 + grind, 0.85) * e


def sfx_door(seed=45, **_):
    """Heavy stone slides: long grind and a thud at the end."""
    n = nsamp(2.0)
    t = tvec(n)
    grind = bp(white(n, seed), 180, 700) * env(n, a=0.3, d=0.8, s=0.7, r=0.5) * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * t))
    thud_t = 1.7
    thud = np.zeros(n)
    add_at(thud, thud_t, sweep(nsamp(0.4), 80, 40, 0.05) * decay(nsamp(0.4), 0.2))
    return peak_norm(grind + thud, 0.85)


def sfx_spike(seed=46, **_):
    """Metal spike rises from the floor and clinks at the top."""
    n = nsamp(0.7)
    t = tvec(n)
    f = 400 + 1400 * np.clip(t / 0.5, 0, 1)
    sq = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f) / SR))
    rise = bp(sq + 0.4 * white(n, seed), 600, 3000) * np.clip(t / 0.5, 0, 1)
    clink = np.zeros(n)
    add_at(clink, 0.5, bell(1500.0, dur=0.0, seed=seed, t60=0.6, spec=METAL))
    return peak_norm(rise * 0.8 + clink, 0.85)


def sfx_jump(seed=47, **_):
    """Jump: short upward whoosh and a light tone."""
    n = nsamp(0.2)
    t = tvec(n)
    whoosh = hp(white(n, seed), 900) * np.clip(t / 0.2, 0, 1) * decay(n, 0.12)
    tone = np.sin(2 * np.pi * np.cumsum(260 + 260 * t / 0.2) / SR) * 0.3
    return peak_norm(whoosh + tone, 0.75)


def sfx_land(seed=48, **_):
    """Landing: thud and dust."""
    n = nsamp(0.25)
    thud = sweep(n, 90, 45, 0.03) * decay(n, 0.1)
    dust = burst(n, seed, 400, 2000, 0.05) * 0.5
    return peak_norm(thud + dust, 0.9)


def sfx_boulder_loop(seed=49, sec=3.0, **_):
    """Rolling thunder, seamless: periodic low rumble with bumps placed on the loop."""
    n = nsamp(sec)
    t = tvec(n)
    rumble = periodic_noise(n, seed, lambda f: (f < 140.0).astype(float))
    bumps = np.zeros(n)
    r = rng(seed + 1)
    for t0 in (0.2, 1.1, 2.0):
        m = nsamp(0.9)
        add_wrap(bumps, t0 + r.uniform(-0.05, 0.05), sweep(m, 70, 38, 0.2) * decay(m, 0.6))
    gain = 0.7 + 0.3 * np.sin(2 * np.pi * t / sec)
    return peak_norm(rumble * gain + 0.9 * bumps, 0.9)


def sfx_crash(seed=50, **_):
    """Boulder smashes: thump, low body and debris."""
    n = nsamp(1.2)
    out = sweep(n, 90, 35, 0.1) * decay(n, 0.3)
    out += lp(white(n, seed), 500) * decay(n, 0.3) * 0.8
    for k, t0 in enumerate((0.05, 0.2, 0.45, 0.7)):
        add_at(out, t0, burst(nsamp(0.1), seed + k, 1500, 6000, 0.05) * 0.5)
    return peak_norm(out, 0.9)


def sfx_wind_loop(seed=51, sec=6.0, **_):
    """Desert wind, seamless: periodic band noise with slow gusts that repeat each loop."""
    n = nsamp(sec)
    t = tvec(n)
    body = periodic_noise(n, seed, lambda f: ((f > 150) & (f < 2600)) * np.maximum(f, 1.0) ** -0.5)
    gust = 0.55 + 0.3 * np.sin(2 * np.pi * t / sec) + 0.15 * np.sin(2 * np.pi * 3 * t / sec + 0.4)
    whistle = periodic_noise(n, seed + 1, lambda f: np.exp(-((f - 900.0) / 120.0) ** 2))
    return peak_norm(body * gust + 0.25 * whistle * (0.5 + 0.5 * np.sin(2 * np.pi * 2 * t / sec)), 0.85)


def sfx_mummy(seed=52, base=160.0, **_):
    """Friendly mummy murmur 'mm-hm?' by formant synthesis: nasal mm, then a rising hm."""
    n = nsamp(0.95)
    t = tvec(n)
    f0 = base * (1.0 + 0.25 * np.clip((t - 0.3) / 0.5, 0.0, 1.0) ** 1.5 - 0.02 * np.sin(2 * np.pi * 4 * t))
    ph = 2.0 * np.pi * np.cumsum(f0) / SR
    src = sum(np.sin(k * ph) / k ** 1.2 for k in range(1, int(4000 / base)))
    mm = res(src, 280, 7) + 0.5 * res(src, 900, 8)
    hm = res(src, 480, 5) + 0.7 * res(src, 1400, 7)
    g1 = np.clip(t / 0.05, 0, 1) * np.clip((0.36 - t) / 0.05, 0, 1)
    g2 = np.clip((t - 0.4) / 0.05, 0, 1) * np.clip((0.92 - t) / 0.12, 0, 1)
    y = mm * g1 + 0.8 * hm * g2
    return peak_norm(lp(y, 2200, 2), 0.7)


def sfx_click(seed=53, **_):
    """UI click: a tiny transient."""
    n = nsamp(0.012)
    return peak_norm(burst(n, seed, 1500, 6000, 0.004) + 0.5 * np.sin(2 * np.pi * 2000 * tvec(n)) * decay(n, 0.004), 0.7)


def sfx_tick(seed=54, **_):
    """UI tick: a very short high tone."""
    n = nsamp(0.006)
    return peak_norm(np.sin(2 * np.pi * 3000 * tvec(n)) * decay(n, 0.002), 0.7)


EFFECTS = {
    "step": sfx_step, "swing": sfx_swing, "hit": sfx_hit, "hurt": sfx_hurt, "die": sfx_die,
    "fire_loop": sfx_fire_loop, "ignite": sfx_ignite, "hiss": sfx_hiss, "bite": sfx_bite,
    "scuttle": sfx_scuttle, "chitter": sfx_chitter, "squash": sfx_squash, "jar": sfx_jar,
    "coin": sfx_coin, "heart": sfx_heart, "pick": sfx_pick, "swap": sfx_swap, "reject": sfx_reject,
    "match": sfx_match, "special": sfx_special, "seal": sfx_seal, "rumble": sfx_rumble,
    "door": sfx_door, "spike": sfx_spike, "jump": sfx_jump, "land": sfx_land,
    "boulder_loop": sfx_boulder_loop, "crash": sfx_crash, "wind_loop": sfx_wind_loop,
    "mummy": sfx_mummy, "click": sfx_click, "tick": sfx_tick, "gong": sfx_gong,
}
