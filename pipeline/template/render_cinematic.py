#!/usr/bin/env python3
"""Nostalgia short — Pursuit of Wonder x Academy of Ideas mood, procedural painterly scenes."""
import sys, os, math, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np, cv2, cairocffi as cairo
import render as R
from render import TX, rgba, rrect, appear, vanish, eout, ease, lerp, clamp, glass, ww, WHITE
import scenes as S
W, H, FPS = 1080, 1920, 30
TOTAL = 59.0
TT = R.TT
def L(k): return TT[k]['start']
WARM = (240, 196, 140); ICE = (170, 215, 240)

SH = [(0.0, 'snow'), (L('s2') - 0.2, 'snow'), (L('s3') - 0.2, 'snow'), (L('s4') - 0.2, 'candle'), (L('s5') - 0.2, 'ice'),
      (L('s6') - 0.2, 'candle'), (L('s7') - 0.3, 'sea'), (L('s9') - 0.2, 'sea'), (L('s10') - 0.3, 'stars'), (L('s12') - 0.3, 'sunrise')]
T0 = [s[0] for s in SH] + [TOTAL]

# grain + vignette
rng = np.random.default_rng(5)
GR = [rng.integers(0, 16, (H, W, 1), dtype=np.uint8).repeat(4, 2) for _ in range(4)]
for g in GR: g[..., 3] = 0
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.6 * np.clip(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2, 0, 1)).astype(np.float32)

# ---------------- serif captions: chunk at 55%, spoken word full white
WORDS = []
for x in R.T:
    for i, w in enumerate(x['text'].split()): WORDS.append((R.wt(x['id'], i), w))
CH = []
def build():
    wi = 0
    for s, e, txt in R.build_captions():
        n = len(txt.split()); CH.append((s, e, txt, WORDS[wi:wi + n])); wi += n
SUP = []
def caption(c, t):
    for a, b in SUP:
        if a <= t < b: return
    for s, e, txt, ws in CH:
        if s <= t < e:
            size = 66; f = R.font('serif', size)
            while f.getlength(txt) > 900 and size > 48: size -= 4; f = R.font('serif', size)
            x0 = W / 2 - f.getlength(txt) / 2; y = 1330
            a = appear(t, s, 0.18) * vanish(t, e + 0.05, 0.15)
            TX(txt, 'serif', size, WHITE, shadow=10).draw(c, x0, y, a * 0.55)
            parts = txt.split(); act = None
            for j, (wt_, w) in enumerate(ws):
                if wt_ <= t + 0.05: act = j
            if act is not None:
                pre = ' '.join(parts[:act]) + (' ' if act else '')
                TX(parts[act], 'serif', size, WHITE).draw(c, x0 + f.getlength(pre), y, a)
            return

def src(c, t, t0, t1, text):
    a = appear(t, t0, 0.6) * vanish(t, t1, 0.4)
    if a > 0: TX(text, 'serifi', 30, (225, 220, 210), shadow=6).draw(c, W / 2, 1530, a * 0.85, 'c')

def title_word(c, t, t0, t1, text, y, size=96, col=WHITE, k='serifb'):
    a = appear(t, t0, 0.9) * vanish(t, t1, 0.5)
    if a > 0: TX(text, k, size, col, shadow=14, track=6).draw(c, W / 2, y, a, 'c', lerp(1.04, 1.0, eout((t - t0) / 2.5)))

