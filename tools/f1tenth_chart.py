"""Completion-rate chart for the F1TENTH case study (light and dark SVG).

Data: the F1Tenth repo's final held-out evaluation, read directly from its episode log
(results/final/main/episodes.jsonl), so the chart cannot drift from the published report.

Run:  python3 tools/f1tenth_chart.py [path/to/episodes.jsonl]
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

OUT = Path(__file__).resolve().parent.parent / "assets" / "f1tenth"
DEFAULT_EPISODES = Path.home() / "projects/F1Tenth/results/final/main/episodes.jsonl"

TRACKS = [("BrandsHatch", "Brands Hatch"), ("Nuerburgring", "Nürburgring"),
          ("Spielberg", "Spielberg"), ("YasMarina", "Yas Marina")]
CONTROLLERS = [("td3", "TD3"), ("sac", "SAC"),
               ("follow_the_gap", "Follow-the-Gap"), ("pure_pursuit", "Pure Pursuit")]
RL = {"td3", "sac"}

THEMES = {
    "dark": {"surface": "#1f1d2e", "text": "#e0def4", "muted": "#908caa", "grid": "#2a2740",
             "axis": "#524f67", "rl": "#9f7ee0", "classic": "#6e6a86", "trough": "#26233a"},
    "light": {"surface": "#fffaf3", "text": "#575279", "muted": "#797593", "grid": "#f2e9e1",
              "axis": "#cecacd", "rl": "#7a5cc4", "classic": "#9893a5", "trough": "#f2e9e1"},
}
FONT = "font-family=\"'Space Grotesk', Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif\""
W, H = 760, 300
TITLE = "Tuned Follow-the-Gap finished every lap; the RL agents broke down on Yas Marina"
SUBTITLE = "Share of laps completed on each unseen test track (RL: 5 seeds × 10 starts; baselines: 10 starts)"


def summarise(path: Path) -> dict[tuple[str, str], dict[str, float]]:
    """Per (controller, track): completion rate, and mean lap time as the report computes it
    (mean over runs of each run's mean completed lap)."""
    runs: dict[tuple[str, str], dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for line in path.read_text().splitlines():
        r = json.loads(line)
        runs[(r["family"], r["track"])][r.get("seed") or 0].append(r)
    out = {}
    for key, by_seed in runs.items():
        eps = [e for v in by_seed.values() for e in v]
        done = [e for e in eps if e["outcome"] == "completed"]
        run_laps = [mean(e["lap_time_s"] for e in v if e["outcome"] == "completed")
                    for v in by_seed.values() if any(e["outcome"] == "completed" for e in v)]
        out[key] = {"completion": len(done) / len(eps), "lap": mean(run_laps), "n": len(eps)}
    return out


def bar(x0: float, y: float, w: float, h: float, r: float = 4) -> str:
    if w <= 0:
        return ""
    r = min(r, w, h / 2)
    return (f"M{x0:.1f},{y:.1f} H{x0 + w - r:.1f} Q{x0 + w:.1f},{y:.1f} {x0 + w:.1f},{y + r:.1f} "
            f"V{y + h - r:.1f} Q{x0 + w:.1f},{y + h:.1f} {x0 + w - r:.1f},{y + h:.1f} H{x0:.1f} Z")


def describe(s: dict) -> str:
    parts = []
    for tk, tname in TRACKS:
        rates = ", ".join(f"{cname} {s[(ck, tk)]['completion']:.0%}" for ck, cname in CONTROLLERS)
        parts.append(f"{tname}: {rates}.")
    return "Laps completed per track. " + " ".join(parts)


def chart(t: dict[str, str], s: dict) -> str:
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        f'aria-labelledby="t d" {FONT}>',
        f'<title id="t">{TITLE}</title>',
        f'<desc id="d">{describe(s)}</desc>',
        f'<rect width="{W}" height="{H}" rx="12" fill="{t["surface"]}"/>',
        f'<text x="24" y="36" font-size="17" font-weight="600" fill="{t["text"]}">{TITLE}</text>',
        f'<text x="24" y="58" font-size="13" fill="{t["muted"]}">{SUBTITLE}</text>',
    ]
    lx = 24
    for lab, col in (("Deep RL", t["rl"]), ("Classical", t["classic"])):
        o.append(f'<rect x="{lx}" y="72" width="12" height="12" rx="3" fill="{col}"/>')
        o.append(f'<text x="{lx + 18}" y="82.5" font-size="12" fill="{t["text"]}">{lab}</text>')
        lx += 18 + len(lab) * 7 + 22

    label_w, gap, top, bh, bgap = 122, 18, 130, 24, 12
    pw = (W - 24 - label_w - 3 * gap - 16) / 4
    trough_w = pw - 40
    for i, (_, cname) in enumerate(CONTROLLERS):
        y = top + i * (bh + bgap)
        o.append(f'<text x="{24 + label_w - 10}" y="{y + bh / 2 + 4.5}" font-size="13" text-anchor="end" '
                 f'fill="{t["text"]}">{cname}</text>')
    for p, (tk, tname) in enumerate(TRACKS):
        x0 = 24 + label_w + p * (pw + gap)
        o.append(f'<text x="{x0}" y="{top - 14}" font-size="13" font-weight="600" fill="{t["text"]}">{tname}</text>')
        for i, (ck, cname) in enumerate(CONTROLLERS):
            y = top + i * (bh + bgap)
            v = s[(ck, tk)]
            col = t["rl"] if ck in RL else t["classic"]
            o.append(f'<path d="{bar(x0, y, trough_w, bh)}" fill="{t["trough"]}"/>')
            o.append(f'<path d="{bar(x0, y, trough_w * v["completion"], bh)}" fill="{col}">'
                     f'<title>{cname}, {tname}: {v["completion"]:.0%} of {v["n"]} laps completed; '
                     f'mean completed lap {v["lap"]:.2f} s</title></path>')
            weight = ' font-weight="600"' if v["completion"] < 0.5 else ""
            o.append(f'<text x="{x0 + trough_w + 6:.1f}" y="{y + bh / 2 + 4.5}" font-size="12"{weight} '
                     f'fill="{t["text"]}">{v["completion"]:.0%}</text>')
    o.append(f'<text x="24" y="{H - 18}" font-size="11" fill="{t["muted"]}">'
             "Source: final held-out evaluation, github.com/doodoobird189/F1Tenth</text>")
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_EPISODES
    summary = summarise(src)
    for (ck, tk), v in sorted(summary.items()):
        print(f"{ck:15s} {tk:13s} {v['completion']:5.0%}  {v['lap']:.2f} s")
    for name, theme in THEMES.items():
        (OUT / f"completion-{name}.svg").write_text(chart(theme, summary))
    print("ok")
