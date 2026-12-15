#!/usr/bin/env python3
"""Long video 2 - Why It's So Hard to Leave (Even When You Know). 16:9, 24 fps, warm crimson/gold, roman-numeral chapters."""
import sys, math
sys.path.insert(0, '/home/claude/afsar-shorts/pipeline/lib')
sys.path.insert(0, '/home/claude/afsar-shorts/work/long2')
import engine as E
E.landscape(24)
import scenes as S, scenes2 as S2, scenes3, scenes4, scenes5, scenes6
import cairocffi as cairo
from engine import R, TX, L, E_, appear, vanish, eout, ease, lerp, clamp, ww, WHITE, title, kicker, src, counter, card, endcard, rule, rrect, rgba
from lines import CH, LINES
W, H = E.W, E.H

GOLD = (236, 196, 128); ROSE = (232, 160, 140); CREAM = (246, 232, 214); DIM = (200, 186, 170)
E.CFG.update(cap=dict(y=952, size=44, font='serif', dim=0.55, hl=WHITE, maxw=1500, upper=False, track=0), grain=4, vig=0.5, seed=77, fade_out=2.0)
E.CFG['total'] = round(R.T[-1]['end'] + 6.5, 2)

ids = [x[0] for x in LINES]
def nxt(k): i = ids.index(k); return ids[i + 1] if i + 1 < len(ids) else None
def prev_end(k): i = ids.index(k); return E_(ids[i - 1]) if i else 0.0

