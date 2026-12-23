"""Pedestrian services. Side manifolds remain reachable from the footway."""

from __future__ import annotations


from ....nightlane.metal import cubic
from .hardware import shoe, service_patch, pin


def instrument(p, f, r):
    """Small recessed dial with tick rivets and a physical indicator."""
    p.drum(0, 0, 0.004, r, r, 0.025, p.black, 20)
    p.ring(0, 0, 0.019, r * 0.992, r * 0.992, r * 0.095, 0.022, f.trim, 20)
    p.ring(0, 0, 0.017, r * 0.84, r * 0.84, r * 0.055, 0.014, f.light, 20)
    for k in range(7):
        q = p.moved(yaw=-105.0 + k * 35.0)
        q.box(0, r * 0.642, 0.018, 0.008, r * 0.178, 0.007, f.trim)
    p.beam((0, 0, 0.021), (0.527 * r, 0.263 * r, 0.021), 0.013, p.hull, 0.009)
    p.drum(0, 0, 0.025, r * 0.166, r * 0.166, 0.018, f.trim, 10)


def pearl(m, f):
    # Two arched return slots; one tall, one low for wheeled passengers.
    for i, (x, h) in enumerate(((-0.257, 1.278), (0.269, 0.889))):
        p = m.moved(x)
        shoe(p, f, 0.0, wide=True)
        p.lathe(
            [
                (0.057, 0.117),
                (0.108, 0.173),
                (0.213, 0.206),
                (0.337, 0.211),
                (h - 0.295, 0.202),
                (h - 0.187, 0.212),
                (h - 0.093, 0.178),
            ],
            f.shell,
            24,
        )
        p.lathe([(h - 0.112, 0.189), (h - 0.067, 0.187), (h - 0.024, 0.151), (h, 0.068)], f.center, 24)
        p.ring(0, 0, h - 0.077, 0.194, 0.194, 0.021, 0.022, f.trim, 24)
        p.ring(0, 0, 0.201, 0.216, 0.216, 0.019, 0.026, f.trim, 24)
        p.ring(0, 0, 0.229, 0.218, 0.218, 0.019, 0.014, f.light, 24)
        slot = p.elevation(0, -0.189, h - 0.274)
        slot.plate(0.31, 0.165, 0.04, f.center, 0.072, n=4)
        slot.moved(z=0.04).plate(0.27, 0.111, 0.012, m.black, 0.052, n=4)
        slot.moved(z=0.05).banding(0.25, 0.094, 0.009, 0.007, m.jade if i else f.light, 0.046)
        for t in (-1.0, 1.0):
            side = p.moved(yaw=t * 86.0).elevation(0, -0.202, h * 0.566)
            side.plate(0.074, h - 0.472, 0.017, f.trim, 0.032)
            side.moved(z=0.017).plate(0.041, h - 0.551, 0.008, f.center, 0.019)
        p.drum(0, 0, 0.5 * h, 0.21, 0.21, h, -1, 12, True)
        # Narrow rear return flutes and a keyhole under the lip.
        for j in range(7):
            q = p.moved(yaw=118.0 + 19.0 * j)
            q.box(0, -0.206, h * 0.536, 0.022, 0.017, h - 0.515, f.trim, cut=0.005)
        pin(p.elevation(0, -0.202, 0.361), f, 0.039)
        for side in (-1, 1):
            # Two contrasting cheek guards protect each set of controls.
            for j in range(3):
                q = p.moved(yaw=side * (36.0 + 10.0 * j))
                a = 0.347 + 0.053 * j
                b = h - 0.373 + 0.031 * j
                q.box(0, -0.205, (a + b) * 0.5, 0.017, 0.023, b - a, f.trim, cut=0.005)
        if not i:
            for k in range(4):
                p.box(0, -0.21, 0.501 + 0.042 * k, 0.144 - 0.017 * k, 0.017, 0.017, f.center, cut=0.006)
    m.beam((-0.144, 0, 0.373), (0.139, 0, 0.373), 0.119, f.trim, n=10)
    m.solid(0, 0, 0.373, 0.302, 0.108, 0.108)


