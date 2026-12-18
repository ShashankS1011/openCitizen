"""Paired downlights. Use the same support and glass aperture for each light record."""

from __future__ import annotations

import numpy as np

from ..kharis_windworks.clay import path, unit
from .catalog import DOWNLIGHT
from .casting import UP


def build(p, g):
    height = DOWNLIGHT[g.family][2]
    for lamp in g.lights():
        x = unit(lamp["axis"])
        v = p.place(lamp["point"], np.stack((x, np.cross(UP, x), UP), axis=1))
        w, d = lamp["width_m"], lamp["height_m"]
        if p.collision:
            v.tile((0.0, 0.0, 0.081), (w + 0.046, d + 0.046, 0.096), "shadow", radius=0.0, bevel=0.0)
            v.tile(
                (0.0, 0.0, 0.5 * height + 0.061), (0.111, 0.083, height - 0.099), "shadow", radius=0.0, bevel=0.0
            )
            continue
        trim = "bronze" if g.warm else "cobalt"
        # The Rect source is 27 mm below the actual luminous ceramic. Both
        # halves of the yoke land on the solid aluminium back of the light.
        v.tile((0.0, 0.0, 0.088), (w + 0.058, d + 0.058, 0.089), trim, 0.063, 0.014, n=4)
        v.tile((0.0, 0.0, 0.052), (w + 0.022, d + 0.022, 0.032), "steel", 0.049, 0.006, n=3)
        v.tile((0.0, 0.0, 0.041), (w, d, 0.028), "warm" if g.warm else "white", 0.034, 0.006, n=3)
        v.disc((0.0, 0.0, height - 0.017), 0.087, 0.112, "steel", n=16, b=0.008)
        v.disc((0.0, 0.0, height - 0.061), 0.092, 0.031, trim, n=16, b=0.004)
        for j in (-1.0, 1.0):
            q = path(
                (0.312 * j * w, 0.0, 0.092),
                (0.303 * j * w, 0.0, 0.184),
                (0.104 * j * w, 0.0, height - 0.12),
                (0.026 * j, 0.0, height - 0.047),
                n=9,
            )
            v.oval_bar(q, 0.036, 0.059, "steel", n=8, guide=(0.0, 1.0, 0.0))
            v.tile((j * (w * 0.5 - 0.048), 0.0, 0.133), (0.041, d * 0.615, 0.031), "brass", 0.016, 0.004)
