"""Ten more painterly scenes (Dec 24-31 batch) + overlays bubbles_anim, tree_twinkle, clock_hands. Import after scenes2/3/4."""
import math, numpy as np, cv2, cairocffi as cairo
from scenes import fbm, vgrad, ridge, fill_below, glow, painterly, BW, BH, W, H, TAU
from scenes2 import PAL, mix, soft_bokeh, BUILD
from scenes3 import paint, src, mist, _b, _f
from scenes4 import _tex, _poly, _cone, WARM

def _room(p, seed, floor=0.66):
    img = vgrad([(0, mix(p['dark'], p['mid'], 0.28)), (floor, mix(p['dark'], p['mid'], 0.5)), (floor + 0.01, mix(p['dark'], p['mid'], 0.22)), (1, p['dark'])])
    _tex(img, seed, 12); return img

def _window(img, p, x0, y0, x1, y1, seed, bars=True, snowy=False):
    win = vgrad([(0, p['top']), (0.6, p['mid']), (1, p['hor'])])
    if snowy:
        fill_below(win, ridge(seed, 1050, 40, 5), mix(p['light'], p['mid'], 0.55), soft=3)
    m = np.zeros((BH, BW), np.float32); cv2.rectangle(m, (x0, y0), (x1, y1), 1.0, -1)
    if bars: cv2.line(m, ((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1), 0, 10); cv2.line(m, (x0, (y0 + y1) // 2), (x1, (y0 + y1) // 2), 0, 10)
    m = cv2.GaussianBlur(m, (0, 0), 1.6); img[:] = img * (1 - m[..., None]) + win * m[..., None]

def christmas_tree(p):
    """A lit tree in a dark room, a snowy window beside it, gifts at its feet."""
    img = _room(p, 801); _window(img, p, 120, 420, 470, 1050, 802, snowy=True)
    tx, top, base = 760, 420, 1560
    tree = np.zeros((BH, BW), np.float32)
    for i in range(5):
        y0 = top + i * (base - top) / 5.4; y1 = y0 + (base - top) / 3.2; hw = 90 + i * 70
        cv2.fillPoly(tree, [np.array([[tx, y0], [tx + hw, y1], [tx - hw, y1]], np.int32)], 1.0, cv2.LINE_AA)
    tree = cv2.GaussianBlur(tree, (0, 0), 2)
    col = _f(mix(p['dark'], (20, 60, 40), 0.6)) * (0.7 + 0.5 * fbm(BH, BW, 803, base=10))[..., None]
    img[:] = img * (1 - tree[..., None]) + col * tree[..., None]
    lay = np.zeros_like(img); rng = np.random.default_rng(804)
    for _ in range(150):
        y = rng.uniform(top + 60, base - 20); hw = (y - top) / (base - top) * 380; x = tx + rng.uniform(-hw, hw)
        if tree[int(y), int(x)] > 0.5: cv2.circle(lay, (int(x), int(y)), 5, _b(WARM if rng.random() < 0.6 else p['acc'], rng.uniform(0.6, 1)), -1, cv2.LINE_AA)
    img += cv2.GaussianBlur(lay, (0, 0), 14) * 1.5 + cv2.GaussianBlur(lay, (0, 0), 3) + lay
    cv2.circle(img, (tx, top - 10), 16, _b((255, 230, 160)), -1, cv2.LINE_AA); glow(img, tx, top - 10, 120, WARM, 80)
    for x, w, h, c in ((560, 160, 120, (150, 30, 40)), (720, 130, 160, (40, 90, 60)), (860, 180, 100, (220, 205, 190))):
        cv2.rectangle(img, (x, base + 40 - h), (x + w, base + 40), _b(mix(c, p['dark'], 0.3)), -1, cv2.LINE_AA)
        cv2.rectangle(img, (x + w // 2 - 8, base + 40 - h), (x + w // 2 + 8, base + 40), _b((230, 190, 110)), -1)
    glow(img, tx, 1200, 600, WARM, 30)
    return painterly(img)

def frozen_pond(p):
    """A frozen pond at night, string lights around it, skate marks on the ice."""
    hz = 1150
    img = vgrad([(0, (6, 8, 18)), (0.5, p['top']), (0.545, mix(p['mid'], p['hor'], 0.3)), (0.55, mix(p['light'], p['mid'], 0.6)), (1, mix(p['mid'], p['dark'], 0.3))])
    fill_below(img, ridge(811, hz, 120, 7), mix(p['dark'], (0, 0, 0), 0.4), soft=3, alpha=0.95)
    img[hz:] = img[hz:] * 0.7 + cv2.flip(img[2 * hz - BH:hz], 0) * 0.15
    lay = np.zeros_like(img)
    xs = np.linspace(-20, BW + 20, 22)
    for i, x in enumerate(xs):
        y = 980 + 50 * math.sin(i * 0.7)
        cv2.circle(lay, (int(x), int(y)), 8, _b(WARM), -1, cv2.LINE_AA)
    img += cv2.GaussianBlur(lay, (0, 0), 18) * 1.8 + lay
    refl = cv2.flip(lay, 0)[BH - 2 * hz + 900:][:BH - hz] if False else None
    rng = np.random.default_rng(812)
    for _ in range(14):
        cx, cy = rng.uniform(100, BW - 100), rng.uniform(hz + 150, BH - 150); a, b = rng.uniform(120, 380), rng.uniform(30, 90)
        cv2.ellipse(img, (int(cx), int(cy)), (int(a), int(b)), rng.uniform(-20, 20), 0, rng.uniform(120, 300), _b(p['light'], 0.5), 2, cv2.LINE_AA)
    glow(img, BW / 2, hz + 300, 600, p['acc'], 25)
    return painterly(img)

def cabin_view(p):
    """Looking out of a log-cabin window at a snowy forest; firelight on the sill."""
    img = vgrad([(0, (30, 18, 12)), (1, (16, 10, 8))]); img += (fbm(BH, BW, 821, base=3, aspect=(12, 1))[..., None] - 0.5) * 40
    for y in range(80, BH, 120): cv2.line(img, (0, y), (BW, y), _b((10, 6, 4)), 6, cv2.LINE_AA)
    x0, y0, x1, y1 = 170, 380, 1020, 1320
    win = vgrad([(0, p['top']), (0.55, p['mid']), (0.56, mix(p['light'], p['mid'], 0.5)), (1, mix(p['light'], p['mid'], 0.35))])
    from scenes4 import _poly as _pp
    for i, x in enumerate(np.linspace(-40, BW + 40, 9)):
        h = 300 + 120 * ((i * 37) % 5) / 5
        cv2.fillPoly(win, [np.array([[x, 1170 - h], [x + 90, 1180], [x - 90, 1180]], np.int32)], _b(mix(p['dark'], p['mid'], 0.4)), cv2.LINE_AA)
    m = np.zeros((BH, BW), np.float32); cv2.rectangle(m, (x0, y0), (x1, y1), 1.0, -1)
    cv2.line(m, ((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1), 0, 16); m = cv2.GaussianBlur(m, (0, 0), 2)
    img[:] = img * (1 - m[..., None]) + win * m[..., None]
    cv2.rectangle(img, (x0 - 40, y1), (x1 + 40, y1 + 60), _b((60, 36, 24)), -1)
    glow(img, BW * 0.85, 1700, 600, (255, 140, 60), 70); glow(img, BW * 0.5, y1 + 30, 400, WARM, 25)
    cv2.rectangle(img, (720, y1 - 90), (790, y1), _b((230, 220, 205)), -1, cv2.LINE_AA)
    return painterly(img)

def mantel_candles(p):
    """A dark mantelpiece with a row of candles and a mirror catching their light."""
    img = _room(p, 831, floor=0.7)
    cv2.rectangle(img, (220, 360), (970, 1000), _b(mix(p['dark'], p['mid'], 0.15)), -1, cv2.LINE_AA)
    cv2.rectangle(img, (250, 390), (940, 970), _b(mix(p['mid'], p['light'], 0.15)), -1, cv2.LINE_AA)
    cv2.rectangle(img, (80, 1180), (1110, 1240), _b(mix(p['dark'], p['mid'], 0.4)), -1, cv2.LINE_AA)
    cv2.rectangle(img, (160, 1240), (1030, 2000), _b(mix(p['dark'], (0, 0, 0), 0.3)), -1)
    lay = np.zeros_like(img)
    for i, x in enumerate(np.linspace(260, 930, 7)):
        h = 120 + 60 * ((i * 3) % 4); cv2.rectangle(img, (int(x) - 16, 1180 - h), (int(x) + 16, 1180), _b((236, 228, 210)), -1, cv2.LINE_AA)
        cv2.circle(lay, (int(x), 1180 - h - 16), 14, _b(WARM), -1, cv2.LINE_AA)
        cv2.circle(lay, (int(x), 1180 - h - 20 - 420), 7, _b(WARM, 0.5), -1, cv2.LINE_AA)
    img += cv2.GaussianBlur(lay, (0, 0), 30) * 3.0 + cv2.GaussianBlur(lay, (0, 0), 6) * 1.5 + lay
    glow(img, BW / 2, 1100, 500, WARM, 35)
    return painterly(img)

def clock_midnight(p):
    """A huge clock face glowing over a dark city, hands near midnight."""
    img = vgrad([(0, (4, 4, 10)), (0.6, p['top']), (1, p['dark'])])
    cx, cy, r = BW // 2, 820, 400
    disc = np.zeros((BH, BW), np.float32); cv2.circle(disc, (cx, cy), r, 1.0, -1, cv2.LINE_AA)
    face = _f(mix(p['light'], (255, 250, 235), 0.5)) * (0.82 + 0.18 * fbm(BH, BW, 841, base=5))[..., None]
    img[:] = img * (1 - disc[..., None]) + face * disc[..., None]
    glow(img, cx, cy, r * 1.4, p['acc'], 60)
    cv2.circle(img, (cx, cy), r, _b((30, 26, 30)), 14, cv2.LINE_AA)
    for i in range(12):
        a = i / 12 * TAU; l = 50 if i % 3 == 0 else 26
        cv2.line(img, (int(cx + (r - 30) * math.sin(a)), int(cy - (r - 30) * math.cos(a))), (int(cx + (r - 30 - l) * math.sin(a)), int(cy - (r - 30 - l) * math.cos(a))), _b((30, 26, 30)), 10 if i % 3 == 0 else 6, cv2.LINE_AA)
    rng = np.random.default_rng(842); x = -10
    while x < BW:
        w = rng.integers(60, 150); h = rng.integers(200, 700)
        cv2.rectangle(img, (int(x), BH - int(h) - 250), (int(x + w), BH), _b(mix(p['dark'], (0, 0, 0), 0.5)), -1)
        for _ in range(int(w * h / 4000)):
            wx, wy = rng.integers(int(x) + 8, int(x + w) - 8), rng.integers(BH - int(h) - 240, BH - 40)
            if rng.random() < 0.4: cv2.rectangle(img, (int(wx), int(wy)), (int(wx) + 6, int(wy) + 9), _b(WARM, 0.8), -1)
        x += w + 6
    return painterly(img)

def champagne(p):
    """Two champagne glasses on a table, city bokeh behind."""
    img = vgrad([(0, p['top']), (0.6, p['mid']), (0.62, mix(p['dark'], p['mid'], 0.35)), (1, p['dark'])])
    soft_bokeh(img, p, 851, 55, 20, 75, 0.1, 0.6, 22, 0.6, warm=0.75)
    def glass(c, x, tilt):
        c.save(); c.translate(x, 1250); c.rotate(tilt)
        src(c, (255, 236, 190), 0.35); c.move_to(-75, -420); c.line_to(75, -420); c.line_to(55, -120); c.curve_to(40, -60, -40, -60, -55, -120); c.close_path(); c.fill()
        src(c, (255, 214, 120), 0.75); c.move_to(-68, -330); c.line_to(68, -330); c.line_to(55, -120); c.curve_to(40, -60, -40, -60, -55, -120); c.close_path(); c.fill()
        src(c, (255, 250, 235), 0.6); c.set_line_width(4); c.move_to(-75, -420); c.line_to(-55, -120); c.stroke()
        src(c, (235, 230, 220), 0.7); c.rectangle(-6, -80, 12, 260); c.fill(); c.save(); c.scale(1, 0.25); c.arc(0, 700, 80, 0, TAU); c.fill(); c.restore()
        c.restore()
    paint(img, lambda c: (glass(c, 470, -0.12), glass(c, 720, 0.12)))
    glow(img, 595, 900, 160, WARM, 60)
    return painterly(img)

def reading_nook(p):
    """A reading nook: tall bookshelf, a lamp, an armchair, rain on the window."""
    img = _room(p, 861, floor=0.72)
    _window(img, p, 640, 360, 1060, 1180, 862)
    rng = np.random.default_rng(863)
    for row in range(6):
        y = 300 + row * 230; x = 60
        cv2.rectangle(img, (40, y + 200), (560, y + 216), _b(mix(p['dark'], p['mid'], 0.5)), -1)
        while x < 540:
            w = int(rng.integers(18, 40)); h = int(rng.integers(130, 195))
            col = mix(rng.choice([(120, 40, 40), (40, 70, 90), (150, 120, 70), (60, 80, 50), (90, 60, 100)]).tolist(), p['mid'], 0.35)
            cv2.rectangle(img, (x, y + 200 - h), (x + w, y + 200), _b(col), -1); x += w + 3
    cv2.line(img, (900, 1900), (900, 1300), _b((14, 10, 8)), 8, cv2.LINE_AA)
    _poly(img, [[840, 1300], [960, 1300], [990, 1390], [810, 1390]], mix(WARM, p['mid'], 0.3))
    glow(img, 900, 1360, 240, WARM, 90); glow(img, 700, 1700, 500, WARM, 25)
    def chair(c):
        src(c, mix(p['dark'], (0, 0, 0), 0.5)); c.move_to(420, 1960); c.line_to(420, 1560); c.curve_to(420, 1460, 480, 1430, 560, 1430)
        c.line_to(760, 1430); c.curve_to(820, 1430, 840, 1480, 840, 1580); c.line_to(840, 1960); c.close_path(); c.fill()
    paint(img, chair)
    return painterly(img)

def balloons_dawn(p):
    """Hot-air balloons rising over misty hills at dawn."""
    img = vgrad([(0, p['top']), (0.45, p['mid']), (0.62, p['hor']), (0.64, mix(p['mid'], p['dark'], 0.3)), (1, p['dark'])])
    glow(img, BW * 0.7, 1300, 500, p['light'], 60)
    fill_below(img, ridge(871, 1380, 120, 3), mix(p['mid'], p['dark'], 0.3), soft=20, alpha=0.7)
    fill_below(img, ridge(872, 1560, 90, 4), mix(p['dark'], p['mid'], 0.2), soft=6)
    mist(img, p, 873, 1450, 120, 0.35, 'hor')
    def balloon(c, x, y, r, col):
        src(c, col); c.arc(x, y, r, math.pi * 0.85, math.pi * 2.15); c.curve_to(x + r * 0.7, y + r * 1.1, x + r * 0.3, y + r * 1.3, x + r * 0.22, y + r * 1.45)
        c.line_to(x - r * 0.22, y + r * 1.45); c.curve_to(x - r * 0.3, y + r * 1.3, x - r * 0.7, y + r * 1.1, x - r * math.cos(math.pi * 0.15), y + r * math.sin(math.pi * 0.15)); c.close_path(); c.fill()
        src(c, (40, 28, 24)); c.rectangle(x - r * 0.15, y + r * 1.6, r * 0.3, r * 0.22); c.fill()
    def draw(c):
        for x, y, r, col in ((380, 620, 150, (220, 90, 70)), (820, 900, 95, (240, 190, 80)), (560, 1180, 60, (120, 150, 210)), (980, 520, 70, (230, 120, 150))):
            balloon(c, x, y, r, mix(col, p['mid'], 0.25))
    paint(img, draw)
    return painterly(img)

def bus_stop_rain(p):
    """A lit bus shelter on a rainy night street, reflections on wet asphalt."""
    img = vgrad([(0, (6, 8, 14)), (0.55, mix(p['top'], p['mid'], 0.5)), (0.6, mix(p['dark'], p['mid'], 0.4)), (1, p['dark'])])
    soft_bokeh(img, p, 881, 40, 14, 50, 0.35, 0.55, 14, 0.5, warm=0.5)
    sx0, sx1, sy0, sy1 = 260, 940, 900, 1500
    pane = np.zeros((BH, BW), np.float32); cv2.rectangle(pane, (sx0, sy0), (sx1, sy1), 1.0, -1)
    img += cv2.GaussianBlur(pane, (0, 0), 3)[..., None] * _f(p['light']) * 0.18
    cv2.rectangle(img, (sx0 - 30, sy0 - 40), (sx1 + 30, sy0), _b((20, 20, 26)), -1)
    for x in (sx0, sx1): cv2.line(img, (x, sy0), (x, sy1), _b((24, 24, 30)), 10)
    cv2.rectangle(img, (sx0 + 60, sy1 - 150), (sx1 - 60, sy1 - 120), _b((30, 30, 36)), -1)
    glow(img, (sx0 + sx1) / 2, sy0 + 20, 200, (220, 235, 255), 70)
    n = BH - sy1 - 20
    refl = cv2.flip(img[sy1 - n:sy1], 0) * 0.35
    st = fbm(n, BW, 882, base=6, aspect=(0.2, 1))[..., None]
    img[sy1 + 20:] = img[sy1 + 20:] * 0.7 + refl * (0.5 + st)
    return painterly(img)

def mirror_room(p):
    """Two tall mirrors facing each other, a lamp repeated into the distance."""
    img = _room(p, 891, floor=0.74)
    for k in range(7):
        s = 0.82 ** k; w, h = 700 * s, 1200 * s; cx, cy = BW / 2, 980
        col = mix(p['light'], p['mid'], 0.3 + 0.08 * k)
        cv2.rectangle(img, (int(cx - w / 2), int(cy - h / 2)), (int(cx + w / 2), int(cy + h / 2)), _b(mix(p['dark'], (0, 0, 0), 0.2)), int(16 * s) + 2, cv2.LINE_AA)
        cv2.rectangle(img, (int(cx - w / 2 + 14 * s), int(cy - h / 2 + 14 * s)), (int(cx + w / 2 - 14 * s), int(cy + h / 2 - 14 * s)), _b(col, 0.55), -1)
        glow(img, cx + 120 * s, cy - 200 * s, 110 * s, WARM, 200 * s)
    glow(img, BW / 2, 980, 700, p['acc'], 45)
    return painterly(img)

BUILD.update(christmas_tree=christmas_tree, frozen_pond=frozen_pond, cabin_view=cabin_view, mantel_candles=mantel_candles, clock_midnight=clock_midnight,
             champagne=champagne, reading_nook=reading_nook, balloons_dawn=balloons_dawn, bus_stop_rain=bus_stop_rain, mirror_room=mirror_room)

_BB = np.random.default_rng(901).random((60, 3))
def bubbles_anim(c, t, a=0.8, x0=470, x1=720, y0=880, y1=1150):
    for i, (u, v, s) in enumerate(_BB):
        x = (x0 if i % 2 else x1) - 96 + u * 70 * (1 if i % 2 else -1) * 0 + (u - 0.5) * 70
        y = y1 - ((t * (40 + 60 * s) + v * 400) % (y1 - y0))
        c.set_source_rgba(1, 0.95, 0.8, a * 0.5); c.arc(x + (0 if i % 2 else 0), y, 2 + 3 * s, 0, TAU); c.fill()

_TW = np.random.default_rng(902).random((40, 3))
def tree_twinkle(c, t, a=0.9, cx=W * 0.62, top=330, base=1430):
    for (u, v, ph) in _TW:
        y = top + 60 + v * (base - top - 80); hw = (y - top) / (base - top) * 330; x = cx + (u - 0.5) * 2 * hw
        al = a * 0.45 * max(0.0, math.sin(t * 2.2 + ph * 30))
        g = cairo.RadialGradient(x, y, 0, x, y, 26); g.add_color_stop_rgba(0, 1, 0.85, 0.55, al); g.add_color_stop_rgba(1, 1, 0.85, 0.55, 0)
        c.set_source(g); c.arc(x, y, 26, 0, TAU); c.fill()

def clock_hands(c, t, a=1.0, cx=W / 2, cy=724, r=330, t_mid=None):
    """Minute and hour hands creeping toward twelve."""
    m = -0.35 + t * 0.006
    for ang, ln, wd in ((m, r * 0.78, 10), (m / 12 - 0.03, r * 0.5, 16)):
        c.set_source_rgba(0.12, 0.1, 0.12, a); c.set_line_width(wd); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(cx, cy); c.line_to(cx + ln * math.sin(ang), cy - ln * math.cos(ang)); c.stroke()
    c.arc(cx, cy, 16, 0, TAU); c.fill()
