#!/usr/bin/env python3
"""Relationship-psychology documentary short. 1080x1920, 30 fps."""
import json, math, os, subprocess, sys, glob
import numpy as np, cv2
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
TOTAL = 109.0
TAU = 2 * math.pi
T = json.load(open('timings.json')); TT = {x['id']: x for x in T}

F = {
    'black': '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf',
    'bold': '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf',
    'semi': '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf',
    'med': '/usr/share/fonts/opentype/inter/Inter-Medium.otf',
    'reg': '/usr/share/fonts/opentype/inter/Inter-Regular.otf',
    'light': '/usr/share/fonts/opentype/inter/InterDisplay-Light.otf',
    'serif': '/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-SemiBold.ttf',
    'serifb': '/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Bold.ttf',
    'serifi': '/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Italic.ttf',
    'serifr': '/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Regular.ttf',
}
AMBER = (242, 179, 61); CRIMSON = (215, 38, 61); TEAL = (79, 209, 197); WHITE = (255, 255, 255); INK = (24, 24, 28)

# ------------------------------------------------------------ helpers
def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def lerp(a, b, t): return a + (b - a) * t
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def eout(t): t = clamp(t); return 1 - (1 - t) ** 3
def ein(t): t = clamp(t); return t ** 3

def words_of(lid): return TT[lid]['text'].split()
def wt(lid, idx):
    x = TT[lid]; ws = x['text'].split()
    wl = [len(w) + 1.5 + (5 if w[-1] in '.?!' else 2.5 if w[-1] in ',:' else 0) for w in ws]
    return x['start'] + sum(wl[:idx]) / sum(wl) * (x['end'] - x['start'])
def ww(lid, word):
    ws = [w.strip('.,?!:').lower() for w in words_of(lid)]
    return wt(lid, ws.index(word.lower()))

def rgba(c, a=1.0): return (c[0] / 255, c[1] / 255, c[2] / 255, a)
def rrect(c, x, y, w, h, r):
    r = max(0.1, min(r, w / 2, h / 2)); c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

_fc = {}
def font(k, s):
    if (k, s) not in _fc: _fc[(k, s)] = ImageFont.truetype(F[k], s, layout_engine=ImageFont.Layout.RAQM)
    return _fc[(k, s)]

