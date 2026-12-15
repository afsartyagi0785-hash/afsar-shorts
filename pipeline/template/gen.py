"""Spec-driven Short: python3 gen.py SPEC.py MODE [args]   (MODE: vo | music | still t.. | shots | mux out.mp4)
A spec is a python file defining LINES, VOICE, SPEED, MUSIC (dict for music.make), STYLE (dict), SHOTS, BEATS.
Times in SHOTS/BEATS are strings: 'L:id' (line start), 'E:id' (line end), 'W:id:word' (word start), with optional +/-offset,
or 'END' (video end). SHOTS: (time, scene, pal, dict(extra)). BEATS: tuples, see draw() below."""
import sys, os, re, runpy, json
LIB = '/home/claude/afsar-shorts/pipeline/lib'; sys.path.insert(0, LIB)
spec_path = os.path.abspath(sys.argv[1]); mode = sys.argv[2]
os.chdir(os.path.dirname(spec_path))
SP = runpy.run_path(spec_path)
if not os.path.exists('timings.json'):
    import tts; tts.make(SP['LINES'], SP['VOICE'], SP['SPEED'], tts_dir='/home/claude/doc/tts')
if mode == 'vo': sys.exit()
if mode == 'music':
    import music; T = json.load(open('timings.json')); music.make(round(min(59.5, T[-1]['end'] + 2.8), 2), **SP['MUSIC']); sys.exit()
import engine as E, scenes as S, scenes2 as S2, scenes3, scenes4 as S4, scenes5 as S5, render as R
from render import ww, appear, vanish, eout, TX, rrect
W, H = E.W, E.H
ST = dict(cap_font='serif', cap_y=1330, cap_size=60, cap_dim=0.5, hl=(255, 210, 140), upper=False, track=0, grain=9, vig=0.6, seed=7,
          tfont='serifb', acc=(255, 210, 140), acc2=(170, 210, 255))
ST.update(SP.get('STYLE', {}))
E.CFG.update(cap=dict(y=ST['cap_y'], size=ST['cap_size'], font=ST['cap_font'], dim=ST['cap_dim'], hl=ST['hl'], maxw=900, upper=ST['upper'], track=ST['track']),
             grain=ST['grain'], vig=ST['vig'], seed=ST['seed'])
TOTAL = round(min(59.5, R.T[-1]['end'] + 2.8), 2)
def tm(s):
    if isinstance(s, (int, float)): return float(s)
    m = re.match(r'^(L|E|W|END)(?::([^:+\-]+(?:-[a-z]+)?)(?::([^+\-]+(?:-[a-z]+)*))?)?([+\-][0-9.]+)?$', s.strip())
    if not m: raise ValueError(s)
    k, lid, word, off = m.groups(); off = float(off) if off else 0.0
    if k == 'L': v = E.L(lid)
    elif k == 'E': v = E.E_(lid)
    elif k == 'W': v = ww(lid, word)
    else: v = TOTAL
    return v + off
ANIMS = {'snow': lambda a=0.8: (lambda c, t: S.snow(c, t, a)), 'stars': lambda: (lambda c, t: S.stars_anim(c, t)),
         'rain': lambda a=0.8: (lambda c, t: S2.rain_anim(c, t, a)), 'motes': lambda a=0.8: (lambda c, t: S2.motes(c, t, a=a)),
         'leaves': lambda a=0.7: (lambda c, t: S2.leaves(c, t, a=a)), 'aurora': lambda a=0.8: (lambda c, t: S4.aurora_anim(c, t, a=a)),
         'fireworks': lambda a=0.8: (lambda c, t: S4.fireworks_anim(c, t, a=a, ymax=900)), 'rays': lambda a=0.6: (lambda c, t: S2.rays(c, t, a=a)),
         'bubbles': lambda a=0.8: (lambda c, t: S5.bubbles_anim(c, t, a=a)), 'twinkle': lambda a=0.9: (lambda c, t: S5.tree_twinkle(c, t, a=a)),
         'pendulum': lambda a=1.0: (lambda c, t: S5.clock_hands(c, t, a=a))}
E.SHOTS = []
for i, sh in enumerate(SP['SHOTS']):
    at, scene, pal = sh[:3]; ex = dict(sh[3]) if len(sh) > 3 else {}
    if 'anim' in ex and isinstance(ex['anim'], str): ex['anim'] = ANIMS[ex['anim']]()
    d = dict(t0=0.0 if i == 0 else tm(at), scene=scene, pal=pal, zoom=(1.0, 1.08), xf=0 if i == 0 else 0.7); d.update(ex); E.SHOTS.append(d)
B = SP['BEATS']
for b in B:
    if b[0] in ('card', 'qcard', 'nocap'): E.SUP.append((tm(b[1]) - 0.1, tm(b[2])))
