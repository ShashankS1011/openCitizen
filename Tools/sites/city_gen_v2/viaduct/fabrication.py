"""Removable cassettes, thermal breaks and load transfer at the Y bearings.

X follows the high line, positive Y to port. The original stem and the
negative space between the two concrete arms remain exposed on each pier.
"""

from __future__ import annotations

from math import hypot

from ....world.orbital_decks.parts import Part
from ..waterfront_mesh import oval


def plate(frame, outline, back, face, mat):
    """A convex outline pressed away from the plane of a panel."""
    if sum(a * d - b * c for (a, b), (c, d) in zip(outline, outline[1:] + outline[:1])) < 0:
        outline = outline[::-1]
    for (x1, y1), (x2, y2), (x3, y3) in zip(outline, outline[1:] + outline[:1], outline[2:] + outline[:2]):
        if (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) <= 0.0:
            raise ValueError("Invalid convex pressing")
    frame.loft([[(x, y, h) for x, y in outline] for h in (back, face)], mat)


def hands(m):
    yield m
    yield m.moved(yaw=180.0, side=-1.0)


def faces(m):
    yield m.section()
    yield m.moved(yaw=180.0).section()


def strap(m, x, width, mat, thick=False):
    # One half of a bent box section. The return folds *into* the shell.
    # Both flanges follow the haunch. The head sits below the old live rail.
    sections = [
        (5.704, 0.372, 5.283, 0.429),
        (5.589, -0.509, 5.131, -0.346),
        (5.376, -0.953, 5.041, -0.724),
        (4.784, -1.219, 4.754, -0.886),
        (3.654, -1.659, 3.619, -1.415),
        (3.356, -1.909, 3.267, -1.556),
        (2.575, -2.296, 2.488, -1.912),
        (2.282, -2.349, 2.282, -1.931),
        (1.536, -2.354, 1.581, -1.957),
        (1.209, -2.441, 1.138, -1.986),
        (0.287, -2.441, 0.287, -1.986),
    ]
    bands = []
    for y, z, u, w in sections:
        if thick:
            y += 0.063 if y > 5.0 else 0.0
            z -= 0.063 if z < -0.8 else 0.0
        a, b = x - 0.5 * width, x + 0.5 * width
        bands.append(((a, u, w), (a, y, z), (b, y, z), (b, u, w)))
    m.loft(bands, mat)


def collar(m):
    """Narrow bronze expansion band with a separately bedded central clip."""
    for side in hands(m):
        strap(side, 0.0, 0.184, m.bronze)
    m.box(0.0, 0.0, -2.392, 0.329, 0.913, 0.178, m.graphite, cut=0.071)
    m.box(0.0, 0.0, -2.485, 0.209, 0.538, 0.031, m.steel, cut=0.043)


def vent(m, port, offset):
    """The access plate leans with the outboard skin. Light is confined
    to the trailing edge of every other panel, never a second light pipe.
    """
    # Local left is into travel. Positive thickness is outboard.
    frame = Part(m.mesh, lambda u, v, h: m.pt(offset - u, 5.579 + 0.16 * v + h, v), m.flip)
    plate(
        frame,
        [(-1.49, 0.34), (1.58, 0.34), (1.41, 0.1), (0.913, -0.348), (-0.817, -0.348), (-1.284, 0.012)],
        -0.23,
        0.172,
        m.graphite,
    )
    plate(
        frame,
        [(-1.383, 0.252), (-0.241, 0.252), (-0.409, -0.213), (-0.837, -0.213), (-1.239, 0.072)],
        0.151,
        0.227,
        m.hull,
    )
    plate(frame, [(-0.162, 0.252), (1.245, 0.252), (0.818, -0.215), (-0.333, -0.215)], 0.161, 0.205, m.trim)
    if port:
        for t in range(4):
            x = -0.299 + 0.283 * t
            frame.beam((x, -0.228, 0.21), (x + 0.181, 0.265, 0.21), 0.064, m.steel, n=4, depth=0.081)
    frame.box(0.04, 0.347, 0.127, 3.13, 0.069, 0.141, m.brass)
    if port:
        frame.box(0.564, 0.352, 0.209, 0.634, 0.068, 0.029, m.lit)


def diaphragm(m, port=False):
    """Inspection hatch, heat sink and two transverse pick-up webs."""
    for side in hands(m):
        strap(side, 0.0, 0.286, m.slate, True)
        vent(side, port, 0.0)
        p = side.section()
        plate(
            p,
            [(1.293, -2.217), (4.633, -1.103), (3.628, -2.278), (3.16, -2.486), (1.642, -2.574)],
            -0.224,
            0.224,
            m.hull,
        )
        plate(p, [(2.371, -2.366), (4.013, -1.586), (3.497, -2.156), (3.146, -2.336)], -0.265, 0.265, m.graphite)
        side.box(0.0, 2.258, -2.456, 0.692, 1.423, 0.173, m.bronze, cut=0.08)
    m.box(0.0, 0.0, -2.424, 1.585, 1.628, 0.306, m.graphite, cut=0.234)
    m.box(0.0, 0.0, -2.555, 1.275, 1.302, 0.163, m.trim, cut=0.173)
    for t in range(-2, 3):
        m.box(0.0, 0.229 * t, -2.627, 0.896 if abs(t) == 2 else 1.271, 0.074, 0.121, m.slate)
    if port:
        for sign in (-1.0, 1.0):
            m.box(0.687 * sign, 0.0, -2.574, 0.082, 0.885, 0.048, m.lit)


