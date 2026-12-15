#!/usr/bin/env python3
"""'Why Heartbreak Physically Hurts' - motion-graphics documentary, 1080x1920 30fps."""
import sys, os, math, json, subprocess
import numpy as np, cv2, cairocffi as cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R
from render import (TX, rgba, rrect, appear, vanish, eout, ease, lerp, clamp, ww, TT, glass, ring,
                    lower_third, chapter, big_word, build_card, draw_card, new_surf, AMBER, CRIMSON, TEAL, WHITE)

W, H, FPS = 1080, 1920, 30
TOTAL = 107.0
TAU = 2 * math.pi
VIOLET = (150, 110, 255)

# ------------------------------------------------------------ backgrounds
def make_base(accent):
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(-1, 1, W)[None, :]
    yy = np.linspace(-1, 1, H)[:, None]
    top, bot = np.array([11, 9, 7.]), np.array([20, 15, 12.])  # BGR
    img = top[None, None, :] * (1 - y[..., None]) + bot[None, None, :] * y[..., None]
    glow = np.exp(-((x * 0.9) ** 2 + ((yy + 0.15) * 0.75) ** 2) * 2.2)[..., None]
    acc = np.array(accent[::-1], float)  # RGB->BGR
    img = img + glow * acc * 0.16
    vig = 1 - 0.55 * np.clip((x ** 2 * 0.8 + yy ** 2 * 0.6), 0, 1)[..., None]
    img = np.clip(img * vig, 0, 255).astype(np.uint8)
    out = np.empty((H, W, 4), np.uint8); out[..., :3] = img; out[..., 3] = 255
    return out

BASES = {}
def base_for(acc):
    if acc not in BASES: BASES[acc] = make_base(acc)
    return BASES[acc]

rng = np.random.default_rng(3)
GRAIN = []
for _ in range(6):
    g4 = np.zeros((H, W, 4), np.uint8); g4[..., :3] = rng.integers(0, 14, (H, W, 1), dtype=np.uint8); GRAIN.append(g4)

def sprite(r, col):
    s, c = new_surf(2 * r, 2 * r)
    g = cairo.RadialGradient(r, r, 0, r, r, r)
    g.add_color_stop_rgba(0, *rgba(col, 0.55)); g.add_color_stop_rgba(0.45, *rgba(col, 0.18)); g.add_color_stop_rgba(1, *rgba(col, 0))
    c.set_source(g); c.paint(); return s
SPR = {}
def spr(r, col):
    k = (r, col)
    if k not in SPR: SPR[k] = sprite(r, col)
    return SPR[k]

PART = rng.uniform(0, 1, (34, 6))  # x, y, size, speed, phase, colorpick
def bokeh(c, t, acc):
    for i, (x0, y0, sz, sp, ph, cp) in enumerate(PART):
        r = int(18 + sz * 70)
        x = (x0 * (W + 300) + t * (8 + sp * 18)) % (W + 300) - 150
        y = (y0 * (H + 300) - t * (6 + sp * 14)) % (H + 300) - 150
        a = 0.35 + 0.35 * math.sin(t * (0.4 + sp) + ph * 6)
        col = acc if cp < 0.6 else (255, 236, 210)
        c.set_source_surface(spr(r, col), x - r, y - r); c.paint_with_alpha(clamp(a))

NODES = rng.uniform(0, 1, (60, 4))
def plexus(c, t, col, a=1.0, region=(60, 280, 960, 1300), link=170):
    if a <= 0: return
    x0, y0, w, h = region
    px = x0 + (NODES[:, 0] * w + np.sin(t * 0.3 + NODES[:, 2] * 6) * 40)
    py = y0 + (NODES[:, 1] * h + np.cos(t * 0.25 + NODES[:, 3] * 6) * 40)
    d = np.hypot(px[:, None] - px[None, :], py[:, None] - py[None, :])
    ii, jj = np.where(np.triu(d < link, 1))
    c.set_line_width(1.4)
    for i, j in zip(ii, jj):
        c.set_source_rgba(*rgba(col, a * 0.5 * (1 - d[i, j] / link)))
        c.move_to(px[i], py[i]); c.line_to(px[j], py[j]); c.stroke()
    for i in range(len(px)):
        c.set_source_rgba(*rgba(col, a * 0.9)); c.arc(px[i], py[i], 3, 0, TAU); c.fill()

