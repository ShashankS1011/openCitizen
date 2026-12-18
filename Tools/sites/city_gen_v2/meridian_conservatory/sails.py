"""Individual support and collector plans for six civic gardens."""

from __future__ import annotations
from .foil import vane


def manta(g):
    return (
        vane(
            g,
            [
                (3.65, 3.24, 3.12, 0.23, -0.09, 0.064),
                (2.19, 2.06, 4.26, 2.18, 0.41, 0.51),
                (-1.73, 1.82, 2.76, 2.29, -0.42, 0.7),
                (-3.7, 1.41, 4.62, 0.14, 0.0, 0.037),
            ],
            10,
            gauge=0.92,
        ),
    )


def tide(g):
    return (
        vane(
            g,
            [
                (-3.6, -2.02, 4.92, 0.127, 0.0, 0.05),
                (-2.72, 2.9, 2.91, 1.696, 0.341, 0.292),
                (1.45, 2.47, 4.57, 1.85, 0.312, 0.401),
                (3.6, 2.42, 3.59, 0.248, -0.06, 0.07),
            ],
            12,
            gauge=1.0,
        ),
    )


def iris(g):
    return (
        vane(
            g,
            [
                (1.12, 1.12, 4.24, 0.33, -0.024, 0.018),
                (2.31, 2.98, 5.23, 2.77, 0.414, 0.851),
                (4.18, 4.55, 4.71, 3.26, -0.216, 1.33),
                (6.64, 6.58, 6.95, 0.29, 0.0, 0.068),
            ],
            11,
            gauge=1.21,
        ),
        vane(
            g,
            [
                (0.0, 1.41, 3.62, 0.182, 0.014, 0.037),
                (0.24, 2.26, 4.03, 1.757, 0.112, 0.34),
                (0.263, 4.72, 3.41, 1.653, -0.23, 0.54),
                (-0.028, 6.78, 5.51, 0.139, 0.0, 0.032),
            ],
            8,
            gauge=0.877,
            secondary=True,
            drop=1.44,
            warm=False,
        ),
    )


def gyre(g):
    return (
        vane(
            g,
            [
                (0.64, 1.64, 4.02, 0.329, -0.014, 0.092),
                (3.17, 4.73, 4.37, 2.52, -0.36, 0.92),
                (6.08, 3.17, 5.49, 2.14, -1.376, 1.312),
                (5.88, -1.18, 7.28, 0.197, -0.013, 0.052),
            ],
            13,
            gauge=1.23,
        ),
    )


def regatta(g):
    return (
        vane(
            g,
            [
                (-10.48, 4.68, 5.26, 1.076, -0.23, 0.325),
                (-6.3, 4.62, 7.74, 4.07, 0.916, 1.71),
                (4.89, 3.42, 3.82, 4.71, -1.06, 0.827),
                (10.58, 2.04, 8.72, 0.29, 0.0, 0.136),
            ],
            22,
            gauge=1.57,
        ),
        vane(
            g,
            [
                (10.22, 6.71, 4.94, 0.44, 0.05, 0.12),
                (6.17, 5.87, 3.81, 2.104, 0.39, 0.62),
                (-4.55, 6.04, 3.87, 1.32, 0.229, 0.54),
                (-9.42, 7.16, 4.92, 0.19, 0.0, 0.087),
            ],
            19,
            gauge=1.2,
            drop=3.78,
            secondary=True,
            warm=True,
        ),
    )


def aurora(g):
    return (
        vane(
            g,
            [
                (1.58, 1.52, 5.11, 0.327, -0.059, 0.086),
                (4.84, 4.83, 4.49, 3.871, 0.53, 1.221),
                (7.15, 4.76, 5.42, 3.51, -0.94, 1.35),
                (10.48, 6.89, 9.32, 0.19, 0.0, 0.044),
            ],
            15,
            gauge=1.33,
        ),
        vane(
            g,
            [
                (2.24, 0.07, 4.51, 0.17, 0.025, 0.063),
                (3.78, -0.021, 3.62, 1.952, 0.054, 0.737),
                (7.34, 0.25, 4.98, 1.82, 0.326, 0.513),
                (10.63, 0.09, 6.18, 0.31, 0.0, 0.034),
            ],
            11,
            gauge=1.0,
            drop=3.14,
            secondary=True,
            warm=False,
        ),
    )


def layout(g):
    # Tuples give the vane, spin about the square and reflection at lot centre.
    design = {"manta": manta, "tide": tide, "iris": iris, "gyre": gyre, "regatta": regatta, "aurora": aurora}
    foils = design[g.family](g)
    for k in range(4) if g.width == 14 else range(0, 4, 2):
        yield from ((f, k * 90, False) for f in foils)
        if g.family == "aurora":
            yield foils[0], k * 90, True


def build(p, g):
    from . import stem, oculus, lamps

    vanes = list(layout(g))
    stem.support(p, g, vanes)
    lamps.build(p, g)
    oculus.inlay(p, g)
    oculus.build(p, g, vanes)
    for f, yaw, flip in vanes:
        q = p.place(yaw=yaw, mirror=flip)
        f.build(q)
        stem.keel(q, f)
