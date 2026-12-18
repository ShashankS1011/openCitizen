"""Service walls, the underside of the upper tenancies and the ramp well.

Each side is authored in the same local frame as the stair. The entrance
is right at the left end of the run. Across the narrow street the opposite
tenancy has a different frontage and opens at the other end.
"""

from __future__ import annotations

import math

from .stair_court import LOW, HIGH
from .stair_court_rig import IRON, STONE, housing, tasklight
from .courtcity.fabric import pair, panel, rack
from .windward.panes import window
from .waterfront_mesh import oval


def top(c):
    return c.bridge + 3.465


def back(p, c, side):
    """The shared wall is sealed even behind closed rooms and stair wells."""
    h = top(c) - 0.173
    p.box(0.0, 4.424, h * 0.5, 17.892, 0.172, h, p.armour if c.bath else p.graphite, True)
    # Flush pressed rear panels stay inside the party line.
    q = p.moved(y=4.514, yaw=180.0)
    count = 8 if c.bath else 6
    w = 17.688 / count
    for i in range(count):
        a = q.moved(x=w * (i + 0.5 - 0.5 * count))
        for k in (0, 1):
            lo = 0.014 if k == 0 else c.bridge
            height = c.bridge + 0.014 if k == 0 else h - c.bridge
            u = a.moved(z=lo + 0.5 * height)
            frame = STONE if c.bath else p.oxide if (k + i + side) % 4 == 1 else p.weathered
            panel(u, 0.0, 0.0, 0.0, w - 0.042, height - 0.083, 0.058, frame, 0.164)
            if (i + 2 * k) % 3 != 1:
                panel(u, 0.0, -0.028, 0.084, w - 0.24, height - 0.981, 0.063, p.graphite, 0.125)
                if (i + 1 - k) % 4 == 2:
                    for j in range(9):
                        u.box(
                            0.0,
                            -0.055,
                            0.107 + (0.5 - (j + 0.5) / 9.0) * (height - 1.16),
                            w - 0.386,
                            0.054,
                            0.087,
                            p.armour,
                        )
                else:
                    window(u, 0.0, -0.071, 0.109, w - 0.339, height - 1.126, ((i + 7 * k) * 5 + side) % 16, 1)
                    u.box(0.196 * w, -0.064, 0.0, 0.056, 0.042, height - 0.89, p.steel)
                    u.box(0.0, -0.058, 0.716, w - 0.113, 0.049, 0.107, p.timber if c.bath else p.steel)
            else:
                for j in range(4):
                    u.box(
                        (j - 1.5) * w * 0.199,
                        -0.036,
                        0.0,
                        0.113,
                        0.078,
                        height - 0.414,
                        p.brass if c.bath else IRON,
                    )
                u.box(-0.242 * w, -0.049, 0.412, 0.211 * w, 0.071, 0.174, p.timber if c.bath else p.orange)
            a.box(0.474 * w, -0.036, lo + height * 0.5, 0.104, 0.092, height - 0.015, p.armour)
    for z in (0.287, c.bridge - 0.142, h - 0.224):
        q.box(0.0, -0.022, z, 17.879, 0.117, 0.179, p.steel)
        q.box(0.0, -0.041, z - 0.039, 17.896, 0.068, 0.048, p.brass if c.bath else p.graphite)