def ecg(c, t, y, col, a=1.0, speed=260, amp=1.0, flat=0.0):
    if a <= 0: return
    pts = []
    for xi in range(0, W + 1, 6):
        u = ((xi + t * speed) % 520) / 520
        v = 0
        if not flat:
            if 0.40 < u < 0.44: v = -18 * math.sin((u - 0.40) / 0.04 * math.pi)
            elif 0.47 < u < 0.49: v = 30
            elif 0.49 < u < 0.52: v = -170 * math.sin((u - 0.49) / 0.03 * math.pi)
            elif 0.52 < u < 0.55: v = 40 * math.sin((u - 0.52) / 0.03 * math.pi)
            elif 0.62 < u < 0.70: v = -30 * math.sin((u - 0.62) / 0.08 * math.pi)
        pts.append((xi, y + v * amp))
    for lw, al in ((14, 0.10), (7, 0.22), (3, 0.95)):
        c.set_line_width(lw); c.set_source_rgba(*rgba(col, a * al))
        c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.stroke()

def hud_scan(c, t, t0, cx, cy, col, label):
    a = appear(t, t0, 0.5)
    if a <= 0: return
    for i, r in enumerate((150, 230, 310)):
        c.set_source_rgba(*rgba(col, a * (0.5 - i * 0.12))); c.set_line_width(2)
        c.arc(cx, cy, r * eout((t - t0) / (0.6 + i * 0.2)), 0, TAU); c.stroke()
    ang = (t - t0) * 1.6
    c.set_source_rgba(*rgba(col, a * 0.9)); c.set_line_width(6)
    c.arc(cx, cy, 270, ang, ang + 1.1); c.stroke()
    c.arc(cx, cy, 190, -ang * 1.3, -ang * 1.3 + 0.7); c.stroke()
    c.set_line_width(1.5); c.set_source_rgba(*rgba(col, a * 0.5))
    c.move_to(cx - 360, cy); c.line_to(cx + 360, cy); c.move_to(cx, cy - 360); c.line_to(cx, cy + 360); c.stroke()
    sy = cy - 330 + ((t - t0) * 220) % 660
    g = cairo.LinearGradient(0, sy - 50, 0, sy)
    g.add_color_stop_rgba(0, *rgba(col, 0)); g.add_color_stop_rgba(1, *rgba(col, 0.35 * a))
    c.set_source(g); c.rectangle(cx - 330, sy - 50, 660, 50); c.fill()
    TX(label, 'semi', 24, col, track=5).draw(c, 90, 330, a)
    if int((t - t0) * 2.5) % 2 == 0:
        TX('● REC', 'semi', 24, CRIMSON, track=3).draw(c, 900, 330, a)

def polaroid(c, t, t0, t1, cx, cy):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.3)
    if a <= 0: return
    c.save(); c.translate(cx, cy + 60 * (1 - eout((t - t0) / 0.6))); c.rotate(math.radians(-4 + 2 * eout((t - t0) / 1.0)))
    for i in range(5):
        rrect(c, -150 - i * 3, -175 - i * 3 + 14, 300 + 6 * i, 370 + 6 * i, 8); c.set_source_rgba(0, 0, 0, 0.08 * a); c.fill()
    rrect(c, -150, -175, 300, 370, 6); c.set_source_rgba(0.95, 0.93, 0.89, a); c.fill()
    g = cairo.LinearGradient(0, -155, 0, 115)
    g.add_color_stop_rgba(0, 0.16, 0.15, 0.18, a); g.add_color_stop_rgba(1, 0.06, 0.05, 0.07, a)
    c.set_source(g); c.rectangle(-130, -155, 260, 270); c.fill()
    # silhouette of a head and shoulders (abstract)
    c.set_source_rgba(0, 0, 0, 0.55 * a); c.arc(0, -40, 52, 0, TAU); c.fill()
    c.move_to(-110, 115); c.curve_to(-100, 20, 100, 20, 110, 115); c.close_path(); c.fill()
    TX('the ex', 'serifi', 34, (40, 40, 44)).draw(c, 0, 128, a, 'c')
    c.restore()

