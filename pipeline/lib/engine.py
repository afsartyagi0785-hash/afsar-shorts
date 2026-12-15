"""Cinematic Short engine (Pursuit of Wonder x Academy of Ideas). Import AFTER timings.json exists.
A video script sets E.CFG, E.SHOTS, E.OVER (overlays(c, t, k)), E.SUP, then calls E.main(sys.argv, __file__).
SHOTS: list of dict(t0, scene, pal, zoom=(a,b), pan=(dx,dy), blur=0, dim=1.0, fog=None|(rgb, strength), anim=None|f(c,t), xf=0.0)
Old scenes (snow, candle, ice, sea, stars, sunrise) come from scenes.py; new ones from scenes2.py (palette-aware)."""
import sys, os, math, subprocess
import numpy as np, cv2, cairocffi as cairo
import render as R
from render import TX, rgba, rrect, appear, vanish, eout, ease, lerp, clamp, ww, wt, WHITE
import scenes as S, scenes2 as S2

R.F['lora'] = '/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf'
R.F['lorai'] = '/usr/share/fonts/truetype/google-fonts/Lora-Italic-Variable.ttf'
R.F['bask'] = '/usr/share/fonts/truetype/baskerville/GFSBaskerville.otf'
W, H, FPS = 1080, 1920, 30
TT = R.TT
def L(k): return TT[k]['start']
def E_(k): return TT[k]['end']

CFG = dict(total=None, cap=dict(y=1330, size=64, font='serif', dim=0.5, hl=WHITE, maxw=900, upper=False, track=0),
           grain=10, vig=0.6, grade=None, fade_out=1.2, seed=5)
SHOTS, SUP = [], []
OVER = None

# ------------------------------------------------------------ backgrounds
_bg = {}
def bg(scene, pal):
    key = (scene, pal)
    if key not in _bg:
        if scene in S2.BUILD: b = S2.BUILD[scene](S2.PAL[pal])
        else: b = S.build(scene)
        if CFG['grade']: b = CFG['grade'](b)
        o = np.empty((S.BH, S.BW, 4), np.uint8); o[..., :3] = b; o[..., 3] = 255; _bg[key] = o
    return _bg[key]

LAND = False
def landscape(fps=24):
    """Switch to 1920x1080: portrait paintings are scaled to the frame width and a 16:9 window is cropped at shot['fy']."""
    global W, H, FPS, LAND
    W, H, FPS, LAND = 1920, 1080, fps, True
    R.W, R.H = W, H; S.W, S.H = W, H; S2.W, S2.H = W, H
    CFG['cap'].update(maxw=1500)

def camera(sh, p):
    src = bg(sh['scene'], sh.get('pal', 'blue')); z0, z1 = sh.get('zoom', (1.0, 1.07)); z = z0 + (z1 - z0) * ease(p) if sh.get('ease') else z0 + (z1 - z0) * p
    dx, dy = sh.get('pan', (0, 0))
    if LAND:
        s = z * W / S.BW; fy = sh.get('fy', 0.5)
        oy = min(max(fy * S.BH * s - H / 2 + dy * (p - 0.5), 0), S.BH * s - H)
        M = np.array([[s, 0, -(S.BW * s - W) / 2 + dx * (p - 0.5)], [0, s, -oy]], np.float32)
        return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    M = np.array([[z, 0, -(S.BW * z - W) / 2 + dx * (p - 0.5)], [0, z, -(S.BH * z - H) / 2 + dy * (p - 0.5)]], np.float32)
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def t_end(k): return SHOTS[k + 1]['t0'] if k + 1 < len(SHOTS) else CFG['total']

def base_frame(k, t):
    sh = SHOTS[k]; t0, t1 = sh['t0'], t_end(k)
    p = clamp((t - t0) / max(0.1, t1 - t0))
    fr = camera(sh, p)
    if sh.get('blur'):
        fr = cv2.GaussianBlur(fr, (0, 0), sh['blur'])
    d = sh.get('dim', 1.0)
    if d != 1.0: fr[..., :3] = (fr[..., :3] * d).astype(np.uint8)
    if sh.get('fog'): S.fog(fr, t, sh['fog'][0], sh['fog'][1])
    return fr

# ------------------------------------------------------------ captions
WORDS, CH = [], []
def build_caps():
    for x in R.T:
        for i, w in enumerate(x['text'].split()): WORDS.append((wt(x['id'], i), w))
    wi = 0
    for s, e, txt in R.build_captions():
        n = len(txt.split()); CH.append((s, e, txt, WORDS[wi:wi + n])); wi += n