def back_utility(p, c, side):
    """Landing wall with a sightline from the bridge to the stair head."""
    skin = p.blue if c.bath else p.weathered
    a = p.moved(x=0.029, y=4.349, z=c.bridge)
    a.box(0.0, 0.0, 1.571, 2.449, 0.154, 3.164, p.graphite, True)
    panel(a, 0.0, -0.064, 1.691, 2.211, 2.554, 0.125, skin, 0.289)
    for q in pair(a, x=0.998):
        q.box(0.0, -0.141, 1.612, 0.113, 0.199, 2.677, p.timber if c.bath else p.steel, cut=0.036)
        q.box(0.003, -0.236, 1.633, 0.044, 0.056, 1.133, p.lit)
        q.box(0.0, -0.132, 0.397, 0.247, 0.277, 0.77, p.armour, cut=0.057)
    if c.bath:
        med = a.elevation(y=-0.124, z=1.843)
        med.drum(0.0, 0.0, 0.0, 0.773, 0.773, 0.146, STONE, 19)
        med.ring(0.0, 0.0, 0.079, 0.696, 0.696, 0.062, 0.058, p.brass, 19)
        med.drum(0.0, 0.0, 0.076, 0.297, 0.297, 0.082, p.blue, 15)
        med.ring(0.0, 0.0, 0.111, 0.223, 0.223, 0.051, 0.047, p.hull, 15)
        for j in range(8):
            petal = med.moved(yaw=45.0 * j)
            petal.loft(
                [
                    oval(0.0, 0.449, z, w, h, 9)
                    for z, w, h in ((0.042, 0.111, 0.188), (0.111, 0.142, 0.212), (0.153, 0.072, 0.17))
                ],
                p.timber if j % 4 == 1 else p.blue,
            )
            petal.box(0.0, 0.429, 0.141, 0.026, 0.242, 0.043, p.brass)
        a.box(0.0, -0.132, 0.866, 1.645, 0.297, 0.163, p.timber, cut=0.063)
        a.box(0.0, -0.239, 0.801, 1.238, 0.147, 0.073, p.lit)
    else:
        if side > 0:
            panel(a, 0.0, -0.136, 1.793, 1.697, 1.823, 0.087, p.armour, 0.163)
            window(a, 0.0, -0.186, 1.748, 1.539, 1.431, 6, 0)
            for j in (-0.47, 0.0, 0.47):
                a.box(j, -0.193, 1.729, 0.04, 0.055, 1.655, p.steel)
            a.box(0.0, -0.171, 1.182, 1.736, 0.144, 0.086, p.steel)
        else:
            a.box(0.0, -0.126, 1.959, 1.699, 0.121, 0.959, p.graphite)
            rack(a.moved(y=-0.174, z=1.959), 1.766, 1.117, 7, depth=0.069)
            for i in range(3):
                housing(
                    a.moved(x=(i - 1) * 0.546, y=-0.132, z=0.98),
                    0.472,
                    0.737,
                    0.119,
                    p.steel,
                    p.armour,
                    p.cyan if i == 1 else None,
                )
    tasklight(a.moved(y=-0.122, z=2.797), 1.466, p.lit if c.bath else p.white, p.steel)


def hatch(a, c, side, h):
    """Pressed door on the exposed stair-side end. Space for 66 mm relief."""
    rim = a.brass if c.bath else a.steel
    shade = a.blue if c.bath else a.oxide if side > 0 else a.blue
    for k in range(2):
        q = a.moved(z=(k + 0.5) * 0.5 * h, y=-0.023)
        panel(q, 0.0, 0.0, 0.0, 2.101, h * 0.5 - 0.381, 0.037, a.graphite, 0.17)
        if c.bath:
            panel(q, 0.0, -0.017, 0.0, 1.93, h * 0.5 - 0.608, 0.023, shade, 0.271)
            q.box(0.0, -0.025, 0.0, 0.117, 0.028, h * 0.5 - 0.861, rim)
            for j in (-1, 1):
                t = q.moved(x=0.541 * j)
                for i in range(3):
                    t.box((i - 1) * 0.173, -0.023, 0.0, 0.087, 0.031, h * 0.5 - 1.417, rim)
                t.box(0.0, -0.031, 0.0, 0.652, 0.018, 0.076, a.timber)
        elif k == 0:
            for t in pair(q, x=0.459):
                panel(t, 0.0, -0.016, 0.0, 0.901, h * 0.5 - 0.693, 0.031, shade, 0.082)
                t.box(0.0, -0.026, -0.491, 0.686, 0.021, 0.404, a.armour)
                t.box(-0.077, -0.032, 0.32, 0.371, 0.018, 0.109, a.steel)
                t.box(-0.338, -0.027, 0.0, 0.057, 0.024, h * 0.5 - 0.804, a.graphite)
        else:
            panel(q, 0.0, -0.023, 0.0, 1.857, h * 0.5 - 0.688, 0.017, a.oxide, 0.173)
            for j in range(5):
                q.box(0.0, -0.031, 0.251 * (j - 2), 1.581, 0.021, 0.117, a.steel)
        for z in (-1.193, 1.193):
            q.box(0.0, -0.03, z, 1.961, 0.025, 0.091, rim)
    a.box(0.0, -0.022, h * 0.5, 2.47, 0.091, 0.133, a.timber if c.bath else a.steel)


