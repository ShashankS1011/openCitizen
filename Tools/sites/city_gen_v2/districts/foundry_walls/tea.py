"""Refill and collection alcove for a market street beside a works canteen.

The pressure wall is inclined. Hot drinks, pickup shelves and the serving
edge must be level. Only the levelling frame takes the casting's slope.
"""

from __future__ import annotations

from math import asin, degrees
from ..footings.relief import rib

KEY = "ub49_foot_foundry_kettle"
LEAN = 106533
# Stand opposite the payment pad, either dispenser or the return tray,
# in that order, depending on free space in the court.
POINTS = (2.495, 1.095, 0.521, -0.423)
FRONT = 1.064
TABLE = 0.557


def cup(p, glaze, full):
    """Thrown stoneware with a returned lip and a small steam slot at the handle."""
    q = p.moved(yaw=-26.0 if full else -146.0)
    q.lathe(
        [
            (0.0, 0.036),
            (0.008, 0.037),
            (0.021, 0.045),
            (0.087, 0.053),
            (0.099, 0.052),
            (0.1, 0.047),
            (0.094, 0.046),
            (0.024, 0.037),
        ],
        glaze,
        18,
        False,
    )
    q.ring(0.0, 0.0, 0.075, 0.053, 0.053, 0.004, 0.007, p.bronze, 18)
    q.drum(
        0.0,
        0.0,
        0.079 if full else 0.027,
        0.045 if full else 0.038,
        0.045 if full else 0.038,
        0.006,
        p.tire if full else glaze,
        16,
    )
    q.cable(
        [
            (0.046, 0.0, 0.081),
            (0.075, 0.0, 0.081),
            (0.088, 0.0, 0.069),
            (0.084, 0.0, 0.046),
            (0.068, 0.0, 0.031),
            (0.039, 0.0, 0.031),
        ],
        0.012,
        glaze,
        6,
    )


def can(p, k):
    body = [p.oxide, p.blue, p.hull, p.bronze][k % 4]
    h = 0.134 + 0.033 * (k % 3)
    p.drum(0.0, 0.0, 0.5 * h, 0.073, 0.073, h, body, 12)
    p.drum(0.0, 0.0, h - 0.006, 0.078, 0.078, 0.022, p.bronze if k % 2 else p.steel, 12)
    p.ring(0.0, 0.0, 0.044, 0.075, 0.075, 0.005, 0.014, p.hull if k % 3 else p.slate, 12)


def provision(q):
    """Counterweight dispensers in front of the back shelf."""
    q.box(0.0, 0.0, 0.065, 1.34, 0.596, 0.126, q.graphite, cut=0.079)
    # A fluted contact block runs behind the taps and bolts to the wall.
    q.box(0.0, 0.212, 0.324, 0.889, 0.152, 0.466, q.slate, cut=0.041)
    q.box(0.0, 0.237, 0.526, 1.079, 0.122, 0.112, q.bronze, cut=0.024)
    for j in range(7):
        q.box((j - 3) * 0.047, 0.136, 0.234, 0.021, 0.026, 0.153, q.steel)
    q.box(0.0, -0.226, 0.135, 1.06, 0.119, 0.023, q.steel, cut=0.034)
    for j in range(11):
        q.box((j - 5) * 0.092, -0.226, 0.147, 0.034, 0.082, 0.006, q.tire)
    for side in (-1.0, 1.0):
        p = q.moved(x=side * 0.287)
        p.drum(0.0, 0.138, 0.391, 0.067, 0.067, 0.549, q.bronze, 12)
        p.lathe(
            [(0.368, 0.121), (0.449, 0.198), (0.723, 0.198), (0.772, 0.146), (0.801, 0.073)],
            q.hull if side > 0 else q.blue,
            20,
        )
        for h in (0.495, 0.725):
            p.ring(0.0, 0.0, h, 0.207, 0.207, 0.014, 0.053, q.bronze, 20)
        p.drum(0.0, 0.0, 0.798, 0.115, 0.115, 0.036, q.graphite, 16)
        p.drum(0.0, -0.149, 0.407, 0.058, 0.058, 0.147, q.steel, 10)
        p.drum(0.0, -0.149, 0.352, 0.035, 0.035, 0.079, q.tire, 10)
        p.beam((0.0, -0.167, 0.457), (0.0, -0.28, 0.498), 0.038, q.bronze, n=8)
        p.drum(0.0, -0.277, 0.494, 0.032, 0.032, 0.079, q.graphite, 10)
        cup(p.moved(y=-0.152, z=0.126), q.hull, side < 0.0)


