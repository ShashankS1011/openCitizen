"""Tool charge and test trolley at the service panel of every second garage."""

from __future__ import annotations
from math import sin, cos, tau, pi
from ..nightlane.metal import cubic
from .joinery import rail
from .cloth import eyebrow


def coil(p, r, paint, *, mirror=1):
    """A sprung line retained between two interrupted reel cheeks."""
    p.drum(0.0, 0.0, 0.034, r, r, 0.058, p.graphite, 24)
    p.ring(0.0, 0.0, 0.063, r - 0.019, r - 0.019, 0.039, 0.026, p.steel, 28)
    p.drum(0.0, 0.0, 0.125, 0.42 * r, 0.42 * r, 0.144, p.tire, 14)
    # The wrapping is one continuous hose, with a run from the
    # inner limb to the upper hook. It is visible between the spokes.
    a0 = pi * 0.56
    count = 3

    def thread(t):
        a = a0 + tau * t * count
        rad = (0.496 + 0.391 * t) * r
        return (rad * cos(a), rad * sin(a), 0.109 - 0.008 * t)

    feed = [thread(j / 72) for j in range(73)]
    top = (0.188, 0.113, 0.16)
    feed += cubic(feed[-1], (-0.015, r + 0.101, 0.12), (0.184, r + 0.027, 0.147), top, 9)[1:]
    p.cable(feed, 0.113 * r, paint, 7)
    p.drum(0.0, 0.0, 0.186, 0.336 * r, 0.336 * r, 0.053, p.bronze, 14)
    p.ring(0.0, 0.0, 0.212, 0.338 * r, 0.338 * r, 0.095 * r, 0.031, p.steel, 16)
    p.drum(0.0, 0.0, 0.227, 0.157 * r, 0.157 * r, 0.036, p.hull, 8)
    for j in range(4):
        s = p.moved(yaw=j * 90 + 7 * mirror)
        s.beam((0.063, 0.0, 0.177), (r - 0.016, 0.014 * mirror, 0.147), 0.053, p.graphite, depth=0.062)
        s.beam(
            (r - 0.084, 0.016 * mirror, 0.147),
            (r - 0.047, 0.099 * mirror, 0.147),
            0.027,
            p.graphite,
            depth=0.06,
        )
        s.box(r - 0.037, 0.021, 0.18, 0.022, 0.073, 0.013, p.steel)
    x, y, z = top
    p.beam(top, (x, y - 0.101, z - 0.012), 0.047, p.steel, n=9)
    p.box(x, y - 0.052, 0.078, 0.059, 0.059, 0.157, p.tire, cut=0.008)


def exchanger(p):
    # Filled station. The pale flanges reveal the character of the
    # pressure housing from either flank without adding another display.
    p.plate(1.284, 0.594, 0.161, p.graphite, 0.083, 0.022)
    p.box(0.0, 0.0, 0.03, 1.294, 0.402, 0.344, p.tire, cut=0.057)
    p.moved(z=0.156).plate(1.251, 0.557, 0.058, p.steel, 0.071, 0.013)
    d = p.moved(x=0.302, z=0.211)
    d.drum(0.0, 0.0, 0.02, 0.236, 0.236, 0.058, p.bronze, 18)
    d.ring(0.0, 0.0, 0.048, 0.207, 0.207, 0.031, 0.043, p.graphite, 24)
    d.drum(0.0, 0.0, 0.049, 0.185, 0.185, 0.016, p.hull, 20)
    for j in range(15):
        t = d.moved(yaw=198.0 - j * 15.6)
        t.box(0.136, 0.0, 0.061, 0.048 if j % 3 == 0 else 0.028, 0.013, 0.016, p.tire)
    d.moved(yaw=43).box(0.063, 0.0, 0.075, 0.162, 0.017, 0.026, p.red)
    d.drum(0.0, 0.0, 0.08, 0.029, 0.029, 0.032, p.graphite, 9)
    for j in range(2):
        a = p.moved(-0.428 + 0.297 * j, 0.087, 0.209)
        a.plate(0.235, 0.199, 0.066, p.tire, 0.027, 0.009)
        a.box(0.0, 0.0, 0.062, 0.175, 0.124, 0.033, p.cobalt, cut=0.014)
        for h in range(3):
            a.box(0.0, 0.044 - h * 0.041, 0.079, 0.124, 0.013, 0.012, p.warm if h != j else p.tire)
        a.drum(0.0, -0.226, 0.028, 0.071, 0.071, 0.087, p.graphite, 9)
        a.drum(0.0, -0.226, 0.083, 0.046, 0.046, 0.045, p.red if j else p.cobalt, 9)