def journal(frame, station):
    """Shallow spherical oil seal with an annular bronze back and a short key."""

    def disc(base, crown, r1, r2, m, n=12):
        frame.loft([oval(0.0, 0.0, base, r1, r1, n), oval(0.0, 0.0, crown, r2, r2, n)], m)

    disc(-0.091, 0.064, 0.404, 0.391, frame.graphite)
    disc(0.046, 0.113, 0.355, 0.331, frame.brass)
    disc(0.101, 0.128, 0.276, 0.246, frame.darkport)
    disc(0.117, 0.174, 0.186, 0.151, frame.steel, 8)
    frame.box(0.0, 0.0, 0.177, 0.188, 0.071, 0.031, frame.bronze)
    if station:
        frame.box(0.0, -0.287, 0.115, 0.167, 0.041, 0.032, frame.lit)


def cascade(side, station):
    """Five short cooling vanes over a sealed grille, pitched exactly with
    its bronze hood. The folded edge catches light from the street below.
    """
    run = hypot(1.415, 1.024)
    a, b = 1.415 / run, 1.024 / run
    panel = Part(side.mesh, lambda u, v, h: side.pt(u, 4.2415 - a * v + b * h, -2.223 - b * v - a * h), side.flip)
    panel.box(0.0, 0.04, 0.015, 0.844, 1.345, 0.067, side.weathered, cut=0.112)
    for j in range(5):
        # A narrow exposed chamfer for the drip edge. Keep the spacing in
        # the sunshade, with a dark recess visible between adjacent vanes.
        base = -0.354 + 0.191 * j
        cut = panel.section()
        width = 0.382 if j in (0, 4) else 0.42
        plate(
            cut,
            [
                (base - 0.084, 0.031),
                (base + 0.011, 0.031),
                (base + 0.075, 0.094),
                (base + 0.051, 0.131),
                (base - 0.032, 0.123),
            ],
            -width,
            width,
            side.steel,
        )
    panel.box(0.0, 0.562, 0.064, 0.598, 0.138, 0.096, side.graphite)
    panel.box(0.0, 0.562, 0.113, 0.447, 0.057, 0.029, side.lit if station else side.brass)


def girder(m, station):
    # Split bearings to keep the direction of load transfer visible. The
    # curved shoe covers the steel diaphragm directly above each fork.
    for side in hands(m):
        strap(side, -0.983, 0.335, m.graphite, True)
        strap(side, 0.983, 0.335, m.graphite, True)
        vent(side, station, 0.0)
        face = side.section()
        plate(
            face,
            [(1.428, -2.206), (5.366, -0.643), (5.199, -1.358), (3.487, -2.715), (2.487, -3.205), (1.891, -3.149)],
            -1.079,
            1.079,
            m.slate,
        )
        plate(
            face,
            [(3.078, -2.529), (5.397, -0.843), (4.949, -1.711), (3.534, -2.735), (3.076, -2.811)],
            -0.556,
            0.556,
            m.graphite,
        )
        # Arch shoe and enclosed drains along the upper face of the fan.
        side.beam((0.0, 3.33, -2.583), (0.0, 5.354, -1.049), 0.955, m.bronze, depth=0.262)
        side.box(0.0, 5.552, -0.573, 2.526, 0.378, 0.458, m.slate, cut=0.101)
        side.box(0.0, 5.615, -0.473, 2.641, 0.265, 0.096, m.brass)
        for x in (-1.118, 1.118):
            side.box(x, 5.678, -0.551, 0.234, 0.218, 0.463, m.steel)
        for target in faces(side):
            # The underside of the shoe follows the flared concrete cheek.
            plate(
                target,
                [(1.614, -2.246), (5.289, -0.765), (5.071, -1.303), (3.052, -2.858), (2.272, -3.158)],
                0.897,
                1.206,
                m.hull,
            )
            plate(
                target, [(2.941, -2.479), (4.799, -1.313), (4.473, -1.678), (3.098, -2.716)], 1.199, 1.243, m.bronze
            )
            plate(
                target,
                [
                    (0.471, -4.419),
                    (1.503, -2.244),
                    (2.814, -2.001),
                    (3.091, -2.811),
                    (2.072, -4.359),
                    (1.223, -4.653),
                ],
                0.787,
                1.063,
                m.graphite,
            )
            plate(
                target,
                [
                    (0.619, -4.306),
                    (1.516, -2.449),
                    (2.546, -2.365),
                    (2.734, -2.798),
                    (1.924, -4.196),
                    (1.25, -4.492),
                ],
                1.038,
                1.153,
                m.hull if station else m.slate,
            )
            target.beam((1.194, -4.281, 1.151), (2.037, -2.629, 1.152), 0.112, m.bronze, depth=0.103)
            journal(target.moved(1.989, -2.962, 1.186), station)
        cascade(side, station)
        # A low-profile flashing meets both the concrete under the outer
        # cheek and each of the three weathered ribs. Shed runoff away
        # from the throat, leaving open air between the Y members.
        plate(face, [(1.475, -4.383), (2.264, -4.343), (2.345, -4.184), (1.607, -4.094)], -0.814, 0.814, m.slate)
        side.box(0.0, 2.245, -4.318, 1.446, 0.156, 0.126, m.bronze, cut=0.047)
        # Brake dust gathers behind the ribs. Use painted and oxidised
        # surfaces on the edge of the cassette, not a diffuse colour wash.
        for j in range(3):
            x = -0.562 + 0.564 * j
            side.beam((x, 2.155, -4.317), (x, 3.022, -2.861), 0.166, m.weathered, depth=0.21)
    # The cast throat overlaps the tops of the fitted flutes, but clears
    # the two bespoke column lanterns already installed at Third Bell.
    m.box(0.0, 0.0, -5.161, 2.163, 2.936, 0.394, m.graphite, cut=0.156)
    m.box(0.0, 0.0, -5.166, 2.229, 2.971, 0.118, m.bronze, cut=0.187)
    m.box(0.0, 0.0, -2.349, 2.262, 2.077, 0.472, m.slate, cut=0.183)
    m.box(0.0, 0.0, -2.541, 1.632, 1.486, 0.187, m.trim, cut=0.168)
    for sign in (-1.0, 1.0):
        m.box(sign * 0.813, 0.0, -2.594, 0.127, 1.486, 0.105, m.brass)