def venn(c, t, t0, t1, cy):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.35)
    if a <= 0: return
    p = eout((t - t0 - 0.2) / 1.4)
    dx = lerp(260, 120, p)
    for sx, col, lab in ((-1, CRIMSON, 'PHYSICAL\nPAIN'), (1, VIOLET, 'REJECTION')):
        x = W / 2 + sx * dx
        c.set_source_rgba(*rgba(col, 0.16 * a)); c.arc(x, cy, 220, 0, TAU); c.fill()
        c.set_source_rgba(*rgba(col, 0.9 * a)); c.set_line_width(3); c.arc(x, cy, 220, 0, TAU); c.stroke()
        for k, ln in enumerate(lab.split('\n')):
            TX(ln, 'semi', 28, WHITE, track=4).draw(c, x + sx * 120, cy - 20 + k * 36 - (18 if '\n' in lab else 0), a, 'c')
    ov = appear(t, t0 + 1.4, 0.6)
    if ov > 0:
        c.save(); c.arc(W / 2 - dx, cy, 220, 0, TAU); c.clip()
        c.set_source_rgba(*rgba(AMBER, 0.45 * a * ov * (0.8 + 0.2 * math.sin(t * 5)))); c.arc(W / 2 + dx, cy, 220, 0, TAU); c.fill()
        c.restore()
        TX('OVERLAP', 'black', 30, WHITE, track=5).draw(c, W / 2, cy - 18, a * ov, 'c')

def cyberball(c, t, t0, t1):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.3)
    if a <= 0: return
    P = {'A': (300, 520), 'B': (780, 520), 'Y': (540, 900)}
    u = t - t0
    excluded = u > 2.4
    seq = ['A', 'Y', 'B', 'A', 'B', 'A', 'B', 'A', 'B', 'A', 'B', 'A', 'B'] if True else []
    seg = 0.7
    k = int(u / seg) % (len(seq) - 1); f = (u % seg) / seg
    s0, s1 = seq[k], seq[k + 1]
    if excluded:
        s0, s1 = ('A', 'B') if int(u / seg) % 2 == 0 else ('B', 'A')
    (x0, y0), (x1, y1) = P[s0], P[s1]
    bx = lerp(x0, x1, ease(f)); by = lerp(y0, y1, ease(f)) - math.sin(f * math.pi) * 120
    for key, (x, y) in P.items():
        you = key == 'Y'
        dim = 0.35 if (you and excluded) else 1.0
        col = (AMBER if not you else (TEAL if not excluded else (120, 120, 130)))
        c.set_source_rgba(*rgba(col, 0.18 * a * dim)); c.arc(x, y, 80, 0, TAU); c.fill()
        c.set_source_rgba(*rgba(col, a * dim)); c.set_line_width(4); c.arc(x, y, 80, 0, TAU); c.stroke()
        TX('YOU' if you else 'PLAYER', 'bold', 28, WHITE, track=4).draw(c, x, y - 18, a * dim, 'c')
    c.set_source_rgba(*rgba(WHITE, a)); c.arc(bx, by, 16, 0, TAU); c.fill()
    if excluded:
        ea = appear(t, t0 + 2.6, 0.4)
        TX('EXCLUDED', 'black', 40, CRIMSON, track=8).draw(c, 540, 1010, a * ea, 'c')

