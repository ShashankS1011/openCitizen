"""Folded corner covers and the rear flushing gallery, in the host frame."""

from __future__ import annotations
from .craft import face, plate, flood


def quoin(m, p, front):
    """Wrap the 350 mm chamfered portal piers and the square rear corners."""
    # The carrier returns over both skins. At the rear it laps under the
    # nearest frame, at the loading mouth it meets the edge of the lintel.
    x = 11.862 if front else 12.124
    face(
        m,
        [(x, 22.049), (13.353, 22.049), (13.353, 22.682), (12.704, 23.331), (x + 0.176, 23.331), (x, 23.155)],
        3.359,
        16.815,
        m.graphite,
    )
    q = m.moved(13.0285, 23.0065, yaw=135.0).elevation()
    q.box(0.0, 9.873, 0.056, 0.876, 12.817, 0.139, p.casing, cut=0.128)
    q.box(0.0, 9.783, 0.107, 0.558, 11.381, 0.149, m.tire, cut=0.074)
    for side in (-1.0, 1.0):
        q.beam((0.144 * side, 4.148, 0.159), (0.144 * side, 15.537, 0.159), 0.189, p.trim, n=8)
    for i, z in enumerate((4.03, 5.58, 10.927, 13.428, 15.69)):
        plate(q, 0.0, z, 0.977, 0.892 if i % 2 == 0 else 0.397, 0.117, 0.056, 0.249, p.wall)
        q.box(0.0, z, 0.244, 0.687, 0.137, 0.061, p.rib, cut=0.036)
    q.box(0.0, 7.723, 0.177, 0.481, 2.987, 0.147, p.casing, cut=0.084)
    q.box(0.0, 7.723, 0.264, 0.082, 2.711, 0.054, p.light)
    # A shallow sacrificial toe cover within the old building outline.
    if front:
        face(
            m, [(12.019, 21.659), (13.054, 21.659), (13.054, 22.643), (12.019, 22.643)], 0.37, 3.373, p.casing
        )
        face(
            m,
            [(12.021, 22.457), (12.563, 22.457), (12.563, 22.637), (12.248, 22.952), (12.021, 22.952)],
            0.371,
            3.371,
            p.casing,
        )
        a = m.section(13.053, 22.146)
    else:
        face(m, [(12.019, 21.659), (13.054, 21.659), (13.054, 23.04), (12.019, 23.04)], 0.37, 3.373, p.casing)
        a = m.moved(12.552, 23.039, yaw=180.0).elevation()
    for z in (0.67, 2.826):
        a.box(0.0, z, 0.004, 0.768, 0.219, 0.024, m.graphite)
        a.box(0.0, z, 0.017, 0.556, 0.078, 0.011, p.trim)


def header(q, p):
    """Paired suction and return pipes bank down into the rear service bay."""
    for side in (-1.0, 1.0):
        f = q.moved(side=side)
        # The existing inner airlock occupies the centre of this bay.
        # Keep the full width of its frame clear, including at foot level.
        f.box(2.903, 1.852, 0.003, 2.008, 2.979, 0.048, q.graphite)
        f.box(2.996, 1.911, 0.023, 1.633, 2.396, 0.024, p.wall, cut=0.119)
        for x in (2.146, 3.638):
            f.box(x, 1.827, 0.036, 0.118, 2.723, 0.031, p.trim)
        for y in (0.849, 2.576):
            f.box(2.907, y, 0.036, 1.356, 0.188, 0.028, p.casing)
        for i, mat in enumerate((p.stripe, p.trim)):
            x = 1.359 + i * 0.387
            z = 4.89 - i * 0.387
            f.cable(
                [
                    (x, 14.741, 0.404),
                    (x, z + 0.624, 0.404),
                    (x + 0.099, z + 0.313, 0.404),
                    (x + 0.375, z + 0.067, 0.404),
                    (x + 0.687, z, 0.404),
                    (4.128, z, 0.404),
                ],
                0.221,
                mat,
                n=8,
            )
        for z in (6.463, 9.614, 12.147, 13.862):
            f.box(1.549, z, 0.299, 0.913, 0.201, 0.457, p.wall, cut=0.073)
            f.box(1.549, z, 0.518, 0.483, 0.052, 0.038, p.rib)
        plate(f, 3.807, 4.651, 1.851, 2.369, 0.374, 0.091, 0.477, p.casing)
        for y in (4.244, 4.637, 5.03):
            f.box(3.807, y, 0.478, 1.016, 0.171, 0.087, q.tire, cut=0.081)
    plate(q, 0.0, 8.637, 2.298, 9.964, 0.364, 0.05, 0.419, q.graphite)
    for y in (6.207, 10.952):
        q.box(0.0, y, 0.417, 1.901, 4.579, 0.163, p.wall, cut=0.247)
        q.box(0.0, y + 0.21, 0.474, 0.318, 3.172, 0.083, p.rib, cut=0.072)
        q.box(0.0, y + 0.22, 0.507, 0.128, 2.819, 0.057, q.tire, cut=0.044)
        for x in (-0.472, 0.472):
            q.box(x, y - 0.3, 0.501, 0.069, 3.016, 0.06, p.trim)
    flood(q.moved(y=3.624, z=0.248), p)


def build(m, p, *, omit_corners=()):
    for end in (-1.0, 1.0):
        for side in (-1.0, 1.0):
            if (end, side) in omit_corners:
                continue
            q = m.moved(yaw=180.0 if end < 0.0 else 0.0, side=end * side)
            quoin(q, p, end > 0.0)
    header(m.moved(y=-23.0).elevation(), p)
