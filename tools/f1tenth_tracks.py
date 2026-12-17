"""Track maps for the F1TENTH case study (light and dark SVG).

1. tracks-{theme}.svg: every track in the experiment, drawn from its centre line at one common
   scale, grouped by the train / validation / test split.
2. yas-crashes-{theme}.svg: Yas Marina with every RL crash from the final evaluation, stacked
   outside the corner where it happened.

Data, read directly from the F1Tenth repo so the maps cannot drift from the experiment:
- the split: src/f1tenth_rl/splits.py (TRACK_SPLIT)
- the geometry: data/tracks/*/<name>_centerline.csv (x, y, right width, left width; metres)
- the crashes: results/final/main/episodes.jsonl (spawn arc length + net progress at the crash)

Run:  python3 tools/f1tenth_tracks.py [path/to/F1Tenth]
"""

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "assets" / "f1tenth"
REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "projects/F1Tenth"

THEMES = {
    "dark": {"surface": "#1f1d2e", "text": "#e0def4", "muted": "#908caa", "subtle": "#6e6a86",
             "train": "#6e6a86", "val": "#9ccfd8", "test": "#eb6f92", "band": "#393552",
             "edge": "#56526e", "td3": "#9f7ee0", "sac": "#f6c177"},
    "light": {"surface": "#fffaf3", "text": "#575279", "muted": "#797593", "subtle": "#9893a5",
              "train": "#9893a5", "val": "#56949f", "test": "#b4637a", "band": "#f2e9e1",
              "edge": "#cecacd", "td3": "#7a5cc4", "sac": "#d7827e"},
}
FONT = "font-family=\"'Space Grotesk', Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif\""
DISPLAY = {"BrandsHatch": "Brands Hatch", "Nuerburgring": "Nürburgring", "YasMarina": "Yas Marina",
           "MexicoCity": "Mexico City", "MoscowRaceway": "Moscow Raceway", "SaoPaulo": "São Paulo"}


