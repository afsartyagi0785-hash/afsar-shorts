"""More procedural painterly scenes (no downloaded images). Same canvas as scenes.py (BW x BH, BGR).
Each build_* takes a palette dict so the same scene can be painted cold, warm, violet, teal, rose or silver.
Animated overlays (cairo, output coords) are below the builders."""
import math, numpy as np, cv2, cairocffi as cairo
from scenes import fbm, vgrad, ridge, fill_below, glow, painterly, treeline, BW, BH, W, H, TAU

# palettes: sky top, sky mid, horizon, ground/dark, light (glow), accent
PAL = {
    'blue':   dict(top=(6, 12, 30), mid=(24, 40, 74), hor=(70, 96, 140), dark=(8, 12, 24), light=(190, 215, 255), acc=(120, 170, 230)),
    'amber':  dict(top=(18, 10, 8), mid=(70, 38, 22), hor=(220, 140, 70), dark=(14, 8, 6), light=(255, 210, 150), acc=(255, 170, 90)),
    'violet': dict(top=(10, 6, 24), mid=(40, 22, 70), hor=(120, 70, 150), dark=(8, 6, 18), light=(225, 200, 255), acc=(170, 120, 230)),
    'teal':   dict(top=(4, 18, 20), mid=(14, 52, 56), hor=(70, 150, 140), dark=(4, 12, 14), light=(200, 245, 230), acc=(90, 200, 180)),
    'rose':   dict(top=(24, 12, 30), mid=(90, 44, 70), hor=(230, 140, 130), dark=(20, 10, 18), light=(255, 220, 205), acc=(240, 150, 150)),
    'silver': dict(top=(12, 13, 16), mid=(48, 52, 58), hor=(150, 156, 164), dark=(10, 10, 12), light=(235, 238, 242), acc=(190, 196, 205)),
    'green':  dict(top=(6, 14, 10), mid=(22, 50, 36), hor=(120, 160, 110), dark=(4, 10, 6), light=(235, 240, 200), acc=(160, 200, 120)),
}

def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def soft_bokeh(img, p, seed, n, rmin, rmax, y0, y1, blur, inten, warm=0.3):
    rng = np.random.default_rng(seed); lay = np.zeros_like(img)
    for _ in range(n):
        x, y = rng.uniform(-50, BW + 50), rng.uniform(BH * y0, BH * y1); r = rng.uniform(rmin, rmax)
        col = (255, 196, 130) if rng.random() < warm else p['acc'] if rng.random() < 0.7 else p['light']
        k = rng.uniform(0.25, 1.0) * inten
        cv2.circle(lay, (int(x), int(y)), int(r), [c * k for c in col[::-1]], -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), blur)
    img += lay * (0.75 + 0.5 * fbm(BH, BW, seed + 1, base=4)[..., None])

def rain_window(p):
    """Night window: soft out-of-focus city lights behind glass, droplets on the glass."""
    img = vgrad([(0, p['top']), (0.55, p['mid']), (1, p['dark'])])
    soft_bokeh(img, p, 101, 38, 30, 95, 0.35, 0.95, 22, 0.55)
    soft_bokeh(img, p, 103, 60, 8, 22, 0.45, 0.9, 6, 0.35)
    rng = np.random.default_rng(104)
    drops = np.zeros(img.shape[:2], np.float32)
    for _ in range(700):
        x, y = int(rng.uniform(0, BW)), int(rng.uniform(0, BH)); r = int(rng.uniform(2, 8) ** 1.15)
        cv2.circle(drops, (x, y), r, 1.0, -1, cv2.LINE_AA)
    rim = cv2.GaussianBlur(drops, (0, 0), 1.2) - cv2.GaussianBlur(drops, (0, 0), 3.5)
    img += np.clip(rim, 0, 1)[..., None] * np.array(p['light'][::-1], np.float32) * 0.35
    img += (fbm(BH, BW, 102, base=30)[..., None] - 0.5) * 10
    return painterly(img)

def moon_lake(p):
    img = vgrad([(0, p['top']), (0.42, p['mid']), (0.5, p['hor']), (0.505, p['mid']), (1, p['dark'])])
    mx, my = BW * 0.62, 640
    glow(img, mx, my, 420, p['acc'], 40); glow(img, mx, my, 70, p['light'], 255)
    cl = fbm(BH, BW, 111, base=3, aspect=(4, 1)); band = np.exp(-((np.arange(BH) - 760) / 300.0) ** 2)[:, None, None]
    img += (cl ** 3)[..., None] * np.array(p['light'][::-1], np.float32) * 0.35 * band
    rng = np.random.default_rng(112)
    for _ in range(700):
        x, y = int(rng.uniform(0, BW)), int(rng.uniform(0, 900)); img[y, x] += rng.uniform(60, 200)
    fill_below(img, ridge(113, 1030, 170, 4), mix(p['mid'], p['dark'], 0.55))
    fill_below(img, treeline(114, 1056, 40, 60), mix(p['dark'], (0, 0, 0), 0.3), soft=3)
    water = (np.arange(BH) > 1060)[:, None, None]
    img[:] = img * ~water + water * np.array(mix(p['dark'], p['mid'], 0.35)[::-1], np.float32)
    ripple = fbm(BH, BW, 115, base=10, aspect=(8, 1))
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    refl = np.exp(-((xx - mx) / (40 + (yy - 1060) * 0.12)) ** 2) * np.clip((yy - 1060) / 20, 0, 1) * np.exp(-(yy - 1060) / 900)
    img += (refl * (0.3 + 0.9 * ripple ** 2))[..., None] * np.array(p['light'][::-1], np.float32) * 0.9
    img += water * (ripple[..., None] - 0.5) * 18
    img += np.exp(-((np.arange(BH) - 1062) / 40.0) ** 2)[:, None, None] * np.array(p['acc'][::-1], np.float32) * 0.25
    return painterly(img)

def cloud_sea(p):
    """Above the clouds at dawn."""
    img = vgrad([(0, p['top']), (0.28, p['mid']), (0.44, p['hor']), (0.49, p['light']), (1, p['mid'])])
    sx, sy = BW * 0.5, 960
    glow(img, sx, sy, 560, p['acc'], 70); glow(img, sx, sy, 58, (255, 250, 235), 240)
    hi = fbm(BH, BW, 119, base=3, aspect=(5, 1)); img += (hi ** 3)[..., None] * np.array(p['light'][::-1], np.float32) * 0.4 * (np.arange(BH) < 900)[:, None, None]
    yy = np.arange(BH, dtype=np.float32)[:, None]
    for i, (y0, br) in enumerate([(1010, 0.55), (1170, 0.68), (1380, 0.8), (1640, 0.92)]):
        n = fbm(BH, BW, 120 + i, base=4 + i, aspect=(5, 1))
        edge = y0 - (90 + 40 * i) * fbm(1, BW, 130 + i, octaves=6, base=3 + i)[0][None, :]
        m = np.clip((yy - edge) / 30, 0, 1)
        shade = np.array(mix(p['mid'], p['light'], br)[::-1], np.float32)
        lit = np.exp(-np.clip(yy - edge, 0, None) / 120)[..., None]
        colv = shade * (0.82 + 0.3 * (n[..., None] - 0.5)) + lit * np.array(p['light'][::-1], np.float32) * 0.3
        img[:] = img * (1 - m[..., None]) + colv * m[..., None]
    return painterly(img)

