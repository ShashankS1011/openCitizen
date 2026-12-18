"""Weather returns inside the ends of the ground-floor display openings.

Small pavilions face each other closely. The trailing shutter is taller on
the exposed pier. Stalls serving through the side retain a wide aperture.
All hinges and stays are captive between the slab edge and the workbench.
"""

from __future__ import annotations

import numpy as np

from ..kharis_windworks.clay import point
from .joinery import fit

# Return ends, as a fraction of the side span from the middle to either
# post. Negative marks the front post. Keep room for seated visitors and
# for the water connection on the condenser bank.
REVEAL = {
    "tideglaze": ((0.14, 0.924), (0.56, 0.924)),
    "saltstill": ((0.657, 0.924), (-0.924, -0.347)),
    "leaftea": ((0.465, 0.924), (0.194, 0.924)),
    "rainfruit": ((0.267, 0.924), (-0.924, -0.298)),
    "chartroom": ((0.119, 0.924), (-0.924, -0.482)),
    "loftworks": ((0.376, 0.924), (0.213, 0.924)),
    "clockwork": ((0.36, 0.924), (0.271, 0.924)),
    "ropeyard": ((-0.924, -0.328), (0.523, 0.924)),
    "seedbank": ((-0.924, -0.213), (0.34, 0.924)),
    "soundings": ((0.48, 0.924), (-0.924, -0.405)),
}


def shutter(p, g, c, edge, sign, low, high):
    x0, x1 = REVEAL[g.family][int(sign > 0)]
    end = edge * (x0 if x0 < 0.0 else x1)
    face = edge * (x1 if x0 < 0.0 else x0)
    width = abs(end - face)
    # Positive local X toward the exposed hinge in the middle.
    q = p.place((end, 0.0, low + 0.043), mirror=end > 0.0)
    h = high - low + 0.026
    if p.collision:
        q.block((width * 0.5, -0.035, h * 0.5), (width, 0.115, h), c.body)
        return
    # Stiles clasp the sill, the upper channel and a tactile release.
    for step in (0.051, width - 0.051):
        q.tile((step, -0.046, h * 0.51), (0.09, 0.161, h * 1.063), c.shoe, 0.029, 0.009, 1)
        q.block((step, -0.127, h * 0.417), (0.035, 0.029, h * 0.723), c.pin)
    for z in (0.051, h - 0.059):
        q.tile((width * 0.5, -0.062, z), (width, 0.167, 0.129), c.body, 0.044, 0.009, 1)
        q.block((width * 0.5, -0.142, z), (0.947 * width, 0.035, 0.051), c.pin)
    # Shallow, folded silk or satin sheet between bronze battens.
    n = max(3, round(width / 0.139))
    a = np.linspace(0.044, width - 0.044, n * 2 + 1)
    y = -0.068 - 0.029 * np.cos(np.pi * np.arange(len(a)))
    vertical = g.family in ("clockwork", "seedbank", "leaftea", "rainfruit", "ropeyard")
    if vertical:
        skin = point(a, y, np.array([0.047, h - 0.052])[:, None])
    else:
        b = np.linspace(0.043, h - 0.047, 17)
        y = -0.072 - 0.038 * np.cos(np.pi * np.arange(len(b)))
        skin = point(np.array([0.057, width - 0.057]), y[:, None], b[:, None])
    q.ribbon(skin, skin + [0.0, 0.053, 0.0], c.lining, c.body, c.pin)
    # The stop tab's notch, a narrow lamp and pressure latch.
    end_x = width - 0.061
    q.tile((end_x, -0.125, h * 0.441), (0.173, 0.128, 0.204), c.body, 0.032, 0.011, 1)
    fit(q, (end_x, -0.18, h * 0.441), 0.056, c.pin, edge=c.accent)
    q.block((end_x, -0.132, h * 0.664), (0.037, 0.056, h * 0.217), c.lamp2)
    if width < 0.61:
        return
    for k in range(2 if g.width == 12 else 1):
        z = h * (0.244 + 0.429 * k)
        q.tile((width * 0.5, -0.117, z), (width - 0.064, 0.091, 0.074), c.shoe, 0.021, 0.0, 1)
        for x in (0.114, width - 0.114):
            fit(q, (x, -0.151, z), 0.028, c.pin)
