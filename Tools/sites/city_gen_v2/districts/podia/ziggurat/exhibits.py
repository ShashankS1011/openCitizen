"""The registry, reading room, mint counter and sculpture exchange."""

from math import cos, pi, sin

from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    DARK,
    HONEY,
    ICE,
    INK,
    PEARL,
    SLATE,
    SPAR,
)
from .halls import BANDS, COATS, LAMPS
from .stones import GREEN, INKSTONE, IVORY, JADE, LEATHER, WALK, WOOD


def registry(p, number):
    # A hardcopy index. The rows of shallow folio trays have projecting
    # catches turned towards the staff aisle. Vertical shutters sit above.
    for j in range(5):
        x = (j - 2) * 2.16
        p.box(x, -0.369, 2.627, 2.127, 0.711, 3.743, PEARL, True, cut=0.119)
        for k in range(3):
            z = 1.615 + k * 1.019
            p.box(x, -0.768, z, 1.748, 0.144, 0.812, SLATE)
            p.box(x, -0.869, z + 0.171, 0.914, 0.162, 0.132, BRASS)
        length = 1.81 + 0.366 * ((j + number + 7) % 3)
        p.box(x, -0.572, 6.69, 1.966, 0.587, 3.475, ALLOY, True)
        p.box(x, -0.913, 6.697, 1.496, 0.292, length + 0.389, INKSTONE)
        p.box(x, -1.094, 6.822, 0.412, 0.157, length, JADE if j == 2 else IVORY)
    p.box(0.0, -0.663, 4.647, 11.863, 1.146, 0.231, WOOD, True)


def shelves(p, number):
    # Gilt-edge ledgers, bound receipts and occasional retrieval cases.
    for x in (-5.18, 0.0, 5.18):
        p.box(x, -0.639, 4.6, 0.263, 1.38, 7.69, WOOD, True)
    for row in range(5):
        z = 1.321 + row * 1.386
        p.box(0.0, -0.557, z, 10.71, 1.383, 0.172, WOOD, True)
        p.box(0.0, -1.263, z, 10.516, 0.08, 0.047, COPPER)
        for j in (-1, 1):
            x = j * 2.594
            n = number * 11 + row * 7 + 3 * j
            if n % 5 == 1:
                p.box(x, -0.673, z + 0.597, 4.441, 0.934, 1.021, LEATHER, True, cut=0.105)
                p.box(x, -1.194, z + 0.638, 1.736, 0.156, 0.14, BRASS)
            else:
                # A dark backing volume carries the contact for the spines.
                p.solid(x, -0.655, z + 0.566, 4.425, 0.94, 0.986)
                for k in range(8):
                    t = n + k * 11
                    h = 0.786 + 0.091 * (t % 5)
                    coat = (GREEN, SLATE, WOOD, LEATHER, BRASS, INKSTONE, WOOD)[t % 7]
                    u = x + (k - 3.5) * 0.571
                    p.box(u, -0.732, z + 0.082 + h * 0.5, 0.535, 0.84, h, coat)
                    if t % 4 == 0:
                        p.box(u, -1.17, z + 0.376, 0.445, 0.052, 0.107, ALLOY)
    p.box(0.0, -0.611, 8.361, 10.86, 1.284, 0.391, BRASS, True)
    p.box(0.0, -0.782, 8.153, 8.43, 0.221, 0.057, HONEY)


def vault(p, number):
    wall = p.elevation(0.0, -0.34, 4.826)
    # A recessed seal press, its annular rails, bearings and contact dies.
    # No implied passage behind the display.
    wall.drum(0.0, 0.0, 0.211, 3.797, 3.797, 0.594, SLATE, 32, True)
    wall.ring(0.0, 0.0, 0.517, 3.559, 3.559, 0.523, 0.594, BRASS, 36, True)
    wall.ring(0.0, 0.0, 0.646, 2.871, 2.871, 0.083, 0.31, JADE, 32)
    wall.drum(0.0, 0.0, 0.658, 1.671, 1.671, 0.477, ALLOY, 16, True)
    wall.drum(0.0, 0.0, 0.843, 1.33, 1.33, 0.319, DARK, 16, True)
    wall.drum(0.0, 0.0, 0.941, 0.527, 0.527, 0.286, COPPER, 8)
    for j in range(12):
        q = wall.moved(yaw=30.0 * j + number * 17)
        q.box(3.254, 0.0, 0.848, 0.272, 0.624, 0.224, SPAR)
        q.beam((1.194, 0.167, 0.747), (2.659, -0.478, 0.655), 0.259, ALLOY, solid=True)
        q.box(1.217, 0.0, 1.017, 0.382, 0.231, 0.152, BRASS)
    for x in (-4.837, 4.837):
        p.box(x, -0.535, 4.686, 1.431, 0.996, 7.126, BLUE, True)
        for k in range(6):
            p.box(x, -1.061, 1.917 + k * 1.161, 1.196, 0.384, 0.512, ALLOY)
            p.box(x, -1.286, 1.917 + k * 1.161, 0.29, 0.152, 0.149, HONEY)


