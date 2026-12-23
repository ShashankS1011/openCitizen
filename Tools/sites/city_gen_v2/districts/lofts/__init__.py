"""Adaptive fittings for the existing three-door Meridian workshop.

Place one fitting at the retained HOST's complete local-to-world transform.
Keep the original interior, collision, registration and gantry. Treat the
fitting as opaque visual-only geometry in the importer and at runtime.
BOUNDS gives the additional mesh extents, excluding the host, in metres.
"""

from functools import partial

from . import walls, yard, roof, feet
from .metal import finishes

HOST = "cdi_sawtooth_workshop_lofts_32m"
VARIANTS = ("prism", "quench", "tidal")
BOUNDS = {
    "loft_prism": ((-16.70484, -14.302, 0.088), (16.70484, 12.732, 21.35294)),
    "loft_quench": ((-16.723, -14.302, 0.088), (16.723, 12.734, 22.4305)),
    "loft_tidal": ((-16.70484, -14.302, 0.088), (16.70484, 12.732, 21.7318)),
}


def draw(m, *, style, omit_flanks=(), omit_roof=()):
    s = finishes(m, style)
    front = m.elevation(0, -12)
    rear = m.moved(y=12, yaw=180, side=-1).elevation()
    roof.pitches(m, s, bays=(i for i in range(4) if i not in omit_roof))
    for q in (front, rear):
        for i in range(4):
            walls.gable(q.moved(-16 + i * 8, 13.2), s, i)
    for d in (-1, 1):
        if d in omit_flanks:
            continue
        walls.flank(m.moved(x=16 * d, yaw=d * 90).elevation(), s)
    walls.loading(front, s)
    yard.plant(rear, s)
    feet.corners(m, s)
    feet.piers(m, s)


def fittings():
    """Yield unprefixed kit names and studio callbacks for urban_blocks.kit.export."""
    for name in VARIANTS:
        yield "loft_" + name, partial(draw, style=name)