CARDS = {}
def qcard(c, t, t0, t1, label, text, y, rot=-1.2):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.4)
    if a <= 0: return
    dy = 80 * (1 - eout((t - t0) / 0.7)); w, h = 860, 400
    c.save(); c.translate(W / 2, y + dy); c.rotate(rot * 0.01745)
    for i in range(5): rrect(c, -w / 2 - i * 3 + 6, -h / 2 - i * 3 + 14, w + i * 6, h + i * 6, 12 + i * 3); c.set_source_rgba(0, 0, 0, 0.07 * a); c.fill()
    rrect(c, -w / 2, -h / 2, w, h, 12); c.set_source_rgba(0.965, 0.945, 0.9, a); c.fill()
    TX(label, 'semi', 24, (150, 50, 60), track=6).draw(c, -w / 2 + 56, -h / 2 + 40, a)
    TX(text, 'serifi', 48, (28, 26, 34), maxw=w - 120, gap=1.25).draw(c, -w / 2 + 56, -h / 2 + 120, a)
    c.restore()
def bubble(c, t, t0, t1, text, x, y, anchor='l', col=(255, 220, 200), font='serifi'):
    a = appear(t, t0, 0.35) * vanish(t, t1, 0.35)
    if a <= 0: return
    tx = TX(text, font, 50, (255, 246, 236), shadow=6); w = tx.tw + 70; h = 100
    x0 = x if anchor == 'l' else x - w; dy = 24 * (1 - eout((t - t0) / 0.5))
    rrect(c, x0, y + dy, w, h, 48); c.set_source_rgba(0.06, 0.05, 0.08, 0.55 * a); c.fill_preserve()
    c.set_source_rgba(col[0] / 255, col[1] / 255, col[2] / 255, 0.7 * a); c.set_line_width(2); c.stroke()
    tx.draw(c, x0 + 35, y + dy + 18, a)
def over(c, t, k):
    for b in B:
        kind = b[0]
        if kind == 'title':   # ('title', t0, t1, text, y, size, col, font?, x?, anchor?)
            _, t0, t1, text, y, size, col = b[:7]; font = b[7] if len(b) > 7 else ST['tfont']; x = b[8] if len(b) > 8 else None; an = b[9] if len(b) > 9 else 'c'
            E.title(c, t, tm(t0), tm(t1), text, y, size=size, col=col, font=font, track=0, x=x, anchor=an, rise=18)
        elif kind == 'kicker':  # ('kicker', t0, t1, text, y, col, x?, anchor?)
            _, t0, t1, text, y, col = b[:6]; x = b[6] if len(b) > 6 else None; an = b[7] if len(b) > 7 else 'c'
            E.kicker(c, t, tm(t0), tm(t1), text, y, col, size=27, x=x, anchor=an)
        elif kind == 'counter':  # ('counter', t0, t1, v0, v1, fmt, y, size, col)
            _, t0, t1, v0, v1, fmt, y, size, col = b; E.counter(c, t, tm(t0), tm(t1), v0, v1, fmt, y, size, col, font=ST['tfont'])
        elif kind == 'card':  # ('card', t0, t1, meta, title, authors, quote, y, src)
            _, t0, t1, meta, title, authors, quote, y, src = b
            key = title
            if key not in CARDS: CARDS[key] = R.build_card('journal', meta, title, authors, quote)
            R.draw_card(c, t, tm(t0), tm(t1), CARDS[key], y, tm(t0) + 0.6, rot=(-1.4 if len(CARDS) % 2 else 1.2), src=src)
        elif kind == 'qcard':  # ('qcard', t0, t1, label, text, y)
            _, t0, t1, label, text, y = b; qcard(c, t, tm(t0), tm(t1), label, text, y)
        elif kind == 'bubble':  # ('bubble', t0, t1, text, x, y, anchor)
            _, t0, t1, text, x, y, an = b; bubble(c, t, tm(t0), tm(t1), text, x, y, an, ST['acc'])
        elif kind == 'src':  # ('src', t0, t1, text, y)
            _, t0, t1, text, y = b; E.src(c, t, tm(t0), tm(t1), text, y=y)
        elif kind == 'bars':  # ('bars', t0, t1, [(label, value, col, tstart)], y)
            _, t0, t1, rows, y = b; E.bars(c, t, tm(t0), tm(t1), [(l, v, col, tm(ts)) for l, v, col, ts in rows], y)
        elif kind == 'rule':
            _, t0, t1, y, w, col = b; E.rule(c, t, tm(t0), tm(t1), y, w, col)
        elif kind == 'end':  # ('end', t0, line, col, y)
            _, t0, line, col, y = b; E.endcard(c, t, tm(t0), line, col, y=y, line_font='serifi')
E.OVER = over
E.CFG['total'] = TOTAL
argv = [spec_path] + sys.argv[2:]
if mode == 'shots':  # engine spawns `python script shot k..`: run ourselves with the spec path instead
    ks = sorted(range(len(E.SHOTS)), key=lambda k: -(E.t_end(k) - E.SHOTS[k]['t0'])); grp = [[], []]; load = [0, 0]
    for k in ks:
        i = load.index(min(load)); grp[i].append(k); load[i] += E.t_end(k) - E.SHOTS[k]['t0']
    import subprocess
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), spec_path, 'shot'] + [str(k) for k in g]) for g in grp if g]
    if any(p.wait() for p in ps): sys.exit('shot render failed')
    sys.exit()
E.main(argv, os.path.abspath(__file__))
