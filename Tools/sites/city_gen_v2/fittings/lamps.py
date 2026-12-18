"""The three related Meridian luminaires. Local +Z is upright."""

from __future__ import annotations

from .forms import blade, collar, flange, panels, shoe, spindle


def cup(m, *, anchor, width, height, shade, vanes):
    """The opal is recessed inside a pierced brass cage. The two flared
    reflectors mask the ends to concentrate the apparent output downward.
    """
    a = anchor - height * 0.5
    b = anchor + height * 0.5
    r = width
    spindle(m, [(a, r * 0.52), (a + height * 0.19, r * 0.97), (b - height * 0.19, r), (b, r * 0.57)], m.warm, 16)
    spindle(
        m,
        [
            (b - height * 0.18, shade * 0.54),
            (b - height * 0.125, shade * 0.922),
            (b - height * 0.024, shade),
            (b + height * 0.076, r * 1.1),
            (b + height * 0.19, r * 0.78),
        ],
        m.slate,
        n=20,
    )
    collar(m, b - height * 0.071, shade * 0.975, 0.032, m.brass, n=20)
    spindle(
        m,
        [
            (a - 0.063, r * 0.34),
            (a + 0.013, r * 0.854),
            (a + height * 0.114, 1.331 * r),
            (a + height * 0.151, 1.219 * r),
        ],
        m.graphite,
        16,
    )
    collar(m, a + height * 0.108, 1.36 * r, 0.024, m.brass)
    # Three shorter windows, each shaded by the louver above it. This
    # keeps the silhouette dark between luminous rings in the distance.
    for h in (-0.115, 0.115):
        collar(m, anchor + height * h, 1.178 * r, height * 0.106, m.graphite, n=16, cut=0.012)
        m.drum(0.0, 0.0, anchor + height * h, 1.222 * r, 1.222 * r, 0.014, m.brass, n=16)
    for j in range(vanes):
        q = m.moved(yaw=360.0 / vanes * j + 17.0)
        vane = (
            (r * 0.851, a + 0.043),
            (r * 1.782, a + height * 0.267),
            (shade * 0.69, anchor + 0.07 * height),
            (shade * 0.82, b - 0.037),
        )
        blade(q, vane, (0.048, 0.068), (0.048, 0.072), m.slate, edge=m.brass, facets=7)