def locks(p, number):
    # Small exchange boxes. The vertical outer race serves two banks.
    for j in range(5):
        x = (j - 2) * 2.23
        p.box(x, -0.389, 4.626, 2.104, 0.98, 7.621, BLUE, True)
        for k in range(4):
            z = 2.068 + k * 1.739
            p.box(x, -0.927, z, 1.997, 0.219, 1.519, SLATE, True)
            p.box(x - 0.575, -1.151, z, 0.463, 0.328, 1.024, SPAR)
            p.box(
                x - 0.566,
                -1.337,
                z + 0.245,
                0.151,
                0.067,
                0.16,
                JADE if (j * 7 + k + number) % 4 else HONEY,
            )
            p.box(x + 0.224, -1.156, z, 0.62, 0.33, 0.283, BRASS)


def relief(p, number):
    # An abstract folded coast, laminated on a ribbed ceramic panel.
    for k in range(17):
        x = 0.633 * (k - 8)
        angle = number * 0.47 + k * 0.66
        centre = 4.743 + 1.177 * sin(angle)
        h = 2.43 + 1.93 * cos(angle * 1.93) ** 2
        p.box(x, -0.417, 4.734, 0.536, 0.458, 7.696, SLATE if k % 3 else SPAR, True)
        p.box(x, -0.807, centre, 0.437, 0.654, h, PEARL if k % 3 else BRASS)
        p.box(x, -1.203, centre - 0.312, 0.304, 0.169, h * 0.32, ALLOY if k % 4 else ICE)


def sculpture(p, index):
    # The two castings stand clear of the desk beneath the edge of a coffer.
    q = p.moved(z=WALK)
    q.taper(
        0.0,
        0.0,
        0.0,
        3.384,
        3.2,
        0.737,
        [(0.0, 0.0), (0.317, 0.0), (0.613, 0.31), (1.916, 0.441)],
        INKSTONE,
        True,
        n=3,
    )
    q.drum(0.0, 0.0, 1.947, 1.67, 1.56, 0.203, BRASS, 24, True)
    q.drum(0.0, 0.0, 2.121, 1.52, 1.402, 0.154, ICE, 24)
    r = q.moved(z=2.123, yaw=32.0 * index)
    for i in range(4):
        s = r.moved(yaw=i * 90.0)
        levels = []
        for j in range(13):
            u = j / 12.0
            a = u * pi * index
            width = 0.183 + 0.326 * sin(u * pi)
            radius = 0.189 + (1.02 - 0.25 * cos(u * pi)) * sin(u * pi)
            levels.append(
                [
                    (
                        (radius + x * width) * cos(a) - 0.387 * y * sin(a),
                        (radius + x * width) * sin(a) + 0.387 * y * cos(a),
                        4.764 * u,
                    )
                    for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))
                ]
            )
        s.loft(levels, COPPER if i % 2 else PEARL, True)
    r.drum(0.0, 0.0, 4.694, 0.534, 0.534, 0.274, ALLOY, 12, True)


def exhibit(m, program):
    lamp, coat, trim = LAMPS[program], COATS[program], BANDS[program]
    for sign in (-1.0, 1.0):
        p = m.moved(y=10.5 * sign, yaw=180.0 if sign < 0 else 0.0)
        p.box(0.0, -0.086, 1.054, 48.518, 1.274, 1.465, DARK, True)
        p.box(0.0, -0.582, 8.822, 47.428, 1.128, 0.479, trim, True)
        p.box(0.0, -0.844, 8.535, 47.103, 0.517, 0.159, lamp)
        for j in (-1, 0, 1):
            q = p.moved(13.296 * j)
            q.box(0.0, -0.071, 5.121, 12.53, 0.424, 8.632, INK, True)
            k = j + int(sign > 0.0) * 3 + 1
            # Only a single large seal press or large register desk is
            # needed. The side panels support quieter work and waiting.
            if program == 0:
                (registry if sign < 0 else relief)(q, k)
            elif program == 1:
                shelves(q, k)
            elif program == 2:
                (vault if k == 1 else locks)(q, k)
            else:
                relief(q, k)
        for side in (-1.0, 1.0):
            q = p.moved(x=21.84 * side)
            q.box(0.0, -0.227, 4.669, 3.024, 0.58, 8.164, coat, True, cut=0.083)
            for i in range(-1, 2):
                q.box(0.754 * i, -0.661, 4.799, 0.23, 0.476, 6.3 - 2.0 * abs(i), trim)
                q.box(0.754 * i, -0.954, 4.981, 0.162, 0.145, 4.487 - abs(i), lamp)
    if program == 3:
        for j in (-1, 1):
            sculpture(m.moved(13.496 * j, -6.772), j)
