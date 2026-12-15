"""Procedural music bed (no SFX) + VO ducking -> mix.wav.
make(dur, key='D', mode='minor', bpm=66, inst='piano', prog=None, seed=5, bright=1.0)
inst: piano | harp | musicbox | strings | synth | cello  (pads are always underneath)"""
import numpy as np, soundfile as sf
from scipy.signal import lfilter, butter, resample_poly
SR = 48000
NOTES = {'C': -9, 'C#': -8, 'Db': -8, 'D': -7, 'Eb': -6, 'E': -5, 'F': -4, 'F#': -3, 'Gb': -3, 'G': -2, 'Ab': -1, 'A': 0, 'Bb': 1, 'B': 2}
def lp(x, fc): b, a = butter(2, min(fc, SR / 2.2) / (SR / 2), 'low'); return lfilter(b, a, x)
def hp(x, fc): b, a = butter(2, fc / (SR / 2), 'high'); return lfilter(b, a, x)
def hz(semi_from_a4): return 440 * 2 ** (semi_from_a4 / 12)
def env(n, a, r):
    t = np.arange(n) / SR; d = n / SR
    return np.minimum(1, t / max(a, 1e-3)) * np.minimum(1, np.maximum(0, (d - t) / max(r, 1e-3)))

SCALE = {'minor': [0, 2, 3, 5, 7, 8, 10], 'major': [0, 2, 4, 5, 7, 9, 11], 'dorian': [0, 2, 3, 5, 7, 9, 10], 'lydian': [0, 2, 4, 6, 7, 9, 11]}
PROGS = {'minor': [[0, 5, 2, 6], [0, 3, 5, 4], [5, 6, 0, 0], [0, 6, 5, 6]], 'major': [[0, 4, 5, 3], [0, 5, 3, 4], [3, 0, 4, 5], [0, 3, 5, 4]],
         'dorian': [[0, 3, 0, 6], [0, 1, 3, 0]], 'lydian': [[0, 1, 0, 4], [0, 1, 5, 4]]}