def end_caps(p, c, side):
    """The closed ends back onto the next building without narrowing the gate."""
    h = top(c) - 0.153
    p.box(-8.882, 3.247, h * 0.5, 0.092, 2.654, h, p.armour, True)
    p.box(8.844, 3.248, h * 0.5, 0.222, 2.63, h, p.timber if c.bath else p.graphite, True)
    for s in (-1.0, 1.0):
        # The outside is a complete narrow facade. A seam lies between
        # the two end plates when courts are placed back to back.
        cap = p.moved(x=s * (8.927 if s < 0 else 8.933), y=3.25, yaw=s * 90.0)
        for j in range(2):
            z = (j + 0.5) * h * 0.5
            q = cap.moved(z=z)
            skin = p.timber if c.bath else p.oxide if j + side < 0.1 else p.weathered
            panel(q, 0.0, 0.0, 0.0, 2.557, h * 0.5 - 0.061, 0.044 if s < 0 else 0.093, skin, 0.17)
            if s > 0:
                for k in range(4):
                    a = (k - 1.5) * 0.562
                    q.box(a, -0.034, 0.0, 0.408, 0.059, h * 0.5 - 0.521, p.armour)
                q.box(0.0, -0.027, 0.2, 2.617, 0.074, 0.165, p.brass if c.bath else p.graphite)
        if s < 0:
            for t in (-1, 1):
                cap.box(t * 1.184, -0.032, 3.342, 0.171, 0.044, 6.65, p.steel)
            hatch(cap, c, side, h)
        edge = p.moved(x=s * 8.908, y=2.033)
        edge.box(0.0, 0.0, h * 0.5, 0.166, 0.249, h + 0.071, p.steel, True, cut=0.047)
        edge.box(0.0, -0.111, h * 0.5, 0.077, 0.026, h - 0.493, p.timber if c.bath else p.blue)
        for z in (0.579, c.bridge - 0.24, h - 0.559):
            edge.box(0.0, 0.0, z, 0.181, 0.258, 0.213, p.armour, cut=0.039)
    # The narrow back of the bottom flight doubles as the entry reveal.
    cap = p.moved(x=-8.897, y=3.22, yaw=90.0)
    for j in range(4):
        a = cap.moved(x=(j - 1.5) * 0.552)
        a.box(0.0, -0.043, 1.271, 0.473, 0.06, 2.117, p.timber if c.bath else p.graphite)
        a.box(0.0, -0.067, 0.779, 0.269, 0.041, 0.91, STONE if c.bath else p.steel)
    for z in (0.169, 2.413, 2.569):
        cap.box(0.0, -0.037, z, 2.419, 0.084, 0.11, p.brass if c.bath else p.armour)
    if c.bath:
        panel(cap, 0.0, -0.051, 4.817, 1.791, 4.106, 0.234, p.timber, 0.413)
        for j in range(5):
            cap.box((j - 2) * 0.274, -0.163, 4.373, 0.15, 0.199, 2.773, p.blue)
    else:
        rack(cap.moved(y=-0.048, z=4.526), 2.038, 3.347, 13, luminous=True)
    tasklight(cap.moved(y=-0.036, z=2.826), 1.766, p.lit, p.steel)


def pump(p, c, side):
    """Pressure line beneath the upper landing. Fixtures stay behind the kerb."""
    h = c.bridge - 0.238
    q = p.moved(x=0.148, y=2.222)
    q.box(0.0, 1.041, h * 0.5, 2.354, 2.216, h, p.graphite, True)
    q.box(0.0, 0.0, h * 0.5, 2.317, 0.363, h, STONE if c.bath else p.oxide, True)
    # Tie the service plinth to both bridge knees.
    q.box(0.0, -0.121, h - 0.213, 2.392, 0.313, 0.422, p.armour)
    for s in (-1, 1):
        t = q.moved(x=0.994 * s)
        t.box(
            0.0, -0.136, h * 0.447, 0.204, 0.282, h * 0.89, p.blue if c.bath else p.graphite, True, cut=0.041
        )
        t.box(0.0, -0.232, 0.357, 0.216, 0.156, 0.589, p.armour, cut=0.041)
        t.box(0.0, -0.273, 0.648, 0.206, 0.079, 0.092, p.brass if c.bath else p.orange)
    if c.bath:
        wall = q.moved(y=-0.172)
        w = 1.646
        panel(wall, 0.0, 0.0, 1.728, w, 2.642, 0.121, p.blue, 0.311)
        panel(wall, 0.0, -0.041, 1.729, w - 0.209, 2.408, 0.079, p.timber, 0.236)
        for j in range(5):
            a = wall.moved(x=(j - 2) * 0.246, y=-0.067)
            length = 1.323 + 0.514 * (1.0 - abs(j - 2) * 0.5)
            a.box(0.0, 0.0, 1.793, 0.18, 0.064, length, STONE)
            a.box(0.0, -0.044, 1.73, 0.039, 0.067, length - 0.422, p.brass)
            a.box(0.0, -0.07, 1.761, 0.024, 0.019, length - 0.621, p.lit if j == 2 else p.hull)
        q.box(0.0, -0.171, 0.476, 1.859, 0.287, 0.292, p.armour, cut=0.083)
    else:
        panel(q, 0.0, -0.189, 1.681, 1.724, 2.536, 0.102, IRON, 0.162)
        if side > 0:
            for x in (-0.306, 0.0, 0.297):
                q.drum(x, -0.218, 1.728, 0.079, 0.079, 2.148, p.steel, 10)
                for z in (0.856, 2.621):
                    q.box(x, -0.179, z, 0.298, 0.263, 0.129, p.graphite)
            for j in range(2):
                u = q.moved(x=(j - 0.5) * 0.924)
                for t in (-1.0, 1.0):
                    u.box(0.0, -0.236, 1.748 + t * 0.337, 0.673, 0.071, 0.417, p.oxide)
                    u.box(0.0, -0.267, 1.748 + t * 0.337, 0.618, 0.074, 0.061, p.orange)
        else:
            rack(q.moved(y=-0.193, z=1.17), 1.443, 0.847, 7, depth=0.071)
            for a in pair(q, x=0.386):
                housing(a.moved(y=-0.222, z=2.051), 0.642, 0.787, 0.119, p.steel, p.graphite, p.lit)
            q.box(-0.137, -0.231, 2.688, 1.121, 0.141, 0.112, p.orange)
    tasklight(q.moved(y=-0.163, z=h - 0.127), 1.267, p.lit if c.bath else p.white, p.graphite)
    # The body of a door against each inner side of the pump housing.
    q.box(1.182, 1.029, h * 0.5, 0.122, 2.182, h + 0.027, p.armour, True)


