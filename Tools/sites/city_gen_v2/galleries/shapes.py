"""Equipment shared by the six shore trades.

Positive X runs right across the elevation, Y up, positive Z out to sea.
A shallow layer at the walk protects the full height of a pedestrian.
The return on the first boards sits inside the host wall by a few millimetres.
"""

from __future__ import annotations

from math import cos, sin
from ..harbour import metal

CELL = len(metal.FACES)
SURFACES = metal.FACES + (
    ("MI_PBR_SolarCell", (0.051, 0.088, 0.138)),
    ("MI_PBR_DesertCedar", (0.302, 0.181, 0.096)),
    ("MI_PBR_RedCliffRock", (0.176, 0.095, 0.055)),
    ("MI_PBR_DesertDirt", (0.241, 0.17, 0.095)),
)
CEDAR, SCREE, SOIL = CELL + 1, CELL + 2, CELL + 3


def new():
    m = metal.start()
    m.mesh.materials = SURFACES
    return m


def roundel(q, x, y, z, r):
    """Flush hexagon and recess, not an unsupported disk."""
    q.drum(x, y, z, r, r, 0.19 * r, q.tire, n=10)
    q.drum(x, y, z + 0.143 * r, 0.66 * r, 0.66 * r, 0.241 * r, q.brass, n=6)


def arc(q, a, b, rx, ry, z, width, depth, mat, n):
    pts = [(rx * cos(a + (b - a) * j / n), ry * sin(a + (b - a) * j / n), z) for j in range(n + 1)]
    metal.bend(q, pts, depth, width, mat, along=(0.0, 0.0, 1.0))


def rail(q, x, y, z, length, slot):
    """A single continuous length with separate sliding access tiles."""
    q.box(x, y, z + 0.034, length, 0.119, 0.077, q.tire)
    q.box(x, y + 0.039, z + 0.079, length - 0.063, 0.041, 0.029, slot)
    k = max(2, int(length / 2.15))
    span = length / k
    for j in range(k):
        cx = x + (j - 0.5 * (k - 1)) * span
        q.box(cx, y - 0.021, z + 0.074, span - 0.018, 0.061, 0.028, q.bronze)