# ------------------------------------------------------------------ shots: one per line, scenes chosen per chapter
PLAN = {
 'o1': ('hallway_doors', 'crimson', 0.5, (1.0, 1.08), (0, 0), 0, 1.0), 'o2': ('rain_window', 'crimson', 0.55, (1.0, 1.05), (40, 0), 0, 1.0),
 'o2b': ('kitchen_night', 'gold', 0.5, (1.0, 1.06), (-30, 0), 0, 0.9), 'o3': ('sofa_lamp', 'crimson', 0.5, (1.05, 1.0), (0, 0), 0, 1.0),
 'o4': ('hallway_doors', 'crimson', 0.5, (1.15, 1.25), (0, 0), 0, 1.0), 'o5': ('fog_tree', 'crimson', 0.6, (1.0, 1.06), (50, 0), 0, 1.0),
 'o6': ('rain_window', 'crimson', 0.55, (1.0, 1.05), (0, 0), 6, 0.5),
 'a1': ('notebook_lamp', 'gold', 0.55, (1.0, 1.06), (0, 0), 0, 1.0), 'a2': ('two_chairs', 'gold', 0.5, (1.0, 1.05), (30, 0), 0, 1.0),
 'a3': ('notebook_lamp', 'gold', 0.5, (1.1, 1.12), (0, 0), 9, 0.45), 'a4': ('notebook_lamp', 'gold', 0.5, (1.12, 1.14), (0, 0), 9, 0.45),
 'a5': ('notebook_lamp', 'gold', 0.5, (1.14, 1.16), (0, 0), 9, 0.45), 'a5b': ('sofa_lamp', 'gold', 0.5, (1.0, 1.06), (-40, 0), 0, 0.9),
 'a6': ('two_chairs', 'gold', 0.5, (1.1, 1.14), (0, 0), 10, 0.45), 'a7': ('two_chairs', 'gold', 0.5, (1.14, 1.16), (0, 0), 10, 0.45),
 'a8': ('two_chairs', 'gold', 0.5, (1.16, 1.18), (0, 0), 10, 0.45), 'a9': ('city_bokeh', 'crimson', 0.6, (1.0, 1.04), (0, 0), 3, 0.6),
 'a10': ('sofa_lamp', 'crimson', 0.5, (1.0, 1.1), (0, 0), 0, 0.9),
 'b1': ('theater_seats', 'crimson', 0.5, (1.0, 1.06), (0, 0), 0, 1.0), 'b2': ('theater_seats', 'crimson', 0.5, (1.12, 1.16), (0, 0), 6, 0.55),
 'b3': ('theater_seats', 'crimson', 0.5, (1.25, 1.3), (0, -20), 0, 1.0), 'b4': ('theater_seats', 'crimson', 0.5, (1.05, 1.08), (0, 0), 11, 0.4),
 'b4b': ('stage', 'gold', 0.5, (1.0, 1.05), (0, 0), 0, 0.85), 'b5': ('theater_seats', 'crimson', 0.5, (1.1, 1.0), (0, 0), 0, 0.85),
 'b6': ('kitchen_night', 'crimson', 0.5, (1.0, 1.06), (0, 0), 0, 0.9), 'b7': ('rain_window', 'crimson', 0.55, (1.05, 1.1), (-40, 0), 0, 1.0),
 'b8': ('open_door', 'gold', 0.5, (1.0, 1.04), (0, 0), 0, 0.7),
 'c1': ('bare_room', 'crimson', 0.55, (1.0, 1.06), (0, 0), 0, 1.0), 'c2': ('bare_room', 'crimson', 0.55, (1.1, 1.12), (0, 0), 10, 0.45),
 'c3': ('bare_room', 'crimson', 0.55, (1.12, 1.14), (0, 0), 10, 0.45), 'c4': ('bare_room', 'crimson', 0.55, (1.14, 1.16), (0, 0), 10, 0.45),
 'c5': ('winter_window', 'crimson', 0.5, (1.0, 1.06), (0, 0), 0, 0.8), 'c5b': ('bare_room', 'crimson', 0.55, (1.2, 1.3), (60, 0), 0, 1.0),
 'c6': ('winter_window', 'crimson', 0.5, (1.1, 1.0), (0, 0), 0, 0.85),
 'd1': ('park_bench', 'crimson', 0.55, (1.0, 1.06), (0, 0), 0, 1.0), 'd2': ('park_bench', 'crimson', 0.55, (1.1, 1.12), (0, 0), 10, 0.45),
 'd2b': ('park_bench', 'crimson', 0.55, (1.12, 1.14), (0, 0), 10, 0.45), 'd3': ('park_bench', 'crimson', 0.55, (1.14, 1.16), (0, 0), 10, 0.45),
 'd4': ('two_chairs', 'crimson', 0.5, (1.0, 1.05), (0, 0), 0, 0.9), 'd5': ('lantern_path', 'gold', 0.5, (1.0, 1.06), (0, 0), 0, 0.55),
 'd6': ('two_chairs', 'crimson', 0.5, (1.1, 1.15), (-40, 0), 0, 0.85), 'd7': ('rain_window', 'crimson', 0.55, (1.0, 1.06), (0, 0), 0, 1.0),
 'e1': ('mirror_room', 'gold', 0.5, (1.0, 1.08), (0, 0), 0, 0.9), 'e2': ('mirror_room', 'gold', 0.5, (1.1, 1.12), (0, 0), 10, 0.45),
 'e3': ('mirror_room', 'gold', 0.5, (1.12, 1.14), (0, 0), 10, 0.45), 'e4': ('fog_tree', 'crimson', 0.6, (1.0, 1.04), (0, 0), 4, 0.6),
 'e4b': ('mirror_room', 'gold', 0.5, (1.2, 1.4), (0, 0), 0, 0.9), 'e5': ('fog_tree', 'crimson', 0.6, (1.06, 1.0), (40, 0), 0, 1.0),
 'e6': ('kitchen_night', 'gold', 0.5, (1.0, 1.05), (0, 0), 0, 0.9), 'e7': ('hallway_doors', 'gold', 0.5, (1.0, 1.1), (0, 0), 0, 0.9),
 'f1': ('storm_sea', 'crimson', 0.5, (1.0, 1.06), (0, 0), 0, 1.0), 'f2': ('storm_sea', 'crimson', 0.5, (1.1, 1.12), (0, 0), 10, 0.45),
 'f3': ('storm_sea', 'crimson', 0.5, (1.12, 1.14), (0, 0), 10, 0.45), 'f4': ('storm_sea', 'crimson', 0.5, (1.05, 1.06), (0, 0), 8, 0.45),
 'f5': ('storm_sea', 'crimson', 0.5, (1.06, 1.07), (0, 0), 8, 0.45), 'f6': ('cloud_sea', 'gold', 0.45, (1.0, 1.06), (0, 0), 0, 0.9),
 'f7': ('dawn_window', 'gold', 0.5, (1.0, 1.05), (0, 0), 0, 0.9), 'f7b': ('city_bokeh', 'crimson', 0.6, (1.05, 1.1), (0, 0), 3, 0.7),
 'f8': ('cloud_sea', 'gold', 0.45, (1.08, 1.0), (40, 0), 0, 0.9),
 'g1': ('fresh_snow', 'gold', 0.55, (1.0, 1.06), (0, 0), 0, 0.85), 'g2': ('fresh_snow', 'gold', 0.55, (1.1, 1.12), (0, 0), 10, 0.45),
 'g3': ('fresh_snow', 'gold', 0.55, (1.12, 1.14), (0, 0), 10, 0.4), 'g3b': ('rooftop_dawn', 'gold', 0.5, (1.0, 1.05), (0, 0), 0, 0.85),
 'g4': ('last_light', 'gold', 0.55, (1.0, 1.06), (0, 0), 0, 0.85), 'g5': ('fresh_snow', 'gold', 0.55, (1.0, 1.1), (0, 0), 0, 0.8),
 'z1': ('sofa_lamp', 'crimson', 0.5, (1.0, 1.05), (0, 0), 0, 1.0), 'z2': ('two_chairs', 'gold', 0.5, (1.0, 1.06), (0, 0), 0, 0.9),
 'z3': ('hallway_doors', 'gold', 0.5, (1.0, 1.15), (0, 0), 0, 0.9), 'z3b': ('notebook_lamp', 'gold', 0.5, (1.06, 1.1), (0, 0), 8, 0.45),
 'z4': ('hallway_doors', 'gold', 0.5, (1.15, 1.35), (0, 0), 0, 0.9), 'z5': ('open_door', 'gold', 0.5, (1.0, 1.15), (0, 0), 0, 0.75),
 'z6': ('last_light', 'gold', 0.55, (1.0, 1.06), (0, 0), 3, 0.6),
}
CHSTART = {k: v for k, v in CH if v}
E.SHOTS = []
for i, (lid, _, _) in enumerate(LINES):
    sc, pal, fy, z, pan, blur, dim = PLAN[lid]
    t0 = 0.0 if i == 0 else (prev_end(lid) + 0.25 if lid in CHSTART else L(lid) - 0.25)
    E.SHOTS.append(dict(t0=t0, scene=sc, pal=pal, fy=fy, zoom=z, pan=pan, blur=blur, dim=dim, xf=1.0 if lid in CHSTART else 0.6, id=lid))