def chord(deg, scale, root):
    return [root + scale[(deg + i) % 7] + 12 * ((deg + i) // 7) for i in (0, 2, 4)]

def make(dur, key='D', mode='minor', bpm=66, inst='piano', prog=None, seed=5, bright=1.0, vo='vo.wav', out='mix.wav', music_gain=0.32, swell=None):
    rng = np.random.default_rng(seed); N = int(SR * dur); M = np.zeros((2, N))
    def add(t0, s, g=1.0, pan=0.0):
        i = int(t0 * SR)
        if i < 0: s = s[-i:]; i = 0
        n = min(len(s), N - i)
        if n > 0: M[0, i:i + n] += s[:n] * g * (1 - pan); M[1, i:i + n] += s[:n] * g * (1 + pan)
    def pad(freqs, d, fc, breathe=0.0):
        n = int(d * SR); t = np.arange(n) / SR; s = np.zeros(n)
        for f in freqs:
            for det in (-0.004, 0, 0.004):
                ph = rng.uniform(0, 6.28)
                for h in range(1, 6): s += np.sin(2 * np.pi * f * (1 + det) * h * t + ph * h) / h ** 1.3
        if breathe: s *= 1 + breathe * np.sin(2 * np.pi * 0.2 * t)
        return lp(s, fc) * env(n, d * 0.3, d * 0.3) / 28
    def piano(f, d=2.2):
        n = int(d * SR); t = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1.6 + h)) / h for h in range(1, 7)) * (1 - np.exp(-t * 400))
        return lp(s, 3500 * bright) * 0.3
    def harp(f, d=2.5):  # Karplus-Strong pluck
        n = int(d * SR); per = max(2, int(SR / f)); buf = rng.uniform(-1, 1, per); out_ = np.zeros(n)
        for i in range(n):
            out_[i] = buf[i % per]; buf[i % per] = 0.5 * (buf[i % per] + buf[(i + 1) % per]) * 0.996
        return lp(out_, 4200 * bright) * 0.35 * env(n, 0.002, 0.4)
    def musicbox(f, d=2.0):
        n = int(d * SR); t = np.arange(n) / SR
        s = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 5) + 0.18 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 9)
        return s * (1 - np.exp(-t * 800)) * 0.22
    def bowed(f, d):
        n = int(d * SR); t = np.arange(n) / SR; vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.8)
        ph = np.cumsum(2 * np.pi * f * vib / SR)
        s = sum(np.sin(h * ph) / h ** 1.1 for h in range(1, 9))
        return lp(s, 2200 * bright) * env(n, min(0.9, d * 0.35), min(1.2, d * 0.4)) * 0.12
    def synth(f, d):
        n = int(d * SR); t = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * f * (1 + det) * h * t) / h for h in range(1, 12) for det in (-0.003, 0.003))
        return lp(s, 1400 * bright) * env(n, 0.6, 1.0) * 0.06
    scale = SCALE[mode]; root = NOTES[key] - 24  # root around octave 2
    progs = PROGS[mode]; prg = prog or progs[seed % len(progs)]
    beat = 60 / bpm; bar = 4 * beat
    # three sections: sparse -> fuller -> fullest (+ optional swell time)
    cuts = [0, dur * 0.25, dur * 0.55, dur]
    t = 0.0; i = 0
    while t < dur - 0.3:
        sec = 0 if t < cuts[1] else 1 if t < cuts[2] else 2
        degs = chord(prg[i % len(prg)], scale, root + 12)
        fr = [hz(x) for x in degs]; d = min(bar * 1.25, dur - t + 0.6)
        add(t, pad(fr, d, (700, 1000, 1500)[sec] * bright, 0.08), 1.0, -0.2); add(t, pad(fr, d, (900, 1300, 1900)[sec] * bright), 0.45, 0.25)
        add(t, np.sin(2 * np.pi * hz(degs[0] - 12) * np.arange(int(d * SR)) / SR) * env(int(d * SR), 0.8, 0.8) * 0.10, 1.0)
        top = [x + 24 for x in degs] + [degs[1] + 36]
        if inst in ('piano', 'harp', 'musicbox'):
            fn = dict(piano=piano, harp=harp, musicbox=musicbox)[inst]
            pat = [0, 1, 2, 3, 2, 1, 2, 0] if sec else [0, 2, 1, 3]
            step = bar / len(pat)
            for j, q in enumerate(pat):
                tt = t + j * step + rng.uniform(-0.01, 0.015)
                if tt < dur - 0.5: add(tt, fn(hz(top[q % len(top)] - (12 if inst == 'piano' else 0))), (0.07, 0.10, 0.12)[sec], (q - 1.5) * 0.3)
        elif inst in ('strings', 'cello'):
            line = [top[2] - 12, top[1] - 12, top[0], top[1] - 12] if inst == 'strings' else [degs[0], degs[2] - 12, degs[1], degs[0]]
            for j in range(2):
                add(t + j * bar / 2, bowed(hz(line[(i * 2 + j) % 4]), bar / 2 + 0.6), (0.6, 0.9, 1.1)[sec], 0.15 * (-1) ** j)
        elif inst == 'synth':
            add(t, synth(hz(top[i % 3] - 12), bar), (0.6, 0.9, 1.0)[sec])
        t += bar; i += 1
    mL, mR = M / np.max(np.abs(M))
    tt = np.arange(N) / SR
    vo_, vsr = sf.read(vo); vo_ = hp(resample_poly(vo_, SR, vsr), 80); vo_ = vo_ / np.max(np.abs(vo_)) * 0.9
    v = np.zeros(N); v[:min(N, len(vo_))] = vo_[:N]
    venv = np.sqrt(lfilter([0.0005], [1, -0.9995], v ** 2)); duck = 1 - 0.5 * np.clip(venv / 0.05, 0, 1)
    fade = np.minimum(1, tt / 0.4) * np.minimum(1, (dur - tt) / 2.0)
    L_ = v * 0.95 + mL * music_gain * duck * fade; R_ = v * 0.95 + mR * music_gain * duck * fade
    pk = max(np.abs(L_).max(), np.abs(R_).max())
    sf.write(out, np.stack([L_, R_], 1).astype(np.float32) / pk * 0.93, SR); print('mix ok', inst, key, mode, bpm)