def wharf(m, f):
    # Two-stage compressed gas lock with a repaired intake hose, fin bank,
    # inspection gauge and slotted coupler at the public end of a supply line.
    for x in (-0.393, 0.389):
        shoe(m, f, x, wide=True)
    m.taper(
        0, 0, 0, 1.248, 0.439, 0.076, [(0.057, 0.036), (0.102, 0.0), (0.167, 0.008), (0.194, 0.024)], f.center
    )
    m.solid(0, 0, 0.129, 1.228, 0.406, 0.159, cut=0.035)
    for i in range(2):
        x = -0.445 + i * 0.344
        p = m.moved(x, 0.029)
        h = 0.992 - i * 0.122
        p.lathe(
            [(0.179, 0.109), (0.225, 0.156), (h - 0.109, 0.156), (h - 0.021, 0.094), (h, 0.061)],
            m.oxide if i else f.shell,
            18,
        )
        for z in (0.316, h - 0.193):
            p.ring(0, 0, z, 0.168, 0.168, 0.02, 0.045, m.graphite, 18)
            pin(p.elevation(0, -0.163, z), f, 0.042)
        p.beam((0, 0, h - 0.033), (0, 0, h + 0.118), 0.088, f.trim, n=10)
        p.ring(0, 0, h + 0.066, 0.117, 0.117, 0.021, 0.022, m.red, 12)
        for a in range(0, 180, 60):
            p.moved(yaw=a).box(0, 0, h + 0.066, 0.212, 0.012, 0.013, m.red)
        p.drum(0, 0, 0.5 * (h + 0.155), 0.156, 0.156, h, -1, 10, True)
    m.box(0.343, 0.044, 0.531, 0.487, 0.293, 0.743, f.center, cut=0.048)
    m.solid(0.343, 0.03, 0.557, 0.503, 0.384, 0.817, cut=0.055)
    for k in range(8):
        m.box(
            0.349,
            0.024,
            0.28 + 0.052 * k,
            0.52,
            0.346,
            0.031,
            f.trim if k % 3 else m.tire,
            cut=0.069,
            segments=2,
        )
    m.box(0.343, 0.019, 0.803, 0.522, 0.367, 0.254, f.shell, cut=0.056)
    instrument(m.elevation(0.313, -0.164, 0.803), f, 0.103)
    m.elevation(0.126, -0.162, 0.799).drum(0, 0, 0.011, 0.032, 0.032, 0.027, f.light, 10)
    service_patch(m.elevation(-0.321, -0.206, 0.129), f, 0.347)
    for i in range(2):
        x = -0.445 + i * 0.344
        path = cubic(
            (x, -0.109, 0.514),
            (x + 0.183, -0.333, 0.351),
            (0.221, -0.233, 0.245 + i * 0.12),
            (0.505, -0.118, 0.438 + i * 0.116),
            12,
        )
        m.cable(path, 0.032, m.black if not i else m.red, 8)
        for a, b in ((path[0], path[1]), (path[-1], path[-2])):
            m.beam(a, b, 0.053, m.steel, n=10)
    m.cable(
        cubic(
            (-0.447, 0.066, 0.886), (-0.492, 0.071, 1.449), (0.467, 0.071, 1.142), (0.468, 0.071, 0.91), 12
        ),
        0.043,
        m.steel,
        8,
    )


