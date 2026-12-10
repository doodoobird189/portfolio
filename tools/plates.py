"""Generate the four case-study 'plates': generative artworks drawn from each project's own data.

Usage:  python tools/plates.py   (needs numpy, pandas, pyarrow, scikit-learn)
Reads:  ~/projects/{F1Tenth,recommender,wumpus-tracker,research_agent}
Writes: assets/art/{f1tenth,recommender,wumpus,research}.svg

The SVGs carry class names only; colours come from the site's Rosé Pine variables when inlined.
"""
import json, math, random
from pathlib import Path
import numpy as np

P = Path.home() / "projects"
OUT = Path(__file__).resolve().parent.parent / "assets" / "art"
OUT.mkdir(parents=True, exist_ok=True)
random.seed(3); np.random.seed(3)

def write(name, w, h, body, extra_defs=""):
    svg = (f'<svg class="plate-svg" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
           f'role="img" aria-hidden="true" focusable="false"><defs>{extra_defs}</defs>{body}</svg>')
    (OUT / f"{name}.svg").write_text(svg)
    print(f"{name}.svg  {len(svg)//1024} KB")

# ---------------------------------------------------------------- I. F1TENTH: long exposure
def f1tenth():
    f = P / "F1Tenth/full_rl/f1tenth_gym/gym/f110_gym/envs/maps/Spielberg/Spielberg_raceline.csv"
    d = np.loadtxt(f, delimiter=";", comments="#")
    d = d[::3]
    x, y, v = d[:, 1], -d[:, 2], d[:, 5]
    W, H, pad = 1200, 720, 60
    sx = (W - 2 * pad) / (x.max() - x.min()); sy = (H - 2 * pad) / (y.max() - y.min()); s = min(sx, sy)
    X = pad + (x - x.min()) * s + (W - 2 * pad - (x.max() - x.min()) * s) / 2
    Y = pad + (y - y.min()) * s + (H - 2 * pad - (y.max() - y.min()) * s) / 2
    # normals for lateral offsets
    dx, dy = np.gradient(X), np.gradient(Y); n = np.hypot(dx, dy) + 1e-9
    nx, ny = -dy / n, dx / n
    qs = np.quantile(v, [0.25, 0.5, 0.75])
    cols = ["gold", "rose", "love", "iris"]
    body = []
    seg = 8
    for lap in range(26):
        amp = random.uniform(-26, 26); ph = random.uniform(0, 6.28); fr = random.uniform(1.5, 5)
        off = amp * np.sin(np.linspace(0, fr * 6.28, len(X)) + ph) + random.gauss(0, 7)
        LX, LY = X + nx * off, Y + ny * off
        for i in range(0, len(X) - 1, seg):
            j = min(i + seg + 1, len(X))
            c = cols[int(np.searchsorted(qs, v[i:j].mean()))]
            pts = " ".join(f"{a:.0f},{b:.0f}" for a, b in zip(LX[i:j], LY[i:j]))
            body.append(f'<polyline class="s-{c}" points="{pts}"/>')
    core = "M" + " L".join(f"{a:.1f} {b:.1f}" for a, b in zip(X, Y)) + " Z"
    g = f'<g class="exposure">{"".join(body)}</g><g class="exposure-glow">{"".join(body[::3])}</g>'
    g += f'<path id="lap-core" class="lap-core" d="{core}"/>'
    g += '<circle class="lap-head" r="5"><animateMotion dur="14s" repeatCount="indefinite" rotate="auto"><mpath href="#lap-core"/></animateMotion></circle>'
    defs = '<filter id="glow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>'
    write("f1tenth", W, H, g, defs)