def boulevard(m):
    """Matched spring leaves on the existing 7 m plinth sockets. The throat
    of every opal shares the surveyed point source at z = 5.80 m.
    """
    spindle(m, [(-0.06, 0.298), (0.098, 0.309)], m.graphite, 12)
    shoe(m, (0.338, 0.228, 0.182, 0.154), 0.075, 1.109)
    panels(m, 0.268, 0.964, 0.197, 0.176, 0.124)
    spindle(
        m,
        [(1.046, 0.142), (1.224, 0.141), (3.851, 0.108), (4.58, 0.121), (4.718, 0.071), (5.657, 0.054)],
        m.graphite,
        12,
    )
    # Narrow baffle with a working-edge telltale at one side of the post.
    q = m.elevation(y=-0.129, z=1.713)
    q.taper(0.0, 0.0, -0.039, 0.181, 0.746, 0.074, ((0.0, 0.028), (0.03, 0.0), (0.077, 0.017)), m.slate)
    q.box(0.0, 0.0, 0.038, 0.129, 0.624, 0.015, m.graphite, cut=0.043)
    for j in range(4):
        q.box(0.0, -0.22 + 0.038 * j, 0.048, 0.096, 0.017, 0.018, m.brass, cut=0.006)
    q.box(0.0, 0.109, 0.046, 0.036, 0.298, 0.012, m.warm, cut=0.017)
    collar(m, 1.235, 0.149, 0.072, m.slate)
    collar(m, 1.282, 0.144, 0.017, m.brass)
    for sign in (-1, 1):
        q = m.moved(side=sign)
        # Split the lantern support into an ivory pressure shell over
        # a narrow, bronze tension frame, including the service joints.
        blade(
            q,
            ((0.127, 1.282), (0.116, 2.36), (0.073, 3.46), (0.095, 4.402)),
            (0.058, 0.061),
            (0.139, 0.099),
            m.slate,
            edge=m.brass,
            facets=4,
        )
        spring = ((0.06, 3.983), (0.061, 5.12), (1.31, 5.312), (1.665, 6.189))
        blade(q, spring, (0.173, 0.084), (0.151, 0.124), m.slate, edge=m.brass)
        sail = ((1.711, 6.154), (1.19, 5.893), (0.701, 6.299), (0.056, 6.285))
        blade(q, sail, (0.165, 0.229), (0.245, 0.347), m.hull, edge=m.slate, facets=16)
        blade(q, sail, (0.188, 0.241), (0.27, 0.363), m.brass, start=0.818, end=0.847, facets=2)
        # Neutral optics under the wings flank the warmer central globe.
        # Existing boulevard sources alternate warm and cool in the plan.
        blade(q, sail, 0.021, (0.076, 0.086), m.white, lift=(-0.084, -0.116), start=0.23, end=0.723, bevel=False)
        for y in (-0.097, 0.097):
            joint = q.moved(x=1.617, y=y, z=6.121, yaw=180.0 if y > 0.0 else 0.0).elevation()
            joint.drum(0.0, 0.0, 0.018, 0.101, 0.101, 0.108, m.graphite, n=16)
            joint.drum(0.0, 0.0, 0.068, 0.073, 0.073, 0.036, m.brass, n=16)
            joint.drum(0.0, 0.0, 0.087, 0.047, 0.047, 0.017, m.slate, n=8)
        blade(
            q,
            ((0.018, 4.776), (0.567, 5.363), (1.041, 5.19), (1.219, 6.076)),
            (0.057, 0.04),
            0.053,
            m.brass,
            facets=7,
        )
    collar(m, 3.963, 0.142, 0.128, m.slate)
    collar(m, 4.037, 0.141, 0.037, m.brass)
    collar(m, 4.711, 0.108, 0.043, m.brass)
    spindle(m, [(5.081, 0.063), (5.273, 0.103), (5.59, 0.092)], m.slate, 12)
    cup(m, anchor=5.80, width=0.129, height=0.49, shade=0.312, vanes=4)
    spindle(
        m,
        [(6.067, 0.106), (6.343, 0.181), (6.432, 0.153), (6.502, 0.119), (6.594, 0.094), (6.643, 0.038)],
        m.graphite,
        12,
    )
    collar(m, 6.392, 0.182, 0.068, m.brass)
    collar(m, 6.537, 0.137, 0.04, m.slate)
    for sign in (-1, 1):
        q = m.moved(side=sign)
        blade(
            q,
            ((0.079, 6.505), (0.449, 6.624), (0.951, 6.39), (1.219, 6.067)),
            (0.047, 0.075),
            (0.084, 0.059),
            m.slate,
            edge=m.brass,
            facets=8,
        )
    # Keep collision on the mast, out of reach of the walking surface
    # everywhere outside the same neck and pedestal.
    spindle(
        m,
        [
            (-0.041, 0.294),
            (0.112, 0.294),
            (0.165, 0.222),
            (1.003, 0.181),
            (1.164, 0.13),
            (4.479, 0.1),
            (6.438, 0.087),
        ],
        -1,
        10,
        solid=True,
    )


