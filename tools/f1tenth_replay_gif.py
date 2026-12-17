"""Replay GIF for the F1TENTH case study: one or more cars from the same start, whole track, 16:9.

Input: replays written by the F1Tenth repo's scripts/record_laps.py, which refuses to save a
replay unless it reproduces the logged final-evaluation episode. So the GIF shows real episodes
from the reported results, not re-runs.

Each car is drawn until it completes its lap (then parked at the line with its lap time) or
crashes (then marked with an X). The clip ends when every car is done, or ``--after-crash``
seconds after the first crash.

Usage:
    python3 tools/f1tenth_replay_gif.py <centerline.csv> <out.gif> [dark|light] \
        --car td3.npz "TD3 · seed 1" rl --car ftg.npz "Follow-the-Gap (tuned)" base \
        [--title ...] [--speedup 2] [--after-crash 2.5] [--crash-label "TD3 crashes at corner A"] \
        [--rotate auto|DEGREES] [--lidar 0]
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("centerline"); ap.add_argument("out")
ap.add_argument("theme", nargs="?", default="dark")
ap.add_argument("--car", nargs=3, action="append", required=True, metavar=("NPZ", "LABEL", "COLOUR"),
                help="colour is one of: rl, base, alt")
ap.add_argument("--title", default="")
ap.add_argument("--speedup", type=int, default=2, help="sim time per frame = 0.05 s x speedup (frames are 50 ms)")
ap.add_argument("--after-crash", type=float, default=None, help="end this many seconds after the first crash")
ap.add_argument("--crash-label", default="crashed")
ap.add_argument("--rotate", default="auto", help="'auto' (whichever fits 16:9 larger) or degrees")
ap.add_argument("--lidar", type=int, default=None, help="index of the car whose 108 LiDAR sectors to draw")
args = ap.parse_args()

T = {"dark": dict(bg=(25, 23, 36), surface=(42, 39, 63), edge=(82, 79, 103), text=(224, 222, 244), muted=(144, 140, 170),
                  rl=(196, 167, 231), base=(156, 207, 216), alt=(246, 193, 119), crash=(235, 111, 146)),
     "light": dict(bg=(250, 244, 237), surface=(242, 233, 225), edge=(206, 202, 205), text=(87, 82, 121), muted=(121, 117, 147),
                   rl=(144, 122, 169), base=(40, 105, 131), alt=(234, 157, 52), crash=(180, 99, 122)),
     # Kanagawa, for the GitHub profile: TD3 crystal blue, Follow-the-Gap carp gold, SAC sakura, crash seal red
     "kanagawa-dark": dict(bg=(31, 31, 40), surface=(42, 42, 55), edge=(84, 84, 109), text=(220, 215, 186), muted=(114, 113, 105),
                           rl=(126, 156, 216), base=(230, 195, 132), alt=(210, 126, 153), crash=(195, 64, 67)),
     "kanagawa-light": dict(bg=(242, 236, 188), surface=(229, 221, 176), edge=(201, 195, 160), text=(67, 67, 108), muted=(113, 110, 97),
                            rl=(77, 105, 155), base=(222, 152, 0), alt=(179, 91, 121), crash=(200, 64, 83))}[args.theme]
W, H, SS = 800, 450, 2  # 16:9, the home-page card's aspect ratio
DT = 0.05  # decision period of the recordings (20 Hz)

cars = []
for path, label, colour in args.car:
    d = dict(np.load(path))
    cars.append({"d": d, "label": label, "col": T[colour], "outcome": str(d["outcome"]),
                 "lap": float(d["lap_time_s"]), "end": float(d["t"][-1])})

c = np.loadtxt(args.centerline, delimiter=",", comments="#")
xy0, wr, wl = c[:, :2], c[:, 2], c[:, 3]
top_pad, bottom_pad = 66, 26


def fit_scale(pts):
    lo, hi = pts.min(0) - 3, pts.max(0) + 3
    return min((W - 32) / (hi[0] - lo[0]), (H - top_pad - bottom_pad) / (hi[1] - lo[1])), lo, hi


def rot(deg):
    r = np.radians(deg)
    return lambda x, y: (x * np.cos(r) - y * np.sin(r), x * np.sin(r) + y * np.cos(r))


# The simulator has no "north": rotate so the track fills the 16:9 frame.
ROT = (max((0.0, -90.0), key=lambda deg: fit_scale(np.column_stack(rot(deg)(xy0[:, 0], xy0[:, 1])))[0])
       if args.rotate == "auto" else float(args.rotate))
rotate = rot(ROT)
for car_ in cars:
    car_["d"]["x"], car_["d"]["y"] = rotate(car_["d"]["x"], car_["d"]["y"])
    car_["d"]["yaw"] = car_["d"]["yaw"] + np.radians(ROT)
xy = np.column_stack(rotate(xy0[:, 0], xy0[:, 1]))
t = np.gradient(np.vstack([xy, xy[:1]]), axis=0)[:-1]; t /= np.linalg.norm(t, axis=1, keepdims=True)
n = np.stack([-t[:, 1], t[:, 0]], 1)
left, right = xy + n * wl[:, None], xy - n * wr[:, None]
s, lo, hi = fit_scale(np.vstack([left, right]))
cx0, cy0 = (lo + hi) / 2


def px(x, y):
    return ((W / 2 + (x - cx0) * s) * SS, (top_pad + (H - top_pad - bottom_pad) / 2 - (y - cy0) * s) * SS)


crash_ends = [cr["end"] for cr in cars if cr["outcome"] == "crashed"]
t_end = max(cr["end"] for cr in cars)
if crash_ends and args.after_crash is not None:
    t_end = min(t_end, min(crash_ends) + args.after_crash)

font_dir = Path.home() / ".local/share/fonts/JetBrainsMonoNerdFont"


def font(style, size):
    f = font_dir / f"JetBrainsMonoNerdFontMono-{style}.ttf"
    return ImageFont.truetype(str(f if f.exists() else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"), size)


f_lab, f_hud, f_small, f_big = font("SemiBold", 19 * SS), font("Regular", 16 * SS), font("Regular", 12 * SS), font("SemiBold", 17 * SS)

base = Image.new("RGB", (W * SS, H * SS), T["bg"])
bd = ImageDraw.Draw(base)
L_px, R_px = [px(*p) for p in left], [px(*p) for p in right]
for i in range(len(xy)):
    j = (i + 1) % len(xy)
    bd.polygon([L_px[i], L_px[j], R_px[j], R_px[i]], fill=T["surface"])
bd.line(L_px + L_px[:1], fill=T["edge"], width=2 * SS); bd.line(R_px + R_px[:1], fill=T["edge"], width=2 * SS)
# Start (and, for a full lap, finish) line across the track at the first car's spawn point
d0 = cars[0]["d"]
th0 = d0["yaw"][0]
nx, ny = -np.sin(th0), np.cos(th0)
bd.line([px(d0["x"][0] + 1.3 * nx, d0["y"][0] + 1.3 * ny), px(d0["x"][0] - 1.3 * nx, d0["y"][0] - 1.3 * ny)], fill=T["text"], width=3 * SS)
bd.text((18 * SS, 14 * SS), args.title, font=f_lab, fill=T["text"])
bd.text((W * SS - 18 * SS, H * SS - 12 * SS), "F1TENTH Gym · replay of final-evaluation episodes", font=f_small, fill=T["muted"], anchor="rb")

FOV, NB, RMAX = 4.7, d0["scan"].shape[1], 9.0
blocks = NB // 10  # the policy sees 108 min-pooled sectors; draw one ray per sector
sector_angles = (-FOV / 2 + np.arange(NB) * FOV / (NB - 1)).reshape(blocks, -1).mean(1)


def draw_car(im, x, y, th, col):
    cx, cy = px(x, y)
    g = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    glow_alpha = 45 if args.theme.endswith("light") else 120  # a strong glow reads as a smudge on a light page
    gd.ellipse([cx - 14 * SS, cy - 14 * SS, cx + 14 * SS, cy + 14 * SS], fill=col + (glow_alpha,))
    im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(6 * SS)))
    d = ImageDraw.Draw(im)
    Lc, Wd = 16 * SS, 9 * SS
    ca, sa = np.cos(th), np.sin(th)
    d.polygon([(cx + Lc * ca, cy - Lc * sa), (cx - 0.6 * Lc * ca - Wd * sa, cy + 0.6 * Lc * sa - Wd * ca),
               (cx - 0.6 * Lc * ca + Wd * sa, cy + 0.6 * Lc * sa + Wd * ca)], fill=col)
    return im


frames = []
times = np.arange(DT, t_end + 1e-9, DT * args.speedup)
if times[-1] < t_end - 1e-9:
    times = np.append(times, t_end)
for tk in times:
    im = base.copy().convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for cr in cars:
        d = cr["d"]
        cr["k"] = min(int(np.searchsorted(d["t"], tk - 1e-9)), len(d["t"]) - 1)
        cr["done"] = tk >= cr["end"] - 1e-9
        tr = [px(d["x"][j], d["y"][j]) for j in range(max(0, cr["k"] - 60), cr["k"] + 1)]
        for i in range(1, len(tr)):
            od.line([tr[i - 1], tr[i]], fill=cr["col"] + (int(40 + 180 * i / len(tr)),), width=3 * SS)
    if args.lidar is not None and not cars[args.lidar]["done"]:
        cr = cars[args.lidar]; d = cr["d"]; k = cr["k"]
        scan = np.minimum(d["scan"][k].astype(float).reshape(blocks, -1).min(1), RMAX)
        cx, cy = px(d["x"][k], d["y"][k])
        for a, r in zip(sector_angles, scan):
            ex, ey = px(d["x"][k] + r * np.cos(d["yaw"][k] + a), d["y"][k] + r * np.sin(d["yaw"][k] + a))
            od.line([(cx, cy), (ex, ey)], fill=cr["col"] + (75,), width=1 * SS)
    im = Image.alpha_composite(im, ov)
    for cr in reversed(cars):  # first car drawn on top
        d = cr["d"]; k = cr["k"]
        if cr["done"] and cr["outcome"] == "crashed":
            dd = ImageDraw.Draw(im)
            cx, cy = px(d["x"][-1], d["y"][-1])
            for a in (45, 135):
                r = 9 * SS; ca, sa = np.cos(np.radians(a)), np.sin(np.radians(a))
                dd.line([(cx - r * ca, cy - r * sa), (cx + r * ca, cy + r * sa)], fill=T["crash"], width=4 * SS)
            label = f"{args.crash_label} · {cr['end']:.1f} s"
            tw = dd.textlength(label, font=f_big)
            tx = cx + 16 * SS if cx + 16 * SS + tw < (W - 12) * SS else cx - 16 * SS - tw
            dd.text((tx, cy - 10 * SS), label, font=f_big, fill=T["crash"])
        else:
            im = draw_car(im, d["x"][k], d["y"][k], d["yaw"][k], cr["col"])
    dd = ImageDraw.Draw(im)
    lx, ly = 18 * SS, 40 * SS
    for cr in cars:
        d = cr["d"]
        if cr["done"]:
            status = "  crashed" if cr["outcome"] == "crashed" else f"  lap {cr['lap']:.2f} s"
        else:
            status = f"  {d['speed'][cr['k']]:3.1f} m/s"
        text = cr["label"] + status
        dd.ellipse([lx, ly + 5 * SS, lx + 11 * SS, ly + 16 * SS], fill=cr["col"])
        dd.text((lx + 18 * SS, ly), text, font=f_hud, fill=T["text"])
        lx += 18 * SS + dd.textlength(text, font=f_hud) + 28 * SS
    dd.text((W * SS - 18 * SS, 16 * SS), f"t {tk:4.1f} s · {args.speedup}×", font=f_hud, fill=T["muted"], anchor="ra")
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
durs = [50] * (len(q) - 1) + [3000]
q[0].save(args.out, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True, disposal=1)
print(f"{Path(args.out).name}: {len(q)} frames, {Path(args.out).stat().st_size // 1024} KB, rotate {ROT:g}°")
frames[-1].save(str(args.out).replace(".gif", "_last.png"))
frames[len(frames) // 2].save(str(args.out).replace(".gif", "_mid.png"))