# ---------------------------------------------------------------- II. Recommender: taste constellations
def recommender():
    import pandas as pd
    from sklearn.manifold import TSNE
    it = pd.read_parquet(P / "recommender/artifacts/items.parquet")
    F = np.load(P / "recommender/artifacts/als_item_factors.npy")
    top = it.sort_values("n_ratings", ascending=False).head(650)
    idx = top.item_idx.values
    V = F[idx]; Vn = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9)
    xy = TSNE(n_components=2, metric='cosine', perplexity=18, init='pca', random_state=7).fit_transform(Vn)
    W, H, pad = 1200, 760, 50
    x0, x1, y0, y1 = xy[:, 0].min(), xy[:, 0].max(), xy[:, 1].min(), xy[:, 1].max()
    X = pad + (xy[:, 0] - x0) / (x1 - x0) * (W - 2 * pad)
    Y = pad + (xy[:, 1] - y0) / (y1 - y0) * (H - 2 * pad)
    genre_col = {"Animation": "gold", "Children": "gold", "Horror": "love", "Thriller": "love", "Crime": "love",
                 "Sci-Fi": "foam", "Fantasy": "foam", "Adventure": "foam", "Action": "foam",
                 "Romance": "rose", "Comedy": "rose", "Drama": "iris", "War": "iris", "Documentary": "iris"}
    def colour(g):
        for k in g.split("|"):
            if k in genre_col: return genre_col[k]
        return "iris"
    sim = Vn @ Vn.T; np.fill_diagonal(sim, -1)
    lines = []
    anchors = list(range(0, 140))  # the most-rated films get constellation lines
    seen = set()
    for a in anchors:
        for b in np.argsort(-sim[a])[:2]:
            key = tuple(sorted((a, int(b))))
            if key in seen: continue
            seen.add(key)
            if math.hypot(X[a] - X[b], Y[a] - Y[b]) > 120: continue
            lines.append(f'<line x1="{X[a]:.1f}" y1="{Y[a]:.1f}" x2="{X[b]:.1f}" y2="{Y[b]:.1f}"/>')
    stars = []
    nr = top.n_ratings.values; rr = 0.8 + 3.6 * (np.log(nr) - np.log(nr.min())) / (np.log(nr.max()) - np.log(nr.min()))
    for k in range(len(idx)):
        tw = " tw" if random.random() < 0.18 else ""
        dl = f' style="animation-delay:-{random.uniform(0, 5):.1f}s"' if tw else ""
        stars.append(f'<circle class="f-{colour(top.genres.values[k])}{tw}" cx="{X[k]:.1f}" cy="{Y[k]:.1f}" r="{rr[k]:.2f}"{dl}/>')
    labels = []; placed = []
    for k in range(0, 40):
        if len(labels) >= 10: break
        if any(abs(X[k] - px) < 150 and abs(Y[k] - py) < 22 for px, py in placed): continue
        placed.append((X[k], Y[k]))
        t = top.title.values[k]
        if len(t) > 26: t = t[:24] + "…"
        anchor = "start" if X[k] < W * 0.75 else "end"
        dx = 8 if anchor == "start" else -8
        labels.append(f'<text x="{X[k] + dx:.1f}" y="{Y[k] + 4:.1f}" text-anchor="{anchor}">{t}</text>')
    body = f'<g class="const-lines">{"".join(lines)}</g><g class="stars">{"".join(stars)}</g><g class="const-labels">{"".join(labels)}</g>'
    write("recommender", W, H, body)

# ---------------------------------------------------------------- III. Wumpus: watercolour of false alarms
def wumpus(ds=2):
    R = P / "wumpus-tracker"
    files = sorted((R / f"data/dataset{ds}").glob("data_file*.txt"))
    grids = np.array([[list(map(int, l.split())) for l in open(f) if l.strip()] for f in files])
    T, N, M = grids.shape
    load = lambda p: [tuple(map(int, l.split())) for l in open(p) if l.strip()]
    truth = load(R / f"ground_truths/dataset{ds}/wumpus_trajectory.txt")[:T]
    est = load(R / f"results/dataset{ds}_bp.txt")[:T]
    freq = grids.sum(axis=0) / T
    # Frame the plate around where the wumpus actually went (x = column, y = row)
    xs = [p[0] for p in truth + est]; ys = [p[1] for p in truth + est]
    m = 4
    c0, c1 = max(0, min(xs) - m), min(M - 1, max(xs) + m)
    r0, r1 = max(0, min(ys) - m), min(N - 1, max(ys) + m)
    cell = 52; W, H = (c1 - c0 + 1) * cell + 60, (r1 - r0 + 1) * cell + 60; ox, oy = 30 - c0 * cell, 30 - r0 * cell
    blobs = []
    for r_ in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            if freq[r_, c] <= 0: continue
            cx, cy = ox + c * cell + cell / 2, oy + r_ * cell + cell / 2
            q = (freq[r_, c] - freq.min()) / (freq.max() - freq.min() + 1e-9)
            a = 0.06 + 0.42 * q * q
            rad = cell * (0.30 + 0.55 * q) * random.uniform(.85, 1.2)
            col = random.choice(["love", "love", "rose", "iris"])
            blobs.append(f'<circle class="f-{col}" cx="{cx + random.uniform(-4,4):.1f}" cy="{cy + random.uniform(-4,4):.1f}" r="{rad:.1f}" opacity="{a:.2f}"/>')
    pt = lambda p: (ox + p[0] * cell + cell / 2, oy + p[1] * cell + cell / 2)
    def smooth(path):
        pts = [pt(p) for p in path]
        d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
        for i in range(1, len(pts)):
            mx, my = (pts[i - 1][0] + pts[i][0]) / 2, (pts[i - 1][1] + pts[i][1]) / 2
            d += f" Q{pts[i-1][0]:.1f} {pts[i-1][1]:.1f} {mx:.1f} {my:.1f}"
        d += f" L{pts[-1][0]:.1f} {pts[-1][1]:.1f}"
        return d
    body = f'<g class="wash" filter="url(#watercolour)">{"".join(blobs)}</g>'
    body += f'<path class="truth" d="{smooth(truth)}"/>'
    body += f'<path class="brush" d="{smooth(est)}" filter="url(#bristle)"/>'
    ex, ey = pt(est[-1]); body += f'<circle class="brush-end" cx="{ex:.1f}" cy="{ey:.1f}" r="9"/>'
    defs = ('<filter id="watercolour" x="-20%" y="-20%" width="140%" height="140%">'
            '<feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="3" seed="4" result="n"/>'
            '<feDisplacementMap in="SourceGraphic" in2="n" scale="26" result="d"/>'
            '<feGaussianBlur in="d" stdDeviation="5"/></filter>'
            '<filter id="bristle"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="2" result="n"/>'
            '<feDisplacementMap in="SourceGraphic" in2="n" scale="3"/></filter>')
    write("wumpus", W, H, body, defs)