def return_wall(m):
    """Seal an open beam at the end of its run.

    X faces away from the line. The old central conductor, both running
    strips and the raised edge barriers die into a closed bulkhead.
    """
    face = m.section()
    plate(
        face,
        [(-5.592, 0.158), (-5.411, -0.977), (-2.492, -2.286), (2.492, -2.286), (5.411, -0.977), (5.592, 0.158)],
        -0.118,
        0.192,
        m.graphite,
    )
    plate(face, [(-1.461, -2.114), (1.461, -2.114), (0.803, 0.104), (-0.803, 0.104)], 0.169, 0.237, m.slate)
    plate(face, [(-0.925, -2.158), (0.925, -2.158), (0.526, -0.293), (-0.526, -0.293)], 0.221, 0.254, m.trim)
    # Conductor isolator and an access plate for its buried feeders.
    plate(face, [(-0.927, 0.017), (0.927, 0.017), (0.696, 0.736), (-0.696, 0.736)], -0.086, 0.306, m.slate)
    m.box(0.284, 0.0, 0.397, 0.106, 0.854, 0.363, m.hull, cut=0.043)
    m.box(0.309, 0.0, -1.73, 0.133, 1.767, 0.336, m.bronze, cut=0.043)
    for j in range(4):
        m.box(0.262, 0.0, -0.521 - 0.25 * j, 0.084, 0.897 + 0.078 * j, 0.123, m.steel)
    # Cut metal wraps back into the three outer folds of each fairing.
    strap(m, 0.0, 0.376, m.bronze, True)
    m.box(0.0, 0.0, -2.348, 0.399, 1.035, 0.397, m.bronze, cut=0.093)
    for s in (1.0, -1.0):
        q = m if s > 0.0 else m.moved(yaw=180.0, side=-1.0)
        if s < 0.0:
            strap(q, 0.0, 0.376, m.bronze, True)
        p = q.section()
        plate(
            p,
            [(1.019, -0.086), (5.324, -0.086), (5.073, -0.794), (2.492, -1.981), (1.667, -1.981)],
            0.146,
            0.274,
            m.hull,
        )
        plate(p, [(1.246, -0.283), (4.793, -0.283), (3.317, -0.971), (1.542, -0.971)], 0.23, 0.338, m.graphite)
        plate(p, [(4.827, -0.006), (5.604, -0.006), (5.678, 1.413), (5.034, 1.413)], -0.111, 0.249, m.slate)
        q.box(0.262, 5.321, 0.625, 0.097, 0.288, 1.183, m.brass, cut=0.029)
        q.box(0.317, 5.321, 0.863, 0.054, 0.119, 0.469, m.lit)
        # Two low rub plates set on the faces of the buffer blocks.
        q.box(0.0, 2.79, 0.128, 0.543, 2.219, 0.843, m.slate, cut=0.091)
        for r in (2.27, 3.31):
            q.box(-0.29, r, 0.226, 0.149, 0.708, 0.475, m.graphite, cut=0.059)
            q.box(0.329, r, -0.501, 0.169, 0.875, 0.127, m.brass)


MODULES = {
    "band": collar,
    "breather": diaphragm,
    "court": lambda m: diaphragm(m, True),
    "seat": lambda m: girder(m, False),
    "crown": lambda m: girder(m, True),
    "return": return_wall,
}


def form(name):
    mount = Part()
    MODULES[name](mount)
    return mount
