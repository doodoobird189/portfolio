"""Redraw the TD3 Spielberg lap in Rosé Pine (dark and light), 800x500, for the GitHub profile README.

Usage: python3 tools/f1tenth_card.py <trajectory plot PNG> <Spielberg_centerline.csv> <output dir>

Racing line: the TD3 path extracted from the evaluation plot's pixels.
Track: drawn from the real Spielberg centreline and widths (Spielberg_centerline.csv),
placed with the plot's own axis calibration (gridlines every 20 m = 362 px).
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

SRC, CENTERLINE, OUTDIR = sys.argv[1:4]
a = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
r, g, b = a[..., 0], a[..., 1], a[..., 2]

# Axis calibration from detected gridlines: x=-100 at px 255, y=0 at px 1543, 20 m = 362 px
PX_PER_M = 362 / 20
def to_px(x, y):
    return 255 + (x + 100) * PX_PER_M, 1543 - y * PX_PER_M

# TD3 path: strongly blue pixels, largest connected component only (drops the legend sample)
path_a = np.clip((b - np.maximum(r, g) - 15) / 70, 0, 1)
lab, k = ndimage.label(path_a > 0.35, structure=np.ones((3, 3)))
sizes = ndimage.sum(np.ones_like(lab), lab, index=range(1, k + 1))
path_a *= ndimage.binary_dilation(lab == (np.argmax(sizes) + 1), iterations=3)

# Track geometry from the centreline CSV
c = np.loadtxt(CENTERLINE, delimiter=",", comments="#")
xy, wr, wl = c[:, :2], c[:, 2], c[:, 3]
t = np.gradient(np.vstack([xy, xy[:1]]), axis=0)[:-1]
t /= np.linalg.norm(t, axis=1, keepdims=True)
n = np.stack([t[:, 1], -t[:, 0]], axis=1)
right, left = xy + n * wr[:, None], xy - n * wl[:, None]
def poly(p):
    return [to_px(x, y) for x, y in p]
def area(p):
    p = np.asarray(p); return 0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], 1)) - np.dot(p[:, 1], np.roll(p[:, 0], 1)))
pr, pl = poly(right), poly(left)
outer, inner = (pr, pl) if area(pr) > area(pl) else (pl, pr)

H0, W0 = a.shape[:2]
surface = Image.new("L", (W0, H0), 0); ds = ImageDraw.Draw(surface)
ds.polygon(outer, fill=255); ds.polygon(inner, fill=0)
edges = Image.new("L", (W0, H0), 0); de = ImageDraw.Draw(edges)
de.line(outer + outer[:1], fill=255, width=7, joint="curve"); de.line(inner + inner[:1], fill=255, width=7, joint="curve")

# Crop to the track with padding, then scale into 800x500
xs = [p[0] for p in outer]; ys = [p[1] for p in outer]
pad = 60
box = (int(min(xs)) - pad, int(min(ys)) - pad, int(max(xs)) + pad, int(max(ys)) + pad)
path_img = Image.fromarray((path_a * 255).astype(np.uint8)).crop(box)
surface, edges = surface.crop(box), edges.crop(box)
W, H = 800, 500
s = min((W - 40) / path_img.width, (H - 40) / path_img.height)
size = (round(path_img.width * s), round(path_img.height * s))
pa, sa, ea = (im.resize(size, Image.LANCZOS) for im in (path_img, surface, edges))
glow = pa.filter(ImageFilter.GaussianBlur(8))

THEMES = {
    "dark": dict(bg=(25, 23, 36), surface=(38, 35, 58), edge=(82, 79, 103), glow=(196, 167, 231), path=(196, 167, 231)),
    "light": dict(bg=(250, 244, 237), surface=(242, 233, 225), edge=(206, 202, 205), glow=(144, 122, 169), path=(122, 92, 196)),
}
for name, th in THEMES.items():
    canvas = Image.new("RGB", (W, H), th["bg"])
    ox, oy = (W - size[0]) // 2, (H - size[1]) // 2
    for col, mask, k in ((th["surface"], sa, 1.0), (th["edge"], ea, 1.0), (th["glow"], glow, 0.5), (th["path"], pa, 1.0)):
        canvas.paste(Image.new("RGB", size, col), (ox, oy), mask.point(lambda p, k=k: int(p * k)))
    canvas.save(f"{OUTDIR}/card-f1tenth-{name}.png", optimize=True)
print("ok", size)
