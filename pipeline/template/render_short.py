#!/usr/bin/env python3
"""Short cut (~46s) of 'Why Heartbreak Hurts' — graphics only, word-highlight captions."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np, cv2, cairocffi as cairo, subprocess
import render as R
import render2 as G
from render import TX, rgba, rrect, appear, vanish, eout, ease, lerp, clamp, glass, ww, AMBER, CRIMSON, TEAL, WHITE
VIOLET = G.VIOLET
W, H, FPS = 1080, 1920, 30
TOTAL = 46.0
TT = R.TT
def L(k): return TT[k]['start']

SH = [0.0, L('s2') - 0.15, L('s3') - 0.15, L('s4') - 0.1, L('s5') - 0.1, L('s7') - 0.15, L('s8') - 0.1, L('s9') - 0.1, L('s11') - 0.1, L('s12') - 0.1, TOTAL]
def accent(t):
    if t < SH[3]: return CRIMSON
    if t < SH[6]: return VIOLET
    return AMBER

# ---------------- word-highlight captions
WORDS = []
for x in R.T:
    for i, w in enumerate(x['text'].split()):
        WORDS.append((R.wt(x['id'], i), w))
CH = []
def build():
    caps = R.build_captions(); wi = 0
    for s, e, txt in caps:
        n = len(txt.split()); CH.append((s, e, txt, WORDS[wi:wi + n])); wi += n
SUP = []
def caption(c, t):
    for a, b in SUP:
        if a <= t < b: return
    for s, e, txt, ws in CH:
        if s <= t < e:
            size = 64
            f = R.font('black', size)
            while f.getlength(txt) > 880 and size > 44: size -= 4; f = R.font('black', size)
            x0 = W / 2 - f.getlength(txt) / 2; y = 1370
            a = appear(t, s, 0.08)
            TX(txt, 'black', size, WHITE, shadow=8).draw(c, x0, y, a)
            act = None; pre = ''
            parts = txt.split()
            for j, (wt_, w) in enumerate(ws):
                if wt_ <= t + 0.05: act = j
            if act is not None:
                pre = ' '.join(parts[:act]) + (' ' if act else '')
                TX(parts[act], 'black', size, AMBER).draw(c, x0 + f.getlength(pre), y, a)
            return

# ---------------- extra graphics
def chips(c, t, items, y, t1):
    x = 120
    for lab, ts, col in items:
        a = appear(t, ts, 0.3) * vanish(t, t1, 0.3)
        tx = TX(lab, 'bold', 30, WHITE, track=4); w = tx.tw + 52
        if a > 0:
            rrect(c, x, y, w, 64, 32); c.set_source_rgba(*rgba(col, 0.85 * a)); c.fill()
            tx.draw(c, x + 26, y + 12, a)
        x += w + 18

def results(c, t, t0, t1):
    a = appear(t, t0, 0.4) * vanish(t, t1, 0.3)
    if a <= 0: return
    glass(c, 80, 330, 920, 520, a)
    TX('WHAT HELPED AFTER A BREAKUP?', 'semi', 26, AMBER, track=5).draw(c, 120, 365, a)
    TX('LOVE', 'semi', 24, (190, 190, 200), track=5).draw(c, 690, 430, a, 'c')
    TX('MOOD', 'semi', 24, (190, 190, 200), track=5).draw(c, 870, 430, a, 'c')
    rows = [("Focus on the ex's flaws", '↓', TEAL, '↓', CRIMSON, ww('s9', 'flaws')),
            ('Distraction', '—', (170, 170, 180), '↑', TEAL, ww('s10', 'distraction'))]
    for i, (lab, l, lc, m, mc, ts) in enumerate(rows):
        ra = appear(t, ts - 0.4, 0.35); y = 500 + i * 160
        c.set_source_rgba(1, 1, 1, 0.08 * a * ra); c.rectangle(120, y - 20, 840, 1); c.fill()
        TX(lab, 'bold', 40, WHITE, maxw=480).draw(c, 120, y + 8, a * ra)
        sa = appear(t, ts + 0.2, 0.3)
        G.draw_arrow(c, 690, y + 50, l, lc, a * ra * sa); G.draw_arrow(c, 870, y + 50, m, mc, a * ra * sa)
    TX('Langeslag & Sanchez, 2018', 'reg', 22, (160, 160, 170)).draw(c, 120, 800, a)

def src_tag(c, t, t0, t1, text):
    a = appear(t, t0, 0.4) * vanish(t, t1, 0.3)
    if a <= 0: return
    tx = TX(text, 'med', 24, (220, 220, 225), track=1)
    w = tx.tw + 40
    rrect(c, W / 2 - w / 2, 1240, w, 48, 24); c.set_source_rgba(0, 0, 0, 0.45 * a); c.fill()
    tx.draw(c, W / 2, 1250, a, 'c')

def overlays(c, t, k):
    C = G.cards()
    if k == 0:
        a = appear(t, 0.0, 0.25)
        G.hud_scan(c, t, -0.3, 540, 780, TEAL, 'fMRI · REJECTION STUDY')
        G.polaroid(c, t, 0.15, SH[1] + 0.1, 540, 780)
        src_tag(c, t, 0.6, SH[1], 'University of Michigan · 2011')
    elif k == 1:
        G.venn(c, t, SH[1], SH[2], 760)
        G.ecg(c, t, 1150, CRIMSON, appear(t, SH[1], 0.5) * vanish(t, SH[2], 0.3), speed=420)
    elif k == 2:
        R.draw_card(c, t, SH[2] + 0.02, SH[3], C['kross'], 700, SH[2] + 0.7, zoom=(0.88, 0.97), rot=-1.2, src='Kross et al., PNAS, 2011')
    elif k == 3:
        R.big_word(c, t, SH[3] + 0.02, "WHY CAN'T YOU", 700, 'black', 104, WHITE, t1=SH[4], track=4, sc_from=1.2)
        R.big_word(c, t, SH[3] + 0.25, 'let go?', 830, 'serifi', 130, VIOLET, t1=SH[4], track=0, sc_from=1.2)
    elif k == 4:
        R.draw_card(c, t, SH[4] + 0.02, SH[5], C['fisher'], 640, SH[4] + 1.2, zoom=(0.84, 0.92), rot=-1.0, src='Fisher et al., Journal of Neurophysiology, 2010')
        chips(c, t, [('REWARD', ww('s5', 'reward'), VIOLET), ('CRAVING', ww('s5', 'craving'), (230, 50, 120)),
                     ('ADDICTION', ww('s6', 'cocaine'), CRIMSON)], 1130, SH[5])
    elif k == 5:
        G.clock(c, t, SH[5] + 0.02, SH[6])
    elif k == 6:
        R.big_word(c, t, SH[6] + 0.02, 'SO WHAT', 690, 'black', 124, WHITE, t1=SH[7], track=6, sc_from=1.2)
        R.big_word(c, t, SH[6] + 0.22, 'actually helps?', 830, 'serifi', 112, AMBER, t1=SH[7], track=0, sc_from=1.2)
    elif k == 7:
        results(c, t, SH[7] + 0.02, SH[8])
    elif k == 8:
        G.thousand_dots(c, t, SH[8] + 0.02, SH[9])
        R.big_word(c, t, SH[8] + 0.1, "Healing isn't one decision.", 1270, 'serifi', 70, WHITE, t1=SH[9], track=0, sc_from=1.05)
        R.big_word(c, t, ww('s11', "it's") - 0.1, "It's a thousand small ones.", 1360, 'serifb', 70, AMBER, t1=SH[9], track=0, sc_from=1.05)
    elif k == 9:
        t2 = R.wt('s12', 7)
        a1 = appear(t, SH[9] + 0.02, 0.3) * vanish(t, t2 - 0.05, 0.25)
        TX('If it hurts,', 'serifi', 100, WHITE, shadow=10).draw(c, W / 2, 640, a1, 'c')
        TX("you're not being dramatic.", 'serifb', 80, AMBER, shadow=10).draw(c, W / 2, 770, a1 * appear(t, R.wt('s12', 3) - 0.1, 0.3), 'c')
        a2 = appear(t, t2 - 0.1, 0.4)
        TX("You're wired", 'serifb', 110, WHITE, shadow=12).draw(c, W / 2, 660, a2, 'c', lerp(1.1, 1, eout((t - t2) / 0.6)))
        TX('to connect.', 'serifb', 110, AMBER, shadow=12).draw(c, W / 2, 790, a2 * appear(t, R.wt('s12', 9) - 0.1, 0.3), 'c')
        ea = appear(t, 43.7, 0.5)
        TX('FOLLOW FOR MORE PSYCHOLOGY', 'semi', 28, WHITE, track=6).draw(c, W / 2, 1080, ea, 'c')
        TX('Sources in the description', 'reg', 26, (190, 190, 200)).draw(c, W / 2, 1130, ea, 'c')

def render_shot(k):
    f0, f1 = round(SH[k] * FPS), round(SH[k + 1] * FPS)
    tmp = f'shots/shot{k:02d}.part.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    frame = np.empty((H, W, 4), np.uint8)
    for f in range(f0, f1):
        t = f / FPS; i = f - f0; acc = accent(t)
        np.copyto(frame, G.base_for(acc))
        surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H, W * 4); c = cairo.Context(surf)
        G.bokeh(c, t, acc)
        lx = 900 + 200 * math.sin(t * 0.13); ly = 260 + 120 * math.cos(t * 0.11)
        c.set_source_surface(G.spr(700, acc), lx - 700, ly - 700); c.paint_with_alpha(0.35)
        # subtle camera push on every shot
        overlays(c, t, k)
        caption(c, t)
        if k > 0 and i < 5:
            c.set_source_rgba(1, 0.92, 0.8, 0.35 * (1 - i / 5) ** 2); c.paint()
        surf.flush(); del c, surf
        if k > 0 or True:
            z = 1.0 + 0.025 * (i / max(1, f1 - f0 - 1))
            M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
            frame[:] = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        cv2.add(frame, G.GRAIN[f % 6], dst=frame); cv2.subtract(frame, G.GRAIN[(f + 3) % 6], dst=frame)
        enc.stdin.write(frame.data)
    enc.stdin.close()
    if enc.wait() == 0: os.replace(tmp, f'shots/shot{k:02d}.mp4'); print('done', k, f1 - f0)
    else: sys.exit(1)

if __name__ == '__main__':
    build()
    SUP[:] = [(SH[3], SH[4]), (SH[6], SH[7]), (SH[8], SH[9]), (SH[9], TOTAL)]
    os.makedirs('shots', exist_ok=True); os.makedirs('stills', exist_ok=True)
    if sys.argv[1] == 'shot':
        for k in map(int, sys.argv[2:]): render_shot(k)
    elif sys.argv[1] == 'still':
        for ts in map(float, sys.argv[2:]):
            k = max(i for i in range(len(SH) - 1) if SH[i] <= ts)
            frame = G.base_for(accent(ts)).copy()
            surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H, W * 4); c = cairo.Context(surf)
            G.bokeh(c, ts, accent(ts)); overlays(c, ts, k); caption(c, ts); surf.flush()
            surf.write_to_png(f'stills/s_{ts:05.2f}.png')
