"""Speed trace and time gap for the F1TENTH case study (light and dark SVG).

Two replayed final-evaluation laps from the same start (F1Tenth repo, scripts/record_laps.py):
speed against distance, and the running time gap, with a track map to place the distances.

Usage: python3 tools/f1tenth_telemetry.py <rl.npz> <baseline.npz> <centerline.csv> <track label> <rl label>
"""

import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "assets" / "f1tenth"
RL, BASE, CENTERLINE, TRACK, RL_LABEL = sys.argv[1:6]

THEMES = {
    "dark": {"surface": "#1f1d2e", "text": "#e0def4", "muted": "#908caa", "grid": "#2a2740", "axis": "#524f67",
             "band": "#393552", "rl": "#c4a7e7", "base": "#9ccfd8", "ahead": "#c4a7e7", "behind": "#9ccfd8"},
    "light": {"surface": "#fffaf3", "text": "#575279", "muted": "#797593", "grid": "#f2e9e1", "axis": "#cecacd",
              "band": "#f2e9e1", "rl": "#907aa9", "base": "#286983", "ahead": "#907aa9", "behind": "#286983"},
}
FONT = "font-family=\"'Space Grotesk', Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif\""
W, H = 760, 470

rl, bl = np.load(RL), np.load(BASE)
L = min(rl["progress"][-1], bl["progress"][-1])
d = np.arange(0.0, L, 0.5)


def at(arr, key):
    p = np.maximum.accumulate(arr["progress"])  # progress is net signed; make it monotone for interp
    return np.interp(d, p, arr[key])


v_rl, v_bl = at(rl, "speed"), at(bl, "speed")
gap = at(bl, "t") - at(rl, "t")  # seconds; positive = RL ahead at this distance
lap_rl, lap_bl = float(rl["lap_time_s"]), float(bl["lap_time_s"])

c = np.loadtxt(CENTERLINE, delimiter=",", comments="#")
xy, wr, wl = c[:, :2], c[:, 2], c[:, 3]