def caption(c, t, k=None):
    for a, b in SUP:
        if a <= t < b: return
    cp = CFG['cap']
    for s, e, txt, ws in CH:
        if s <= t < e:
            disp = txt.upper() if cp.get('upper') else txt
            size = cp['size']; f = R.font(cp['font'], size)
            while f.getlength(disp) + cp.get('track', 0) * len(disp) > cp['maxw'] and size > 44: size -= 4; f = R.font(cp['font'], size)
            tr = cp.get('track', 0)
            def ln(sx): return f.getlength(sx) + tr * max(0, len(sx) - 1) if tr else f.getlength(sx)
            x0 = W / 2 - ln(disp) / 2; y = SHOTS[k].get('cap_y', cp['y']) if k is not None else cp['y']
            a = appear(t, s, 0.18) * vanish(t, e + 0.05, 0.15)
            TX(disp, cp['font'], size, WHITE, shadow=10, track=tr).draw(c, x0, y, a * cp['dim'])
            parts = disp.split(); act = None
            for j, (wt_, w) in enumerate(ws):
                if wt_ <= t + 0.05: act = j
            if act is not None and act < len(parts):
                pre = ' '.join(parts[:act]) + (' ' if act else '')
                TX(parts[act], cp['font'], size, cp['hl'], track=tr).draw(c, x0 + ln(pre) + (tr if act else 0), y, a)
            return

# ------------------------------------------------------------ overlay helpers
def title(c, t, t0, t1, text, y, size=96, col=WHITE, font='serifb', track=4, x=None, anchor='c', rise=0, zoom=(1.04, 1.0), fin=0.9, fout=0.5):
    a = appear(t, t0, fin) * vanish(t, t1, fout)
    if a <= 0: return
    dy = rise * (1 - eout((t - t0) / 1.2))
    TX(text, font, size, col, shadow=14, track=track).draw(c, W / 2 if x is None else x, y + dy, a, anchor, lerp(zoom[0], zoom[1], eout((t - t0) / 2.5)))

def kicker(c, t, t0, t1, text, y, col, size=26, x=None, anchor='c'):
    a = appear(t, t0, 0.6) * vanish(t, t1, 0.4)
    if a > 0: TX(text, 'semi', size, col, track=8, shadow=4).draw(c, W / 2 if x is None else x, y, a, anchor)

def src(c, t, t0, t1, text, y=1530, col=(225, 220, 210)):
    a = appear(t, t0, 0.6) * vanish(t, t1, 0.4)
    if a > 0: TX(text, 'serifi', 30, col, shadow=6).draw(c, W / 2, y, a * 0.85, 'c')

def rule(c, t, t0, t1, y, w, col, th=3):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.4)
    if a <= 0: return
    ln = w * eout((t - t0) / 1.0); c.set_source_rgba(*rgba(col, a)); c.rectangle(W / 2 - ln / 2, y, ln, th); c.fill()

def counter(c, t, t0, t1, v0, v1, fmt, y, size, col, font='serifb', dur=1.6):
    a = appear(t, t0, 0.4) * vanish(t, t1, 0.4)
    if a <= 0: return
    v = lerp(v0, v1, eout((t - t0) / dur))
    TX(fmt.format(v), font, size, col, shadow=12, track=2).draw(c, W / 2, y, a, 'c')

def bars(c, t, t0, t1, rows, y, col_bg=(255, 255, 255), w=640, h=46, gap=110, label_font='serif', label_size=40):
    """rows: [(label, value0..1, rgb, t_start)] -> calm horizontal bars."""
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.4)
    if a <= 0: return
    x0 = (W - w) / 2
    for i, (lab, v, col, ts) in enumerate(rows):
        yy = y + i * gap; ra = appear(t, ts - 0.2, 0.4) * a
        TX(lab, label_font, label_size, (235, 232, 225), shadow=6).draw(c, x0, yy, ra)
        rrect(c, x0, yy + 56, w, h * 0.5, h * 0.25); c.set_source_rgba(*rgba(col_bg, 0.10 * ra)); c.fill()
        p = eout((t - ts) / 1.2) * v
        rrect(c, x0, yy + 56, w * p + 0.1, h * 0.5, h * 0.25); c.set_source_rgba(*rgba(col, 0.92 * ra)); c.fill()

CARDS = {}
def card(key, *args, **kw):
    if key not in CARDS: CARDS[key] = R.build_card(*args, **kw)
    return CARDS[key]

def endcard(c, t, t0, line, col, y=660, line_font='serifi'):
    a = appear(t, t0, 0.8)
    if a <= 0: return
    TX('FOLLOW FOR MORE', 'semi', 28, WHITE, track=10, shadow=6).draw(c, W / 2, y, a, 'c')
    TX(line, line_font, 42, col, shadow=6).draw(c, W / 2, y + 50, a, 'c')

