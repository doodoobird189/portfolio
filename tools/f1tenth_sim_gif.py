"""Render a recorded F1TENTH lap as an 800x500 Rosé Pine GIF (whole-track view, LiDAR fan, trail).

Usage: python tools/f1tenth_sim_gif.py <lap.npz> <Spielberg_centerline.csv> <out.gif> [dark|light] ["label"]"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

NPZ, CENTERLINE, OUT = sys.argv[1:4]
THEME = sys.argv[4] if len(sys.argv) > 4 else "dark"
LABEL = sys.argv[5] if len(sys.argv) > 5 else "Pure Pursuit baseline · Spielberg"
d = np.load(NPZ)
poses, scans, speeds = d["poses"], d["scans"], d["speeds"]

T = {"dark": dict(bg=(25, 23, 36), surface=(33, 56, 73), edge=(49, 116, 143), text=(224, 222, 244), muted=(144, 140, 170),
                  car=(246, 193, 119), trail=(235, 111, 146), lidar=(156, 207, 216)),
     "light": dict(bg=(250, 244, 237), surface=(217, 229, 226), edge=(86, 148, 159), text=(87, 82, 121), muted=(121, 117, 147),
                   car=(234, 157, 52), trail=(180, 99, 122), lidar=(40, 105, 131))}[THEME]

W, H, SS = 800, 500, 2          # output size, supersampling
c = np.loadtxt(CENTERLINE, delimiter=",", comments="#")
xy, wr, wl = c[:, :2], c[:, 2], c[:, 3]
t = np.gradient(np.vstack([xy, xy[:1]]), axis=0)[:-1]; t /= np.linalg.norm(t, axis=1, keepdims=True)
n = np.stack([t[:, 1], -t[:, 0]], 1)
right, left = xy + n * wr[:, None], xy - n * wl[:, None]

allp = np.vstack([right, left])
minx, miny = allp.min(0) - 6; maxx, maxy = allp.max(0) + 6
top_pad = 46
s = min(W / (maxx - minx), (H - top_pad) / (maxy - miny))
ox = (W - (maxx - minx) * s) / 2; oy = top_pad + ((H - top_pad) - (maxy - miny) * s) / 2
def px(x, y):
    return ((ox + (x - minx) * s) * SS, (oy + (maxy - y) * s) * SS)

def area(p):
    p = np.asarray(p); return 0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], 1)) - np.dot(p[:, 1], np.roll(p[:, 0], 1)))
pr, pl = [px(*p) for p in right], [px(*p) for p in left]
outer, inner = (pr, pl) if area(pr) > area(pl) else (pl, pr)

font_dir = Path.home() / ".local/share/fonts/JetBrainsMonoNerdFont"
def font(style, size):
    f = font_dir / f"JetBrainsMonoNerdFontMono-{style}.ttf"
    return ImageFont.truetype(str(f if f.exists() else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"), size)
f_lab, f_hud, f_small = font("SemiBold", 15 * SS), font("Regular", 13 * SS), font("Regular", 11 * SS)

base = Image.new("RGB", (W * SS, H * SS), T["bg"])
bd = ImageDraw.Draw(base)
bd.polygon(outer, fill=T["surface"]); bd.polygon(inner, fill=T["bg"])
bd.line(outer + outer[:1], fill=T["edge"], width=2 * SS); bd.line(inner + inner[:1], fill=T["edge"], width=2 * SS)
bd.text((18 * SS, 14 * SS), LABEL, font=f_lab, fill=T["text"])
bd.text((W * SS - 18 * SS, H * SS - 12 * SS), "F1TENTH Gym simulation", font=f_small, fill=T["muted"], anchor="rb")

STEP = 10                     # sim steps per frame (0.1 s)
FOV, NB, RMAX = 4.7, scans.shape[1], 9.0
beam_idx = np.arange(0, NB, 15)
angles = -FOV / 2 + beam_idx * FOV / (NB - 1)
TRAIL = 30                    # frames of trail (3 s)
frames = []
for k in range(0, len(poses), STEP):
    x, y, th = poses[k]
    im = base.copy()
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    # LiDAR fan
    scan = scans[min(k // 5, len(scans) - 1)][beam_idx]
    cx, cy = px(x, y)
    for a, r in zip(angles, np.minimum(scan, RMAX)):
        ex, ey = px(x + r * np.cos(th + a), y + r * np.sin(th + a))
        od.line([(cx, cy), (ex, ey)], fill=T["lidar"] + (60,), width=1 * SS)
        if r < RMAX:
            od.ellipse([ex - 2 * SS, ey - 2 * SS, ex + 2 * SS, ey + 2 * SS], fill=T["lidar"] + (220,))
    # Trail
    pts = [px(*poses[j][:2]) for j in range(max(0, k - TRAIL * STEP), k + 1, 2)]
    for i in range(1, len(pts)):
        alpha = int(40 + 200 * i / len(pts))
        od.line([pts[i - 1], pts[i]], fill=T["trail"] + (alpha,), width=3 * SS)
    im = Image.alpha_composite(im.convert("RGBA"), ov)
    # Car: glow + arrow
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - 16 * SS, cy - 16 * SS, cx + 16 * SS, cy + 16 * SS], fill=T["car"] + (140,))
    im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(7 * SS)))
    dd = ImageDraw.Draw(im)
    L, Wd = 14 * SS, 8 * SS
    ca, sa = np.cos(th), np.sin(th)
    tip = (cx + L * ca, cy - L * sa)
    bl = (cx - 0.6 * L * ca - Wd * sa, cy + 0.6 * L * sa - Wd * ca)
    br = (cx - 0.6 * L * ca + Wd * sa, cy + 0.6 * L * sa + Wd * ca)
    dd.polygon([tip, bl, br], fill=T["car"])
    # HUD
    tsec = k * 0.01
    dd.text((W * SS - 18 * SS, 16 * SS), f"t {tsec:5.1f} s   {speeds[k]:4.1f} m/s", font=f_hud, fill=T["muted"], anchor="ra")
    frames.append(im.convert("RGB").resize((W, H), Image.LANCZOS))

sample = [frames[i] for i in np.linspace(0, len(frames) - 1, 12).astype(int)]
sheet = Image.new("RGB", (W * 4, H * 3))
for i, f in enumerate(sample):
    sheet.paste(f, ((i % 4) * W, (i // 4) * H))
sw = ImageDraw.Draw(sheet)
for i, col in enumerate(T.values()):            # guarantee every theme colour is in the palette
    sw.rectangle([i * 60, 0, i * 60 + 59, 59], fill=col)
pal = sheet.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
durs = [40] * (len(q) - 1) + [1200]
q[0].save(OUT, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True, disposal=1)
print(f"{Path(OUT).name}: {len(q)} frames, {Path(OUT).stat().st_size // 1024} KB")
frames[len(frames) // 3].save(OUT.replace(".gif", "_preview.png"))
