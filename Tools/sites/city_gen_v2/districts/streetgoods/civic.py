"""Bronze and porcelain furniture for the exchange and its surrounding walks."""

from math import cos, sin, pi, tau

from ...waterfront_mesh import oval
from .hardware import stud


def bollard(m):
    """Four swept vanes protect an upright optical core."""
    q = m.moved(y=0.19)
    q.lathe(
        [(-0.024, 0.157), (0.041, 0.173), (0.076, 0.165), (0.092, 0.133), (0.156, 0.118), (0.196, 0.119)],
        q.graphite,
        20,
    )
    q.lathe(
        [
            (0.112, 0.127),
            (0.159, 0.133),
            (0.23, 0.104),
            (0.385, 0.089),
            (0.531, 0.089),
            (0.632, 0.109),
            (0.661, 0.111),
        ],
        q.bronze,
        20,
    )
    q.ring(0, 0, 0.119, 0.138, 0.138, 0.028, 0.024, q.brass, 20)
    for i in range(4):
        f = q.moved(yaw=45 + 90 * i)
        stud(f.moved(0.144, 0, 0.083), 0.015, q.brass)
    q.lathe(
        [(0.614, 0.106), (0.642, 0.116), (0.693, 0.113), (0.722, 0.083), (0.816, 0.059), (0.982, 0.061)],
        q.graphite,
        20,
    )
    q.lathe([(0.737, 0.07), (0.788, 0.076), (0.921, 0.076), (0.964, 0.068)], q.warm, 18)
    # Offset the narrow ends of each blade to create a second openwork
    # silhouette. Never sweep through the central diffuser.
    for i in range(4):
        stack = []
        for j in range(10):
            t = j / 9
            a = tau * (i * 0.25 + t * 0.162)
            r = 0.095 + 0.041 * sin(t * pi)
            w = 0.058 - 0.024 * sin(t * pi)
            stack.append(
                [
                    ((r + x) * cos(a) - y * sin(a), (r + x) * sin(a) + y * cos(a), 0.669 + t * 0.363)
                    for x, y in [(-0.015, -w), (0.009, -0.75 * w), (0.02, 0), (0.009, 0.75 * w), (-0.015, w)]
                ]
            )
        q.loft(stack, q.brass)
    q.lathe([(0.941, 0.068), (0.974, 0.114), (1.014, 0.128), (1.047, 0.115), (1.065, 0.073)], q.graphite, 20)
    q.lathe([(1.037, 0.123), (1.062, 0.109), (1.08, 0.083), (1.091, 0.034)], q.bronze, 20)
    q.drum(0, 0, 1.092, 0.031, 0.031, 0.008, q.warm, 14)
    q.drum(0, 0, 0.065, 0.162, 0.162, 0.176, -1, 10, True)
    q.drum(0, 0, 0.593, 0.116, 0.116, 0.962, -1, 10, True)


def _iris(q):
    """Concentric intake with a recessed nine-leaf mechanical shutter."""
    q.lathe(
        [
            (-0.119, 0.162),
            (-0.071, 0.219),
            (0.004, 0.264),
            (0.039, 0.255),
            (0.079, 0.213),
            (0.091, 0.195),
            (0.088, 0.18),
            (0.012, 0.155),
        ],
        q.graphite,
        28,
    )
    q.lathe(
        [(0.026, 0.257), (0.049, 0.253), (0.081, 0.226), (0.097, 0.193), (0.094, 0.186), (0.066, 0.189)],
        q.brass,
        28,
        caps=False,
    )
    q.ring(0, 0, 0.089, 0.195, 0.195, 0.017, 0.015, q.jade, 28)
    q.drum(0, 0, 0.012, 0.16, 0.16, 0.019, q.tire, 22)
    for i in range(9):
        # The overlap rises slightly on the trailing side of each blade.
        f = q.moved(yaw=40 * i)
        contour = [
            (0.052, 0.059, 0.035),
            (0.178, -0.016, 0.043),
            (0.129, 0.112, 0.056),
            (0.002, 0.079, 0.049),
        ]
        f.loft([[(x, y, z - h) for x, y, z in contour] for h in (0.012, 0)], q.bronze)
    for i in range(3):
        f = q.moved(yaw=30 + 120 * i)
        stud(f.moved(0.23, 0, 0.071), 0.012, q.graphite)


