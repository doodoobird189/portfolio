"""Build the per-case-study link-preview pages (1200x630) from the plates.

Usage:  python tools/og_plates.py OUT_DIR
Then screenshot each OUT_DIR/og-<slug>.html at 1200x630, e.g.
  firefox --headless --window-size=1200,630 --screenshot og-f1tenth.png file://.../og-f1tenth.html
and save the PNGs as assets/og-<slug>.png. (OUT_DIR needs a copy of style.css.)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
ITEMS = [("f1tenth", "I", "Spielberg, long exposure", "Autonomous Racing with Deep RL"),
         ("recommender", "II", "Taste constellations", "Hybrid Movie Recommender"),
         ("wumpus", "III", "Where the wumpus might be", "Find the Wumpus"),
         ("research", "IV", "Three questions, fully cited", "Multi-Agent Research Assistant")]

for slug, no, title, proj in ITEMS:
    svg = (ROOT / f"assets/art/{slug}.svg").read_text()
    art_w = 520 if slug == "wumpus" else 760
    (OUT / f"og-{slug}.html").write_text(f'''<!doctype html><html data-theme="dark"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;600&family=Space+Grotesk:wght@600;700&display=block" rel="stylesheet">
<link rel="stylesheet" href="style.css">
<style>
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
body{{background:#191724;background-image:radial-gradient(rgba(110,106,134,.22) 1.2px,transparent 1.2px);background-size:24px 24px}}
body::after{{display:none}}
.g{{position:absolute;border-radius:50%;filter:blur(120px);opacity:.28}}
.art{{position:absolute;right:{30 if slug == "wumpus" else 40}px;top:40px;width:{art_w}px;height:550px;display:grid;place-items:center}}
.art .plate-svg{{width:100%;height:100%}}
.txt{{position:absolute;left:64px;bottom:70px;width:400px}}
.no{{font:600 18px "JetBrains Mono";letter-spacing:.1em;color:#c4a7e7;text-transform:uppercase}}
.t{{margin-top:12px;font:italic 700 46px/1.08 "Space Grotesk";color:#e0def4;letter-spacing:-.02em}}
.p{{margin-top:18px;font:500 20px Inter;color:#908caa}}
.u{{position:absolute;left:64px;top:56px;font:600 20px "JetBrains Mono";color:#9ccfd8}}
</style></head><body>
<div class="g" style="width:600px;height:600px;background:#31748f;left:-200px;top:-200px"></div>
<div class="g" style="width:520px;height:520px;background:#c4a7e7;right:-150px;bottom:-250px"></div>
<div class="u">~/ethanjoule.com</div>
<div class="art plate">{svg}</div>
<div class="txt"><div class="no">Plate {no}</div><div class="t">{title}</div><div class="p">{proj}</div></div>
</body></html>''')
    print(f"og-{slug}.html")