def arch(m):
    """The courtyard socket is 45 cm along local +Y from its nominal origin.
    The bowl faces inward across the walkway, not out over a parked ship.
    """
    q = m.moved(y=0.45, yaw=-90.0)
    spindle(q, [(-0.053, 0.235), (0.079, 0.244)], m.graphite, 12)
    shoe(q, (0.276, 0.183, 0.145, 0.127), 0.058, 0.846)
    panels(q, 0.256, 0.696, 0.156, 0.143, 0.126)
    spindle(q, [(0.808, 0.109), (0.909, 0.105), (1.628, 0.094), (1.69, 0.073)], m.graphite, 12)
    collar(q, 0.947, 0.116, 0.051, m.brass)
    collar(q, 1.635, 0.147, 0.048, m.brass)
    spring = ((0.0, 1.56), (0.063, 3.376), (0.771, 4.074), (2.031, 3.816))
    blade(q, spring, (0.198, 0.181), (0.154, 0.188), m.hull, edge=m.slate, start=0.011)
    blade(q, spring, (0.209, 0.192), (0.195, 0.214), m.brass, start=0.61, end=0.654, facets=2)
    blade(q, spring, (0.212, 0.142), (0.178, 0.185), m.slate, start=0.0, end=0.135, facets=3)
    blade(
        q,
        ((0.023, 2.279), (0.287, 3.341), (1.416, 3.208), (1.508, 3.884)),
        (0.095, 0.064),
        0.094,
        m.slate,
        edge=m.brass,
        facets=14,
    )
    blade(
        q,
        ((0.38, 3.071), (0.633, 3.559), (1.574, 3.37), (1.995, 3.835)),
        (0.036, 0.056),
        0.047,
        m.brass,
        facets=10,
    )
    blade(q, spring, 0.032, 0.068, m.warm, lift=(-0.102, -0.088), start=0.402, end=0.596, facets=5)
    blade(
        q,
        ((1.913, 3.834), (1.91, 3.479), (1.903, 3.49), (1.726, 3.486)),
        0.076,
        0.088,
        m.slate,
        edge=m.brass,
        facets=7,
    )
    cant = q.moved(x=1.52)
    spindle(cant, [(3.43, 0.069), (3.782, 0.104), (3.904, 0.063)], m.graphite, 12)
    collar(cant, 3.751, 0.121, 0.069, m.brass)
    cup(cant, anchor=3.314, width=0.133, height=0.419, shade=0.315, vanes=4)
    # The crown lies above head height. Preserve the much narrower bore
    # where a pedestrian can actually touch it.
    spindle(
        q,
        [(-0.033, 0.24), (0.073, 0.24), (0.169, 0.168), (0.769, 0.143), (0.91, 0.102), (1.87, 0.089)],
        -1,
        10,
        solid=True,
    )
    blade(q, spring, (0.161, 0.102), (0.129, 0.135), -1, facets=6, solid=True)


def promenade(m):
    """Smaller open lantern. The keyed contact and the 4.17 m emitter
    are independent of the pedestal at either side of the promenade.
    """
    spindle(
        m,
        [(-0.107, 0.193), (0.076, 0.193), (0.129, 0.164), (0.338, 0.149), (0.381, 0.099), (0.404, 0.078)],
        m.graphite,
        12,
    )
    flange(m, 0.072, 0.21, 0.08, m.slate, n=12, bolts=6)
    collar(m, 0.356, 0.158, 0.061, m.brass, n=12)
    spindle(
        m,
        [(0.346, 0.071), (0.654, 0.067), (3.288, 0.058), (3.623, 0.077), (3.786, 0.105), (3.921, 0.067)],
        m.slate,
        12,
    )
    for i in range(3):
        q = m.moved(yaw=120.0 * i)
        blade(
            q,
            ((0.059, 0.39), (0.128, 0.502), (0.098, 0.98), (0.063, 1.268)),
            (0.056, 0.024),
            (0.083, 0.041),
            m.hull,
            edge=m.brass,
            facets=6,
        )
        blade(
            q,
            ((0.047, 3.165), (0.109, 3.641), (0.282, 3.662), (0.315, 4.42)),
            (0.051, 0.036),
            (0.056, 0.042),
            m.hull,
            edge=m.slate,
            facets=9,
        )
    collar(m, 0.432, 0.096, 0.043, m.brass)
    collar(m, 1.283, 0.081, 0.051, m.brass)
    collar(m, 3.161, 0.076, 0.057, m.brass)
    collar(m, 3.75, 0.105, 0.057, m.brass)
    cup(m, anchor=4.17, width=0.132, height=0.529, shade=0.327, vanes=3)
    collar(m, 4.486, 0.135, 0.042, m.brass)
    spindle(m, [(4.485, 0.086), (4.536, 0.064), (4.573, 0.043)], m.graphite, 10)
