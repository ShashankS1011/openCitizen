"""Street-side cooling, service and splicing workshops."""

from __future__ import annotations

from ..nightlane.metal import cubic, radial
from .cloth import swag
from .reels import coil


def braid(q, bends, d, mat, n=6):
    p, *controls = bends
    pts = [p]
    if len(controls) % 3:
        raise ValueError("cubic train")
    for i in range(0, len(controls), 3):
        a, b, c = controls[i : i + 3]
        pts.extend(cubic(pts[-1], a, b, c, n)[1:])
    q.cable(pts, d, mat, 6)
    return pts


def jaw(q, r, slot):
    q.cable(radial(-42.0, 222.0, r, 13), 0.39 * r, slot, 6)
    for i in (-1.0, 1.0):
        q.beam((i * r * 0.773, -0.533 * r, 0.0), (i * r * 0.736, -0.933 * r, 0.0), 0.469 * r, slot, n=7)


def spanner(q, len_m, r, mat, *, missing=False):
    if missing:
        # Faster fading behind the often-used bar. Bright around the peg,
        # dull beneath the grip. Only the flush silhouette remains.
        q.box(0.0, -len_m * 0.53, 0.003, r * 0.651, len_m, 0.006, q.slate, cut=0.007)
        q.drum(0.0, -len_m, 0.003, r * 0.61, r * 0.62, 0.006, q.slate, 7)
        q.ring(0.0, 0.0, 0.003, r, r, 0.491 * r, 0.007, q.slate, 10)
        q.moved(y=-len_m, z=0.007).box(0.0, 0.0, 0.0, r * 0.872, 0.011, 0.004, q.tire)
        return
    q.beam((0.0, -0.918 * r, 0.0), (0.0, -len_m, 0.0), 0.417 * r, q.steel, n=6)
    q.beam((0.0, -len_m, 0.0), (0.0, 0.081 - len_m, 0.0), 0.763 * r, mat, n=8)
    q.ring(0.0, -len_m - 0.012, 0.0, 0.507 * r, 0.507 * r, 0.198 * r, 0.519 * r, q.steel, 8)
    jaw(q.moved(yaw=180.0), r, q.steel)


def console(q):
    # Half a bank of exchanged purifier wafers. The door pivots left.
    q.plate(0.394, 0.773, 0.044, q.graphite, 0.051, 0.011)
    q.moved(z=0.042).banding(0.38, 0.749, 0.022, 0.084, q.steel, 0.034)
    q.box(0.0, 0.0, 0.044, 0.266, 0.641, 0.067, q.tire)
    for j in range(5):
        y = 0.278 - 0.111 * j
        if j == 3:
            for i in range(6):
                q.box(-0.106 + 0.042 * i, y, 0.081, 0.011, 0.03, 0.024, q.bronze)
            continue
        p = q.moved(0.0, y, 0.075)
        p.plate(0.251, 0.09, 0.032, q.red if j == 1 else q.slate, 0.013)
        p.box(-0.066, 0.0, 0.031, 0.068, 0.04, 0.012, q.tire)
        p.box(-0.079, 0.0, 0.037, 0.017, 0.017, 0.004, q.warm if j <= 1 else q.bronze)
        p.box(0.051, 0.0, 0.034, 0.092, 0.051, 0.017, q.steel, cut=0.008)
        p.box(0.054, 0.0, 0.041, 0.07, 0.013, 0.006, q.graphite)
    for j in range(3):
        p = q.moved((j - 1) * 0.089, -0.286, 0.068)
        p.drum(0.0, 0.0, 0.016, 0.036, 0.036, 0.057, q.bronze, 9)
        p.drum(0.0, 0.0, 0.056, 0.029, 0.029, 0.042, q.graphite, 7)
        p.drum(0.0, 0.0, 0.073, 0.016, 0.016, 0.011, q.red if j == 0 else q.tire, 6)
    for y in (-0.226, 0.219):
        q.beam((-0.196, y - 0.085, 0.113), (-0.196, y + 0.085, 0.113), 0.044, q.steel, n=8)
    # Door has been folded back. Its gasket and a diagram go on the
    # inward side. Keep the corners tucked under the shelf projection.
    leaf = q.moved(-0.196, 0.0, 0.115).pitched(90.0).moved(yaw=155.0).pitched(-90.0)
    f = leaf.moved(0.191)
    f.plate(0.391, 0.753, 0.032, q.slate, 0.031)
    # The inner face has local Z negative and has swung out to the street.
    a = f.pitched(180.0)
    a.moved(z=0.0).banding(0.341, 0.698, 0.024, 0.013, q.graphite, 0.026)
    a.moved(y=-0.14, z=0.0).plate(0.241, 0.221, 0.003, q.hull, 0.011, 0.001)
    for x, y, length in ((-0.03, -0.076, 0.147), (-0.065, -0.132, 0.071), (0.039, -0.179, 0.112)):
        a.box(x, y, 0.004, length, 0.017, 0.005, q.red if length > 0.113 else q.graphite)
    for j in range(3):
        a.box(-0.063 + 0.053 * j, -0.118, 0.004, 0.008, 0.087, 0.005, q.graphite)
    a.box(-0.173, 0.017, -0.004, 0.067, 0.147, 0.042, q.graphite, cut=0.013)
    for y in (0.112, 0.163, 0.214):
        a.box(0.0, y, 0.003, 0.221, 0.024, 0.014, q.slate, cut=0.008)


