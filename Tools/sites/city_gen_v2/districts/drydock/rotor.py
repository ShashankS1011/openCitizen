"""Twin-leg mobile portal crane and an uncowled orbital transfer thruster."""

from __future__ import annotations

from math import cos, radians, sin

from .parts import blade, cubic, skid, switchbox


def arc(q, r, z, width, depth, start, end, finish, segments=8):
    """Annular service cover with square-cut ends in the axial plane."""

    def section(angle):
        x, y = cos(angle), sin(angle)
        return [
            (x * u, y * u, z + v) for u, v in ((r - width, depth), (r, depth), (r, 0.0), (r - width, 0.0))
        ]

    q.loft([section(radians(start + (end - start) * i / segments)) for i in range(segments + 1)], finish)


def core(q):
    """Rotor frame. Positive Z faces the visitor along the thrust axis."""
    # Intake, middle case and exposed reduction stage at the back.
    q.ring(0.0, 0.0, 0.29, 2.315, 2.315, 0.215, 2.02, q.tire, 60)
    q.drum(0.0, 0.0, -0.84, 2.248, 2.248, 0.341, q.graphite, 48)
    q.lathe(
        [
            (-1.819, 1.44),
            (-1.664, 1.58),
            (-1.552, 1.68),
            (-1.46, 1.68),
            (-1.19, 1.94),
            (-1.159, 2.02),
            (-0.989, 2.02),
        ],
        q.slate,
        40,
    )
    q.ring(0.0, 0.0, -1.816, 1.498, 1.498, 0.152, 0.169, q.bronze, 40)
    q.drum(0.0, 0.0, -1.86, 1.328, 1.328, 0.169, q.tire, 40)
    q.ring(0.0, 0.0, -1.944, 1.122, 1.122, 0.049, 0.027, q.honey, 40)
    q.drum(0.0, 0.0, -1.97, 0.84, 0.84, 0.106, q.graphite, 24)
    q.ring(0.0, 0.0, -2.016, 0.642, 0.642, 0.124, 0.104, q.slate, 24)
    q.ring(0.0, 0.0, -2.033, 0.462, 0.462, 0.029, 0.048, q.bronze, 24)
    q.drum(0.0, 0.0, -2.055, 0.338, 0.338, 0.166, q.tire, 24)
    for i in range(16):
        a = q.moved(yaw=22.5 * i)
        a.box(1.47, 0.0, -0.632, 1.31, 0.044, 0.179, q.slate)
        a.beam((1.56, 0.0, -1.699), (2.107, 0.0, -1.002), 0.095, q.graphite, 0.192)
        a.box(1.04, 0.0, -1.976, 0.49, 0.081, 0.108, q.slate)
    q.lathe([(-0.69, 0.571), (-0.53, 0.689), (0.37, 0.697), (0.48, 0.627), (0.64, 0.578)], q.graphite, 40)
    q.ring(0.0, 0.0, 0.641, 0.639, 0.639, 0.08, 0.088, q.bronze, 40)
    for i in range(17):
        a = q.moved(z=0.58, yaw=360.0 * i / 17.0)
        blade(a.pitched(-90.0).moved(z=0.565), q.steel if i % 4 else q.armour)
    q.lathe(
        [
            (0.519, 0.558),
            (0.622, 0.681),
            (0.785, 0.676),
            (0.919, 0.571),
            (1.14, 0.471),
            (1.34, 0.297),
            (1.406, 0.166),
        ],
        q.slate,
        40,
    )
    q.ring(0.0, 0.0, 0.809, 0.658, 0.658, 0.041, 0.062, q.steel, 40)
    q.ring(0.0, 0.0, 1.147, 0.483, 0.483, 0.026, 0.039, q.arc, 32)
    q.drum(0.0, 0.0, 1.412, 0.19, 0.19, 0.083, q.bronze, 24)
    q.drum(0.0, 0.0, 1.459, 0.127, 0.127, 0.035, q.tire, 16)
    for i in range(12):
        a = q.moved(yaw=i * 30.0)
        a.drum(0.631, 0.0, 0.866, 0.038, 0.038, 0.094, q.tire, 6)
    q.drum(0.0, 0.0, 0.171, 2.35, 2.35, 2.504, -1, 22, True)
    q.drum(0.0, 0.0, -1.541, 1.681, 1.681, 0.947, -1, 16, True)