KI = {sh['id']: k for k, sh in enumerate(E.SHOTS)}
def k0(lid): return E.SHOTS[KI[lid]]['t0']
def k1(lid): return E.t_end(KI[lid])

# ------------------------------------------------------------------ graphics
def chapter_card(c, t, t0, t1, num, name):
    a = appear(t, t0, 0.8) * vanish(t, t1, 0.8)
    if a <= 0: return
    c.set_source_rgba(0, 0, 0, 0.55 * a); c.paint()
    TX(f'CHAPTER  {num}', 'semi', 26, GOLD, track=12, shadow=4).draw(c, W / 2, 400, a, 'c')
    rule(c, t, t0 + 0.3, t1, 450, 220, GOLD, 2)
    TX(name, 'serifi', 92, CREAM, shadow=10).draw(c, W / 2, 480, a, 'c', lerp(1.03, 1.0, eout((t - t0) / 2.0)))

def factors(c, t, t0, t1, ts):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.5)
    if a <= 0: return
    labs = [('SATISFACTION', 'how good it feels'), ('ALTERNATIVES', 'life without them'), ('INVESTMENTS', 'what you’ve put in')]
    for i, (lab, sub) in enumerate(labs):
        x = W / 2 + (i - 1) * 470; y = 340; q = appear(t, ts[i] - 0.2, 0.5) * a
        if q <= 0: continue
        c.set_line_width(2); c.set_source_rgba(*rgba(GOLD, 0.8 * q)); c.arc(x, y, 120, 0, 2 * math.pi); c.stroke()
        TX(lab, 'semi', 24, CREAM, track=6, shadow=4).draw(c, x, y - 22, q, 'c')
        TX(sub, 'serifi', 32, DIM, shadow=4).draw(c, x, y + 16, q, 'c')
        c.set_source_rgba(*rgba(GOLD, 0.5 * q)); c.set_line_width(2); c.move_to(x, y + 125); c.line_to(W / 2, 610); c.stroke()
    q = appear(t, ts[2] + 0.8, 0.6) * a
    if q > 0:
        rrect(c, W / 2 - 200, 610, 400, 90, 45); c.set_source_rgba(*rgba(GOLD, 0.85 * q)); c.fill()
        TX('COMMITMENT', 'semi', 30, (30, 20, 14), track=8).draw(c, W / 2, 634, q, 'c')

