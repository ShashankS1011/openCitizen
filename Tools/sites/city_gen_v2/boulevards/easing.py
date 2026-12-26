"""Ease narrow uphill corners shared by two crossing shoulders.

Near a short acute turn the two offset corners may be a few centimetres
apart despite a substantial drop between the junctions. The last pavement
triangle can then be too steep to stand on. Redistribute that change equally
across both approaches while leaving the carriageway and every XY intact.
"""

from __future__ import annotations

from math import copysign, dist


def ease(network):
    # Link the two half-roads sharing each outer seam by the same tuple,
    # just as the mitre solver does. Never average over different z-levels.
    adjustments = {}
    for road in network.edges.values():
        first, p = road.start
        last, q = road.end
        if road.chainage(last) - road.chainage(first) < 0.20:
            continue
        if road.chainage(q) <= road.chainage(p):
            continue
        run = dist(p[:2], q[:2])
        drop = q[2] - p[2]
        # Beyond a normal kerb return, leave the authored stairs, raised
        # islands and retaining walls in place. Only ease the small creases.
        if not (0.001 < run < 0.72 and 0.90 * run < abs(drop) <= 0.30):
            continue
        move = (drop - copysign(0.18 * run, drop)) * 0.5
        for seam, delta in ((road.start, move), (road.end, -move)):
            inner, (x, y, z) = seam
            if seam in adjustments:
                raise ValueError("Shared shoulder belongs to two folded corners")
            adjustments[seam] = (inner, (x, y, z + delta))
    for road in network.edges.values():
        road.start = adjustments.get(road.start, road.start)
        road.end = adjustments.get(road.end, road.end)
    return adjustments