def thousand_dots(c, t, t0, t1):
    a = appear(t, t0, 0.4) * vanish(t, t1, 0.4)
    if a <= 0: return
    p = clamp((t - t0 - 0.3) / 3.6)
    cols, rows = 25, 40
    x0, y0, sp = 276, 330, 22
    n_on = int(p * cols * rows)
    for i in range(cols * rows):
        r, cc = divmod(i, cols)
        on = i < n_on
        c.set_source_rgba(*rgba(AMBER if on else (90, 90, 100), a * (0.95 if on else 0.35)))
        c.arc(x0 + cc * sp, y0 + r * sp, 5 if on else 3, 0, TAU); c.fill()

def clock(c, t, t0, t1):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.3)
    if a <= 0: return
    rrect(c, 330, 380, 420, 760, 60); c.set_source_rgba(*rgba(VIOLET, 0.07 * a)); c.fill_preserve()
    c.set_source_rgba(*rgba(VIOLET, 0.6 * a)); c.set_line_width(3); c.stroke()
    TX('2:07', 'light', 150, WHITE, track=2).draw(c, 540, 470, a, 'c')
    TX('AM', 'semi', 34, (200, 200, 210), track=8).draw(c, 540, 650, a, 'c')
    na = appear(t, t0 + 0.8, 0.4)
    glass(c, 360, 760, 360, 110, a * na, r=22)
    TX('Opened their profile', 'semi', 26, WHITE).draw(c, 390, 782, a * na)
    TX('again', 'reg', 24, (180, 180, 190)).draw(c, 390, 820, a * na)

def results_table(c, t, t0, t1):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.35)
    if a <= 0: return
    glass(c, 80, 300, 920, 560, a)
    TX('WHAT HELPED AFTER A BREAKUP?', 'semi', 26, AMBER, track=5).draw(c, 120, 335, a)
    TX('LOVE', 'semi', 24, (190, 190, 200), track=5).draw(c, 690, 400, a, 'c')
    TX('MOOD', 'semi', 24, (190, 190, 200), track=5).draw(c, 870, 400, a, 'c')
    rows = [("Focus on the ex's flaws", '↓', CRIMSON if False else TEAL, '↓', CRIMSON, ww('s15', 'flaws')),
            ('Distraction', '—', (170, 170, 180), '↑', TEAL, ww('s16', 'distraction'))]
    for i, (lab, l, lc, m, mc, ts) in enumerate(rows):
        ra = appear(t, ts - 0.3, 0.4)
        y = 470 + i * 170
        c.set_source_rgba(1, 1, 1, 0.08 * a * ra); c.rectangle(120, y - 20, 840, 1); c.fill()
        TX(lab, 'bold', 38, WHITE, maxw=480).draw(c, 120, y + 10, a * ra)
        for x, sym, col in ((690, l, lc), (870, m, mc)):
            sa = appear(t, ts + 0.3, 0.3)
            draw_arrow(c, x, y + 50, sym, col, a * ra * sa)
    TX('Langeslag & Sanchez, 2018', 'reg', 22, (160, 160, 170)).draw(c, 120, 810, a)

def draw_arrow(c, x, y, sym, col, a):
    if a <= 0: return
    c.set_source_rgba(*rgba(col, a)); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if sym == '—':
        c.move_to(x - 30, y); c.line_to(x + 30, y); c.stroke()
    else:
        d = 1 if sym == '↓' else -1
        c.move_to(x, y - 36 * d); c.line_to(x, y + 36 * d); c.stroke()
        c.move_to(x - 24, y + 12 * d); c.line_to(x, y + 36 * d); c.line_to(x + 24, y + 12 * d); c.stroke()
    c.set_line_cap(cairo.LINE_CAP_BUTT)

def speaker_quote(c, t, t0, t1):
    a = appear(t, t0, 0.6) * vanish(t, t1, 0.35)
    if a <= 0: return
    TX('“', 'serifb', 260, AMBER).draw(c, 540, 330, a * 0.9, 'c')
    sc = lerp(1.04, 1.0, eout((t - t0) / 2))
    TX('Love regulation doesn’t work like an on/off switch.', 'serifi', 78, WHITE, maxw=860, align='center', gap=1.18, shadow=8).draw(c, 540, 560, a, 'c', sc)
    la = appear(t, t0 + 0.8, 0.5)
    c.set_source_rgba(*rgba(AMBER, a * la)); c.rectangle(480, 880, 120 * la, 3); c.fill()
    TX('SANDRA LANGESLAG', 'bold', 30, WHITE, track=5).draw(c, 540, 910, a * la, 'c')
    TX('Lead researcher, University of Missouri–St. Louis', 'reg', 26, (190, 190, 200)).draw(c, 540, 958, a * la, 'c')