def recycler(m):
    """Refund column with a small tray below its capsule intake."""
    foot = m.moved(y=0.328)
    foot.lathe(
        [(-0.021, 0.266), (0.047, 0.296), (0.086, 0.278), (0.149, 0.202), (0.194, 0.179)], m.graphite, 24
    )
    foot.ring(0, 0, 0.099, 0.27, 0.27, 0.041, 0.025, m.brass, 24)
    body = [
        (0.148, 0.325, 0.234, 0.203),
        (0.203, 0.319, 0.251, 0.214),
        (0.394, 0.312, 0.259, 0.224),
        (0.614, 0.326, 0.281, 0.23),
        (0.798, 0.338, 0.306, 0.242),
        (0.91, 0.342, 0.313, 0.242),
    ]
    head = [
        (0.876, 0.341, 0.297, 0.218),
        (0.957, 0.347, 0.334, 0.218),
        (1.137, 0.38, 0.341, 0.229),
        (1.27, 0.412, 0.319, 0.21),
        (1.38, 0.439, 0.255, 0.169),
        (1.459, 0.428, 0.171, 0.119),
        (1.489, 0.412, 0.09, 0.072),
    ]
    for shell, slot in [(body, m.hull), (head, m.graphite)]:
        m.loft([oval(0, y, z, w, d, 24, power=0.86) for z, y, w, d in shell], slot)
    m.loft(
        [
            oval(0, 0.342, z, w, d, 24, power=0.86)
            for z, w, d in [
                (0.853, 0.308, 0.239),
                (0.886, 0.324, 0.249),
                (0.912, 0.318, 0.244),
                (0.924, 0.31, 0.234),
            ]
        ],
        m.brass,
    )
    for s in (-1, 1):
        # Ribs tie the lower crown back to the foot.
        m.cable(
            [
                (0.21 * s, 0.255, 0.155),
                (0.247 * s, 0.242, 0.222),
                (0.256 * s, 0.226, 0.403),
                (0.281 * s, 0.259, 0.618),
                (0.306 * s, 0.266, 0.887),
            ],
            0.034,
            m.bronze,
            7,
        )
    _iris(m.elevation(0, 0.176, 1.174).pitched(-17))
    tray = m.elevation(0, 0.108, 0.675)
    tray.plate(0.329, 0.206, 0.031, m.graphite, 0.092, n=4)
    tray.banding(0.331, 0.211, 0.017, 0.042, m.brass, 0.095, 4)
    tray.box(0, 0.021, 0.037, 0.173, 0.031, 0.017, m.tire, cut=0.013, segments=2)
    tray.box(0, 0.021, 0.046, 0.132, 0.009, 0.006, m.jade)
    shelf = m.moved(0, 0.098, 0.593)
    shelf.taper(0, 0, 0, 0.311, 0.157, 0.056, [(-0.056, 0.038), (-0.027, 0), (0, 0)], m.bronze, n=3)
    shelf.rim(0, 0, -0.007, 0.31, 0.151, 0.015, 0.059, 0.026, m.brass, 3)
    rear = m.moved(0, 0.549, 0.529, 180).elevation().pitched(6.5)
    rear.plate(0.248, 0.43, 0.023, m.bronze, 0.105, n=4)
    rear.moved(z=0.019).plate(0.206, 0.387, 0.013, m.hull, 0.086, n=4)
    rear.drum(0, 0.114, 0.035, 0.034, 0.034, 0.021, m.graphite, 12)
    rear.box(0, 0.114, 0.046, 0.022, 0.006, 0.006, m.brass)
    for i in range(3):
        rear.box(0, -0.113 + 0.028 * i, 0.034, 0.113, 0.012, 0.011, m.graphite, cut=0.005)
    # Simplified pear profile, plus a separate short canted bezel.
    m.loft(
        [
            oval(0, y, z, w, d, 10)
            for z, y, w, d in [
                (-0.023, 0.328, 0.283, 0.273),
                (0.22, 0.322, 0.245, 0.212),
                (0.904, 0.34, 0.325, 0.248),
                (1.239, 0.388, 0.311, 0.216),
                (1.472, 0.406, 0.14, 0.124),
            ]
        ],
        -1,
        True,
    )
    m.elevation(0, 0.176, 1.174).pitched(-17).drum(0, 0, -0.006, 0.239, 0.239, 0.171, -1, 10, True)
