"""Usage: python3 tools/f1tenth_digitize.py ~/projects/F1Tenth/full_rl assets/f1tenth/training_curves.json

Recover the moving-average curve and raw envelope from a TensorBoard-export PNG.

Calibration: the raw (blue) curve spans exactly [min, max] of the logged values (from *_stats.txt)
vertically, and the first..last logged point horizontally.
"""
import re, sys, json
import numpy as np
from PIL import Image
from scipy import ndimage

def stats(path):
    t = open(path).read()
    g = lambda k: float(re.search(k + r": ([-\d.e]+)", t).group(1))
    return g("Min value"), g("Max value"), int(g("Total data points"))

def digitize(png, statsfile, n=240):
    vmin, vmax, npts = stats(statsfile)
    a = np.asarray(Image.open(png).convert("RGB")).astype(np.int32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    blue = (b - np.maximum(r, g) > 30) & (b > 120)
    orange = (r - b > 80) & (r > 170) & (g > 90) & (g < 175)
    lab, k = ndimage.label(blue, structure=np.ones((3, 3)))
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, k + 1))
    objs = ndimage.find_objects(lab)
    keep = []
    for i, sl in enumerate(objs, start=1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        is_legend_sample = h < 25 and w < 260          # short flat line in the legend box
        if sizes[i - 1] >= 40 and not is_legend_sample:
            keep.append(i)
    main = np.isin(lab, keep)
    # include all blue pixels within the main component's bounding box rows (raw line has gaps between spikes)
    ys, xs = np.where(main)
    x0, x1 = xs.min(), xs.max()
    near = ndimage.binary_dilation(main, iterations=25)
    blue_all = blue & near
    # line half-width: median vertical run of orange pixels
    runs = []
    for c in range(x0, x1, 7):
        col = np.where(orange[:, c] & near[:, c])[0]
        if len(col):
            splits = np.split(col, np.where(np.diff(col) > 1)[0] + 1)
            runs += [len(s) for s in splits]
    hw = (np.median(runs) / 2) if runs else 4
    ytop = np.where(blue_all.any(1))[0].min() + hw
    ybot = np.where(blue_all.any(1))[0].max() - hw
    xa, xb = x0 + hw, x1 - hw
    to_v = lambda y: vmax - (y - ytop) / (ybot - ytop) * (vmax - vmin)
    to_p = lambda x: (x - xa) / (xb - xa)
    cols = np.arange(int(xa), int(xb) + 1)
    ma, lo, hi = [], [], []
    orange_near = orange & near
    for c in cols:
        o = np.where(orange_near[:, c])[0]
        bl = np.where(blue_all[:, c])[0]
        lo_px = bl.max() - hw if len(bl) else np.nan
        hi_px = bl.min() + hw if len(bl) else np.nan
        mv = np.median(o) if len(o) >= 3 else np.nan
        if len(bl) and not (hi_px - hw <= mv <= lo_px + hw):
            mv = np.nan          # a moving average can't leave the raw band
        ma.append(mv); lo.append(lo_px); hi.append(hi_px)
    ma, lo, hi = map(np.array, (ma, lo, hi))
    p = to_p(cols)
    def resample(y):
        ok = ~np.isnan(y)
        grid = np.linspace(p[ok].min(), p[ok].max(), n)
        return grid, np.interp(grid, p[ok], to_v(y[ok]))
    gp, gma = resample(ma)
    _, glo = resample(lo); _, ghi = resample(hi)
    return dict(p=gp.tolist(), ma=gma.tolist(), lo=np.interp(gp, *resample(lo)).tolist(), hi=np.interp(gp, *resample(hi)).tolist(),
                vmin=vmin, vmax=vmax, npts=npts, hw=float(hw), calib=[float(xa), float(xb), float(ytop), float(ybot)])

if __name__ == "__main__":
    root = sys.argv[1]; out = sys.argv[2]
    res = {}
    for algo in ("td3", "sac"):
        for m in ("Training_Reward_Mean", "Critic_TD_Error", "Critic_Q1_Mean", "Policy_Speed_Std"):
            d = f"{root}/{algo}/data/plots/tensorboard_exports"
            res[f"{algo}/{m}"] = digitize(f"{d}/{m}.png", f"{d}/{m}_stats.txt")
            r = res[f"{algo}/{m}"]
            print(f"{algo:4} {m:22} hw={r['hw']:.1f} MA start={r['ma'][0]:.3f} end={r['ma'][-1]:.3f}  range=[{r['vmin']:.3f},{r['vmax']:.3f}]")
    json.dump(res, open(out, "w"))
