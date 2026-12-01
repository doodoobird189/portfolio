"""Accuracy chart for the wumpus case study (light and dark SVG).

Data: Table 4 of the wumpus report (recomputed from results/ vs ground_truths/).
Run:  python3 tools/wumpus_chart.py
"""

from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets" / "wumpus"

ROWS = [  # label, forward-filter accuracy %, BP smoothing accuracy %
    ("1 · 5×5, 10 steps", 70.0, 100.0),
    ("2 · 20×20, 20 steps", 55.0, 85.0),
    ("3 · 10×20, unknown params", 65.0, 80.0),
    ("4 · 4×4, blocked cells", 92.0, 91.0),
    ("5 · 7×7, unknown + blocked", 85.5, 94.0),
]
THEMES = {
    "dark": {"surface": "#1f1d2e", "text": "#e0def4", "muted": "#908caa", "grid": "#2a2740",
             "axis": "#524f67", "bp": "#9f7ee0", "ff": "#eb6f92"},
    "light": {"surface": "#fffaf3", "text": "#575279", "muted": "#797593", "grid": "#f2e9e1",
              "axis": "#cecacd", "bp": "#7a5cc4", "ff": "#b4637a"},
}
FONT = "font-family=\"'Space Grotesk', Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif\""
W, H = 760, 400


def bar(x0, y, w, h, r=4):
    r = min(r, w, h / 2)
    return (f"M{x0:.1f},{y:.1f} H{x0 + w - r:.1f} Q{x0 + w:.1f},{y:.1f} {x0 + w:.1f},{y + r:.1f} "
            f"V{y + h - r:.1f} Q{x0 + w:.1f},{y + h:.1f} {x0 + w - r:.1f},{y + h:.1f} H{x0:.1f} Z")


def chart(t):
    desc = "; ".join(f"Dataset {lab}: forward filter {ff:g}%, smoothing {bp:g}%" for lab, ff, bp in ROWS)
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        f'aria-labelledby="t d" {FONT}>',
        "<title id=\"t\">Smoothing beats filtering on four of five datasets</title>",
        f"<desc id=\"d\">Tracking accuracy per dataset. {desc}.</desc>",
        f'<rect width="{W}" height="{H}" rx="12" fill="{t["surface"]}"/>',
        f'<text x="24" y="36" font-size="17" font-weight="600" fill="{t["text"]}">'
        "Smoothing beats filtering on four of five datasets</text>",
        f'<text x="24" y="58" font-size="13" fill="{t["muted"]}">'
        "Tracking accuracy: share of time steps where the estimate is exactly the true cell</text>",
    ]
    lx = 24
    for lab, col in (("Belief propagation (smoothing, all observations)", t["bp"]),
                     ("Forward filtering (online, past observations only)", t["ff"])):
        o.append(f'<rect x="{lx}" y="74" width="12" height="12" rx="3" fill="{col}"/>')
        o.append(f'<text x="{lx + 18}" y="84.5" font-size="12" fill="{t["text"]}">{lab}</text>')
        lx += 18 + len(lab) * 6.4 + 24

    x0, x1, top, bh, inner, gap = 262, W - 70, 112, 16, 3, 18
    sx = lambda v: x0 + (x1 - x0) * v / 100  # noqa: E731
    ybot = top + len(ROWS) * (2 * bh + inner + gap) - gap
    for g in (0, 25, 50, 75, 100):
        x = sx(g)
        o.append(f'<line x1="{x:.1f}" y1="{top - 6}" x2="{x:.1f}" y2="{ybot + 6}" '
                 f'stroke="{t["axis"] if g == 0 else t["grid"]}" stroke-width="1"/>')
        o.append(f'<text x="{x:.1f}" y="{ybot + 24}" font-size="11" fill="{t["muted"]}" '
                 f'text-anchor="middle">{g}%</text>')
    for i, (lab, ff, bp) in enumerate(ROWS):
        y = top + i * (2 * bh + inner + gap)
        o.append(f'<text x="{x0 - 12}" y="{y + bh + 5}" font-size="13" text-anchor="end" '
                 f'fill="{t["text"]}">Dataset {lab}</text>')
        for j, (val, col, name) in enumerate(((bp, t["bp"], "Smoothing"), (ff, t["ff"], "Filtering"))):
            yy = y + j * (bh + inner)
            o.append(f'<path d="{bar(x0, yy, sx(val) - x0, bh)}" fill="{col}">'
                     f'<title>Dataset {lab}, {name}: {val:g}%</title></path>')
            o.append(f'<text x="{sx(val) + 6:.1f}" y="{yy + bh - 3.5}" font-size="12" '
                     f'font-weight="{600 if j == 0 else 400}" fill="{t["text"]}">{val:g}%</text>')
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    for name, t in THEMES.items():
        (OUT / f"accuracy-{name}.svg").write_text(chart(t))
    print("ok")
