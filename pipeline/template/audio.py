"""Music bed (no SFX) + VO with ducking -> mix.wav"""
import numpy as np, soundfile as sf
from scipy.signal import lfilter, butter, resample_poly
SR = 48000; DUR = 46.0; N = int(SR * DUR); rng = np.random.default_rng(5)
def lp(x, fc): b, a = butter(2, fc / (SR / 2), 'low'); return lfilter(b, a, x)
def hp(x, fc): b, a = butter(2, fc / (SR / 2), 'high'); return lfilter(b, a, x)
def nf(n):
    m = {'C': -9, 'C#': -8, 'D': -7, 'Eb': -6, 'E': -5, 'F': -4, 'F#': -3, 'G': -2, 'Ab': -1, 'A': 0, 'Bb': 1, 'B': 2}
    return 440 * 2 ** ((m[n[:-1]] + 12 * (int(n[-1]) - 4)) / 12)
M = np.zeros((2, N))
def add(t0, s, g=1.0, pan=0.0):
    i = int(t0 * SR); n = min(len(s), N - i)
    if n <= 0: return
    M[0, i:i + n] += s[:n] * g * (1 - pan) ; M[1, i:i + n] += s[:n] * g * (1 + pan)
def env(n, a, r):
    t = np.arange(n) / SR; d = n / SR
    return np.minimum(1, t / a) * np.minimum(1, np.maximum(0, (d - t) / r))
def pad(notes, d, fc=1200):
    n = int(d * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for nm in notes:
        for det in (-0.004, 0, 0.004):
            ph = rng.uniform(0, 6.28)
            for h in range(1, 6): s += np.sin(2 * np.pi * nf(nm) * (1 + det) * h * t + ph * h) / h ** 1.3
    return lp(s, fc) * env(n, d * 0.3, d * 0.3) / 28
def piano(f, d=2.0):
    n = int(d * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1.6 + h)) / h for h in range(1, 7)) * (1 - np.exp(-t * 400))
    return lp(s, 3500) * 0.3
def kick():
    n = int(0.5 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (45 * t + 50 * (1 - np.exp(-t * 25)) / 25)) * np.exp(-t * 9) * 0.5
BPM = 92; beat = 60 / BPM; bar = 4 * beat
sections = [(0, 13.2, [['D3', 'F3', 'A3'], ['Bb2', 'D3', 'F3'], ['G2', 'Bb2', 'D3'], ['A2', 'C#3', 'E3']], 900),
            (13.2, 26.6, [['D3', 'F3', 'A3'], ['Bb2', 'D3', 'F3'], ['C3', 'Eb3', 'G3'], ['A2', 'C#3', 'E3']], 1000),
            (26.6, 46.0, [['F3', 'A3', 'C4'], ['C3', 'E3', 'G3'], ['D3', 'F#3', 'A3'], ['Bb2', 'D3', 'F3']], 1700)]
for (a, b, prog, fc) in sections:
    t = a; i = 0
    while t < b - 0.2:
        ch = prog[i % 4]; d = min(bar * 1.2, b - t + 0.6)
        add(t, pad(ch, d, fc), 1.0, -0.2); add(t, pad(ch, d, fc * 1.4), 0.5, 0.25)
        for j in range(8):
            nm = ch[j % 3][:-1] + str(int(ch[j % 3][-1]) + 2)
            if t + j * beat / 2 < b: add(t + j * beat / 2, piano(nf(nm) / 2), 0.10 if a == 0 else 0.13, (j % 3 - 1) * 0.4)
        t += bar; i += 1
for k in range(int(DUR / beat)):
    tt = k * beat
    if 0.5 < tt < 43.5: add(tt, kick(), 0.35 if tt < 26.6 else 0.28)
n = N; tt = np.arange(n) / SR
add(0, np.sin(2 * np.pi * nf('D2') * tt) * 0.15 * np.minimum(1, tt / 2), 1.0)
mL, mR = M / np.max(np.abs(M))
vo, vsr = sf.read('vo.wav'); vo = hp(resample_poly(vo, SR, vsr), 80); vo = vo / np.max(np.abs(vo)) * 0.9
v = np.zeros(N); v[:min(N, len(vo))] = vo[:N]
venv = np.sqrt(lfilter([0.0005], [1, -0.9995], v ** 2)); duck = 1 - 0.5 * np.clip(venv / 0.05, 0, 1)
fade = np.minimum(1, tt / 0.3) * np.minimum(1, (DUR - tt) / 2.0)
L_ = v * 0.95 + mL * 0.32 * duck * fade; R_ = v * 0.95 + mR * 0.32 * duck * fade
pk = max(np.abs(L_).max(), np.abs(R_).max())
sf.write('mix.wav', np.stack([L_, R_], 1).astype(np.float32) / pk * 0.93, SR); print('ok')