def pil2surf(img):
    a = np.asarray(img.convert('RGBA'), dtype=np.uint16); h, w = a.shape[:2]
    out = np.empty((h, w, 4), np.uint8); al = a[..., 3]
    for i, ch in enumerate((2, 1, 0)): out[..., i] = (a[..., ch] * al // 255).astype(np.uint8)
    out[..., 3] = al
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    np.frombuffer(s.get_data(), np.uint8).reshape(h, s.get_stride())[:, :w * 4] = out.reshape(h, w * 4)
    s.mark_dirty(); return s

def wrap(text, f, maxw):
    lines, cur = [], ''
    for w in text.split(' '):
        t = (cur + ' ' + w).strip()
        if not cur or f.getlength(t) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

_tc = {}
class Txt:
    """Pre-rendered text. track = letter spacing px. shadow = soft drop shadow."""
    def __init__(self, text, k, size, color=WHITE, maxw=None, align='left', gap=1.25, track=0, shadow=0):
        f = font(k, size)
        lines = wrap(text, f, maxw) if maxw else [text]
        asc, desc = f.getmetrics(); lh = int(size * gap)
        def lw(l): return f.getlength(l) + track * max(0, len(l) - 1) if track else f.getlength(l)
        ws = [lw(l) for l in lines]
        pad = 8 + shadow * 2
        self.w = int(max(ws)) + 2 * pad; self.h = lh * (len(lines) - 1) + asc + desc + 2 * pad
        img = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0))
        def draw(d, col, off=(0, 0)):
            for i, l in enumerate(lines):
                x = pad + off[0] + ((self.w - 2 * pad - ws[i]) / 2 if align == 'center' else (self.w - 2 * pad - ws[i]) if align == 'right' else 0)
                y = pad + off[1] + i * lh
                if track:
                    for ch in l:
                        d.text((x, y), ch, font=f, fill=col); x += f.getlength(ch) + track
                else:
                    d.text((x, y), l, font=f, fill=col)
        if shadow:
            sh = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0))
            draw(ImageDraw.Draw(sh), (0, 0, 0, 170), (0, shadow // 2))
            sh = sh.filter(ImageFilter.GaussianBlur(shadow))
            img = Image.alpha_composite(img, sh)
        draw(ImageDraw.Draw(img), tuple(color) + (255,) if len(color) == 3 else color)
        self.s = pil2surf(img); self.pad = pad; self.lines = len(lines); self.lh = lh
        self.tw = max(ws)
    def draw(self, c, x, y, a=1.0, anchor='l', sc=1.0):
        if a <= 0.004: return
        c.save()
        c.translate(x, y); c.scale(sc, sc)
        ox = -self.pad if anchor == 'l' else -self.w / 2 if anchor == 'c' else -self.w + self.pad
        c.set_source_surface(self.s, ox, -self.pad); c.paint_with_alpha(a); c.restore()

def TX(*a, **k):
    key = (a, tuple(sorted(k.items())))
    if key not in _tc: _tc[key] = Txt(*a, **k)
    return _tc[key]

def appear(t, t0, d=0.45): return eout((t - t0) / d)
def vanish(t, t1, d=0.3): return 1 - ease((t - (t1 - d)) / d)

# ------------------------------------------------------------ reusable graphics
def chapter(c, t, t0, label):
    a = appear(t, t0, 0.6) * vanish(t, t0 + 3.2, 0.6)
    if a <= 0: return
    tx = TX(label, 'semi', 27, AMBER, track=7, shadow=3)
    y = 210; w = tx.tw
    tx.draw(c, W / 2, y, a, 'c')
    ln = 90 * eout((t - t0) / 0.8)
    c.set_source_rgba(*rgba(AMBER, 0.8 * a)); c.set_line_width(2)
    c.move_to(W / 2 - w / 2 - 30, y + 18); c.line_to(W / 2 - w / 2 - 30 - ln, y + 18); c.stroke()
    c.move_to(W / 2 + w / 2 + 30, y + 18); c.line_to(W / 2 + w / 2 + 30 + ln, y + 18); c.stroke()

def lower_third(c, t, t0, t1, title, sub):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.4)
    if a <= 0: return
    x, y = 84, 1170
    bar = 260 * eout((t - t0) / 0.6)
    c.set_source_rgba(*rgba(AMBER, a)); c.rectangle(x, y, 6, 112 * eout((t - t0) / 0.4)); c.fill()
    dx = 30 * (1 - eout((t - t0 - 0.1) / 0.5))
    TX(title, 'bold', 34, WHITE, track=3, shadow=4).draw(c, x + 28 - dx, y + 8, a)
    TX(sub, 'reg', 28, (225, 225, 225), shadow=4).draw(c, x + 28 - dx * 1.5, y + 60, a * appear(t, t0 + 0.2, 0.5))

def big_word(c, t, t0, text, y, k='black', size=110, color=WHITE, t1=None, sc_from=1.12, track=2):
    a = appear(t, t0, 0.35) * (vanish(t, t1, 0.3) if t1 else 1)
    if a <= 0: return
    sc = lerp(sc_from, 1.0, eout((t - t0) / 0.5))
    TX(text, k, size, color, track=track, shadow=10).draw(c, W / 2, y, a, 'c', sc)

def glass(c, x, y, w, h, a=1.0, r=28):
    rrect(c, x, y, w, h, r); c.set_source_rgba(0.04, 0.05, 0.07, 0.62 * a); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.14 * a); c.set_line_width(1.5); c.stroke()

# ---- research "paper" cards -------------------------------------------------
PAPER = (244, 240, 232)
def build_card(kind, meta, title, authors, quote, cw=880):
    """Returns dict(base surf, quote surf, quote line rects, w, h). Bars stand in for body text."""
    pad = 56
    if kind == 'journal':
        head = TX(meta, 'semi', 22, (120, 40, 40), track=4)
        ttl = TX(title, 'serifb', 50, INK, maxw=cw - 2 * pad, gap=1.12)
        au = TX(authors, 'reg', 24, (90, 90, 96), maxw=cw - 2 * pad)
    else:
        head = TX(meta, 'semi', 22, (40, 90, 110), track=4)
        ttl = TX(title, 'bold', 46, INK, maxw=cw - 2 * pad, gap=1.15)
        au = TX(authors, 'reg', 24, (90, 90, 96), maxw=cw - 2 * pad)
    q = TX(quote, 'serifi', 44, (20, 20, 24), maxw=cw - 2 * pad - 20, gap=1.32)
    y = pad
    lay = []
    lay.append(('head', y)); y += 40
    lay.append(('rule', y)); y += 26
    lay.append(('title', y)); y += ttl.h - 2 * ttl.pad + 18
    lay.append(('au', y)); y += au.h - 2 * au.pad + 34
    bars1 = 3; y0bars = y; y += bars1 * 30 + 16
    qy = y; y += q.h - 2 * q.pad + 18
    bars2 = 3; y1bars = y; y += bars2 * 30
    ch = y + pad - 10
    s, c = new_surf(cw, ch)
    rrect(c, 0, 0, cw, ch, 10); c.set_source_rgba(*rgba(PAPER)); c.fill()
    # paper grain
    rng = np.random.default_rng(len(title))
    for _ in range(1400):
        c.set_source_rgba(0, 0, 0, rng.uniform(0.01, 0.04))
        c.rectangle(rng.uniform(0, cw), rng.uniform(0, ch), 1.2, 1.2); c.fill()
    head.draw(c, pad, lay[0][1])
    c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(1.5); c.move_to(pad, lay[1][1]); c.line_to(cw - pad, lay[1][1]); c.stroke()
    ttl.draw(c, pad, lay[2][1]); au.draw(c, pad, lay[3][1])
    def bars(y0, n, seed):
        r2 = np.random.default_rng(seed)
        for i in range(n):
            wbar = (cw - 2 * pad) * (r2.uniform(0.55, 0.98) if i == n - 1 else r2.uniform(0.9, 1.0))
            rrect(c, pad, y0 + i * 30, wbar, 12, 6); c.set_source_rgba(0, 0, 0, 0.11); c.fill()
    bars(y0bars, bars1, 1); bars(y1bars, bars2, 2)
    # quote line rectangles for the highlighter
    f = font('serifi', 44)
    lines = wrap(quote, f, cw - 2 * pad - 20)
    rects = [(pad - 6, qy + i * q.lh + 6, f.getlength(l) + 12, q.lh - 6) for i, l in enumerate(lines)]
    return dict(base=s, q=q, qpos=(pad, qy), rects=rects, w=cw, h=ch)