def shell(q):
    """Split nacelle shell, open plumbing ports, circumferential locks."""
    q.ring(0.0, 0.0, 1.342, 2.432, 2.432, 0.33, 0.148, q.slate, 64)
    q.ring(0.0, 0.0, 1.417, 2.184, 2.184, 0.095, 0.086, q.steel, 64)
    q.ring(0.0, 0.0, 1.391, 2.093, 2.093, 0.039, 0.103, q.tire, 64)
    q.ring(0.0, 0.0, -0.693, 2.388, 2.388, 0.128, 0.147, q.slate, 48)
    q.ring(0.0, 0.0, -0.114, 2.363, 2.363, 0.084, 0.058, q.bronze, 48)
    for i in range(16):
        p = q.moved(yaw=i * 22.5)
        # A staggered set of removed covers exposes the dark liner beneath.
        if i not in (0, 2, 3, 7, 8, 14):
            arc(p, 2.39, -0.573, 0.116, 1.782, -10.92, 10.92, q.hull if i % 3 else q.slate, 5)
            p.box(2.391, 0.0, 0.614, 0.042, 0.408, 0.099, q.graphite)
            p.box(2.413, 0.0, 0.614, 0.018, 0.294, 0.052, q.orange)
        else:
            for j in (-1, 0, 1):
                channel = p.moved(yaw=j * 4.3)
                channel.beam(
                    (2.354, 0.0, -0.682), (2.354, 0.0, 1.287), 0.083, q.bronze if j == 0 else q.steel, n=7
                )
            p.box(2.387, 0.0, 0.168, 0.112, 0.522, 0.103, q.graphite, cut=0.034)
        arc(p, 2.403, 1.408, 0.186, 0.081, -10.29, 10.29, q.orange if i % 5 == 2 else q.hull, 5)
        p.drum(2.311, 0.0, 1.491, 0.059, 0.059, 0.047, q.graphite, 6)
        arc(p, 2.15, 1.45, 0.029, 0.022, -8.81, 8.81, q.arc if i % 4 != 3 else q.steel, 4)
    for sign in (-1.0, 1.0):
        p = q.moved(side=sign)
        p.box(2.401, 0.0, -0.041, 0.235, 0.949, 0.746, q.graphite, cut=0.077)
        for i in range(5):
            p.box(2.529, (i - 2) * 0.142, -0.041, 0.091, 0.082, 0.673, q.slate)
        p.solid(2.409, 0.0, -0.041, 0.293, 0.959, 0.76, cut=0.06)


