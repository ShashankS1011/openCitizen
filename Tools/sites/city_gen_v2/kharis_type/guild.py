"""Fittings on the original ceramic workshops and Water Guild premises."""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np

from ..kharis_windworks.clay import Kiln
from .foundry import front
from .metalwork import load, site_xyz

SURVEY = json.loads(Path(__file__).with_name("rain.json").read_text())


def house(base, key):
    host = load(base, key)
    for address in SURVEY[key]:
        for i, start, end in address["ranges"]:
            if not (0 <= start < end <= len(host.cuts[i])) or host.cuts[i][start:end].any():
                raise ValueError(f"Invalid title register at {key}")
            host.cuts[i][start:end] = True
    return host


def basis(g, m):
    return g.place(m["at"], axes=np.asarray(m["basis"]))


def datum(host, m, t=None):
    """Original retained surface triangles near the lettering, in the sign's frame."""
    if t is None:
        t = np.concatenate([site_xyz(v)[tri[~mask]] for (v, tri), mask in zip(host.arrays, host.cuts)])
    w, h = m["w"], m["h"]
    q = basis(Kiln(), m)
    t = (t - q.origin) @ q.basis
    lo, hi = np.array([-0.5 * w - 0.25, -0.5 * h - 0.35, -1.0]), np.array([0.5 * w + 0.25, 0.5 * h + 0.35, 0.16])
    return t[((t.max(1) >= lo) & (t.min(1) <= hi)).all(1)]


def cast(t, x, y, front=0.095):
    """Signed depth of the original wall under a rivet, including edges."""
    a, b, c = t.transpose(1, 0, 2)
    u, v = b - a, c - a
    d = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    viable = np.abs(d) > 1.0e-10
    d = np.where(viable, d, 1.0)
    nx = ((x - a[:, 0]) * v[:, 1] - (y - a[:, 1]) * v[:, 0]) / d
    ny = (u[:, 0] * (y - a[:, 1]) - u[:, 1] * (x - a[:, 0])) / d
    z = a[:, 2] + nx * u[:, 2] + ny * v[:, 2]
    live = viable & (nx >= -1.0e-7) & (ny >= -1.0e-7) & (nx + ny <= 1.0000001) & (z <= front)
    return z[live].max(initial=-2.0)


def fitting(key, j):
    from .wayfinding import marks

    p = Kiln()
    address = SURVEY[key][j]
    # The two stock fins face away from one another on a common beam.
    # A single set of hanging counters now carries both directions.
    if address["name"] == "GUILD" and j == 4:
        return p
    marks(basis(p, address), address, key.removeprefix("rh01_"), j)
    return p


# Centre and half-depth of each original doorway at its quatrefoil. In the
# source builder the petals start 0.5 mm clear of the blue ground, and
# the button clears it by 3.5 mm. They were touching a corner of the old
# placard. Give all five a tenon into the retained keystone on both faces.
KEYSTONES = {
    "rh01_register": (-1.725, 2.01, 3.055, 0.3745, 0.0),
    "rh01_ink": (-1.546, 14.35, 3.101, 0.382, 0.0),
    "rh01_clock": (-1.723, 10.349, 3.113, 0.3685, 0.0),
    "rh01_shop": (4.712, 16.126, 3.107, 0.296, -90.0),
}


def _key(p, key):
    if key not in KEYSTONES:
        return
    x, y, z, d, a = KEYSTONES[key]
    for flip in (0.0, 180.0):
        q = front(p.place((x, y, z), yaw=a + flip), 0.0, -d, 0.0)
        for i, j in ((0, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            u, v = 0.042 * i, 0.042 * j
            q.rod((u, v, 0.021), (u, v, 0.041), 0.005, "bronze", 6)


def relief(key):
    p = Kiln()
    _key(p, key)
    for j in range(len(SURVEY[key])):
        for coat, records in fitting(key, j).groups.items():
            p.groups[coat].extend(records)
    return p