def pigeonholes(p):
    """Hinged pickup lockers, one compartment left open at standing height."""
    p.box(0.0, -0.222, 1.126, 1.734, 0.464, 1.947, p.graphite, cut=0.041)
    p.solid(0.0, -0.28, 1.125, 1.728, 0.596, 1.95, cut=0.039)
    for row in range(4):
        for column in range(3):
            q = p.moved(0.546 * (column - 1), -0.451, 0.444 + 0.452 * row)
            door = q.elevation()
            ink = (p.weathered, p.slate, p.blue, p.armour)[(column + 3 * row) % 4]
            if row == 1 and column == 1:
                q.box(0.0, -0.066, -0.207, 0.519, 0.195, 0.034, p.steel)
                q.box(0.015, -0.074, -0.119, 0.299, 0.14, 0.141, p.bronze, cut=0.023)
                q.box(0.015, -0.071, -0.048, 0.317, 0.141, 0.028, p.hull, cut=0.022)
                q.box(0.015, -0.142, -0.124, 0.049, 0.011, 0.152, p.blue)
                q.box(0.0, -0.077, 0.18, 0.419, 0.192, 0.073, p.graphite)
                q.box(0.0, -0.118, 0.145, 0.235, 0.053, 0.023, p.warm)
                continue
            door.plate(0.52, 0.425, 0.092, ink, cut=0.045, n=1)
            door.box(0.077, -0.044, 0.093, 0.221, 0.068, 0.045, p.tire, cut=0.019)
            door.box(0.074, -0.044, 0.118, 0.143, 0.024, 0.013, p.steel)
            door.box(
                -0.166, 0.144, 0.094, 0.071, 0.018, 0.023, p.honey if (column + row) % 3 == 0 else p.black
            )