def forest_dawn(p):
    """Tall trunks fading into fog, light from above."""
    img = vgrad([(0, mix(p['hor'], p['light'], 0.4)), (0.55, p['hor']), (1, p['mid'])])
    glow(img, BW * 0.55, 150, 650, p['light'], 70)
    rng = np.random.default_rng(140); yy = np.arange(BH, dtype=np.float32)
    for layer, (n, shade, wmin, wmax) in enumerate([(22, 0.3, 10, 24), (14, 0.55, 22, 44), (9, 0.8, 40, 80), (5, 0.97, 80, 150)]):
        col = np.array(mix(p['hor'], p['dark'], shade)[::-1], np.float32)
        lay = np.zeros(img.shape[:2], np.float32)
        for _ in range(n):
            x = rng.uniform(-60, BW + 60); w = rng.uniform(wmin, wmax)
            pts = np.array([[x - w * 0.42, -10], [x + w * 0.42, -10], [x + w * 0.55, BH + 10], [x - w * 0.55, BH + 10]], np.int32)
            cv2.fillPoly(lay, [pts], 1.0, cv2.LINE_AA)
        bark = fbm(BH, BW, 145 + layer, base=40, aspect=(0.2, 1))
        lay = cv2.GaussianBlur(lay, (0, 0), 1.5 - layer * 0.3 if layer < 3 else 0.8)[..., None]
        img[:] = img * (1 - lay) + (col * (0.85 + 0.3 * bark[..., None])) * lay
        if layer < 3:
            fog = fbm(BH, BW, 141 + layer, base=3, aspect=(2, 1))
            img += fog[..., None] * np.array(p['hor'][::-1], np.float32) * 0.22
    yy2, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    for cx, ang, wd in [(BW * 0.45, 0.22, 70), (BW * 0.62, 0.28, 45), (BW * 0.3, 0.18, 35)]:
        d = (xx - cx - yy2 * ang)
        img += (np.exp(-(d / wd) ** 2) * np.exp(-yy2 / 1600))[..., None] * np.array(p['light'][::-1], np.float32) * 0.22
    fill_below(img, ridge(150, 1880, 50, 6), p['dark'])
    return painterly(img)

def night_road(p):
    img = vgrad([(0, p['top']), (0.45, p['mid']), (0.52, p['hor']), (0.53, p['dark']), (1, p['dark'])])
    hy = 1110; vx = BW / 2
    fill_below(img, treeline(160, hy + 5, 30, 80), mix(p['dark'], (0, 0, 0), 0.2), soft=2)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    road = (yy > hy) & (np.abs(xx - vx) < (yy - hy) * 0.85)
    img[road] = img[road] * 0.4 + np.array(mix(p['dark'], p['mid'], 0.4)[::-1], np.float32) * 0.6
    line = (yy > hy) & (np.abs(xx - vx) < 1 + (yy - hy) * 0.012) & ((np.log(np.maximum(yy - hy, 1)) * 6) % 2 < 1)
    img[line] = np.array((230, 220, 190)[::-1], np.float32)
    for i in range(7):
        d = 0.9 ** (i * 2.2); y = hy + (BH - hy) * (1 - d) * 0.9 + 4
        for sgn in (-1, 1):
            x = vx + sgn * (y - hy) * 1.1 + sgn * 20
            top = y - (y - hy) * 1.6 - 30
            cv2.line(img, (int(x), int(y)), (int(x), int(top)), (10, 10, 12), max(1, int(8 * (1 - d))), cv2.LINE_AA)
            glow(img, x - sgn * 30 * (1 - d), top, 30 + 140 * (1 - d), (255, 196, 120), 120)
    glow(img, vx, hy - 10, 260, p['acc'], 30)
    img += (fbm(BH, BW, 161, base=30)[..., None] - 0.5) * 10
    return painterly(img)

