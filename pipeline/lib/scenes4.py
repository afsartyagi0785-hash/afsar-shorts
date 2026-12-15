"""Twelve more painterly scenes (Dec 21-23 batch). Import after scenes2 (and scenes3): registers in scenes2.BUILD.
Also adds palettes 'gold' and 'crimson', and overlays aurora_anim, fireworks_anim, scan_pulse, candle_flicker."""
import math, numpy as np, cv2, cairocffi as cairo
from scenes import fbm, vgrad, ridge, fill_below, glow, painterly, BW, BH, W, H, TAU
from scenes2 import PAL, mix, soft_bokeh, BUILD
from scenes3 import paint, src, mist, _b, _f

PAL.update(
    gold=dict(top=(16, 20, 44), mid=(92, 70, 86), hor=(255, 176, 92), dark=(12, 10, 16), light=(255, 228, 176), acc=(255, 190, 110)),
    crimson=dict(top=(14, 6, 8), mid=(70, 22, 26), hor=(200, 90, 70), dark=(10, 4, 6), light=(255, 205, 170), acc=(240, 120, 90)),
)
WARM = (255, 200, 140)

def _tex(img, seed, k=12, base=6, aspect=(1, 1)):
    img += (fbm(BH, BW, seed, base=base, aspect=aspect)[..., None] - 0.5) * k

def _poly(img, pts, col, blur=0):
    m = np.zeros((BH, BW), np.float32); cv2.fillPoly(m, [np.array(pts, np.int32)], 1.0, cv2.LINE_AA)
    if blur: m = cv2.GaussianBlur(m, (0, 0), blur)
    img[:] = img * (1 - m[..., None]) + _f(col) * m[..., None]
    return m

def _cone(img, apex, half_top, y1, half_bot, col, k, blur=40):
    x, y = apex
    m = np.zeros((BH, BW), np.float32)
    cv2.fillPoly(m, [np.array([[x - half_top, y], [x + half_top, y], [x + half_bot, y1], [x - half_bot, y1]], np.int32)], 1.0)
    m = cv2.GaussianBlur(m, (0, 0), blur) * np.clip(1 - (np.arange(BH)[:, None] - y) / max(1, (y1 - y) * 1.3), 0, 1)
    img += m[..., None] * _f(col) * k

