"""The body of the armoured Wyvern: the second one's outline cut into flat facets. NumPy only. Metres, +X forward, +Y port.

wyvern2_hull.py rounds its sections; under armour that looked like barrels. Here the flank is one plane from the sill to a
sharp edge at the back, the back a broad flat with a hand of crown, and the engines have a level upper face. Nothing moves by
more than 15 cm, the glass and its sill not at all, so the rooms, the ramp, the gear, the bays and the collision still fit.
"""
from __future__ import annotations

from contextlib import contextmanager

import numpy as np

try:
    from . import wyvern2_hull as first
    from .ship_lines import Blade, Body
except ImportError:
    import wyvern2_hull as first
    from ship_lines import Blade, Body

# As in wyvern2_hull: x, belly edge, chine, shoulder, edge of the back (y, z each), top.
HULL = [
    (first.STERN, 2.60, .06, 4.10, .80, 2.06, 1.34, 1.62, 2.42, 2.49),
    (-6.20, 2.95, -.14, 4.55, .72, 2.19, 1.33, 1.71, 2.64, 2.72),
    (-4.60, 3.62, -.37, 4.95, .62, 2.35, 1.32, 1.80, 2.81, 2.91),
    (-3.10, 3.97, -.45, 4.98, .57, 2.42, 1.31, 1.84, 2.87, 2.98),
    (-1.30, 3.97, -.45, 4.80, .52, 2.46, 1.30, 1.86, 2.90, 3.02),
    (+0.60, 3.50, -.45, 4.25, .47, 2.48, 1.28, 1.88, 2.91, 3.03),
    (+2.20, 3.02, -.45, 3.50, .43, 2.47, 1.25, 1.88, 2.88, 3.01),
    (+3.25, 2.87, -.45, 3.10, .42, 2.44, 1.22, 1.84, 2.82, 2.96),
    (+4.20, 2.80, -.45, 3.02, .40, 2.28, 1.16, 1.70, 2.72, 2.87),
    (+5.10, 2.18, -.45, 2.62, .32, 2.00, 1.09, 1.50, 2.52, 2.68),
    *first.HULL[10:]]
# How much of each edge is broken: belly, chine, shoulder and back are sharp now, only the crown stays soft.
BROKEN = (0., .06, .020, .05, .045, .30)
HULL_AT = Body(HULL, broken=BROKEN, arch=first.ARCH, over=((4.72, 5.27), (8.9, 9.25)), step=(.16, .08), curve=(.80, .90))

ENGINE = [
    (first.EXHAUST, .50, .76, .80, 1.16, .80, 1.78, .52, 2.22, 2.25),
    (-7.60, .58, .62, .95, 1.10, .93, 1.84, .60, 2.34, 2.38),
    (-5.60, .70, .42, 1.13, 1.02, 1.07, 1.90, .70, 2.49, 2.54),
    (-2.60, .78, .32, 1.24, .97, 1.16, 1.90, .78, 2.58, 2.63),
    (+0.40, .80, .32, 1.23, .97, 1.16, 1.86, .82, 2.52, 2.57),
    (+2.40, .80, .42, 1.16, 1.02, 1.10, 1.78, .82, 2.31, 2.36),
    (+3.60, .80, .54, 1.08, 1.07, 1.03, 1.69, .82, 2.09, 2.13),
    (first.INTAKE, .80, .60, 1.03, 1.10, .99, 1.63, .81, 1.95, 1.98)]
ENGINE_PORT = first.Engine(ENGINE, middle=((0., first.ENGINE_AT),), broken=(0., .07, .06, .06, .06, .30), step=(.16, .06))
WING_PORT, FIN_PORT = Blade(first.rows(first.WING), step=(.05, .20)), Blade(first.rows(first.FIN))


@contextmanager
def laid():
    """The builders of wyvern2_hull work on these lines while this is open."""
    mine = {"HULL_AT": HULL_AT, "ENGINE_PORT": ENGINE_PORT, "WING_PORT": WING_PORT, "FIN_PORT": FIN_PORT, "snout": lambda *a, **kw: None, "port": lambda *a, **kw: None}
    was = {name: getattr(first, name) for name in mine}
    try:
        for name, value in mine.items():
            setattr(first, name, value)
        yield
    finally:
        for name, value in was.items():
            setattr(first, name, value)


def furthest(body, old, x, s):
    """How far two bodies lie apart, for the test that the outline stays what it was."""
    return float(np.linalg.norm(body._over(x, s)-old._over(x, s), axis=-1).max())
