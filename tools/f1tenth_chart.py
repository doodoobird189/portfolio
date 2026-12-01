"""Lap-time gap chart for the F1TENTH case study (light and dark SVG).

Data: Table 4.1 of the project report (single deterministic evaluation lap per
controller and track). Run:  python3 tools/f1tenth_chart.py
"""

from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets" / "f1tenth"

LAP_TIMES = {  # seconds, report Table 4.1
    "Brands Hatch": {"TD3": 47.93, "SAC": 47.84, "Pure Pursuit": 48.39, "Follow-the-Gap": 49.93},
    "Spielberg": {"TD3": 46.12, "SAC": 46.32, "Pure Pursuit": 46.52, "Follow-the-Gap": 48.48},
    "Nürburgring": {"TD3": 59.98, "SAC": 60.44, "Pure Pursuit": 61.25, "Follow-the-Gap": 63.36},
}
ALGOS = ["TD3", "SAC", "Pure Pursuit", "Follow-the-Gap"]
RL = {"TD3", "SAC"}

THEMES = {
    "dark": {"surface": "#1f1d2e", "text": "#e0def4", "muted": "#908caa", "grid": "#2a2740",
             "axis": "#524f67", "rl": "#9f7ee0", "classic": "#524f67"},
    "light": {"surface": "#fffaf3", "text": "#575279", "muted": "#797593", "grid": "#f2e9e1",
              "axis": "#cecacd", "rl": "#7a5cc4", "classic": "#cecacd"},
}
FONT = "font-family=\"'Space Grotesk', Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif\""
W, H = 760, 330


def bar(x0, y, w, h, r=4):
    if w <= 0:
        return ""
    r = min(r, w, h / 2)
    return (f"M{x0:.1f},{y:.1f} H{x0 + w - r:.1f} Q{x0 + w:.1f},{y:.1f} {x0 + w:.1f},{y + r:.1f} "
            f"V{y + h - r:.1f} Q{x0 + w:.1f},{y + h:.1f} {x0 + w - r:.1f},{y + h:.1f} H{x0:.1f} Z")


def chart(t):
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        f'aria-labelledby="t d" {FONT}>',
        "<title id=\"t\">Deep RL is fastest on every track, by a small margin</title>",
        "<desc id=\"d\">Lap time gap to the fastest controller per track. Brands Hatch: SAC fastest (47.84 s), "
        "TD3 +0.19%, Pure Pursuit +1.15%, Follow-the-Gap +4.37%. Spielberg: TD3 fastest (46.12 s), SAC +0.43%, "
        "Pure Pursuit +0.87%, Follow-the-Gap +5.12%. Nürburgring: TD3 fastest (59.98 s), SAC +0.77%, "
        "Pure Pursuit +2.12%, Follow-the-Gap +5.64%.</desc>",
        f'<rect width="{W}" height="{H}" rx="12" fill="{t["surface"]}"/>',
        f'<text x="24" y="36" font-size="17" font-weight="600" fill="{t["text"]}">'
        "Deep RL is fastest on every track, by a small margin</text>",
        f'<text x="24" y="58" font-size="13" fill="{t["muted"]}">'
        "Lap time gap to the fastest controller on each track, % (one evaluation lap each)</text>",
    ]
    # Legend
    lx = 24
    for lab, col in (("Deep RL", t["rl"]), ("Classical", t["classic"])):
        o.append(f'<rect x="{lx}" y="72" width="12" height="12" rx="3" fill="{col}"/>')
        o.append(f'<text x="{lx + 18}" y="82.5" font-size="12" fill="{t["text"]}">{lab}</text>')
        lx += 18 + len(lab) * 7 + 22

    label_w, gap, top, bh, bgap = 122, 22, 130, 24, 12
    pw = (W - 24 - label_w - 2 * gap - 16) / 3
    xmax = 7.0
    for i, a in enumerate(ALGOS):
        y = top + i * (bh + bgap)
        o.append(f'<text x="{24 + label_w - 10}" y="{y + bh / 2 + 4.5}" font-size="13" text-anchor="end" '
                 f'fill="{t["text"]}">{a}</text>')
    for p, (track, times) in enumerate(LAP_TIMES.items()):
        x0 = 24 + label_w + p * (pw + gap)
        best_algo = min(times, key=times.get)
        best = times[best_algo]
        o.append(f'<text x="{x0}" y="{top - 26}" font-size="13" font-weight="600" fill="{t["text"]}">{track}</text>')
        o.append(f'<text x="{x0}" y="{top - 10}" font-size="11" fill="{t["muted"]}">fastest {best:.2f} s</text>')
        ybot = top + 4 * (bh + bgap) - bgap
        for g in (0, 2, 4, 6):
            gx = x0 + pw * g / xmax
            o.append(f'<line x1="{gx:.1f}" y1="{top - 4}" x2="{gx:.1f}" y2="{ybot + 4}" '
                     f'stroke="{t["axis"] if g == 0 else t["grid"]}" stroke-width="1"/>')
            o.append(f'<text x="{gx:.1f}" y="{ybot + 22}" font-size="11" fill="{t["muted"]}" '
                     f'text-anchor="middle">{g}%</text>')
        for i, a in enumerate(ALGOS):
            y = top + i * (bh + bgap)
            pct = (times[a] / best - 1) * 100
            col = t["rl"] if a in RL else t["classic"]
            w = pw * pct / xmax
            if a == best_algo:
                o.append(f'<text x="{x0 + 8}" y="{y + bh / 2 + 4.5}" font-size="12" font-weight="600" '
                         f'fill="{t["text"]}">fastest</text>')
                o.append(f'<rect x="{x0}" y="{y}" width="3" height="{bh}" rx="1" fill="{col}"/>')
            else:
                o.append(f'<path d="{bar(x0, y, w, bh)}" fill="{col}"><title>{a}, {track}: {times[a]:.2f} s '
                         f'(+{pct:.2f}%)</title></path>')
                o.append(f'<text x="{x0 + w + 6:.1f}" y="{y + bh / 2 + 4.5}" font-size="12" '
                         f'fill="{t["text"]}">+{pct:.1f}%</text>')
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    for name, t in THEMES.items():
        (OUT / f"lap-gap-{name}.svg").write_text(chart(t))
    print("ok")
