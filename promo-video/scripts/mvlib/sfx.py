"""Sound kit for promo videos: voice placement, synthesized SFX, music primitives, ducking, mixdown.

Everything is generated in numpy (no samples, no licensing). Mono float32 buffers at SR, placed with add().
"""
import os, math, wave
import numpy as np
from scipy.signal import lfilter, butter, sosfilt, resample_poly
from .core import WORK

SR = 48000
rng = np.random.default_rng(21)


def buf(end, extra=0.0):
    return np.zeros(int((end + extra) * SR), np.float32)


def read_wav(p):
    with wave.open(p) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2: x = x.reshape(-1, 2).mean(1)
    g = math.gcd(sr, SR)
    return resample_poly(x, SR // g, sr // g).astype(np.float32)


def add(buf, sig, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf) or i + len(sig) <= 0: return
    if i < 0: sig = sig[-i:]; i = 0
    sig = sig[: len(buf) - i]
    buf[i:i + len(sig)] += sig * gain


def env(n, tau): return np.exp(-np.arange(n) / (tau * SR))
def lp(x, fc, o=2): return sosfilt(butter(o, fc, "low", fs=SR, output="sos"), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, "high", fs=SR, output="sos"), x)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
def midi(m): return 440 * 2 ** ((m - 69) / 12)


# ---------------------------------------------------------------- SFX
def s_pop(f0=700, f1=320, d=0.09):
    n = int(d * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt / 0.02)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.025) * np.minimum(1, tt / 0.002)).astype(np.float32)


def s_tap():
    n = int(0.05 * SR)
    return (0.5 * hp(rng.standard_normal(n), 2500) * env(n, 0.004) + 0.5 * np.sin(2 * np.pi * 1900 * np.arange(n) / SR) * env(n, 0.012)).astype(np.float32)


def s_ding(notes=(1318.5, 1975.5), gap=0.09, d=1.0):
    out = np.zeros(int((d + gap * len(notes)) * SR), np.float32)
    for k, f in enumerate(notes):
        m = int(d * SR); tt = np.arange(m) / SR
        s = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt) * env(m, 0.08)) * env(m, 0.28) * np.minimum(1, tt / 0.003)
        i = int(k * gap * SR); out[i:i + m] += s
    return out * 0.6


def s_msg(f):
    """short message 'ping' (generic, not any app's sound)"""
    m = int(0.25 * SR); tt = np.arange(m) / SR
    s = np.sin(2 * np.pi * f * tt) * env(m, 0.06) + 0.5 * np.sin(2 * np.pi * f * 1.5 * tt) * env(m, 0.04)
    return (s * np.minimum(1, tt / 0.002)).astype(np.float32) * 0.6


def s_whoosh(d=0.55, lo=300, hi=3500, peak=0.55):
    n = int(d * SR); noise = rng.standard_normal(n)
    bands = np.geomspace(lo, hi, 7); out = np.zeros(n); pos = np.linspace(0, 1, n); c = np.sin(np.pi * pos)
    for k in range(6):
        out += bp(noise, bands[k], bands[k + 1]) * np.clip(1 - np.abs(c * 5 - k) / 1.5, 0, 1)
    e = np.sin(np.pi * np.clip(pos / peak, 0, 1) / 2) ** 2 * np.where(pos > peak, np.cos(np.pi / 2 * (pos - peak) / (1 - peak)) ** 2, 1)
    return (out * e / (np.abs(out).max() + 1e-9)).astype(np.float32)


def s_shimmer(base=1568, n_notes=6, step=0.05):
    ratios = [1, 5 / 4, 3 / 2, 2, 5 / 2, 3]
    out = np.zeros(int((n_notes * step + 1.2) * SR), np.float32)
    for k in range(n_notes):
        f = base * ratios[k % 6]; m = int(1.0 * SR); tt = np.arange(m) / SR
        out[int(k * step * SR):int(k * step * SR) + m] += np.sin(2 * np.pi * f * tt) * env(m, 0.22) * np.minimum(1, tt / 0.004) * (0.9 ** k)
    return out * 0.35


def s_impact(d=1.5):
    n = int(d * SR); tt = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-tt / 0.06)) / SR) * env(n, 0.35)
    x = boom + hp(rng.standard_normal(n), 1500) * env(n, 0.03) * 0.5 + lp(rng.standard_normal(n), 600) * env(n, 0.12) * 0.6
    return (np.tanh(x * 1.4) / 1.2).astype(np.float32)


