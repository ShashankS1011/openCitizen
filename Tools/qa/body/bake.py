"""Measures how thick our dressed people are, part by part, for the check and for the solve in the game.

    python3 Tools/qa/body/bake.py            writes Source/SpaceGame/Private/SpaceBodyShapes.inl for every outfit there is
    python3 Tools/qa/body/bake.py --show drifter_averagemale

A solid (chest, belly, hips, a thigh...) is the space between 34 planes in the space of its bone: 16 round it, 8 leaning up, 8 leaning
down and the two ends. A limb is a row of discs along its bone. Straps, buckles and other narrow things that stick out are left out.
Centimetres, kept as quarters. Run it again whenever an outfit is new or has changed its cut.
"""
from concurrent.futures import ProcessPoolExecutor
import sys

import numpy as np

import garments as g

RING = [(np.cos(a), np.sin(a)) for a in np.arange(16) * np.pi / 8.]
S = np.sqrt(.5)
WAYS = np.array([(0., c, s) for c, s in RING] + [(S, S * c, S * s) for c, s in RING[::2]] + [(-S, S * c, S * s) for c, s in RING[::2]] + [(1., 0., 0.), (-1., 0., 0.)])
# solid: the bone it goes with, the bones whose skin it is
SOLIDS = [("pelvis", ["pelvis"]), ("spine_02", ["spine_01", "spine_02"]), ("spine_04", ["spine_03", "spine_04"]), ("spine_05", ["spine_05", "clavicle_l", "clavicle_r"]),
          ("neck_01", ["neck_01", "neck_02"]),
          ("thigh_l", ["thigh_l"]), ("thigh_r", ["thigh_r"]), ("calf_l", ["calf_l"]), ("calf_r", ["calf_r"])]
LIMBS = [("upperarm", "lowerarm"), ("lowerarm", "hand"), ("thigh", "calf"), ("calf", "foot")]
STATIONS = 5  # along a limb: at .1, .3, .5, .7, .9 of its length


def thin(points, cell=1.):
    """One point a centimetre: a dense buckle must not count for more than a plain back."""
    _, first = np.unique(np.floor(points / cell).astype(int), axis=0, return_index=True)
    return points[first]


def solid(o, bone, group, keep=97.):
    ids = np.isin(o.major, [g.BONES.index(b) for b in group])
    points = o.points[ids]
    if len(points) < 60:
        return None
    # Collars and epaulettes over the shoulder are not the chest: the arm lives there.
    if bone == "spine_05":
        points = points[abs(points[:, 0]) < abs(o.at("upperarm_l")[0]) + 1.]
    frame = np.linalg.inv(o.bind[bone])
    local = thin(points @ frame[:3, :3].T + frame[:3, 3])
    return np.percentile(local @ WAYS.T, keep, axis=0)


def limb(o, side, a, b):
    """For each station: how thick the limb is there and where its middle lies beside the bone (in the bone's own Y and Z)."""
    first, last = f"{a}_{side}", f"{b}_{side}"
    group = [g.BONES.index(first)] + ([g.BONES.index(last)] if b in ("foot",) else [])
    points = o.points[np.isin(o.major, group)]
    frame = np.linalg.inv(o.bind[first])
    local = points @ frame[:3, :3].T + frame[:3, 3]
    end = frame[:3, :3] @ o.at(last) + frame[:3, 3]
    length = np.linalg.norm(end)
    along = local @ end / length**2
    out, last_good = [], None
    for k in range(STATIONS):
        t = (k + .5) / STATIONS
        near = local[abs(along - t) < .11]
        row = last_good or (4.5, 0., 0.)
        if len(near) > 30:
            off = near - end * t
            off = off[:, 1:]
            ang = np.floor((np.arctan2(off[:, 1], off[:, 0]) + np.pi) / (np.pi / 6.)).astype(int) % 12
            far = np.array([np.percentile(np.linalg.norm(off[ang == q], axis=1), 80.) if (ang == q).any() else np.nan for q in range(12)])
            if np.isfinite(far).sum() >= 8:
                way = (np.arange(12) + .5) * np.pi / 6. - np.pi
                far = np.where(np.isfinite(far), far, np.nanmedian(far))
                x, y = far * np.cos(way), far * np.sin(way)
                c = np.array([x.mean(), y.mean()]) * 1.0
                row = (float(np.median(np.hypot(x - c[0], y - c[1]))), float(c[0]), float(c[1]))
        out.append(row)
        last_good = row
    return out


def bake(name):
    o = g.Outfit(name)
    solids = [solid(o, *s) for s in SOLIDS]
    limbs = {(side, a): limb(o, side, a, b) for a, b in LIMBS for side in "lr"}
    return o.name, solids, limbs


def text(row):
    name, solids, limbs = row
    q = lambda v: int(np.clip(round(v * 4.), -127, 127 if v < 0 else 254))
    s = ",".join("{" + ",".join(str(int(np.clip(round(v * 4.), -400, 400))) for v in d) + "}" if d is not None else "{}" for d in solids)
    l = ",".join("{" + ",".join("{%d,%d,%d}" % tuple(q(v) for v in st) for st in limbs[side, a]) + "}" for side in "lr" for a, _ in LIMBS)
    return '\t{"%s",{%s},{%s}},' % (name, s, l)


def main():
    if "--show" in sys.argv:
        np.set_printoptions(precision=1, suppress=True, linewidth=220)
        for n in sys.argv[2:]:
            name, solids, limbs = bake(n)
            print(name)
            for (bone, _), d in zip(SOLIDS, solids):
                print(f"{bone:9}", d)
            for k, v in limbs.items():
                print(k, np.array(v))
        return
    names = sorted(p.stem[len("SKM_Orbital_"):] for p in g.SUITS.glob("SKM_Orbital_*.fbx"))
    with ProcessPoolExecutor(6) as pool:
        rows = list(pool.map(bake, names))
    out = g.ROOT / "Source/SpaceGame/Private/SpaceBodyShapes.inl"
    out.write_text("// Written by Tools/qa/body/bake.py from the outfits themselves. Quarters of a centimetre. See there.\n" + "\n".join(map(text, rows)) + "\n")
    print(out, len(rows), "outfits", out.stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