def new_surf(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(w), int(h)); return s, cairo.Context(s)

def draw_card(c, t, t0, t1, card, cy, hl_t, zoom=(0.94, 1.06), rot=-1.6, src=None):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.35)
    if a <= 0: return
    p = clamp((t - t0) / max(0.1, t1 - t0))
    sc = lerp(zoom[0], zoom[1], ease(p)) * lerp(0.9, 1, eout((t - t0) / 0.6))
    rot_now = math.radians(rot * (1 - eout((t - t0) / 1.2)) + rot * 0.25)
    dy = 120 * (1 - eout((t - t0) / 0.6))
    w, h = card['w'], card['h']
    tmp, tc = new_surf(w, h)
    tc.set_source_surface(card['base'], 0, 0); tc.paint()
    hp = eout((t - hl_t) / 0.9)
    if hp > 0:
        rem = hp * sum(r[2] for r in card['rects'])
        for (x, y, rw, rh) in card['rects']:
            ww_ = min(rw, rem); rem -= ww_
            if ww_ <= 0: break
            tc.set_source_rgba(*rgba(AMBER, 0.62)); tc.rectangle(x, y, ww_, rh); tc.fill()
    card['q'].draw(tc, *card['qpos'])
    up = eout((t - hl_t - 0.7) / 0.6)
    if up > 0:
        x, y, rw, rh = card['rects'][-1]
        tc.set_source_rgba(*rgba(CRIMSON, 0.9)); tc.rectangle(x, y + rh + 2, rw * up, 4); tc.fill()
    c.save()
    c.translate(W / 2, cy + dy); c.rotate(rot_now); c.scale(sc, sc)
    # shadow
    for i in range(6):
        rrect(c, -w / 2 - i * 3 + 6, -h / 2 - i * 3 + 16, w + i * 6, h + i * 6, 14 + i * 3)
        c.set_source_rgba(0, 0, 0, 0.07 * a); c.fill()
    c.set_source_surface(tmp, -w / 2, -h / 2); c.paint_with_alpha(a)
    c.restore()
    if src:
        TX(src, 'med', 23, (210, 210, 210), track=1, shadow=4).draw(c, W / 2, cy + h / 2 * sc + 50, a * appear(t, t0 + 0.6), 'c')

# ------------------------------------------------------------ captions
SUPPRESS = []
def build_captions():
    caps = []
    for x in T:
        ws = x['text'].split(); chunk = []; starts = []
        for i, w in enumerate(ws):
            if not chunk: starts.append(wt(x['id'], i))
            chunk.append(w)
            weak = w.lower() in ('a', 'the', 'of', 'to', 'at', 'in', 'and', 'an', 'their', 'who', 'is', 'so')
            if (len(chunk) >= 3 and not (weak and len(chunk) < 4)) or w[-1] in '.?!,:' or i == len(ws) - 1:
                caps.append([starts[-1], None, ' '.join(chunk)]); chunk = []
        for j in range(len(caps) - 1, -1, -1):
            if caps[j][1] is None: caps[j][1] = x['end'] + 0.15
        # fix ends to next start
    caps.sort()
    for j in range(len(caps) - 1):
        caps[j][1] = min(caps[j][1], caps[j + 1][0])
    return caps
CAPS = None
def draw_caption(c, t):
    for s0, s1 in SUPPRESS:
        if s0 <= t < s1: return
    for s, e, txt in CAPS:
        if s <= t < e:
            a = appear(t, s, 0.12) * vanish(t, e + 0.05, 0.1)
            sc = lerp(0.9, 1.0, eout((t - s) / 0.16))
            TX(txt, 'bold', 60, WHITE, maxw=820, align='center', shadow=8).draw(c, W / 2, 1395, a, 'c', sc)
            return

