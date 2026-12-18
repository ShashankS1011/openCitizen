"""An instrument on a cantilever, with the live sl01 switchgear retained."""

from __future__ import annotations

from .forms import arc, blade, collar, flange, rose, spindle

# Kept in lockstep with the red / amber / go sockets in FSpaceStreetLife::Start.
LENSES = ((-4.819, -0.491, 5.180), (-5.133, -0.491, 4.640), (-4.505, -0.491, 4.640))
REPEATER = (0.182, -0.348, 2.168)
BUTTON = (0.210, -0.169, 1.106)


def head(m):
    """The active face points toward local -Y.
    The back of the case carries only a radiator and service hatch.
    """
    face = m.elevation(-4.819, -0.276, 4.82)
    spindle(
        face, [(-0.299, 0.467), (-0.181, 0.671), (-0.064, 0.714), (0.061, 0.719), (0.1, 0.638)], m.graphite, n=36
    )
    collar(face, 0.037, 0.731, 0.091, m.hull, n=36, cut=0.019)
    face.ring(0.0, 0.0, 0.082, 0.692, 0.692, 0.034, 0.037, m.brass, 36)
    for i in range(3):
        q = face.moved(yaw=120.0 * i)
        arc(q, 0.704, 0.749, 0.032, 0.042, m.slate, (24.0, 76.0), n=9)
    for x, y, z in LENSES:
        lens = m.elevation(x, y, z)
        spindle(lens, [(-0.171, 0.225), (-0.109, 0.282), (-0.058, 0.272), (-0.022, 0.245)], m.black, n=24)
        lens.ring(0.0, 0.0, -0.053, 0.285, 0.285, 0.033, 0.123, m.slate, 24)
        lens.ring(0.0, 0.0, -0.002, 0.274, 0.274, 0.013, 0.028, m.brass, 24)
        # Thin upper visor only. Preserve the cone subtended by the lens
        # from both lanes of the approach, including the close stop line.
        arc(lens, 0.25, 0.284, -0.023, 0.103, m.graphite, (28.0, 152.0), n=14)
        arc(lens, 0.261, 0.279, 0.077, 0.015, m.slate, (29.0, 151.0), n=14)
    # The blind side reads differently even from the next block. A
    # shielded radiator exhausts through five cutouts, behind an asymmetric
    # heat sink. Keep the glow warm and recessed, never a second signal.
    back = m.moved(x=-4.819, y=0.023, z=4.82, yaw=180).elevation()
    spindle(back, [(-0.11, 0.629), (-0.062, 0.614), (-0.026, 0.586), (0.006, 0.426)], m.hull, n=36)
    collar(back, -0.069, 0.637, 0.044, m.brass, n=36)
    spindle(back, [(-0.05, 0.455), (0.007, 0.458), (0.035, 0.434)], m.graphite, n=36)
    back.ring(0.0, 0.0, 0.012, 0.463, 0.463, 0.019, 0.062, m.slate, 36)
    shell = back.moved(yaw=30.0)
    for angle in (0.0, 180.0):
        q = shell.moved(yaw=angle)
        arc(q, 0.512, 0.589, -0.046, 0.038, m.slate, (9.0, 152.0), n=20)
        arc(q, 0.526, 0.545, -0.01, 0.017, m.brass, (22.0, 109.0), n=12)
        rose(q, 0.526, -0.119, -0.019, 0.033, 0.019, n=3)
    for i, w in enumerate((0.476, 0.616, 0.691, 0.642, 0.496)):
        x = -0.034 + 0.015 * i
        y = -0.241 + 0.119 * i
        shell.box(x, y, 0.04, w, 0.077, 0.028, m.black, cut=0.029, segments=2)
        shell.box(x, y, 0.052, w - 0.044, 0.044, 0.02, m.warm, cut=0.012)
        shell.box(x, y + 0.044, 0.049, w + 0.028, 0.039, 0.086, m.slate, cut=0.012)
    for x in (-0.177, 0.119):
        shell.box(x, -0.006, 0.078, 0.051, 0.657, 0.047, m.brass, cut=0.013)
        for y in (-0.281, 0.281):
            shell.drum(x, y, 0.104, 0.02, 0.02, 0.015, m.graphite, n=6)
    shell.ring(0.0, 0.0, 0.038, 0.403, 0.403, 0.023, 0.061, m.brass, 32)
    lug = shell.moved(x=0.389, y=0.0)
    spindle(lug, [(-0.031, 0.113), (0.074, 0.105), (0.099, 0.078)], m.hull, n=20)
    collar(lug, 0.092, 0.099, 0.04, m.slate, n=20)
    lug.drum(0.0, 0.0, 0.117, 0.061, 0.061, 0.038, m.graphite, n=16)
    lug.drum(0.0, 0.0, 0.134, 0.031, 0.031, 0.023, m.brass, n=6)