def test_loop(p, *, raised=False):
    console(p)
    # Dead length in the hose gathers beneath the hook. Each cable still
    # leaves a port, with a pocket crimp or a parked head at the far end.
    loose = 0.310 if raised else 0.0
    braid(
        p,
        [
            (-0.089, -0.286, 0.138),
            (-0.096, -0.51, 0.31),
            (-0.184, -0.924 + loose, 0.209),
            (-0.514, -0.947 + loose, 0.169),
            (-0.897, -0.976 + loose, 0.137),
            (-0.929, -0.561, 0.214),
            (-1.073, -0.492, 0.158),
        ],
        0.018,
        p.red,
        9,
    )
    braid(
        p,
        [
            (0.0, -0.286, 0.138),
            (-0.012, -0.671, 0.303),
            (-0.122, -1.037 + loose, 0.212),
            (-0.451, -1.073 + loose, 0.174),
            (-0.817, -1.113 + loose, 0.138),
            (-1.016, -0.809, 0.253),
            (-1.061, -0.538, 0.166),
        ],
        0.017,
        p.tire,
        9,
    )
    a = p.moved(-1.075, -0.533, 0.149)
    a.box(0.0, 0.0, -0.138, 0.103, 0.082, 0.336, p.graphite, cut=0.024)
    a.drum(0.0, 0.0, 0.022, 0.049, 0.049, 0.064, p.bronze, 8)
    a.drum(0.0, 0.0, 0.051, 0.036, 0.036, 0.019, p.tire, 8)
    a.box(0.01, -0.096, 0.023, 0.089, 0.147, 0.056, p.hull, cut=0.02)
    a.box(0.012, -0.093, 0.052, 0.061, 0.06, 0.013, p.tire, cut=0.012)
    a.box(0.009, -0.09, 0.06, 0.034, 0.026, 0.008, p.warm)


def sluice(m):
    p = m.elevation(-0.377, 0.061, 1.827)
    test_loop(p, raised=True)
    p.box(0.0, 0.0, -0.107, 0.117, 0.783, 0.232, m.graphite, cut=0.018)
    p.box(-0.737, -0.533, -0.083, 0.891, 0.069, 0.211, m.graphite, cut=0.024)
    # One loose registration tie rather than a third jumper.
    q = p.moved(0.114, -0.376, 0.091, yaw=11.0)
    q.beam((0.0, 0.017, 0.026), (0.0, -0.111, 0.044), 0.014, m.bronze, n=7)
    q.box(0.0, -0.101, 0.041, 0.034, 0.041, 0.027, m.bronze, cut=0.007)
    swag(q.moved(y=-0.097, z=0.041), 0.097, 0.247, m.wine, m.hull, fold=0.014, wind=0.023, split=0.217, n=7)
    for x in (-0.937, -0.553):
        p.box(x, -0.526, -0.07, 0.061, 0.109, 0.437, m.bronze, cut=0.021)