# ------------------------------------------------------------ shots
GRADE = ("eq=contrast=1.12:brightness=-0.035:saturation=0.80:gamma=0.96,"
         "colorbalance=rs=-0.05:gs=-0.01:bs=0.05:rh=0.05:gh=0.02:bh=-0.05,"
         "curves=master='0/0.035 0.25/0.21 0.5/0.5 0.78/0.81 1/0.955',vignette=angle=0.62")
CLIPS = {os.path.basename(p)[0]: p for p in glob.glob('clips/*.mp4')}

def S(t0, t1, clip, src=0.6, speed=0.85, blur=False, tin='cut', zoom=(1.0, 1.06)):
    return dict(t0=t0, t1=t1, clip=clip, src=src, speed=speed, blur=blur, tin=tin, zoom=zoom)

SHOTS = [
    S(0.0, 6.45, 'A', tin='fade'),
    S(6.45, 8.75, 'B', src=1.0),
    S(8.75, 13.86, 'B', src=3.0, blur=True, tin='flash'),
    S(13.86, 16.90, 'C', src=0.5),
    S(16.90, 23.78, 'D', src=0.5, tin='flash'),
    S(23.78, 31.80, 'E', src=0.5),
    S(31.80, 38.77, 'F', src=0.5),
    S(38.77, 41.07, 'F', src=6.0, blur=True, tin='flash'),
    S(41.07, 50.87, 'F', src=20.0, blur=True),
    S(50.87, 56.23, 'G', src=0.5, tin='flash'),
    S(56.23, 60.72, 'H', src=0.3),
    S(60.72, 67.73, 'I', src=0.5, tin='flash'),
    S(67.73, 74.30, 'J', src=0.5),
    S(74.30, 77.66, 'J', src=6.0, blur=True),
    S(77.66, 87.48, 'K', src=0.5, tin='flash'),
    S(87.48, 95.72, 'L', src=0.5),
    S(95.72, 100.17, 'M', src=0.5, tin='flash'),
    S(100.17, 102.05, 'F', src=30.0),
    S(102.05, TOTAL, 'O', src=0.5),
]

CARDS = {}
def cards():
    if CARDS: return CARDS
    CARDS['wound'] = build_card('journal', 'ARCHIVES OF GENERAL PSYCHIATRY · 2005',
        'Hostile Marital Interactions, Proinflammatory Cytokine Production, and Wound Healing',
        'Janice K. Kiecolt-Glaser, Timothy J. Loving, Jeffrey R. Stowell, William B. Malarkey, et al.',
        '“…consistently higher levels of hostile behaviors across both their interactions healed at 60%…”')
    CARDS['bids'] = build_card('web', 'THE GOTTMAN INSTITUTE · GOTTMAN.COM', 'An Introduction to Emotional Bids and Trust',
        'Newlyweds who were still married six years later…', '“…turned towards each other 86% of the time…”', cw=820)
    CARDS['contempt'] = build_card('web', 'THE GOTTMAN INSTITUTE · GOTTMAN.COM', 'The Four Horsemen: Contempt',
        'On contempt, the most destructive pattern in Gottman’s research', '“It is the number one predictor of divorce…”', cw=820)
    CARDS['hand'] = build_card('journal', 'PSYCHOLOGICAL SCIENCE · VOL. 17 · 2006',
        'Lending a Hand: Social Regulation of the Neural Response to Threat',
        'James A. Coan, Hillary S. Schaefer, Richard J. Davidson',
        '“…higher marital quality predicting less threat-related neural activation…”')
    CARDS['harvard'] = build_card('web', 'THE HARVARD GAZETTE · 2023', 'Work out daily? OK, but how socially fit are you?',
        'Robert Waldinger, director of the Harvard Study of Adult Development', '“…the best predictor of a happy and healthy life.”', cw=820)
    return CARDS

def ring(c, cx, cy, r, frac, col, a):
    c.set_line_width(26); c.set_source_rgba(1, 1, 1, 0.12 * a)
    c.arc(cx, cy, r, 0, TAU); c.stroke()
    if frac > 0:
        c.set_source_rgba(*rgba(col, a)); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.arc(cx, cy, r, -math.pi / 2, -math.pi / 2 + TAU * frac); c.stroke(); c.set_line_cap(cairo.LINE_CAP_BUTT)