def dusk(m, f):
    # A bank of sleeved induction cells with exposed rear heat pipes.
    for x in (-0.396, 0.396):
        shoe(m, f, x)
    m.box(0, 0, 0.138, 1.108, 0.366, 0.163, m.graphite, cut=0.069, segments=3)
    m.solid(0, 0, 0.131, 1.108, 0.366, 0.168, cut=0.055)
    for i in range(3):
        p = m.moved((i - 1) * 0.358)
        h = 0.872 + 0.425 * (i != 1) + 0.136 * (i == 2)
        p.lathe(
            [
                (0.184, 0.137),
                (0.225, 0.162),
                (0.366, 0.161),
                (0.402, 0.134),
                (h - 0.102, 0.138),
                (h - 0.046, 0.159),
                (h, 0.123),
            ],
            f.shell,
            16,
        )
        p.lathe([(h - 0.179, 0.145), (h - 0.132, 0.164), (h - 0.072, 0.139)], f.center, 16)
        p.ring(0, 0, h - 0.116, 0.163, 0.163, 0.021, 0.029, f.trim, 16)
        p.drum(0, 0, h, 0.104, 0.104, 0.019, m.arc if i == 1 else f.light, 16)
        for j in range(8):
            q = p.moved(yaw=j * 45.0)
            q.box(0, -0.138, 0.5 * (h + 0.233), 0.064, 0.038, h - 0.522, f.center, cut=0.014)
            q.box(
                0, -0.158, 0.5 * (h + 0.245), 0.019, 0.016, h - 0.632, m.arc if i == 1 else f.light, cut=0.006
            )
        pin(p.elevation(0, -0.156, 0.304), f, 0.063)
        p.drum(0, 0, (h + 0.183) * 0.5, 0.161, 0.161, h - 0.179, -1, 10, True)
        p.cable(
            cubic((0, 0.106, 0.219), (0, 0.289, 0.39), (0, 0.256, h - 0.073), (0, 0.094, h - 0.081), 8),
            0.041,
            f.trim,
            8,
        )


def garden(m, f):
    # Two water taps descending into a deep trough.
    for x in (-0.387, 0.387):
        shoe(m, f, x)
    m.taper(
        0,
        0,
        0,
        1.198,
        0.464,
        0.172,
        [(0.063, 0.092), (0.16, 0.072), (0.273, 0.056), (0.513, 0.0)],
        f.shell,
        n=4,
    )
    m.rim(0, 0, 0.482, 1.219, 0.478, 0.064, 0.162, 0.072, f.trim, 4)
    m.box(0, 0, 0.512, 1.101, 0.366, 0.023, m.black, cut=0.124, segments=4)
    m.rim(0, 0, 0.514, 1.074, 0.334, 0.021, 0.121, 0.025, f.light, 4)
    m.rim(0, 0, 0.297, 1.133, 0.387, 0.029, 0.144, 0.031, f.center, 4)
    m.solid(0, 0, 0.314, 1.138, 0.415, 0.493, cut=0.133)
    for i in (-1.0, 1.0):
        x = 0.335 * i
        p = m.moved(x, 0.151)
        h = 0.993 + 0.143 * i
        p.lathe([(0.531, 0.064), (0.589, 0.086), (0.647, 0.059), (h - 0.11, 0.046)], f.trim, 16)
        p.cable(
            cubic((0, 0, h - 0.133), (0, 0, h + 0.027), (0, -0.213, h + 0.065), (0, -0.226, h - 0.079), 10),
            0.073,
            f.trim,
            10,
        )
        p.drum(0, -0.224, h - 0.076, 0.055, 0.055, 0.079, f.center, 12)
        p.ring(0, -0.224, h - 0.104, 0.058, 0.058, 0.023, 0.014, f.light, 12)
        p.solid(0, -0.09, 0.5 * (h + 0.483), 0.137, 0.302, h - 0.374, cut=0.045)
        p.moved(0, 0, 0.627).beam((0, 0, 0), (0.117 * i, 0, 0), 0.037, m.steel, n=8)
        p.drum(0.111 * i, 0, 0.636, 0.038, 0.038, 0.055, m.hull, 12)
    for k in range(11):
        x = (k - 5) * 0.076
        m.beam((x * 0.92, -0.15, 0.159), (x, -0.231, 0.484), 0.045, f.insert, 0.018)
    for side in (-1.0, 1.0):
        pin(m.elevation(0.477 * side, -0.188, 0.331), f, 0.042)


def utility(m, f):
    {"pearl": pearl, "garden": garden, "wharf": wharf, "dusk": dusk}[f.kind](m, f)
