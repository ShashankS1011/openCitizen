"""Two tileable pictures of noise from which M_ShipArmour paints wear, dirt and streaks. NumPy and Pillow.

    python3 Tools/assets/build_ship_wear.py [<folder>]

T_ShipWearFar  (8 m across): broad unevenness, blotches, streaks along u.
T_ShipWearNear (2 m across): chips, grain, patches that break up a worn edge.
Every channel is spread like the noise of the Blender preview (a bell curve round one half), so that its thresholds hold in the
game as well. They are stored twice as steep: value = .25+.5*channel.
"""
from __future__ import annotations

import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np

OUT = Path(__file__).resolve().parents[2]/"SourceAssets/generated/ships_v7/wear"
SIDE = 2048
# Cells across the picture (u, v), octaves, how much each finer one keeps, and the spread the preview has.
FAR = ((7, 7, 6, .6, .0640), (44, 44, 6, .6, .0640), (4, 56, 6, .6, .0640))
NEAR = ((32, 32, 10, .72, .0515), (76, 76, 8, .6, .0629), (5, 5, 6, .6, .0640))


def perlin(nu, nv, rng, side=SIDE):
    """Gradient noise with nu by nv cells that meets itself at the edges."""
    a = rng.uniform(0., 2.*np.pi, (nv, nu))
    gu, gv = np.cos(a), np.sin(a)
    u, v = np.arange(side)*nu/side, np.arange(side)*nv/side
    i, j = u.astype(int), v.astype(int)
    fu, fv = (u-i)[None, :], (v-j)[:, None]
    su, sv = fu**3*(fu*(fu*6.-15.)+10.), fv**3*(fv*(fv*6.-15.)+10.)
    at = lambda b, c: gu[(j+c) % nv][:, (i+b) % nu]*(fu-b)+gv[(j+c) % nv][:, (i+b) % nu]*(fv-c)
    low, high = at(0, 0)*(1.-su)+at(1, 0)*su, at(0, 1)*(1.-su)+at(1, 1)*su
    return low*(1.-sv)+high*sv


def channel(spec, rng):
    nu, nv, octaves, keep, spread = spec
    total, weight = np.zeros((SIDE, SIDE)), 1.
    for _ in range(octaves):
        if max(nu, nv) > SIDE//3:
            break
        total += perlin(nu, nv, rng)*weight
        nu, nv, weight = nu*2, nv*2, weight*keep
    # By rank onto the bell curve.
    bell = NormalDist(.5, spread)
    ranks = np.empty(total.size)
    ranks[np.argsort(total, axis=None)] = (np.arange(total.size)+.5)/total.size
    table = np.linspace(1e-6, 1.-1e-6, 4097)
    value = np.interp(ranks, table, [bell.inv_cdf(q) for q in table]).reshape(total.shape)
    return np.clip(np.round((value-.25)*2.*255.), 0, 255).astype(np.uint8)


def main(out=OUT):
    from PIL import Image
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for seed, (name, specs) in enumerate((("T_ShipWearFar", FAR), ("T_ShipWearNear", NEAR))):
        rng = np.random.default_rng(4100+seed)
        Image.fromarray(np.stack([channel(s, rng) for s in specs], -1)).save(out/f"{name}.png", optimize=True)
        print(out/f"{name}.png")


if __name__ == "__main__":
    main(*sys.argv[1:2])
