"""Roof trades above the tower's two air intakes and four hot exhausts.

Use the outboard strips of the 93.30 m roof plate only. Keep the original
hatches, pipe, rails and exhaust mouths free, including their approach.
The roof silhouette stays below the four original hot caps.
"""

from __future__ import annotations

from math import cos, sin, pi

from . import millwork


def gallery(p, x, width, seed, paint):
    """Weather enclosure below a roof truss, with an accessible service edge behind."""
    q = p.moved(x)
    q.box(0.0, -2.14, 1.947, width, 3.441, 3.641, p.slate, True, cut=0.293)
    count = round(width / 5.437)
    pitch = (width - 0.637) / count
    for j in range(count):
        mid = (j - (count - 1) * 0.5) * pitch
        millwork.room(q, mid, 1.924, pitch - 0.127, 2.85, 4.057, seed + 5 * j)
    q.box(0.0, -2.321, 3.607, width + 0.149, 3.995, 0.382, p.graphite, True, cut=0.349)
    q.box(0.0, -4.248, 3.593, width - 0.507, 0.278, 0.212, paint)
    q.box(0.0, -2.228, 0.372, width + 0.136, 3.838, 0.45, p.graphite, True, cut=0.23)


def northlight(p, paint, seed):
    """Five steep north lights, with a silver wash edge and dark solar backing."""
    gallery(p, -3.712, 29.94, seed, paint)
    for i in range(5):
        q = p.moved(-15.685 + 5.986 * i)
        slope = [(-2.916, 3.68), (2.913, 3.68), (2.913, 4.059), (-2.287, 7.004)]
        shell = q.elevation()
        shell.loft([[(x, z, r) for x, z in slope] for r in (0.42, 4.059)], p.graphite, True)
        # Real awning facets in the sloping elevation.
        for r in (0.42, 4.091):
            shell.beam((-2.42, 6.982, r), (2.996, 3.992, r), 0.214, paint)
            shell.beam((-2.916, 3.72, r), (-2.312, 7.03, r), 0.171, p.trim)
        for r in (1.028, 2.219, 3.407):
            shell.beam((-2.31, 7.074, r), (2.981, 4.103, r), 1.133, p.cobalt, depth=0.175)
        q.box(-2.252, -2.245, 7.026, 0.34, 4.194, 0.211, p.steel)
    for i in range(2):
        q = p.moved(14.778, -1.138 - 2.001 * i)
        q.box(0.0, 0.0, 1.067, 5.581, 1.41, 1.882, p.trim, True, cut=0.173)
        q.box(0.0, -0.076, 2.033, 5.261, 1.637, 0.193, paint, cut=0.176)
        millwork.cowl(q, 0.0, 1.066, 5.226, 1.541, 0.826, p.graphite)


def traverse(p, paint):
    """A compact two-rail goods gantry. The end rig is tied off on a loading frame."""
    for x in (-16.36, 12.373):
        for y in (-0.79, -3.953):
            q = p.moved(x, y)
            q.box(0.0, 0.0, 0.629, 2.564, 1.151, 1.016, p.slate, True, cut=0.236)
            for hand in (-1, 1):
                q.beam(
                    (hand * 0.994, 0.0, 0.972), (hand * 0.478, 0.0, 8.211), 0.526, paint, solid=True
                )
            for j in range(3):
                q.box(0.0, 0.0, 1.79 + j * 2.37, 1.862 - 0.254 * j, 0.465, 0.288, p.trim)
        p.box(x, -2.385, 7.965, 2.104, 4.193, 0.683, p.trim, True)
    for y in (-0.847, -3.956):
        for z in (8.331, 9.802):
            p.box(0.0, y, z, 37.219, 0.518, 0.414, p.slate, True)
        for i in range(16):
            x = (i - 8) * 2.25
            a, b = (8.34, 9.778) if i % 2 else (9.778, 8.34)
            p.beam((x, y, a), (x + 2.25, y, b), 0.211, paint, solid=i in (0, 7, 15))
    for x in (-16.0, 12.0, 0.0, -10.0):
        p.box(x, -2.388, 8.359, 0.32, 3.116, 0.497, p.trim)
    p.box(3.0, -2.381, 8.284, 4.076, 4.172, 1.013, p.orange, True, cut=0.201)
    p.box(3.0, -2.352, 1.764, 7.321, 3.236, 3.245, p.darkport, True, cut=0.525)
    for x in (1.932, 4.07):
        for y in (-1.144, -3.566):
            p.beam((x, y, 3.22), (x, y, 7.98), 0.132, p.steel, n=6)
    for i in range(3):
        p.box(1.0 + i * 2.0, -2.352, 2.835, 0.228, 3.327, 1.308, paint)
    millwork.rail(p, -7.52, 0.157, 13.18, 4.264, paint)
    millwork.grow(p, -9.351, -3.593, 0.131, 5.118, 58)


