"""A five-keel span carried by a pair of bifurcated pylons on different deck levels.

Local X follows the departures walk. Z is relative to the host, not to the
floor. Adjacent 14 m spans share the same edge profiles and expansion bearings.
"""

from __future__ import annotations

from math import pi, sin
from ...nightlane.metal import BULB, cubic, louvres
from ...waterfront_mesh import rect

HALF = 7.0
PLATFORM = 0.08
LOWER = -0.05


def outward(m, side):
    """Keep local X along the span. Y points from the aisle to this eave."""
    return m.moved(yaw=180.0, side=-1.0) if side < 0 else m


def sweep(m, path, slot, solid=False):
    """Cross sections run in positive X order, anticlockwise in (Y, Z)."""
    m.loft([[(x, y, z) for y, z in section] for x, section in path], slot, solid)


def rise(x):
    return sin(pi * x / (2.0 * HALF)) ** 2


def edge(x):
    return 5.54 + 0.32 * rise(x)


def vault(x, y):
    return 4.48 + 0.77 * rise(x) + 1.44 * (abs(y) / 5.9) ** 2.5


def _sheet(m):
    # Both leaves drain to the inner gutter. Raised inboard caps below
    # the clerestory prevent water and leaves from spilling into the slot.
    def skin(a, b, low, high, coat, n=14, solid=False, start=-HALF, end=HALF):
        def row(x):
            r = edge(x)
            y, z = a * r, b * r
            return [
                (y, vault(x, y) + low),
                (z, vault(x, z) + low),
                (z, vault(x, z) + high),
                (y, vault(x, y) + high),
            ]

        sweep(m, ((x, row(x)) for x in (start + (end - start) * i / n for i in range(n + 1))), coat, solid)

    for i in range(7):
        a = 0.048 + 0.136 * i
        skin(a, a + 0.136, 0.0, 0.274, m.slate if i < 1 else m.hull)
        if i:
            skin(a + 0.005, a + 0.132, -0.026, 0.005, m.armour if i == 6 else m.graphite)
            skin(a - 0.004, a + 0.005, 0.27, 0.294, m.steel)
    # Three broad collision bands share the real crown and rain edge.
    for i in range(3):
        a = 0.048 + i * 0.952 / 3
        skin(a, a + 0.952 / 3, 0.0, 0.274, -1, n=6, solid=True)
    # Timber strips run with the passenger flow. Leave the dark backing
    # and joints exposed between battens, including at each frame splice.
    for i in range(2, 6):
        t = 0.048 + 0.136 * i
        for j in range(3):
            a = t + 0.01 + 0.042 * j
            skin(a, a + 0.033, -0.056, -0.014, m.timber if i != 5 else m.bronze, start=-6.925, end=6.925)
    for a, b, z, h, coat in (
        (0.031, 0.082, -0.162, 0.351, m.graphite),
        (0.028, 0.037, -0.085, 0.225, m.brass),
        (0.118, 0.176, -0.173, 0.02, m.graphite),
        (0.134, 0.159, -0.187, -0.162, m.warm),
        (0.217, 0.249, -0.09, 0.028, m.steel),
        (0.869, 0.888, -0.081, 0.017, m.hull),
        (0.904, 0.943, -0.156, 0.046, m.slate),
        (0.912, 0.921, -0.167, -0.152, m.arc),
    ):
        skin(a, b, z, h, coat)
    # Deep folded fascia with two shadow lines and a continuous rain lip.
    section = [
        (-0.254, -0.078),
        (-0.12, -0.174),
        (0.018, -0.148),
        (0.122, -0.039),
        (0.127, 0.223),
        (0.06, 0.352),
        (-0.108, 0.368),
        (-0.235, 0.275),
    ]

    def ridge(x):
        r = edge(x)
        z = vault(x, r)
        return [(r + t, z + j) for t, j in section]

    sweep(m, ((i * 0.5, ridge(i * 0.5)) for i in range(-14, 15)), m.hull)
    for h, mid, w, t, slot in (
        (0.033, 0.122, 0.052, 0.135, m.darkport),
        (0.052, 0.152, 0.016, 0.026, m.arc),
        (0.141, 0.116, 0.035, 0.063, m.brass),
        (0.218, 0.111, 0.03, 0.042, m.graphite),
    ):

        def stripe(x):
            y = edge(x) + mid
            z = vault(x, edge(x)) + h
            return [
                (y - w / 2, z - t / 2),
                (y + w / 2, z - t / 2),
                (y + w / 2, z + t / 2),
                (y - w / 2, z + t / 2),
            ]

        sweep(m, ((i * 0.5, stripe(i * 0.5)) for i in range(-14, 15)), slot)
    # Welded transverse roof seams and lower hanging frames, tangent
    # to both adjacent panels at their joints.
    for x in (-6.78, -4.6, -2.26, 0.0, 2.26, 4.6, 6.78):
        r = edge(x)
        for dz, depth, coat in ((0.297, 0.059, m.steel), (-0.143, 0.174, m.slate)):
            path = []
            for i in range(10):
                y = 0.14 + (r - 0.104) * i / 9
                z = vault(x, y) + dz
                w = 0.137 if dz > 0 else 0.16
                path.append(
                    [
                        (x + a, y, z + b)
                        for a, b in ((-w, -depth / 2), (-w, depth / 2), (w, depth / 2), (w, -depth / 2))
                    ]
                )
            m.loft(path, coat)
        for y in (1.3, 4.885):
            z = vault(x, y) - 0.238
            m.box(x, y, z, 0.29, 0.196, 0.047, m.brass, cut=0.024)
    # Protective nose castings alongside each lapped joint.
    for side in (-1.0, 1.0):
        q = m.moved(6.812 * side, edge(6.812) + 0.115, vault(6.812, edge(6.812)) + 0.12)
        q.box(0.0, 0.0, 0.0, 0.27, 0.105, 0.389, m.graphite, cut=0.038)
        for i in (-1, 1):
            q.box(i * 0.064, 0.056, 0.0, 0.029, 0.018, 0.239, m.steel)