def stair_lining(p, c, side):
    """A continuous fascia and rail on the far side of the treads."""
    skin = p.timber if c.bath else p.oxide
    height = top(c) - 0.255
    q = p.moved(y=4.374)
    # Independent uprights to hold a low relief above the rising tread.
    n = 6 if not c.bath else 5
    x0, x1 = -8.85, -1.172
    size = (x1 - x0) / n
    for j in range(n):
        x = x0 + (j + 0.5) * size
        a = q.moved(x=x)
        low = c.ramp(x + 0.5 * size)
        a.box(0.0, 0.0, height * 0.5, size - 0.027, 0.136, height, skin)
        a.box(
            -0.5 * size + 0.027,
            -0.07,
            height * 0.5,
            0.086,
            0.091,
            height - 0.081,
            p.brass if c.bath else p.armour,
        )
        base = low + 0.431
        stop = height - 0.19
        panel(
            a,
            0.0,
            -0.061,
            (stop + base) * 0.5,
            size - 0.159,
            stop - base,
            0.077,
            p.armour if c.bath else p.graphite,
            0.074,
        )
        z = low + 1.66
        if c.bath:
            panel(a, 0.0, -0.107, z, size - 0.276, 2.039, 0.047, STONE, 0.355)
            plate = a.elevation(y=-0.116, z=z)
            if j % 3 == 1:
                # Brass leaves cut by hand over an inset circular plaque.
                plate.drum(0.0, 0.0, 0.027, 0.472, 0.472, 0.068, p.blue, 16)
                for k in range(9):
                    sign = plate.moved(yaw=40 * k)
                    sign.loft(
                        [
                            oval(0.0, 0.219, h, w, 0.169, 7)
                            for h, w in ((0.031, 0.061), (0.079, 0.096), (0.103, 0.058))
                        ],
                        p.brass,
                    )
                plate.drum(0.0, 0.0, 0.097, 0.117, 0.117, 0.056, p.timber, 9)
            else:
                for k in range(4):
                    u = plate.moved(x=(k - 1.5) * 0.234)
                    span = 0.649 + 0.344 * math.sin(1.066 * k + j)
                    u.box(0.0, 0.0, 0.078, 0.142, 1.017 + span, 0.149, p.timber)
                    if j % 2 == 0:
                        u.box(0.0, 0.0, 0.151, 0.039, 0.967 + span, 0.043, p.brass)
        elif j % 3 == 2:
            for t in range(4):
                a.box(0.251 * (t - 1.5), -0.138, z, 0.138, 0.119, 1.651, p.steel)
                a.box(0.251 * (t - 1.5), -0.199, z + 0.444, 0.132, 0.051, 0.261, p.orange)
            a.box(0.0, -0.119, z + 0.193, size - 0.21, 0.217, 0.213, p.armour)
            a.box(0.0, -0.212, z + 0.187, size - 0.271, 0.061, 0.09, p.graphite)
        elif j % 3 == 1:
            rack(a.moved(y=-0.139, z=z), size - 0.275, 1.671, 11, depth=0.093)
        else:
            window(a, 0.0, -0.122, z, size - 0.271, 1.584, (3 * j + side) % 16, 2)
            for f in pair(a, x=0.5 * size - 0.142):
                f.box(0.0, -0.122, z, 0.067, 0.098, 1.734, p.steel)
            a.box(0.0, -0.132, z + 0.259, size - 0.151, 0.116, 0.094, p.armour)
        # A diagonal pipe chase and louvers occupy the space below the eave.
        cap = low + 2.739
        if cap < height - 0.893:
            count = max(3, int((height - cap) / 0.321))
            if j % 2 == 0:
                window(a, 0.0, -0.109, (cap + height) * 0.5, size - 0.237, height - cap, 3 + j, 0)
                for i in (1, 2):
                    a.box(0.0, -0.153, cap + (height - cap) * i / 3.0, size - 0.159, 0.15, 0.069, p.steel)
            else:
                rack(
                    a.moved(y=-0.086, z=0.5 * (cap + height)), size - 0.234, height - cap, count, depth=0.109
                )
            a.box(0.0, -0.149, cap, size - 0.143, 0.148, 0.217, p.armour)
        if (j + side) % 2:
            tasklight(a.moved(y=-0.05, z=low + 2.639), size - 0.107, p.lit if c.bath else p.white, p.graphite)
    # Grade-following return. Its bronze top is also visible from the bridge.
    p.beam((LOW, 4.238, 1.466), (HIGH, 4.238, c.bridge + 1.426), 0.091, p.brass if c.bath else p.steel, 0.152)
    for j in range(4):
        x = LOW + (j + 0.5) * (HIGH - LOW) * 0.25
        a = p.moved(x, 4.269, c.ramp(x) + 1.43)
        a.box(0.0, 0.0, 0.0, 0.211, 0.286, 0.219, p.armour, cut=0.052)
        a.elevation(y=-0.118).drum(0.0, 0.0, 0.0, 0.083, 0.083, 0.087, p.brass if c.bath else p.orange, 9)


