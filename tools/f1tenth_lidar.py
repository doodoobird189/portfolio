"""'What the agent sees' figure for the F1TENTH case study (light and dark SVG).

One LiDAR frame from a replayed final-evaluation episode (F1Tenth repo, scripts/record_laps.py),
drawn in the car's frame: the raw 1,080-beam scan, and the 108 min-pooled sectors (clipped at
10 m) that are the policy's only view of the track.

Usage: python3 tools/f1tenth_lidar.py <replay.npz> <centerline.csv> [progress_m]
"""

import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "assets" / "f1tenth"
REPLAY, CENTERLINE = sys.argv[1], sys.argv[2]
AT_PROGRESS = float(sys.argv[3]) if len(sys.argv) > 3 else 80.0
BEAMS, FOV, BLOCKS, MAX_RANGE = 1080, 4.7, 108, 10.0  # env: observation.py and the run's EnvConfig

THEMES = {
    "dark": {"surface": "#1f1d2e", "text": "#e0def4", "muted": "#908caa", "track": "#2a273f",
             "edge": "#56526e", "ray": "#9ccfd8", "sector": "#c4a7e7", "car": "#f6c177"},
    "light": {"surface": "#fffaf3", "text": "#575279", "muted": "#797593", "track": "#f2e9e1",
              "edge": "#cecacd", "ray": "#56949f", "sector": "#907aa9", "car": "#ea9d34"},
}
FONT = "font-family=\"'Space Grotesk', Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif\""
W, H = 760, 440
PANEL, SCALE = 340, 15.0  # panel size (px), px per metre

d = np.load(REPLAY)
i = int(np.searchsorted(d["progress"], AT_PROGRESS))
x0, y0, yaw = float(d["x"][i]), float(d["y"][i]), float(d["yaw"][i])
scan = d["scan"][i].astype(float)
angles = -FOV / 2 + np.arange(BEAMS) * FOV / (BEAMS - 1)
pooled = np.clip(np.where(np.isfinite(scan), scan, MAX_RANGE), 0, MAX_RANGE).reshape(BLOCKS, -1).min(1)
edges = angles.reshape(BLOCKS, -1)[:, [0, -1]]

c = np.loadtxt(CENTERLINE, delimiter=",", comments="#")
xy, wr, wl = c[:, :2], c[:, 2], c[:, 3]
tg = np.gradient(np.vstack([xy, xy[:1]]), axis=0)[:-1]; tg /= np.linalg.norm(tg, axis=1, keepdims=True)
nrm = np.stack([-tg[:, 1], tg[:, 0]], 1)


def to_car(p):
    """World -> car frame: x forward, y left."""
    q = p - [x0, y0]
    ca, sa = np.cos(-yaw), np.sin(-yaw)
    return np.column_stack([q[:, 0] * ca - q[:, 1] * sa, q[:, 0] * sa + q[:, 1] * ca])


def panel_px(ox, oy):
    """Car frame (m) -> panel pixels: car at bottom centre, facing up."""
    cx, cy = ox + PANEL / 2, oy + PANEL - 70
    return lambda f, l: (cx - l * SCALE, cy - f * SCALE)