def _foot(m):
    for w, d, cut, profile, coat in (
        (1.33, 1.036, 0.374, [(-0.026, 0.043), (0.012, 0.0), (0.127, 0.0), (0.167, 0.043)], m.slate),
        (1.22, 0.916, 0.327, [(0.136, 0.0), (0.209, 0.015), (0.268, 0.039)], m.graphite),
        (1.124, 0.831, 0.288, [(0.25, 0.0), (0.294, 0.019)], m.brass),
    ):
        m.taper(0.0, 0.0, 0.0, w, d, cut, profile, coat, n=4)
    for side in (-1.0, 1.0):
        for face in (-1.0, 1.0):
            m.drum(0.449 * side, 0.29 * face, 0.198, 0.069, 0.069, 0.093, m.steel, 8)
            m.drum(0.449 * side, 0.29 * face, 0.248, 0.042, 0.042, 0.041, m.tire, 6)
    # Real inspection hatch, recessed fan blades, cam bolts and courtesy light.
    for face in (m, m.moved(yaw=180.0)):
        q = face.elevation(0.0, -0.359, 1.038)
        q.plate(0.418, 1.286, 0.031, m.graphite, 0.077)
        q.moved(z=0.026).plate(0.351, 1.141, 0.022, m.cobalt, 0.061)
        louvres(q.moved(0.0, -0.236, 0.046), 0.288, 0.492, m.steel, count=7)
        q.moved(0.0, 0.241, 0.046).plate(0.282, 0.216, 0.035, m.tire, 0.025)
        for j in range(3):
            q.box(-0.076 + j * 0.076, 0.241, 0.084, 0.044, 0.095, 0.018, m.jade if j == 0 else m.steel)
        q.moved(z=0.033).studs(0.331, 1.156, 0.032)
        q.box(0.0, 0.497, 0.047, 0.228, 0.045, 0.03, m.warm, cut=0.009)
    m.solid(0.0, 0.0, 0.165, 1.263, 0.982, 0.36, cut=0.271)