def lighthouse(p):
    img = vgrad([(0, p['top']), (0.4, p['mid']), (0.56, p['hor']), (0.565, p['mid']), (1, p['dark'])])
    cl = fbm(BH, BW, 170, base=3, aspect=(3, 1)); img += (cl ** 2.5)[..., None] * np.array(p['light'][::-1], np.float32) * 0.3 * np.linspace(1, 0.2, BH)[:, None, None]
    sea = fbm(BH, BW, 171, base=8, aspect=(7, 1)); m = (np.arange(BH) > 1190)[:, None, None]
    img += ((sea[..., None] - 0.5) * 40) * m
    # cliff + tower
    fill_below(img, ridge(172, 1300, 120, 3) * np.r_[np.ones(BW // 2), np.linspace(1, 1.25, BW - BW // 2)], mix(p['dark'], (0, 0, 0), 0.2))
    tx, ty = int(BW * 0.3), 1180
    pts = np.array([[tx - 46, ty], [tx + 46, ty], [tx + 28, ty - 520], [tx - 28, ty - 520]], np.int32)
    cv2.fillPoly(img, [pts], (24, 22, 26), cv2.LINE_AA)
    cv2.rectangle(img, (tx - 40, ty - 600), (tx + 40, ty - 520), (30, 28, 30), -1)
    glow(img, tx, ty - 560, 90, (255, 230, 170), 255); glow(img, tx, ty - 560, 400, p['acc'], 40)
    return painterly(img)

def dunes(p):
    img = vgrad([(0, p['top']), (0.35, p['mid']), (0.5, p['hor']), (1, p['dark'])])
    glow(img, BW * 0.7, 820, 300, p['light'], 90); glow(img, BW * 0.7, 820, 50, (255, 248, 230), 230)
    for i, by in enumerate([1000, 1150, 1330, 1550, 1800]):
        ys = ridge(180 + i, by, 160 - i * 10, 2 + i % 2)
        shade = mix(p['hor'], p['dark'], 0.2 + i * 0.17)
        fill_below(img, ys, shade, soft=2)
        yy = np.arange(BH, dtype=np.float32)[:, None]
        crest = np.exp(-((yy - ys[None, :] - 6) / 10) ** 2)
        img += crest[..., None] * np.array(p['light'][::-1], np.float32) * (0.45 - i * 0.06)
    img += (fbm(BH, BW, 190, base=50, aspect=(1, 4))[..., None] - 0.5) * 12
    return painterly(img)

def fireplace(p):
    """A stone fireplace in a dark room; flames are drawn by flames() on top (base at y~1560 output)."""
    img = vgrad([(0, (8, 6, 6)), (0.6, (18, 11, 8)), (1, (8, 5, 4))])
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    st = fbm(BH, BW, 200, base=16)
    stone = np.array((44, 38, 36)[::-1], np.float32) * (0.5 + 0.7 * st[..., None])
    x0, x1, y0, y1 = 170, 1018, 1040, 1830   # surround
    ox0, ox1, oy0, oy1 = 300, 888, 1240, 1780  # opening
    sur = (xx > x0) & (xx < x1) & (yy > y0) & (yy < y1)
    img[sur] = stone[sur]
    for yb in range(y0, y1, 64):
        img[yb:yb + 4, x0:x1] *= 0.45
    img[y0 - 40:y0, x0 - 60:x1 + 60] = np.array((50, 34, 24)[::-1], np.float32)  # mantel
    op = (xx > ox0) & (xx < ox1) & (yy > oy0) & (yy < oy1)
    img[op] = np.array((10, 6, 4)[::-1], np.float32)
    fire = np.exp(-(((xx - BW / 2) / 260) ** 2 + ((yy - 1700) / 220) ** 2))
    img += (fire * op)[..., None] * np.array((255, 150, 60)[::-1], np.float32) * 1.2
    img += np.exp(-(((xx - BW / 2) / 700) ** 2 + ((yy - 1600) / 600) ** 2))[..., None] * np.array((255, 130, 50)[::-1], np.float32) * 0.35
    rng = np.random.default_rng(201)
    for _ in range(4):
        x = BW / 2 + rng.uniform(-200, 200); y = 1745 + rng.uniform(-10, 15)
        cv2.ellipse(img, (int(x), int(y)), (int(rng.uniform(140, 210)), int(rng.uniform(22, 30))), rng.uniform(-12, 12), 0, 360, (14, 18, 26), -1, cv2.LINE_AA)
    img[1830:] = img[1830:] * 0.6
    return painterly(img)

def earth_night(p):
    """The night side of Earth from orbit: scattered city lights, a thin atmosphere line."""
    img = vgrad([(0, (2, 2, 6)), (1, (6, 6, 14))])
    rng = np.random.default_rng(300)
    for _ in range(1500):
        x, y = int(rng.uniform(0, BW)), int(rng.uniform(0, BH * 0.62)); img[y, x] += rng.uniform(40, 200)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    cx, cy, R = BW * 0.5, BH * 0.62 + 1700, 1700.0
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    planet = d < R
    land = fbm(BH, BW, 301, base=3) * 0.7 + fbm(BH, BW, 302, base=9) * 0.3
    img[planet] = np.array((10, 14, 26)[::-1], np.float32) + (land[planet][..., None] > 0.52) * np.array((6, 8, 8)[::-1], np.float32)
    dens = np.clip((land - 0.5) * 5, 0, 1) * planet
    pts = rng.random((BH, BW)) < dens * 0.035
    lights = np.zeros((BH, BW), np.float32); lights[pts] = rng.uniform(0.4, 1.0, pts.sum())
    lights = cv2.GaussianBlur(lights, (0, 0), 1.0) * 3 + cv2.GaussianBlur(lights, (0, 0), 6) * 6
    img += lights[..., None] * np.array((255, 196, 120)[::-1], np.float32)
    rim = np.exp(-((d - R) / 10) ** 2) + 0.5 * np.exp(-((d - R - 18) / 40) ** 2)
    img += rim[..., None] * np.array(p['acc'][::-1], np.float32) * 0.9
    return np.clip(cv2.GaussianBlur(img, (0, 0), 0.6), 0, 255).astype(np.uint8)

def city_bokeh(p):
    img = vgrad([(0, p['top']), (0.6, p['mid']), (1, p['dark'])]) * 0.8
    soft_bokeh(img, p, 210, 26, 60, 170, 0.1, 0.95, 30, 0.45, warm=0.25)
    soft_bokeh(img, p, 212, 40, 20, 50, 0.2, 0.9, 9, 0.3, warm=0.35)
    return painterly(img)

def waves(p):
    img = vgrad([(0, p['top']), (0.3, p['mid']), (0.42, p['hor']), (0.425, p['mid']), (1, p['dark'])])
    glow(img, BW * 0.35, 790, 320, p['acc'], 70); glow(img, BW * 0.35, 800, 46, p['light'], 230)
    yy = np.arange(BH, dtype=np.float32)[:, None]
    for i in range(14):
        y0 = 830 + (i ** 1.6) * 22
        n = fbm(1, BW, 220 + i, octaves=4, base=3 + i)[0]
        crest = y0 + (n - 0.5) * (8 + i * 4)
        band = np.exp(-((yy - crest[None, :]) / (2 + i * 0.9)) ** 2)
        img += band[..., None] * np.array(p['light'][::-1], np.float32) * (0.18 + 0.02 * i)
    img += ((fbm(BH, BW, 240, base=8, aspect=(6, 1))[..., None] - 0.5) * 30) * (yy > 820)[..., None]
    return painterly(img)

BUILD = dict(rain_window=rain_window, moon_lake=moon_lake, cloud_sea=cloud_sea, forest_dawn=forest_dawn, night_road=night_road,
             lighthouse=lighthouse, dunes=dunes, fireplace=fireplace, city_bokeh=city_bokeh, waves=waves)

# ---------------------------------------------------------------- animated overlays
R2 = np.random.default_rng(303)
DROPS = R2.uniform(0, 1, (70, 4))
def rain_anim(c, t, a=1.0):
    for x0, y0, sp, ln in DROPS:
        y = (y0 * (H + 300) + t * (120 + 380 * sp)) % (H + 300) - 150
        x = x0 * W + 6 * math.sin(t * 0.7 + x0 * 20)
        g = cairo.LinearGradient(x, y - 60 - 120 * ln, x, y)
        g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(1, 0.9, 0.93, 1, 0.35 * a)
        c.set_source(g); c.set_line_width(1.5 + 2 * sp); c.move_to(x, y - 60 - 120 * ln); c.line_to(x, y); c.stroke()
        c.set_source_rgba(0.95, 0.97, 1, 0.45 * a); c.arc(x, y, 2 + 2.5 * sp, 0, TAU); c.fill()

MOTES = R2.uniform(0, 1, (90, 4))
def motes(c, t, col=(1, 0.9, 0.7), a=1.0, up=True):
    """Dust / fireflies / embers drifting."""
    for x0, y0, d, ph in MOTES:
        vy = (-1 if up else 1) * (12 + 40 * d)
        y = (y0 * (H + 100) + t * vy) % (H + 100) - 50
        x = x0 * W + 40 * math.sin(t * (0.3 + d) + ph * 9)
        al = a * (0.25 + 0.6 * d) * (0.5 + 0.5 * math.sin(t * 1.7 + ph * 13))
        r = 2 + 5 * d
        g = cairo.RadialGradient(x, y, 0, x, y, r * 2.5)
        g.add_color_stop_rgba(0, col[0], col[1], col[2], al); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        c.set_source(g); c.arc(x, y, r * 2.5, 0, TAU); c.fill()

def glints(c, t, x=0.62 * W, y0=1000, a=1.0, col=(1, 1, 0.95)):
    rng = np.random.default_rng(int(t * 6))
    for _ in range(36):
        yy = y0 + rng.uniform(0, 860) ** 1.0; spread = 18 + (yy - y0) * 0.12
        xx = x + rng.normal(0, spread); w = rng.uniform(8, 36)
        c.set_source_rgba(col[0], col[1], col[2], rng.uniform(0.15, 0.55) * a); c.rectangle(xx - w / 2, yy, w, 2); c.fill()

def beam(c, t, x=0.3 * W, y=0.3 * H, a=1.0, period=8.0):
    ang = (t / period) * TAU
    s = math.cos(ang)
    if s <= -0.2: return
    L = 1400; wdt = 60 + 160 * abs(math.sin(ang))
    for sgn in ([1] if math.sin(ang) > 0 else [-1]):
        g = cairo.LinearGradient(x, y, x + sgn * L, y)
        g.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.45 * a * max(0, s + 0.2)); g.add_color_stop_rgba(1, 1, 0.95, 0.8, 0)
        c.set_source(g); c.move_to(x, y - 8); c.line_to(x + sgn * L, y - wdt); c.line_to(x + sgn * L, y + wdt); c.line_to(x, y + 8); c.close_path(); c.fill()

LEAVES = R2.uniform(0, 1, (34, 5))
def leaves(c, t, a=1.0, cols=((0.85, 0.42, 0.15), (0.72, 0.25, 0.1), (0.9, 0.65, 0.25))):
    for i, (x0, y0, d, ph, k) in enumerate(LEAVES):
        y = (y0 * (H + 200) + t * (50 + 90 * d)) % (H + 200) - 100
        x = (x0 * W + 80 * math.sin(t * 0.8 + ph * 7) + t * 15) % (W + 100) - 50
        s = 10 + 18 * d; rot = t * (1 + 2 * ph) + ph * 6
        col = cols[int(k * len(cols)) % len(cols)]
        c.save(); c.translate(x, y); c.rotate(rot); c.scale(1, 0.45 + 0.4 * abs(math.sin(t * 2 + ph * 5)))
        c.move_to(-s, 0); c.curve_to(-s * 0.3, -s * 0.7, s * 0.3, -s * 0.7, s, 0); c.curve_to(s * 0.3, s * 0.7, -s * 0.3, s * 0.7, -s, 0)
        c.set_source_rgba(col[0], col[1], col[2], a * (0.5 + 0.4 * d)); c.fill(); c.restore()

def flames(c, t, cx=W / 2, base=1590, a=1.0):
    for i in range(7):
        ph = i * 1.7; x = cx + (i - 3) * 60 + 10 * math.sin(t * 3 + ph)
        h = (150 + 90 * math.sin(i * 2.1)) * (0.85 + 0.15 * math.sin(t * 9 + ph) + 0.08 * math.sin(t * 23 + ph))
        sway = 14 * math.sin(t * 2.5 + ph)
        c.move_to(x - 40, base); c.curve_to(x - 50, base - h * 0.5, x + sway - 10, base - h * 0.8, x + sway, base - h)
        c.curve_to(x + sway + 10, base - h * 0.8, x + 50, base - h * 0.5, x + 40, base); c.close_path()
        g = cairo.LinearGradient(0, base, 0, base - h)
        g.add_color_stop_rgba(0, 1, 0.95, 0.7, 0.9 * a); g.add_color_stop_rgba(0.4, 1, 0.6, 0.15, 0.75 * a); g.add_color_stop_rgba(1, 0.9, 0.2, 0.05, 0)
        c.set_source(g); c.fill()

def rays(c, t, a=1.0, col=(1, 0.95, 0.85)):
    for i, (cx, ang, wd) in enumerate([(0.45, 0.22, 90), (0.62, 0.28, 60), (0.3, 0.18, 50)]):
        k = 0.5 + 0.5 * math.sin(t * 0.4 + i * 2)
        x = cx * W
        c.move_to(x - wd, 0); c.line_to(x + wd, 0); c.line_to(x + wd * 3 + H * ang, H); c.line_to(x - wd + H * ang, H); c.close_path()
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgba(0, col[0], col[1], col[2], 0.10 * a * k); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        c.set_source(g); c.fill()

def cafe_table(p):
    """Two cups on a small table by a window at dusk (the conversation that just ended)."""
    img = vgrad([(0, p['top']), (0.5, p['mid']), (0.62, p['hor']), (1, p['dark'])])
    soft_bokeh(img, p, 250, 30, 40, 120, 0.05, 0.6, 26, 0.5, warm=0.6)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    ty = 1320
    tab = yy > ty
    wood = fbm(BH, BW, 251, base=6, aspect=(0.25, 3))
    tcol = np.array(mix(p['dark'], p['hor'], 0.25)[::-1], np.float32)
    img[tab] = (tcol * (0.7 + 0.6 * wood[..., None]))[tab]
    img += (np.exp(-((yy - ty - 4) / 5) ** 2))[..., None] * np.array(p['light'][::-1], np.float32) * 0.35
    for cx, sc in [(BW * 0.3, 1.0), (BW * 0.72, 0.92)]:
        cy = ty + 150 * sc
        cv2.ellipse(img, (int(cx), int(cy + 60 * sc)), (int(190 * sc), int(40 * sc)), 0, 0, 360, (20, 22, 28), -1, cv2.LINE_AA)
        cv2.ellipse(img, (int(cx), int(cy + 52 * sc)), (int(180 * sc), int(34 * sc)), 0, 0, 360, mix(p['dark'], p['hor'], 0.5)[::-1], -1, cv2.LINE_AA)
        body = np.array([[cx - 110 * sc, cy - 170 * sc], [cx + 110 * sc, cy - 170 * sc], [cx + 90 * sc, cy + 40 * sc], [cx - 90 * sc, cy + 40 * sc]], np.int32)
        cv2.fillPoly(img, [body], mix(p['dark'], p['hor'], 0.62)[::-1], cv2.LINE_AA)
        cv2.ellipse(img, (int(cx + 125 * sc), int(cy - 70 * sc)), (int(40 * sc), int(55 * sc)), 0, -90, 90, mix(p['dark'], p['hor'], 0.5)[::-1], int(16 * sc), cv2.LINE_AA)
        cv2.ellipse(img, (int(cx), int(cy - 170 * sc)), (int(110 * sc), int(24 * sc)), 0, 0, 360, (30, 40, 60), -1, cv2.LINE_AA)
        shade = np.clip((xx - (cx - 110 * sc)) / (220 * sc), 0, 1)
        m = (np.abs(xx - cx) < 112 * sc) & (yy > cy - 160 * sc) & (yy < cy + 40 * sc)
        img[m] *= (0.55 + 0.45 * (1 - shade[m]))[..., None]
        rim = m & (np.abs(xx - (cx - 104 * sc)) < 6 * sc)
        img[rim] = img[rim] * 0.3 + np.array(p['light'][::-1], np.float32) * 0.7
    img[ty - 200:] = cv2.GaussianBlur(img[ty - 200:], (0, 0), 1.6)
    return painterly(img)

def stage(p):
    """An empty stage under a single spotlight."""
    img = vgrad([(0, (6, 5, 6)), (1, (14, 11, 12))])
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    fy = 1380
    floor = yy > fy
    planks = (np.abs(((xx - BW / 2) / np.maximum(yy - fy + 60, 1)) * 9) % 1 < 0.05) & floor
    img[floor] = np.array(mix(p['dark'], p['mid'], 0.5)[::-1], np.float32) * 0.9
    img[planks] *= 0.6
    curt = (0.5 + 0.5 * np.sin(xx / 38 + 0.4 * np.sin(yy / 300))) ** 1.5
    side = (np.clip((260 - xx) / 120, 0, 1) + np.clip((xx - (BW - 260)) / 120, 0, 1))
    ccol = np.array(mix(p['dark'], p['acc'], 0.35)[::-1], np.float32)
    img[:] = img * (1 - side[..., None]) + (ccol * (0.35 + 0.8 * curt[..., None])) * side[..., None]
    top = np.clip(1 - np.clip(yy - 160, 0, None) / 60, 0, 1) * (yy < 220)
    img[:] = img * (1 - top[..., None]) + ccol * 0.8 * top[..., None]
    cx = BW / 2
    w = 70 + (yy - 0) * 0.17
    cone = np.exp(-((xx - cx) / w) ** 4) * (yy < fy + 140)
    img += (cone * np.clip(yy / 1400, 0.15, 1))[..., None] * np.array(p['light'][::-1], np.float32) * 0.35
    pool = np.exp(-(((xx - cx) / 330) ** 2 + ((yy - fy - 110) / 80) ** 2))
    img += pool[..., None] * np.array(p['light'][::-1], np.float32) * 0.9
    img += (fbm(BH, BW, 261, base=30)[..., None] - 0.5) * 8
    return painterly(img)

BUILD.update(cafe_table=cafe_table, stage=stage)

def steam(c, t, x, y, a=1.0, h=360):
    for j in range(3):
        ph = j * 2.1
        c.move_to(x + (j - 1) * 26, y)
        pts = []
        for i in range(1, 13):
            u = i / 12
            pts.append((x + (j - 1) * 26 + 22 * math.sin(u * 6 + t * 1.3 + ph) * u, y - h * u))
        for (px, py) in pts: c.line_to(px, py)
        g = cairo.LinearGradient(0, y, 0, y - h); g.add_color_stop_rgba(0, 1, 1, 1, 0.0); g.add_color_stop_rgba(0.25, 1, 1, 1, 0.22 * a); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(g); c.set_line_width(10); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()

DUST = R2.uniform(0, 1, (120, 4))
def dust_beam(c, t, cx=W / 2, a=1.0):
    for x0, y0, d, ph in DUST:
        y = (y0 * 1300 + t * (6 + 14 * d)) % 1300 + 60
        wd = (70 + y * 0.17) * 0.9
        x = cx + (x0 - 0.5) * 2 * wd + 10 * math.sin(t * 0.5 + ph * 8)
        al = a * (0.2 + 0.6 * d) * (0.6 + 0.4 * math.sin(t * 2 + ph * 11))
        c.set_source_rgba(1, 0.97, 0.9, al); c.arc(x, y, 1 + 2.2 * d, 0, TAU); c.fill()

def winter_window(p):
    """A single lit window in a dark house on a snowy night."""
    img = vgrad([(0, p['top']), (0.6, p['mid']), (1, p['dark'])])
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    wall = fbm(BH, BW, 270, base=20, aspect=(0.5, 1))
    wcol = np.array(mix(p['dark'], p['mid'], 0.5)[::-1], np.float32)
    img[:] = wcol * (0.75 + 0.5 * wall[..., None])
    for y in range(0, BH, 70):  # siding boards
        img[y:y + 3] *= 0.7
    x0, x1, y0, y1 = 300, 890, 620, 1420
    warm = np.array((255, 200, 130)[::-1], np.float32)
    inner = vgrad([(0, (255, 214, 150)), (1, (190, 110, 60))], y1 - y0, x1 - x0)
    lamp = np.exp(-(((xx[y0:y1, x0:x1] - 700) / 260) ** 2 + ((yy[y0:y1, x0:x1] - 1050) / 300) ** 2))
    img[y0:y1, x0:x1] = inner * (0.55 + 0.6 * lamp[..., None])
    for fx in (x0, (x0 + x1) // 2, x1):
        img[y0 - 20:y1 + 20, fx - 14:fx + 14] = wcol * 0.6
    for fy in (y0, (y0 + y1) // 2, y1):
        img[fy - 14:fy + 14, x0 - 20:x1 + 20] = wcol * 0.6
    img[y1 + 14:y1 + 60, x0 - 50:x1 + 50] = np.array((235, 238, 245)[::-1], np.float32) * 0.85  # snow on sill
    glow(img, (x0 + x1) / 2, (y0 + y1) / 2, 650, (255, 190, 120), 55)
    snowg = yy > 1780 + 30 * np.sin(xx / 140)
    img[snowg] = np.array(mix(p['mid'], (230, 236, 245), 0.6)[::-1], np.float32)
    return painterly(img)

def lantern_path(p):
    """Lanterns along a snowy path at dusk, receding."""
    img = vgrad([(0, p['top']), (0.4, p['mid']), (0.5, p['hor']), (0.51, mix(p['mid'], (150, 160, 182), 0.5)), (1, mix(p['dark'], (120, 130, 150), 0.5))])
    fill_below(img, treeline(280, 980, 40, 110), mix(p['dark'], p['mid'], 0.3), soft=2)
    fill_below(img, ridge(281, 1020, 20, 3), mix(p['hor'], (230, 236, 245), 0.5))
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    vx, hy = BW * 0.5, 1015
    path = ((yy > hy) & (np.abs(xx - vx - (yy - hy) * 0.15) < (yy - hy) * 0.5)).astype(np.float32)
    path = cv2.GaussianBlur(path, (0, 0), 14)[..., None]
    tex = fbm(BH, BW, 283, base=12, aspect=(3, 1))[..., None]
    img[:] = img * (1 - 0.3 * path) * (0.9 + 0.2 * tex)
    img[hy:] *= np.linspace(1.0, 0.7, BH - hy)[:, None, None]
    for i in range(8):
        d = 0.78 ** i; y = hy + (BH - hy) * d * 0.95
        for sgn in (-1, 1):
            x = vx + (y - hy) * 0.15 + sgn * ((y - hy) * 0.62 + 30)
            hgt = 30 + 260 * d
            cv2.line(img, (int(x), int(y)), (int(x), int(y - hgt)), (20, 18, 22), max(1, int(10 * d)), cv2.LINE_AA)
            glow(img, x, y - hgt, 8 + 60 * d, (255, 196, 120), 110)
            glow(img, x, y - hgt * 0.4, 30 + 160 * d, (255, 170, 100), 14)
    img += (fbm(BH, BW, 282, base=40)[..., None] - 0.5) * 10
    return painterly(img)

def letter_fire(p):
    """A sealed letter on a wooden table, a fire glowing out of focus behind it."""
    img = vgrad([(0, (10, 6, 5)), (0.6, (30, 16, 9)), (1, (12, 7, 5))])
    soft_bokeh(img, dict(acc=(255, 140, 60), light=(255, 210, 150)), 290, 26, 50, 140, 0.15, 0.62, 30, 0.6, warm=0.7)
    glow(img, BW * 0.5, 900, 520, (255, 130, 50), 60)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    ty = 1240
    wood = fbm(BH, BW, 291, base=5, aspect=(0.25, 3))
    tab = yy > ty
    img[tab] = (np.array((70, 40, 24)[::-1], np.float32) * (0.6 + 0.7 * wood[..., None]))[tab]
    img += (np.exp(-((yy - ty - 3) / 5) ** 2))[..., None] * np.array((255, 190, 120)[::-1], np.float32) * 0.4
    # envelope in perspective
    env_ = np.array([[300, 1430], [880, 1400], [960, 1720], [260, 1760]], np.int32)
    cv2.fillPoly(img, [env_ + [8, 22]], (14, 10, 10), cv2.LINE_AA)
    cv2.fillPoly(img, [env_], (200, 220, 236), cv2.LINE_AA)
    cv2.polylines(img, [np.array([[300, 1430], [610, 1590], [880, 1400]], np.int32)], False, (150, 170, 190), 4, cv2.LINE_AA)
    cv2.circle(img, (610, 1592), 30, (40, 40, 150), -1, cv2.LINE_AA)
    light = np.clip(1 - (yy - 1400) / 500, 0.55, 1) * np.clip(1 - np.abs(xx - 620) / 900, 0.6, 1)
    m = (yy > 1390) & (yy < 1770)
    img[m] *= light[m][..., None]
    return painterly(img)

BUILD.update(earth_night=earth_night, winter_window=winter_window, lantern_path=lantern_path, letter_fire=letter_fire)

def fire_glow(c, t, cx=W / 2, cy=1600, a=1.0):
    fl = 0.8 + 0.12 * math.sin(t * 11) + 0.08 * math.sin(t * 23 + 1) + 0.05 * math.sin(t * 37 + 2)
    for r, al, col in [(360, 0.55, (1, 0.55, 0.15)), (200, 0.7, (1, 0.75, 0.35)), (90, 0.8, (1, 0.92, 0.7))]:
        g = cairo.RadialGradient(cx + 8 * math.sin(t * 3), cy, 0, cx, cy, r * fl)
        g.add_color_stop_rgba(0, col[0], col[1], col[2], al * a * fl); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        c.set_source(g); c.arc(cx, cy, r * fl, 0, TAU); c.fill()
    g = cairo.RadialGradient(cx, cy - 200, 0, cx, cy - 200, 1100)
    g.add_color_stop_rgba(0, 1, 0.5, 0.2, 0.10 * a * fl); g.add_color_stop_rgba(1, 1, 0.5, 0.2, 0)
    c.set_source(g); c.paint()

def canopy_up(p):
    """Looking straight up a grove of very tall trunks converging into bright sky."""
    img = np.zeros((BH, BW, 3), np.float32)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    cx, cy = BW / 2, BH * 0.42
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2); ang = np.arctan2(yy - cy, xx - cx)
    sky = np.exp(-(r / 420) ** 2)
    img += np.array(mix(p['mid'], p['dark'], 0.4)[::-1], np.float32)
    img += sky[..., None] * np.array(p['light'][::-1], np.float32) * 0.85
    rng = np.random.default_rng(310)
    trunks = np.zeros((BH, BW), np.float32)
    for i in range(26):
        a0 = rng.uniform(-math.pi, math.pi); wd = rng.uniform(0.03, 0.12)
        da = np.angle(np.exp(1j * (ang - a0)))
        taper = wd * np.clip(r / 900, 0.08, 1.4)
        m = np.clip((taper - np.abs(da) * np.clip(r / 900, 0.2, 2)) / 0.02, 0, 1) * np.clip((r - 120) / 200, 0, 1)
        trunks = np.maximum(trunks, m * rng.uniform(0.6, 1.0))
    bark = fbm(BH, BW, 311, base=30)
    tcol = np.array(mix(p['dark'], p['mid'], 0.35)[::-1], np.float32)
    img[:] = img * (1 - trunks[..., None]) + (tcol * (0.6 + 0.8 * bark[..., None])) * trunks[..., None]
    leaf = fbm(BH, BW, 312, base=10)
    trunks = cv2.GaussianBlur(trunks, (0, 0), 2.5)
    canopy = np.clip((leaf - 0.45) * 3, 0, 1) * np.clip((r - 90) / 200, 0, 1) * np.clip(1 - (r - 250) / 700, 0, 1)
    img[:] = img * (1 - 0.85 * canopy[..., None]) + np.array(mix(p['dark'], p['acc'], 0.35)[::-1], np.float32) * 0.7 * canopy[..., None]
    for k in range(5):
        a0 = rng.uniform(-math.pi, math.pi)
        da = np.angle(np.exp(1j * (ang - a0)))
        img += (np.exp(-(da / 0.03) ** 2) * np.exp(-r / 900))[..., None] * np.array(p['light'][::-1], np.float32) * 0.25
    return painterly(img)

def building_up(p):
    """A plain tall building seen from below against a flat sky (the control condition)."""
    img = vgrad([(0, mix(p['hor'], (200, 200, 205), 0.5)), (1, mix(p['mid'], (150, 150, 155), 0.5))])
    pts = np.array([[160, BH + 50], [BW - 160, BH + 50], [BW * 0.5 + 120, 260], [BW * 0.5 - 120, 260]], np.int32)
    cv2.fillPoly(img, [pts], mix(p['dark'], (90, 90, 96), 0.6)[::-1], cv2.LINE_AA)
    for i in range(30):
        u = (i / 30) ** 1.8; y = int(260 + (BH - 260) * u)
        half = 120 + (BW / 2 - 160 - 120) * u
        cv2.line(img, (int(BW / 2 - half), y), (int(BW / 2 + half), y), mix(p['dark'], (60, 60, 66), 0.6)[::-1], max(1, int(1 + 5 * u)), cv2.LINE_AA)
    img += (fbm(BH, BW, 320, base=24)[..., None] - 0.5) * 14
    return painterly(img)

def granite_valley(p):
    """A vast granite valley with a waterfall and drifting cloud (Yosemite-like, generic)."""
    img = vgrad([(0, p['top']), (0.3, p['mid']), (0.45, p['light']), (1, p['dark'])])
    cl = fbm(BH, BW, 330, base=3, aspect=(4, 1)); img += (cl ** 3)[..., None] * np.array(p['light'][::-1], np.float32) * 0.5 * (np.arange(BH) < 1100)[:, None, None]
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    left = 360 + 260 * np.clip((yy - 500) / 900, 0, 1) ** 0.6 + 40 * fbm(BH, 1, 331, octaves=5, base=6)[:, 0][:, None]
    right = BW - (300 + 200 * np.clip((yy - 700) / 900, 0, 1) ** 0.5) - 30 * fbm(BH, 1, 332, octaves=5, base=6)[:, 0][:, None]
    rock = fbm(BH, BW, 333, base=14, aspect=(1.5, 1))
    rcol = np.array(mix(p['mid'], p['hor'], 0.45)[::-1], np.float32)
    lm = ((xx < left) & (yy > 480 + 300 * (xx / BW))).astype(np.float32)
    rm = ((xx > right) & (yy > 700 - 200 * ((BW - xx) / BW))).astype(np.float32)
    for m, sh in [(lm, 1.0), (rm, 0.8)]:
        m = cv2.GaussianBlur(m, (0, 0), 2)[..., None]
        img[:] = img * (1 - m) + rcol * sh * (0.55 + 0.7 * rock[..., None]) * m
    fall = cv2.GaussianBlur((np.exp(-((xx - left - 14) / 6) ** 2) * (yy > 900) * (yy < 1500)).astype(np.float32), (0, 0), 3)
    img += fall[..., None] * np.array(p['light'][::-1], np.float32) * 0.35
    fill_below(img, treeline(334, 1700, 40, 90), mix(p['dark'], p['mid'], 0.3), soft=2)
    mist = np.exp(-((yy - 1500) / 160) ** 2) * (0.6 + 0.4 * fbm(BH, BW, 335, base=4, aspect=(3, 1)))
    img += mist[..., None] * np.array(p['light'][::-1], np.float32) * 0.35
    return painterly(img)

BUILD.update(canopy_up=canopy_up, building_up=building_up, granite_valley=granite_valley)

PENS = R2.uniform(0, 1, (11, 3))
def pens(c, t, t0, a=1.0, col=(0.95, 0.95, 0.9)):
    if t < t0: return
    a = a * max(0.0, min(1.0, 1 - (t - t0 - 1.4) / 0.8))
    if a <= 0: return
    for i, (x0, sp, rt) in enumerate(PENS):
        u = min(1.0, (t - t0) * (1.2 + 0.6 * sp))
        x = W * (0.3 + 0.4 * x0) + (x0 - 0.5) * 160 * u; y = 520 + 900 * (u ** 2) + i * 6 * u
        ang = rt * 6 + (t - t0) * (4 + 6 * sp) * (1 - u * 0.95)
        c.save(); c.translate(x, y); c.rotate(ang)
        c.set_source_rgba(col[0], col[1], col[2], 0.85 * a); c.rectangle(-46, -5, 92, 10); c.fill()
        c.set_source_rgba(0.2, 0.25, 0.3, 0.85 * a); c.rectangle(30, -5, 16, 10); c.fill(); c.restore()

def moon_window(p):
    """A dark bedroom wall; moonlight through a window falls across it; the edge of a bed below."""
    img = vgrad([(0, mix(p['dark'], (0, 0, 0), 0.3)), (1, p['dark'])])
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    wall = fbm(BH, BW, 340, base=8)
    img *= (0.85 + 0.3 * wall[..., None])
    # skewed moonlight patch (window projection) with mullion shadows
    u = (xx - 220 - (yy - 300) * 0.32) / 620; v = (yy - 300) / 980
    patch = ((u > 0) & (u < 1) & (v > 0) & (v < 1)).astype(np.float32)
    patch *= ~((np.abs(u - 0.5) < 0.025) | (np.abs(v - 0.5) < 0.02))
    patch = cv2.GaussianBlur(patch, (0, 0), 12) * np.clip(1.15 - v, 0.3, 1)
    img += patch[..., None] * np.array(p['light'][::-1], np.float32) * 0.26
    curtain = 0.5 + 0.5 * np.sin(xx / 22 + 2 * np.sin(yy / 260))
    cm = (xx > BW - 170).astype(np.float32)
    img[:] = img * (1 - cm[..., None]) + (np.array(mix(p['dark'], p['mid'], 0.4)[::-1], np.float32) * (0.5 + 0.6 * curtain[..., None])) * cm[..., None]
    bed = yy > 1600 + 40 * np.sin(xx / 300)
    sheet = fbm(BH, BW, 341, base=6, aspect=(1, 3))
    img[bed] = (np.array(mix(p['mid'], p['light'], 0.25)[::-1], np.float32) * (0.28 + 0.35 * sheet[..., None]))[bed]
    img += np.exp(-((yy - 1610) / 18) ** 2)[..., None] * np.array(p['light'][::-1], np.float32) * 0.18
    return painterly(img)

def notebook_lamp(p):
    """An open notebook and a pen on a desk under a warm lamp at night."""
    img = vgrad([(0, (6, 6, 8)), (1, (14, 12, 12))])
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    lamp = np.exp(-(((xx - BW * 0.62) / 520) ** 2 + ((yy - 1250) / 560) ** 2))
    desk = yy > 980
    wood = fbm(BH, BW, 350, base=5, aspect=(0.25, 3))
    img[desk] = (np.array((60, 40, 28)[::-1], np.float32) * (0.5 + 0.7 * wood[..., None]))[desk]
    # notebook (two pages in perspective)
    for pts, sh in [([[200, 1240], [590, 1200], [600, 1720], [150, 1760]], 0.92), ([[590, 1200], [980, 1230], [1040, 1740], [600, 1720]], 1.0)]:
        pts = np.array(pts, np.int32)
        cv2.fillPoly(img, [pts + [10, 18]], (12, 10, 10), cv2.LINE_AA)
        cv2.fillPoly(img, [pts], tuple(int(c * sh) for c in (205, 220, 232)), cv2.LINE_AA)
    for i in range(11):  # ruled lines + a few handwritten strokes
        y0 = 1290 + i * 40
        cv2.line(img, (230 - i * 4, y0), (580, y0 - 8 + i * 1), (190, 170, 150), 2, cv2.LINE_AA)
        cv2.line(img, (610, y0 - 6), (990 + i * 4, y0 + 2), (190, 170, 150), 2, cv2.LINE_AA)
    rng = np.random.default_rng(351)
    for i in range(6):
        y0 = 1282 + i * 40; x = 250 - i * 4; L = rng.uniform(140, 300)
        pts = np.array([[x + k, y0 + 4 * math.sin(k / 9 + i)] for k in range(0, int(L), 4)], np.int32)
        cv2.polylines(img, [pts], False, (70, 50, 40), 3, cv2.LINE_AA)
        cv2.circle(img, (x - 22, y0), 8, (70, 50, 40), 2, cv2.LINE_AA)
    cv2.line(img, (640, 1560), (930, 1420), (30, 30, 34), 14, cv2.LINE_AA)
    cv2.line(img, (900, 1435), (930, 1420), (180, 150, 90), 14, cv2.LINE_AA)
    img *= (0.25 + 1.0 * lamp[..., None])
    img += lamp[..., None] * np.array((255, 190, 120)[::-1], np.float32) * 0.12
    return painterly(img)

BUILD.update(moon_window=moon_window, notebook_lamp=notebook_lamp)

def eeg(c, t, y0=760, a=1.0, col=(0.75, 0.85, 1.0), calm=0.0):
    """Four slow-scrolling brain-wave traces (a sleep-lab monitor)."""
    for ch in range(4):
        y = y0 + ch * 90
        c.set_source_rgba(col[0], col[1], col[2], 0.15 * a); c.set_line_width(1); c.move_to(80, y); c.line_to(W - 80, y); c.stroke()
        c.move_to(80, y)
        for xi in range(0, int(W - 160), 6):
            x = 80 + xi; ph = t * 3 + xi / 40
            amp = (24 + 10 * ch) * (1 - 0.6 * calm)
            fr = 1 + ch * 0.7
            v = amp * (0.6 * math.sin(ph * fr) + 0.3 * math.sin(ph * fr * 2.3 + ch) + 0.2 * math.sin(ph * 5.1 + ch * 2))
            c.line_to(x, y + v)
        c.set_source_rgba(col[0], col[1], col[2], 0.7 * a); c.set_line_width(2); c.stroke()

def oak_meadow(p):
    """Open golden grassland with scattered oak trees (California hills)."""
    img = vgrad([(0, p['top']), (0.32, p['mid']), (0.46, p['hor']), (0.5, p['light']), (1, p['dark'])])
    glow(img, BW * 0.68, 980, 380, p['acc'], 80); glow(img, BW * 0.68, 985, 50, (255, 245, 220), 220)
    cl = fbm(BH, BW, 360, base=3, aspect=(4, 1)); img += (cl ** 3)[..., None] * np.array(p['light'][::-1], np.float32) * 0.35 * (np.arange(BH) < 950)[:, None, None]
    fill_below(img, ridge(361, 1010, 70, 3), mix(p['mid'], p['hor'], 0.5))
    fill_below(img, ridge(362, 1080, 60, 4), mix(p['mid'], p['hor'], 0.35))
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    grass = fbm(BH, BW, 363, base=60, aspect=(0.15, 1))
    g = yy > 1120
    img[g] = img[g] * 0.6 + (np.array(mix(p['hor'], p['dark'], 0.35)[::-1], np.float32) * (0.6 + 0.6 * grass[..., None]))[g] * 0.4
    img *= np.clip(1.25 - (yy - 1100) / 2400, 0.6, 1.2)[..., None] ** (yy > 1100)[..., None]
    rng = np.random.default_rng(364)
    for (x, y, s) in [(260, 1150, 0.6), (900, 1120, 0.45), (560, 1300, 1.0), (1060, 1420, 1.3)]:
        col = mix(p['dark'], p['mid'], 0.25)[::-1]
        cv2.line(img, (int(x), int(y)), (int(x + 8 * s), int(y - 150 * s)), col, int(14 * s), cv2.LINE_AA)
        cv2.line(img, (int(x + 4 * s), int(y - 100 * s)), (int(x - 70 * s), int(y - 170 * s)), col, int(8 * s), cv2.LINE_AA)
        cv2.line(img, (int(x + 6 * s), int(y - 110 * s)), (int(x + 90 * s), int(y - 175 * s)), col, int(8 * s), cv2.LINE_AA)
        for _ in range(90):
            cx = x + rng.normal(0, 120 * s); cy = y - 205 * s + rng.normal(0, 40 * s) - abs(rng.normal(0, 20 * s))
            shade = rng.uniform(0.85, 1.25)
            cv2.ellipse(img, (int(cx), int(cy)), (int(rng.uniform(16, 34) * s), int(rng.uniform(10, 22) * s)), rng.uniform(0, 180), 0, 360, tuple(min(255, v * shade) for v in col), -1, cv2.LINE_AA)
        cv2.ellipse(img, (int(x + 40 * s), int(y + 6)), (int(200 * s), int(18 * s)), 0, 0, 360, tuple(int(v * 0.6) for v in mix(p['hor'], p['dark'], 0.5)[::-1]), -1, cv2.LINE_AA)
    return painterly(img)

def city_traffic(p):
    """A busy four-lane road at dusk between buildings; light streaks come from traffic() on top."""
    img = vgrad([(0, p['top']), (0.4, p['mid']), (0.5, p['hor']), (1, p['dark'])])
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    vx, hy = BW * 0.5, 1050
    rng = np.random.default_rng(370)
    for side in (-1, 1):
        for i in range(9):
            d = 0.8 ** i; x_in = vx + side * (60 + 520 * (1 - d) ** 0.5 * 0 + 90 + 600 * (1 - d))
            top = hy - (120 + 900 * (1 - d)) * rng.uniform(0.7, 1.2)
            x0, x1 = sorted([int(x_in), int(x_in + side * (80 + 300 * (1 - d)))])
            col = mix(p['dark'], p['mid'], 0.25 + 0.25 * d)
            cv2.rectangle(img, (x0, int(top)), (x1, BH), col[::-1], -1)
            for wy in range(int(top) + 20, hy + 400, int(26 + 40 * (1 - d))):
                for wx in range(x0 + 10, x1 - 10, int(22 + 40 * (1 - d))):
                    if rng.random() < 0.35:
                        cv2.rectangle(img, (wx, wy), (wx + int(6 + 14 * (1 - d)), wy + int(8 + 16 * (1 - d))), (120, 190, 255), -1)
    road = (yy > hy) & (np.abs(xx - vx) < (yy - hy) * 0.9 + 40)
    img[road] = np.array(mix(p['dark'], p['mid'], 0.3)[::-1], np.float32)
    for k in (-0.45, 0, 0.45):
        ln = (yy > hy) & (np.abs(xx - vx - (yy - hy) * k) < 1.5 + (yy - hy) * 0.008)
        img[ln] = np.array((200, 200, 190)[::-1], np.float32) * 0.6
    glow(img, vx, hy, 400, p['acc'], 40)
    img += (fbm(BH, BW, 371, base=40)[..., None] - 0.5) * 10
    return painterly(img)

BUILD.update(oak_meadow=oak_meadow, city_traffic=city_traffic)

CARS = R2.uniform(0, 1, (40, 3))
def traffic(c, t, a=1.0, hy=954, vx=W / 2):
    for i, (ph, lane, sp) in enumerate(CARS):
        u = ((t * (0.12 + 0.2 * sp)) + ph) % 1.0
        towards = i % 2 == 0
        d = u if towards else 1 - u
        y = hy + (H - hy) * d ** 2; k = (-0.6 + 1.2 * lane) * (0.25 if towards else -0.25) + (0.22 if towards else -0.22)
        x = vx + (y - hy) * k
        L_ = 30 + 300 * d ** 2
        col = (1, 0.95, 0.8) if towards else (1, 0.25, 0.2)
        g = cairo.LinearGradient(x, y - L_, x, y)
        g.add_color_stop_rgba(0, col[0], col[1], col[2], 0); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0.7 * a)
        c.set_source(g); c.set_line_width(2 + 10 * d); c.move_to(x, y - L_); c.line_to(x, y); c.stroke()

def phone_glow(p):
    """A smartphone lying face-up on a dark table, its screen glowing; city lights out of focus behind."""
    img = vgrad([(0, p['top']), (0.5, p['mid']), (1, p['dark'])]) * 0.7
    soft_bokeh(img, p, 380, 24, 50, 140, 0.05, 0.5, 26, 0.45, warm=0.4)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    ty = 1080
    tab = yy > ty
    wood = fbm(BH, BW, 381, base=5, aspect=(0.25, 3))
    img[tab] = (np.array(mix(p['dark'], p['mid'], 0.4)[::-1], np.float32) * (0.55 + 0.6 * wood[..., None]))[tab]
    img += np.exp(-((yy - ty - 3) / 5) ** 2)[..., None] * np.array(p['light'][::-1], np.float32) * 0.25
    def quad(cx, cy, w, h, ang):
        pts = cv2.boxPoints(((cx, cy), (w, h), ang)); pts[:, 1] = cy + (pts[:, 1] - cy) * 0.62
        return pts.astype(np.int32)
    body = quad(600, 1500, 250, 520, 62)
    cv2.fillPoly(img, [body + [8, 16]], (6, 6, 8), cv2.LINE_AA)
    cv2.fillPoly(img, [body], (22, 22, 28), cv2.LINE_AA)
    scr = quad(600, 1500, 226, 490, 62)
    cv2.fillPoly(img, [scr], mix(p['acc'], (255, 255, 255), 0.15)[::-1], cv2.LINE_AA)
    glow(img, 600, 1500, 380, p['acc'], 45)
    return painterly(img)

def dawn_window(p):
    """Early light through window blinds falling across a quiet wall and a table edge."""
    img = vgrad([(0, mix(p['mid'], p['dark'], 0.4)), (1, p['dark'])])
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    wall = fbm(BH, BW, 390, base=7); img *= (0.85 + 0.3 * wall[..., None])
    u = (xx - 120 + (yy - 200) * 0.45) / 820; v = (yy - 200) / 1300
    win = ((u > 0) & (u < 1) & (v > 0) & (v < 1)).astype(np.float32)
    slats = (np.sin(v * 2 * math.pi * 16) > -0.2).astype(np.float32)
    beam = cv2.GaussianBlur(win * slats, (0, 0), 14) * np.clip(1.1 - u * 0.6, 0.4, 1)
    img += beam[..., None] * np.array(p['light'][::-1], np.float32) * 0.42
    glow(img, 300, 500, 700, p['acc'], 35)
    tab = yy > 1650
    img[tab] = (np.array(mix(p['dark'], p['hor'], 0.35)[::-1], np.float32) * (0.6 + 0.4 * fbm(BH, BW, 391, base=5, aspect=(0.25, 3))[..., None]))[tab]
    return painterly(img)

BUILD.update(phone_glow=phone_glow, dawn_window=dawn_window)

def storm_sea(p):
    """A dark sea under heavy storm clouds, one pale break of light on the horizon."""
    img = vgrad([(0, mix(p['top'], (0, 0, 0), 0.3)), (0.45, p['mid']), (0.5, mix(p['hor'], p['light'], 0.3)), (0.505, p['mid']), (1, p['dark'])])
    cl = fbm(BH, BW, 400, base=3, aspect=(3, 1)); cl2 = fbm(BH, BW, 401, base=7, aspect=(2, 1))
    upper = (np.arange(BH) < 1050)[:, None, None]
    img += ((cl - 0.5) * 90 + (cl2 - 0.5) * 40)[..., None] * upper * 0.9
    img *= (1 - 0.45 * (cl ** 2)[..., None] * upper)
    glow(img, BW * 0.7, 1040, 260, p['light'], 40)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    for i in range(18):
        y0 = 1070 + (i ** 1.7) * 14
        n = fbm(1, BW, 410 + i, octaves=5, base=4 + i % 5)[0]
        crest = y0 + (n - 0.5) * (14 + i * 10)
        band = np.exp(-((yy - crest[None, :]) / (3 + i * 1.6)) ** 2)
        img += band[..., None] * np.array(p['light'][::-1], np.float32) * (0.04 + 0.008 * i)
    sea = fbm(BH, BW, 420, base=8, aspect=(6, 1)); sea2 = fbm(BH, BW, 421, base=20, aspect=(5, 1))
    m = (yy > 1062)[..., None]
    img += ((sea[..., None] - 0.5) * 70 + (sea2[..., None] - 0.5) * 30) * m
    img += (np.clip(sea2 - 0.7, 0, 1) * 3)[..., None] * np.array(p['light'][::-1], np.float32) * 0.5 * m
    return painterly(img)

def lectern(p):
    """An empty stage with a lectern under one light (the speech)."""
    img = stage(p).astype(np.float32)
    cx = BW / 2
    pts = np.array([[cx - 150, 1250], [cx + 150, 1250], [cx + 110, 1560], [cx - 110, 1560]], np.int32)
    cv2.fillPoly(img, [pts], mix(p['dark'], (0, 0, 0), 0.4)[::-1], cv2.LINE_AA)
    top = np.array([[cx - 190, 1215], [cx + 190, 1215], [cx + 160, 1255], [cx - 160, 1255]], np.int32)
    cv2.fillPoly(img, [top], mix(p['dark'], p['mid'], 0.3)[::-1], cv2.LINE_AA)
    cv2.line(img, (int(cx + 40), 1215), (int(cx + 90), 1120), (30, 30, 34), 6, cv2.LINE_AA)
    cv2.circle(img, (int(cx + 92), 1112), 12, (40, 40, 44), -1, cv2.LINE_AA)
    return np.clip(img, 0, 255).astype(np.uint8)

BUILD.update(storm_sea=storm_sea, lectern=lectern)