def boom(m):
    """Split arch, undercut from both sides. Nothing projects into the
    passing lane below the underside of the instrument.
    """
    top = ((0.012, 4.227), (-0.203, 5.611), (-2.803, 5.526), (-4.622, 5.157))
    blade(m, top, (0.302, 0.129), (0.237, 0.155), m.hull, y=(0.0, -0.156), edge=m.slate, facets=20)
    blade(m, top, (0.256, 0.105), (0.26, 0.166), m.brass, y=(0.0, -0.156), start=0.607, end=0.634, facets=2)
    blade(
        m,
        top,
        (0.028, 0.016),
        (0.114, 0.091),
        m.brass,
        lift=(0.148, 0.059),
        y=(0.0, -0.156),
        start=0.27,
        end=0.88,
        bevel=False,
    )
    lower = ((0.011, 3.348), (-0.218, 4.814), (-1.363, 5.012), (-4.368, 4.714))
    blade(m, lower, (0.212, 0.12), (0.197, 0.122), m.graphite, edge=m.brass, y=(0.0, -0.166), facets=18)
    blade(
        m,
        lower,
        0.029,
        (0.083, 0.072),
        m.warm,
        lift=(-0.103, -0.057),
        y=(0.0, -0.166),
        start=0.284,
        end=0.934,
        bevel=False,
    )
    blade(m, ((0.063, 3.347), (0.428, 4.537), (-0.444, 4.698), (-0.813, 5.145)), (0.053, 0.084), 0.119, m.brass)
    blade(
        m,
        ((-0.614, 4.423), (-1.406, 5.239), (-2.63, 5.391), (-3.862, 5.301)),
        (0.076, 0.052),
        0.069,
        m.brass,
        y=(0.0, -0.149),
        facets=12,
    )
    # Pin shoulders on the joints to each side of the upper arch.
    for side in (-1, 1):
        q = m.moved(x=-3.417, z=5.364, y=-0.127 + 0.074 * side, yaw=180 if side > 0 else 0.0)
        head = q.elevation()
        head.drum(0.0, 0.0, 0.027, 0.117, 0.117, 0.108, m.graphite, n=20)
        head.ring(0.0, 0.0, 0.073, 0.102, 0.102, 0.026, 0.026, m.brass, 20)
        head.drum(0.0, 0.0, 0.079, 0.059, 0.059, 0.031, m.slate, n=8)
    # Two tapered compression gussets bridge the gap behind the hub.
    for x, z in ((-3.336, 4.832), (-2.991, 4.845)):
        m.beam((x, -0.14, z), (x - 0.213, -0.12, 5.369), 0.074, m.slate, depth=0.097, n=6)
    sleeve = ((0.141, 2.913), (0.182, 4.141), (0.424, 5.483), (-0.073, 5.319))
    blade(m, sleeve, (0.059, 0.161), (0.222, 0.259), m.hull, edge=m.slate, facets=16)
    blade(m, sleeve, 0.034, 0.111, m.brass, lift=(0.023, 0.08), start=0.025, end=0.973, facets=14)
    collar(m, 5.025, 0.174, 0.062, m.brass)
    spindle(m, [(4.804, 0.152), (5.165, 0.142), (5.348, 0.119), (5.417, 0.064)], m.slate)
    collar(m, 5.332, 0.129, 0.047, m.brass)
    collar(m, 5.412, 0.142, 0.075, m.graphite)
    spindle(m, [(5.414, 0.128), (5.491, 0.112), (5.52, 0.079)], m.hull, 16)
    collar(m, 5.473, 0.121, 0.021, m.brass)