def filter_pack(q, skin):
    q.lathe(
        ((-0.294, 0.102), (-0.267, 0.141), (-0.224, 0.146), (0.192, 0.146), (0.269, 0.102), (0.305, 0.077)),
        skin,
        16,
    )
    for dz in (-0.185, 0.122):
        q.ring(0.0, 0.0, dz, 0.167, 0.167, 0.032, 0.064, q.steel, 16)
        q.box(0.0, 0.14, dz, 0.213, 0.132, 0.056, q.graphite, cut=0.019)
    for h in (0.212, -0.24):
        q.ring(0.0, 0.0, h, 0.149, 0.149, 0.019, 0.027, q.bronze, 16)
    q.drum(0.0, 0.0, 0.327, 0.059, 0.059, 0.082, q.graphite, 9)


def pump(q):
    # Supported drain manifold under the hose. Service covers on the
    # original right-hand side stay behind their own open access space.
    for x in (0.513, 1.354, 2.212):
        rail(q, x, 0.36, 2.038, 0.072, q.graphite)
    q.box(1.372, 0.749, 0.0, 1.781, 0.597, 0.183, q.graphite, cut=0.041)
    q.box(1.372, 0.749, 0.091, 1.702, 0.53, 0.058, q.tire, cut=0.037)
    for k in range(4):
        x = 0.758 + k * 0.408
        pos = q.moved(x, 0.696, 0.27).pitched(-90.0)
        filter_pack(pos, q.cobalt if k % 3 else q.bronze)
        q.cable(
            cubic((x - 0.14, 1.092, 0.105), (x - 0.14, 1.193, 0.2), (x, 1.235, 0.27), (x, 1.018, 0.27), 8),
            0.036,
            q.steel,
            8,
        )
    q.box(1.366, 1.103, 0.101, 1.823, 0.105, 0.132, q.graphite)
    q.box(1.366, 1.118, 0.177, 1.722, 0.043, 0.026, q.steel)
    exchanger(q.moved(1.652, 1.579, 0.089))
    coil(q.moved(0.71, 1.627, 0.064), 0.326, q.red)
    # The trace-arm and exposed plumbing climb up beside the valve.
    for j in range(2):
        x = 2.453 + 0.099 * j
        h = 2.927 - 0.098 * j
        end = (x, h - 0.12, 0.117)
        q.beam((x, 1.43, 0.117), end, 0.073, q.graphite if j else q.bronze, n=10)
        q.cable(
            cubic(end, (x, h, 0.117), (x - 0.073, h, 0.117), (x - 0.177, h, 0.117), 6), 0.073, q.graphite, 9
        )
        q.beam((x - 0.177, h, 0.117), (0.473, h, 0.117), 0.073, q.graphite, n=9)
        for c in (0.524, 1.321, 2.232):
            q.box(c, h, 0.041, 0.091, 0.099, 0.282, q.steel, cut=0.014)
        for c in (1.449, 2.552):
            q.box(x, c, 0.041, 0.091, 0.1, 0.25, q.steel, cut=0.014)
    q.box(1.391, 2.144, -0.01, 1.768, 0.087, 0.174, q.graphite)
    q.box(1.391, 2.141, 0.087, 1.699, 0.039, 0.043, q.warm)


def dynamos(m):
    f = m.section(4.0, 0.0, 0.0)
    eyebrow(f.moved(2.121, 3.392), 3.764, 0.19, 0.586, m.indigo, m.linen, bands=5)
    pump(f)
    # A flexible supply drops below the gauge and doubles back to the
    # first overhead return. Keep the ends crimped inside their fittings.
    f.cable(
        cubic((1.218, 1.426, 0.38), (1.206, 0.966, 0.44), (2.378, 0.913, 0.37), (2.452, 1.449, 0.114), 14),
        0.041,
        m.tire,
        8,
    )
    f.cable(
        cubic((1.521, 1.426, 0.38), (1.516, 1.203, 0.419), (0.295, 1.474, 0.566), (0.347, 2.039, 0.117), 16)
        + cubic((0.347, 2.039, 0.117), (0.409, 2.273, 0.047), (0.68, 2.046, 0.091), (0.809, 2.148, 0.043), 8)[
            1:
        ],
        0.022,
        m.red,
        7,
    )