def _pylon(m, y, floor):
    foot = m.moved(0.0, y, floor)
    _foot(foot)
    # A cast socket takes the pair of wishbones. Keep the interior
    # hollow and the outside edges rounded all the way to the split.
    foot.taper(
        0.0,
        0.0,
        0.0,
        1.032,
        0.764,
        0.251,
        [(0.25, 0.01), (0.345, 0.0), (1.286, 0.019), (1.866, 0.045), (2.04, 0.082)],
        m.hull,
        n=4,
    )
    foot.solid(0.0, 0.0, 1.111, 0.993, 0.779, 1.856, cut=0.187)
    for s in (-1.0, 1.0):
        q = m.moved(side=s)
        fork = cubic(
            (0.138, y, 1.737 + floor),
            (0.279, y + 0.015, 3.372),
            (1.522, y + 0.126, 3.476),
            (2.272, y, vault(2.272, y) - 0.131),
            12,
        )

        def bands(w, d, dx, dy):
            return [rect(x + dx, u + dy, z, w, d, min(w, d) * 0.29, 2) for x, u, z in fork]

        q.loft(bands(0.559, 0.589, 0.0, 0.0), m.hull)
        q.loft([rect(x, u, z, 0.505, 0.552, 0.08, 1) for x, u, z in fork[::3]], -1, True)
        for face in (-1.0, 1.0):
            q.loft(bands(0.391, 0.12, 0.018, 0.267 * face), m.slate)
            q.loft(bands(0.141, 0.029, -0.01, 0.331 * face), m.bronze)
            q.loft(bands(0.042, 0.019, 0.015, 0.346 * face), m.warm)
        x, u, z = fork[-1]
        q.box(x, u, z - 0.05, 0.844, 0.927, 0.236, m.graphite, cut=0.156)
        q.box(x, u, z - 0.076, 0.916, 0.968, 0.049, m.brass, cut=0.129)
        q.box(x, u, z + 0.087, 0.694, 0.736, 0.177, m.slate, cut=0.09)
        # Raked pull tie across the open fork. A single bronze bearing
        # transfers into the beam at the next transverse arch.
        a = (0.35, y + 0.01, 2.479)
        b = (1.205, y, vault(1.205, y) - 0.19)
        q.beam(a, b, 0.09, m.brass, n=8)
        q.box(b[0], b[1], b[2], 0.21, 0.362, 0.328, m.slate, cut=0.044)


def bay(m):
    """The column base steps down 13 cm at the rear leaf of every bay."""
    for side, distance, floor in ((-1, 3.79, PLATFORM), (1, 4.96, LOWER)):
        q = outward(m, side)
        _sheet(q)
        _pylon(q, distance, floor)
    # Rain cap over a real central air passage, with a suspended intercom
    # rail and diffuse task light shielded from a pilot's eye.
    for coat, profile in (
        (
            m.cobalt,
            [(-0.691, 0.434), (-0.43, 0.379), (0.43, 0.379), (0.691, 0.434), (0.437, 0.55), (-0.437, 0.55)],
        ),
        (m.graphite, [(-0.168, -0.212), (0.168, -0.212), (0.18, -0.088), (-0.18, -0.088)]),
        (m.warm, [(-0.109, -0.232), (0.109, -0.232), (0.109, -0.209), (-0.109, -0.209)]),
    ):
        sweep(
            m,
            ((x, [(w, vault(x, 0.0) + z) for w, z in profile]) for x in (i * 0.5 for i in range(-14, 15))),
            coat,
        )
    for x in (-6.83, -2.26, 2.26, 6.83):
        m.box(x, 0.0, vault(x, 0.0) + 0.121, 0.21, 0.936, 0.568, m.slate, cut=0.061)
    m.fixture("bay", (0.0, 0.0, 4.207), (0.0, 0.0, -1.0), (3.1, 0.196), 4250, 6.25, BULB)
    from .inlays import plates

    plates(m, -HALF, HALF, 6, PLATFORM)