def slip(m):
    # A repairman's waxed rain wrap on the far stem and a temporary
    # filter changing tray, two soaked cells with couplings still fitted.
    p = m.elevation(-0.839, 0.016, 1.272)
    p.box(0.0, -0.693, 0.001, 1.227, 0.043, 0.482, p.graphite, cut=0.029)
    p.box(0.0, -0.671, 0.023, 1.137, 0.046, 0.407, p.steel, cut=0.013)
    for s in (-1.0, 1.0):
        q = p.moved(x=s * 0.501)
        q.beam((0.0, -0.69, 0.182), (0.0, -0.229, -0.121), 0.024, p.bronze, n=6)
        q.box(0.0, -0.474, -0.132, 0.059, 0.574, 0.174, p.graphite, cut=0.014)
    for x, y, kind, mat in ((-0.419, -0.029, 0, p.hull), (-0.152, 0.023, 1, p.slate)):
        q = m.moved(x - 0.839, y, 0.638, yaw=18.0 - 33.0 * kind)
        q.lathe([(-0.006, 0.117), (0.037, 0.12), (0.319, 0.116), (0.33, 0.082), (0.4, 0.079)], p.tire, 13)
        for j in range(7):
            h = 0.058 + j * 0.039
            q.drum(0.0, 0.0, h, 0.124, 0.124, 0.019, mat, 13)
        q.ring(0.0, 0.0, 0.379, 0.103, 0.103, 0.026, 0.036, q.bronze, 14)
        q.drum(0.0, 0.0, 0.416, 0.064, 0.064, 0.033, q.steel, 8)
        q.elevation(0.0, -0.121, 0.156).plate(0.069, 0.084, 0.013, q.orange, 0.011, 0.003)
    a = m.moved(-0.441, 0.0, 0.641, yaw=-6.0)
    a.box(0.0, 0.0, 0.008, 0.301, 0.261, 0.032, m.tire, cut=0.021)
    for u in range(3):
        a.ring(-0.091 + u * 0.094, -0.044, 0.031, 0.043, 0.043, 0.022, 0.017, m.bronze, 9)
    for u in (0.014, 0.05, 0.081):
        a.box(-0.04, u, 0.032, 0.166, 0.023, 0.022, m.steel)
    p.box(0.0, -0.821, -0.032, 1.201, 0.236, 0.169, m.slate, cut=0.024)
    p.box(0.0, -0.824, 0.082, 1.131, 0.117, 0.067, m.graphite, cut=0.013)
    for x in (-0.335, 0.335):
        p.box(x, -0.823, 0.12, 0.145, 0.031, 0.043, p.bronze, cut=0.012)
    # The cloth slumps more on the free lower left edge.
    q = m.elevation(1.447, -0.004, 1.954)
    q.box(0.0, 0.0, -0.224, 0.082, 0.061, 0.671, q.graphite, cut=0.023)
    q.drum(0.0, 0.0, 0.112, 0.036, 0.036, 0.052, q.bronze, 7)
    q.ring(0.0, -0.053, 0.126, 0.061, 0.063, 0.013, 0.012, q.steel, 12)
    q.box(0.0, -0.111, 0.128, 0.053, 0.052, 0.067, q.bronze, cut=0.011)
    swag(
        q.moved(0.0, -0.114, 0.117, yaw=-6.0),
        0.258,
        0.836,
        m.orange,
        m.tire,
        wind=0.093,
        rake=-0.112,
        fold=0.053,
    )


def check(m):
    """A call for maintenance at the low return fan."""
    p = m.elevation(1.356, 0.088, 1.334)
    test_loop(p)
    p.box(0.0, 0.017, -0.091, 0.079, 0.694, 0.191, p.slate, cut=0.014)
    p.box(0.043, 0.39, -0.058, 0.219, 0.097, 0.251, p.graphite, cut=0.022)
    p.beam((-1.072, -0.534, 0.0), (-0.541, -0.544, -0.113), 0.042, p.graphite, n=5)


def bypass(m):
    """Reserve cold line fixed below the compressor intake."""
    p = m.elevation(-0.937, 0.033, 1.291)
    p.box(0.0, 0.0, -0.054, 0.697, 0.721, 0.274, p.graphite, cut=0.083)
    p.plate(0.671, 0.686, 0.096, p.slate, 0.071)
    coil(p.moved(z=0.091), 0.288, p.orange)
    a = p.moved(0.182, 0.099, 0.271)
    braid(
        a,
        [
            (0.0, 0.0, 0.0),
            (0.144, 0.411, 0.009),
            (0.551, 0.048, -0.238),
            (0.547, -0.493, -0.17),
            (0.542, -1.11, -0.088),
            (0.641, -1.098, -0.129),
            (0.722, -0.904, -0.178),
        ],
        0.032,
        m.tire,
        9,
    )
    a.drum(0.724, -0.902, -0.237, 0.049, 0.049, 0.284, p.steel, 8)
    a.box(0.711, -0.805, -0.129, 0.097, 0.241, 0.09, p.bronze, cut=0.02)
    p.box(0.0, -0.469, -0.131, 0.103, 0.457, 0.479, p.graphite, cut=0.026)
    p.box(0.0, -0.683, -0.096, 0.417, 0.307, 0.282, p.graphite, cut=0.036)
    for j in range(4):
        p.box(0.0, -0.768 + j * 0.053, 0.048, 0.318, 0.024, 0.037, p.steel, cut=0.009)
    a = p.moved(0.732, 0.099, -0.032)
    a.box(0.0, 0.0, -0.057, 0.042, 0.691, 0.277, p.graphite, cut=0.022)
    a.drum(0.0, 0.341, 0.091, 0.041, 0.041, 0.049, p.bronze, 8)
    a.drum(0.0, 0.341, 0.113, 0.034, 0.034, 0.031, p.tire, 8)
