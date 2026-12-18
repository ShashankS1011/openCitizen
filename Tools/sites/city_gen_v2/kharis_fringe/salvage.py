"""West yard. A section of retired lifting hull converted to covered work space."""

from __future__ import annotations

import numpy as np

from ..kharis_street.sections import SIDES, arc, boss, rim
from ..kharis_windworks.clay import point, path
from .forms import ashlar, connector


CENTRE = 3.104


def cradle(p, c, front):
    # Splayed stone axle bed cast in situ on either side of the casing.
    ashlar(
        p,
        [
            (-1.83, 2.076, 1.11, 0.366),
            (0.139, 1.927, 1.018, 0.312),
            (0.228, 1.864, 0.983, 0.322),
            (0.618, 1.592, 0.859, 0.261),
            (1.47, 1.072, 0.742, 0.201),
            (1.61, 1.046, 0.768, 0.191),
            (1.691, 1.071, 0.79, 0.201),
            (1.942, 1.049, 0.761, 0.216),
        ],
        ["adobe", "sand", "sand", "adobe", "sand", "iron", "bronze"],
        hand=0.044,
        hard=True,
    )
    ashlar(
        c,
        [(-1.797, 2.01, 1.072, 0.368), (0.247, 1.808, 0.977, 0.314), (1.84, 1.014, 0.766, 0.191)],
        "iron",
        hard=True,
    )
    frame = p.place(yaw=0.0 if front > 0.0 else 180.0)
    # Wedges below the seam lock the original docking pintle in place.
    for s in SIDES:
        frame.brace((0.97 * s, 0.674, 1.738), (1.686 * s, 0.934, 0.264), 0.215, 0.211, "bronze", bevel=0.032)
        frame.disc((0.69 * s, 0.516, 1.976), 0.128, 0.169, "brass", n=6, b=0.017)
    face = frame.front(0.0, 0.812, 0.993)
    face.tile((0.0, 0.0, 0.0), (1.392, 0.781, 0.181), "iron", 0.076, 0.05, 2, rim="bronze")
    boss(face, (-0.321, 0.0, 0.092), 0.231, "brass", 6)
    for i in range(5):
        face.tile((0.033 + i * 0.131, 0.0, 0.1), (0.062, 0.46, 0.107), "sand", 0.024, 0.011, 1)


def turbine(p, c):
    # Local X,Y are the circular plane. Z runs through the cut.
    rim(p, 7.343, 0.499, 0.0, 5.73, "iron", n=54, start=-28.0, end=208.0)
    rim(c, 9.277, 2.334, 0.0, 6.353, "iron", n=22, start=-28.0, end=208.0)
    for side in SIDES:
        v = p.place((0.0, 0.0, 3.223 * side), pitch=0.0 if side > 0.0 else 180.0)
        rim(c, 6.99, 0.56, 3.17 * side, 0.761, "iron", n=22, start=-26.0, end=206.0)
        rim(v, 8.541, 0.515, 0.0, 0.453, "bronze", n=49, start=-26.0, end=206.0)
        rim(v, 7.106, 0.699, 0.0, 0.592, "bronze", n=49, start=-26.0, end=206.0)
        rim(v, 7.361, 0.317, -0.33, 0.498, "iron", n=38, start=-26.0, end=206.0)
        rim(v, 6.886, 0.314, 0.27, 0.143, "sand", n=48, start=-26.0, end=206.0)
        # A partially stripped bank of swept cooling vanes. Run an
        # individual stiffening rod along the back of every fifth one.
        for j, a in enumerate(np.linspace(-24.0, 203.0, 51)):
            if (j in (6, 7, 22, 33, 34, 35, 41) and side > 0.0) or (j in (13, 14, 15, 19, 33) and side < 0.0):
                continue
            rail = v.place(yaw=a)
            rail.brace(
                (6.971, -0.142, -0.02),
                (8.153, 0.311, 0.018),
                0.172,
                0.312,
                "brass" if j % 7 == 0 else "slate",
                bevel=0.029,
            )
            if j % 5 == 0:
                rail.rod((6.873, -0.282, 0.13), (8.187, 0.188, 0.182), 0.067, "bronze", n=7)
        # Welded bolt tabs around the transition ring.
        for i in range(15):
            q = v.place(yaw=-17.7 + 15.33 * i)
            q.tile((8.28, 0.0, 0.20), (0.62, 0.613, 0.179), "iron", 0.11, 0.041, 1, rim="bronze")
            q.disc((8.28, 0.0, 0.314), 0.144, 0.121, "brass", n=6, b=0.013)
        v.tube(arc(8.59, 0.066, -22.0, 188.0, 46), 0.078, "brass", n=7)
    # Recessed inner wall of the section. The interrupted rows of raised
    # battens read from inside the arch as well as during a low flyover.
    for i, a in enumerate(np.linspace(-18.0, 198.0, 17)):
        q = p.place(yaw=a)
        q.tile((6.793, 0.0, 0.0), (0.183, 0.287, 6.291), "bronze", 0.042, 0.02, 1)
        for z in (-2.72, 2.72):
            q.tile((6.71, 0.0, z), (0.319, 0.583, 0.641), "iron", 0.038, 0.02, 1, rim="brass")
    for side in SIDES:
        p.tube(arc(6.716, 1.878 * side, -23.0, 203.0, 43), 0.135, "bronze", n=8)
        p.tube(arc(6.706, 1.462 * side, -23.0, 203.0, 43), 0.093, "brass", n=7)


