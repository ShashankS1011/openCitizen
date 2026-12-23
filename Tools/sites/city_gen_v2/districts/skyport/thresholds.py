"""A shallow walkable saddle between the chamfered apron and the new paving."""

from __future__ import annotations

from math import cos, sin, tau

from ...urban_blocks import kit
from .access import BLOCK, EDGE, access

KEY = "ub49_apron_threshold"
WIDTH = 3.80
RUN = 0.62
TOP = -0.044
BASE = -0.193
INBOARD = 28.0
PROFILES = ((KEY, EDGE, TOP, BASE), ("ub49_apron_inboard", INBOARD, 0.086, -0.045))
KEYS = frozenset(key for key, *_ in PROFILES)


def build(m, top, low):
    def height(y):
        return top + (low - top) * max(0.0, min(1.0, y / RUN))

    # The apron crown rolls away along an almost vertical 38 mm bevel.
    # Carry the full tread from the last flat above it to the first slab
    # below it. Only this continuous, closed profile is used for collision.
    def strip(x0, x1, y0, y1, coat, depth=0.0, solid=False):
        m.mesh.face(
            [(x, y, height(y) + depth) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))],
            coat,
            collide=solid,
        )

    r = WIDTH * 0.5
    rows = (-0.16, 0.0, RUN, RUN + 0.09)
    bottom = low - 0.052
    for y0, y1 in zip(rows, rows[1:]):
        strip(-r, r, y0, y1, m.deck, solid=True)
        m.mesh.face([(-r, y0, bottom), (-r, y1, bottom), (r, y1, bottom), (r, y0, bottom)], m.graphite)
        for sign in (-1, 1):
            x = r * sign
            a, b = (y0, y1) if sign > 0 else (y1, y0)
            m.mesh.face([(x, a, bottom), (x, b, bottom), (x, b, height(b)), (x, a, height(a))], m.graphite)
    for y, a in ((rows[0], -r), (rows[-1], r)):
        m.mesh.face([(a, y, bottom), (-a, y, bottom), (-a, y, height(y)), (a, y, height(y))], m.steel)

    # Two expansion joints, shallow non-slip machining and replaceable
    # marker cassettes. The deck itself stays flat across the full width.
    for y in (-0.12, -0.055, 0.645):
        strip(-r + 0.03, r - 0.03, y, y + 0.018, m.tire, 0.002)
    for i in range(8):
        y = 0.035 + 0.073 * i
        for x in (-1.56, -0.766, 0.028, 0.822):
            strip(x, x + 0.738, y, y + 0.018, m.slate, 0.002)
    for sign in (-1, 1):

        def panel(left, right, y0, y1, slot, h):
            lo, hi = sorted((sign * left, sign * right))
            strip(lo, hi, y0, y1, slot, h)

        panel(1.622, 1.877, 0.008, 0.612, m.graphite, 0.003)
        panel(1.65, 1.85, 0.021, 0.599, m.steel, 0.0045)
        for i in range(3):
            y = 0.112 + i * 0.15
            panel(1.686, 1.814, y, y + 0.098, m.tire, 0.006)
            panel(1.704, 1.796, y + 0.012, y + 0.086, m.amber, 0.0075)
        for y in (0.066, 0.554):
            for x in (1.686, 1.814):
                pts = [
                    (sign * x + 0.015 * cos(tau * i / 8.0), y + 0.015 * sin(tau * i / 8.0))
                    for i in range(8)
                ]
                m.mesh.face([(u, v, height(v) + 0.006) for u, v in pts], m.graphite, collide=False)


def placements(frame):
    return [
        [key, [*frame.world(e.x, y, 0.0), frame.axis.angle]]
        for key, y, _, _ in PROFILES
        for e in frame.exits
    ]


def stage(work, jobs):
    """Append two instanced parts to its owning block before packing the manifest."""
    frame = access(jobs)
    if frame is None:
        return dict(jobs=jobs, parts=[], placements=[])
    if any(key in KEYS for j in jobs for key, _ in j["placements"]):
        raise ValueError("Skyport thresholds already staged")
    parts = []
    for key, _, top, low in PROFILES:
        m = kit.studio()
        build(m, top, low)
        parts.append(kit.export(m, key, work / "meridian_works"))
    stamps = placements(frame)
    result = [dict(j, placements=[*j["placements"], *stamps]) if j["bid"] == BLOCK else j for j in jobs]
    return dict(jobs=result, parts=parts, placements=stamps)