def tickets(c, t, t0, t1):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.5)
    if a <= 0: return
    TX('TICKETS USED IN THE FIRST HALF OF THE SEASON (OF 5 PLAYS)', 'semi', 24, GOLD, track=6, shadow=4).draw(c, W / 2, 200, a, 'c')
    rows = [('Paid $15', 4.11, CREAM), ('Paid $13', 3.32, DIM), ('Paid $8', 3.29, DIM)]
    x0, wmax = 560, 900
    for i, (lab, v, col) in enumerate(rows):
        y = 300 + i * 130; q = appear(t, t0 + 0.3 + i * 0.35, 0.5) * a
        TX(lab, 'serif', 46, col, shadow=6).draw(c, x0 - 40, y + 4, q, 'r')
        rrect(c, x0, y + 14, wmax, 34, 17); c.set_source_rgba(1, 1, 1, 0.08 * q); c.fill()
        p = eout((t - t0 - 0.5 - i * 0.35) / 1.4) * v / 5
        rrect(c, x0, y + 14, max(2, wmax * p), 34, 17); c.set_source_rgba(*rgba(GOLD if i == 0 else ROSE, 0.9 * q)); c.fill()
        TX(f'{v:.2f}', 'serifb', 40, WHITE, shadow=6).draw(c, x0 + wmax * p + 20, y + 6, q * appear(t, t0 + 1.4 + i * 0.35, 0.4))
    src(c, t, t0 + 1.2, t1, 'Arkes & Blumer, Organizational Behavior and Human Decision Processes, 1985', 720, CREAM)

def selves(c, t, t0, t1, t_split):
    """Conceptual: two overlapping circles drift apart; one loses its clear edge."""
    a = appear(t, t0, 0.6) * vanish(t, t1, 0.5)
    if a <= 0: return
    s = eout((t - t_split) / 2.5)
    cx, cy, r = W / 2, 400, 190
    xa, xb = cx - 110 - 200 * s, cx + 110 + 200 * s
    c.set_source_rgba(*rgba(ROSE, 0.25 * a)); c.arc(xb, cy, r, 0, 2 * math.pi); c.fill()
    c.set_line_width(3); c.set_source_rgba(*rgba(ROSE, 0.7 * a)); c.arc(xb, cy, r, 0, 2 * math.pi); c.stroke()
    for k in range(6 if s > 0.05 else 1):
        jit = 10 * s * k
        c.set_line_width(3 if k == 0 else 2); c.set_source_rgba(*rgba(GOLD, (0.8 if k == 0 else 0.25) * a * (1 - 0.5 * s if k == 0 else s)))
        c.arc(xa + jit * math.cos(k), cy + jit * math.sin(k * 1.7), r, 0, 2 * math.pi); c.stroke()
    TX('you', 'serifi', 48, CREAM, shadow=6).draw(c, xa, cy - 26, a, 'c')
    TX('them', 'serifi', 48, CREAM, shadow=6).draw(c, xb, cy - 26, a, 'c')
    TX('ILLUSTRATION', 'semi', 18, DIM, track=6).draw(c, W / 2, 640, a * 0.8, 'c')

