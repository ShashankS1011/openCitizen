"""Moulded lining, bearings and sail rails. Right-handed elevation drawings."""

from math import cos, sin, pi

from ...harbour.metal import bend


def arch(width, height, rise, inset, z, n=20):
    """A vertical pair of jambs and an elliptical head, on a continuous sill."""
    r = width * 0.5 - inset
    y = height - rise
    k = rise - inset
    foot = 0.056
    pts = [(-r, foot + inset, z), (-r + foot, inset, z), (r - foot, inset, z), (r, foot + inset, z)]
    pts.extend((r * cos(i * pi / n), y + k * sin(i * pi / n), z) for i in range(n + 1))
    return pts


def reveal(p, width, height, rise, profiles, coat):
    p.loft([arch(width, height, rise, inset, z) for inset, z in profiles], coat, False, False)


def ring(p, r, thickness, z, depth, mat, n=32, ry=None):
    ry = r if ry is None else ry
    p.loft(
        [
            [((r - k) * cos(2 * pi * i / n), (ry - k) * sin(2 * pi * i / n), d) for i in range(n)]
            for k, d in (
                (0.0, z),
                (0.0, z + depth),
                (thickness, z + depth),
                (thickness, z),
                (0.0, z),
            )
        ],
        mat,
        False,
        False,
    )


def rib(p, curve, width, depth, material):
    bend(p, curve, depth, width, material, along=(0.0, 0.0, 1.0))


def adjuster(p, x, y, z, size, mat, metal):
    """Quarter-turn fastener with the captive end projecting from the bezel."""
    p.drum(x, y, z, size, size, 0.017, mat, n=8)
    p.box(x, y, z + 0.009, size * 1.28, size * 0.194, 0.004, metal)


def proscenium(p, width, height, rise, metal, accent, source):
    """Cast reveal, dark absorbent back and a narrow light returned under its lip."""
    p.loft([arch(width, height, rise, 0.0, z) for z in (-0.009, 0.031)], p.darkport)
    # The case, its lower panel and deep sill collide. The trim and delicate
    # instruments occupy the last few centimetres of the same assembly.
    p.loft([arch(width, height, rise, 0.014, z, 8) for z in (-0.006, 0.209)], -1, True)
    reveal(
        p,
        width,
        height,
        rise,
        [
            (0.016, 0.019),
            (0.016, 0.067),
            (0.054, 0.082),
            (0.116, 0.082),
            (0.139, 0.053),
            (0.139, 0.011),
            (0.016, 0.019),
        ],
        metal,
    )
    reveal(
        p,
        width,
        height,
        rise,
        [(0.078, 0.068), (0.078, 0.087), (0.094, 0.087), (0.094, 0.061), (0.078, 0.068)],
        accent,
    )
    reveal(
        p,
        width,
        height,
        rise,
        [
            (0.142, 0.017),
            (0.142, 0.158),
            (0.197, 0.174),
            (0.217, 0.159),
            (0.227, 0.018),
            (0.142, 0.017),
        ],
        p.graphite,
    )
    reveal(
        p,
        width,
        height,
        rise,
        [(0.164, 0.137), (0.166, 0.173), (0.18, 0.178), (0.18, 0.14), (0.164, 0.137)],
        accent,
    )
    # Curved light grazes the inside of the head. No point lights or glazed overlays.
    crown = arch(width, height, rise, 0.229, 0.096)[4:]
    rib(p, crown, 0.015, 0.042, source)
    span = width - 0.42
    p.box(0.0, 0.223, 0.112, span, 0.106, 0.244, p.graphite, cut=0.031)
    p.box(0.0, 0.255, 0.21, span - 0.02, 0.045, 0.071, accent, cut=0.015)
    for side in (-1.0, 1.0):
        x = side * (width * 0.5 - 0.187)
        # Lift-off hinge and keeper at eye height.
        for y in (0.39, height * 0.593):
            p.box(x, y, 0.174, 0.084, 0.151, 0.045, metal, cut=0.018)
            adjuster(p, x, y, 0.199, 0.019, accent, p.darkport)


def shutter(p, x, y, width, height, accent, n):
    """A low maintenance door with sloped, air-spaced louvres."""
    f = p.moved(x, y, 0.022)
    f.plate(width, height, 0.061, p.graphite, 0.049)
    f.moved(z=0.06).plate(width - 0.154, height - 0.102, 0.014, p.darkport, 0.018, n=1)
    for i in range(n):
        a = (i - (n - 1) * 0.5) * (height - 0.145) / n
        f.moved(-0.013, a, 0.074).pitched(-22.0).box(
            0.0, 0.0, 0.008, width - 0.188, 0.028, 0.036, accent, cut=0.009
        )
    for x1 in (-1.0, 1.0):
        adjuster(f, x1 * (width * 0.5 - 0.038), 0.0, 0.067, 0.016, accent, p.darkport)