def vessel(p, x, r, top, paint, *, cool=False):
    """Pressurised vessel inside an access collar with a segmented cap."""
    q = p.moved(x, -2.397)
    stem = top - (0.66 * r)
    q.drum(0.0, 0.0, stem * 0.5, r, r, stem, p.darkport if cool else p.slate, n=20, solid=True)
    q.lathe(
        [(stem - 0.11, r), (stem + 0.123, r), (stem + 0.438 * r, 0.653 * r), (top, 0.227 * r)],
        p.trim,
        n=20,
    )
    for i, z in enumerate((0.681, stem * 0.58, stem - 0.133)):
        q.ring(
            0.0,
            0.0,
            z,
            r + 0.145,
            r + 0.145,
            0.22,
            0.325,
            p.graphite if i == 0 else paint,
            segments=20,
        )
    for side in (-1, 1):
        q.drum(side * r * 0.732, -r * 0.741, stem * 0.5, 0.123, 0.123, stem, p.steel, n=8)
    q.box(0.0, -r + 0.036, stem * 0.472, 0.489, 0.241, stem * 0.64, p.graphite)
    q.box(0.0, -r - 0.083, stem * 0.413, 0.121, 0.082, stem * 0.417, p.warm)
    q.drum(0.0, 0.0, top + 0.103, 0.42, 0.42, 0.32, p.bronze, n=12)


def battery(p, paint, cool=False):
    """Paired return manifold, between the cylinders and the service path."""
    bank = (
        [-15.0, -10.0, -5.0, 5.0, 10.0, 15.0] if cool else [-15.0, -9.756, -4.512, 1.5, 6.742, 11.984]
    )
    sizes = (
        (5.62, 6.94, 7.33, 7.33, 6.94, 5.62) if cool else (4.183, 5.314, 7.634, 6.62, 4.783, 4.122)
    )
    for i, (x, level) in enumerate(zip(bank, sizes)):
        vessel(p, x, 1.743 if cool else 1.537, level, paint, cool=cool)
        p.cable(
            [
                (x, -2.397, level + 0.078),
                (x, -2.397, level + 0.681),
                (x, -2.219, level + 0.992),
                (x, -0.912, level + 0.992),
                (x, -0.493, level + 0.592),
                (x, -0.493, 1.003),
            ],
            0.47,
            p.steel,
            n=8,
        )
    p.beam((min(bank) - 0.791, -0.49, 1.183), (max(bank) + 0.794, -0.49, 1.183), 0.831, paint, n=12)
    if cool:
        millwork.grow(p, 0.0, -3.92, 0.137, 4.322, 11)
        millwork.rail(p, 0.0, 0.152, 5.52, 4.361, p.steel)
    else:
        millwork.cowl(p, 16.381, 1.412, 3.751, 2.717, 3.874, p.steel, n=6)
        p.box(16.381, -1.933, 1.501, 4.021, 3.672, 2.736, p.graphite, True, cut=0.371)


def sunroom(p, paint):
    """Ribbed glass growing rooms, a warm header and an exterior rain garden."""
    for i in range(3):
        q = p.moved(x=(i - 1) * 12.307)
        gallery(q, 0.0, 11.776, 3 + 7 * i, paint)
        outline = [
            (5.724 * cos(j * pi / 12.0), 3.647 + 3.963 * sin(j * pi / 12.0)) for j in range(13)
        ]
        section = q.elevation()
        section.loft([[(x, z, d) for x, z in outline] for d in (0.482, 3.975)], p.cobalt, True)
        for d in (0.475, 1.924, 3.962):
            section.cable([(x, z, d) for x, z in outline], 0.297, p.hull, n=6)
        for j, (x, z) in enumerate(outline[1:12]):
            section.beam((x, z, 0.273), (x, z, 4.226), 0.171, p.slate)
            if j % 2:
                section.beam((x, 3.693, 3.986), (x, z, 3.986), 0.132, p.blue)
        q.box(0.0, -4.213, 0.259, 11.621, 0.676, 0.216, p.trim, True)
        millwork.grow(q, 0.0, -4.237, 0.344, 11.088, i)
        section.beam((-5.644, 4.133, 4.053), (5.644, 4.133, 4.053), 0.158, p.brass)


def build(p, style, paint):
    for side in (0, 1):
        q = p.moved(z=93.301, yaw=180.0 * side).moved(y=-13.084)
        q.box(0.0, -2.411, 0.058, 38.473, 4.491, 0.192, p.slate, True, cut=0.571)
        if style == "loom":
            traverse(q, paint) if not side else northlight(q, p.oxide, 13)
        elif style == "kiln":
            battery(q, paint) if not side else northlight(q, paint, 4)
        else:
            sunroom(q, paint) if not side else battery(q, p.blue, True)
        # Both end faces give the old rooftop walk a full-height rail.
        millwork.rail(q.moved(yaw=90.0).moved(x=13.084), 0.0, 0.002, 24.2, 22.611, paint)