def forecast(c, t, t0, t1):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.5)
    if a <= 0: return
    x0, x1, yb, yt = 420, 1500, 640, 200
    c.set_source_rgba(1, 1, 1, 0.3 * a); c.rectangle(x0, yb, x1 - x0, 2); c.fill(); c.rectangle(x0, yt, 2, yb - yt); c.fill()
    TX('distress', 'serifi', 32, DIM).draw(c, x0 - 20, yt, a, 'r'); TX('weeks after the breakup', 'serifi', 32, DIM).draw(c, x1, yb + 16, a, 'r')
    p = eout((t - t0 - 0.3) / 2.2)
    for lab, h0, col, dash in (('what people predicted', 380, ROSE, True), ('what they felt', 250, GOLD, False)):
        c.set_line_width(4); c.set_source_rgba(*rgba(col, 0.95 * a)); c.set_dash([14, 10] if dash else [])
        n = 80; c.move_to(x0, yb - h0)
        for i in range(1, int(n * p) + 1):
            u = i / n; c.line_to(x0 + (x1 - x0) * u, yb - h0 * math.exp(-1.6 * u))
        c.stroke(); c.set_dash([])
        TX(lab, 'serifi', 36, col, shadow=6).draw(c, x0 + 30, yb - h0 - 50, a * appear(t, t0 + 0.8, 0.5))
    TX('ILLUSTRATION OF THE PATTERN · SAME SLOPE, HIGHER START', 'semi', 18, DIM, track=5).draw(c, W / 2, 690, a * 0.8, 'c')

def growth(c, t, t0, t1):
    a = appear(t, t0, 0.5) * vanish(t, t1, 0.5)
    if a <= 0: return
    data = [(71, 'high personal growth', GOLD), (58, 'strong positive emotions', CREAM), (31, 'strong negative emotions', ROSE)]
    for i, (v, lab, col) in enumerate(data):
        x = W / 2 + (i - 1) * 480; y = 360; q = appear(t, t0 + 0.2 + i * 0.5, 0.5) * a
        if q <= 0: continue
        c.set_line_width(14); c.set_source_rgba(1, 1, 1, 0.08 * q); c.arc(x, y, 130, 0, 2 * math.pi); c.stroke()
        p = eout((t - t0 - 0.2 - i * 0.5) / 1.4) * v / 100
        c.set_source_rgba(*rgba(col, 0.95 * q)); c.arc(x, y, 130, -math.pi / 2, -math.pi / 2 + 2 * math.pi * p); c.stroke()
        TX(f'{round(v * eout((t - t0 - 0.2 - i * 0.5) / 1.4))}%', 'serifb', 70, WHITE, shadow=8).draw(c, x, y - 44, q, 'c')
        TX(lab, 'serifi', 36, col, shadow=6).draw(c, x, y + 160, q, 'c')
    src(c, t, t0 + 1.5, t1, '155 young adults after a breakup · Lewandowski & Bizzoco, J. Positive Psychology, 2007', 640, CREAM)

def resources(c, t, t0):
    a = appear(t, t0, 0.8)
    if a <= 0: return
    rrect(c, W / 2 - 520, 560, 1040, 150, 20); c.set_source_rgba(0, 0, 0, 0.45 * a); c.fill()
    TX('IN THE US: NATIONAL DOMESTIC VIOLENCE HOTLINE', 'semi', 24, GOLD, track=6).draw(c, W / 2, 588, a, 'c')
    TX('call 1-800-799-7233  ·  text START to 88788', 'serif', 44, CREAM).draw(c, W / 2, 632, a, 'c')

CARDS = dict(
    rus=('J. PERSONALITY & SOCIAL PSYCHOLOGY · 1983', 'A longitudinal test of the investment model', 'Caryl E. Rusbult',
         '“Individuals whose partners ended their relationships evidenced entrapment”'),
    spi=('J. PERSONALITY & SOCIAL PSYCHOLOGY · 2013', 'Settling for less out of fear of being single', 'Stephanie S. Spielmann, Geoff MacDonald, Jessica A. Maxwell, et al.',
         '“…predicted being less selective in expressing romantic interest”'),
    joe=('J. PERSONALITY & SOCIAL PSYCHOLOGY · 2018', 'How interdependent are stay/leave decisions?', 'Samantha Joel, Emily A. Impett, Stephanie S. Spielmann, Geoff MacDonald',
         '“On staying in the relationship for the sake of the romantic partner”'),
    slo=('PERSONALITY & SOCIAL PSYCHOLOGY BULLETIN · 2010', 'Who am I without you? The influence of romantic breakup on the self-concept', 'Erica B. Slotter, Wendi L. Gardner, Eli J. Finkel',
         '“Romantic relationships alter the selves of the individuals within them.”'),
    eas=('J. EXPERIMENTAL SOCIAL PSYCHOLOGY · 2008', 'Mispredicting distress following romantic breakup', 'Paul W. Eastwick, Eli J. Finkel, Tamar Krishnamurti, George Loewenstein',
         '“People evidence significant inaccuracies when predicting their response to many emotional life events.”'),
)
def C(k): return card(k, 'journal', *CARDS[k])
def show_card(c, t, k, a_id, b_id, hl, rot):
    R.draw_card(c, t, k0(a_id) + 0.1, k1(b_id), C(k), 440, hl, zoom=(0.8, 0.84), rot=rot)