def s_riser(d=1.2):
    n = int(d * SR); u = np.arange(n) / n; noise = rng.standard_normal(n); out = np.zeros(n)
    bands = np.geomspace(300, 9000, 9)
    for k in range(8): out += bp(noise, bands[k], bands[k + 1]) * np.clip(1 - np.abs(u * 8 - k) / 2.2, 0, 1)
    tone = np.sin(2 * np.pi * np.cumsum(200 + 900 * u ** 2) / SR) * 0.25
    return ((out / (np.abs(out).max() + 1e-9) + tone) * u ** 2.2).astype(np.float32)


def s_buzz(d=0.18):
    n = int(d * SR); tt = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * 160 * tt)) * 0.6 * (0.6 + 0.4 * np.sin(2 * np.pi * 30 * tt)) * np.sin(np.pi * tt / d)
    return lp(x, 800).astype(np.float32)


def s_pen(d=0.5):
    n = int(d * SR); tt = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 2500, 7000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * tt))) * np.sin(np.pi * tt / d)
    return (x * 0.6).astype(np.float32)


def ks(f, d=1.0, bright=0.5, g=0.996):
    n = int(d * SR); Ni = int(SR / f)
    x = np.zeros(n); x[:Ni] = lp(rng.uniform(-1, 1, Ni), 1500 + 5000 * bright, 1)
    a = np.zeros(Ni + 2); a[0] = 1; a[Ni] = -g / 2; a[Ni + 1] = -g / 2
    return (lfilter([1.0], a, x) * np.minimum(1, (n - np.arange(n)) / (0.05 * SR))).astype(np.float32)


def pad(freqs, d, cut=1800):
    n = int(d * SR); tt = np.arange(n) / SR; out = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            ff = f * 2 ** (det / 12); ph = rng.uniform(0, 6.28)
            out += np.sin(2 * np.pi * ff * tt + ph) + 0.3 * np.sin(4 * np.pi * ff * tt + ph) + 0.12 * np.sin(6 * np.pi * ff * tt)
    return lp(out * np.minimum(1, tt / 0.6) * np.minimum(1, (d - tt) / 0.8), cut).astype(np.float32)


def kick():
    m = int(0.35 * SR); tt = np.arange(m) / SR
    return (np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-tt / 0.035)) / SR) * env(m, 0.13) + hp(rng.standard_normal(m), 3000) * env(m, 0.004) * 0.25).astype(np.float32)


def clap():
    m = int(0.25 * SR); out = np.zeros(m)
    for k, dl in enumerate([0, 0.011, 0.022]):
        i = int(dl * SR); out[i:] += bp(rng.standard_normal(m - i), 900, 5000) * env(m - i, 0.012 if k < 2 else 0.08)
    return (out * 0.5).astype(np.float32)


def hat():
    m = int(0.05 * SR); return (hp(rng.standard_normal(m), 8000) * env(m, 0.012)).astype(np.float32)


# ---------------------------------------------------------------- music helpers
D_MAJOR = [(38, [50, 54, 57, 62]), (45, [49, 52, 57, 61]), (47, [50, 54, 59, 62]), (43, [50, 55, 59, 62])]  # D A Bm G
PLUCK_SCALE = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86]  # D major pentatonic-ish, for ascending pluck runs


def groove(out, t0, t1, prog=D_MAJOR, bpm=104, drums=True, gain=1.0):
    """Pads + kick/clap/hat + bass + 8th-note pluck arpeggio from t0 to t1, one chord per bar."""
    beat = 60 / bpm; bar = 4 * beat
    nb = int(math.ceil((t1 - t0) / bar))
    for b in range(nb):
        tb = t0 + b * bar
        root, tones = prog[b % len(prog)]
        add(out, pad([midi(x) for x in tones[:3]], bar + 0.8) * 0.035 * gain, tb)
        for q in range(4):
            tq = tb + q * beat
            if tq >= t1: break
            if drums:
                add(out, kick() * 0.45 * gain, tq)
                if q in (1, 3): add(out, clap() * 0.24 * gain, tq)
                add(out, hat() * 0.055 * gain, tq + beat / 2)
            m = int(beat * 0.9 * SR); tt = np.arange(m) / SR
            bass = np.sin(2 * np.pi * midi(root) * tt) + 0.3 * np.sin(4 * np.pi * midi(root) * tt)
            add(out, (bass * env(m, 0.3) * np.minimum(1, tt / 0.01)).astype(np.float32) * 0.15 * gain, tq)
        pat = [0, 2, 1, 3, 2, 1, 3, 2]
        for e in range(8):
            te = tb + e * beat / 2
            if te >= t1: break
            add(out, ks(midi(tones[pat[e]] + 12), 0.8, 0.4) * (0.08 if e % 2 == 0 else 0.055) * gain, te)


