"""Artwork for the GitHub profile README (github.com/doodoobird189).

- Adds the site's rose line art to the right of the terminal banners, drawn in on load.
- Writes a pine-treeline footer strip in light and dark, echoing the site's horizon.

Usage: python3 tools/gh_profile_art.py ~/projects/doodoobird189/assets
Re-running is safe: the rose group is replaced, not duplicated.
"""
import random
import re
import sys
from pathlib import Path

# The hero rose from index.html (viewBox 0 0 200 460), split by stroke colour.
ROSE = [
    ("bloom", "M100 78 c-6 -2 -10 4 -6 9 c5 6 16 2 16 -7 c0 -11 -15 -16 -24 -8 c-10 9 -6 27 8 30 c16 3 30 -10 28 -26 c-2 -14 -14 -22 -26 -21"),
    ("bloom", "M84 58 c6 -14 26 -18 38 -8 c6 5 8 10 8 14"),
    ("bloom", "M80 66 c-18 6 -24 30 -10 46 c10 11 28 14 40 8"),
    ("bloom", "M122 62 c18 2 30 20 24 40 c-5 16 -22 24 -38 22"),
    ("bloom", "M68 98 c2 20 18 34 34 34 c16 0 32 -12 38 -32"),
    ("leaf", "M90 131 c-8 7 -19 8 -27 3 M110 131 c8 7 19 8 27 3"),
    ("stem", "M100 134 C102 200 92 260 98 320 C102 370 96 410 100 452"),
    ("leaf", "M97 232 C72 212 48 218 34 236 C52 252 78 250 97 232 Z M97 232 C76 231 56 233 34 236"),
    ("leaf", "M99 300 C124 280 150 284 166 298 C148 314 122 316 99 300 Z M99 300 C122 298 144 298 166 298"),
    ("stem", "M96 190 l-8 -5 M101 268 l8 -6 M99 372 l-8 -4"),
]

PALETTE = {
    "dark": {"bloom": "#ebbcba", "leaf": "#9ccfd8", "stem": "#3e8fb0",
             "far": "#26233a", "near": "#393552", "star": "#e0def4", "moon": "#f6c177"},
    "light": {"bloom": "#d7827e", "leaf": "#56949f", "stem": "#286983",
              "far": "#f2e9e1", "near": "#dfdad9", "star": "#9893a5", "moon": "#ea9d34"},
}


def rose_group(theme: str) -> str:
    c = PALETTE[theme]
    paths = []
    for i, (kind, d) in enumerate(ROSE):
        delay = 0.15 * i if i < 6 else 0.9
        paths.append(
            f'<path pathLength="1" d="{d}" stroke="{c[kind]}" '
            f'style="animation-delay:{delay:.2f}s"/>'
        )
    style = (
        "<style>#rose path{fill:none;stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round;"
        "vector-effect:non-scaling-stroke;stroke-dasharray:1;stroke-dashoffset:1;"
        "animation:draw 2.6s cubic-bezier(.45,.05,.25,1) forwards}"
        "@keyframes draw{to{stroke-dashoffset:0}}"
        "@media (prefers-reduced-motion: reduce){#rose path{animation:none;stroke-dashoffset:0}}</style>"
    )
    return (
        f'<g id="rose" opacity=".85" transform="translate(722 62) scale(0.64)">{style}'
        + "".join(paths) + "</g>"
    )


def patch_banner(path: Path, theme: str) -> None:
    s = path.read_text()
    s = s.replace("Building production RAG systems", "Building RAG systems")
    s = re.sub(r'<g id="rose".*?</g>', "", s, flags=re.S)
    s = s.replace("</svg>", rose_group(theme) + "\n</svg>")
    path.write_text(s)


def pine(x: float, base: float, h: float, w: float) -> str:
    """A layered pine silhouette: three stacked triangles and a trunk."""
    pts = []
    for k in range(3):
        top = base - h + k * h * 0.28
        bot = base - h * 0.18 - (2 - k) * h * 0.22
        half = w * (0.45 + 0.28 * k) / 2
        pts.append(f"M{x:.1f} {top:.1f} L{x + half:.1f} {bot:.1f} L{x - half:.1f} {bot:.1f} Z")
    pts.append(f"M{x - w * .05:.1f} {base:.1f} h{w * .1:.1f} v{-h * .2:.1f} h{-w * .1:.1f} Z")
    return " ".join(pts)


def footer(theme: str) -> str:
    c = PALETTE[theme]
    W, H = 860, 110
    rng = random.Random(7)
    far = []
    x = -10
    while x < W + 10:
        h = rng.uniform(26, 48)
        far.append(pine(x, H, h, h * 0.55))
        x += rng.uniform(9, 17)
    near = []
    x = -6
    while x < W + 10:
        # Taller trees towards the edges, a clearing in the middle.
        edge = abs(x - W / 2) / (W / 2)
        h = rng.uniform(18, 34) + 34 * edge ** 2
        near.append(pine(x, H, h, h * 0.5))
        x += rng.uniform(14, 30)
    sky = []
    if theme == "dark":
        for _ in range(26):
            sx, sy = rng.uniform(10, W - 10), rng.uniform(6, 52)
            r = rng.choice([0.7, 0.9, 1.2])
            sky.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r}" fill="{c["star"]}" opacity="{rng.uniform(.35, .8):.2f}"/>')
        # Crescent moon via a mask.
        sky.append(
            '<mask id="m"><rect width="860" height="110" fill="#fff"/>'
            '<circle cx="436" cy="24" r="10" fill="#000"/></mask>'
            f'<circle cx="430" cy="28" r="11" fill="{c["moon"]}" mask="url(#m)" opacity=".9"/>'
        )
    else:
        sky.append(f'<circle cx="430" cy="40" r="13" fill="{c["moon"]}" opacity=".55"/>')
        sky.append(f'<circle cx="430" cy="40" r="22" fill="{c["moon"]}" opacity=".12"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        'role="img" aria-label="A pine treeline under the night sky">'
        + "".join(sky)
        + f'<path d="{" ".join(far)}" fill="{c["far"]}"/>'
        + f'<path d="{" ".join(near)}" fill="{c["near"]}"/>'
        + "</svg>\n"
    )


def main(assets: Path) -> None:
    for theme in ("dark", "light"):
        patch_banner(assets / f"banner-{theme}.svg", theme)
        (assets / f"footer-{theme}.svg").write_text(footer(theme))


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