def diary(c, t, t0, t1):
    a = appear(t, t0, 0.6) * vanish(t, t1, 0.4)
    if a <= 0: return
    TX('30-DAY DIARY', 'semi', 26, ICE, track=8, shadow=4).draw(c, W / 2, 470, a, 'c')
    temps = [0.5 + 0.45 * math.sin(i * 0.9) * math.cos(i * 0.37) for i in range(30)]
    for i in range(30):
        cx = 250 + (i % 6) * 116; cy = 560 + (i // 6) * 116
        p = appear(t, t0 + 0.4 + i * 0.06, 0.25)
        cold = temps[i] < 0.42
        rrect(c, cx - 46, cy - 46, 92, 92, 14)
        c.set_source_rgba(*rgba(ICE if cold else (200, 200, 205), (0.32 if cold else 0.12) * a * p)); c.fill()
        if cold and t > t0 + 2.6:
            g = cairo.RadialGradient(cx, cy, 2, cx, cy, 40); ga = a * appear(t, t0 + 2.6 + i * 0.03, 0.4)
            g.add_color_stop_rgba(0, *rgba(WARM, 0.95 * ga)); g.add_color_stop_rgba(1, *rgba(WARM, 0)); c.set_source(g); c.arc(cx, cy, 40, 0, 2 * math.pi); c.fill()
    la = appear(t, t0 + 2.8, 0.5)
    TX('colder days  →  more nostalgia', 'serifi', 40, WARM, shadow=6).draw(c, W / 2, 1180, a * la, 'c')

def rooms(c, t, t0, t1):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.4)
    if a <= 0: return
    data = [('20°C', 'COLD ROOM', 0.85, ICE), ('24°C', 'COMFORTABLE', 0.45, (210, 210, 210)), ('28°C', 'HOT ROOM', 0.45, (240, 170, 120))]
    for i, (temp, lab, v, col) in enumerate(data):
        x = 220 + i * 320; ra = appear(t, t0 + i * 0.25, 0.4) * a
        TX(temp, 'serifb', 72, WHITE, shadow=8).draw(c, x, 560, ra, 'c')
        TX(lab, 'semi', 22, (215, 215, 220), track=4).draw(c, x, 660, ra, 'c')
        rrect(c, x - 26, 720, 52, 380, 26); c.set_source_rgba(1, 1, 1, 0.10 * ra); c.fill()
        p = eout((t - t0 - 0.8 - i * 0.2) / 1.2) * v
        rrect(c, x - 26, 720 + 380 * (1 - p), 52, 380 * p + 0.1, 26); c.set_source_rgba(*rgba(WARM if i == 0 else col, 0.9 * ra)); c.fill()
    TX('nostalgia felt', 'serifi', 38, (230, 225, 215), shadow=6).draw(c, W / 2, 1150, a * appear(t, t0 + 1.2), 'c')

CARDS = {}
def cards():
    if not CARDS:
        CARDS['e'] = R.build_card('journal', 'EMOTION · VOL. 12 · 2012', 'Heartwarming Memories: Nostalgia Maintains Physiological Comfort',
                                  'Xinyue Zhou, Tim Wildschut, Constantine Sedikides, et al.',
                                  '“Nostalgia, in turn, modulates the interoceptive feeling of temperature.”')
        CARDS['p'] = R.build_card('journal', 'PSYCHOLOGICAL SCIENCE · 2008', 'Counteracting Loneliness: On the Restorative Function of Nostalgia',
                                  'Xinyue Zhou, Constantine Sedikides, Tim Wildschut, Ding-Guo Gao',
                                  '“Nostalgia, in turn, increased perceptions of social support.”')
    return CARDS

def overlays(c, t, k, frame):
    C = cards()
    if k == 0:
        S.snow(c, t, appear(t, 0, 1.0))
        title_word(c, t, 0.6, T0[1] + 0.2, 'ON COLD DAYS', 640, 88, WHITE, 'serifb')
    elif k == 1:
        S.snow(c, t, 0.6); diary(c, t, T0[1] + 0.1, T0[2]); src(c, t, T0[1] + 0.8, T0[2], 'Zhou et al., Emotion, 2012')
    elif k == 2:
        S.snow(c, t, 0.5); rooms(c, t, T0[2] + 0.1, T0[3])
    elif k == 3:
        warm = clamp((t - ww('s4', 'warmer')) / 1.5 + 0.0)
        S.candle_anim(c, t, warm)
        title_word(c, t, ww('s4', 'warmer') - 0.2, T0[4], 'warmer.', 600, 110, WARM, 'serifi')
    elif k == 4:
        S.ripples(c, t)
        title_word(c, t, T0[4] + 0.3, T0[5], 'ICE-COLD WATER', 640, 70, ICE, 'serifb')
    elif k == 5:
        S.candle_anim(c, t, 0.4)
        R.draw_card(c, t, T0[5] + 0.05, ww('s6', 'memories') - 0.3, C['e'], 640, T0[5] + 1.0, zoom=(0.84, 0.92), rot=-1.0)
        title_word(c, t, ww('s6', 'memories') - 0.25, T0[6], 'an inner thermostat', 640, 82, WARM, 'serifi')
    elif k == 6:
        S.sea_anim(c, t)
        title_word(c, t, T0[6] + 0.2, ww('s8', 'in') - 0.2, 'LONELINESS', 600, 96, WHITE, 'serifb')
        src(c, t, ww('s8', 'in'), T0[7], 'Zhou et al., Psychological Science, 2008')
    elif k == 7:
        S.sea_anim(c, t)
        R.draw_card(c, t, T0[7] + 0.05, T0[8], C['p'], 680, T0[7] + 0.7, zoom=(0.86, 0.93), rot=1.0)
    elif k == 8:
        S.stars_anim(c, t, t_shoot=ww('s11', 'hold') - 0.4)
        title_word(c, t, ww('s11', 'not') - 0.1, ww('s11', 'to') - 0.05, 'Not to hurt you.', 640, 96, WHITE, 'serifi')
        title_word(c, t, ww('s11', 'to') - 0.05, T0[9], 'To hold you.', 640, 110, WARM, 'serifb')
    elif k == 9:
        a = appear(t, 56.6, 0.8)
        TX('It’s doing its job.', 'serifi', 90, WHITE, shadow=12).draw(c, W / 2, 640, appear(t, ww('s12', "it's") - 0.2, 0.6) * vanish(t, 56.6, 0.4), 'c')
        TX('FOLLOW FOR MORE', 'semi', 28, WHITE, track=10, shadow=6).draw(c, W / 2, 660, a, 'c')
        TX('psychology, explained softly', 'serifi', 40, WARM, shadow=6).draw(c, W / 2, 710, a, 'c')

