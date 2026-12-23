"""Starport pneumatic post. Twin carrier stacks diverge into swept transfer rails."""

from .details import disc, toggle, tube, vent
from .racks import back, bench, flank


def capsule(q, r, h, skin, edge, light, n=12):
    q.lathe(
        [
            (-0.003, 0.668 * r),
            (0.048 * h, 0.894 * r),
            (0.127 * h, r),
            (0.895 * h, r),
            (0.96 * h, 0.89 * r),
            (h, 0.642 * r),
        ],
        skin,
        n,
    )
    q.box(0.0, -0.977 * r, 0.498 * h, r * 1.26, 0.139 * r, 0.561 * h, q.graphite, cut=0.04 * r)
    q.box(0.0, -1.042 * r, 0.515 * h, 0.43 * r, 0.067 * r, 0.48 * h, edge, cut=0.023 * r)
    for z in (0.152, 0.844):
        q.drum(0.0, 0.0, z * h, 1.061 * r, 1.061 * r, 0.085 * h, edge, n)
        q.drum(0.0, 0.0, (z - 0.054) * h, 1.018 * r, 1.018 * r, 0.027 * h, light, n)
    disc(q.moved(z=h * 0.998), r * 0.429, 0.041 * h, q.steel, n)


def machine(r):
    p = r.case
    for sign in (-1.0, 1.0):
        f = p.moved(sign * 0.342)
        f.drum(0.0, 0.0, 0.101, 0.281, 0.281, 0.237, r.top, 16)
        f.drum(0.0, 0.0, 0.227, 0.294, 0.294, 0.073, r.frame, 16)
        f.drum(0.0, 0.0, 0.263, 0.249, 0.249, 0.041, p.graphite, 16)
        for x, y in ((0.232, 0.061), (-0.232, 0.061), (0.094, 0.222), (-0.094, 0.222)):
            f.drum(x, y, 0.816, 0.032, 0.032, 1.183, p.steel, 8)
        for z in (0.412, 1.173):
            f.ring(0.0, 0.0, z, 0.268, 0.268, 0.048, 0.052, p.graphite)
        f.solid(0.0, 0.0, 0.841, 0.506, 0.5, 1.688, cut=0.113)
        advance = 0.12 if sign > 0.0 else 0.479
        f.drum(0.0, 0.0, 0.247 + advance * 0.5, 0.083, 0.083, advance + 0.018, p.tire)
        f.drum(0.0, 0.0, 0.244 + advance, 0.21, 0.21, 0.073, r.trim)
        capsule(f.moved(z=0.278 + advance), 0.178, 0.52, r.frame if sign < 0 else p.red, r.trim, r.tube, 16)
        f.drum(0.0, 0.0, 1.381, 0.279, 0.279, 0.247, r.frame, 16)
        f.drum(0.0, 0.0, 1.327, 0.288, 0.288, 0.037, r.trim, 16)
        f.drum(0.0, 0.0, 1.496, 0.243, 0.243, 0.089, p.graphite, 16)
        face = f.elevation(0.0, -0.26, 1.415)
        face.box(0.0, 0.0, 0.0, 0.295, 0.11, 0.056, p.tire, cut=0.036)
        for i in range(4):
            face.box((i - 1.5) * 0.056, 0.0, 0.029, 0.031, 0.059, 0.012, r.tube if (i + sign) % 3 else r.lens)
        # The pneumatic turn lifts behind the head of the illuminated hatch.
        f.cable(
            [
                (0.0, 0.0, 1.49),
                (0.0, 0.0, 1.536),
                (0.0, 0.056, 1.637),
                (0.0, 0.178, 1.698),
                (0.0, 0.335, 1.768),
                (0.0, 0.443, 1.862),
                (0.0, 0.534, 2.079),
                (0.0, 0.534, 3.143),
            ],
            0.284,
            p.steel,
            14,
        )
        for y, z in ((0.534, 2.31), (0.534, 2.913)):
            f.drum(0.0, y, z, 0.189, 0.189, 0.147, r.frame, 12)
            f.drum(0.0, y, z + 0.055, 0.198, 0.198, 0.047, r.trim, 12)
    p.box(0.0, -0.306, 0.193, 1.333, 0.137, 0.331, p.tire, cut=0.051)
    f = p.elevation(0.0, -0.372, 0.194)
    vent(f, 0.697, 0.199, 4, r.frame, p.steel)
    for s in (-1.0, 1.0):
        toggle(f.moved(s * 0.523), 0.082, p.steel, r.tube if s < 0.0 else r.lens)


