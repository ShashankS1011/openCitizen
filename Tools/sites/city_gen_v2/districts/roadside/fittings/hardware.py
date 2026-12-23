"""Shared cast bases, fasteners and lifted ribs. All dimensions in metres."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ....harbour.metal import bend
from ....nightlane.metal import cubic


@dataclass(frozen=True)
class Finish:
    kind: str
    shell: int
    trim: int
    light: int
    center: int
    insert: int


def finish(m, kind):
    # Structural, trim, diffuse light, secondary housing, hand contact.
    recipe = {
        "pearl": (m.hull, m.brass, m.white, m.slate, m.wood),
        "wharf": (m.orange, m.steel, m.amber, m.darkport, m.woodgrain),
        "dusk": (m.cobalt, m.bronze, m.rose, m.graphite, m.indigo),
        "garden": (m.blue, m.brass, m.jade, m.sage, m.timber),
    }
    return Finish(kind, *recipe[kind])


def shoe(m, f, x, *, wide=False):
    """Deep bed key below a gasket, broad casting, proud nuts and drain."""
    w, d = (0.34, 0.401) if wide else (0.204, 0.301)
    p = m.moved(x)
    p.taper(0, 0, 0, w - 0.044, d - 0.048, 0.051, [(-0.137, 0.012), (0.016, 0), (0.044, 0.012)], m.tire)
    p.taper(0, 0, 0, w, d, 0.056, [(0.012, 0.022), (0.03, 0), (0.059, 0.004), (0.067, 0.013)], f.center)
    p.rim(0, 0, 0.038, w + 0.004, d + 0.004, 0.012, 0.059, 0.009, f.trim)
    for i in (-1.0, 1.0):
        for j in (-1.0, 1.0):
            a, b = i * (w * 0.5 - 0.04), j * (d * 0.5 - 0.04)
            p.drum(a, b, 0.067, 0.021, 0.021, 0.011, m.black, 10)
            p.drum(a, b, 0.077, 0.014, 0.014, 0.014, m.steel, 6)
    p.solid(0, 0, -0.028, w - 0.017, d - 0.017, 0.214, cut=0.029)


def pin(p, f, r, n=12):
    """Captive spindle viewed head-on, held by a socket screw."""
    p.drum(0, 0, 0.005, r, r, 0.022, p.tire, n)
    p.ring(0, 0, 0.019, r * 0.91, r * 0.91, r * 0.22, 0.013, f.trim, n)
    p.drum(0, 0, 0.017, r * 0.55, r * 0.55, 0.023, p.steel, 6)
    p.drum(0, 0, 0.028, r * 0.24, r * 0.24, 0.005, p.tire, 6)


def service_patch(p, f, length):
    """A field splint with raised bands, visible fasteners and a lifted hose."""
    p.plate(length, 0.093, 0.015, p.weathered, 0.014)
    for sign in (-1.0, 1.0):
        u = p.moved(x=sign * (length * 0.5 - 0.037))
        u.box(0, 0, 0.016, 0.034, 0.104, 0.015, p.oxide, cut=0.006)
        for j in (-1.0, 1.0):
            u.drum(0, j * 0.035, 0.027, 0.009, 0.009, 0.01, p.steel, 6)
    p.cable(
        cubic(
            (-0.35 * length, 0.02, 0.013),
            (-0.23 * length, -0.057, 0.035),
            (0.20 * length, -0.062, 0.035),
            (0.35 * length, 0.008, 0.013),
            8,
        ),
        0.012,
        p.black,
        6,
    )


def shell(m, f, path, depth, thickness, *, along=(0.0, 1.0, 0.0), light=True):
    """A rolled spar with a milled exposed edge and inset luminous strip."""
    path = np.array(path)
    t = np.broadcast_to(thickness, len(path))
    bend(m, path, depth, t, f.shell, along=along, cut=0.008)
    for side in (-1.0, 1.0):
        edge = path + np.array(along) * (side * depth * 0.5)
        bend(m, edge, 0.015, t * 0.62, f.trim, along=along)
        if light:
            bend(m, edge + np.array(along) * (side * 0.009), 0.008, t * 0.26, f.light, along=along)