def tension(out, t0, t1, bpm=104, root=35):
    """Low drone + quarter-note pulse + accelerating hats: an anxious intro bed (resolve it with a riser)."""
    beat = 60 / bpm; d = t1 - t0
    add(out, lp(pad([midi(root), midi(root + 7), midi(root + 12)], d + 0.4), 600) * 0.05, t0)
    k = 0
    while k * beat / 2 < d - 0.1:
        add(out, hat() * (0.04 + 0.04 * (k * beat / 2) / d), t0 + k * beat / 2); k += 1
    for q in range(int(d / beat)):
        m = int(0.4 * SR); tt = np.arange(m) / SR
        add(out, (np.sin(2 * np.pi * midi(root) * tt) * env(m, 0.15)).astype(np.float32) * 0.12, t0 + q * beat)


def final_chord(out, t, notes=(38, 50, 54, 57, 62), arp=(62, 66, 69, 74)):
    add(out, pad([midi(x) for x in notes], 2.2) * 0.06, t)
    for k, m_ in enumerate(arp):
        add(out, ks(midi(m_ + 12), 1.6, 0.5) * 0.08, t + 0.05 + 0.07 * k)


# ---------------------------------------------------------------- voice + mix
def place_vo(tl, n):
    """Place every vo/<key>.wav at tl.PL[key]; band-limit and normalise to 0.9 peak."""
    vo = np.zeros(n, np.float32)
    for p, t in tl.PL.items():
        add(vo, read_wav(os.path.join(WORK, f"vo/{p}.wav")), t)
    vo = lp(hp(vo, 70), 12000).astype(np.float32)
    return vo * (0.9 / (np.abs(vo).max() + 1e-9))


def duck(mus, vo, depth=0.65):
    """Sidechain: pull music down by `depth` while the voice speaks (80 ms envelope)."""
    a = np.exp(-1 / (0.08 * SR))
    ev = lfilter([1 - a], [1, -a], np.abs(vo))
    return mus * (1 - depth * np.clip(ev / 0.06, 0, 1)).astype(np.float32)


def fade_tail(x, end, dur=1.0):
    tt = np.arange(len(x)) / SR
    return x * np.clip((end - tt) / dur, 0, 1)


def write_wav(path, mono):
    mix = np.tanh(mono * 1.1) / np.tanh(1.1)
    mix = mix / max(1.0, np.abs(mix).max() / 0.97)
    st = np.stack([mix, mix], 1)
    with wave.open(path, "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR)
        wv.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
    return path


def write_mixes(vo, fx, mus, music_gain=0.6):
    """out/audio_music.wav (voice + sfx + ducked music) and out/audio_nomusic.wav (voice + sfx)."""
    os.makedirs(os.path.join(WORK, "out"), exist_ok=True)
    mus = duck(mus[:len(vo)], vo)
    a = write_wav(os.path.join(WORK, "out/audio_music.wav"), vo + fx + mus * music_gain)
    b = write_wav(os.path.join(WORK, "out/audio_nomusic.wav"), vo + fx)
    print(a); print(b)


def levels(windows=None, tl=None):
    """Music vs voice+sfx RMS (dBFS). Default windows: each voice line (from tl), so silences don't skew it.
    Aim for music ~9-10 dB under the voice. (Music = mix - nomusic after soft clipping: approximate.)"""
    def rd(p):
        w = wave.open(p)
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float).reshape(-1, 2)[:, 0] / 32768
    a = rd(os.path.join(WORK, "out/audio_music.wav")); b = rd(os.path.join(WORK, "out/audio_nomusic.wav")); m = a - b
    db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
    if windows is None and tl is not None:
        windows = [(tl.GW(p, 0), tl.line_end(p), p) for p in tl.PL]
    for w in windows or []:
        s, e = w[0], w[1]
        i, j = int(s * SR), int(e * SR)
        lab = w[2] if len(w) > 2 else ""
        print(f"{lab:>4} {s:5.1f}-{e:5.1f}s  music {db(m[i:j]):6.1f} dB   voice+sfx {db(b[i:j]):6.1f} dB   gap {db(b[i:j]) - db(m[i:j]):5.1f} dB")