def load_split():
    spec = importlib.util.spec_from_file_location("splits", REPO / "src/f1tenth_rl/splits.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["splits"] = mod  # dataclasses needs the module registered while it executes
    spec.loader.exec_module(mod)
    return mod.TRACK_SPLIT


class Track:
    def __init__(self, name: str):
        (f,) = (REPO / "data/tracks").glob(f"*/{name}_centerline.csv")
        c = np.loadtxt(f, delimiter=",", comments="#")
        self.name = name
        self.xy, self.wr, self.wl = c[:, :2], c[:, 2], c[:, 3]
        seg = np.linalg.norm(np.roll(self.xy, -1, 0) - self.xy, axis=1)
        self.s = np.concatenate([[0], np.cumsum(seg)[:-1]])
        self.length = float(seg.sum())
        t = np.roll(self.xy, -1, 0) - np.roll(self.xy, 1, 0)
        self.tangent = t / np.linalg.norm(t, axis=1, keepdims=True)
        self.normal = np.stack([-self.tangent[:, 1], self.tangent[:, 0]], 1)  # points left

    def at(self, s: float):
        """Position, left normal and turn direction (+1 left, -1 right) at arc length s."""
        s %= self.length
        i = int(np.searchsorted(self.s, s, side="right") - 1)
        j = (i + 1) % len(self.xy)
        f = (s - self.s[i]) / max(np.linalg.norm(self.xy[j] - self.xy[i]), 1e-9)
        p = self.xy[i] + f * (self.xy[j] - self.xy[i])
        k = 8  # ~3 m either side, to read the corner's direction rather than polyline noise
        a, b = self.tangent[(i - k) % len(self.xy)], self.tangent[(i + k) % len(self.xy)]
        turn = 1 if a[0] * b[1] - a[1] * b[0] > 0 else -1
        return p, self.normal[i], turn

    def path(self, tf) -> str:
        pts = [tf(p) for p in self.xy]
        return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"

    def band(self, tf) -> str:
        left = self.xy + self.normal * self.wl[:, None]
        right = self.xy - self.normal * self.wr[:, None]
        pl = [tf(p) for p in left]
        pr = [tf(p) for p in right]
        d = lambda pts: "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"
        return d(pl) + " " + d(pr)  # even-odd fill gives the ring between the two edges


def transform(xy: np.ndarray, x0: float, y0: float, w: float, h: float, scale: float):
    """Map metres to pixels: centre the track in the box, y up."""
    cx, cy = (xy.min(0) + xy.max(0)) / 2
    return lambda p: (x0 + w / 2 + (p[0] - cx) * scale, y0 + h / 2 - (p[1] - cy) * scale)


def gallery(t: dict, split) -> str:
    W, cols, cw, ch, label_h = 760, 6, 118.7, 110, 34
    groups = [("Training", "train", list(split.train)), ("Validation", "val", list(split.validation)),
              ("Test", "test", list(split.test))]
    tracks = {n: Track(n) for _, _, names in groups for n in names}
    pad = 6
    scale = min(min((cw - 2 * pad) / np.ptp(tr.xy[:, 0]), (ch - 2 * pad) / np.ptp(tr.xy[:, 1]))
                for tr in tracks.values())
    # Layout: training fills rows of 6; validation and test share the last row.
    cells = [(n, "train", i // cols, i % cols) for i, n in enumerate(split.train)]
    last = (len(split.train) + cols - 1) // cols
    cells += [(n, "val", last, i) for i, n in enumerate(split.validation)]
    cells += [(n, "test", last, len(split.validation) + i) for i, n in enumerate(split.test)]
    top, group_h = 104, 26
    row_y = lambda r: top + r * (ch + label_h) + (group_h if r >= last else 0)
    H = int(row_y(last) + ch + label_h + 34)

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-labelledby="t d" {FONT}>',
         '<title id="t">The 21 tracks: 15 to train on, 2 to validate on, 4 held out for the final test</title>',
         '<desc id="d">Outlines of every track, drawn to the same scale. Training: '
         + ", ".join(DISPLAY.get(n, n) for n in split.train) + ". Validation: "
         + ", ".join(DISPLAY.get(n, n) for n in split.validation) + ". Test: "
         + ", ".join(DISPLAY.get(n, n) for n in split.test) + ".</desc>",
         f'<rect width="{W}" height="{H}" rx="12" fill="{t["surface"]}"/>',
         f'<text x="24" y="36" font-size="17" font-weight="600" fill="{t["text"]}">'
         "21 tracks: 15 to learn on, 2 to choose checkpoints, 4 never seen until the final test</text>",
         f'<text x="24" y="58" font-size="13" fill="{t["muted"]}">'
         "Real circuits scaled to 1:10 for the F1TENTH car, drawn from their centre lines at one common scale</text>"]
    # Group headings
    o.append(f'<text x="24" y="{top - 16}" font-size="12" font-weight="600" letter-spacing="0.06em" '
             f'fill="{t["train"]}">TRAINING · 15</text>')
    for label, key, first_col in (("VALIDATION · 2", "val", 0), ("TEST · 4", "test", len(split.validation))):
        o.append(f'<text x="{24 + first_col * cw:.1f}" y="{row_y(last) - 10}" font-size="12" font-weight="600" '
                 f'letter-spacing="0.06em" fill="{t[key]}">{label}</text>')
    for name, key, r, c in cells:
        tr = tracks[name]
        x0, y0 = 24 + c * cw, row_y(r)
        tf = transform(tr.xy, x0, y0, cw, ch, scale)
        width = 2.2 if key == "train" else 2.8
        o.append(f'<path d="{tr.path(tf)}" fill="none" stroke="{t[key]}" stroke-width="{width}" '
                 f'stroke-linejoin="round"><title>{DISPLAY.get(name, name)}: {tr.length:.0f} m</title></path>')
        sx, sy = tf(tr.xy[0])
        o.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="2.6" fill="{t["surface"]}" stroke="{t[key]}" stroke-width="1.4"/>')
        weight = ' font-weight="600"' if key != "train" else ""
        o.append(f'<text x="{x0 + cw / 2:.1f}" y="{y0 + ch + 15}" font-size="12"{weight} text-anchor="middle" '
                 f'fill="{t["text"]}">{DISPLAY.get(name, name)}</text>')
        o.append(f'<text x="{x0 + cw / 2:.1f}" y="{y0 + ch + 29}" font-size="11" text-anchor="middle" '
                 f'fill="{t["muted"]}">{tr.length:.0f} m</text>')
    # Scale bar
    bar_m = 50
    o.append(f'<line x1="24" y1="{H - 20}" x2="{24 + bar_m * scale:.1f}" y2="{H - 20}" stroke="{t["muted"]}" stroke-width="2"/>')
    o.append(f'<text x="{30 + bar_m * scale:.1f}" y="{H - 16}" font-size="11" fill="{t["muted"]}">{bar_m} m · '
             "○ start line · track length is one lap of the centre line</text>")
    o.append("</svg>")
    return "\n".join(o)


def crash_map(t: dict) -> str:
    tr = Track("YasMarina")
    rows = [json.loads(line) for line in (REPO / "results/final/main/episodes.jsonl").read_text().splitlines()]
    yas = [r for r in rows if r["track"] == "YasMarina"]
    crashes = sorted(((r["spawn_s"] + r["progress_m"]) % tr.length, r["family"], r["seed"])
                     for r in yas if r["outcome"] == "crashed")
    runs = Counter(r["family"] for r in yas)
    n_rl_runs = len({(r["family"], r["seed"]) for r in yas if r["family"] in ("td3", "sac")})

    # Cluster crashes along the track (a gap of more than 15 m starts a new corner).
    clusters: list[list[tuple[float, str, int]]] = []
    for c in crashes:
        if clusters and c[0] - clusters[-1][-1][0] <= 15:
            clusters[-1].append(c)
        else:
            clusters.append([c])
    corners = [cl for cl in clusters if len(cl) >= 5]

    W, H = 760, 640
    map_x, map_y, map_w, map_h = 40, 112, 340, H - 112 - 48
    scale = min(map_w / np.ptp(tr.xy[:, 0]), map_h / np.ptp(tr.xy[:, 1]))
    tf = transform(tr.xy, map_x, map_y, map_w, map_h, scale)

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-labelledby="t d" {FONT}>',
         '<title id="t">Where the RL agents crashed on Yas Marina</title>',
         f'<desc id="d">Map of Yas Marina with {len(crashes)} RL crashes from the final evaluation. '
         + " ".join(f"Corner {chr(65 + i)}: {len(cl)} crashes." for i, cl in enumerate(corners))
         + " Follow-the-Gap and Pure Pursuit did not crash.</desc>",
         f'<rect width="{W}" height="{H}" rx="12" fill="{t["surface"]}"/>',
         f'<text x="24" y="36" font-size="17" font-weight="600" fill="{t["text"]}">'
         f"Where the RL agents crashed on Yas Marina: {sum(len(c) for c in corners)} of {len(crashes)} crashes at three corners</text>",
         f'<text x="24" y="58" font-size="13" fill="{t["muted"]}">'
         f"Every crash in the final evaluation ({runs['td3']} TD3 and {runs['sac']} SAC laps), plotted where it happened</text>",
         f'<path d="{tr.band(tf)}" fill="{t["band"]}" fill-rule="evenodd" stroke="{t["edge"]}" stroke-width="1"/>']
    # Start line and direction of travel
    p0, n0, _ = tr.at(0.0)
    a, b = tf(p0 + n0 * 1.6), tf(p0 - n0 * 1.6)
    o.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{t["text"]}" stroke-width="2.5"/>')
    pa, _, _ = tr.at(6.0)
    pb, _, _ = tr.at(14.0)
    (ax, ay), (bx, by) = tf(pa), tf(pb)
    ang = np.degrees(np.arctan2(by - ay, bx - ax))
    o.append(f'<g transform="translate({bx:.1f},{by:.1f}) rotate({ang:.1f})"><path d="M-14,0 H0 M-6,-5 L0,0 L-6,5" '
             f'fill="none" stroke="{t["text"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></g>')
    sx, sy = tf(p0)
    o.append(f'<text x="{sx + 12:.1f}" y="{sy + 4:.1f}" font-size="11" fill="{t["muted"]}">start</text>')

    # Crash dots on the track at their arc length, jittered across the track width
    # (deterministically) so that crashes at the same spot stay visible as a cluster.
    rng = np.random.default_rng(0)
    centre = np.array([map_x + map_w / 2, map_y + map_h / 2])
    for s, fam, _ in crashes:
        p, n, _ = tr.at(s + rng.uniform(-0.6, 0.6))
        x, y = tf(p + n * rng.uniform(-0.8, 0.8))
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{t[fam]}" fill-opacity="0.85" '
                 f'stroke="{t["surface"]}" stroke-width="0.8"><title>{fam.upper()} crash, {s:.0f} m from the start'
                 f'</title></circle>')
    # A ring around each corner's crashes, and its letter outside the ring, away from the map centre
    for i, cl in enumerate(corners):
        pts = np.array([tf(tr.at(s)[0]) for s, _, _ in cl])
        c = (pts.min(0) + pts.max(0)) / 2
        r = float(np.max(np.linalg.norm(pts - c, axis=1))) + 11
        o.append(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r:.1f}" fill="none" stroke="{t["text"]}" '
                 f'stroke-width="1.3" stroke-dasharray="3 3"/>')
        d = c - centre
        d = d / max(np.linalg.norm(d), 1e-9)
        lx, ly = c + d * (r + 14)
        o.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="10" fill="{t["text"]}"/>')
        o.append(f'<text x="{lx:.1f}" y="{ly + 4.5:.1f}" font-size="12" font-weight="700" text-anchor="middle" '
                 f'fill="{t["surface"]}">{chr(65 + i)}</text>')

    # Side panel: legend and per-corner counts
    px, py = 420, 120
    for lab, key in (("TD3 crash", "td3"), ("SAC crash", "sac")):
        o.append(f'<circle cx="{px + 6}" cy="{py - 4}" r="5" fill="{t[key]}"/>')
        o.append(f'<text x="{px + 18}" y="{py}" font-size="13" fill="{t["text"]}">{lab}</text>')
        py += 24
    py += 18
    for i, cl in enumerate(corners):
        fam = Counter(f for _, f, _ in cl)
        n_runs = len({(f, seed) for _, f, seed in cl})
        s_lo, s_hi = cl[0][0], cl[-1][0]
        o.append(f'<circle cx="{px + 10}" cy="{py - 4}" r="10" fill="{t["text"]}"/>')
        o.append(f'<text x="{px + 10}" y="{py + 0.5}" font-size="12" font-weight="700" text-anchor="middle" '
                 f'fill="{t["surface"]}">{chr(65 + i)}</text>')
        o.append(f'<text x="{px + 30}" y="{py}" font-size="14" font-weight="600" fill="{t["text"]}">'
                 f'{len(cl)} crashes · {n_runs} of {n_rl_runs} runs</text>')
        o.append(f'<text x="{px + 30}" y="{py + 19}" font-size="12" fill="{t["muted"]}">'
                 f'TD3 {fam["td3"]} · SAC {fam["sac"]} · {s_lo:.0f}–{s_hi:.0f} m from the start</text>')
        py += 52
    other = len(crashes) - sum(len(c) for c in corners)
    notes = [f"{other} other crash{'es' if other != 1 else ''} elsewhere on the lap." if other else None,
             "Follow-the-Gap and Pure Pursuit: no crashes.",
             "A run is one trained agent (algorithm and seed),",
             "driving 10 laps from 10 different starts."]
    py += 6
    for line in filter(None, notes):
        o.append(f'<text x="{px}" y="{py}" font-size="12.5" fill="{t["muted"]}">{line}</text>')
        py += 19
    bar_m = 20
    o.append(f'<line x1="{px}" y1="{H - 32}" x2="{px + bar_m * scale:.1f}" y2="{H - 32}" stroke="{t["muted"]}" stroke-width="2"/>')
    o.append(f'<text x="{px + bar_m * scale + 6:.1f}" y="{H - 28}" font-size="11" fill="{t["muted"]}">{bar_m} m · track {tr.length:.0f} m, 2.2 m wide</text>')
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    split = load_split()
    for name, theme in THEMES.items():
        (OUT / f"tracks-{name}.svg").write_text(gallery(theme, split))
        (OUT / f"yas-crashes-{name}.svg").write_text(crash_map(theme))
    print("ok")