def outer_shell(p, c):
    # Inner pipe bundles are visible in missing or shortened bays.
    for j, z in enumerate(np.linspace(-2.38, 2.38, 6)):
        p.tube(
            arc(7.776, z, -26.0, 206.0, 42), 0.172 if j < 4 else 0.233, "bronze" if j % 3 == 0 else "iron", n=9
        )
    for j in range(15):
        a = -25.5 + j * 15.43
        q = p.place(yaw=a)
        middle = q.place(yaw=7.24)
        # Adjacent planks are cut at real stations around the arc.
        for s in SIDES:
            x = q.place((0.0, 0.0, s * 1.494))
            if j not in ((4, 8, 9) if s > 0 else (5, 11, 12, 13)):
                skin = "blue" if j in (2, 3, 7, 11) else ("slate" if j in (0, 4, 5, 12) else "sand")
                rim(x, 9.344, 0.349, 0.0, 2.929, skin, n=5, start=0.277, end=14.832)
                rim(x, 9.417, 0.127, 1.29 * s, 0.22, "bronze", n=5, start=0.174, end=14.939)
                lip = x.place(yaw=7.61)
                lip.tile((9.329, 0.0, -0.62 * s), (0.179, 1.42, 0.374), "bronze", 0.072, 0.022, 1)
                if (j + int(s)) % 4 == 0:
                    for i in range(4):
                        lip.tile(
                            (9.337, -0.483 + i * 0.32, 0.39 * s), (0.22, 0.159, 0.86), "iron", 0.06, 0.016, 1
                        )
            else:
                # Exposed section through the ceramic insulating wrap.
                rim(x, 8.332, 0.155, 0.0, 1.689, "slate", n=5, start=1.129, end=12.917)
                for h in (2.077, 11.774):
                    x.place(yaw=h).brace(
                        (7.247, 0.0, 0.0), (8.327, 0.0, 0.0), 0.219, 0.855, "bronze", bevel=0.033
                    )
                t = np.radians(np.linspace(0.7, 14.443, 11))
                for offset in (-0.648, 0.136, 0.618):
                    x.tube(
                        point(8.71 * np.cos(t), 8.71 * np.sin(t), offset + 0.318 * np.sin(t * 11.4)),
                        0.083,
                        "brass" if offset > 0.0 else "iron",
                        n=8,
                    )
        # Each radial web picks up both shells. Some are cut short.
        q.tile((8.322, 0.0, 0.0), (2.153, 0.154, 5.917), "bronze", 0.064, 0.031, 1)
        for side in SIDES:
            q.brace((8.09, 0.0, 3.16 * side), (9.254, 0.0, 2.852 * side), 0.197, 0.247, "bronze", bevel=0.031)
        if j % 2:
            middle.tile((9.384, 0.0, 0.0), (0.217, 2.168, 0.428), "iron", 0.056, 0.032, 1, rim="bronze")
    # Service rings wound round surviving sections of the shell.
    for z, low, high in ((-0.332, -21.0, 156.0), (0.233, 47.0, 198.0)):
        p.tube(arc(9.486, z, low, high, 47), 0.113, "bronze", n=8)


def tackle(p, c, near):
    # The disconnected outer bank terminates in a bundle secured to a
    # winch. The loose loop below the clutch nearly brushes the sand.
    s = 1.0 if near else -1.0
    frame = p.place((0.0, 0.0, s * 3.529), pitch=0.0 if near else 180.0)
    for i in range(4):
        x = 0.27 * i
        q = path(
            (8.22 + x * 0.18, 2.92, 0.0),
            (10.0 + x, 1.99, 1.21),
            (9.41 + x, -2.56, 0.812),
            (7.694, -1.19, 0.73),
            n=16,
        )
        frame.tube(q, 0.114 if i % 2 else 0.076, "iron" if i < 3 else "brass", n=8)
    frame.disc((8.274, 2.882, 0.0), 0.631, 0.453, "bronze", n=14, b=0.117)
    boss(frame, (8.274, 2.882, 0.227), 0.452, "blue", 6)
    frame.disc((7.81, -1.283, 0.0), 0.824, 1.23, "bronze", n=18, b=0.087)
    boss(frame, (7.81, -1.283, 0.661), 0.682, "slate", 9, n=16)
    q = c.place((0.0, 0.0, s * 3.529), pitch=0.0 if near else 180.0)
    q.disc((7.81, -1.283, 0.0), 0.796, 1.266, "iron", n=10)
    controls = path((8.31, 2.92, 0.0), (10.462, 1.99, 1.21), (9.887, -2.56, 0.812), (7.772, -1.19, 0.73), n=6)
    q.tube(controls, 0.21, "iron", n=6)
    q.disc((8.274, 2.882, 0.0), 0.612, 0.442, "iron", n=10)


def keel(m):
    p, c = m.pair()
    for side in SIDES:
        for s in SIDES:
            at = (side * 7.682, s * 3.11, 0.0)
            cradle(p.place(at), c.place(at), s)
    # Old landing-ring tilt, independent of the new stone seats.
    draw = p.place((0.0, 0.0, CENTRE), roll=4.06).front()
    solid = c.place((0.0, 0.0, CENTRE), roll=4.06).front()
    turbine(draw, solid)
    outer_shell(draw, solid)
    for side in (True, False):
        tackle(draw, solid, side)
    # A few old loops are kept for hoisting a duct clear of the sand.
    for x in (-2.016, -0.731):
        q = p.front(x, -0.736, 9.34)
        rim(q, 0.541, 0.119, 0.0, 0.194, "bronze", n=18)
        connector(p, (x, -0.736, 9.692), (x, -0.736, 10.113), 0.089, "iron", "brass", n=8)