def fit(r):
    machine(r)
    q = r.mark
    for i in range(3):
        arc = q.moved((i - 1) * 0.124)
        tube(arc, ((-0.036, -0.073), (0.013, 0.0), (-0.036, 0.073)), 0.029, r.tube, 0.009)
    # Removable delivery carriers on individual receiving cups.
    b = bench(r, height=0.744, depth=0.831, bays=4)
    for i in range(4):
        for j in range(2):
            q = b.moved((i - 1.5) * 0.389, (j - 0.5) * 0.379)
            q.drum(0.0, 0.0, 0.023, 0.173, 0.173, 0.062, b.tire, 11)
            if (i + 3 * j) % 5:
                capsule(
                    q.moved(z=0.046),
                    0.139,
                    0.417 + 0.147 * j,
                    r.frame if (i + j) % 3 else r.top,
                    r.trim,
                    r.lens,
                )
    q = flank(r, z=2.307)
    q.plate(1.864, 1.797, 0.23, r.frame, 0.114)
    for x in range(3):
        for y in range(4):
            f = q.moved((x - 1) * 0.543, (y - 1.5) * 0.387, 0.223)
            f.plate(0.502, 0.363, 0.047, b.graphite, 0.052)
            f.box(-0.052, 0.0, 0.045, 0.299, 0.271, 0.031, r.top, cut=0.031)
            f.box(-0.078, 0.082, 0.065, 0.135, 0.026, 0.018, b.steel)
            f.box(-0.037, -0.086, 0.069, 0.216, 0.019, 0.024, r.trim)
            toggle(f.moved(0.17, -0.036, 0.043), 0.044, b.steel, r.tube if y % 2 else r.lens)
    f = flank(r, False, z=1.857)
    f.plate(1.799, 1.324, 0.101, b.tire, 0.102)
    for i in range(5):
        q = f.moved(y=(i - 2) * 0.231, z=0.095)
        q.box(0.0, 0.0, 0.037, 1.588, 0.176, 0.119, r.frame, cut=0.035)
        for x in (-0.693, 0.693):
            q.box(x, 0.0, 0.091, 0.071, 0.166, 0.051, b.steel)
        q.box(-0.323, 0.0, 0.099, 0.397, 0.022, 0.021, r.lens if i == 1 else b.steel)
        q.box(0.472, 0.0, 0.102, 0.154, 0.047, 0.011, r.trim)
    f = back(r, z=2.834)
    for x in range(6):
        p = f.moved((x - 2.5) * 0.528)
        p.plate(0.514, 1.187, 0.208, r.frame, 0.062)
        for i in range(4):
            q = p.moved(y=(i - 1.5) * 0.264, z=0.197)
            q.plate(0.442, 0.231, 0.074, b.graphite, 0.032, n=1)
            q.box(-0.142, 0.016, 0.07, 0.032, 0.084, 0.021, r.trim)
            q.box(0.091, -0.032, 0.069, 0.122, 0.024, 0.018, r.tube if (i + x) % 5 == 0 else r.top)
    # Printed route channels are physical inlaid filaments with five bodies
    # changing in a single thin wall bay, away from the worker's shoulders.
    for i in range(5):
        z = (i - 2) * 0.171
        q = r.inlay.moved(y=z)
        tube(
            q,
            ((-0.785, 0.0), (-0.252, 0.0), (-0.101, 0.091), (0.547, 0.091), (0.663, 0.0), (0.812, 0.0)),
            0.017,
            r.trim if i % 3 else r.tube,
            0.005,
            6,
        )
        for x in (-0.779, 0.807):
            disc(q.moved(x), 0.039, 0.016, r.top, 8)
    capsule(r.bar, 0.071, 0.197, r.frame, r.trim, r.tube)