def low(q, width, count, tint, grille=(), *, mark="tab"):
    # Teak wainscot, civic castings, and chases for the slender curtain fins.
    """A rain skirt under the galleries. Air intakes occupy an occasional tile."""
    q.box(0.0, 1.462, 0.004, width, 2.672, 0.032, q.graphite)
    span = width / count
    for i in range(count):
        cx = (i - (count - 1) * 0.5) * span
        tile = q.moved(cx)
        tile.box(0.0, 0.472, 0.034, span - 0.018, 0.667, 0.046, metal.CONCRETE)
        tile.box(0.0, 1.794, 0.03, span - 0.031, 1.772, 0.055, tint, cut=0.119)
        if i in grille:
            tile.box(0.0, 1.663, 0.058, span - 0.31, 0.766, 0.032, q.tire, cut=0.086)
            for k in range(6):
                tile.box(0.0, 1.382 + 0.108 * k, 0.076, span - 0.534, 0.041, 0.032, q.bronze)
            for s in (-1.0, 1.0):
                tile.box(s * span * 0.194, 1.662, 0.088, 0.042, 0.685, 0.024, q.steel)
        elif mark == "reed":
            for j in (-1, 0, 1):
                p = tile.moved(x=j * span * 0.26, y=1.722, yaw=7.0 * j)
                p.box(0.0, 0.0, 0.061, 0.158, 1.087, 0.031, q.timber, cut=0.056)
                p.box(0.0, 0.269, 0.078, 0.072, 0.414, 0.031, q.brass)
        elif mark == "tier":
            a = tile.moved(y=1.8, side=(-1.0 if i + 0.5 > count * 0.5 else 1.0))
            o = span * 0.5 - 0.199
            v = [(-o, -0.497, 0.057), (-0.247, -0.497, 0.057), (0.069, -0.193, 0.057), (o, -0.193, 0.057)]
            metal.bend(a, v, 0.043, 0.073, q.bronze, along=(0.0, 0.0, 1.0))
            a.box(0.016, 0.434, 0.063, span - 0.422, 0.055, 0.037, q.brass)
        elif mark == "court":
            a = tile.moved(y=1.789)
            a.rim(0.0, 0.0, 0.046, span - 0.43, 1.38, 0.04, 0.218, 0.032, q.brass, 3)
            for s in (-1.0, 1.0):
                a.box(s * (0.5 * span - 0.454), 0.0, 0.062, 0.031, 0.853, 0.024, q.bronze)
        elif mark == "rail":
            a = tile.moved(y=1.786)
            for s in (-1.0, 1.0):
                v = [
                    (s * (span * 0.5 - 0.181), -0.771, 0.053),
                    (s * (span * 0.5 - 0.181), -0.047, 0.053),
                    (s * (span * 0.5 - 0.413), 0.219, 0.053),
                    (s * (span * 0.5 - 0.413), 0.781, 0.053),
                ]
                metal.bend(a, v, 0.069, 0.078, q.bronze, along=(0.0, 0.0, 1.0))
            a.box(0.011, 0.514, 0.061, span - 1.184, 0.047, 0.046, q.brass)
        else:
            u = tile.moved(y=2.41, side=-1.0 if i + 0.5 > count * 0.5 else 1.0)
            u.box(-0.148, 0.0, 0.062, span - 0.57, 0.069, 0.024, q.bronze)
            u.beam(
                (span * 0.5 - 0.438, 0.0, 0.062), (span * 0.5 - 0.202, -0.243, 0.062), 0.067, q.bronze, 0.019
            )
            for t in (-1.0, 1.0):
                roundel(tile, (span * 0.5 - 0.167) * t, 1.092, 0.058, 0.035)
    rail(q, 0.0, 0.856, 0.018, width + 0.042, q.brass)
    rail(q, 0.0, 2.732, 0.014, width + 0.084, q.brass)


def drape(q, width, low, high, tint, bars, *, reach=0.20):
    """Rear cold-air return, hung on double end rails behind the upper layers."""
    height = high - low
    cy = (high + low) * 0.5
    q.box(0.0, cy, 0.015, width, height, 0.056, tint, cut=0.154)
    for s in (-1.0, 1.0):
        q.box(s * (0.5 * width - 0.13), cy, 0.083, 0.218, height - 0.039, 0.143, q.bronze, cut=0.075)
        q.box(s * (0.5 * width - 0.26), cy, 0.054, 0.066, height - 0.092, 0.061, q.brass)
        q.box(0.0, cy + s * (height * 0.5 - 0.057), 0.093, width - 0.322, 0.108, 0.172, q.slate)
    for i in range(bars):
        x = (i - 0.5 * (bars - 1)) * (width - 1.17) / (bars - 1)
        q.box(x, cy, reach * 0.5, 0.073, height - 0.156, reach, q.graphite)
        q.box(x, cy, reach - 0.007, 0.078, height - 0.162, 0.038, q.steel if i % 3 == 0 else q.slate)


def pod(q, x, y, z, width, height, depth, trim, tint):
    v = q.moved(x, y, z)
    outer = min(0.349, width * 0.225, height * 0.22)
    v.taper(
        0.0, 0.0, 0.0, width, height, outer, ((0.0, 0.103), (0.14 * depth, 0.0), (depth, 0.026)), trim, n=3
    )
    v.box(0.0, 0.0, depth, width - 0.223, height - 0.221, 0.046, tint, cut=outer * 0.59, segments=3)
    return v.moved(z=depth + 0.017)


def slats(q, width, height, count, finish, *, throw=0.145, slope=0.056):
    """A louvre with a visible leading return and an open throat."""
    pitch = height / count
    for i in range(count):
        y = (i - (count - 1) * 0.5) * pitch
        u = q.section(y=y)
        metal.plate(
            u,
            ((0.0, -0.007), (0.045, -0.007), (0.043 - slope, throw), (-slope, throw)),
            -width * 0.5,
            width * 0.5,
            finish,
        )