# ------------------------------------------------------------ render
_GR, _VIG = None, None
def fx():
    global _GR, _VIG
    if _GR is None:
        rng = np.random.default_rng(CFG['seed'])
        _GR = [rng.integers(0, CFG['grain'], (H, W, 1), dtype=np.uint8).repeat(4, 2) for _ in range(4)]
        for g in _GR: g[..., 3] = 0
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        _VIG = (1 - CFG['vig'] * np.clip(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2, 0, 1)).astype(np.float32)[..., None]
    return _GR, _VIG

def compose(k, t, f=0):
    sh = SHOTS[k]
    frame = base_frame(k, t)
    xf = sh.get('xf', 0)
    if xf and k > 0 and t - sh['t0'] < xf:
        prev = base_frame(k - 1, t); m = ease((t - sh['t0']) / xf)
        frame = cv2.addWeighted(prev, 1 - m, frame, m, 0)
    frame = np.ascontiguousarray(frame)
    surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H, W * 4); c = cairo.Context(surf)
    if sh.get('anim'): sh['anim'](c, t)
    OVER(c, t, k); caption(c, t, k)
    if t < 0.8: c.set_source_rgba(0, 0, 0, 1 - t / 0.8); c.paint()
    tot = CFG['total']; fo = CFG['fade_out']
    if t > tot - fo: c.set_source_rgba(0, 0, 0, clamp((t - (tot - fo)) / (fo - 0.1))); c.paint()
    surf.flush(); del c, surf
    GR, VIG = fx()
    frame[..., :3] = (frame[..., :3] * VIG).astype(np.uint8)
    cv2.add(frame, GR[f % 4], dst=frame); cv2.subtract(frame, GR[(f + 2) % 4], dst=frame)
    return frame

def render_shot(k, out='shots'):
    f0, f1 = round(SHOTS[k]['t0'] * FPS), round(t_end(k) * FPS)
    tmp = f'{out}/shot{k:02d}.part.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        enc.stdin.write(compose(k, f / FPS, f).data)
    enc.stdin.close()
    if enc.wait() == 0: os.replace(tmp, f'{out}/shot{k:02d}.mp4'); print('done', k, f1 - f0, flush=True)
    else: sys.exit(1)

def stills(times):
    os.makedirs('stills', exist_ok=True); ims = []
    for ts in times:
        k = max(i for i in range(len(SHOTS)) if SHOTS[i]['t0'] <= ts)
        fr = compose(k, ts, 0); p = f'stills/s_{ts:05.2f}.png'
        cv2.imwrite(p, cv2.cvtColor(fr, cv2.COLOR_BGRA2BGR)); ims.append(cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGRA2BGR), (480, 270) if LAND else (270, 480)))
        cv2.putText(ims[-1], f'{ts:.1f}', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    rows = [np.hstack(ims[i:i + 5] + [np.zeros_like(ims[0])] * (5 - len(ims[i:i + 5]))) for i in range(0, len(ims), 5)]
    cv2.imwrite('stills/contact.jpg', np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85]); print('contact sheet ok')

def main(argv, script):
    if CFG['total'] is None: CFG['total'] = round(min(59.5, R.T[-1]['end'] + 2.8), 2)
    build_caps(); os.makedirs('shots', exist_ok=True)
    mode = argv[1]
    if mode == 'shot':
        for k in map(int, argv[2:]): render_shot(k)
    elif mode == 'still':
        stills([float(x) for x in argv[2:]])
    elif mode == 'shots':  # all shots on 2 workers, longest first
        ks = sorted(range(len(SHOTS)), key=lambda k: -(t_end(k) - SHOTS[k]['t0']))
        grp = [[], []]; load = [0, 0]
        for k in ks:
            i = load.index(min(load)); grp[i].append(k); load[i] += t_end(k) - SHOTS[k]['t0']
        ps = [subprocess.Popen([sys.executable, script, 'shot'] + [str(k) for k in g]) for g in grp if g]
        if any(p.wait() for p in ps): sys.exit('shot render failed')
    elif mode == 'mux':
        with open('shots/list.txt', 'w') as fh:
            for k in range(len(SHOTS)): fh.write(f"file 'shot{k:02d}.mp4'\n")
        out = argv[2]
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'shots/list.txt', '-i', 'mix.wav',
                        '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '23', '-maxrate', '9M', '-bufsize', '18M', '-preset', 'fast', '-pix_fmt', 'yuv420p',
                        '-af', 'loudnorm=I=-14:TP=-1.5', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', str(CFG['total']),
                        '-movflags', '+faststart', out], check=True)
        print('muxed', out, os.path.getsize(out) // 1e6, 'MB')
    print('TOTAL', CFG['total'])
