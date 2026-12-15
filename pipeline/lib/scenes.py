"""Procedural painterly cinematic backgrounds (no downloaded images)."""
import math, numpy as np, cv2, cairocffi as cairo
W, H = 1080, 1920
BW, BH = 1188, 2112           # headroom for slow camera moves
TAU = 2 * math.pi

def fbm(h, w, seed, octaves=5, base=4, persist=0.55, aspect=(1, 1)):
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        gh = max(2, int(base * aspect[0] * 2 ** o)); gw = max(2, int(base * aspect[1] * 2 ** o))
        out += cv2.resize(rng.random((gh, gw)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * amp
        tot += amp; amp *= persist
    out /= tot; out -= out.min(); out /= max(1e-6, out.max()); return out

def vgrad(stops, h=BH, w=BW):
    """stops: [(pos0..1, (r,g,b)), ...] -> float32 HxWx3 BGR"""
    y = np.linspace(0, 1, h)
    cols = np.zeros((h, 3), np.float32)
    for c in range(3):
        cols[:, c] = np.interp(y, [s[0] for s in stops], [s[1][2 - c] for s in stops])
    return np.repeat(cols[:, None, :], w, axis=1)

def ridge(seed, base_y, amp, rough=6, w=BW):
    n = fbm(1, w, seed, octaves=6, base=rough, aspect=(1, 1))[0]
    n2 = fbm(1, w, seed + 7, octaves=3, base=2)[0]
    return base_y - amp * (0.65 * n + 0.35 * n2)

def fill_below(img, ys, col, soft=2.0, alpha=1.0):
    yy = np.arange(img.shape[0], dtype=np.float32)[:, None]
    m = np.clip((yy - ys[None, :]) / soft + 0.5, 0, 1)[..., None] * alpha
    img[:] = img * (1 - m) + np.array(col[::-1], np.float32)[None, None, :] * m

def glow(img, cx, cy, r, col, strength):
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    g = np.exp(-d * d)[..., None] * strength
    img += g * (np.array(col[::-1], np.float32) / 255)[None, None, :]

def painterly(img):
    u8 = np.clip(img, 0, 255).astype(np.uint8)
    s = cv2.stylization(u8, sigma_s=45, sigma_r=0.35)
    return cv2.addWeighted(u8, 0.35, s, 0.65, 0)

def pines(img, seed, base, count, hmin, hmax, col, snow=None):
    rng = np.random.default_rng(seed)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, BW, BH); c = cairo.Context(s)
    xs = np.sort(rng.uniform(-60, BW + 60, count))
    for x in xs:
        h = rng.uniform(hmin, hmax); y0 = base[int(np.clip(x, 0, BW - 1))] + rng.uniform(-6, 18)
        wdt = h * rng.uniform(0.28, 0.36); tiers = 7
        for k in range(tiers):
            ty = y0 - h * (k / tiers); tw = wdt * (1 - k / tiers) * 1.05
            c.move_to(x - tw, ty); c.line_to(x, ty - h / tiers * 1.9); c.line_to(x + tw, ty); c.close_path()
            c.set_source_rgba(col[0] / 255, col[1] / 255, col[2] / 255, 1); c.fill()
            if snow:
                c.move_to(x - tw * 0.8, ty - 2); c.line_to(x, ty - h / tiers * 1.6); c.line_to(x - tw * 0.2, ty - 4); c.close_path()
                c.set_source_rgba(snow[0] / 255, snow[1] / 255, snow[2] / 255, 0.55); c.fill()
        c.rectangle(x - 4, y0 - 2, 8, 30); c.set_source_rgba(col[0] / 255, col[1] / 255, col[2] / 255, 1); c.fill()
    s.flush()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(BH, BW, 4).astype(np.float32)
    al = a[..., 3:4] / 255
    img[:] = img * (1 - al) + a[..., :3] * 1.0  # premultiplied

def treeline(seed, base, amp, spike):
    rng = np.random.default_rng(seed)
    low = ridge(seed, base, amp, 3)
    sp = rng.random(BW // 7 + 2) ** 2.2
    sp = cv2.resize(sp[None, :].astype(np.float32), (BW, 1), interpolation=cv2.INTER_LINEAR)[0]
    fine = cv2.resize(rng.random(BW // 3 + 2)[None, :].astype(np.float32), (BW, 1), interpolation=cv2.INTER_LINEAR)[0]
    return low - sp * spike - fine * spike * 0.25

def build(name):
    if name == 'snow':
        img = vgrad([(0, (8, 14, 30)), (0.45, (26, 40, 64)), (0.62, (52, 70, 98)), (1, (20, 28, 44))])
        glow(img, 820, 560, 300, (120, 150, 200), 45); glow(img, 820, 560, 46, (225, 232, 250), 240)
        cl = fbm(BH, BW, 3, base=3, aspect=(1, 2)); img += (cl ** 2.5)[..., None] * np.array([60, 45, 35], np.float32) * (np.linspace(1, 0, BH)[:, None, None])
        fill_below(img, ridge(11, 1180, 260, 5), (64, 82, 112))
        fill_below(img, ridge(12, 1300, 200, 7), (44, 60, 86))
        fill_below(img, treeline(13, 1360, 60, 70), (22, 32, 50), soft=3)
        img += np.exp(-((np.arange(BH) - 1330) / 60.0) ** 2)[:, None, None] * np.array([40, 34, 30], np.float32)
        fill_below(img, ridge(14, 1560, 50, 3), (120, 138, 168))
        fill_below(img, treeline(15, 1640, 40, 150), (10, 15, 26), soft=3)
        fill_below(img, ridge(16, 1860, 40, 3), (150, 166, 196))
        tex = fbm(BH, BW, 17, base=40); img += (tex[..., None] - 0.5) * 14
        return painterly(img)
    if name == 'candle':
        img = vgrad([(0, (6, 4, 4)), (0.6, (14, 9, 6)), (1, (6, 4, 3))])
        rng = np.random.default_rng(4)
        for _ in range(26):
            glow(img, rng.uniform(0, BW), rng.uniform(300, 1500), rng.uniform(25, 70), (255, 170, 90), rng.uniform(8, 30))
        glow(img, BW / 2, 1080, 600, (255, 140, 60), 45)
        # table surface
        yy = np.arange(BH, dtype=np.float32)[:, None, None]
        img += np.clip((yy - 1650) / 40, 0, 1) * np.array([10, 22, 40], np.float32)
        return painterly(img)
    if name == 'ice':
        img = vgrad([(0, (6, 28, 40)), (1, (3, 14, 22))])
        caust = fbm(BH, BW, 8, base=10); img += (caust ** 3)[..., None] * np.array([70, 60, 20], np.float32)
        v = fbm(BH, BW, 10, base=6); veins = np.exp(-((v - 0.5) / 0.012) ** 2)
        v2 = fbm(BH, BW, 12, base=12); veins2 = np.exp(-((v2 - 0.5) / 0.01) ** 2)
        img += (veins * 0.9 + veins2 * 0.5)[..., None] * np.array([120, 110, 90], np.float32)
        img += (np.linspace(0, 1, BH) ** 2)[:, None, None] * np.array([10, 8, 0], np.float32)
        return painterly(img)
    if name == 'sea':
        img = vgrad([(0, (28, 22, 52)), (0.3, (88, 52, 86)), (0.5, (214, 120, 84)), (0.545, (250, 182, 110)), (0.55, (40, 34, 56)), (1, (8, 10, 22))])
        glow(img, BW * 0.5, 1160, 330, (255, 140, 70), 90); glow(img, BW * 0.5, 1165, 42, (255, 236, 190), 255)
        cl = fbm(BH, BW, 21, base=3, aspect=(4, 1)); band = np.exp(-((np.arange(BH) - 750) / 420.0) ** 2)[:, None, None]
        img += (cl ** 3)[..., None] * np.array([90, 120, 170], np.float32) * band
        sea = fbm(BH, BW, 22, base=8, aspect=(6, 1)); m = (np.arange(BH) > 1162)[:, None, None]
        img += ((sea[..., None] - 0.5) * 30) * m
        yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
        refl = np.exp(-((xx - BW / 2) / (60 + (yy - 1162) * 0.35)) ** 2) * np.clip((yy - 1162) / 30, 0, 1) * np.exp(-(yy - 1162) / 700)
        img += (refl * (0.6 + 0.4 * sea))[..., None] * np.array([90, 150, 255], np.float32)
        return painterly(img)
    if name == 'stars':
        img = vgrad([(0, (4, 5, 14)), (0.7, (12, 14, 34)), (1, (20, 18, 36))])
        yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
        band = np.exp(-(((yy - 900) - (xx - BW / 2) * 0.9) / 260) ** 2)
        mw = fbm(BH, BW, 31, base=6); img += (band * mw ** 1.6)[..., None] * np.array([150, 110, 120], np.float32)
        dark = fbm(BH, BW, 32, base=14); img -= (band * np.clip(dark - 0.55, 0, 1) * 2)[..., None] * 60
        rng = np.random.default_rng(33)
        for _ in range(2600):
            x, y = int(rng.uniform(0, BW)), int(rng.uniform(0, BH * 0.8)); b = rng.uniform(80, 255) * (0.6 + 0.8 * band[y, x])
            img[y, x] += b;
        fill_below(img, ridge(34, 1720, 140, 4), (6, 7, 14))
        img = cv2.GaussianBlur(img, (0, 0), 0.7)
        return np.clip(img, 0, 255).astype(np.uint8)
    if name == 'sunrise':
        img = vgrad([(0, (70, 92, 130)), (0.3, (170, 150, 150)), (0.48, (224, 170, 130)), (0.55, (236, 176, 128)), (1, (120, 92, 96))])
        glow(img, BW * 0.42, 1100, 380, (255, 200, 140), 80); glow(img, BW * 0.42, 1100, 50, (255, 250, 230), 220)
        cl = fbm(BH, BW, 41, base=3, aspect=(4, 1)); img += (cl ** 3)[..., None] * np.array([40, 60, 80], np.float32) * np.linspace(1, 0, BH)[:, None, None]
        for i, (by, amp, col) in enumerate([(1150, 160, (214, 176, 160)), (1260, 170, (176, 140, 136)), (1400, 160, (130, 100, 104)),
                                            (1560, 150, (90, 70, 78)), (1760, 140, (54, 42, 52))]):
            fill_below(img, ridge(42 + i, by, amp, 4 + i), col)
            mist = np.exp(-((np.arange(BH) - by - 40) / 70.0) ** 2)[:, None, None]
            img += mist * np.array([40, 50, 60], np.float32) * (0.9 - i * 0.12)
        return painterly(img)
    raise KeyError(name)

_cache = {}
def bg(name):
    if name not in _cache:
        b = build(name); o = np.empty((BH, BW, 4), np.uint8); o[..., :3] = b; o[..., 3] = 255; _cache[name] = o
    return _cache[name]

def camera(name, p, zoom=(1.0, 1.07), pan=(0, 0)):
    src = bg(name); z = zoom[0] + (zoom[1] - zoom[0]) * p
    s = z * W / BW * (BW / W)  # scale relative to output
    M = np.array([[z, 0, -(BW * z - W) / 2 + pan[0] * p], [0, z, -(BH * z - H) / 2 + pan[1] * p]], np.float32)
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

# ---------------- animated overlays (cairo, output coords)
RNG = np.random.default_rng(77)
SNOW = RNG.uniform(0, 1, (260, 4))
def snow(c, t, a=1.0):
    for i, (x0, y0, d, ph) in enumerate(SNOW):
        depth = 0.4 + d; r = 1.2 + 3.2 * d
        y = (y0 * (H + 100) + t * (40 + 110 * depth)) % (H + 100) - 50
        x = (x0 * (W + 100) + 30 * math.sin(t * 0.6 + ph * 6) + t * 18 * depth) % (W + 100) - 50
        c.set_source_rgba(0.92, 0.95, 1, a * (0.35 + 0.5 * d)); c.arc(x, y, r, 0, TAU); c.fill()

def candle_anim(c, t, warm=0.0):
    fl = 0.85 + 0.1 * math.sin(t * 13) + 0.06 * math.sin(t * 29 + 1)
    cx, top = W / 2, 1110
    g = cairo.RadialGradient(cx, top - 70, 10, cx, top - 70, 700 + 300 * warm)
    g.add_color_stop_rgba(0, 1, 0.72, 0.38, (0.18 + 0.22 * warm) * fl); g.add_color_stop_rgba(1, 1, 0.5, 0.2, 0)
    c.set_source(g); c.paint()
    # candle body
    lg = cairo.LinearGradient(cx - 90, 0, cx + 90, 0)
    lg.add_color_stop_rgba(0, 0.55, 0.42, 0.30, 1); lg.add_color_stop_rgba(0.45, 0.98, 0.9, 0.78, 1); lg.add_color_stop_rgba(1, 0.42, 0.30, 0.22, 1)
    c.set_source(lg); c.rectangle(cx - 90, top, 180, 640); c.fill()
    c.save(); c.translate(cx, top); c.scale(90, 18); c.arc(0, 0, 1, 0, TAU); c.restore()
    c.set_source_rgba(1, 0.92, 0.78, 1); c.fill()
    c.set_source_rgba(0.1, 0.08, 0.06, 1); c.set_line_width(4); c.move_to(cx, top); c.line_to(cx + 2, top - 26); c.stroke()
    sway = 6 * math.sin(t * 2.3) + 3 * math.sin(t * 7.1)
    h = 120 * fl
    c.move_to(cx, top - 20); c.curve_to(cx - 34, top - 40, cx - 22 + sway, top - h * 0.7, cx + sway, top - h)
    c.curve_to(cx + 22 + sway, top - h * 0.7, cx + 34, top - 40, cx, top - 20); c.close_path()
    fg = cairo.RadialGradient(cx, top - 45, 4, cx + sway * 0.5, top - 60, h * 0.8)
    fg.add_color_stop_rgba(0, 1, 1, 0.92, 1); fg.add_color_stop_rgba(0.35, 1, 0.82, 0.4, 0.95); fg.add_color_stop_rgba(1, 1, 0.45, 0.1, 0.0)
    c.set_source(fg); c.fill()

RIP = RNG.uniform(0, 1, (6, 3))
def ripples(c, t):
    for (x0, y0, ph) in RIP:
        for k in range(3):
            u = ((t * 0.35 + ph + k / 3) % 1)
            c.set_source_rgba(0.8, 0.95, 1, 0.35 * (1 - u)); c.set_line_width(3)
            c.save(); c.translate(x0 * W, 300 + y0 * 1300); c.scale(1, 0.55); c.arc(0, 0, 40 + u * 260, 0, TAU); c.restore(); c.stroke()

def sea_anim(c, t):
    rng = np.random.default_rng(int(t * 8))
    for _ in range(40):
        y = 1062 + rng.uniform(0, 760) ** 1.0; spread = 40 + (y - 1062) * 0.3
        x = W / 2 + rng.normal(0, spread * 0.6); w = rng.uniform(10, 40)
        c.set_source_rgba(1, 0.85, 0.6, rng.uniform(0.15, 0.5)); c.rectangle(x - w / 2, y, w, 2); c.fill()

TW = RNG.uniform(0, 1, (120, 3))
def stars_anim(c, t, t_shoot=None):
    for (x, y, ph) in TW:
        a = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(t * 2 + ph * 20))
        g = cairo.RadialGradient(x * W, y * 1400, 0, x * W, y * 1400, 6)
        g.add_color_stop_rgba(0, 1, 1, 1, a); g.add_color_stop_rgba(1, 1, 1, 1, 0); c.set_source(g); c.arc(x * W, y * 1400, 6, 0, TAU); c.fill()
    if t_shoot is not None and 0 < t - t_shoot < 0.8:
        u = (t - t_shoot) / 0.8; x = 900 - u * 600; y = 250 + u * 300
        g = cairo.LinearGradient(x, y, x + 160, y - 80); g.add_color_stop_rgba(0, 1, 1, 1, 0.9 * (1 - u)); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(g); c.set_line_width(3); c.move_to(x, y); c.line_to(x + 160, y - 80); c.stroke()

FOGN = None
def fog(frame, t, col=(200, 210, 230), strength=0.25, y0=1100, y1=1920):
    global FOGN
    if FOGN is None: FOGN = fbm(480, 540 * 2, 91, base=3, aspect=(1, 2))
    off = int((t * 12) % 540)
    f = cv2.resize(FOGN[:, off:off + 540], (W, H), interpolation=cv2.INTER_LINEAR)
    m = np.zeros((H, 1), np.float32); m[y0:y1] = np.sin(np.linspace(0, math.pi, y1 - y0))[:, None]
    a = (f * m * strength)[..., None]
    frame[..., :3] = (frame[..., :3] * (1 - a) + np.array(col[::-1], np.float32) * a).astype(np.uint8)
