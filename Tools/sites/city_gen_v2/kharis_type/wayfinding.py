"""Fine foundry and stonework in the Rain House.

Directly pin the door capitals to the plaster and the type on each basin to
its woodwork. New metalwork never changes any fixture, moving part, course
marker or interaction. Arrow stems are the original geometry.
"""

from __future__ import annotations

from .foundry import title
from . import seals, rainwork

BUSINESSES = {"RAIN HOUSE", "GUILD", "POTTER", "WIND TEA", "WIND PRESS", "OLD MEDINA"}
# Back face of the original solid, including a small embedded tenon.
# The column under the arrows is one of the existing adobe wall modules.
# Recessed door spandrels need longer pins than the pressed metal gauges.
PORTALS = {
    "register": (-0.123, -0.111),
    "clock": (-0.103, -0.103),
    "ink": (-0.119, -0.111),
    "wash": (-0.086,),
    "shop": (-0.22, -0.21),
}


def _lintel(g, m, base, key, j):
    # The door crest is part of the original arch. Keep the lettering over
    # its top point, with a central valley where the glazing pins come through.
    w, h = m["w"], m["h"]
    line = m["name"]
    # The older lintels were behind the actual cross-ties. Seat these
    # on the exposed timber faces, clear of the raised bands. The market
    # beam is on rh01_span and the loft beam is on rh01_clock.
    beam = {
        ("register", 1): (0.146, 0.185, -0.012, 0.17),
        ("clock", 1): (0.296, 0.356, -0.069, 0.126),
        ("ink", 0): (0.245, 0.297, -0.021, 0.136),
        ("shop", 0): (0.174, 0.213, -0.17, 0.124),
    }.get((key, j))
    z = base + 0.018
    y = 0.079
    r = 0.078 if w > 2.0 else 0.066
    small = h * 0.457
    gap = 0.346
    if beam:
        base, z, y, small = beam
    elif key == "register" and j == 0:
        # The retained plaster soffit is only 21 mm above the old centre.
        # Split neatly either side of the original quatrefoil keystone.
        z, y, small, gap = -0.007, -0.131, 0.137, 2.057
    elif key == "shop":
        z, y, small, gap = 0.009, 0.047, 0.157, 0.716
    elif key == "diverter":
        z, y = 0.017, 0.068
    elif line == "BASINS":
        small = 0.184
        z, y = -0.053, 0.0
    tint = "blue" if any(word in line for word in ("CLOCK", "TEA", "BASINS", "WELLS")) else "clay"
    q = g.place((0.0, y, z))
    title(
        q,
        line,
        w - (0.234 if key == "register" and not j else 0.437),
        small,
        0.029,
        leading=1.056,
        tracking=0.183,
        gap=gap,
        face="slip" if key == "wash" or beam else "linen",
        lip="bronze",
        back=lambda x, y: base - z,
        from_top=bool(beam),
    )
    for s in (-1.0, 1.0):
        x = s * (0.5 * w - (0.054 if gap > 1.5 else 0.102))
        g.rod((x, y, base), (x, y, z + 0.006), 0.012, "bronze", 6)
        u = g.place((x, y, z))
        seals.drop(u, 0.0, 0.0, 0.0, r, tint, -22.0 * s)
        seals.rivet(u, 0.0, -0.007, 0.014, 0.014)
        # A small pair of end stops like the ferrules on the glazed arch.
        for side in (-1.0, 1.0):
            v = side * r * 0.985
            u.rod((0.0, 0.0, -0.014), (0.0, v, -0.014), 0.007, "bronze", 6)
            seals.rivet(u, 0.0, v, -0.011, 0.013)


def _eyelet(g, x, y, z, face=0.0):
    g.rod((x, y, z), (x, y, face), 0.013, "iron", 7)
    g.disc((x, y, face), 0.031, 0.029, "bronze", 9)
    seals.rivet(g, x, y, face + 0.016, 0.017)


def _hanging(g, m, back, y, *, x0=0.0, width=0.788, height=0.52, move=0.0, front=0.021, eyes=None, peg_y=None):
    """Attach a weighted line to the existing crosspiece, case or timber."""
    w, h = m["w"], m["h"]
    z = front - 0.028
    half = w * width * 0.51
    if eyes is None:
        eyes = (-half, half)
    lo = min(min(eyes), x0 - half) - 0.018
    hi = max(max(eyes), x0 + half) + 0.018
    g.rod((lo, y, z), (hi, y, z), min(0.016, h * 0.04), "bronze", 8)
    for x in eyes:
        py = peg_y if peg_y is not None else y
        _eyelet(g, x, py, back, z)
        if abs(py - y) > 0.001:
            g.rod((x, py, z), (x, y, z), 0.012, "iron", 6)
    q = g.place((x0, move, front))
    title(
        q,
        m["name"],
        w * width,
        h * height,
        min(0.034, h * 0.09),
        leading=1.062,
        tracking=0.18,
        back=(y - move, z - front),
    )
    if m["sub"]:
        sub = g.place((x0, -0.134, front))
        title(sub, m["sub"], w * 0.65, 0.073, 0.019, tracking=0.211, face="linen", back=(y + 0.134, z - front))


