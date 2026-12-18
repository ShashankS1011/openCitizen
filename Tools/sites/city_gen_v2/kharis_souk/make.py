"""Shared drafting rules for the cut openings and the walkable connections.

Work in a right-handed metric frame at the north-west corner of the first
house. +Y points out of its original door. Export each piece in its own
small local frame. The sidecar places those frames, never the source shells.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from math import ceil

import numpy as np

from ..kharis_windworks.clay import Kiln, frame, path, point, turn, unit


@dataclass(frozen=True)
class Dye:
    enamel: str
    band: str
    sail: str
    piping: str
    motif: int
    seed: int


def dye(seed, cool=False):
    # Architecture does not depend on seed. Dyers change clays, hems, weaving
    # patterns and spacing of coloured keys in each neighbouring family's run.
    cool = bool(cool) ^ bool(seed & 1)
    return Dye("lagoon" if cool else "clay", "blue" if cool else "ochre",
               "indigo" if cool else "madder", "linen" if cool else "canvas",
               4 + seed % 3, 6173 * seed + 127 * int(cool))


class Module:
    def __init__(self, key, xyz, yaw=0., slot=""):
        self.key = "ks01_"+key
        self.xyz = np.asarray(xyz, dtype=float)
        self.yaw = yaw
        self.slot = slot
        self.visual = Kiln()
        self.walk = Kiln()

    def bench(self, at=None):
        # Geometry written against the common local floorplan, exported
        # around a nearby pivot. Gate geometry uses visual/walk directly.
        inv = turn(-self.yaw)
        offset = inv @ (np.asarray(at if at is not None else (0., 0., 0.))-self.xyz)
        return self.visual.place(offset, inv), self.walk.place(offset, inv)

    def export(self, folder):
        record = self.visual.export(self.key, folder)
        if not self.walk.groups:
            raise ValueError(f"Missing collision surface in {self.key}")
        c = self.walk.export(self.key+"_c", folder)
        record["collision_triangles"] = c["triangles"]
        record["signature"] = sha256((folder/(self.key+".glb")).read_bytes()
                                    + (folder/(self.key+"_c.glb")).read_bytes()).hexdigest()
        return record


def solid(m, x0, x1, y0, y1, z0, z1, coat="sand", bevel=0.):
    if min(x1-x0, y1-y0, z1-z0) < .0001:
        raise ValueError((x0,x1,y0,y1,z0,z1))
    m.tile(((x0+x1)*.5, (y0+y1)*.5, (z0+z1)*.5),
           (x1-x0, y1-y0, z1-z0), coat, radius=1.5*bevel, bevel=bevel, n=1)


def strip(m, start, end, width, thick, coat="sand"):
    """Exact wedge with vertical end faces. Keep shared floor edges level."""
    a, b = np.asarray(start), np.asarray(end)
    n = unit(np.cross((0., 0., 1.), b-a))*width*.5
    q = np.stack([a-n, b-n, b+n, a+n])
    m.loft((q-(0., 0., thick), q), coat, smooth=False)


def collar(p, a, b, radius, coat, n=12):
    v = np.subtract(b,a)
    p.place(np.add(a,b)*.5, frame(v)).disc((0.,0.,0.), radius,
                                          np.linalg.norm(v), coat, n, b=.004)


def screens(p, start, end, height, dye, up=(0.,0.,1.), plain=False):
    """Copper-bound shear rail with a tensioned line and woven wind guards."""
    a, b = np.asarray(start), np.asarray(end)
    v = np.asarray(up)
    run = b-a
    length = np.linalg.norm(run)
    count = max(1, int(ceil(length/.99)))
    for i in range(count+1):
        q = a + run*i/count
        p.rod(q-v*.037, q+v*height, .025, "bronze")
        collar(p, q+v*.006, q+v*.139, .047, dye.enamel)
        collar(p, q+v*(height-.10), q+v*(height-.022), .034, "brass")
    p.rod(a+v*height, b+v*height, .037, "timber", n=12)
    p.rod(a+v*.164, b+v*.164, .019, "iron")
    for t in (.4, .72):
        p.rod(a+v*t*height, b+v*t*height, .012, "bronze", n=8)
    if plain:
        return
    for i in range(count):
        s = a+run*(i+.07)/count
        e = a+run*(i+.93)/count
        mid = (s+e)*.5
        p.brace(s+v*.196, mid+v*(height-.14), .029, .037, dye.enamel)
        p.brace(e+v*.196, mid+v*(height-.14), .029, .037, dye.enamel)
        for q in (.22, .78):
            p.rod(s*(1-q)+e*q+v*.169, s*(1-q)+e*q+v*.39, .011, "brass", n=7)


def rail(p, c, a, b, dye, height=.989, plain=False):
    screens(p, a, b, height, dye, plain=plain)
    strip(c, np.add(a,(0.,0.,height)), np.add(b,(0.,0.,height)), .065, height+.035)
