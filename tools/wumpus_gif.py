"""Animate the wumpus tracker on one dataset: detections, ground truth and the
belief-propagation estimate, frame by frame, in the site's Rosé Pine palette.

Usage:  python3 tools/wumpus_gif.py ~/projects/wumpus-tracker 2 [palette] [out.gif]
        palette: rosepine (default) or rosepine-light, for the site's dark and light themes;
                 kanagawa-dark or kanagawa-light, for the GitHub profile
Writes: assets/wumpus/tracker-dataset{N}-dark.gif (or -light) unless out.gif is given
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(sys.argv[1]).expanduser()
DS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
PALETTE = sys.argv[3] if len(sys.argv) > 3 else "rosepine"
OUT = Path(sys.argv[4]) if len(sys.argv) > 4 else (Path(__file__).resolve().parent.parent / "assets" / "wumpus"
                                                    / f"tracker-dataset{DS}-{'light' if PALETTE.endswith('light') else 'dark'}.gif")

# (BG, SURFACE, GRID, TEXT, MUTED, DETECT, TRUTH, EST, HIT)
PALETTES = {
    "rosepine": ("#191724", "#1f1d2e", "#2a2740", "#e0def4", "#908caa", "#eb6f92", "#9ccfd8", "#f6c177", "#c4a7e7"),
    "rosepine-light": ("#faf4ed", "#fffaf3", "#dfdad9", "#575279", "#797593", "#b4637a", "#56949f", "#ea9d34", "#907aa9"),
    "kanagawa-dark": ("#16161D", "#1F1F28", "#2A2A37", "#DCD7BA", "#727169", "#C34043", "#7E9CD8", "#E6C384", "#98BB6C"),
    "kanagawa-light": ("#E5DDB0", "#F2ECBC", "#D5CEA3", "#43436C", "#716E61", "#C84053", "#4D699B", "#DE9800", "#6F894E"),
}
BG, SURFACE, GRID, TEXT, MUTED, DETECT, TRUTH, EST, HIT = PALETTES[PALETTE]

FONT_DIR = Path.home() / ".local/share/fonts/JetBrainsMonoNerdFont"


def font(style, size):
    for name in (f"JetBrainsMonoNerdFontMono-{style}.ttf", "JetBrainsMonoNerdFontMono-Regular.ttf"):
        p = FONT_DIR / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", size)


def load_xy(p):
    return [tuple(map(int, line.split())) for line in open(p) if line.strip()]


def main():
    data_dir = REPO / "data" / f"dataset{DS}"
    frames_files = sorted(data_dir.glob("data_file*.txt"))
    truth = load_xy(REPO / "ground_truths" / f"dataset{DS}" / "wumpus_trajectory.txt")
    est = load_xy(REPO / "results" / f"dataset{DS}_bp.txt")
    T = min(len(frames_files), len(truth), len(est))
    grids = [[list(map(int, row.split())) for row in open(f) if row.strip()] for f in frames_files[:T]]
    N, M = len(grids[0]), len(grids[0][0])

    cell = max(14, min(26, 520 // max(N, M)))
    pad_l, pad_t, pad_b = 28, 92, 54
    W = max(pad_l * 2 + M * cell, 560)
    H = pad_t + N * cell + pad_b
    gx = (W - M * cell) // 2
    f_title, f_small = font("SemiBold", 17), font("Regular", 13)

    hits = 0
    frames = []
    for t in range(T):
        im = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([8, 8, W - 8, H - 8], radius=14, fill=SURFACE)
        n_det = sum(map(sum, grids[t]))
        hit = truth[t] == est[t]
        hits += hit
        d.text((gx, 24), f"t = {t:>2}   {n_det} detections", font=f_title, fill=TEXT)
        status = "tracker on target" if hit else "tracker one cell off" if abs(truth[t][0] - est[t][0]) + abs(truth[t][1] - est[t][1]) == 1 else "tracker off target"
        d.text((gx, 50), f"{status}  ·  {hits}/{t + 1} correct so far", font=f_small, fill=HIT if hit else MUTED)
        for r in range(N):
            for c in range(M):
                x0, y0 = gx + c * cell, pad_t + r * cell
                fill = DETECT if grids[t][r][c] else BG
                d.rectangle([x0, y0, x0 + cell - 1, y0 + cell - 1], fill=fill, outline=GRID)
        tx, ty = truth[t]
        cx, cy = gx + tx * cell + cell / 2, pad_t + ty * cell + cell / 2
        rr = cell * 0.30
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=TRUTH)
        ex, ey = est[t]
        ex0, ey0 = gx + ex * cell, pad_t + ey * cell
        d.rectangle([ex0 - 2, ey0 - 2, ex0 + cell + 1, ey0 + cell + 1], outline=EST, width=3)
        # Legend
        ly = pad_t + N * cell + 20
        lx = gx
        d.rectangle([lx, ly, lx + 12, ly + 12], fill=DETECT)
        d.text((lx + 18, ly - 2), "detection", font=f_small, fill=MUTED)
        lx += 18 + 9 * 8 + 22
        d.ellipse([lx, ly, lx + 12, ly + 12], fill=TRUTH)
        d.text((lx + 18, ly - 2), "true position", font=f_small, fill=MUTED)
        lx += 18 + 13 * 8 + 22
        d.rectangle([lx - 1, ly - 1, lx + 13, ly + 13], outline=EST, width=3)
        d.text((lx + 20, ly - 2), "tracker estimate", font=f_small, fill=MUTED)
        frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=32))

    durations = [700] * (T - 1) + [2200]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    print(f"{OUT.name}: {T} frames, {N}x{M}, {hits}/{T} correct, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
