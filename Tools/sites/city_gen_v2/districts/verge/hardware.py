"""Civic joinery, flared planters and service fittings in local metres."""

from __future__ import annotations

from math import cos, sin, tau
from ...nightlane.metal import AMBER, COOL

FOOT = -0.042


def trough(q, w, d, h, body, *, cut=0.118, base=FOOT, trim=None, n=3):
    """Drain plinth, flared wall and rolled lip. Return the plant root height."""
    trim = q.brass if trim is None else trim
    skirt = min(0.05, d * 0.07)
    cut = min(cut, d * 0.465, w * 0.465)
    q.taper(0.0, 0.0, 0.0, w, d, cut, [(base, skirt), (0.1, skirt), (0.139, skirt + 0.026)], q.tire, n=n)
    q.taper(
        0.0,
        0.0,
        0.0,
        w,
        d,
        cut,
        [(0.108, skirt + 0.016), (0.169, skirt * 0.59), (h - 0.094, 0.012), (h - 0.061, 0.016)],
        body,
        n=n,
    )
    q.taper(
        0.0,
        0.0,
        0.0,
        w,
        d,
        cut,
        [(h - 0.083, 0.014), (h - 0.062, 0.0), (h - 0.025, 0.0), (h - 0.009, 0.022)],
        trim,
        n=n,
    )
    q.taper(0.0, 0.0, 0.0, w, d, cut, [(h - 0.034, 0.044), (h - 0.002, 0.071)], q.tire, n=n)
    q.solid(0.0, 0.0, (h + base) * 0.5, w - 0.052, d - 0.052, h - base, cut=cut - 0.026)
    return h - 0.016


def pot(q, r, h, coat, *, bottom=0.0, lip=None, n=14, solid=False):
    lip = q.brass if lip is None else lip
    g = q.moved(z=bottom)
    g.lathe(
        [
            (-0.011, r * 0.681),
            (0.098 * h, r * 0.705),
            (0.21 * h, r * 0.881),
            (0.657 * h, r),
            (0.918 * h, r * 0.904),
            (0.96 * h, r * 0.856),
        ],
        coat,
        n,
    )
    g.ring(0.0, 0.0, 0.911 * h, r * 0.956, r * 0.956, 0.151 * r, 0.129 * h, lip, n)
    g.drum(0.0, 0.0, 0.977 * h, r * 0.824, r * 0.824, 0.051 * h, q.tire, n)
    if solid:
        g.drum(0.0, 0.0, 0.499 * h, r * 0.927, r * 0.927, 1.018 * h, -1, 9, True)
    return h + bottom - 0.012


def ribbon(q, x0, x1, section, slot, n=12, *, solid=False):
    """Sweep cross sections normal to X. Curved joinery shares one bend."""
    rings = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        rings.append([(x, u, z) for u, z in section(x)])
    q.loft(rings, slot, solid)


def light(q, r=0.139, *, cool=False, frame=None, real=True):
    """A shrouded pendant hanging from the local origin."""
    frame = q.brass if frame is None else frame
    bulb = q.arc if cool else q.warm
    q.lathe([(-0.076, r), (-0.049, r * 0.831), (-0.013, r * 0.51), (0.023, r * 0.31)], frame, 12)
    q.drum(0.0, 0.0, -0.076, r * 0.963, r * 0.963, 0.029, q.tire, 12)
    q.lathe([(-0.249, r * 0.418), (-0.214, r * 0.811), (-0.133, r * 0.838), (-0.081, r * 0.744)], bulb, 12)
    q.ring(0.0, 0.0, -0.225, r * 0.81, r * 0.81, 0.063, 0.028, frame, 12)
    for i in range(5):
        a = tau * i / 5.0
        q.beam(
            (0.811 * r * cos(a), 0.811 * r * sin(a), -0.072),
            (0.71 * r * cos(a), 0.71 * r * sin(a), -0.229),
            0.019,
            frame,
        )
    if real:
        q.fixture(
            "lamp",
            (0.0, 0.0, -0.285),
            (0.0, -0.32, -1.0),
            (1.14 * r, 0.95 * r),
            541,
            2.87,
            COOL if cool else AMBER,
        )


def cup(q, tint, *, handle=True):
    q.lathe([(-0.002, 0.037), (0.013, 0.049), (0.088, 0.054), (0.113, 0.047)], tint, 9)
    q.ring(0.0, 0.0, 0.108, 0.053, 0.053, 0.011, 0.021, q.brass, 9)
    q.drum(0.0, 0.0, 0.114, 0.043, 0.043, 0.006, q.tire, 9)
    if handle:
        q.cable(
            [
                (0.039, 0.0, 0.026),
                (0.077, 0.0, 0.029),
                (0.093, 0.0, 0.066),
                (0.082, 0.0, 0.091),
                (0.041, 0.0, 0.093),
            ],
            0.019,
            tint,
            6,
        )


def cushion(q, w, d, h, tint):
    cut = min(w, d) * 0.31
    q.taper(
        0.0,
        0.0,
        0.0,
        w,
        d,
        cut,
        [(-0.011, 0.049), (0.022, 0.011), (h * 0.542, 0.0), (0.883 * h, 0.029), (h, 0.061)],
        tint,
        n=2,
    )
    q.box(0.0, 0.0, h * 0.498, w + 0.007, d + 0.007, 0.013, q.brass, cut=cut, segments=2)
