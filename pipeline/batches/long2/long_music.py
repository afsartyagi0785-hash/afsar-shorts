"""Chapter-by-chapter music beds (no SFX), crossfaded, then ducked under the VO -> mix.wav"""
import sys, json, numpy as np, soundfile as sf
sys.path.insert(0, '/home/claude/afsar-shorts/pipeline/lib'); sys.path.insert(0, '/home/claude/afsar-shorts/work/long2')
import music
from music import SR, hp, lfilter, resample_poly
from lines import CH, LINES

T = json.load(open('timings.json')); TT = {x['id']: x for x in T}
ids = [x[0] for x in LINES]
total = round(T[-1]['end'] + 6.5, 2)
def chap_t(cid):
    i = ids.index(cid)
    return 0.0 if i == 0 else TT[ids[i - 1]]['end'] + 0.25
starts = [chap_t(cid) for cid, _ in CH] + [total]
STY = [('A', 'minor', 60, 'strings'), ('F', 'major', 64, 'piano'), ('D', 'dorian', 62, 'cello'), ('E', 'minor', 58, 'synth'),
       ('G', 'dorian', 56, 'strings'), ('A', 'minor', 66, 'musicbox'), ('C#', 'minor', 58, 'cello'), ('Eb', 'major', 66, 'piano'), ('A', 'lydian', 60, 'strings')]
N = int(total * SR); bed = np.zeros((N, 2)); XF = 2.0
sf.write('silent.wav', (np.random.default_rng(1).standard_normal(24000 * 2) * 1e-5).astype(np.float32), 24000)
for i, (key, mode, bpm, inst) in enumerate(STY):
    a, b = max(0, starts[i] - XF / 2), min(total, starts[i + 1] + XF / 2)
    music.make(b - a + 0.5, key=key, mode=mode, bpm=bpm, inst=inst, seed=11 + i, vo='silent.wav', out=f'seg{i}.wav', music_gain=1.0)
    s, _ = sf.read(f'seg{i}.wav'); s = s[:int((b - a) * SR)]
    n = len(s); t = np.arange(n) / SR
    env = np.minimum(1, t / XF) if i else np.ones(n)
    if i < len(STY) - 1: env = env * np.minimum(1, (n / SR - t) / XF)
    i0 = int(a * SR); m = min(n, N - i0); bed[i0:i0 + m] += s[:m] * env[:m, None]
bed /= np.max(np.abs(bed))
vo, vsr = sf.read('vo.wav'); vo = hp(resample_poly(vo, SR, vsr), 80); vo = vo / np.max(np.abs(vo)) * 0.9
v = np.zeros(N); v[:min(N, len(vo))] = vo[:N]
venv = np.sqrt(lfilter([0.0005], [1, -0.9995], v ** 2)); duck = 1 - 0.55 * np.clip(venv / 0.05, 0, 1)
tt = np.arange(N) / SR; fade = np.minimum(1, tt / 1.0) * np.minimum(1, (total - tt) / 3.0)
mix = v[:, None] * 0.95 + bed * 0.26 * (duck * fade)[:, None]
sf.write('mix.wav', (mix / np.max(np.abs(mix)) * 0.93).astype(np.float32), SR)
print('mix ok', total, [round(x, 1) for x in starts])