def standard(m):
    """Two swept legs and a welded head, drawn in the right-hand end frame."""
    skid(m, 1.387, 5.236)
    m.box(0.0, 0.0, 0.388, 1.072, 4.941, 0.226, m.orange, cut=0.081)
    m.solid(0.0, 0.0, 0.387, 1.053, 4.926, 0.224, cut=0.065)
    # Four chamfered flanges rise to the runway, with a thin inset web.
    for side in (-1.0, 1.0):
        foot = (0.0, 2.017 * side, 0.402)
        top = (-0.355, 0.381 * side, 6.889)
        m.beam(foot, top, 0.47, m.graphite, 0.486, solid=True)
        m.beam((0.0, 2.195 * side, 0.429), (-0.355, 0.551 * side, 6.879), 0.624, m.orange, 0.221)
        m.beam((0.0, 1.811 * side, 0.421), (-0.355, 0.193 * side, 6.883), 0.623, m.orange, 0.194)
        m.box(0.0, 1.999 * side, 0.659, 0.831, 0.891, 0.527, m.slate, cut=0.138)
        m.solid(0.0, 2.012 * side, 0.66, 0.808, 0.875, 0.526, cut=0.122)
        m.box(0.0, 2.421 * side, 0.66, 0.599, 0.128, 0.153, m.tire, cut=0.047)
        m.box(0.0, 2.482 * side, 0.671, 0.419, 0.023, 0.061, m.honey)
        m.beam((0.23, 1.971 * side, 0.84), (0.193, 0.842 * side, 4.963), 0.087, m.steel, n=7)
        m.beam((0.233, 1.969 * side, 0.847), (0.197, 1.419 * side, 2.951), 0.168, m.tire, n=8)
        m.beam((-0.023, 1.736 * side, 1.497), (-0.117, 0.728 * side, 1.156), 0.124, m.graphite)
        m.box(0.05, 0.849 * side, 4.938, 0.533, 0.271, 0.277, m.slate, cut=0.04)
        m.section(0.311, 0.843 * side, 4.947).drum(0.0, 0.0, 0.01, 0.093, 0.093, 0.076, m.steel, 8)
        for z in (1.17, 3.72, 5.69):
            x = -0.355 * (z - 0.402) / 6.487
            y = (2.017 - 1.636 * (z - 0.402) / 6.487) * side
            q = m.moved(x, y, z).pitched(14.0 if side > 0 else -14.0)
            q.box(0.0, 0.0, 0.0, 0.752, 0.584, 0.173, m.slate, cut=0.068)
            q.box(0.0, 0.264 * side, 0.0, 0.537, 0.091, 0.109, m.hull)
    m.box(0.507, 0.0, 0.385, 0.143, 2.918, 0.139, m.tire, cut=0.055)
    m.box(0.571, 0.0, 0.384, 0.039, 2.836, 0.054, m.steel)
    for i in range(6):
        m.box(0.575, (i - 2.5) * 0.483, 0.396, 0.046, 0.117, 0.152, m.graphite, cut=0.014)
    m.box(-0.338, 0.0, 6.742, 0.872, 1.737, 0.54, m.graphite, cut=0.089)
    m.solid(-0.338, 0.0, 6.742, 0.841, 1.714, 0.518, cut=0.077)
    m.beam((-0.281, -0.568, 6.24), (-0.281, 0.568, 6.24), 0.29, m.slate)
    m.box(-0.337, 0.0, 5.688, 0.446, 0.963, 0.317, m.slate, cut=0.063)
    # Cross-bracing across the wide lower opening stays out of the player lane.
    m.beam((-0.1, -1.774, 1.132), (-0.1, 1.774, 1.132), 0.135, m.graphite, solid=True)
    m.beam((-0.1, -1.549, 1.138), (-0.229, 1.065, 3.992), 0.121, m.slate, solid=True)
    m.beam((-0.1, 1.549, 1.138), (-0.229, -1.065, 3.992), 0.121, m.slate, solid=True)


def bridge(m):
    """Box girder carrying a two-fall drum and short chain bridle."""
    m.box(0.0, 0.0, 7.43, 8.745, 1.374, 0.139, m.graphite, cut=0.098)
    for y in (-0.484, 0.484):
        m.box(0.0, y, 7.521, 8.507, 0.102, 0.111, m.steel)
    m.box(0.0, 0.0, 7.089, 8.54, 1.157, 0.658, m.orange, cut=0.105)
    m.solid(0.0, 0.0, 7.081, 8.53, 1.137, 0.649, cut=0.074)
    for side in (-1.0, 1.0):
        p = m.moved(yaw=180 if side == 1 else 0)
        p.box(0.0, -0.594, 6.779, 8.56, 0.235, 0.153, m.steel)
        p.box(0.0, -0.619, 7.233, 7.897, 0.104, 0.106, m.graphite)
        p.box(0.0, -0.679, 7.228, 7.611, 0.031, 0.027, m.honey)
        for j in range(10):
            x = (j - 4.5) * 0.759
            p.box(x, -0.581, 7.023, 0.64, 0.034, 0.148, m.tire, cut=0.044)
            p.box(x, -0.603, 7.016, 0.496, 0.029, 0.038, m.slate)
        for x in (-3.822, 3.822):
            p.box(x, -0.652, 7.081, 0.591, 0.189, 0.634, m.slate, cut=0.071)
            p.elevation(x, -0.749, 7.085).studs(0.387, 0.443, 0.099)
    for x in (-1.73, 1.73):
        m.box(x, 0.0, 6.635, 1.37, 0.86, 0.294, m.slate, cut=0.074)
        m.box(x, -0.183, 6.473, 1.094, 0.245, 0.113, m.graphite, cut=0.04)
        m.box(x, -0.183, 6.418, 0.932, 0.182, 0.05, m.white)
    trolley = m.moved(-0.186)
    trolley.box(0.0, 0.0, 7.084, 1.541, 1.715, 1.056, m.graphite, cut=0.142)
    trolley.box(0.0, 0.0, 7.608, 1.407, 1.67, 0.273, m.orange, cut=0.119)
    trolley.solid(0.0, 0.0, 7.108, 1.526, 1.687, 1.246, cut=0.113)
    for p in (trolley, trolley.moved(yaw=180)):
        p.box(0.0, -0.833, 7.11, 1.269, 0.24, 0.732, m.hull, cut=0.111)
        nose = p.elevation(0.0, -0.942, 7.087)
        nose.drum(0.0, 0.0, 0.058, 0.294, 0.294, 0.227, m.tire, 20)
        nose.ring(0.0, 0.0, 0.187, 0.237, 0.237, 0.042, 0.051, m.bronze, 18)
        nose.drum(0.0, 0.0, 0.201, 0.137, 0.137, 0.069, m.steel, 14)
        for side in (-1.0, 1.0):
            nose.box(0.476 * side, 0.0, 0.039, 0.074, 0.45, 0.113, m.slate)
            p.beam((0.36 * side, -0.413, 6.71), (1.081 * side, -0.047, 5.401), 0.068, m.steel, n=6)
    trolley.box(0.0, 0.0, 7.725, 0.92, 1.277, 0.092, m.slate, cut=0.084)
    for i in range(7):
        trolley.box(0.0, (i - 3) * 0.139, 7.766, 0.78, 0.069, 0.032, m.graphite)
    for side in (-1.0, 1.0):
        trolley.box(1.082 * side, 0.0, 5.387, 0.35, 0.478, 0.432, m.orange, cut=0.058)
        trolley.elevation(1.082 * side, -0.249, 5.454).drum(0.0, 0.0, 0.0, 0.087, 0.087, 0.063, m.steel, 8)
    # Secondary festoon cable is carried from the end rail to the moving carriage.
    m.cable(
        cubic((-3.74, -0.48, 6.733), (-3.442, -0.64, 5.141), (-2.64, -0.75, 5.159), (-2.375, -0.615, 6.755)),
        0.073,
        m.tire,
        8,
    )


