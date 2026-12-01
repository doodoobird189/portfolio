"""TD3 vs SAC training curves (2x2 small multiples), light and dark SVG.

Data: assets/f1tenth/training_curves.json, recovered from the F1Tenth repo's TensorBoard
exports by tools/f1tenth_digitize.py (50-point moving average + raw min/max band).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "assets/f1tenth/training_curves.json").read_text())
TOTAL_M = 2.975  # training steps (millions) spanned by the logged points

PANELS = [
    ("Training_Reward_Mean", "Reward per step", "higher is better", (0.1, 0.8), [0.2, 0.4, 0.6, 0.8], "{:.1f}"),
    ("Critic_TD_Error", "Critic TD error", "lower is better", (0.0, 1.0), [0, 0.25, 0.5, 0.75, 1.0], "{:.2f}"),
    ("Critic_Q1_Mean", "Critic Q-value estimate", "settles as returns stabilise", (0, 75), [0, 25, 50, 75], "{:.0f}"),
    ("Policy_Speed_Std", "Speed exploration (m/s)", "policy grows more certain", (0, 3.2), [0, 1, 2, 3], "{:.0f}"),
]
THEMES = {
    "dark": dict(surface="#1f1d2e", text="#e0def4", muted="#908caa", grid="#2a2740", axis="#524f67",
                 td3="#9f7ee0", sac="#eb6f92"),
    "light": dict(surface="#fffaf3", text="#575279", muted="#797593", grid="#f2e9e1", axis="#cecacd",
                  td3="#7a5cc4", sac="#b4637a"),
}
FONT = "font-family=\"'Space Grotesk', Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif\""
W, H = 760, 592


def chart(t):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-labelledby="t d" {FONT}>',
         "<title id=\"t\">TD3 and SAC training: both converge to the same place</title>",
         "<desc id=\"d\">Four training signals over about 3 million steps, TD3 versus SAC (50-point moving averages). "
         "Reward per step rises to about 0.72 for both. Critic TD error falls from early peaks to about 0.2. "
         "Critic Q-value estimates settle near 68. Speed exploration (policy standard deviation) falls from about 2 to 3 m/s to about 0.7 m/s.</desc>",
         f'<rect width="{W}" height="{H}" rx="12" fill="{t["surface"]}"/>',
         f'<text x="24" y="36" font-size="17" font-weight="600" fill="{t["text"]}">TD3 and SAC training: both converge to the same place</text>',
         f'<text x="24" y="58" font-size="13" fill="{t["muted"]}">50-point moving averages over ~3M training steps; shaded bands show the raw spread</text>']
    lx = 24
    for lab, col in (("TD3", t["td3"]), ("SAC", t["sac"])):
        o.append(f'<line x1="{lx}" y1="78" x2="{lx + 18}" y2="78" stroke="{col}" stroke-width="2.5"/>')
        o.append(f'<text x="{lx + 24}" y="82" font-size="12" fill="{t["text"]}">{lab}</text>')
        lx += 80
    pw, ph, gx, gy, left, top = 296, 160, 80, 92, 62, 132
    for i, (key, title, sub, (y0, y1), ticks, fmt) in enumerate(PANELS):
        px0 = left + (i % 2) * (pw + gx)
        py0 = top + (i // 2) * (ph + gy)
        sx = lambda p: px0 + p * pw  # noqa: E731
        sy = lambda v: py0 + ph - (min(max(v, y0), y1) - y0) / (y1 - y0) * ph  # noqa: E731
        o.append(f'<text x="{px0}" y="{py0 - 22}" font-size="13" font-weight="600" fill="{t["text"]}">{title}</text>')
        o.append(f'<text x="{px0}" y="{py0 - 8}" font-size="11" fill="{t["muted"]}">{sub}</text>')
        for tv in ticks:
            y = sy(tv)
            o.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px0 + pw}" y2="{y:.1f}" stroke="{t["axis"] if tv == y0 else t["grid"]}" stroke-width="1"/>')
            o.append(f'<text x="{px0 - 8}" y="{y + 4:.1f}" font-size="11" text-anchor="end" fill="{t["muted"]}">{fmt.format(tv)}</text>')
        o.append(f'<line x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}" stroke="{t["axis"]}" stroke-width="1"/>')
        for m in (0, 1, 2, 3):
            x = sx(m / TOTAL_M) if m / TOTAL_M <= 1.0001 else None
            if x is None:
                continue
            o.append(f'<text x="{x:.1f}" y="{py0 + ph + 16}" font-size="11" text-anchor="middle" fill="{t["muted"]}">{m}M</text>')
        for algo in ("sac", "td3"):
            d = DATA[f"{algo}/{key}"]
            ps, ma, lo, hi = d["p"], d["ma"], d["lo"], d["hi"]
            band = " ".join(f"{sx(p):.1f},{sy(v):.1f}" for p, v in zip(ps, hi)) + " " + \
                   " ".join(f"{sx(p):.1f},{sy(v):.1f}" for p, v in zip(reversed(ps), reversed(lo)))
            o.append(f'<polygon points="{band}" fill="{t[algo]}" fill-opacity="0.13"/>')
            line = " ".join(f"{sx(p):.1f},{sy(v):.1f}" for p, v in zip(ps, ma))
            o.append(f'<polyline points="{line}" fill="none" stroke="{t[algo]}" stroke-width="2" stroke-linejoin="round"/>')
    o.append(f'<text x="{W / 2}" y="{H - 12}" font-size="11" text-anchor="middle" fill="{t["muted"]}">training steps</text>')
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    for name, t in THEMES.items():
        (ROOT / f"assets/f1tenth/training-{name}.svg").write_text(chart(t))
    print("ok")