def overlays(c, t, k):
    C = cards()
    if k == 0:
        chapter(c, t, 0.5, 'CHAPTER I  ·  THE WOUND')
        lower_third(c, t, 1.0, 6.2, 'OHIO STATE UNIVERSITY', 'Wound-healing study · 2005')
        big_word(c, t, ww('s1', 'forty-two'), '42', 640, 'black', 230, WHITE, t1=6.45)
        big_word(c, t, ww('s1', 'forty-two') + 0.25, 'MARRIED COUPLES', 880, 'bold', 64, AMBER, t1=6.45, track=6)
    elif k == 2:
        draw_card(c, t, 8.8, 13.86, C['wound'], 620, 9.6, src='Kiecolt-Glaser et al., Archives of General Psychiatry, 2005')
        # healing-speed bars
        t0 = ww('s3', 'healed') - 0.2
        a = appear(t, t0, 0.4) * vanish(t, 13.86, 0.3)
        if a > 0:
            glass(c, 90, 1090, 900, 230, a)
            TX('WOUND-HEALING SPEED', 'semi', 24, (200, 200, 200), track=5).draw(c, 130, 1112, a)
            rows = [('Low-hostility couples', 1.0, (230, 230, 230), t0 + 0.2), ('High-hostility couples', 0.6, CRIMSON, ww('s3', 'sixty'))]
            for i, (lab, v, col, ts) in enumerate(rows):
                yy = 1162 + i * 70
                TX(lab, 'med', 26, WHITE).draw(c, 130, yy, a)
                p = eout((t - ts) / 0.9) * v
                rrect(c, 470, yy + 6, 400 * p + 0.1, 26, 13); c.set_source_rgba(*rgba(col, a)); c.fill()
                if p > 0.02:
                    TX(f'{int(round(p * 100))}%', 'bold', 30, col).draw(c, 470 + 400 * p + 16, yy, a)
    elif k == 3:
        big_word(c, t, TT['s4']['start'], 'ONE ARGUMENT.', 760, 'black', 104, WHITE, t1=16.9)
        big_word(c, t, ww('s4', 'written'), 'Written into their skin.', 900, 'serifi', 82, AMBER, t1=16.9, track=0)
    elif k == 4:
        t0 = ww('s5', 'biology') - 0.1
        a = appear(t, t0, 0.9) * vanish(t, 23.78, 0.4)
        if a > 0:
            TX('A SHORT DOCUMENTARY', 'semi', 26, AMBER, track=10, shadow=4).draw(c, W / 2, 700, a, 'c')
            sc = lerp(1.08, 1.0, eout((t - t0) / 2.5))
            TX('THE BIOLOGY', 'serifb', 118, WHITE, track=10, shadow=12).draw(c, W / 2, 760, a, 'c', sc)
            TX('OF LOVE', 'serifb', 118, WHITE, track=10, shadow=12).draw(c, W / 2, 890, a, 'c', sc)
            ln = 300 * eout((t - t0 - 0.4) / 1.0)
            c.set_source_rgba(*rgba(AMBER, a)); c.rectangle(W / 2 - ln / 2, 1040, ln, 3); c.fill()
    elif k == 5:
        chapter(c, t, 23.9, 'CHAPTER II  ·  THE LOVE LAB')
        lower_third(c, t, 24.6, 31.6, 'DR. JOHN GOTTMAN', 'Psychologist · University of Washington')
    elif k == 6:
        for wd, txt, y in [('sigh', 'A sigh.', 600), ('smile', 'A smile.', 720), ('hey', '“Hey, look at that.”', 840)]:
            t0 = ww('s7', wd) - 0.25
            big_word(c, t, t0, txt, y, 'serifi', 84, WHITE, t1=38.77, sc_from=1.05, track=0)
    elif k == 7:
        t0 = 38.8
        for i, wd in enumerate(['BIDS', 'FOR', 'CONNECTION']):
            big_word(c, t, t0 + i * 0.22, wd, 640 + i * 150, 'black', 128 if i != 1 else 70, WHITE if i != 2 else AMBER, t1=41.07, track=6)
        ln = 620 * eout((t - t0 - 0.7) / 0.6)
        c.set_source_rgba(*rgba(AMBER, appear(t, t0 + 0.7) * vanish(t, 41.07))); c.rectangle(W / 2 - ln / 2, 1120, ln, 5); c.fill()
    elif k == 8:
        draw_card(c, t, 41.2, 50.87, C['bids'], 470, 42.2, zoom=(0.78, 0.84), rot=-1.0)
        a = appear(t, 44.4, 0.5) * vanish(t, 50.87, 0.3)
        if a > 0:
            for cx, lab, val, col, ts in [(300, 'STILL MARRIED', 86, AMBER, ww('s9', 'eighty-six')), (780, 'DIVORCED', 33, CRIMSON, ww('s10', 'thirty-three'))]:
                p = eout((t - ts) / 1.0)
                ring(c, cx, 1035, 150, p * val / 100, col, a)
                TX(f'{int(round(p * val))}%', 'black', 92, WHITE).draw(c, cx, 975, a, 'c')
                TX(lab, 'semi', 26, (220, 220, 220), track=5, shadow=3).draw(c, cx, 1210, a, 'c')
            TX('How often couples “turned toward” each other’s bids', 'reg', 26, (200, 200, 200), shadow=3).draw(c, W / 2, 1265, a * 0.9, 'c')
    elif k == 9:
        chapter(c, t, 51.0, 'CHAPTER III  ·  CONTEMPT')
        tn = ww('s11', 'not')
        a = appear(t, tn, 0.25) * vanish(t, 56.23, 0.3)
        if a > 0:
            TX('NOT ANGER.', 'black', 96, (235, 235, 235), track=4, shadow=8).draw(c, W / 2, 700, a, 'c')
            sp = eout((t - ww('s11', 'anger') - 0.35) / 0.35)
            if sp > 0:
                c.set_source_rgba(*rgba(CRIMSON, a)); c.rectangle(W / 2 - 300, 756, 600 * sp, 9); c.fill()
        tcn = ww('s11', 'contempt')
        a2 = appear(t, tcn, 0.12) * vanish(t, 56.23, 0.3)
        if a2 > 0:
            shake = 10 * math.exp(-(t - tcn) * 7) * math.sin((t - tcn) * 70)
            TX('CONTEMPT.', 'black', 150, CRIMSON, track=6, shadow=12).draw(c, W / 2 + shake, 860, a2, 'c', lerp(1.25, 1.0, eout((t - tcn) / 0.25)))
    elif k == 10:
        draw_card(c, t, 56.7, 60.72, C['contempt'], 700, 57.3, zoom=(0.86, 0.92), rot=1.2,
                  src='The Gottman Institute, “The Four Horsemen: Contempt”')
    elif k == 11:
        chapter(c, t, 60.85, 'CHAPTER IV  ·  TOUCH')
        lower_third(c, t, 61.6, 67.5, 'THE HAND-HOLDING STUDY', 'Psychological Science · 2006 · fMRI')
        # HUD brackets + scanline
        a = appear(t, 60.9, 0.5) * vanish(t, 67.73, 0.3)
        c.set_source_rgba(*rgba(TEAL, 0.7 * a)); c.set_line_width(3)
        for (x, y, dx, dy) in [(70, 320, 1, 1), (1010, 320, -1, 1), (70, 1520, 1, -1), (1010, 1520, -1, -1)]:
            c.move_to(x, y + dy * 60); c.line_to(x, y); c.line_to(x + dx * 60, y); c.stroke()
        sy = 320 + ((t - 60.9) * 260) % 1200
        g = cairo.LinearGradient(0, sy - 40, 0, sy)
        g.add_color_stop_rgba(0, *rgba(TEAL, 0)); g.add_color_stop_rgba(1, *rgba(TEAL, 0.35 * a))
        c.set_source(g); c.rectangle(70, sy - 40, 940, 40); c.fill()
        ts = ww('s13', 'shock')
        if t > ts and int((t - ts) * 3) % 2 == 0:
            TX('●  THREAT CUE', 'semi', 26, CRIMSON, track=4).draw(c, 100, 350, a * vanish(t, 67.73))
    elif k == 12:
        a = appear(t, 68.0, 0.5) * vanish(t, 74.3, 0.3)
        if a > 0:
            glass(c, 90, 280, 900, 460, a)
            TX("BRAIN'S THREAT RESPONSE", 'semi', 26, TEAL, track=6).draw(c, 130, 312, a)
            rows = [('No hand', 1.0, 68.1), ("Stranger's hand", 0.72, ww('s14', "stranger's")), ("Husband's hand", 0.38, ww('s14', "husband's"))]
            for i, (lab, v, ts) in enumerate(rows):
                yy = 380 + i * 105
                ra = appear(t, ts - 0.1, 0.4)
                TX(lab, 'med', 32, WHITE).draw(c, 130, yy, a * ra)
                p = lerp(1.0, v, eout((t - ts) / 1.0)) if i else eout((t - ts) / 0.8)
                col = CRIMSON if i == 0 else (AMBER if i == 1 else TEAL)
                rrect(c, 130, yy + 52, 800 * p * ra + 0.1, 18, 9); c.set_source_rgba(*rgba(col, a * ra)); c.fill()
            TX('Relative illustration · Coan, Schaefer & Davidson, 2006', 'reg', 21, (170, 170, 170)).draw(c, 130, 702, a)
    elif k == 13:
        draw_card(c, t, 74.35, 77.66, C['hand'], 700, 74.9, zoom=(0.9, 0.98), rot=-1.2,
                  src='Coan, Schaefer & Davidson, Psychological Science, 2006')
    elif k == 14:
        chapter(c, t, 77.8, 'CHAPTER V  ·  85 YEARS')
        lower_third(c, t, 78.4, 87.3, 'HARVARD STUDY OF ADULT DEVELOPMENT', 'Following hundreds of lives since 1938')
        ts = ww('s16', '1938')
        a = appear(t, ts - 0.1, 0.4) * vanish(t, 87.48, 0.4)
        if a > 0:
            yr = int(lerp(1938, 2026, eout((t - ts - 0.6) / 2.4)))
            TX('SINCE', 'semi', 30, AMBER, track=10, shadow=4).draw(c, W / 2, 560, a, 'c')
            TX('1938', 'black', 200, WHITE, track=6, shadow=10).draw(c, W / 2, 600, a, 'c')
            a2 = appear(t, ts + 1.2, 0.5)
            TX(f'{yr - 1938}+ YEARS OF DATA' if yr > 1938 else ' ', 'semi', 34, (230, 230, 230), track=6, shadow=4).draw(c, W / 2, 850, a * a2, 'c')
    elif k == 15:
        a = appear(t, 87.6, 0.5) * vanish(t, 95.72, 0.3)
        if a > 0:
            glass(c, 90, 270, 900, 380, a)
            TX('BEST PREDICTOR OF HEALTH AT 80', 'semi', 26, AMBER, track=5).draw(c, 130, 300, a)
            tc = ww('s17', 'cholesterol')
            ra = appear(t, tc - 0.3, 0.4)
            TX('Cholesterol at 50', 'med', 40, (220, 220, 220)).draw(c, 130, 380, a * ra)
            sp = eout((t - tc - 0.2) / 0.4)
            if sp > 0:
                c.set_source_rgba(*rgba(CRIMSON, a)); c.rectangle(124, 410, 340 * sp, 5); c.fill()
                c.set_source_rgba(*rgba(CRIMSON, a * sp)); c.set_line_width(6)
                c.move_to(900, 384); c.line_to(932, 416); c.move_to(932, 384); c.line_to(900, 416); c.stroke()
            ts = ww('s17', 'satisfied')
            rb = appear(t, ts - 0.3, 0.4)
            if rb > 0:
                rrect(c, 116, 486, 848, 112, 18); c.set_source_rgba(*rgba(AMBER, 0.18 * a * rb)); c.fill()
                TX('Relationship satisfaction', 'bold', 42, WHITE).draw(c, 140, 498, a * rb)
                TX('at 50', 'med', 30, (230, 230, 230)).draw(c, 140, 552, a * rb)
                c.set_source_rgba(*rgba(AMBER, a * rb)); c.set_line_width(7)
                c.move_to(896, 540); c.line_to(912, 558); c.line_to(940, 522); c.stroke()
        draw_card(c, t, 92.6, 95.72, C['harvard'], 990, 93.2, zoom=(0.78, 0.82), rot=1.0)
    elif k == 17:
        big_word(c, t, 100.2, 'TURN TOWARD', 760, 'black', 118, WHITE, t1=102.05, track=6)
        big_word(c, t, 100.45, 'THEM.', 900, 'black', 118, AMBER, t1=102.05, track=6)
    elif k == 18:
        a1 = appear(t, 102.1, 0.5) * vanish(t, 105.6, 0.4)
        TX('Your relationship', 'serifi', 86, WHITE, shadow=10).draw(c, W / 2, 700, a1, 'c')
        TX('is listening.', 'serifi', 86, WHITE, shadow=10).draw(c, W / 2, 800, a1 * appear(t, 102.5, 0.5), 'c')
        TX('And so is your body.', 'serifb', 86, AMBER, shadow=10).draw(c, W / 2, 940, a1 * appear(t, ww('s20', 'and') - 0.1, 0.5), 'c')
        # end card
        e = ease((t - 105.6) / 0.8)
        if e > 0:
            c.set_source_rgba(0.02, 0.02, 0.03, e); c.paint()
            ea = appear(t, 106.0, 0.6) * vanish(t, TOTAL - 0.05, 0.9)
            TX('THE BIOLOGY OF LOVE', 'serifb', 72, WHITE, track=8).draw(c, W / 2, 560, ea, 'c')
            c.set_source_rgba(*rgba(AMBER, ea)); c.rectangle(W / 2 - 80, 680, 160, 3); c.fill()
            TX('SOURCES', 'semi', 24, AMBER, track=8).draw(c, W / 2, 740, ea, 'c')
            src = ['Kiecolt-Glaser et al., Archives of General Psychiatry (2005)',
                   'The Gottman Institute: bids for connection; the Four Horsemen',
                   'Coan, Schaefer & Davidson, Psychological Science (2006)',
                   'Harvard Study of Adult Development; Harvard Gazette (2023)']
            for i, s in enumerate(src):
                TX(s, 'reg', 26, (200, 200, 200)).draw(c, W / 2, 800 + i * 48, ea * appear(t, 106.3 + i * 0.12, 0.5), 'c')
            TX('Follow for more psychology', 'semi', 32, WHITE).draw(c, W / 2, 1080, ea * appear(t, 106.9, 0.6), 'c')