def cradle(m):
    skid(m, 3.945, 3.603)
    m.box(0.0, 0.0, 0.436, 3.609, 3.299, 0.307, m.slate, cut=0.104)
    m.solid(0.0, 0.0, 0.437, 3.609, 3.299, 0.311, cut=0.103)
    for side in (-1.0, 1.0):
        m.box(1.424 * side, 0.0, 0.778, 0.638, 2.41, 0.438, m.graphite, cut=0.081)
        for y in (-0.852, 0.852):
            node = m.moved(1.422 * side, y, 0.982).moved(yaw=90.0).pitched(37.0 * side)
            node.box(0.0, 0.0, 0.093, 0.638, 0.593, 0.312, m.orange, cut=0.066)
            node.box(0.0, 0.0, 0.212, 0.603, 0.55, 0.19, m.tire, cut=0.067)
        m.solid(1.422 * side, 0.0, 0.951, 0.70, 2.328, 0.789, cut=0.11)
    for x in (-0.54, 0.54):
        m.box(x, 0.0, 0.7, 0.35, 1.743, 0.321, m.tire, cut=0.06)
        m.box(x, 0.0, 0.836, 0.423, 1.87, 0.173, m.bronze, cut=0.045)
    m.box(0.0, -1.643, 0.49, 2.931, 0.077, 0.095, m.graphite)
    m.box(0.0, -1.683, 0.491, 2.439, 0.023, 0.032, m.arc)


def build(m):
    for side in (-1.0, 1.0):
        standard(m.moved(4.065 * side, side=side))
    bridge(m)
    q = m.moved(-0.186)
    cradle(q)
    engine = q.elevation(0.0, 0.0, 3.229)
    core(engine)
    shell(engine)
    # Operator's pendant is bolted to the leg, outboard of the lifting sling.
    m.box(3.902, -1.891, 1.783, 0.698, 0.471, 0.992, m.orange, cut=0.079)
    m.solid(3.902, -1.975, 1.783, 0.683, 0.583, 0.969, cut=0.07)
    switchbox(m.elevation(3.902, -2.119, 1.808), m.honey)
    m.cable(
        cubic((3.813, -1.888, 2.148), (3.632, -1.943, 3.041), (3.719, -1.69, 3.181), (3.879, -1.437, 3.093)),
        0.081,
        m.tire,
    )