def chart(t):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-labelledby="t d" {FONT}>',
         f'<title id="t">Speed and time gap on {TRACK}: {RL_LABEL} vs Follow-the-Gap</title>',
         f'<desc id="d">{RL_LABEL} completes the lap in {lap_rl:.2f} s and Follow-the-Gap in {lap_bl:.2f} s, from the same start. '
         f'{RL_LABEL} stays close to the 8 m/s limit through the corners, while Follow-the-Gap slows for each one, so the gap grows corner by corner. '
         f'The largest gap in {RL_LABEL}\'s favour is {gap.max():.2f} s.</desc>',
         f'<rect width="{W}" height="{H}" rx="12" fill="{t["surface"]}"/>',
         f'<text x="24" y="36" font-size="17" font-weight="600" fill="{t["text"]}">'
         f"{TRACK}: TD3 barely brakes, Follow-the-Gap slows for every corner</text>",
         f'<text x="24" y="58" font-size="13" fill="{t["muted"]}">'
         f"One lap each from the same start: {RL_LABEL} {lap_rl:.2f} s, Follow-the-Gap {lap_bl:.2f} s</text>"]
    # Legend
    lx = 24
    for lab, col in ((RL_LABEL, t["rl"]), ("Follow-the-Gap (tuned)", t["base"])):
        o.append(f'<line x1="{lx}" y1="80" x2="{lx + 18}" y2="80" stroke="{col}" stroke-width="3" stroke-linecap="round"/>')
        o.append(f'<text x="{lx + 24}" y="84" font-size="12" fill="{t["text"]}">{lab}</text>')
        lx += 24 + len(lab) * 6.6 + 24

    # Track map (left), with distance markers along the RL car's path
    mx, my, mw, mh = 24, 104, 210, H - 104 - 30
    s = min(mw / np.ptp(xy[:, 0]), mh / np.ptp(xy[:, 1]))
    cxy = (xy.min(0) + xy.max(0)) / 2
    tf = lambda p: (mx + mw / 2 + (p[0] - cxy[0]) * s, my + mh / 2 - (p[1] - cxy[1]) * s)
    path = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in map(tf, xy)) + " Z"
    o.append(f'<path d="{path}" fill="none" stroke="{t["band"]}" stroke-width="{2.2 * s + 2:.1f}" stroke-linejoin="round"/>')
    o.append(f'<path d="{path}" fill="none" stroke="{t["axis"]}" stroke-width="1" stroke-linejoin="round"/>')
    p_rl = np.maximum.accumulate(rl["progress"])
    for k, dist in enumerate(range(0, int(L), 100)):
        j = int(np.searchsorted(p_rl, dist))
        x, y = tf((rl["x"][j], rl["y"][j]))
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{7 if dist else 5}" fill="{t["text"] if dist else t["surface"]}" '
                 f'stroke="{t["text"]}" stroke-width="1.5"/>')
        if dist:
            o.append(f'<text x="{x:.1f}" y="{y + 3.5:.1f}" font-size="9" font-weight="700" text-anchor="middle" '
                     f'fill="{t["surface"]}">{dist // 100}</text>')
    o.append(f'<text x="{mx}" y="{H - 14}" font-size="11" fill="{t["muted"]}">○ start · numbers: hundreds of metres</text>')

    # Plots (right)
    px0, pw = 290, W - 290 - 24
    X = lambda dist: px0 + pw * dist / L

    def plot(y0, h, series, lo, hi, ticks, unit, fmt, zero=None):
        Y = lambda v: y0 + h - h * (v - lo) / (hi - lo)
        for tk in ticks:
            o.append(f'<line x1="{px0}" y1="{Y(tk):.1f}" x2="{px0 + pw}" y2="{Y(tk):.1f}" stroke="{t["axis"] if tk == zero else t["grid"]}"/>')
            o.append(f'<text x="{px0 - 6}" y="{Y(tk) + 4:.1f}" font-size="11" text-anchor="end" fill="{t["muted"]}">{fmt.format(tk)}</text>')
        for dist in range(100, int(L), 100):
            o.append(f'<line x1="{X(dist):.1f}" y1="{y0}" x2="{X(dist):.1f}" y2="{y0 + h}" stroke="{t["grid"]}"/>')
        for vals, col, extra in series:
            pts = " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(d[::2], vals[::2]))
            o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.8" stroke-linejoin="round"{extra}/>')
        o.append(f'<text x="{px0}" y="{y0 - 8}" font-size="12" font-weight="600" fill="{t["text"]}">{unit}</text>')
        return Y

    plot(120, 170, [(v_bl, t["base"], ""), (v_rl, t["rl"], "")], 0, 8.5, [0, 2, 4, 6, 8], "Speed (m/s)", "{:.0f}")
    g_hi = max(0.4, float(np.ceil(gap.max() * 5) / 5))
    g_lo = min(-0.2, float(np.floor(gap.min() * 5) / 5))
    gt = [g for g in np.arange(g_lo, g_hi + 1e-9, 0.4 if g_hi - g_lo > 1.6 else 0.2)]
    Y = plot(330, 100, [(gap, t["ahead"], "")], g_lo, g_hi, [round(g, 1) for g in gt],
             f"Time gap (s): above zero, {RL_LABEL.split(' ')[0]} is ahead", "{:+.1f}", zero=0.0)
    for dist in range(0, int(L), 100):
        o.append(f'<text x="{X(dist):.1f}" y="{448}" font-size="11" text-anchor="middle" fill="{t["muted"]}">{dist} m</text>')
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    for name, theme in THEMES.items():
        (OUT / f"telemetry-{name}.svg").write_text(chart(theme))
    print(f"ok: RL {lap_rl:.2f} s, base {lap_bl:.2f} s, gap range {gap.min():+.2f}..{gap.max():+.2f} s, at-limit share RL {np.mean(v_rl > 7.9):.0%} base {np.mean(v_bl > 7.9):.0%}")