LIST = [('ledger', 'The ledger.'), ('sunk', 'The sunk cost.'), ('fear', 'The fear.'), ('guilt', 'The guilt.'), ('lost', 'The lost self.'), ('forecast', 'The forecast.')]

def over(c, t, k):
    lid = E.SHOTS[k]['id']
    for cid, val in CH:
        if val and lid == cid: chapter_card(c, t, k0(cid), L(cid) + 1.2, *val)
    if lid == 'o1':
        S2.motes(c, t, (1, 0.8, 0.6), 0.35)
    elif lid in ('o6',):
        title(c, t, ww('o6', 'this') - 0.2, k1('o6'), 'Why It’s So Hard to Leave', 400, 104, CREAM, 'serifb', track=2)
        title(c, t, ww('o6', 'even') - 0.2, k1('o6'), 'even when you know', 540, 58, GOLD, 'serifi', track=0)
    elif lid in ('a3', 'a4', 'a5'):
        factors(c, t, k0('a3') + 0.1, k1('a5'), (ww('a3', 'satisfaction'), L('a4') + 0.2, L('a5') + 0.2))
    elif lid in ('a6', 'a7', 'a8'):
        show_card(c, t, 'rus', 'a6', 'a8', L('a8') + 0.3, -1.0)
    elif lid == 'a9':
        counter(c, t, ww('a9', 'sixty') - 0.4, k1('a9'), 0, 61, '~{:.0f}%', 260, 160, WHITE, dur=1.4)
        kicker(c, t, ww('a9', 'committed') - 0.3, k1('a9'), 'OF HOW COMMITTED PEOPLE FELT', 450, GOLD, 26)
        src(c, t, L('a9') + 1.0, k1('a9'), '52 studies · 11,582 people · Le & Agnew, Personal Relationships, 2003', 520, CREAM)
    elif lid == 'a10':
        title(c, t, L('a10') + 0.1, k1('a10'), 'Happiness is only part of the equation.', 420, 68, CREAM, 'serifi', track=0)
    elif lid == 'b2':
        for i, (w_, txt) in enumerate((('fifteen', '$15'), ('two', '$13'), ('seven', '$8'))):
            title(c, t, ww('b2', w_) - 0.2, k1('b2'), txt, 400, 110, WHITE if i == 0 else ROSE, 'serifb', track=2, x=W / 2 + (i - 1) * 360)
        kicker(c, t, k0('b2') + 0.3, k1('b2'), 'OHIO UNIVERSITY THEATER · 1982 SEASON', 280, GOLD, 26)
    elif lid == 'b3':
        title(c, t, L('b3') + 0.1, k1('b3'), 'Only the price was different.', 300, 70, CREAM, 'serifi', track=0)
    elif lid == 'b4':
        tickets(c, t, k0('b4') + 0.2, k1('b4'))
    elif lid == 'b5':
        title(c, t, ww('b5', 'sunk') - 0.3, k1('b5'), 'the sunk cost effect', 380, 96, CREAM, 'serifb', track=2)
    elif lid == 'b8':
        title(c, t, ww('b8', 'future') - 0.6, k1('b8'), 'The only thing still on the table is the future.', 300, 58, CREAM, 'serifi', track=0)
    elif lid in ('c2', 'c3', 'c4'):
        show_card(c, t, 'spi', 'c2', 'c4', L('c4') + 0.4, 1.0)
        kicker(c, t, ww('c2', 'seven') - 0.2, k1('c4'), '7 STUDIES · UNIVERSITY OF TORONTO', 820, GOLD, 24)
    elif lid == 'c6':
        title(c, t, ww('c6', 'enough') - 0.8, k1('c6'), 'almost anything can start to look like enough.', 380, 60, CREAM, 'serifi', track=0)
    elif lid in ('d2', 'd2b', 'd3'):
        show_card(c, t, 'joe', 'd2', 'd3', L('d3') + 0.3, -1.1)
        kicker(c, t, L('d2b') + 0.2, k1('d3'), '~500 PEOPLE WHO HAD CONSIDERED BREAKING UP · 2 MONTHS', 820, GOLD, 24)
    elif lid == 'd6':
        kicker(c, t, ww('d6', 'researchers') - 0.2, k1('d6'), 'PERCEIVED DEPENDENCE MAY NOT BE ACCURATE', 300, GOLD, 26)
    elif lid == 'd7':
        title(c, t, ww('d7', 'is') - 0.2, k1('d7'), 'a kindness, or only a delay?', 360, 76, CREAM, 'serifi', track=0)
    elif lid in ('e2', 'e3'):
        show_card(c, t, 'slo', 'e2', 'e3', L('e2') + 1.2, 1.0)
    elif lid == 'e4':
        selves(c, t, k0('e4') + 0.2, k1('e4'), ww('e4', 'less') - 0.3)
    elif lid == 'e6':
        title(c, t, L('e6') + 0.1, k1('e6'), 'Who will I be on a Sunday morning?', 340, 66, CREAM, 'serifi', track=0)
        title(c, t, ww('e6', 'call') - 0.6, k1('e6'), 'Who do I call first?', 440, 66, GOLD, 'serifi', track=0)
    elif lid in ('f2', 'f3'):
        show_card(c, t, 'eas', 'f2', 'f3', L('f3') + 0.2, -1.0)
        kicker(c, t, ww('f2', 'sixty-nine') - 0.2, k1('f3'), '69 FRESHMEN · SURVEYED EVERY 2 WEEKS · 9 MONTHS', 820, GOLD, 24)
    elif lid in ('f4', 'f5'):
        forecast(c, t, k0('f4') + 0.2, k1('f5'))
    elif lid == 'f7':
        title(c, t, ww('f7', 'affective') - 0.3, k1('f7'), 'affective forecasting error', 360, 88, CREAM, 'serifb', track=2)
    elif lid == 'g3':
        growth(c, t, k0('g3') + 0.2, k1('g3'))
    elif lid == 'g5':
        title(c, t, ww('g5', 'addition') - 0.3, k1('g5'), 'addition through subtraction', 360, 96, CREAM, 'serifi', track=0)
    elif lid == 'z3':
        for i, (w_, txt) in enumerate((('built', 'the life you’ve built?'), ('empty', 'the empty room?'), ('forecast', 'the forecast?'))):
            title(c, t, ww('z3', w_) - 0.4, k1('z3'), txt, 240 + i * 110, 62, CREAM if i < 2 else GOLD, 'serifi', track=0)
    elif lid == 'z3b':
        for i, (w_, txt) in enumerate(LIST):
            title(c, t, ww('z3b', w_) - 0.3, k1('z3b'), txt, 170 + i * 80, 54, CREAM if i < 5 else GOLD, 'serifi', track=0, x=W / 2 - 300 + (i % 2) * 600)
    elif lid == 'z5':
        title(c, t, ww('z5', 'door') - 0.8, k1('z5'), 'Not a door you’re too afraid to open.', 360, 70, WHITE, 'serifi', track=0)
    elif lid == 'z6':
        resources(c, t, ww('z6', 'resources') - 0.5)
        endcard(c, t, E_('z6') + 1.2, 'psychology, explained gently', GOLD, 300)

E.OVER = over
E.SUP = [(ww('o6', 'this') - 0.2, k1('o6')), (ww('b5', 'sunk') - 0.3, E_('b5') + 0.1), (ww('g5', 'addition') - 0.3, E_('g5') + 0.2),
         (ww('z5', 'door') - 0.8, E_('z5') + 0.3), (L('z3b'), E_('z3b') + 0.2)]
E.main(sys.argv, __file__)
