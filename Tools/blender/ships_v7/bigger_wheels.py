"""Larger wheels on the landing legs of the first ships. NumPy only.

The leg of the yard's kit carries two wheels of 42 cm, small under a ship of thirty metres. They grow about the ground they
stand on, outwards from the strut, so that the ship keeps her height and the strut its place; the axle rises with them.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from wyvern_refit_mesh import Glb

HIGH, INNER = .445, .115        # a piece lower than this and beside the strut belongs to a wheel (axes of the part: x across, y up)


def _labels(p, f):
    _, same = np.unique(np.round(p, 4), axis=0, return_inverse=True)
    same = same.reshape(-1)
    g = same[f]
    label = np.arange(same.max()+1)
    while True:
        fresh = label.copy()
        np.minimum.at(fresh, g.reshape(-1), np.repeat(label[g].min(1), 3))
        if (fresh == label).all():
            return label[same]
        label = fresh


def grow(source: Path, target: Path, by=1.36, broad=1.5):
    """Writes the leg with wheels `by` times as high and `broad` times as wide. Returns how many pieces grew."""
    doc, n, axle = Glb(source), 0, .21*(by-1.)
    for mesh in doc.doc["meshes"]:
        for part in mesh["primitives"]:
            p = np.array(doc.read(part["attributes"]["POSITION"]), float)
            f = np.asarray(doc.read(part["indices"])).reshape(-1, 3).astype(int)
            of = _labels(p, f)
            for k in np.unique(of):
                at = of == k
                low, high = p[at].min(0), p[at].max(0)
                if high[1] < HIGH and np.abs(p[at, 0]).min() > INNER and low[0]*high[0] > 0.:
                    p[at] = np.column_stack((np.sign(p[at, 0])*(INNER+.01+(np.abs(p[at, 0])-INNER-.01)*broad), p[at, 1:]*by))
                    n += 1
                elif high[1] < .30 and low[1] > .12 and low[0] < -.2 and high[0] > .2:
                    p[at] = p[at]*(1.22, 1., 1.)+(0., axle, 0.)
            part["attributes"]["POSITION"] = doc.add(p.astype("<f4"), "POSITION")
    if n < 12:
        raise ValueError(f"{source.name}: the wheels are not where they were")
    target.parent.mkdir(parents=True, exist_ok=True)
    doc.write(target)
    return n


def legs(first: Path, output: Path, ship: str, names):
    for name in names:
        grow(first/f"parts/{ship}_v7_{name}.glb", output/f"parts/{ship}_v7_{name}.glb")
