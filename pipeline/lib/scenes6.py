"""Two painterly scenes for the long-form 'Why It's So Hard to Leave' (composed for a 16:9 crop around fy=0.5).
Import after scenes2/3: registers in scenes2.BUILD."""
import math, numpy as np, cv2
from scenes import fbm, vgrad, glow, painterly, BW, BH
from scenes2 import mix, BUILD
from scenes3 import _b, _f, mist

def hallway_doors(p):
    """A long hallway of closed doors; one door at the far end stands open with light behind it."""
    cx, cy = BW / 2, 1080
    img = vgrad([(0, p['dark']), (0.5, mix(p['dark'], p['mid'], 0.35)), (1, p['dark'])])
    img += (fbm(BH, BW, 701, base=6)[..., None] - 0.5) * 10
    fx0, fx1, fy0, fy1 = cx - 70, cx + 70, cy - 120, cy + 110          # far wall
    def quad(pts, col, k=1.0):
        cv2.fillPoly(img, [np.array(pts, np.int32)], _b(col, k), cv2.LINE_AA)
    quad([[0, 560], [fx0, fy0], [fx0, fy1], [0, 1600]], mix(p['dark'], p['mid'], 0.42))            # left wall
    quad([[BW, 560], [fx1, fy0], [fx1, fy1], [BW, 1600]], mix(p['dark'], p['mid'], 0.32))          # right wall
    quad([[0, 1600], [fx0, fy1], [fx1, fy1], [BW, 1600], [BW, BH], [0, BH]], mix(p['dark'], p['mid'], 0.2))  # floor
    quad([[0, 560], [fx0, fy0], [fx1, fy0], [BW, 560], [BW, 0], [0, 0]], mix(p['dark'], (0, 0, 0), 0.4))   # ceiling
    door = vgrad([(0, mix(p['light'], (255, 255, 255), 0.3)), (1, p['acc'])])
    m = np.zeros((BH, BW), np.float32); cv2.rectangle(m, (int(cx - 34), int(fy0 + 40)), (int(cx + 34), int(fy1)), 1.0, -1)
    img[:] = img * (1 - m[..., None]) + door * m[..., None]
    glow(img, cx, cy + 10, 260, p['acc'], 55); glow(img, cx, cy, 70, p['light'], 120)
    for side in (-1, 1):                                               # doors receding along each wall
        for i in range(6):
            f0 = (i / 6.0) ** 1.6; f1 = f0 + 0.06 * (1 - f0) + 0.02
            xa = cx + side * (BW / 2 - (BW / 2 - 70) * f0); xb = cx + side * (BW / 2 - (BW / 2 - 70) * f1)
            ta = 560 + (fy0 - 560) * f0 + 150 * (1 - f0); tb = 560 + (fy0 - 560) * f1 + 150 * (1 - f1)
            ba = 1600 + (fy1 - 1600) * f0; bb = 1600 + (fy1 - 1600) * f1
            quad([[xa, ta], [xb, tb], [xb, bb], [xa, ba]], mix(p['dark'], (0, 0, 0), 0.35))
            cv2.circle(img, (int(xb - side * 8 * (1 - f1)), int((tb + bb) / 2)), max(1, int(5 * (1 - f1))), _b(p['acc'], 0.6), -1, cv2.LINE_AA)
    yy = np.arange(BH, dtype=np.float32)[:, None]
    refl = np.exp(-((np.arange(BW)[None, :] - cx) / 120.0) ** 2) * np.clip((yy - fy1) / 40, 0, 1) * np.exp(-(yy - fy1) / 500)
    img += (refl * (yy > fy1))[..., None] * _f(p['acc']) * 0.35
    for k in range(5):                                                 # ceiling lights
        f = (k / 5.0) ** 1.5; y = 560 + (fy0 - 560) * f + 40 * (1 - f)
        glow(img, cx, y, 30 + 120 * (1 - f), p['light'], 70 * (1 - f) + 15)
    return painterly(img)

def theater_seats(p):
    """Rows of empty theater seats seen from behind, one warm spotlight on a bare stage."""
    img = vgrad([(0, p['dark']), (0.45, mix(p['dark'], p['mid'], 0.4)), (1, p['dark'])])
    cx = BW * 0.5
    glow(img, cx, 820, 420, p['acc'], 40); glow(img, cx, 900, 160, p['light'], 70)
    beam = np.zeros((BH, BW), np.float32)
    cv2.fillPoly(beam, [np.array([[cx - 30, 0], [cx + 30, 0], [cx + 260, 960], [cx - 260, 960]], np.int32)], 1.0)
    img += cv2.GaussianBlur(beam, (0, 0), 40)[..., None] * _f(p['light']) * 0.18
    cv2.rectangle(img, (0, 960), (BW, 1010), _b(mix(p['mid'], p['dark'], 0.3)), -1)          # stage edge
    rng = np.random.default_rng(711)
    for r in range(9):                                                 # rows from far (top) to near (bottom)
        f = r / 8.0; y = 1040 + 90 * r + 30 * r * r * 0.35; h = 40 + 70 * f; w = 60 + 70 * f
        n = int(BW / (w * 0.95)) + 2; off = (r % 2) * w * 0.5
        col = mix(mix(p['dark'], p['mid'], 0.35), (0, 0, 0), 0.25 + 0.5 * f)
        for i in range(n):
            x = -w + off + i * w * 0.98
            pts = [[x + 6, y + h], [x + 6, y + 12], [x + w * 0.15, y], [x + w * 0.85, y], [x + w - 6, y + 12], [x + w - 6, y + h]]
            cv2.fillPoly(img, [np.array(pts, np.int32)], _b(col), cv2.LINE_AA)
            cv2.line(img, (int(x + w * 0.2), int(y + 3)), (int(x + w * 0.8), int(y + 3)), _b(mix(col, p['acc'], 0.35 * (1 - f))), 2, cv2.LINE_AA)
    mist(img, p, 712, 900, 120, 0.15)
    return painterly(img)

BUILD.update(hallway_doors=hallway_doors, theater_seats=theater_seats)
