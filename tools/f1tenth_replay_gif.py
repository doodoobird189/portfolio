"""Two-car replay GIF for the F1TENTH case study: TD3 vs Follow-the-Gap from the same start.

Input: replays written by the F1Tenth repo's scripts/record_laps.py, which refuses to save a
replay unless it reproduces the logged final-evaluation episode. So the GIF shows a real
episode from the reported results, not a re-run.

Usage:
    python3 tools/f1tenth_replay_gif.py <rl.npz> <baseline.npz> <centerline.csv> <out.gif> \
        [dark|light] [--rl-label "TD3 · seed 1"] [--extra 2.5]
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("rl"); ap.add_argument("baseline"); ap.add_argument("centerline"); ap.add_argument("out")
ap.add_argument("theme", nargs="?", default="dark")
ap.add_argument("--rl-label", default="TD3 · seed 1")
ap.add_argument("--base-label", default="Follow-the-Gap (tuned)")
ap.add_argument("--title", default="Yas Marina · same start, same sensor noise")
ap.add_argument("--extra", type=float, default=2.5, help="seconds to keep going after the RL crash")
ap.add_argument("--rotate", type=float, default=-90.0, help="degrees; -90 lays Yas Marina landscape")
ap.add_argument("--crash-label", default="TD3 crashes at corner A")
args = ap.parse_args()

rl, bl = dict(np.load(args.rl)), dict(np.load(args.baseline))
ROT = np.radians(args.rotate)  # the simulator has no "north"; rotate so the track fits a 16:9 frame


def rotate(x, y):
    return x * np.cos(ROT) - y * np.sin(ROT), x * np.sin(ROT) + y * np.cos(ROT)


for arr in (rl, bl):
    arr["x"], arr["y"] = rotate(arr["x"], arr["y"])
    arr["yaw"] = arr["yaw"] + ROT
T = {"dark": dict(bg=(25, 23, 36), surface=(42, 39, 63), edge=(82, 79, 103), text=(224, 222, 244), muted=(144, 140, 170),
                  rl=(196, 167, 231), base=(156, 207, 216), crash=(235, 111, 146)),
     "light": dict(bg=(250, 244, 237), surface=(242, 233, 225), edge=(206, 202, 205), text=(87, 82, 121), muted=(121, 117, 147),
                   rl=(144, 122, 169), base=(40, 105, 131), crash=(180, 99, 122))}[args.theme]

W, H, SS = 800, 450, 2  # 16:9, the home-page card's aspect ratio
c = np.loadtxt(args.centerline, delimiter=",", comments="#")
xy, wr, wl = np.column_stack(rotate(c[:, 0], c[:, 1])), c[:, 2], c[:, 3]
t = np.gradient(np.vstack([xy, xy[:1]]), axis=0)[:-1]; t /= np.linalg.norm(t, axis=1, keepdims=True)
n = np.stack([-t[:, 1], t[:, 0]], 1)
left, right = xy + n * wl[:, None], xy - n * wr[:, None]

crashed = str(rl["outcome"]) == "crashed"
t_end = float(rl["t"][-1]) + (args.extra if crashed else 0.0)
k_bl = int(np.searchsorted(bl["t"], t_end))
# Camera: the whole track, so nothing runs off the frame.
pts = np.vstack([left, right])
lo, hi = pts.min(0) - 3, pts.max(0) + 3
top_pad, bottom_pad = 66, 26
s = min((W - 32) / (hi[0] - lo[0]), (H - top_pad - bottom_pad) / (hi[1] - lo[1]))
cx0, cy0 = (lo + hi) / 2


def px(x, y):
    return ((W / 2 + (x - cx0) * s) * SS, (top_pad + (H - top_pad - bottom_pad) / 2 - (y - cy0) * s) * SS)


font_dir = Path.home() / ".local/share/fonts/JetBrainsMonoNerdFont"


def font(style, size):
    f = font_dir / f"JetBrainsMonoNerdFontMono-{style}.ttf"
    return ImageFont.truetype(str(f if f.exists() else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"), size)


f_lab, f_hud, f_small, f_big = font("SemiBold", 19 * SS), font("Regular", 16 * SS), font("Regular", 12 * SS), font("SemiBold", 17 * SS)

base = Image.new("RGB", (W * SS, H * SS), T["bg"])
bd = ImageDraw.Draw(base)
# Track as quads between the two edges (robust when the view crops the track)
L_px, R_px = [px(*p) for p in left], [px(*p) for p in right]
for i in range(len(xy)):
    j = (i + 1) % len(xy)
    bd.polygon([L_px[i], L_px[j], R_px[j], R_px[i]], fill=T["surface"])
bd.line(L_px + L_px[:1], fill=T["edge"], width=2 * SS); bd.line(R_px + R_px[:1], fill=T["edge"], width=2 * SS)
bd.text((18 * SS, 14 * SS), args.title, font=f_lab, fill=T["text"])
bd.text((W * SS - 18 * SS, H * SS - 12 * SS), "F1TENTH Gym · replay of a final-evaluation episode", font=f_small, fill=T["muted"], anchor="rb")

FOV, NB, RMAX = 4.7, rl["scan"].shape[1], 9.0
blocks = NB // 10  # the policy sees 108 min-pooled sectors; draw one ray per sector
sector_angles = (-FOV / 2 + np.arange(NB) * FOV / (NB - 1)).reshape(blocks, -1).mean(1)


def car(im, x, y, th, col, glow_col):
    cx, cy = px(x, y)
    g = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    glow_alpha = 120 if args.theme == "dark" else 45  # a strong glow reads as a smudge on a light page
    gd.ellipse([cx - 14 * SS, cy - 14 * SS, cx + 14 * SS, cy + 14 * SS], fill=glow_col + (glow_alpha,))
    im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(6 * SS)))
    d = ImageDraw.Draw(im)
    L, Wd = 16 * SS, 9 * SS
    ca, sa = np.cos(th), np.sin(th)
    d.polygon([(cx + L * ca, cy - L * sa), (cx - 0.6 * L * ca - Wd * sa, cy + 0.6 * L * sa - Wd * ca),
               (cx - 0.6 * L * ca + Wd * sa, cy + 0.6 * L * sa + Wd * ca)], fill=col)
    return im


STEP = 2  # decisions per frame: 0.1 s of sim per 50 ms frame = 2x real time
frames = []
n_rl = len(rl["t"])
for k in range(0, k_bl + 1, STEP):
    tk = float(bl["t"][min(k, len(bl["t"]) - 1)])
    kr = min(k, n_rl - 1)
    rl_done = crashed and k >= n_rl - 1
    im = base.copy().convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    # Trails
    for arr, col, kk in ((bl, T["base"], min(k, len(bl["t"]) - 1)), (rl, T["rl"], kr)):
        tr = [px(arr["x"][j], arr["y"][j]) for j in range(max(0, kk - 60), kk + 1)]
        for i in range(1, len(tr)):
            od.line([tr[i - 1], tr[i]], fill=col + (int(40 + 180 * i / len(tr)),), width=3 * SS)
    # RL LiDAR, as the policy sees it (108 min-pooled sectors), until the crash
    if not rl_done:
        x, y, th = rl["x"][kr], rl["y"][kr], rl["yaw"][kr]
        scan = np.minimum(rl["scan"][kr].astype(float).reshape(blocks, -1).min(1), RMAX)
        cx, cy = px(x, y)
        for a, r in zip(sector_angles, scan):
            ex, ey = px(x + r * np.cos(th + a), y + r * np.sin(th + a))
            od.line([(cx, cy), (ex, ey)], fill=T["rl"] + (75,), width=1 * SS)
    im = Image.alpha_composite(im, ov)
    im = car(im, bl["x"][min(k, len(bl["t"]) - 1)], bl["y"][min(k, len(bl["t"]) - 1)], bl["yaw"][min(k, len(bl["t"]) - 1)], T["base"], T["base"])
    if rl_done:
        d = ImageDraw.Draw(im)
        cx, cy = px(rl["x"][-1], rl["y"][-1])
        for a in (45, 135):
            r = 9 * SS; ca, sa = np.cos(np.radians(a)), np.sin(np.radians(a))
            d.line([(cx - r * ca, cy - r * sa), (cx + r * ca, cy + r * sa)], fill=T["crash"], width=4 * SS)
        label = f"{args.crash_label} · {rl['t'][-1]:.1f} s"
        tw = d.textlength(label, font=f_big)
        tx = cx + 16 * SS if cx + 16 * SS + tw < (W - 12) * SS else cx - 16 * SS - tw
        d.text((tx, cy - 10 * SS), label, font=f_big, fill=T["crash"])
    else:
        im = car(im, rl["x"][kr], rl["y"][kr], rl["yaw"][kr], T["rl"], T["rl"])
    d = ImageDraw.Draw(im)
    # Legend + HUD
    lx, ly = 18 * SS, 40 * SS
    for lab, col, sp in ((args.rl_label, T["rl"], None if rl_done else rl["speed"][kr]), (args.base_label, T["base"], bl["speed"][min(k, len(bl["t"]) - 1)])):
        d.ellipse([lx, ly + 5 * SS, lx + 11 * SS, ly + 16 * SS], fill=col)
        text = lab + (" · crashed" if sp is None else f"  {sp:3.1f} m/s")
        d.text((lx + 18 * SS, ly), text, font=f_hud, fill=T["text"])
        lx += 18 * SS + d.textlength(text, font=f_hud) + 28 * SS
    d.text((W * SS - 18 * SS, 16 * SS), f"t {tk:4.1f} s · 2×", font=f_hud, fill=T["muted"], anchor="ra")
    frames.append(im.convert("RGB").resize((W, H), Image.LANCZOS))

sample = [frames[i] for i in np.linspace(0, len(frames) - 1, 12).astype(int)]
sheet = Image.new("RGB", (W * 4, H * 3))
for i, f in enumerate(sample):
    sheet.paste(f, ((i % 4) * W, (i // 4) * H))
sw = ImageDraw.Draw(sheet)
for i, col in enumerate(T.values()):  # guarantee every theme colour is in the palette
    sw.rectangle([i * 60, 0, i * 60 + 59, 59], fill=col)
pal = sheet.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
durs = [50] * (len(q) - 1) + [2500]
q[0].save(args.out, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True, disposal=1)
print(f"{Path(args.out).name}: {len(q)} frames, {Path(args.out).stat().st_size // 1024} KB")
frames[-1].save(str(args.out).replace(".gif", "_last.png"))
frames[len(frames) // 2].save(str(args.out).replace(".gif", "_mid.png"))