# ------------------------------------------------------------ cards
CARDS = {}
def cards():
    if CARDS: return CARDS
    CARDS['kross'] = build_card('journal', 'PNAS · VOL. 108 · 2011',
        'Social Rejection Shares Somatosensory Representations with Physical Pain',
        'Ethan Kross, Marc G. Berman, Walter Mischel, Edward E. Smith, Tor D. Wager',
        '“…areas that support the sensory components of physical pain … become active.”')
    CARDS['eis'] = build_card('journal', 'SCIENCE · VOL. 302 · 2003',
        'Does Rejection Hurt? An fMRI Study of Social Exclusion',
        'Naomi I. Eisenberger, Matthew D. Lieberman, Kipling D. Williams',
        '“…the anterior cingulate cortex (ACC) was more active during exclusion than during inclusion…”')
    CARDS['fisher'] = build_card('journal', 'JOURNAL OF NEUROPHYSIOLOGY · VOL. 104 · 2010',
        'Reward, Addiction, and Emotion Regulation Systems Associated with Rejection in Love',
        'Helen E. Fisher, Lucy L. Brown, Arthur Aron, Greg Strong, Debra Mashek',
        '“…areas involved in cocaine addiction may help explain the obsessive behaviors…”')
    return CARDS

# ------------------------------------------------------------ timeline
def sec_accent(t):
    if t < 29.64: return CRIMSON
    if t < 45.64: return TEAL
    if t < 71.28: return VIOLET
    return AMBER

SH = [0.0, 7.36, 11.71, 16.78, 23.78, 29.64, 35.91, 43.12, 45.64, 51.30, 57.08, 63.69, 71.28, 78.96, 88.25, 93.98, 98.20, TOTAL]
FLASH = {5, 8, 12}

