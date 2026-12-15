import sys; sys.path.insert(0, '/home/claude/afsar-shorts/pipeline/lib')
import numpy as np, cv2, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import scenes as S, scenes2 as S2, scenes3, scenes4, scenes6
base = S2.BUILD['hallway_doors'](S2.PAL['crimson']).astype(np.float32)
k = 2.3; big = cv2.resize(base, (int(S.BW * k), int(S.BH * k)), interpolation=cv2.INTER_CUBIC)
DX, DY = 1010, 330                                   # where the far door lands
x0, y0 = int(594 * k - DX), int(1080 * k - DY)
img = big[y0:y0 + 720, x0:x0 + 1280].copy()
yy, xx = np.mgrid[0:720, 0:1280].astype(np.float32)
img += (np.exp(-(((xx - DX) / 300) ** 2 + ((yy - DY) / 320) ** 2)) * 80)[..., None] * np.array([110, 165, 255], np.float32) / 255
img *= (0.38 + 0.62 * np.clip((xx - 150) / 650, 0, 1))[..., None]
img = np.clip((img - 128) * 1.1 + 128, 0, 255)
br = np.clip(img - 190, 0, 255); img += cv2.GaussianBlur(br, (0, 0), 28) * 1.5
img = np.minimum(img, np.array([205, 235, 255], np.float32))

# ---- woman's silhouette (back view) with a suitcase, standing in front of the lit door
s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1280, 720); c = cairo.Context(s); c.set_source_rgba(0, 0, 0, 1)
cx, top = DX - 10, 205; foot = 700
c.save(); c.translate(cx, top + 42); c.scale(31, 39); c.arc(0, 0, 1, 0, 2 * np.pi); c.restore(); c.fill()            # head
c.move_to(cx - 34, top + 40); c.curve_to(cx - 50, top + 110, cx - 38, top + 170, cx - 52, top + 215)                  # hair
c.curve_to(cx - 20, top + 228, cx + 20, top + 222, cx + 50, top + 212); c.curve_to(cx + 38, top + 165, cx + 50, top + 110, cx + 34, top + 40); c.close_path(); c.fill()
c.move_to(cx - 62, top + 118); c.curve_to(cx - 70, top + 125, cx - 66, top + 150, cx - 60, top + 200)                 # shoulders + coat
c.curve_to(cx - 48, top + 250, cx - 60, top + 330, cx - 74, top + 410)
c.line_to(cx + 74, top + 410); c.curve_to(cx + 60, top + 330, cx + 48, top + 250, cx + 60, top + 200)
c.curve_to(cx + 66, top + 150, cx + 70, top + 125, cx + 62, top + 118); c.curve_to(cx + 30, top + 100, cx - 30, top + 100, cx - 62, top + 118); c.fill()
for lx in (-26, 8):                                                                                                   # legs + shoes
    c.move_to(cx + lx - 2, top + 400); c.line_to(cx + lx + 20, top + 400); c.line_to(cx + lx + 16, foot - 6); c.line_to(cx + lx + 2, foot - 6); c.close_path(); c.fill()
    c.save(); c.translate(cx + lx + 8, foot - 4); c.scale(12, 6); c.arc(0, 0, 1, 0, 2 * np.pi); c.restore(); c.fill()
c.set_line_width(17); c.set_line_cap(cairo.LINE_CAP_ROUND)                                                              # right arm down to the suitcase
c.move_to(cx + 58, top + 130); c.curve_to(cx + 80, top + 200, cx + 92, top + 260, cx + 106, top + 318); c.stroke()
c.save(); c.translate(cx + 108, top + 322); c.scale(10, 12); c.arc(0, 0, 1, 0, 2 * np.pi); c.restore(); c.fill()
c.set_line_width(13); c.move_to(cx - 58, top + 130); c.curve_to(cx - 70, top + 200, cx - 72, top + 250, cx - 70, top + 295); c.stroke()
sx0, sy0 = cx + 76, foot - 150                                                                                          # suitcase
c.move_to(sx0 + 14, sy0); c.arc(sx0 + 96 - 14, sy0 + 14, 14, -np.pi / 2, 0); c.arc(sx0 + 96 - 14, sy0 + 146 - 14, 14, 0, np.pi / 2)
c.arc(sx0 + 14, sy0 + 146 - 14, 14, np.pi / 2, np.pi); c.arc(sx0 + 14, sy0 + 14, 14, np.pi, 3 * np.pi / 2); c.close_path(); c.fill()
c.set_line_width(7); c.move_to(sx0 + 30, sy0); c.line_to(sx0 + 30, sy0 - 28); c.line_to(sx0 + 66, sy0 - 28); c.line_to(sx0 + 66, sy0); c.stroke()
s.flush(); m = np.frombuffer(s.get_data(), np.uint8).reshape(720, 1280, 4)[..., 3].astype(np.float32) / 255
m = cv2.GaussianBlur(m, (0, 0), 0.8)
rim = np.clip(cv2.GaussianBlur(m, (0, 0), 3) - m, 0, 1) * 0 + np.clip(m - cv2.erode(m, np.ones((4, 4), np.uint8)), 0, 1)
img = img * (1 - m[..., None]) + np.array([14, 8, 10], np.float32) * m[..., None]
img += (cv2.GaussianBlur(rim, (0, 0), 1.5) * 1.2)[..., None] * np.array([140, 200, 255], np.float32)
sh = np.zeros((720, 1280), np.float32)                                                                                  # long shadow toward camera
cv2.fillPoly(sh, [np.array([[cx - 40, foot], [cx + 160, foot], [cx + 260, 720], [cx - 160, 720]], np.int32)], 1.0)
img *= (1 - 0.5 * cv2.GaussianBlur(sh, (0, 0), 14))[..., None]
vig = 1 - 0.42 * np.clip(((xx - 640) / 900) ** 2 + ((yy - 360) / 520) ** 2, 0, 1); img *= vig[..., None]

im = Image.fromarray(cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)).convert('RGBA')
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'; FI = '/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Italic.ttf'
lines = [("WHY CAN'T", FB, 124, (255, 255, 255, 255)), ("I LEAVE?", FB, 150, (240, 192, 112, 255)), ("even when I know it's over", FI, 52, (246, 232, 214, 255))]
lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); shd = Image.new('RGBA', im.size, (0, 0, 0, 0))
d, ds = ImageDraw.Draw(lay), ImageDraw.Draw(shd); y = 150
for t, f, size, col in lines:
    fo = ImageFont.truetype(f, size); ds.text((64, y + 8), t, font=fo, fill=(0, 0, 0, 220)); d.text((58, y), t, font=fo, fill=col)
    y += int(size * (1.05 if f == FB else 1.0)) + (14 if f == FB and size > 140 else 0)
im = Image.alpha_composite(Image.alpha_composite(im, shd.filter(ImageFilter.GaussianBlur(10))), lay)
im.convert('RGB').save('thumb_C.jpg', quality=92); print('ok')