# ------------------------------------------------------------ render
def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout
    return float(out.strip())

def render_shot(k, outdir='shots'):
    sh = SHOTS[k]
    path = CLIPS[sh['clip']]
    dur = sh['t1'] - sh['t0']
    n = round(sh['t1'] * FPS) - round(sh['t0'] * FPS)
    clen = probe(path)
    src = min(sh['src'], max(0, clen - 1.0))
    speed = min(sh['speed'], max(0.35, (clen - src - 0.1) / dur))
    vf = f"setpts=PTS/{speed:.4f},fps={FPS},scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{GRADE}"
    if sh['blur']:
        vf += ",gblur=sigma=22,eq=brightness=-0.16:saturation=0.7"
    vf += ",noise=alls=7:allf=t,tpad=stop_mode=clone:stop_duration=30,format=bgra"
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{src:.3f}', '-i', path, '-an', '-vf', vf,
                            '-f', 'rawvideo', '-pix_fmt', 'bgra', '-'], stdout=subprocess.PIPE)
    tmp = f'{outdir}/shot{k:02d}.part.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    fb = W * H * 4
    f0 = round(sh['t0'] * FPS)
    frame = np.empty((H, W, 4), np.uint8)
    for i in range(n):
        raw = dec.stdout.read(fb)
        if len(raw) < fb: raw = last
        last = raw
        src_img = np.frombuffer(raw, np.uint8).reshape(H, W, 4)
        p = i / max(1, n - 1)
        z = lerp(sh['zoom'][0], sh['zoom'][1], p) if not sh['blur'] else 1.04
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        cv2.warpAffine(src_img, M, (W, H), dst=frame, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        t = (f0 + i) / FPS
        surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H, W * 4)
        c = cairo.Context(surf)
        # transitions
        if sh['tin'] == 'fade' and i < 18:
            c.set_source_rgba(0, 0, 0, 1 - i / 18); c.paint()
        overlays(c, t, k)
        draw_caption(c, t)
        if sh['tin'] == 'flash' and i < 9:
            g = cairo.RadialGradient(W * 0.8, H * 0.25, 50, W * 0.8, H * 0.25, 1400)
            fa = (1 - i / 9) ** 2
            g.add_color_stop_rgba(0, 1, 0.9, 0.7, 0.75 * fa); g.add_color_stop_rgba(1, 1, 0.6, 0.3, 0.15 * fa)
            c.set_source(g); c.paint()
        surf.flush(); del c, surf
        enc.stdin.write(frame.data)
    dec.kill(); enc.stdin.close()
    if enc.wait() == 0:
        os.replace(tmp, f'{outdir}/shot{k:02d}.mp4'); print('done', k, n, f'speed={speed:.2f}')
    else:
        sys.exit(1)

