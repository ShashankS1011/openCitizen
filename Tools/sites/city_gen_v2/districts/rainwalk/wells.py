"""Service and light coffers over actual paths beneath the inhabited slab.

The reveal draws up to a dark mounting collar. The recessed lenses use the
existing glass emission, preserving the district's light and shadow budgets.
"""

from ...harbour.metal import bend

STYLES = ("gimbal", "combs", "gill")


def spine(m, coat):
    m.box(0.0, 0.0, 0.047, 2.614, 0.324, 0.106, m.graphite, cut=0.133, segments=3)
    m.solid(0.0, 0.0, 0.071, 2.631, 0.402, 0.15, cut=0.117)
    for side in (-1, 1):
        m.box(0.0, side * 0.172, 0.066, 2.311, 0.047, 0.065, coat, cut=0.016)
        m.box(1.216 * side, 0.0, 0.086, 0.192, 0.496, 0.126, m.slate, cut=0.051, segments=2)
        m.drum(1.216 * side, 0.0, 0.148, 0.063, 0.063, 0.028, m.graphite, n=8)


def gimbal(m):
    """Scalloped ceramic light wells between a pair of continuous supply rails."""
    spine(m, m.bronze)
    for x, r in ((-0.763, 0.239), (0.0, 0.309), (0.763, 0.239)):
        p = m.moved(x)
        p.lathe(((0.061, r * 0.65), (0.094, r * 0.96), (0.162, r), (0.218, r * 0.88)), m.hull, n=20)
        p.drum(0.0, 0.0, 0.148, r * 1.012, r * 1.012, 0.042, m.bronze, n=20)
        p.drum(0.0, 0.0, 0.216, r * 0.755, r * 0.755, 0.028, m.tire, n=20)
        p.lathe(((0.223, r * 0.623), (0.247, r * 0.612), (0.274, r * 0.412)), m.warm, n=20)
        p.drum(0.0, 0.0, 0.273, r * 0.231, r * 0.231, 0.017, m.bronze, n=12)
        for angle in (0.0, 120.0, 240.0):
            q = p.moved(yaw=angle)
            q.beam((0.03, 0.0, 0.275), (r * 0.79, 0.0, 0.215), 0.016, m.bronze)
        p.drum(0.0, 0.0, 0.145, r * 0.926, r * 0.926, 0.218, -1, n=10, solid=True)
    for x in (-0.38, 0.38):
        m.box(x, 0.0, 0.098, 0.143, 0.374, 0.12, m.slate, cut=0.029)
        m.box(x, 0.0, 0.158, 0.071, 0.233, 0.025, m.steel, cut=0.022)


def combs(m):
    """Ladder baffles keep the warm centre out of sight along the lane."""
    spine(m, m.slate)
    m.box(0.0, 0.0, 0.132, 2.341, 0.44, 0.109, m.tire, cut=0.128)
    m.box(0.0, 0.0, 0.184, 2.154, 0.302, 0.041, m.warm, cut=0.106, segments=3)
    m.solid(0.0, 0.0, 0.172, 2.352, 0.573, 0.188, cut=0.112)
    for y in (-0.246, 0.246):
        m.box(0.0, y, 0.172, 2.221, 0.105, 0.124, m.bronze, cut=0.034, segments=3)
        m.box(0.0, y, 0.229, 2.095, 0.035, 0.024, m.graphite, cut=0.009)
    for j in range(11):
        x = (j - 5) * 0.187
        a = m.moved(x)
        bend(
            a,
            [
                (0.0, -0.254, 0.155),
                (0.0, -0.219, 0.232),
                (0.0, -0.106, 0.273),
                (0.0, 0.106, 0.273),
                (0.0, 0.219, 0.232),
                (0.0, 0.254, 0.155),
            ],
            0.043,
            0.05,
            m.slate if j % 3 else m.bronze,
            cut=0.007,
        )


def gill(m):
    """U-bend with paired cold pilot strips and a hinged access grille."""
    spine(m, m.orange)
    m.solid(0.0, 0.0, 0.162, 2.477, 0.544, 0.137, cut=0.103)
    for y in (-0.201, 0.201):
        m.cable(
            [
                (-1.21, 0.0, 0.131),
                (-1.139, y * 0.716, 0.148),
                (-1.047, y, 0.163),
                (1.008, y, 0.163),
                (1.117, y * 0.704, 0.129),
                (1.219, 0.0, 0.125),
            ],
            0.122,
            m.slate,
            n=10,
        )
        for x in (-0.85, -0.024, 0.854):
            m.beam((x - 0.047, y, 0.163), (x + 0.047, y, 0.163), 0.153, m.graphite, n=10)
            m.beam((x + 0.048, y, 0.163), (x + 0.063, y, 0.163), 0.141, m.orange, n=10)
    for x in (-0.546, 0.521):
        q = m.moved(x)
        q.box(0.0, 0.0, 0.146, 0.934, 0.218, 0.151, m.graphite, cut=0.049)
        q.box(0.007, 0.0, 0.217, 0.78, 0.127, 0.034, m.arc, cut=0.042)
        for u in (-0.246, 0.0, 0.269):
            q.box(u, 0.0, 0.234, 0.021, 0.201, 0.033, m.steel, cut=0.005)


def build(m, style):
    {"gimbal": gimbal, "combs": combs, "gill": gill}[style](m.pitched(180.0))