def overlays(c, t, k):
    C = cards()
    if k == 0:
        ecg(c, t, 780, CRIMSON, appear(t, 0.2, 1.0) * vanish(t, 7.36, 0.3))
        chapter(c, t, 0.6, 'CHAPTER I  ·  THE SCAN')
        big_word(c, t, ww('s1', 'dumped'), 'JUST DUMPED.', 1010, 'black', 100, WHITE, t1=7.36, track=4)
        lower_third(c, t, 1.4, 7.2, 'UNIVERSITY OF MICHIGAN', 'Social rejection study · 2011')
    elif k == 1:
        hud_scan(c, t, 7.4, 540, 760, TEAL, 'fMRI  ·  REJECTION TASK')
        polaroid(c, t, ww('s2', 'photo') - 0.2, 11.71, 540, 760)
    elif k == 2:
        a = appear(t, 11.8, 0.4) * vanish(t, 16.78, 0.3)
        TX('PHYSICAL PAIN TASK', 'semi', 26, CRIMSON, track=6).draw(c, 540, 420, a, 'c')
        p = eout((t - ww('s3', 'painfully') + 0.2) / 1.6)
        rrect(c, 470, 520, 140, 620, 70); c.set_source_rgba(1, 1, 1, 0.07 * a); c.fill_preserve()
        c.set_source_rgba(1, 1, 1, 0.3 * a); c.set_line_width(2); c.stroke()
        hh = 560 * p
        g = cairo.LinearGradient(0, 1110, 0, 1110 - 560)
        g.add_color_stop_rgba(0, *rgba(AMBER, a)); g.add_color_stop_rgba(1, *rgba(CRIMSON, a))
        c.set_source(g); rrect(c, 490, 1110 - hh, 100, hh + 0.1, 50); c.fill()
        TX('HEAT', 'black', 60, WHITE, track=8).draw(c, 540, 1170, a * appear(t, ww('s3', 'hot'), 0.3), 'c')
    elif k == 3:
        venn(c, t, 16.85, 20.6, 760)
        draw_card(c, t, 20.4, 23.78, C['kross'], 720, 21.0, zoom=(0.86, 0.92), rot=-1.2,
                  src='Kross et al., PNAS, 2011')
    elif k == 4:
        big_word(c, t, ww('s5', 'heartbreak') - 0.3, 'Heartbreak', 600, 'serifi', 96, (220, 220, 225), t1=29.64, track=0)
        big_word(c, t, ww('s5', 'treats') - 0.2, 'YOUR BRAIN TREATS IT', 760, 'black', 70, WHITE, t1=29.64, track=4)
        big_word(c, t, ww('s5', 'injury'), 'LIKE AN INJURY.', 870, 'black', 96, CRIMSON, t1=29.64, track=4)
    elif k == 5:
        chapter(c, t, 29.8, 'CHAPTER II  ·  LEFT OUT')
        cyberball(c, t, 30.4, 35.91)
        lower_third(c, t, 30.2, 35.7, 'UCLA', 'The “Cyberball” experiment · 2003')
    elif k == 6:
        plexus(c, t, TEAL, appear(t, 35.95, 0.8) * vanish(t, 43.12, 0.4) * 0.6)
        draw_card(c, t, 36.0, 43.12, C['eis'], 720, 37.0, zoom=(0.86, 0.94), rot=1.0,
                  src='Eisenberger, Lieberman & Williams, Science, 2003')
    elif k == 7:
        big_word(c, t, 43.15, 'SO WHY IS IT', 700, 'black', 92, WHITE, t1=45.64, track=4)
        big_word(c, t, 43.6, 'SO HARD', 820, 'black', 120, VIOLET, t1=45.64, track=6)
        big_word(c, t, 44.1, 'TO LET GO?', 960, 'black', 92, WHITE, t1=45.64, track=4)
    elif k == 8:
        chapter(c, t, 45.8, 'CHAPTER III  ·  CRAVING')
        plexus(c, t, VIOLET, appear(t, 45.7, 0.8) * vanish(t, 51.3, 0.4) * 0.5)
        a = appear(t, ww('s9', 'rejected') - 0.2, 0.5) * vanish(t, 51.3, 0.3)
        TX('15', 'black', 220, WHITE, shadow=10).draw(c, 540, 560, a, 'c')
        TX('PEOPLE · REJECTED · STILL IN LOVE', 'semi', 28, VIOLET, track=5).draw(c, 540, 830, a, 'c')
        lower_third(c, t, 46.4, 51.1, 'DR. HELEN FISHER', 'Biological anthropologist · Rutgers · 2010')
    elif k == 9:
        a = appear(t, 51.35, 0.4) * vanish(t, 57.08, 0.3)
        if a > 0:
            p = eout((t - ww('s10', 'eighty-five')) / 1.2)
            c.save(); c.set_line_width(30)
            ring(c, 540, 760, 260, p * 0.85, VIOLET, a); c.restore()
            TX(f'{int(round(p * 85))}%', 'black', 150, WHITE).draw(c, 540, 655, a, 'c')
            TX('OF WAKING HOURS', 'semi', 30, (220, 220, 230), track=6).draw(c, 540, 1060, a, 'c')
            TX('spent thinking about that one person', 'reg', 30, (190, 190, 200)).draw(c, 540, 1110, a, 'c')
    elif k == 10:
        draw_card(c, t, 57.1, 63.69, C['fisher'], 680, 58.2, zoom=(0.86, 0.93), rot=-1.0,
                  src='Fisher et al., Journal of Neurophysiology, 2010')
        for i, (wd, lab) in enumerate((('reward', 'REWARD'), ('craving', 'CRAVING'), ('cocaine', 'ADDICTION'))):
            ta = appear(t, ww('s11', wd) - 0.1, 0.3) * vanish(t, 63.69, 0.3)
            x = 230 + i * 310
            if ta > 0:
                rrect(c, x - 125, 1150, 250, 64, 32); c.set_source_rgba(*rgba(VIOLET, 0.25 * ta)); c.fill_preserve()
                c.set_source_rgba(*rgba(VIOLET, ta)); c.set_line_width(2); c.stroke()
                TX(lab, 'bold', 28, WHITE, track=4).draw(c, x, 1166, ta, 'c')
    elif k == 11:
        clock(c, t, 63.75, ww('s12', 'weakness') - 0.4)
        big_word(c, t, ww('s12', 'weakness') - 0.3, "IT ISN'T WEAKNESS.", 700, 'black', 84, WHITE, t1=71.28, track=4)
        big_word(c, t, ww('s12', 'withdrawal'), 'WITHDRAWAL.', 860, 'black', 120, VIOLET, t1=71.28, track=6)
    elif k == 12:
        big_word(c, t, 71.3, 'SO WHAT', 680, 'black', 110, WHITE, t1=73.4, track=6)
        big_word(c, t, 71.7, 'ACTUALLY HELPS?', 820, 'black', 92, AMBER, t1=73.4, track=4)
        chapter(c, t, 73.3, 'CHAPTER IV  ·  LETTING GO')
        lower_third(c, t, 73.8, 78.8, 'UNIV. OF MISSOURI–ST. LOUIS', 'Breakup recovery study · 2018')
        ecg(c, t, 900, AMBER, appear(t, 74.0, 1.0) * vanish(t, 78.96, 0.4) * 0.6, speed=160, amp=0.5)
    elif k == 13:
        results_table(c, t, 79.0, 88.25)
    elif k == 14:
        speaker_quote(c, t, 88.3, 93.98)
    elif k == 15:
        thousand_dots(c, t, 94.0, 98.2)
        big_word(c, t, 94.1, "Healing isn't one decision.", 1630 - 300, 'serifi', 70, WHITE, t1=98.2, track=0)
        big_word(c, t, ww('s18', "it's") - 0.1, "It's a thousand small ones.", 1720 - 300, 'serifb', 70, AMBER, t1=98.2, track=0)
    elif k == 16:
        a1 = appear(t, 98.25, 0.5) * vanish(t, 103.6, 0.5)
        TX('If it hurts,', 'serifi', 90, WHITE, shadow=10).draw(c, 540, 600, a1, 'c')
        TX("you're not being dramatic.", 'serifi', 76, WHITE, shadow=10).draw(c, 540, 710, a1 * appear(t, 99.0, 0.5), 'c')
        a2 = appear(t, ww('s20', 'proof') - 0.3, 0.6)
        plexus(c, t, AMBER, a2 * vanish(t, 103.6, 0.5) * 0.7, region=(60, 900, 960, 700), link=200)
        TX('It’s proof of how deeply', 'serifb', 72, AMBER, shadow=10).draw(c, 540, 860, a1 * a2, 'c')
        TX('we’re wired to connect.', 'serifb', 72, AMBER, shadow=10).draw(c, 540, 950, a1 * appear(t, ww('s20', 'wired') - 0.2, 0.5), 'c')
        e = ease((t - 103.6) / 0.7)
        if e > 0:
            c.set_source_rgba(0.02, 0.02, 0.03, e); c.paint()
            ea = appear(t, 104.0, 0.6) * vanish(t, TOTAL - 0.05, 0.8)
            TX('WHY HEARTBREAK HURTS', 'serifb', 64, WHITE, track=6).draw(c, 540, 560, ea, 'c')
            c.set_source_rgba(*rgba(AMBER, ea)); c.rectangle(460, 670, 160, 3); c.fill()
            TX('SOURCES', 'semi', 24, AMBER, track=8).draw(c, 540, 720, ea, 'c')
            src = ['Kross et al., PNAS (2011)', 'Eisenberger, Lieberman & Williams, Science (2003)',
                   'Fisher et al., Journal of Neurophysiology (2010)', 'Langeslag & Sanchez (2018)']
            for i, s in enumerate(src):
                TX(s, 'reg', 28, (205, 205, 210)).draw(c, 540, 780 + i * 50, ea * appear(t, 104.3 + i * 0.12, 0.5), 'c')
            TX('Follow for more psychology', 'semi', 32, WHITE).draw(c, 540, 1060, ea * appear(t, 104.9, 0.6), 'c')