def sfx_events():
    ev = []
    for k, sh in enumerate(SHOTS[1:], 1):
        if sh['tin'] in ('flash',) or k in (5, 6, 12, 15, 17): ev.append({'k': 'whoosh', 't': sh['t0']})
    for tt in [ww('s1', 'forty-two'), ww('s3', 'sixty'), ww('s5', 'biology'), ww('s11', 'contempt'), 100.2]:
        ev.append({'k': 'impact', 't': tt})
    for tt in [9.6, 42.2, 57.3, 74.9, 93.2]: ev.append({'k': 'shimmer', 't': tt})
    for tt in [ww('s11', 'contempt'), ww('s5', 'biology')]: ev.append({'k': 'riser', 't': tt})
    for tt in [1.0, 24.6, 61.6, 78.4, 68.1, ww('s14', "stranger's"), ww('s14', "husband's"), ww('s17', 'cholesterol'), ww('s17', 'satisfied')]:
        ev.append({'k': 'tick', 't': tt})
    json.dump(ev, open('sfx.json', 'w'))

if __name__ == '__main__':
    CAPS = build_captions()
    SUPPRESS[:] = [(13.86, 16.9), (38.77, 41.07), (ww('s11', 'not') - 0.05, 56.23), (100.17, TOTAL)]
    mode = sys.argv[1]
    os.makedirs('shots', exist_ok=True); os.makedirs('stills', exist_ok=True)
    if mode == 'sfx':
        sfx_events(); print('sfx ok')
    elif mode == 'shot':
        for k in map(int, sys.argv[2:]): render_shot(k)
    elif mode == 'still':
        # overlay-only stills on a mid-grey frame for layout checks
        for ts in map(float, sys.argv[2:]):
            k = max(i for i, s in enumerate(SHOTS) if s['t0'] <= ts)
            frame = np.full((H, W, 4), 70, np.uint8); frame[..., 3] = 255
            surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H, W * 4)
            c = cairo.Context(surf); overlays(c, ts, k); draw_caption(c, ts); surf.flush()
            surf.write_to_png(f'stills/o_{ts:06.2f}.png')
