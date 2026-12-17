"""Network-architecture diagram for the F1TENTH case study (light and dark SVG).

Layer sizes and hyperparameters are read from the trained runs' config.yaml in the F1Tenth repo
(runs/main/{td3,sac}_seed0/config.yaml); parameter counts are computed from them and match the
saved Stable-Baselines3 models (TD3 actor 95,746, SAC actor 96,260, twin critics 192,002).

Usage: python3 tools/f1tenth_network.py [path/to/F1Tenth]
"""

import sys
from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parent.parent / "assets" / "f1tenth"
REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "projects/F1Tenth"
td3 = yaml.safe_load((REPO / "runs/main/td3_seed0/config.yaml").read_text())
sac = yaml.safe_load((REPO / "runs/main/sac_seed0/config.yaml").read_text())
assert td3["agent"]["net_arch"] == sac["agent"]["net_arch"], "TD3 and SAC should share the network shape"
HIDDEN = list(td3["agent"]["net_arch"])
LIDAR = td3["env"]["lidar_blocks"]
OBS = LIDAR + 2 + 4  # LiDAR sectors, speed + yaw rate, last two (steer, speed) actions (env/observation.py)
ACT = 2


def mlp_params(sizes: list[int]) -> int:
    return sum(a * b + b for a, b in zip(sizes, sizes[1:]))


TD3_ACTOR = mlp_params([OBS, *HIDDEN, ACT])
SAC_ACTOR = mlp_params([OBS, *HIDDEN]) + 2 * (HIDDEN[-1] * ACT + ACT)  # mean and log-std heads
CRITICS = 2 * mlp_params([OBS + ACT, *HIDDEN, 1])
a = td3["agent"]

THEMES = {
    "dark": {"surface": "#1f1d2e", "text": "#e0def4", "muted": "#908caa", "line": "#524f67", "box": "#26233a",
             "input": "#9ccfd8", "hidden": "#c4a7e7", "out": "#f6c177", "critic": "#908caa"},
    "light": {"surface": "#fffaf3", "text": "#575279", "muted": "#797593", "line": "#cecacd", "box": "#f2e9e1",
              "input": "#56949f", "hidden": "#907aa9", "out": "#ea9d34", "critic": "#797593"},
}
FONT = "font-family=\"'Space Grotesk', Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif\""
W, H = 760, 500


def arrow(o, x1, y, x2, col):
    o.append(f'<line x1="{x1}" y1="{y}" x2="{x2 - 6}" y2="{y}" stroke="{col}" stroke-width="1.6"/>')
    o.append(f'<path d="M{x2 - 7},{y - 4.5} L{x2},{y} L{x2 - 7},{y + 4.5}" fill="none" stroke="{col}" stroke-width="1.6" '
             'stroke-linejoin="round"/>')


def layer(o, x, yc, h, col, t, top, bottom):
    o.append(f'<rect x="{x}" y="{yc - h / 2:.1f}" width="22" height="{h:.1f}" rx="5" fill="{col}" fill-opacity="0.85"/>')
    o.append(f'<text x="{x + 11}" y="{yc - h / 2 - 8:.1f}" font-size="13" font-weight="600" text-anchor="middle" fill="{t["text"]}">{top}</text>')
    o.append(f'<text x="{x + 11}" y="{yc + h / 2 + 17:.1f}" font-size="11" text-anchor="middle" fill="{t["muted"]}">{bottom}</text>')