def render_shot(k, outdir='shots'):
    f0, f1 = round(SH[k] * FPS), round(SH[k + 1] * FPS)
    tmp = f'{outdir}/shot{k:02d}.part.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    frame = np.empty((H, W, 4), np.uint8)
    for f in range(f0, f1):
        t = f / FPS; i = f - f0
        acc = sec_accent(t)
        np.copyto(frame, base_for(acc))
        surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H, W * 4)
        c = cairo.Context(surf)
        bokeh(c, t, acc)
        # slow light leak
        lx = 900 + 200 * math.sin(t * 0.13); ly = 260 + 120 * math.cos(t * 0.11)
        c.set_source_surface(spr(700, acc), lx - 700, ly - 700); c.paint_with_alpha(0.35)
        overlays(c, t, k)
        R.draw_caption(c, t)
        if k in FLASH and i < 9:
            fa = (1 - i / 9) ** 2
            c.set_source_rgba(1, 0.92, 0.8, 0.55 * fa); c.paint()
        surf.flush(); del c, surf
        g = GRAIN[f % 6]
        cv2.add(frame, g, dst=frame); cv2.subtract(frame, GRAIN[(f + 3) % 6], dst=frame)
        enc.stdin.write(frame.data)
    enc.stdin.close()
    if enc.wait() == 0:
        os.replace(tmp, f'{outdir}/shot{k:02d}.mp4'); print('done', k, f1 - f0)
    else: sys.exit(1)

