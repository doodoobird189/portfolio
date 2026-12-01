"""Run the F1Tenth repo's Pure Pursuit baseline for one lap, headless, and save poses + LiDAR scans.

Needs only numpy, numba, scipy, pyyaml, pillow and pandas (no PyTorch, gym or pyglet):
    uv venv --python 3.12 .simvenv && uv pip install --python .simvenv/bin/python numpy numba scipy pyyaml pillow pandas
    NUMBA_CACHE_DIR=/tmp/numba .simvenv/bin/python tools/f1tenth_sim_run.py Spielberg /tmp/pp_spielberg.npz
Then render with tools/f1tenth_sim_gif.py.
"""
import sys, types, importlib.util, time
from pathlib import Path
import numpy as np

REPO = Path.home() / "projects/F1Tenth/full_rl"
ENVS = REPO / "f1tenth_gym/gym/f110_gym/envs"
MAP = sys.argv[1] if len(sys.argv) > 1 else "Spielberg"
OUT = sys.argv[2]

# Load f110_gym.envs.* modules without running the package __init__ files (which pull in gym + pyglet)
pkg = types.ModuleType("f110_gym"); pkg.__path__ = []
envs = types.ModuleType("f110_gym.envs"); envs.__path__ = [str(ENVS)]
sys.modules["f110_gym"], sys.modules["f110_gym.envs"] = pkg, envs
from f110_gym.envs.base_classes import Simulator, Integrator

# The repo's Pure Pursuit planner, minus its rendering/gym imports
src = (REPO / "pure_pursuit/main.py").read_text()
src = src.split("map_name = ")[0]
for bad in ("from pyglet.gl import GL_POINTS", "import gymnasium as gym", "from f110_gym.envs.base_classes import Integrator"):
    src = src.replace(bad, "")
src = src.replace("cache=True", "cache=False")
ns = {}
exec(compile(src, "pure_pursuit_main", "exec"), ns)
Planner = ns["CenterlinePurePursuitPlanner"]

params = {'mu': 1.0489, 'C_Sf': 4.718, 'C_Sr': 5.4562, 'lf': 0.15875, 'lr': 0.17145, 'h': 0.074, 'm': 3.74,
          'I': 0.04712, 's_min': -0.4189, 's_max': 0.4189, 'sv_min': -3.2, 'sv_max': 3.2, 'v_switch': 7.319,
          'a_max': 9.51, 'v_min': -5.0, 'v_max': 20.0, 'width': 0.31, 'length': 0.58}
mapdir = ENVS / "maps" / MAP
centerline = mapdir / f"{MAP}_centerline.csv"
sim = Simulator(params, 1, seed=12345, time_step=0.01, integrator=Integrator.RK4)
sim.set_map(str(mapdir / f"{MAP}_map.yaml"), ".png")

c = np.loadtxt(centerline, delimiter=",", comments="#")
x0, y0 = c[0, :2]; th0 = np.arctan2(c[1, 1] - y0, c[1, 0] - x0)
sim.reset(np.array([[x0, y0, th0]]))
obs = sim.step(np.zeros((1, 2)))
planner = Planner(str(centerline), wheelbase=0.33, default_speed=8.0)

poses, scans, speeds, steers = [], [], [], []
t0 = time.time()
lap_done, step = False, 0
start = np.array([x0, y0]); left_start = False
while step < 12000:
    x, y, th = obs['poses_x'][0], obs['poses_y'][0], obs['poses_theta'][0]
    speed, steer = planner.plan(x, y, th, 1.0, 1.0)
    obs = sim.step(np.array([[steer, speed]]))
    step += 1
    poses.append((obs['poses_x'][0], obs['poses_y'][0], obs['poses_theta'][0]))
    speeds.append(obs['linear_vels_x'][0]); steers.append(steer)
    if step % 5 == 0:
        scans.append(np.asarray(obs['scans'][0], dtype=np.float32))
    if obs['collisions'][0]:
        print("collision at step", step); break
    d = np.hypot(obs['poses_x'][0] - x0, obs['poses_y'][0] - y0)
    if d > 10: left_start = True
    if left_start and d < 1.0:
        lap_done = True; break
print(f"{MAP}: lap_done={lap_done} steps={step} sim_time={step*0.01:.2f}s wall={time.time()-t0:.1f}s mean_speed={np.mean(speeds):.2f}")
np.savez_compressed(OUT, poses=np.array(poses), scans=np.array(scans), speeds=np.array(speeds), steers=np.array(steers))
