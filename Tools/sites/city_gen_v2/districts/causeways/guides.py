"""Recess covers, luminous lane studs and expansion joints over the four spans."""

from __future__ import annotations

from math import dist

from ...street_plating import _Sheet
from ...street_surface import lerp


def tracks(lane, m, signal):
    span = lane.length
    n = max(2, round((span - 7.0) / 8.28))
    pitch = (span - 7.0) / n

    def stroke(y, width, mat, z=0.014):
        lane.panel(3.45 / span, 1.0 - 3.45 / span, y - width * 0.5, y + width * 0.5, mat, z)

    # Interlocked induction strips, leading into the two-way joint.
    stroke(0.522, 1.04, m.graphite)
    stroke(0.951, 0.163, m.armour, 0.020)
    stroke(1.103, 0.038, m.bronze, 0.018)
    stroke(0.225, 0.162, m.tire, 0.019)
    for v in (3.21, 7.943):
        stroke(v, 0.763, m.slate)
        stroke(v + 0.271, 0.116, m.steel, 0.018)
        stroke(v - 0.304, 0.096, m.graphite, 0.018)
        stroke(v - 0.037, 0.214, m.tire, 0.018)
    stroke(5.574, 0.048, m.graphite)
    for i in range(n):
        x = 3.5 + (i + 0.5) * pitch
        a = x - 0.5 * pitch
        lane.plate(x, 0.57, pitch - 0.228, 0.49, 0.123, m.trim, 0.022)
        lane.plate(x, 0.57, pitch - 1.523, 0.254, 0.112, m.tire, 0.026)
        lane.plate(x + 0.14 * pitch, 0.55, 1.582, 0.135, 0.046, signal, 0.03)
        lane.plate(x - 0.28 * pitch, 0.545, 0.182, 0.137, 0.051, m.steel, 0.03)
        for v in (3.21, 7.943):
            lane.plate(a + 0.437, v - 0.033, 0.819, 0.341, 0.084, m.graphite, 0.022)
            lane.plate(a + 0.328, v - 0.039, 0.232, 0.094, 0.034, signal, 0.027)
            for j in range(3):
                lane.panel(
                    (x + j * 0.245) / span,
                    (x + j * 0.245 + 0.154) / span,
                    v - 0.147,
                    v + 0.055,
                    m.steel,
                    0.024,
                )
        lane.plate(x, 5.574, 1.673, 0.125, 0.052, m.steel, 0.022)
        # From low altitude the seams should read as actual span joints.
        if i == 0 or i % 3:
            continue
        for lo, hi in ((1.16, 2.84), (3.58, 7.55), (8.35, 10.112)):
            for dx, thick, coat in ((-0.075, 0.028, m.tire), (0.0, 0.093, m.trim), (0.08, 0.028, m.tire)):
                lane.panel((a + dx - thick / 2) / span, (a + dx + thick / 2) / span, lo, hi, coat, 0.023)


def path(side, m, signal, skip=None):
    # This is the original top surface triangulation, including the shear
    # beside the rail pylon. Leave the inner tactile strip and exit ramp clear.
    if not side.upright:
        return
    n = max(2, round((side.length - 4.0) / 5.46))
    stride = (side.length - 4.0) / n
    for low, high, slot in (
        (0.392, 0.454, m.steel),
        (0.454, 0.672, m.graphite),
        (0.672, 0.701, m.bronze),
        (2.993, 3.037, m.cobalt),
        (3.041, 3.16, m.steel),
    ):
        spans = [(2.0, side.length - 2.0)]
        if skip:
            spans = [(2.0, skip[0]), (skip[1], side.length - 2.0)]
        for a, b in spans:
            side.panel(a / side.length, b / side.length, low, high, slot, 0.012)
    for j in range(n):
        x = 2.0 + (j + 0.5) * stride
        if skip and skip[0] - 0.5 * stride < x < skip[1] + 0.5 * stride:
            continue
        side.plate(x, 0.573, stride - 0.817, 0.122, 0.058, m.slate, 0.019)
        side.plate(x - 0.26 * stride, 0.573, 0.913, 0.078, 0.033, signal, 0.023)
        if j % 3 == 1:
            side.plate(x, 2.651, 1.217, 0.589, 0.068, m.graphite, 0.014)
            side.plate(x, 2.651, 1.149, 0.535, 0.082, m.slate, 0.017)
            for hand in (-1.0, 1.0):
                side.plate(x + 0.419 * hand, 2.65, 0.048, 0.304, 0.021, m.steel, 0.021)
        side.plate(x + 0.29 * stride, 3.10, 0.416, 0.091, 0.032, m.graphite, 0.021)


def bands(m, river):
    left = river.halves[0]
    mid = river.length * 0.5
    signal = m.honey if river.theme in ("arch", "siding") else m.arc

    def point(p):
        return (
            left.chainage(p) - mid,
            (p[1] - left.a[1]) * left.dx - (p[0] - left.a[0]) * left.dy,
            p[2] - left.a[2],
        )

    for arm in river.halves:
        start, end = arm.start[0], arm.end[0]

        def middle(p):
            return lerp(arm.a, arm.b, max(0.0, min(1.0, arm.chainage(p) / arm.length)))

        lane = tuple(map(point, (middle(start), middle(end), end, start)))
        edge = tuple(map(point, (arm.curb(0.0), arm.curb(1.0), arm.outside(1.0), arm.outside(0.0))))
        if dist(lane[0], lane[1]) < 30.0:
            raise ValueError("Missing bridge deck")
        road = _Sheet(m.mesh, lane, arm.road)
        if not road.upright:
            raise ValueError("Inverted lane")
        tracks(road, m, signal)
        skip = None
        if arm is left and river.theme == "siding":
            # Return the two lines before they meet the skew rail column.
            origin = left.chainage(arm.curb(0.0))
            skip = (109.0 - origin, 119.0 - origin)
        path(_Sheet(m.mesh, edge, arm.pavement), m, signal, skip)