def chart(t):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-labelledby="t d" {FONT}>',
         f'<title id="t">The policy network: {OBS} inputs, two hidden layers of {HIDDEN[0]}, {ACT} outputs</title>',
         f'<desc id="d">The actor takes {OBS} numbers ({LIDAR} LiDAR sectors, speed, yaw rate and the last two actions), passes them '
         f'through two fully connected layers of {HIDDEN[0]} units with ReLU, and outputs steering and target speed through tanh. '
         f'TD3 actor {TD3_ACTOR:,} parameters, SAC actor {SAC_ACTOR:,}. During training only, two critic networks of the same shape '
         f'take the observation and action ({OBS + ACT} inputs) and estimate the value; {CRITICS:,} parameters.</desc>',
         f'<rect width="{W}" height="{H}" rx="12" fill="{t["surface"]}"/>',
         f'<text x="24" y="36" font-size="17" font-weight="600" fill="{t["text"]}">'
         f"The policy: a small network from {OBS} numbers to 2 controls</text>",
         f'<text x="24" y="58" font-size="13" fill="{t["muted"]}">'
         "TD3 and SAC use the same network shape and the same shared hyperparameters; only the training rule differs</text>"]

    # ---- Actor row
    yc = 196
    o.append(f'<text x="24" y="96" font-size="12" font-weight="600" letter-spacing="0.06em" fill="{t["hidden"]}">ACTOR · DRIVES THE CAR</text>')
    # Observation block
    ox, ow = 24, 170
    rows = [(f"LiDAR sectors", LIDAR), ("speed", 1), ("yaw rate", 1), ("last 2 actions", 4)]
    oy0 = yc - 66
    o.append(f'<rect x="{ox}" y="{oy0 - 26}" width="{ow}" height="{26 + 4 * 30 + 10}" rx="10" fill="{t["box"]}"/>')
    o.append(f'<text x="{ox + 12}" y="{oy0 - 8}" font-size="13" font-weight="600" fill="{t["text"]}">Observation · {OBS}</text>')
    for i, (lab, nval) in enumerate(rows):
        y = oy0 + 6 + i * 30
        o.append(f'<rect x="{ox + 12}" y="{y}" width="8" height="20" rx="2" fill="{t["input"]}"/>')
        o.append(f'<text x="{ox + 28}" y="{y + 14.5}" font-size="12.5" fill="{t["text"]}">{lab}</text>')
        o.append(f'<text x="{ox + ow - 12}" y="{y + 14.5}" font-size="12.5" text-anchor="end" fill="{t["muted"]}">{nval}</text>')
    # Layers
    xs = [250, 345, 440]
    arrow(o, ox + ow + 8, yc, xs[0] - 6, t["line"])
    for i, hsize in enumerate(HIDDEN):
        layer(o, xs[i], yc, 150, t["hidden"], t, str(hsize), "ReLU")
        arrow(o, xs[i] + 30, yc, xs[i + 1] - 6, t["line"])
    layer(o, xs[2], yc, 30, t["out"], t, str(ACT), "tanh")
    o.append(f'<text x="{(xs[0] + xs[1] + 22) / 2:.0f}" y="{yc + 112}" font-size="11" text-anchor="middle" fill="{t["muted"]}">fully connected</text>')
    # Controls
    cx = 500
    arrow(o, xs[2] + 30, yc, cx, t["line"])
    o.append(f'<rect x="{cx}" y="{yc - 44}" width="236" height="88" rx="10" fill="{t["box"]}"/>')
    o.append(f'<text x="{cx + 12}" y="{yc - 22}" font-size="13" font-weight="600" fill="{t["text"]}">Controls, 20 times a second</text>')
    o.append(f'<text x="{cx + 12}" y="{yc + 2}" font-size="12.5" fill="{t["text"]}">steering  <tspan fill="{t["muted"]}">±0.419 rad</tspan></text>')
    o.append(f'<text x="{cx + 12}" y="{yc + 24}" font-size="12.5" fill="{t["text"]}">target speed  <tspan fill="{t["muted"]}">1–8 m/s</tspan></text>')
    o.append(f'<text x="{xs[0]}" y="{yc + 134}" font-size="12" fill="{t["muted"]}">'
             f"TD3 actor {TD3_ACTOR:,} parameters · SAC actor {SAC_ACTOR:,} (an extra head for the action's spread)</text>")

    # ---- Critics row (training only)
    cy0 = 352
    o.append(f'<rect x="24" y="{cy0}" width="{W - 48}" height="94" rx="10" fill="none" stroke="{t["line"]}" stroke-dasharray="5 4"/>')
    o.append(f'<text x="40" y="{cy0 + 24}" font-size="12" font-weight="600" letter-spacing="0.06em" fill="{t["critic"]}">TWIN CRITICS · TRAINING ONLY</text>')
    o.append(f'<text x="40" y="{cy0 + 46}" font-size="12.5" fill="{t["text"]}">observation + action ({OBS + ACT}) → {HIDDEN[0]} → {HIDDEN[1]} → value of that action</text>')
    o.append(f'<text x="40" y="{cy0 + 66}" font-size="12" fill="{t["muted"]}">Two copies; the smaller estimate is used, so the actor cannot exploit an over-optimistic critic.</text>')
    o.append(f'<text x="40" y="{cy0 + 83}" font-size="12" fill="{t["muted"]}">{CRITICS:,} parameters, used to train the actor and never to drive.</text>')
    o.append(f'<text x="24" y="{H - 30}" font-size="11" fill="{t["muted"]}">'
             f"Shared by both: learning rate {a['learning_rate']:g}, batch {a['batch_size']}, replay buffer {a['buffer_size'] // 1000}k, "
             f"γ {a['gamma']}, τ {a['tau']}, {a['total_steps'] // 1000}k training steps per seed.</text>")
    o.append(f'<text x="24" y="{H - 13}" font-size="11" fill="{t["muted"]}">'
             f"TD3 only: policy delay {a['policy_delay']}, target policy noise {a['target_policy_noise']}. SAC only: automatic entropy tuning.</text>")
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    for name, theme in THEMES.items():
        (OUT / f"network-{name}.svg").write_text(chart(theme))
    print(f"ok: obs {OBS}, hidden {HIDDEN}, TD3 actor {TD3_ACTOR:,}, SAC actor {SAC_ACTOR:,}, critics {CRITICS:,}")