def track_paths(tf):
    out = []
    for side in (xy + nrm * wl[:, None], xy - nrm * wr[:, None]):
        p = to_car(side)
        keep = np.linalg.norm(p, axis=1) < 16
        segs, cur = [], []
        for ok, (f, l) in zip(keep, p):
            if ok:
                cur.append(tf(f, l))
            elif cur:
                segs.append(cur); cur = []
        if cur:
            segs.append(cur)
        out += ["M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in s) for s in segs if len(s) > 1]
    return out


def chart(t):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-labelledby="t d" {FONT}>',
         "<title id=\"t\">What the agent sees: 1,080 LiDAR beams, pooled into 108 sectors</title>",
         "<desc id=\"d\">One LiDAR frame from a TD3 lap of Yas Marina, shortly before the hairpin where it crashed, drawn from the car's "
         "point of view. Left: the raw scan of 1,080 beams over 270 degrees. Right: the 108 sectors the policy receives, "
         "each the nearest reading in its sector, capped at 10 metres.</desc>",
         f'<rect width="{W}" height="{H}" rx="12" fill="{t["surface"]}"/>',
         f'<text x="24" y="36" font-size="17" font-weight="600" fill="{t["text"]}">'
         "What the agent sees: no map, no position, just this</text>",
         f'<text x="24" y="58" font-size="13" fill="{t["muted"]}">'
         f"One LiDAR frame from TD3's Yas Marina lap at {d['speed'][i]:.1f} m/s, {d['progress'][-1] - d['progress'][i]:.0f} m before the hairpin where it crashed</text>"]
    for k, (title, sub) in enumerate((("1,080 raw beams", "270° field of view, read 20 times a second"),
                                      ("108 sectors: the policy's input", "nearest reading per sector, capped at 10 m"))):
        ox, oy = 24 + k * (PANEL + 32), 76
        tf = panel_px(ox, oy)
        o.append(f'<clipPath id="p{k}"><rect x="{ox}" y="{oy}" width="{PANEL}" height="{PANEL}" rx="10"/></clipPath>')
        o.append(f'<g clip-path="url(#p{k})">')
        o.append(f'<rect x="{ox}" y="{oy}" width="{PANEL}" height="{PANEL}" fill="{t["track"]}" opacity="0.5"/>')
        for pth in track_paths(tf):
            o.append(f'<path d="{pth}" fill="none" stroke="{t["edge"]}" stroke-width="2"/>')
        cx, cy = tf(0, 0)
        if k == 0:
            for a, r in zip(angles[::2], np.minimum(scan[::2], 30)):
                ex, ey = tf(r * np.cos(a), r * np.sin(a))
                o.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{t["ray"]}" '
                         'stroke-width="0.6" opacity="0.35"/>')
            for a, r in zip(angles, scan):
                ex, ey = tf(r * np.cos(a), r * np.sin(a))
                o.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="1.1" fill="{t["ray"]}"/>')
        else:
            for (a0, a1), r in zip(edges, pooled):
                p0, p1 = tf(r * np.cos(a0), r * np.sin(a0)), tf(r * np.cos(a1), r * np.sin(a1))
                capped = r >= MAX_RANGE - 1e-6
                o.append(f'<path d="M{cx:.1f},{cy:.1f} L{p0[0]:.1f},{p0[1]:.1f} L{p1[0]:.1f},{p1[1]:.1f} Z" '
                         f'fill="{t["sector"]}" fill-opacity="{0.22 if capped else 0.7}" stroke="{t["surface"]}" stroke-width="0.4"/>')
            rx, ry = tf(0, 0)
            o.append(f'<circle cx="{rx:.1f}" cy="{ry:.1f}" r="{MAX_RANGE * SCALE:.1f}" fill="none" stroke="{t["muted"]}" '
                     'stroke-width="1" stroke-dasharray="3 4"/>')
            lx, ly = tf(MAX_RANGE * 0.72, -MAX_RANGE * 0.72)
            o.append(f'<text x="{lx + 4:.1f}" y="{ly:.1f}" font-size="11" fill="{t["muted"]}">10 m cap</text>')
        o.append(f'<path d="M{cx:.1f},{cy - 9:.1f} L{cx - 5.5:.1f},{cy + 6:.1f} L{cx + 5.5:.1f},{cy + 6:.1f} Z" fill="{t["car"]}"/>')
        o.append("</g>")
        o.append(f'<rect x="{ox}" y="{oy}" width="{PANEL}" height="{PANEL}" rx="10" fill="none" stroke="{t["edge"]}"/>')
        o.append(f'<text x="{ox + 14}" y="{oy + 24}" font-size="14" font-weight="600" fill="{t["text"]}">{title}</text>')
        o.append(f'<text x="{ox + 14}" y="{oy + 42}" font-size="11.5" fill="{t["muted"]}">{sub}</text>')
    o.append(f'<text x="24" y="{H - 10}" font-size="11" fill="{t["muted"]}">Grey lines: the track edges, for reference only. '
             "The agent never sees them, only the LiDAR, plus its speed, yaw rate and last two actions.</text>")
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    for name, theme in THEMES.items():
        (OUT / f"lidar-{name}.svg").write_text(chart(theme))
    print("ok", f"frame t={d['t'][i]:.2f}s progress={d['progress'][i]:.1f}m")