def alcove(q):
    """Build the service edge in horizontal world axes. The customer is at +X."""
    # Continuous exchange bank with a low ledge at 0.96 m above the public paving.
    q.box(0.925, -0.461, 0.324, 3.578, 0.923, 0.363, q.graphite, cut=0.08)
    q.box(0.925, -0.89, 0.319, 3.435, 0.262, 0.263, q.slate, cut=0.042)
    q.box(0.925, -0.529, TABLE - 0.05, 3.688, 1.07, 0.10, q.timber, cut=0.066)
    q.box(0.925, -1.041, 0.483, 3.531, 0.048, 0.026, q.bronze, cut=0.018)
    q.solid(0.925, -0.532, 0.359, 3.656, FRONT, 0.397, cut=0.037)
    for i in range(7):
        q.box(-0.552 + i * 0.491, -1.019, 0.325, 0.421, 0.034, 0.144, q.armour, cut=0.015)
        if i in (2, 3, 4):
            q.box(-0.552 + i * 0.491, -1.036, 0.327, 0.316, 0.011, 0.031, q.bronze)
    # Tapered return brackets carry the countertop across the utility riser.
    for x in (-0.739, 0.433, 1.485, 2.565):
        q.beam((x, -0.017, 0.069), (x, -0.868, 0.201), 0.103, q.slate, depth=0.107, solid=True)
    # A wall shoe supports both shelves. The operator side is a dispenser,
    # so no hidden operator room or implied door is needed inside concrete.
    q.box(0.801, -0.044, 1.255, 3.842, 0.151, 1.727, q.slate, cut=0.065)
    # Narrow ceramic strips make a washable splashback. The dark joint
    # behind each tap doubles as a channel for its hot water return.
    q.box(0.847, -0.145, 1.202, 3.529, 0.127, 1.498, q.graphite)
    for i in range(12):
        ink = (q.armour, q.slate, q.weathered, q.slate)[i % 4]
        q.box(-0.706 + i * 0.288, -0.204, 1.22, 0.276, 0.042, 1.385, ink, cut=0.018)
    for i in (0, 1):
        p = q.moved(0.521 + i * 0.574)
        p.box(0.0, -0.226, 1.108, 0.136, 0.073, 1.127, q.graphite)
        p.cable(
            [
                (0.0, -0.238, 1.655),
                (0.0, -0.333, 1.574),
                (0.0, -0.333, 1.237),
                (0.0, -0.394, 1.177),
                (0.0, -0.501, 1.17),
            ],
            0.068,
            q.bronze,
            8,
        )
        p.box(0.0, -0.294, 1.531, 0.205, 0.167, 0.072, q.black)
        p.box(0.0, -0.376, 1.532, 0.089, 0.015, 0.022, q.warm)
    q.solid(0.82, -0.311, 1.248, 3.647, 0.721, 1.435, cut=0.053)
    pigeonholes(q.moved(x=-1.796))
    for side in (-1.0, 1.0):
        for j in range(3):
            x = -0.373 if side < 0 else 1.983
            p = q.moved(x, -0.351, 0.931 + j * 0.287)
            p.box(0.0, 0.0, 0.0, 0.937, 0.371, 0.053, q.armour)
            p.box(0.0, -0.18, 0.022, 0.925, 0.038, 0.055, q.bronze)
            p.box(0.0, -0.151, -0.025, 0.589, 0.022, 0.019, q.warm)
            for f in (-0.367, 0.367):
                p.beam((f, -0.003, -0.026), (f, 0.137, -0.126), 0.032, q.slate, depth=0.037)

            for i in range(3 if j != 1 else 4):
                can(p.moved((i - 1.47) * 0.196, -0.037, 0.0265), i + j * 2 + int(side))
    provision(q.moved(0.808, -0.619, 0.557))
    # Pickup and return shelves across the tip of the counter.
    for k, (x, y) in enumerate(((-0.423, -0.817), (-0.173, -0.734), (1.713, -0.796), (2.246, -0.783))):
        q.drum(x, y, 0.567, 0.114, 0.114, 0.02, q.steel if k % 2 else q.hull, 16)
        cup(q.moved(x, y, 0.577), q.hull if k % 3 else q.blue, k > 1)
    # A warm return tray of rolled grain cakes, with a folded paper liner.
    q.box(1.841, -0.631, 0.568, 0.59, 0.146, 0.022, q.steel, cut=0.037)
    q.box(1.841, -0.631, 0.581, 0.52, 0.132, 0.007, q.hull, cut=0.021)
    for i in range(4):
        p = q.moved(1.656 + i * 0.121, -0.63, 0.584, yaw=i * 19.0)
        p.lathe([(0.0, 0.043), (0.017, 0.054), (0.042, 0.051), (0.054, 0.024)], q.bronze, 10)
        p.drum(0.0, 0.0, 0.053, 0.024, 0.024, 0.008, q.oxide, 9)
    terminal = q.moved(2.495, -0.673, 0.736).elevation()
    terminal.plate(0.277, 0.349, 0.129, q.slate, cut=0.047, n=1)
    terminal.box(0.0, 0.041, 0.132, 0.199, 0.185, 0.021, q.black)
    terminal.box(0.0, 0.041, 0.143, 0.086, 0.009, 0.014, q.arc)
    terminal.box(-0.041, -0.106, 0.135, 0.081, 0.021, 0.024, q.bronze)
    q.box(2.495, -0.701, 0.589, 0.197, 0.14, 0.106, q.graphite)
    # Stacked slats disappear just under the returned shutter roll.
    for j in range(5):
        q.box(0.897, -0.617, 1.701 + j * 0.071, 3.641, 0.105, 0.06, q.weathered, cut=0.021)
    for x in (-0.881, 2.692):
        q.box(x, -0.382, 1.275, 0.109, 0.714, 1.528, q.graphite, cut=0.04)
        q.box(x, -0.735, 1.342, 0.055, 0.023, 1.336, q.bronze)
    q.box(0.911, -0.404, 2.074, 3.758, 0.845, 0.218, q.blue, cut=0.072)
    q.box(0.918, -0.803, 2.021, 3.593, 0.084, 0.07, q.bronze)
    q.box(0.858, -0.524, 1.95, 3.417, 0.147, 0.049, q.warm)
    q.solid(0.91, -0.396, 2.026, 3.749, 0.875, 0.303, cut=0.056)


def kiosk(p):
    q = p.pitched(degrees(asin(LEAN * 1e-6)) - 90.0)
    # Cast levelling brackets. At every height one flange remains bolted
    # to the taper and the other sits on the plumb cabinet.
    p.box(0.0, 1.154, 0.04, 6.066, 2.268, 0.096, p.graphite, True, cut=0.073)
    for x in (-2.814, -0.936, 2.803):
        rib(
            p.moved(x),
            [
                (0.033, 0.0, 0.189, 0.374),
                (0.587, 0.0, 0.143, 0.694),
                (1.936, 0.0, 0.147, 0.813),
                (2.203, 0.0, 0.245, 0.412),
            ],
            p.slate,
            solid=True,
        )
    p.box(0.0, 2.203, 0.146, 5.904, 0.18, 0.309, p.blue, True, cut=0.033)
    alcove(q)