def canopy(p, c, side):
    """The arcade header is part of the upper floor, below every roof step."""
    z = top(c)
    skin = STONE if c.bath else p.armour
    p.box(0.0, 3.159, z - 0.119, 17.92, 2.777, 0.321, p.graphite, True, cut=0.087)
    p.box(0.0, 3.111, z - 0.087, 17.972, 2.865, 0.149, skin, True, cut=0.148)
    p.box(0.0, 1.714, z - 0.233, 17.629, 0.199, 0.223, p.timber if c.bath else p.weathered)
    p.box(0.0, 1.613, z - 0.144, 17.728, 0.118, 0.106, p.brass if c.bath else IRON)
    for x in (-8.651, -4.925, -1.079, 1.243, 4.713, 8.646):
        q = p.moved(x, 1.978, z - 0.206)
        q.box(0.0, 0.0, 0.0, 0.293, 0.694, 0.367, skin, cut=0.057)
        q.box(0.0, -0.247, 0.0, 0.126, 0.254, 0.484, p.brass if c.bath else p.steel)
        q.box(0.0, 0.0, 0.113, 0.349, 0.606, 0.105, p.timber if c.bath else p.graphite)
    # The dark joist at each end drops down onto the stair well.
    n = 7 if c.bath else 6
    dx = 8.656 / n
    for j in range(n):
        q = p.moved(-8.771 + (j + 0.5) * dx, 3.113, z - 0.281)
        q.box(0.0, 0.0, 0.0, 0.087, 2.509, 0.288, p.timber if c.bath else p.armour)
        q.box(0.0, 0.0, -0.124, 0.186, 2.546, 0.069, p.brass if c.bath else p.steel)
        if j % 3 == 1:
            q.box(0.0, 0.0, -0.158, 0.109, 1.793, 0.054, p.lit if c.bath else p.white)
    if not c.bath:
        for k in range(2):
            y = 2.241 + 0.333 * k
            p.beam((-8.865, y, z - 0.441), (-1.186, y, z - 0.441), 0.186, p.oxide if k else p.steel, n=10)
            for j in range(5):
                p.box(-8.349 + j * 1.678, y, z - 0.407, 0.093, 0.264, 0.303, p.armour)


def build(p, c, side):
    back(p, c, side)
    end_caps(p, c, side)
    back_utility(p, c, side)
    pump(p, c, side)
    stair_lining(p, c, side)
    canopy(p, c, side)

    from . import stair_court_lofts as lofts
    from . import stair_court_line as line

    lofts.build(p, c, side, top(c))
    line.upright(p, c, side)


def crossings(p, c):
    from . import stair_court_line as line

    line.build(p, c)
