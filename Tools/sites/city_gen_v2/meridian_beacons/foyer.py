"""Shared datums for the six real exhibition rooms.

The entry arcade stays on the CourtCity crossings. The lateral exhibition
route also remains open across the full width of both rooms. Perimeter
screens admit real light between physical fins, with no glass on the lobby.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..meridian_conservatory.casting import edge
from .atelier import curve, ledge
from .catalog import DOOR_X


@dataclass(frozen=True)
class Palette:
    lining: str
    casing: str
    structural: str
    trim: str
    accent: str
    edge: str
    lamps: str
    floor: str


PIGMENT = {
    "sound": Palette("steel", "hull", "cobalt", "brass", "blue", "cobalt", "cyan", "pale"),
    "crucible": Palette("cobalt", "bronze", "shadow", "brass", "orange", "steel", "warm", "slate"),
    "orchard": Palette("timber", "pale", "blue", "bronze", "brass", "hull", "white", "pale"),
}


def inlay(p, g, col):
    """A cast terrazzo lead-in made of through-coloured adjoining blocks.
    No decals or raised trim underfoot. The panels meet at Z +40 mm."""
    if p.collision:
        p.block((0.0, 0.0, -0.36), (22.0, 14.0, 0.8), "pave")
        return
    p.block((0.0, 0.0, -0.414), (22.0, 14.0, 0.692), "pave")
    cuts = [
        0.441,
        1.441,
        1.489,
        1.669,
        1.784,
        2.131,
        4.151,
        4.223,
        4.572,
        8.254,
        8.579,
        8.656,
        10.087,
        10.25,
        11.0,
    ]
    lines = [
        -7.0,
        -6.271,
        -6.206,
        -6.069,
        -5.803,
        -4.137,
        -3.967,
        -3.903,
        -3.672,
        -3.341,
        -3.267,
        -0.723,
        -0.642,
        1.674,
        1.773,
        5.251,
        5.379,
        6.271,
        6.321,
        7.0,
    ]
    for mirror in (False, True):
        q = p.place(mirror=mirror)
        for i, (x0, x1) in enumerate(zip(cuts[:-1], cuts[1:], strict=True)):
            for j, (ya, yb) in enumerate(zip(lines[:-1], lines[1:], strict=True)):
                x, y = 0.5 * (x0 + x1), 0.5 * (ya + yb)
                w, d = x1 - x0, yb - ya
                coat = "pave"
                if j in (1, 6, 17) or i in (1, 6, 10):
                    coat = col.trim
                elif j in (2, 5) or i in (2, 12):
                    coat = col.edge
                elif j == 4:
                    coat = "pale"
                elif i < 4:
                    coat = "pale" if i == 0 else "slate"
                elif i in (7, 8, 9) and 6 < j <= 9:
                    coat = col.structural if j == 8 else col.trim
                elif y > -3.142:
                    if d < 0.146:
                        coat = col.edge if j == 13 else col.trim
                    elif i == 5 or i == 11:
                        coat = "slate" if col.floor != "slate" else "pave"
                    else:
                        coat = col.floor
                q.block((x, y, -0.027), (w, d, 0.134), coat)

    # A narrow shifting double line in the central concourse.
    ys = np.linspace(-7.0, 7.0, 33)
    if g.family == "sound":
        centre = 0.174 * np.sin(ys * 1.426)
    elif g.family == "crucible":
        centre = 0.126 * (1.0 - 2.0 * np.abs(np.indices(ys.shape)[0] % 8 - 4.0) / 4.0)
    else:
        centre = 0.196 * np.sin(ys * 0.852)
    marks = np.column_stack(
        [ys * 0.0 - 0.441, centre - 0.139, centre - 0.107, centre + 0.107, centre + 0.139, ys * 0.0 + 0.441]
    )
    for j, (a, b) in enumerate(zip(marks[:-1], marks[1:], strict=True)):
        y0, y1 = ys[j : j + 2]
        for i, coat in enumerate(("pale", col.trim, col.accent, col.trim, "pale")):
            p.polygon([(a[i], y0), (a[i + 1], y0), (b[i + 1], y1), (b[i], y1)], -0.087, 0.04, coat)


def lamp(p, light, col):
    """A hung crossbar matching the engine emitter to the lower face."""
    x, y, z = light["point"]
    q = p.place((x, y, z))
    w, d = light["width_m"], light["height_m"]
    h = 5.27 - z
    if p.collision:
        q.block((0.0, 0.0, 0.117), (w + 0.181, d + 0.18, 0.181), "steel")
    else:
        coat = "warm" if light["colour"][0] == 1.0 else "white"
        q.tile((0.0, 0.0, 0.137), (w + 0.246, d + 0.18, 0.143), col.structural, 0.123, 0.029, 3)
        q.tile((0.0, 0.0, 0.076), (w + 0.097, d + 0.097, 0.067), col.trim, 0.071, 0.011, 2)
        q.tile((0.0, 0.0, 0.046), (w, d, 0.038), coat, 0.053, 0.006, 3)
    for u in (-1, 1):
        s = w * u
        q.brace((s * 0.357, 0.0, 0.146), (s * 0.261, 0.0, h), 0.086, 0.092, "steel", bevel=0.0)
        if not p.collision:
            q.block((s * 0.268, 0.0, h - 0.086), (0.274, 0.198, 0.131), col.casing)
            q.disc((s * 0.354, 0.0, 0.232), 0.096, 0.084, col.trim, 12)
            q.block((s * 0.476, 0.0, 0.196), (0.058, d + 0.137, 0.084), "steel")


def soffit(p, g, col):
    foundry = g.family == "crucible"
    outline = edge(21.281, 13.18, 0.967) if foundry else curve(21.253, 13.126, 24, 0.41)
    if p.collision:
        ledge(p, outline, [(5.117, -0.258), (5.476, 0.194), (5.973, 0.014)], "hull")
    else:
        ledge(
            p,
            outline,
            [
                (5.158, -0.274),
                (5.244, -0.044),
                (5.318, 0.077),
                (5.415, 0.14),
                (5.463, 0.187),
                (5.521, 0.183),
                (5.78, 0.082),
                (5.816, 0.112),
                (5.919, 0.087),
                (5.977, 0.019),
            ],
            [
                col.lining,
                col.structural,
                col.casing,
                col.trim,
                col.lamps,
                col.casing,
                col.structural,
                col.accent,
                col.lining,
            ],
            smooth=not foundry,
        )
        # The crossing is carried between the arch crowns and two
        # longitudinal beams. Leave the exact three light sockets clear.
        for s in (-1.0, 1.0):
            for x in (0.826, 1.936, 4.32, 8.45):
                p.block((x * s, 0.01, 5.129), (0.167, 12.433, 0.221), col.structural)
                coat = col.trim if x < 1.0 else "steel"
                p.block((x * s, 0.01, 5.036), (0.085, 12.459, 0.087), coat)
            for i in range(15):
                y = -5.093 + i * 0.726
                p.block((6.401 * s, y, 5.143), (8.434, 0.092, 0.093), col.casing if i % 4 else col.trim)
            # Thin luminous fillets set in the crossing.
            for y, k in ((-4.41, 1.773), (2.437, 2.09), (5.059, 1.323)):
                p.block((s * 0.82, y, 4.995), (0.088, k, 0.044), col.lamps)
    for light in g.lights():
        lamp(p, light, col)


def wing(p, g, col):
    """Exterior returns. The north corner closes against the through arch."""
    from .sunbreaks import screen

    screen(p.place((6.473, 6.48, 0.0)), g, col, 6.85, False)
    screen(p.place((10.52, 1.488, 0.0), yaw=-90.0), g, col, 8.62, True)
    for x, y in ((10.193, 6.102), (10.137, -3.203)):
        q = p.place((x, y, 0.0))
        if p.collision:
            q.block((0.0, 0.0, 2.627), (1.118, 1.116, 5.281), col.structural)
            continue
        q.tile((0.0, 0.0, 2.631), (1.123, 1.144, 5.312), col.structural, 0.247, 0.086, 2)
        for z, h in ((0.211, 0.37), (1.336, 0.128), (4.026, 0.162), (5.017, 0.299)):
            q.tile((0.0, 0.0, z), (1.288, 1.288, h), col.trim if h < 0.3 else col.casing, 0.266, 0.034, 2)
        q.block((0.531, 0.0, 2.793), (0.147, 0.397, 2.811), col.lining)
        q.block((0.609, 0.0, 2.671), (0.036, 0.063, 2.332), col.lamps)


def build(p, g):
    from . import fitting, thresholds

    col = PIGMENT[g.family]
    inlay(p, g, col)
    soffit(p, g, col)
    for s in (-1, 1):
        a = p.place(mirror=s < 0)
        wing(a, g, col)
        thresholds.door(a.place((DOOR_X, -3.49, 0.0)), g, col)
        fitting.room(a.place((DOOR_X, 0.0, 0.0)), g, col, s)
    for rear in (False, True):
        thresholds.concourse(p.place((0.0, 6.418 if rear else -6.401, 0.0), yaw=180.0 * rear), g, col, rear)