# ------------------------------------------------------------------ v1: hangry couples
def kitchen_night(p):
    """A dark kitchen at night: pendant lamp over an empty plate, blue window, fridge glow."""
    img = vgrad([(0, mix(p['dark'], p['mid'], 0.25)), (0.62, mix(p['dark'], p['mid'], 0.45)), (0.64, mix(p['dark'], p['mid'], 0.2)), (1, p['dark'])])
    _tex(img, 601, 14)
    wx0, wy0, wx1, wy1 = 110, 430, 470, 1040
    win = vgrad([(0, (10, 16, 40)), (0.5, (26, 40, 80)), (1, (40, 54, 96))])
    m = np.zeros((BH, BW), np.float32); cv2.rectangle(m, (wx0, wy0), (wx1, wy1), 1.0, -1)
    cv2.line(m, ((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1), 0, 10); cv2.line(m, (wx0, 735), (wx1, 735), 0, 10)
    m = cv2.GaussianBlur(m, (0, 0), 2)
    lay = np.zeros_like(img); rng = np.random.default_rng(602)
    for _ in range(26):
        x, y = rng.uniform(wx0, wx1), rng.uniform(wy0 + 300, wy1); r = rng.uniform(4, 12)
        cv2.circle(lay, (int(x), int(y)), int(r), _b(WARM if rng.random() < 0.6 else (170, 190, 255), rng.uniform(0.4, 1)), -1, cv2.LINE_AA)
    win += cv2.GaussianBlur(lay, (0, 0), 5) * 1.2
    img[:] = img * (1 - m[..., None]) + win * m[..., None]
    # fridge (right), faint edge light
    _poly(img, [[880, 520], [1188, 520], [1188, 1500], [880, 1500]], mix(p['dark'], p['mid'], 0.32), blur=1.5)
    cv2.line(img, (905, 900), (905, 1060), _b(mix(p['mid'], p['light'], 0.3)), 6, cv2.LINE_AA)
    # pendant lamp
    lx, ly = 640, 760
    cv2.line(img, (lx, 0), (lx, ly - 70), _b((10, 8, 8)), 4, cv2.LINE_AA)
    _poly(img, [[lx - 40, ly - 72], [lx + 40, ly - 72], [lx + 130, ly], [lx - 130, ly]], (16, 12, 10))
    _cone(img, (lx, ly), 120, 1500, 520, p['light'], 0.42)
    glow(img, lx, ly + 10, 160, WARM, 120); glow(img, lx, 1380, 420, p['acc'], 45)
    # table + empty plate + glass
    ty = 1330
    _poly(img, [[-40, ty], [BW + 40, ty], [BW + 40, BH], [-40, BH]], mix(p['mid'], p['dark'], 0.35), blur=1.2)
    img[ty:] *= (0.85 + 0.3 * fbm(BH - ty, BW, 603, base=3, aspect=(1, 8)))[..., None]
    pm = np.zeros((BH, BW), np.float32); cv2.ellipse(pm, (lx, 1500), (230, 62), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    img[:] = img * (1 - pm[..., None]) + _f(mix(p['light'], (255, 255, 255), 0.2)) * 0.78 * pm[..., None]
    pi = np.zeros((BH, BW), np.float32); cv2.ellipse(pi, (lx, 1500), (150, 38), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    img *= (1 - 0.12 * cv2.GaussianBlur(pi, (0, 0), 6)[..., None])
    cv2.rectangle(img, (lx + 300, 1350), (lx + 370, 1470), _b(mix(p['light'], p['mid'], 0.5), 0.55), 3, cv2.LINE_AA)
    sh = np.zeros((BH, BW), np.float32); cv2.ellipse(sh, (lx + 40, 1530), (280, 40), 0, 0, 360, 1.0, -1)
    img *= (1 - 0.35 * cv2.GaussianBlur(sh, (0, 0), 18)[..., None])
    return painterly(img)

def dinner_table(p):
    """A long holiday table receding toward a window: candles, plates, soft bokeh."""
    vx, vy = BW / 2, 930
    img = vgrad([(0, mix(p['dark'], p['mid'], 0.3)), (0.44, p['mid']), (0.45, mix(p['dark'], p['mid'], 0.4)), (1, p['dark'])])
    _tex(img, 611, 12)
    soft_bokeh(img, p, 612, 40, 14, 60, 0.22, 0.44, 18, 0.55, warm=0.75)
    _poly(img, [[vx - 150, vy], [vx + 150, vy], [BW + 260, BH], [-260, BH]], mix(p['light'], p['mid'], 0.78), blur=2)
    img[vy:] *= (0.78 + 0.32 * fbm(BH - vy, BW, 613, base=3))[..., None]
    lay = np.zeros_like(img)
    for i in range(7):
        u = (i + 0.6) / 7.2; s = u ** 1.6
        y = vy + (BH - vy) * s; spread = 150 + (BW / 2 + 260 - 150) * s
        for side in (-1, 1):
            cx = vx + side * spread * 0.62
            pm = np.zeros((BH, BW), np.float32); cv2.ellipse(pm, (int(cx), int(y)), (int(30 + 150 * s), int(8 + 40 * s)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
            img[:] = img * (1 - 0.8 * pm[..., None]) + _f((245, 236, 224)) * 0.8 * pm[..., None]
        if i not in (1, 3, 5): continue
        ch = 20 + 150 * s; cw = 4 + 14 * s
        cv2.rectangle(img, (int(vx - cw), int(y - ch)), (int(vx + cw), int(y - 6 * s)), _b((235, 225, 205)), -1, cv2.LINE_AA)
        cv2.circle(lay, (int(vx), int(y - ch - 6 - 8 * s)), int(6 + 14 * s), _b(WARM), -1, cv2.LINE_AA)
    img += cv2.GaussianBlur(lay, (0, 0), 30) * 2.2 + cv2.GaussianBlur(lay, (0, 0), 6) * 1.2 + lay
    return painterly(img)

# ------------------------------------------------------------------ v2: holding hands
def scanner_room(p):
    """A dim scan room: a glowing ring (the scanner bore) and the bed sliding into it."""
    img = vgrad([(0, p['dark']), (0.45, mix(p['dark'], p['mid'], 0.5)), (0.62, mix(p['dark'], p['mid'], 0.3)), (1, p['dark'])])
    _tex(img, 621, 10)
    cx, cy = BW // 2, 900
    ring = np.zeros((BH, BW), np.float32); cv2.circle(ring, (cx, cy), 470, 1.0, -1, cv2.LINE_AA)
    img[:] = img * (1 - ring[..., None]) + _f(mix(p['mid'], p['light'], 0.22)) * ring[..., None]
    shade = np.zeros((BH, BW), np.float32); cv2.circle(shade, (cx + 120, cy + 160), 470, 1.0, -1); shade = cv2.GaussianBlur(shade, (0, 0), 120)
    img *= (1 - 0.3 * shade * ring)[..., None]
    bore = np.zeros((BH, BW), np.float32); cv2.circle(bore, (cx, cy), 265, 1.0, -1, cv2.LINE_AA)
    inner = vgrad([(0, p['light']), (0.42, p['acc']), (0.5, p['mid'])])
    img[:] = img * (1 - bore[..., None]) + inner * bore[..., None] * 0.95
    glow(img, cx, cy, 260, p['light'], 70); glow(img, cx, cy, 700, p['acc'], 30)
    cv2.circle(img, (cx, cy), 300, _b(p['light'], 0.6), 3, cv2.LINE_AA)
    bm = _poly(img, [[cx - 200, cy + 120], [cx + 200, cy + 120], [cx + 430, 1820], [cx - 430, 1820]], mix(p['light'], p['mid'], 0.72), blur=2)
    img *= (1 - 0.35 * bm * np.clip((np.arange(BH)[:, None] - cy) / 900, 0, 1))[..., None]
    _poly(img, [[cx - 430, 1820], [cx + 430, 1820], [cx + 430, 1900], [cx - 430, 1900]], mix(p['dark'], p['mid'], 0.3))
    fl = np.clip((np.arange(BH) - 1650) / 400, 0, 1)[:, None, None]
    img += fl * _f(p['acc']) * 0.18 * fbm(BH, BW, 622, base=3, aspect=(4, 1))[..., None]
    return painterly(img)

def aurora(p):
    """Aurora curtains over dark mountains and a still lake that mirrors them."""
    hz = 1240
    img = vgrad([(0, (4, 6, 14)), (0.4, p['top']), (0.58, mix(p['top'], p['mid'], 0.5)), (1, p['dark'])])
    rng = np.random.default_rng(631)
    for _ in range(420):
        x, y = rng.uniform(0, BW), rng.uniform(0, hz - 200); k = rng.uniform(0.2, 1) ** 2
        cv2.circle(img, (int(x), int(y)), 1 if k < 0.7 else 2, (230 * k + 25,) * 3, -1, cv2.LINE_AA)
    yy, xx = np.mgrid[0:hz, 0:BW].astype(np.float32)
    lay = np.zeros((hz, BW, 3), np.float32)
    for j, (yc, amp, ph, kk) in enumerate(((520, 160, 0.0, 1.0), (760, 120, 1.7, 0.7), (380, 90, 3.1, 0.45))):
        curve = yc + amp * np.sin(xx[0] / BW * 2.4 * math.pi + ph) + 60 * np.sin(xx[0] / BW * 7 + ph * 2)
        d = (yy - curve[None, :])
        streak = fbm(hz, BW, 632 + j, octaves=4, base=12, aspect=(0.08, 1))
        body = np.where(d < 0, np.exp(-(d / 300) ** 2), np.exp(-(d / 55) ** 2)) * (0.1 + 1.1 * streak ** 2)
        top = (1 - 0.45 * (d < -150).astype(np.float32))[..., None]
        lay += body[..., None] * (_f(p['acc']) * top + _f(p['light']) * 0.3) * kk
    img[:hz] += cv2.GaussianBlur(lay, (0, 0), 7) * 0.75
    fill_below(img, ridge(633, 1150, 260, 3), mix(p['dark'], p['mid'], 0.12), soft=4)
    fill_below(img, ridge(634, 1235, 90, 6), (6, 8, 10), soft=3)
    refl = cv2.flip(img[2 * hz - BH:hz], 0) if 2 * hz - BH > 0 else cv2.flip(img[:hz], 0)[:BH - hz]
    refl = cv2.GaussianBlur(refl[:BH - hz], (0, 0), 3) * 0.45
    rip = fbm(BH - hz, BW, 635, base=6, aspect=(8, 1))[..., None]
    img[hz:] = img[hz:] * 0.5 + refl * (0.5 + 0.5 * rip)
    return painterly(img)

# ------------------------------------------------------------------ v3: 36 questions
def two_chairs(p):
    """Two armchairs facing each other by a night window, two cups on a small table."""
    img = vgrad([(0, mix(p['dark'], p['mid'], 0.3)), (0.66, mix(p['dark'], p['mid'], 0.55)), (0.67, mix(p['dark'], p['mid'], 0.25)), (1, p['dark'])])
    _tex(img, 641, 12)
    wx0, wy0, wx1, wy1 = 300, 330, 890, 1150
    win = vgrad([(0, p['top']), (0.6, p['mid']), (1, p['hor'])])
    glow(win, 700, 560, 90, p['light'], 255); glow(win, 700, 560, 260, p['light'], 60)
    m = np.zeros((BH, BW), np.float32); cv2.rectangle(m, (wx0, wy0), (wx1, wy1), 1.0, -1)
    for x in (wx0 + (wx1 - wx0) // 3, wx0 + 2 * (wx1 - wx0) // 3): cv2.line(m, (x, wy0), (x, wy1), 0, 9)
    cv2.line(m, (wx0, 740), (wx1, 740), 0, 9); m = cv2.GaussianBlur(m, (0, 0), 1.6)
    img[:] = img * (1 - m[..., None]) + win * m[..., None]
    _cone(img, ((wx0 + wx1) // 2, wy1), (wx1 - wx0) // 2, 1900, 560, p['light'], 0.16, blur=50)
    dark = mix(p['dark'], (0, 0, 0), 0.5)
    def chair(c, x, flip):
        s = -1 if flip else 1
        src(c, dark)
        c.move_to(x, 1760); c.line_to(x, 1320); c.curve_to(x, 1180, x + s * 40, 1120, x + s * 110, 1120)
        c.line_to(x + s * 150, 1120); c.curve_to(x + s * 190, 1120, x + s * 200, 1200, x + s * 200, 1420)
        c.line_to(x + s * 420, 1420); c.curve_to(x + s * 470, 1420, x + s * 480, 1470, x + s * 470, 1560)
        c.line_to(x + s * 440, 1760); c.close_path(); c.fill()
        c.set_line_width(14); c.move_to(x + s * 30, 1760); c.line_to(x + s * 20, 1840); c.move_to(x + s * 420, 1760); c.line_to(x + s * 430, 1840); c.stroke()
    def draw(c):
        chair(c, 70, False); chair(c, BW - 70, True)
        src(c, dark); c.rectangle(BW / 2 - 90, 1560, 180, 16); c.fill(); c.set_line_width(10)
        c.move_to(BW / 2, 1576); c.line_to(BW / 2, 1830); c.stroke()
        src(c, mix(p['light'], p['mid'], 0.4))
        for dx in (-45, 25): c.rectangle(BW / 2 + dx, 1512, 26, 48); c.fill()
    paint(img, draw)
    glow(img, BW / 2, 1490, 120, WARM, 18)
    return painterly(img)

def winter_field(p):
    """The longest night: a vast snowy field, a low moon, one small lit cabin far away."""
    hz = 1180
    img = vgrad([(0, (4, 4, 12)), (0.35, p['top']), (0.55, mix(p['mid'], p['hor'], 0.3)), (0.56, mix(p['light'], p['mid'], 0.68)), (1, mix(p['mid'], p['dark'], 0.35))])
    rng = np.random.default_rng(651)
    for _ in range(380):
        x, y = rng.uniform(0, BW), rng.uniform(0, hz - 150); k = rng.uniform(0.2, 1) ** 2
        cv2.circle(img, (int(x), int(y)), 1 if k < 0.75 else 2, (220 * k + 30,) * 3, -1, cv2.LINE_AA)
    glow(img, 300, 1010, 70, (255, 250, 235), 255); glow(img, 300, 1010, 260, p['light'], 50); glow(img, 300, 1010, 700, p['acc'], 25)
    fill_below(img, ridge(652, hz, 26, 4), mix(p['light'], p['mid'], 0.66), soft=3)
    img[hz:] *= (0.9 + 0.2 * fbm(BH - hz, BW, 653, base=4, aspect=(1, 5)))[..., None]
    bx, by = 860, hz + 6
    _poly(img, [[bx - 46, by], [bx + 46, by], [bx + 46, by - 46], [bx, by - 80], [bx - 46, by - 46]], (10, 10, 16))
    cv2.rectangle(img, (bx - 16, by - 34), (bx + 2, by - 18), _b(WARM), -1, cv2.LINE_AA)
    glow(img, bx - 7, by - 26, 40, WARM, 110); glow(img, bx - 7, by - 10, 160, WARM, 22)
    img[hz:] += (np.linspace(0, 1, BH - hz) ** 2)[:, None, None] * _f(p['acc']) * 0.12
    return painterly(img)

# ------------------------------------------------------------------ v4: bids for connection
def sofa_lamp(p):
    """A living room at dusk: a sofa, a floor lamp, one phone glowing on the cushion."""
    img = vgrad([(0, mix(p['dark'], p['mid'], 0.3)), (0.7, mix(p['dark'], p['mid'], 0.5)), (0.71, mix(p['dark'], p['mid'], 0.22)), (1, p['dark'])])
    _tex(img, 661, 12)
    wx0, wy0, wx1, wy1 = 100, 360, 560, 1180
    win = vgrad([(0, p['top']), (0.45, p['mid']), (0.75, p['hor']), (1, p['light'])])
    fill_below(win, ridge(662, 1060, 70, 5), mix(p['dark'], p['mid'], 0.2), soft=2)
    m = np.zeros((BH, BW), np.float32); cv2.rectangle(m, (wx0, wy0), (wx1, wy1), 1.0, -1); cv2.line(m, ((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1), 0, 10)
    m = cv2.GaussianBlur(m, (0, 0), 1.8); img[:] = img * (1 - m[..., None]) + win * m[..., None]
    lx = 1010
    cv2.line(img, (lx, 1560), (lx, 860), _b((14, 10, 10)), 8, cv2.LINE_AA)
    _poly(img, [[lx - 70, 860], [lx + 70, 860], [lx + 110, 990], [lx - 110, 990]], mix(WARM, p['mid'], 0.25))
    glow(img, lx, 940, 220, WARM, 90); glow(img, lx, 1100, 560, p['acc'], 30)
    dark = mix(p['dark'], (0, 0, 0), 0.45)
    def draw(c):
        src(c, dark)
        c.move_to(40, 1780); c.line_to(40, 1330); c.curve_to(40, 1250, 90, 1230, 160, 1230); c.line_to(820, 1230)
        c.curve_to(890, 1230, 930, 1250, 930, 1330); c.line_to(930, 1780); c.close_path(); c.fill()
        src(c, mix(dark, p['mid'], 0.25))
        for x0 in (90, 480): c.rectangle(x0, 1440, 370, 150); c.fill()
        src(c, dark); c.set_line_width(18)
        for x in (90, 880): c.move_to(x, 1780); c.line_to(x, 1850); c.stroke()
    paint(img, draw)
    px, py = 600, 1420
    cv2.rectangle(img, (px, py), (px + 70, py + 14), _b((200, 225, 255)), -1, cv2.LINE_AA)
    glow(img, px + 35, py - 10, 90, (170, 200, 255), 60)
    return painterly(img)

def park_bench(p):
    """An empty park bench under a streetlamp at dusk, bare trees, a path."""
    img = vgrad([(0, p['top']), (0.42, p['mid']), (0.6, p['hor']), (0.62, mix(p['mid'], p['dark'], 0.4)), (1, p['dark'])])
    fill_below(img, ridge(671, 1280, 60, 4), mix(p['dark'], p['mid'], 0.3), soft=14, alpha=0.8)
    _poly(img, [[BW * 0.42, 1300], [BW * 0.58, 1300], [BW * 0.95, BH], [BW * 0.05, BH]], mix(p['mid'], p['dark'], 0.25), blur=6)
    rng = np.random.default_rng(672); col = mix(p['dark'], (0, 0, 0), 0.5)
    def tree(c, x, base, ln, w):
        def br(x, y, ang, ln, w, d):
            if d == 0: return
            x2, y2 = x + ln * math.cos(ang), y - ln * math.sin(ang)
            c.set_line_width(w); c.move_to(x, y); c.line_to(x2, y2); c.stroke()
            for i in range(2): br(x2, y2, ang + rng.uniform(-0.6, 0.6) + (0.15 if i else -0.15), ln * rng.uniform(0.62, 0.78), w * 0.66, d - 1)
        br(x, base, math.pi / 2 + rng.uniform(-0.05, 0.05), ln, w, 8)
    def draw(c):
        src(c, col); c.set_line_cap(cairo.LINE_CAP_ROUND)
        tree(c, 120, 1320, 260, 30); tree(c, 1080, 1300, 230, 26)
        lx = 300; c.set_line_width(14); c.move_to(lx, 1620); c.line_to(lx, 780); c.stroke()
        c.set_line_width(8); c.move_to(lx, 790); c.curve_to(lx, 740, lx + 90, 740, lx + 100, 790); c.stroke()
        bx, by = 520, 1560
        for yy in (by - 160, by - 120, by - 40): c.rectangle(bx, yy, 420, 22); c.fill()
        c.set_line_width(14)
        for x in (bx + 30, bx + 390): c.move_to(x, by - 40); c.line_to(x, by + 70); c.stroke()
    paint(img, draw)
    glow(img, 400, 815, 60, (255, 236, 200), 220); glow(img, 400, 830, 300, WARM, 50)
    _cone(img, (400, 830), 40, 1700, 380, WARM, 0.2, blur=40)
    mist(img, p, 673, 1300, 120, 0.25, 'hor')
    return painterly(img)

# ------------------------------------------------------------------ v5: gifts
def gift_table(p):
    """Wrapped gifts in the foreground, tree lights melting into bokeh behind."""
    img = vgrad([(0, mix(p['dark'], p['mid'], 0.2)), (0.6, p['mid']), (0.62, mix(p['dark'], p['mid'], 0.35)), (1, p['dark'])])
    soft_bokeh(img, p, 681, 60, 18, 70, 0.08, 0.62, 22, 0.6, warm=0.7)
    soft_bokeh(img, p, 682, 90, 5, 14, 0.12, 0.6, 4, 0.4, warm=0.8)
    tm = np.zeros((BH, BW), np.float32)
    cv2.fillPoly(tm, [np.array([[900, 120], [1188, 1300], [620, 1300]], np.int32)], 1.0); tm = cv2.GaussianBlur(tm, (0, 0), 30)
    img *= (1 - 0.45 * tm[..., None])
    boxes = [(80, 1380, 380, 300, (150, 30, 40), (230, 190, 110)), (420, 1240, 300, 440, (30, 80, 60), (240, 220, 200)),
             (690, 1460, 420, 220, (220, 210, 196), (170, 30, 40)), (300, 1560, 260, 160, (60, 40, 90), (230, 190, 110))]
    for x, y, w, h, col, rib in boxes:
        cv2.rectangle(img, (x, y), (x + w, y + h), _b(mix(col, p['dark'], 0.25)), -1, cv2.LINE_AA)
        hl = np.zeros((BH, BW), np.float32); cv2.rectangle(hl, (x, y), (x + w, y + h), 1.0, -1)
        img += (cv2.GaussianBlur(hl, (0, 0), 1) * np.clip(1 - (np.arange(BH)[:, None] - y) / h, 0, 1))[..., None] * _f(WARM) * 0.18
        cv2.rectangle(img, (x + w // 2 - 12, y), (x + w // 2 + 12, y + h), _b(rib), -1, cv2.LINE_AA)
        cv2.rectangle(img, (x, y + h // 2 - 10), (x + w, y + h // 2 + 10), _b(rib), -1, cv2.LINE_AA)
        for s in (-1, 1): cv2.ellipse(img, (x + w // 2 + s * 34, y - 14), (38, 20), s * 20, 0, 360, _b(rib), 7, cv2.LINE_AA)
    sh = np.zeros((BH, BW), np.float32); cv2.rectangle(sh, (40, 1700), (1150, 1760), 1.0, -1)
    img *= (1 - 0.5 * cv2.GaussianBlur(sh, (0, 0), 24)[..., None])
    return painterly(img)

def shop_window(p):
    """A snowy street at night, one big warm shop window, a lamp post."""
    img = vgrad([(0, (6, 8, 16)), (0.5, mix(p['top'], p['mid'], 0.4)), (0.72, mix(p['dark'], p['mid'], 0.4)), (0.73, mix(p['light'], p['mid'], 0.55)), (1, mix(p['light'], p['mid'], 0.35))])
    _poly(img, [[0, 300], [BW, 360], [BW, 1540], [0, 1540]], mix(p['dark'], p['mid'], 0.3), blur=2)
    img[300:1540] *= (0.85 + 0.3 * fbm(1240, BW, 691, base=5, aspect=(3, 1)))[..., None]
    wx0, wy0, wx1, wy1 = 200, 760, 1000, 1400
    inside = vgrad([(0, (255, 190, 120)), (1, (180, 100, 60))])
    soft_bokeh(inside, p, 692, 30, 10, 36, 0.36, 0.66, 10, 0.9, warm=0.9)
    m = np.zeros((BH, BW), np.float32); cv2.rectangle(m, (wx0, wy0), (wx1, wy1), 1.0, -1)
    for x in (wx0 + 266, wx0 + 533): cv2.line(m, (x, wy0), (x, wy1), 0, 10)
    m = cv2.GaussianBlur(m, (0, 0), 1.5)
    img[:] = img * (1 - m[..., None]) + inside * 0.9 * m[..., None]
    glow(img, 600, 1100, 520, WARM, 40)
    _poly(img, [[wx0 - 40, 680], [wx1 + 40, 680], [wx1 + 20, 740], [wx0 - 20, 740]], (120, 30, 36))
    _cone(img, (600, 1400), 400, 1900, 640, WARM, 0.32, blur=36)
    img[1540:] += (fbm(BH - 1540, BW, 693, base=8)[..., None] - 0.5) * 18
    cv2.line(img, (1100, 1820), (1100, 900), _b((12, 12, 16)), 12, cv2.LINE_AA)
    glow(img, 1100, 890, 50, (255, 240, 210), 200); glow(img, 1100, 900, 240, WARM, 40)
    return painterly(img)

# ------------------------------------------------------------------ v6: good news
def rooftop_dawn(p):
    """Sunrise over a city seen from a rooftop: water tower, railing, gold haze."""
    hz = 1180
    img = vgrad([(0, p['top']), (0.35, p['mid']), (0.54, p['hor']), (0.56, mix(p['hor'], p['light'], 0.4)), (1, p['dark'])])
    glow(img, 720, hz - 40, 90, (255, 245, 220), 255); glow(img, 720, hz - 40, 380, p['light'], 90); glow(img, 720, hz, 900, p['acc'], 40)
    rng = np.random.default_rng(701); x = -20
    while x < BW + 20:
        w = rng.integers(50, 140); h = rng.integers(80, 420) * (0.6 if abs(x - 720) < 200 else 1)
        col = mix(p['mid'], p['dark'], 0.55 + 0.2 * rng.random())
        cv2.rectangle(img, (int(x), int(hz - h)), (int(x + w), BH), _b(col), -1)
        x += w + rng.integers(-10, 20)
    mist(img, p, 702, hz - 60, 120, 0.45, 'hor')
    _poly(img, [[0, 1500], [BW, 1450], [BW, BH], [0, BH]], mix(p['dark'], (0, 0, 0), 0.4))
    col = (12, 10, 14)
    def draw(c):
        src(c, col); tx, ty = 170, 1050
        c.rectangle(tx, ty, 220, 230); c.fill()
        c.move_to(tx - 15, ty); c.line_to(tx + 110, ty - 90); c.line_to(tx + 235, ty); c.close_path(); c.fill()
        c.set_line_width(10)
        for xx in (tx + 20, tx + 200): c.move_to(xx, ty + 230); c.line_to(xx - 20, 1500); c.stroke()
        c.set_line_width(12); c.move_to(0, 1600); c.line_to(BW, 1540); c.stroke()
        c.set_line_width(8)
        for xx in np.linspace(30, BW - 30, 9): c.move_to(xx, 1600 - 60 * xx / BW); c.line_to(xx, 1800); c.stroke()
    paint(img, draw)
    return painterly(img)

def fireworks(p):
    """Fireworks over a dark lake, mirrored in the water."""
    hz = 1300
    img = vgrad([(0, (4, 4, 12)), (0.5, p['top']), (0.6, mix(p['top'], p['mid'], 0.6)), (1, p['dark'])])
    lay = np.zeros_like(img); rng = np.random.default_rng(711)
    for cx, cy, r, col in ((380, 520, 260, p['acc']), (820, 760, 210, p['light']), (560, 940, 150, (255, 150, 170))):
        for i in range(70):
            a = i / 70 * TAU + rng.uniform(-0.02, 0.02); rr = r * rng.uniform(0.75, 1.0)
            x2, y2 = cx + rr * math.cos(a), cy + rr * math.sin(a) + 0.15 * rr
            cv2.line(lay, (cx, cy), (int(x2), int(y2)), _b(col, 0.35), 2, cv2.LINE_AA)
            cv2.circle(lay, (int(x2), int(y2)), 4, _b(col, 1.0), -1, cv2.LINE_AA)
    img[:hz] += (cv2.GaussianBlur(lay, (0, 0), 10) * 1.6 + cv2.GaussianBlur(lay, (0, 0), 2) * 0.9 + lay * 0.5)[:hz]
    fill_below(img, ridge(712, hz, 70, 7), (8, 8, 12), soft=3)
    refl = cv2.flip(img[2 * hz - BH:hz], 0)
    rip = fbm(BH - hz, BW, 713, base=6, aspect=(10, 1))[..., None]
    img[hz:] = img[hz:] * 0.3 + cv2.GaussianBlur(refl, (0, 0), 4) * 0.55 * (0.6 + 0.8 * rip)
    return painterly(img)

BUILD.update(kitchen_night=kitchen_night, dinner_table=dinner_table, scanner_room=scanner_room, aurora=aurora,
             two_chairs=two_chairs, winter_field=winter_field, sofa_lamp=sofa_lamp, park_bench=park_bench,
             gift_table=gift_table, shop_window=shop_window, rooftop_dawn=rooftop_dawn, fireworks=fireworks)

# ------------------------------------------------------------------ overlays (frame coords)
def aurora_anim(c, t, a=1.0, col=(0.45, 1.0, 0.8)):
    """Slow shimmering veil drifting across the aurora."""
    for j in range(3):
        y = 420 + 200 * j + 40 * math.sin(t * 0.3 + j)
        g = cairo.LinearGradient(0, y - 220, 0, y + 60)
        g.add_color_stop_rgba(0, *col, 0); g.add_color_stop_rgba(0.8, *col, 0.05 * a * (0.6 + 0.4 * math.sin(t * 0.8 + j * 2)))
        g.add_color_stop_rgba(1, *col, 0); c.set_source(g); c.rectangle(0, y - 220, W, 280); c.fill()

_FW = np.random.default_rng(721).random((40, 4))
def fireworks_anim(c, t, a=1.0, every=2.4, ymax=1050):
    """A new burst every few seconds: expanding, falling, fading sparks."""
    k = int(t // every); age = t - k * every
    for kk in (k - 1, k):
        if kk < 0: continue
        ag = t - kk * every
        if ag > 3.2: continue
        r0 = _FW[kk % 40]; cx, cy = 160 + r0[0] * (W - 320), 260 + r0[1] * (ymax - 500)
        col = ((1, 0.8, 0.45), (0.95, 0.6, 0.75), (0.7, 0.85, 1))[kk % 3]
        R = 240 * (1 - math.exp(-ag * 2.2)); fade = max(0.0, 1 - ag / 3.2)
        for i in range(48):
            ang = i / 48 * TAU + r0[2]
            x, y = cx + R * math.cos(ang), cy + R * math.sin(ang) + 40 * ag * ag
            c.set_source_rgba(*col, a * fade * (0.7 + 0.3 * math.sin(i * 1.7 + t * 20)))
            c.arc(x, y, 3.2, 0, TAU); c.fill()

def scan_pulse(c, t, cx=W / 2, cy=860, a=1.0, period=3.0):
    """A soft ring pulsing outward from the scanner bore (the 'alarm')."""
    for k in range(2):
        ph = ((t + k * period / 2) % period) / period
        r = 240 + 360 * ph
        c.set_source_rgba(0.75, 0.9, 1.0, a * 0.22 * (1 - ph)); c.set_line_width(6); c.arc(cx, cy, r, 0, TAU); c.stroke()

def candle_flicker(c, t, pts, a=1.0):
    """Tiny breathing glows on given flame positions [(x, y, r)]."""
    for i, (x, y, r) in enumerate(pts):
        al = a * (0.25 + 0.12 * math.sin(t * 9 + i * 2.3) + 0.08 * math.sin(t * 23 + i))
        g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, 1, 0.8, 0.5, al); g.add_color_stop_rgba(1, 1, 0.8, 0.5, 0)
        c.set_source(g); c.arc(x, y, r, 0, TAU); c.fill()
