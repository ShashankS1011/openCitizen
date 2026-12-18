"""Common street joinery, floor feet and the vendor's hand tools."""

from ..nightlane.metal import radial


def arc(q, start, end, r, size, slot, n=12, z=0.0, ry=None):
    q.cable(radial(start, end, r, n, z=z, ry=ry), size, slot, 7)


def turn(q, outline, slot, n=16):
    """Profile of an open ring in axial distance and radius."""
    q.lathe([*outline, outline[0]], slot, n, caps=False)


def screw(q, r=0.019):
    q.drum(0.0, 0.0, 0.002, r, r, 0.018, q.steel, 6)
    q.box(0.0, 0.0, 0.011, r * 1.264, r * 0.323, 0.005, q.tire)


def pin(q, w):
    q.drum(0.0, 0.0, 0.003, w * 0.52, w * 0.52, 0.017, q.tire, 10)
    screw(q.moved(z=0.009), w * 0.374)


def mat(q, w, d, slot):
    # Thin levelling runners seat on the structural grade even under a raised
    # pavement inlay. Keep visible pads clear of the 5 cm inspection channel.
    for j in (-1.0, 1.0):
        q.box(w * 0.413 * j, 0.0, 0.036, w * 0.134, d - 0.054, 0.072, q.tire, cut=0.022)
    q.box(0.0, 0.0, 0.063, w, d, 0.049, slot, cut=0.044, segments=2)
    q.rim(0.0, 0.0, 0.079, w - 0.036, d - 0.036, 0.026, 0.044, 0.017, q.graphite)
    return q.moved(z=0.086)


def foot(q, r=0.042):
    q.drum(0.0, 0.0, 0.036, r, r, 0.072, q.tire, 9)
    q.drum(0.0, 0.0, 0.063, 0.861 * r, 0.861 * r, 0.034, q.steel, 9)


def stool(q, slot):
    for i in range(3):
        p = q.moved(yaw=i * 120.0 + 42.0)
        foot(p.moved(0.182))
        p.beam((0.182, 0.0, 0.052), (0.119, 0.0, 0.457), 0.042, q.steel, n=7)
    q.ring(0.0, 0.0, 0.197, 0.161, 0.161, 0.024, 0.024, q.graphite, 16)
    q.drum(0.0, 0.0, 0.429, 0.211, 0.211, 0.058, q.graphite, 15)
    q.lathe([(0.443, 0.163), (0.467, 0.207), (0.523, 0.206), (0.549, 0.174)], slot, 16)
    q.ring(0.0, 0.0, 0.492, 0.211, 0.211, 0.027, 0.019, q.hide, 16)
    q.solid(0.0, 0.0, 0.271, 0.343, 0.341, 0.542, cut=0.087)
    return q.moved(z=0.546)


def spanner(q, d, slot):
    q.box(0.0, 0.0, 0.009, 0.03, d, 0.021, slot, cut=0.009)
    arc(q.moved(y=0.461 * d), 124.0, 417.0, 0.041, 0.019, slot, 10, 0.011)
    q.ring(0.0, -d * 0.491, 0.009, 0.036, 0.036, 0.019, 0.024, slot, 10)


def cell(q, shade):
    q.box(0.0, 0.0, 0.051, 0.282, 0.157, 0.113, q.graphite, cut=0.028)
    q.box(0.0, 0.0, 0.108, 0.248, 0.131, 0.037, shade, cut=0.032)
    for i in (-1.0, 1.0):
        q.box(0.078 * i, 0.0, 0.106, 0.031, 0.167, 0.057, q.tire, cut=0.009)
        q.box(0.078 * i, 0.0, 0.143, 0.029, 0.081, 0.024, q.steel)
    for j in range(3):
        q.box((j - 1) * 0.027, 0.0, 0.127, 0.017, 0.054, 0.012, q.arc if j == 1 else q.cobalt)


def lamp(q, slot):
    """A caged work light, origin at the strain relief above the shade."""
    q.drum(0.0, 0.0, -0.037, 0.048, 0.048, 0.099, q.graphite, 11)
    q.lathe([(-0.164, 0.139), (-0.146, 0.138), (-0.093, 0.061), (-0.077, 0.052)], q.bronze, 13)
    q.lathe([(-0.312, 0.043), (-0.285, 0.083), (-0.144, 0.079)], slot, 13)
    q.drum(0.0, 0.0, -0.296, 0.087, 0.087, 0.031, q.tire, 12)
    q.ring(0.0, 0.0, -0.241, 0.096, 0.096, 0.016, 0.018, q.brass, 13)
    for j in range(5):
        p = q.moved(yaw=j * 72.0)
        p.beam((0.078, 0.0, -0.296), (0.106, 0.0, -0.139), 0.013, q.graphite, n=5)


def crock(q, r, h, shade, lid):
    q.lathe(
        [
            (-0.002, 0.617 * r),
            (0.077 * h, 0.732 * r),
            (0.383 * h, r),
            (0.632 * h, 0.99 * r),
            (0.841 * h, 0.752 * r),
            (0.896 * h, 0.493 * r),
            (0.94 * h, 0.483 * r),
            (h, 0.566 * r),
            (h, 0.365 * r),
            (0.922 * h, 0.346 * r),
            (0.811 * h, 0.572 * r),
        ],
        shade,
        13,
    )
    q.ring(0.0, 0.0, 0.414 * h, r * 1.031, r * 1.031, 0.018, h * 0.116, lid, 13)
    q.drum(0.0, 0.0, 0.868 * h, 0.421 * r, 0.421 * r, 0.077 * h, q.tire, 12)