def sfx_events():
    ev = [{'k': 'whoosh', 't': SH[k]} for k in range(1, len(SH) - 1)]
    for tt in [ww('s1', 'dumped'), ww('s5', 'injury'), ww('s10', 'eighty-five'), ww('s12', 'withdrawal'), 71.3]:
        ev.append({'k': 'impact', 't': tt})
    for tt in [21.0, 37.0, 58.2]: ev.append({'k': 'shimmer', 't': tt})
    for tt in [ww('s12', 'withdrawal'), ww('s5', 'injury')]: ev.append({'k': 'riser', 't': tt})
    for tt in [1.4, 30.2, 46.4, 73.8, ww('s15', 'flaws'), ww('s16', 'distraction'), ww('s11', 'reward'), ww('s11', 'craving'), ww('s11', 'cocaine')]:
        ev.append({'k': 'tick', 't': tt})
    json.dump(ev, open('sfx.json', 'w'))

if __name__ == '__main__':
    R.CAPS = R.build_captions()
    R.SUPPRESS[:] = [(23.78, 29.64), (43.12, 45.64), (ww('s12', 'weakness') - 0.4, 78.96), (88.25, TOTAL)]
    os.makedirs('shots', exist_ok=True); os.makedirs('stills', exist_ok=True)
    mode = sys.argv[1]
    if mode == 'sfx': sfx_events(); print('sfx ok')
    elif mode == 'shot':
        for k in map(int, sys.argv[2:]): render_shot(k)
    elif mode == 'still':
        for ts in map(float, sys.argv[2:]):
            k = max(i for i in range(len(SH) - 1) if SH[i] <= ts)
            frame = base_for(sec_accent(ts)).copy()
            surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H, W * 4)
            c = cairo.Context(surf); bokeh(c, ts, sec_accent(ts))
            lx = 900 + 200 * math.sin(ts * 0.13); ly = 260 + 120 * math.cos(ts * 0.11)
            c.set_source_surface(spr(700, sec_accent(ts)), lx - 700, ly - 700); c.paint_with_alpha(0.35)
            overlays(c, ts, k); R.draw_caption(c, ts); surf.flush()
            surf.write_to_png(f'stills/s_{ts:06.2f}.png')