def kiosk(m):
    # Reuse the live walk/pause profiles and the exact press hotspot. On
    # approach a pedestrian sees a hand control, never a traffic lens.
    q = m.elevation(*REPEATER)
    spindle(q, [(-0.359, 0.182), (-0.226, 0.323), (-0.081, 0.351), (-0.052, 0.314)], m.slate, 24)
    collar(q, -0.169, 0.351, 0.04, m.brass, n=24)
    q.drum(0.0, 0.0, -0.053, 0.304, 0.304, 0.036, m.black, n=24)
    q.ring(0.0, 0.0, -0.058, 0.334, 0.334, 0.027, 0.073, m.hull, 24)
    arc(q, 0.315, 0.356, -0.08, 0.119, m.graphite, (36.0, 144.0))
    arc(q, 0.334, 0.351, 0.037, 0.015, m.brass, (35.0, 145.0))
    # The control is on the diagonal toward the painted call mark.
    p = m.moved(x=BUTTON[0], y=BUTTON[1], z=BUTTON[2], yaw=43.0).elevation()
    p.taper(
        0.0,
        0.0,
        -0.186,
        0.309,
        0.514,
        0.114,
        ((0.0, 0.068), (0.056, 0.005), (0.121, 0.0), (0.143, 0.018)),
        m.hull,
        n=4,
    )
    p.taper(0.0, 0.0, -0.071, 0.284, 0.474, 0.107, ((0.0, 0.012), (0.039, 0.018)), m.graphite, n=4)
    p.ring(0.0, 0.0, -0.025, 0.116, 0.116, 0.014, 0.048, m.brass, 24)
    p.ring(0.0, 0.0, -0.02, 0.096, 0.096, 0.009, 0.038, m.cyan, 24)
    p.drum(0.0, 0.0, -0.022, 0.082, 0.082, 0.044, m.slate, n=24)
    p.drum(0.0, 0.0, -0.003, 0.072, 0.072, 0.011, m.brass, n=24)
    for i in (-1, 0, 1):
        p.box(0.031 * i, 0.0, 0.004, 0.009, 0.071 - abs(i) * 0.031, 0.007, m.graphite, cut=0.003)
    for y in (-0.164, 0.161):
        p.drum(0.0, y, -0.034, 0.014, 0.014, 0.018, m.brass, 8)
        for sign in (-1, 1):
            for i in range(3):
                p.box((0.041 + 0.021 * i) * sign, y, -0.031, 0.011, 0.036 - 0.006 * i, 0.015, m.slate)


def signal(m):
    spindle(
        m,
        [(-0.183, 0.269), (0.109, 0.279), (0.258, 0.266), (0.333, 0.238), (0.409, 0.178), (0.503, 0.16)],
        m.graphite,
    )
    flange(m, 0.084, 0.291, 0.068, m.slate, n=16, bolts=6)
    collar(m, 0.349, 0.229, 0.071, m.brass)
    spindle(m, [(0.421, 0.151), (1.233, 0.146), (2.977, 0.149), (4.868, 0.137)], m.slate, 16)
    collar(m, 0.486, 0.171, 0.061, m.slate)
    collar(m, 0.861, 0.156, 0.061, m.brass)
    collar(m, 1.355, 0.156, 0.052, m.brass)
    collar(m, 2.785, 0.164, 0.084, m.graphite)
    collar(m, 2.834, 0.159, 0.019, m.brass)
    for i in range(3):
        q = m.moved(yaw=120.0 * i)
        blade(
            q,
            ((0.145, 1.389), (0.134, 1.615), (0.195, 2.389), (0.139, 2.769)),
            (0.026, 0.046),
            (0.053, 0.128),
            m.hull,
            edge=m.graphite,
            facets=7,
        )
    for sign in (-1, 1):
        q = m.moved(side=sign)
        blade(
            q,
            ((0.13, 0.424), (0.296, 0.573), (0.251, 0.921), (0.121, 0.962)),
            (0.062, 0.036),
            (0.135, 0.071),
            m.hull,
            edge=m.slate,
            facets=8,
        )
    head(m)
    boom(m)
    kiosk(m)
