"""Twelve more painterly scenes (Dec 18-20 batch), same canvas and palettes as scenes2.py.
Import this module after scenes2: it registers its builders in scenes2.BUILD."""
import math, numpy as np, cv2, cairocffi as cairo
from scenes import fbm, vgrad, ridge, fill_below, glow, painterly, BW, BH, W, H, TAU
from scenes2 import PAL, mix, soft_bokeh, BUILD

def _b(col, k=1.0): return tuple(float(x) * k for x in col[::-1])      # rgb -> cv2 bgr
def _f(col): return np.array(col[::-1], np.float32)

def paint(img, fn):
    """Draw with cairo (canvas coords) and composite over the float BGR image."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, BW, BH); c = cairo.Context(s)
    fn(c); s.flush()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(BH, BW, 4).astype(np.float32)
    al = a[..., 3:4] / 255
    img[:] = img * (1 - al) + a[..., :3]

def src(c, col, a=1.0): c.set_source_rgba(col[0] / 255, col[1] / 255, col[2] / 255, a)

def mist(img, p, seed, y, spread, strength, col='light'):
    m = fbm(BH, BW, seed, base=3, aspect=(4, 1)); band = np.exp(-((np.arange(BH) - y) / spread) ** 2)[:, None]
    img += (m * band)[..., None] * _f(p[col]) * strength

# ------------------------------------------------------------------ v1: alone with your thoughts
def bare_room(p):
    """An empty room: one wooden chair, a tall window, cold light on the floor."""
    fy = int(BH * 0.6)
    img = vgrad([(0, mix(p['dark'], p['mid'], 0.3)), (0.6, mix(p['dark'], p['mid'], 0.5)), (0.601, mix(p['dark'], p['mid'], 0.22)), (1, p['dark'])])
    img += (fbm(BH, BW, 501, base=6)[..., None] - 0.5) * 14
    wx0, wy0, wx1, wy1 = 150, 470, 470, 1120
    win = np.zeros((BH, BW), np.float32); cv2.rectangle(win, (wx0, wy0), (wx1, wy1), 1.0, -1)
    cv2.line(win, ((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1), 0, 12); cv2.line(win, (wx0, 790), (wx1, 790), 0, 12)
    sky = 0.75 + 0.25 * fbm(BH, BW, 502, base=3)
    img += (cv2.GaussianBlur(win, (0, 0), 2.5) * sky)[..., None] * _f(p['light']) * 0.8
    glow(img, (wx0 + wx1) / 2, 800, 460, p['acc'], 40)
    pts = np.array([[wx0 + 30, fy + 20], [wx1 + 10, fy + 20], [wx1 + 560, BH - 80], [wx0 + 300, BH - 80]], np.int32)
    patch = np.zeros((BH, BW), np.float32); cv2.fillPoly(patch, [pts], 1.0); patch = cv2.GaussianBlur(patch, (0, 0), 26)
    img += patch[..., None] * _f(p['light']) * 0.2
    cx, base = 770, 1700; col = _b(mix(p['dark'], (0, 0, 0), 0.55))
    cv2.fillPoly(img, [np.array([[cx - 120, base - 280], [cx + 110, base - 280], [cx + 140, base - 238], [cx - 100, base - 238]], np.int32)], col, cv2.LINE_AA)
    for x0, x1 in ((cx - 92, cx - 100), (cx + 128, cx + 136), (cx - 60, cx - 62), (cx + 92, cx + 96)):
        cv2.line(img, (x0, base - 240), (x1, base - (0 if x0 in (cx - 92, cx + 128) else 50)), col, 13, cv2.LINE_AA)
    cv2.line(img, (cx - 110, base - 275), (cx - 92, base - 610), col, 15, cv2.LINE_AA); cv2.line(img, (cx + 100, base - 275), (cx + 118, base - 610), col, 15, cv2.LINE_AA)
    for yy in (base - 590, base - 520, base - 450): cv2.line(img, (cx - 96, yy), (cx + 114, yy), col, 13, cv2.LINE_AA)
    sh = np.zeros((BH, BW), np.float32); cv2.ellipse(sh, (cx + 150, base + 6), (250, 38), -6, 0, 360, 1.0, -1)
    img *= (1 - 0.5 * cv2.GaussianBlur(sh, (0, 0), 16)[..., None])
    return painterly(img)

def fog_tree(p):
    """A lone bare tree in a misty field."""
    img = vgrad([(0, p['top']), (0.48, p['mid']), (0.66, mix(p['hor'], p['light'], 0.12)), (0.7, p['mid']), (1, p['dark'])])
    fill_below(img, ridge(511, 1400, 50, 3), mix(p['mid'], p['dark'], 0.45), soft=30, alpha=0.55)
    fill_below(img, ridge(512, 1540, 24, 4), mix(p['dark'], p['mid'], 0.25), soft=5)
    rng = np.random.default_rng(513); col = mix(p['dark'], (0, 0, 0), 0.45)
    def draw(c):
        src(c, col); c.set_line_cap(cairo.LINE_CAP_ROUND)
        def br(x, y, ang, ln, w, d):
            if d == 0: return
            x2, y2 = x + ln * math.cos(ang), y - ln * math.sin(ang)
            c.set_line_width(w); c.move_to(x, y); c.curve_to(x + (x2 - x) * 0.4 + rng.uniform(-8, 8), y + (y2 - y) * 0.4, x2, y2, x2, y2); c.stroke()
            for i in range(2 if d > 3 else int(rng.integers(2, 4))):
                br(x2, y2, ang + rng.uniform(-0.55, 0.55) + (0.12 if i else -0.12), ln * rng.uniform(0.66, 0.8), w * 0.68, d - 1)
        br(BW * 0.54, 1555, math.pi / 2 + 0.05, 300, 40, 9)
    paint(img, draw)
    mist(img, p, 520, 1380, 170, 0.32); mist(img, p, 521, 1560, 140, 0.4); mist(img, p, 522, 1150, 220, 0.16)
    return painterly(img)

# ------------------------------------------------------------------ v2: fear and attraction
def canyon_bridge(p):
    """A narrow suspension bridge strung across a deep, misty canyon."""
    img = vgrad([(0, p['top']), (0.3, p['mid']), (0.48, p['hor']), (0.75, p['mid']), (1, p['dark'])])
    glow(img, BW * 0.5, 980, 520, p['light'], 55)
    yy = np.arange(BH, dtype=np.float32); xx = np.arange(BW, dtype=np.float32)[None, :]
    for side, seed, tint in (('L', 531, 0.32), ('R', 532, 0.42)):
        n = fbm(BH, 1, seed, octaves=6, base=6)[:, 0]; n2 = fbm(BH, 1, seed + 9, octaves=3, base=2)[:, 0]
        xb = (300 + 170 * (yy / BH) + (n - 0.5) * 150 + (n2 - 0.5) * 120) if side == 'L' else (BW - 290 - 150 * (yy / BH) + (n - 0.5) * 150 + (n2 - 0.5) * 120)
        m = cv2.GaussianBlur(((xx < xb[:, None]) if side == 'L' else (xx > xb[:, None])).astype(np.float32), (0, 0), 1.6)
        tex = 0.7 + 0.6 * fbm(BH, BW, seed + 5, base=9, aspect=(1, 4))
        rock = _f(mix(p['dark'], p['mid'], tint)) * tex[..., None]
        edge = cv2.GaussianBlur(m, (0, 0), 30) * (1 - m)
        img[:] = img * (1 - m[..., None]) + rock * m[..., None]
        img += (cv2.GaussianBlur(m, (0, 0), 8) - m).clip(0, 1)[..., None] * _f(p['light']) * 0.25 + edge[..., None] * 0
    depth = np.clip((yy - 1150) / 900, 0, 1)[:, None, None]
    img += depth * _f(p['hor']) * 0.45 * fbm(BH, BW, 533, base=3, aspect=(3, 1))[..., None]
    x0, x1, yd, sag = 250.0, BW - 250.0, 860.0, 110.0
    def deck(x, off=0.0): u = (x - (x0 + x1) / 2) / ((x1 - x0) / 2); return yd + off + sag * (1 - u * u)
    col = mix(p['dark'], (0, 0, 0), 0.35)
    def draw(c):
        src(c, col)
        for off, w in ((0, 7), (-62, 2.5)):
            c.set_line_width(w); c.move_to(x0, deck(x0, off))
            for x in np.linspace(x0, x1, 80): c.line_to(x, deck(x, off))
            c.stroke()
        c.set_line_width(1.6)
        for x in np.linspace(x0 + 30, x1 - 30, 16):
            c.move_to(x, deck(x, -62)); c.line_to(x, deck(x)); c.stroke()
        c.set_line_width(4); c.move_to(x0 - 30, deck(x0) - 120); c.line_to(x0, deck(x0, -62)); c.move_to(x1 + 30, deck(x1) - 120); c.line_to(x1, deck(x1, -62)); c.stroke()
    paint(img, draw)
    mist(img, p, 534, 1150, 160, 0.3); mist(img, p, 535, 1500, 260, 0.35, 'hor')
    return painterly(img)

def string_lights(p):
    """Warm string lights hung across a dark evening, soft bokeh behind (a night out together)."""
    img = vgrad([(0, mix(p['top'], (0, 0, 0), 0.3)), (0.55, p['mid']), (1, p['dark'])])
    soft_bokeh(img, p, 541, 46, 24, 80, 0.45, 1.0, 26, 0.5, warm=0.6)
    soft_bokeh(img, p, 542, 70, 6, 16, 0.5, 0.95, 5, 0.3, warm=0.5)
    lay = np.zeros_like(img); rng = np.random.default_rng(543)
    for k, (ya, yb, sag, n) in enumerate(((380, 520, 230, 15), (700, 610, 190, 13), (980, 1060, 260, 16))):
        xs = np.linspace(-40, BW + 40, n)
        def y_at(x): u = (x - BW / 2) / (BW / 2 + 40); return ya + (yb - ya) * (x + 40) / (BW + 80) + sag * (1 - u * u)
        pts = np.array([[x, y_at(x)] for x in np.linspace(-40, BW + 40, 60)], np.int32)
        cv2.polylines(img, [pts], False, _b(mix(p['dark'], (0, 0, 0), 0.3)), 3, cv2.LINE_AA)
        for x in xs:
            y = y_at(x) + 22; r = 9 + 3 * k; kk = rng.uniform(0.75, 1.0)
            cv2.circle(lay, (int(x), int(y)), r, _b((255, 214, 150), kk), -1, cv2.LINE_AA)
    img += cv2.GaussianBlur(lay, (0, 0), 16) * 1.3 + cv2.GaussianBlur(lay, (0, 0), 3) * 0.9 + lay * 0.4
    return painterly(img)

# ------------------------------------------------------------------ v3: fresh start
def fresh_snow(p):
    """Low dawn sun over an untouched snowfield; one line of footprints walks toward it."""
    img = vgrad([(0, p['top']), (0.4, p['mid']), (0.555, mix(p['hor'], p['light'], 0.3)), (0.56, mix(p['light'], (255, 255, 255), 0.2)), (1, mix(p['light'], p['mid'], 0.45))])
    sx, sy = BW * 0.5, 1150
    glow(img, sx, sy, 520, p['acc'], 70); glow(img, sx, sy, 90, (255, 245, 225), 255)
    cl = fbm(BH, BW, 551, base=3, aspect=(5, 1)); band = np.exp(-((np.arange(BH) - 900) / 260.0) ** 2)[:, None, None]
    img += (cl ** 2)[..., None] * _f(p['light']) * 0.45 * band
    fill_below(img, ridge(552, 1175, 26, 5), mix(p['hor'], p['light'], 0.45), soft=6)
    yy = np.arange(BH, dtype=np.float32)[:, None, None]
    snow = 0.88 + 0.12 * fbm(BH, BW, 553, base=12, aspect=(1, 3))[..., None]
    m = (yy > 1185)
    img[:] = np.where(m, img * snow, img)
    glow(img, sx, 1300, 380, p['acc'], 35)
    rng = np.random.default_rng(554)
    for i in range(26):
        f = i / 26.0; y = 2050 - (2050 - 1200) * (1 - (1 - f) ** 1.9); sc = 1 - f * 0.93
        x = sx + (40 if i % 2 else -40) * sc + 60 * (1 - f) ** 2
        cv2.ellipse(img, (int(x), int(y)), (max(2, int(26 * sc)), max(1, int(12 * sc))), 0, 0, 360, _b(mix(p['mid'], p['light'], 0.25)), -1, cv2.LINE_AA)
    return painterly(img)

def open_door(p):
    """A dark room; a door stands open and morning light pours across the floor."""
    img = vgrad([(0, mix(p['dark'], (0, 0, 0), 0.3)), (0.62, mix(p['dark'], p['mid'], 0.25)), (0.621, mix(p['dark'], p['mid'], 0.12)), (1, p['dark'])])
    img += (fbm(BH, BW, 561, base=5)[..., None] - 0.5) * 12
    dx0, dy0, dx1, dy1 = 430, 560, 760, 1310
    door = np.zeros((BH, BW), np.float32); cv2.rectangle(door, (dx0, dy0), (dx1, dy1), 1.0, -1)
    outside = vgrad([(0, mix(p['light'], (255, 255, 255), 0.4)), (0.5, p['light']), (1, p['acc'])])
    img[:] = img * (1 - door[..., None]) + outside * door[..., None]
    glow(img, (dx0 + dx1) / 2, 1050, 520, p['acc'], 65); glow(img, (dx0 + dx1) / 2, 950, 200, p['light'], 90)
    pts = np.array([[dx0, dy1], [dx1, dy1], [dx1 + 420, BH], [dx0 - 420, BH]], np.int32)
    spill = np.zeros((BH, BW), np.float32); cv2.fillPoly(spill, [pts], 1.0); spill = cv2.GaussianBlur(spill, (0, 0), 24)
    img += spill[..., None] * _f(p['light']) * 0.5
    leaf = np.array([[dx1, dy0], [dx1 + 170, dy0 - 60], [dx1 + 170, dy1 + 70], [dx1, dy1]], np.int32)
    cv2.fillPoly(img, [leaf], _b(mix(p['dark'], p['mid'], 0.35)), cv2.LINE_AA)
    cv2.circle(img, (dx1 + 140, 960), 9, _b(p['acc'], 0.7), -1, cv2.LINE_AA)
    return painterly(img)

# ------------------------------------------------------------------ v4: strangers on a train
def train_window(p):
    """Inside a night commuter train: a long window of blurred city lights, seat backs, a steel pole."""
    img = vgrad([(0, mix(p['dark'], (0, 0, 0), 0.4)), (0.3, mix(p['dark'], p['mid'], 0.3)), (1, p['dark'])])
    wy0, wy1 = 560, 1180
    win = vgrad([(0, mix(p['top'], (0, 0, 0), 0.3)), (0.5, p['mid']), (1, mix(p['hor'], p['dark'], 0.4))])
    rng = np.random.default_rng(571); streak = np.zeros_like(img)
    for _ in range(55):
        y = rng.uniform(wy0 + 60, wy1 - 60); x = rng.uniform(-200, BW); ln = rng.uniform(200, 700)
        col = (255, 200, 140) if rng.random() < 0.45 else p['acc'] if rng.random() < 0.6 else p['light']
        cv2.line(streak, (int(x), int(y)), (int(x + ln), int(y)), _b(col, rng.uniform(0.25, 0.8)), int(rng.uniform(2, 7)), cv2.LINE_AA)
    win += cv2.GaussianBlur(streak, (0, 0), 13) * 1.6
    bk = np.zeros_like(img); soft_bokeh(bk, p, 572, 30, 20, 60, 0.3, 0.55, 18, 0.5, warm=0.5); win += bk
    m = np.zeros((BH, BW), np.float32); cv2.rectangle(m, (-10, wy0), (BW + 10, wy1), 1.0, -1); m = cv2.GaussianBlur(m, (0, 0), 3)
    img[:] = img * (1 - m[..., None]) + win * m[..., None]
    for x in (380, 820):
        cv2.rectangle(img, (x - 14, wy0 - 10), (x + 14, wy1 + 10), _b(mix(p['dark'], (0, 0, 0), 0.4)), -1, cv2.LINE_AA)
    cv2.rectangle(img, (-10, wy1), (BW + 10, wy1 + 40), _b(mix(p['dark'], p['mid'], 0.4)), -1)
    refl = np.zeros((BH, BW), np.float32); cv2.rectangle(refl, (0, wy1 + 40), (BW, BH), 1.0, -1)
    img += (cv2.GaussianBlur(streak, (0, 0), 22) * 0.25) * cv2.GaussianBlur(refl, (0, 0), 10)[..., None]
    for x0 in (-80, 660):
        seat = np.array([[x0, 1350], [x0 + 520, 1330], [x0 + 540, BH], [x0 - 20, BH]], np.int32)
        cv2.fillPoly(img, [seat], _b(mix(p['dark'], p['mid'], 0.18)), cv2.LINE_AA)
        cv2.line(img, (x0 + 20, 1352), (x0 + 510, 1333), _b(mix(p['mid'], p['light'], 0.2)), 4, cv2.LINE_AA)
    cv2.line(img, (560, 0), (560, BH), _b(mix(p['light'], p['mid'], 0.5)), 16, cv2.LINE_AA)
    cv2.line(img, (553, 0), (553, BH), _b(p['light'], 0.9), 3, cv2.LINE_AA)
    return painterly(img)

def platform(p):
    """An empty station platform at night, lamps and rails receding into fog."""
    img = vgrad([(0, mix(p['top'], (0, 0, 0), 0.3)), (0.45, p['mid']), (0.52, mix(p['hor'], p['dark'], 0.2)), (1, p['dark'])])
    vx, vy = BW * 0.56, 1030
    glow(img, vx, vy, 420, p['acc'], 45)
    def poly(pts, col): cv2.fillPoly(img, [np.array(pts, np.int32)], _b(col), cv2.LINE_AA)
    poly([[vx, vy + 10], [BW + 300, 1560], [BW + 300, BH], [180, BH]], mix(p['dark'], p['mid'], 0.32))
    cv2.line(img, (int(vx), vy + 10), (180, BH), _b(mix(p['light'], p['acc'], 0.5), 0.75), 8, cv2.LINE_AA)
    for k, xb in enumerate((-260, 40)):
        cv2.line(img, (int(vx - 6 + k * 4), vy + 14), (xb, BH), _b(mix(p['light'], p['mid'], 0.4), 0.8), 6, cv2.LINE_AA)
    for i in range(9):
        f = (1 - i / 9.0) ** 2.2; x = vx + (BW + 60 - vx) * f * 0.8; ybot = vy + 10 + (1560 - vy - 10) * f * 0.92
        ytop = ybot - 900 * f - 60; cv2.line(img, (int(x), int(ytop)), (int(x), int(ybot)), _b(mix(p['dark'], (0, 0, 0), 0.3)), max(2, int(8 * f + 2)), cv2.LINE_AA)
        glow(img, x, ytop, 20 + 120 * f, (255, 214, 160), 120); glow(img, x, ytop, 6 + 18 * f, (255, 240, 220), 255)
    mist(img, p, 581, vy, 160, 0.35)
    return painterly(img)

# ------------------------------------------------------------------ v5: endings
def glacier_water(p):
    """Still, icy water with drifting ice and cold mist under a pale sky."""
    img = vgrad([(0, p['top']), (0.36, p['mid']), (0.44, mix(p['hor'], p['light'], 0.35)), (0.445, p['mid']), (1, p['dark'])])
    fill_below(img, ridge(591, 920, 140, 4), mix(p['mid'], p['dark'], 0.3), soft=4)
    fill_below(img, ridge(592, 935, 30, 8), mix(p['hor'], p['light'], 0.5), soft=2, alpha=0.5)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    water = (yy > 940)[..., None]
    rip = fbm(BH, BW, 593, base=10, aspect=(9, 1))
    img += water * (rip[..., None] - 0.5) * 34
    img += water * np.exp(-((xx - BW * 0.45) / 220) ** 2)[..., None] * np.clip((yy - 940) / 60, 0, 1)[..., None] * np.exp(-(yy - 940) / 700)[..., None] * _f(p['light']) * 0.35
    rng = np.random.default_rng(594)
    for i in range(22):
        y = 960 + (i / 22.0) ** 1.6 * 1100; s = 0.2 + (y - 960) / 1100 * 1.4; x = rng.uniform(-50, BW + 50); w = rng.uniform(60, 220) * s
        pts = [[x + w * math.cos(a) * rng.uniform(0.7, 1.1), y + w * 0.22 * math.sin(a) * rng.uniform(0.7, 1.1)] for a in np.linspace(0, TAU, 9)[:-1]]
        fl = np.zeros((BH, BW), np.float32); cv2.fillPoly(fl, [np.array(pts, np.int32)], 1.0, cv2.LINE_AA)
        fl = cv2.GaussianBlur(fl, (0, 0), 1.5 + 2 * s)
        shade = 0.55 + 0.45 * np.clip((y + w * 0.2 - yy) / (w * 0.4 + 1), 0, 1)
        img[:] = img * (1 - 0.8 * fl[..., None]) + 0.8 * fl[..., None] * _f(mix(p['light'], p['mid'], 0.25)) * shade[..., None]
    mist(img, p, 595, 930, 110, 0.45); mist(img, p, 596, 1250, 220, 0.2)
    return painterly(img)

def last_light(p):
    """Layered hills at the very end of the day; a path winds toward the last light."""
    img = vgrad([(0, p['top']), (0.32, p['mid']), (0.5, mix(p['hor'], p['light'], 0.5)), (0.56, p['hor']), (1, p['dark'])])
    sx, sy = BW * 0.4, 1140
    glow(img, sx, sy, 600, p['acc'], 60); glow(img, sx, sy, 70, (255, 248, 230), 255)
    cl = fbm(BH, BW, 601, base=3, aspect=(6, 1)); band = np.exp(-((np.arange(BH) - 860) / 220.0) ** 2)[:, None, None]
    img += (cl ** 2.2)[..., None] * _f(p['light']) * 0.5 * band
    for k, (base, amp, t) in enumerate(((1180, 120, 0.15), (1290, 140, 0.35), (1420, 160, 0.55), (1600, 170, 0.78))):
        fill_below(img, ridge(610 + k, base, amp, 3), mix(mix(p['hor'], p['mid'], 0.5), p['dark'], t), soft=3)
        mist(img, p, 620 + k, base - 10, 50, 0.18 * (1 - t), 'hor')
    pts = []
    for i in range(60):
        f = i / 59.0; y = BH + 20 - (BH + 20 - 1200) * f ** 0.8; x = sx + (1 - f) ** 1.3 * 420 * math.sin(f * 7 + 0.6) + (1 - f) * 120
        pts.append((x, y, 6 + 150 * (1 - f) ** 2.2))
    def draw(c):
        c.set_source_rgba(*[v / 255 for v in mix(p['hor'], p['light'], 0.3)], 0.55)
        c.move_to(pts[0][0] - pts[0][2], pts[0][1])
        for x, y, w in pts: c.line_to(x - w, y)
        for x, y, w in reversed(pts): c.line_to(x + w, y)
        c.close_path(); c.fill()
    paint(img, draw)
    return painterly(img)

# ------------------------------------------------------------------ v6: name it
def spider_web(p):
    """A dew-covered spider web in morning mist (quiet, not frightening)."""
    img = vgrad([(0, p['top']), (0.5, p['mid']), (1, p['dark'])])
    soft_bokeh(img, p, 631, 40, 30, 90, 0.0, 1.0, 30, 0.35, warm=0.05)
    cx, cy, R = BW * 0.52, 980, 640; rng = np.random.default_rng(632)
    angs = np.sort(rng.uniform(0, TAU, 22))
    lay = np.zeros((BH, BW), np.float32); dew = np.zeros((BH, BW), np.float32)
    ends = [(cx + R * rng.uniform(0.85, 1.1) * math.cos(a), cy + R * rng.uniform(0.85, 1.1) * math.sin(a)) for a in angs]
    for x, y in ends: cv2.line(lay, (int(cx), int(cy)), (int(x), int(y)), 1.0, 2, cv2.LINE_AA)
    for ring in range(1, 34):
        r = 40 + ring * 18
        prev = None
        for i in range(len(angs) + 1):
            a = angs[i % len(angs)]; ex, ey = ends[i % len(ends)]; L = math.hypot(ex - cx, ey - cy)
            if r > L: prev = None; continue
            pt = (cx + (ex - cx) * r / L, cy + (ey - cy) * r / L + 6 * math.sin(ring + i))
            if prev: cv2.line(lay, (int(prev[0]), int(prev[1])), (int(pt[0]), int(pt[1])), 0.8, 1, cv2.LINE_AA)
            if rng.random() < 0.5: cv2.circle(dew, (int(pt[0]), int(pt[1])), int(rng.uniform(2, 6)), 1.0, -1, cv2.LINE_AA)
            prev = pt
    img += cv2.GaussianBlur(lay, (0, 0), 0.8)[..., None] * _f(p['light']) * 0.55
    img += (cv2.GaussianBlur(dew, (0, 0), 1.0) * 0.9 + cv2.GaussianBlur(dew, (0, 0), 6) * 1.2)[..., None] * _f(p['light'])
    mist(img, p, 633, 1500, 300, 0.25)
    return painterly(img)

def cave_light(p):
    """Looking out of a dark cave toward a bright, misty valley."""
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    img = vgrad([(0, mix(p['light'], p['mid'], 0.35)), (0.45, mix(p['light'], p['hor'], 0.5)), (0.62, p['hor']), (1, p['mid'])])
    fill_below(img, ridge(641, 1180, 160, 3), mix(p['hor'], p['mid'], 0.4), soft=6)
    fill_below(img, ridge(642, 1300, 120, 4), mix(p['mid'], p['hor'], 0.3), soft=5)
    mist(img, p, 643, 1230, 120, 0.5)
    n = fbm(BH, BW, 644, base=4)
    ang = np.arctan2(yy - 1050, xx - BW / 2)
    rad = (240 + 1.0 * np.sqrt(np.clip(1 - ((yy - 1180) / 1000) ** 2, 0, 1)) * 380) + (n - 0.5) * 220 + (fbm(BH, BW, 645, base=12) - 0.5) * 60
    d = np.sqrt(((xx - BW / 2) / 1.0) ** 2 + ((yy - 1150) / 1.75) ** 2)
    rock = np.clip((d - rad) / 20, 0, 1)
    wall = _f(mix(p['dark'], (0, 0, 0), 0.3)) * (0.7 + 0.6 * fbm(BH, BW, 646, base=10))[..., None]
    rimlight = np.exp(-((d - rad) / 40) ** 2) * (d > rad)
    img[:] = img * (1 - rock[..., None]) + wall * rock[..., None]
    img += rimlight[..., None] * _f(p['acc']) * 0.35
    glow(img, BW / 2, 1100, 520, p['light'], 25)
    return painterly(img)

BUILD.update(bare_room=bare_room, fog_tree=fog_tree, canyon_bridge=canyon_bridge, string_lights=string_lights,
             fresh_snow=fresh_snow, open_door=open_door, train_window=train_window, platform=platform,
             glacier_water=glacier_water, last_light=last_light, spider_web=spider_web, cave_light=cave_light)

# ------------------------------------------------------------------ animated overlays (output coords)
_RL = np.random.default_rng(707).uniform(0, 1, (26, 4))
def passing_lights(c, t, y0=560, y1=1180, a=1.0, speed=900, zoom=1.0):
    """Lights sliding past a train window (drawn only inside the window band)."""
    for x0, yy, ln, k in _RL:
        y = (y0 + (y1 - y0) * (0.08 + 0.84 * yy) - BH / 2) * zoom + H / 2
        x = (x0 * (W + 900) - t * speed * (0.5 + k)) % (W + 900) - 450
        L = 80 + 380 * ln
        g = cairo.LinearGradient(x, y, x + L, y)
        warm = k > 0.45
        col = (1.0, 0.82, 0.58) if warm else (0.8, 0.75, 1.0)
        g.add_color_stop_rgba(0, *col, 0); g.add_color_stop_rgba(0.5, *col, 0.35 * a * (0.4 + k)); g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g); c.rectangle(x, y - 3 - 4 * k, L, 6 + 8 * k); c.fill()

def twinkle(c, t, a=1.0):
    """Very soft breathing glow over the string-light scene."""
    for i, (x0, y0, k, ph) in enumerate(_RL[:14]):
        al = a * 0.10 * (0.5 + 0.5 * math.sin(t * (0.6 + k) + ph * 9))
        x, y = x0 * W, 300 + y0 * 900
        g = cairo.RadialGradient(x, y, 0, x, y, 120); g.add_color_stop_rgba(0, 1, 0.85, 0.6, al); g.add_color_stop_rgba(1, 1, 0.85, 0.6, 0)
        c.set_source(g); c.arc(x, y, 120, 0, TAU); c.fill()