# ---------------------------------------------------------------- IV. Research agent: three cited blooms
def research():
    runs = [("fusion-energy", "fusion energy"), ("humanoid-robotics", "humanoid robots"), ("solid-state-batteries", "solid-state batteries")]
    W, H = 1200, 520
    body = []
    vcol = {"supported": "foam", "partially_supported": "gold", "unsupported": "love"}
    for k, (slug, label) in enumerate(runs):
        ex = P / "research_agent/examples" / slug
        fi = json.load(open(ex / "findings.json")); fc = {c["finding_id"]: c for c in json.load(open(ex / "fact_check.json"))["checks"]}
        cx, cy = 200 + k * 400, 250
        objs = list(dict.fromkeys(f["objective"] for f in fi))
        g = []
        for oi, o in enumerate(objs):
            oa = -math.pi / 2 + oi * 2 * math.pi / len(objs)
            ox_, oy_ = cx + 62 * math.cos(oa), cy + 62 * math.sin(oa)
            g.append(f'<path class="r-stem" d="M{cx} {cy} Q{cx + 30*math.cos(oa+.5):.1f} {cy + 30*math.sin(oa+.5):.1f} {ox_:.1f} {oy_:.1f}"/>')
            mine = [f for f in fi if f["objective"] == o]
            for fj, f in enumerate(mine):
                spread = 2 * math.pi / len(objs) * 0.8
                fa = oa + (fj - (len(mine) - 1) / 2) * (spread / max(1, len(mine)))
                fx, fy = cx + 128 * math.cos(fa), cy + 128 * math.sin(fa)
                c = fc.get(f["id"], {})
                col = vcol.get(c.get("verdict"), "iris")
                g.append(f'<path class="r-stem" d="M{ox_:.1f} {oy_:.1f} Q{cx + 100*math.cos(fa-.15):.1f} {cy + 100*math.sin(fa-.15):.1f} {fx:.1f} {fy:.1f}"/>')
                urls = c.get("evidence_urls", [])
                for ui, u in enumerate(urls):
                    ua = fa + (ui - (len(urls) - 1) / 2) * 0.07
                    ux, uy = cx + (170 + 8 * (ui % 2)) * math.cos(ua), cy + (170 + 8 * (ui % 2)) * math.sin(ua)
                    g.append(f'<line class="r-src" x1="{fx:.1f}" y1="{fy:.1f}" x2="{ux:.1f}" y2="{uy:.1f}"/><circle class="f-{col} r-dot" cx="{ux:.1f}" cy="{uy:.1f}" r="2.2"/>')
                # petal for the finding
                px, py = cx + 140 * math.cos(fa), cy + 140 * math.sin(fa)
                ang = math.degrees(fa)
                g.append(f'<ellipse class="f-{col} r-petal" cx="{px:.1f}" cy="{py:.1f}" rx="17" ry="6.5" transform="rotate({ang:.1f} {px:.1f} {py:.1f})" style="animation-delay:-{random.uniform(0,4):.1f}s"/>')
            g.append(f'<circle class="r-obj" cx="{ox_:.1f}" cy="{oy_:.1f}" r="5"/>')
        g.append(f'<circle class="r-core" cx="{cx}" cy="{cy}" r="13"/><circle class="r-core-ring" cx="{cx}" cy="{cy}" r="22"/>')
        g.append(f'<text class="r-label" x="{cx}" y="{cy + 228}" text-anchor="middle">{label}</text>')
        n_sup = sum(1 for f in fi if fc.get(f["id"], {}).get("verdict") == "supported")
        g.append(f'<text class="r-sub" x="{cx}" y="{cy + 250}" text-anchor="middle">{n_sup}/{len(fi)} supported · {sum(len(fc[f["id"]]["evidence_urls"]) for f in fi)} sources</text>')
        body.append(f'<g class="bloom">{"".join(g)}</g>')
    write("research", W, H, "".join(body))

f1tenth(); recommender(); wumpus(); research()