def _stair(g, m, j):
    # Existing brass arrow sits below the mounting timber. A single
    # vertical fork goes through its centre without obscuring the head.
    _hanging(g, m, -0.057, -0.114, width=0.727, move=0.031, front=0.066, eyes=(-0.465, 0.465), peg_y=0.0)
    g.rod((0.0, -0.113, 0.038), (0.0, -0.383, -0.004), 0.012, "bronze", 6)
    for s in (-1.0, 1.0):
        seals.curve(g, ((s * 0.303, -0.114), (s * 0.142, -0.139), (0.0, -0.309)), 0.033, 0.009, "brass", 8)
    g.rod((0.0, -0.288, 0.033), (0.0, -0.374, 0.0), 0.012, "bronze", 7)


def _arrows(g, m, j):
    # The existing arrows on both direction lines retain their headings.
    lower = j == 6
    x = -1.06 if lower else 1.044
    y = -0.003 if lower else 0.002
    arm = 0.284 if lower else -0.241
    _hanging(
        g, m, -0.258, -0.125, x0=arm, width=0.657, height=0.51, move=0.013, front=0.012, eyes=(-1.054, 1.043)
    )
    g.rod((x, -0.122, -0.02), (x, y, 0.082), 0.013, "iron", 6)
    seals.loop(g, x, y, 0.052, 0.148, 0.009, "lagoon" if lower else "brass", n=18)
    g.rod((x, -0.145, 0.051), (x, -0.113, -0.018), 0.009, "bronze", 6)


def _gauges(g, m):
    h = m["h"]
    # A matching front to the original enamel spokes and selector.
    w = m["w"]
    name = m["name"]
    small = w < 1.0
    depth = 0.014 if small else 0.024
    shift = 0.05 if m["sub"] else 0.0
    z = -0.006 if name != "DIVERT" else 0.015
    q = g.place((0.0, shift, z))
    title(
        q,
        name,
        w * 0.781,
        h * (0.354 if m["sub"] else 0.512),
        depth,
        tracking=0.164,
        face="linen",
        back=lambda x, y: -0.18 - z,
    )
    if m["sub"]:
        title(g.place((0.0, -0.114, z)), m["sub"], 0.514, 0.068, 0.016, face="slip", back=lambda x, y: -0.18 - z)
    tint = {"INDIGO": "blue", "KILN": "clay", "GARDEN": "lagoon"}.get(name, "brass")
    for side in (-1.0, 1.0):
        x = w * 0.455 * side
        g.rod((x, 0.0, -0.19), (x, 0.0, z), 0.009, "bronze", 6)
        seals.drop(g, x, 0.0, z + 0.005, h * 0.229, tint)
        seals.rivet(g, x, -0.009, z + 0.0057 + 0.16 * h * 0.229, 0.011)


def marks(g, m, key, j):
    name = m["name"]
    if name in BUSINESSES:
        rainwork.shop(g, m)
    elif key in PORTALS:
        _lintel(g, m, PORTALS[key][j], key, j)
    elif key == "stair":
        _stair(g, m, j)
    elif key == "diverter" and j in (5, 6):
        _arrows(g, m, j)
    elif key == "diverter" and j == 7:
        _lintel(g, m, -0.19, key, j)
    elif key in ("taps", "diverter"):
        _gauges(g.place((0.0, -0.064, 0.0)) if key == "taps" else g, m)
    elif name == "MINT TEA":
        _hanging(g, m, -0.092, -0.146, x0=-0.145, width=0.613, move=0.02, front=0.081, eyes=(-0.71, 0.59))
        g.rod((0.575, -0.142, 0.053), (0.576, 0.0, 0.041), 0.012, "iron", 7)
        seals.loop(g, 0.576, 0.0, 0.025, 0.157, 0.012, "bronze", n=18)
    elif name == "DYE":
        # This one is over a small service shelf, directly above the
        # hanging lamp. Carry its stem off the wall on the same shoe.
        _hanging(g, m, -0.312, -0.105, width=0.749, move=0.039, front=0.126, eyes=(-0.422, 0.422))
        g.rod((-0.107, -0.106, 0.101), (-0.107, 0.0, 0.086), 0.013, "bronze", 8)
    elif name in ("WATER SEAL", "SOAK PANS", "KILN", "SEAL", "MEASURE", "CUPBOARD", "BELL ORDERS"):
        base = {
            "WATER SEAL": -0.176,
            "SOAK PANS": -0.088,
            "KILN": -0.106,
            "SEAL": -0.11,
            "MEASURE": -0.149,
            "CUPBOARD": -0.06,
            "BELL ORDERS": -0.019,
        }[name]
        dual = bool(m["sub"])
        _hanging(
            g,
            m,
            base,
            -0.048 if dual else -0.141,
            width=0.801,
            move=0.076 if dual else 0.008,
            height=0.361 if dual else 0.497,
            front=0.039 if name == "BELL ORDERS" else 0.008,
            peg_y=0.0 if name != "SOAK PANS" else 0.105,
        )
        if name == "SEAL":
            g.rod((-0.549, -0.138, -0.021), (-0.577, -0.343, 0.015), 0.014, "bronze", 7)
    else:
        raise ValueError(f"Unknown workshop {key} {name}")