def render_shot(k, out='shots'):
    f0, f1 = round(T0[k] * FPS), round(T0[k + 1] * FPS)
    name = SH[k][1]
    tmp = f'{out}/shot{k:02d}.part.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    blur = k in (1, 2, 5, 7)
    for f in range(f0, f1):
        t = f / FPS; i = f - f0
        frame = S.camera(name, (t % 60) / 60 if name in ('snow', 'sea', 'candle') else (f - f0) / max(1, f1 - f0), zoom=(1.0, 1.09))
        if blur: frame = cv2.GaussianBlur(frame, (0, 0), 6); frame[..., :3] = (frame[..., :3] * 0.62).astype(np.uint8)
        if name in ('snow', 'sunrise') and not blur: S.fog(frame, t, (200, 205, 225) if name == 'snow' else (250, 225, 210), 0.22)
        frame = np.ascontiguousarray(frame)
        surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H, W * 4); c = cairo.Context(surf)
        overlays(c, t, k, frame); caption(c, t)
        if k == 0 and i < 24: c.set_source_rgba(0, 0, 0, 1 - i / 24); c.paint()
        if f1 - f >= 1 and k == 9 and t > TOTAL - 1.2: c.set_source_rgba(0, 0, 0, clamp((t - (TOTAL - 1.2)) / 1.1)); c.paint()
        surf.flush(); del c, surf
        frame[..., :3] = (frame[..., :3] * VIG[..., None]).astype(np.uint8)
        cv2.add(frame, GR[f % 4], dst=frame); cv2.subtract(frame, GR[(f + 2) % 4], dst=frame)
        enc.stdin.write(frame.data)
    enc.stdin.close()
    if enc.wait() == 0: os.replace(tmp, f'{out}/shot{k:02d}.mp4'); print('done', k, f1 - f0)
    else: sys.exit(1)

if __name__ == '__main__':
    build()
    SUP[:] = [(ww('s4', 'warmer') - 0.2, T0[4]), (ww('s11', 'not') - 0.15, T0[9]), (ww('s12', "it's") - 0.25, TOTAL)]
    os.makedirs('shots', exist_ok=True); os.makedirs('stills', exist_ok=True)
    if sys.argv[1] == 'shot':
        for k in map(int, sys.argv[2:]): render_shot(k)
    elif sys.argv[1] == 'still':
        for ts in map(float, sys.argv[2:]):
            k = max(i for i in range(len(SH)) if T0[i] <= ts); name = SH[k][1]
            frame = S.camera(name, 0.4, zoom=(1.0, 1.09)).copy()
            if k in (1, 2, 5, 7): frame = cv2.GaussianBlur(frame, (0, 0), 6); frame[..., :3] = (frame[..., :3] * 0.62).astype(np.uint8)
            frame = np.ascontiguousarray(frame)
            surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H, W * 4); c = cairo.Context(surf)
            overlays(c, ts, k, frame); caption(c, ts); surf.flush()
            frame[..., :3] = (frame[..., :3] * VIG[..., None]).astype(np.uint8)
            cv2.imwrite(f'stills/s_{ts:05.2f}.png', cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR))
