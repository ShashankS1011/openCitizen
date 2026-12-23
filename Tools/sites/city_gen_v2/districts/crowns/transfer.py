"""Transfer floors, recessed ribbons of glass, drainage rails and lift plant."""

from __future__ import annotations

from math import atan2, degrees, hypot

from ...waterfront_mesh import rect
from ...windward import panes
from .joints import JOINTS
from .saddle import ALLOY, BRASS, ICE, INK, IRON, SLATE, SPAR, tip


def transfer(m, roof, skin, trim, glow):
    """Tie into every load-bearing wall just above a surveyed row of windows.

    The lower shell ends inside the rebate. Rear and front grilles are
    inset between blade columns, freeing the corners for longer sightlines.
    """
    joint = JOINTS[roof.tag]
    q = m.moved(y=joint.cy, z=joint.bearing)
    q.mesh.bays = []
    w, d, r, n = joint.width, joint.depth, joint.corner, joint.segments
    q.taper(
        0,
        0,
        -0.046,
        w + 0.47,
        d + 0.47,
        r + 0.235,
        [(0.0, 0.17), (0.14, 0.0), (0.54, 0.0), (0.685, 0.22)],
        skin,
        True,
        n=n,
    )
    q.rim(0, 0, 0.181, w + 0.49, d + 0.49, 0.11, r + 0.245, 0.113, trim, segs=n)
    q.box(0, 0, 1.67, w - 0.72, d - 0.72, 2.29, SPAR, True, cut=r - 0.36, segments=n)
    for i in range(5):
        q.rim(
            0,
            0,
            0.867 + i * 0.291,
            w - 0.46,
            d - 0.46,
            0.177,
            r - 0.23,
            0.119,
            ALLOY,
            segs=n,
        )
    for side in (-1.0, 1.0):
        for frame, span in (
            (q.moved(y=side * d * 0.5), w),
            (q.moved(side * w * 0.5, 0.0, yaw=90.0), d),
        ):
            extent = span * 0.5 - r - 1.6
            count = max(2, round(extent / 4.33))
            for i in range(-count, count + 1):
                foot = frame.moved(x=extent * i / count)
                wide = 1.04 if abs(i) == count else 0.394
                foot.box(
                    0, 0, 1.58, wide, 0.847, 2.44, skin, True, cut=0.174, segments=2
                )
                if i and abs(i) != count:
                    foot.box(0.02, 0, 1.56, 0.126, 0.87, 1.09, glow)
    q.taper(
        0,
        0,
        2.365,
        w + 0.38,
        d + 0.38,
        r + 0.19,
        [(0.0, 0.563), (0.34, 0.0), (0.752, 0.0), (0.858, 0.113)],
        skin,
        True,
        n=n,
    )
    q.rim(0, 0, 2.824, w + 0.39, d + 0.39, 0.107, r + 0.195, 0.166, trim, segs=n)
    return q.moved(z=3.209), w - 1.44, d - 1.43


def ribbon(q, width, depth, radius, bottom, height, index, trim, *, pitch=2.93):
    """Continuous glass wall in a shallow channel with exposed end mullions."""
    bounds = rect(0.0, 0.0, 0.0, width, depth, radius, 4)
    q.box(
        0,
        0,
        bottom + height * 0.5,
        width,
        depth,
        height,
        INK,
        True,
        cut=radius,
        segments=4,
    )
    count = 0
    for (x, y, _), (a, b, _) in zip(bounds, bounds[1:] + bounds[:1]):
        length = hypot(a - x, b - y)
        angle = degrees(atan2(b - y, a - x))
        steps = max(1, round(length / pitch))
        step = length / steps
        face = q.moved(x, y, bottom, angle)
        for j in range(steps):
            column = face.moved(x=j * step)
            column.box(0, -0.038, height * 0.5, 0.115, 0.29, height + 0.16, trim)
            if step > 0.74:
                i = index * 7 + count * 11 + count // 7
                panes.window(
                    column,
                    0.5 * step,
                    -0.075,
                    0.5 * height,
                    step - 0.127,
                    height - 0.222,
                    i % 16,
                    (i // 11) % 4,
                )
                if step > 2.28:
                    column.box(
                        0.659 * step,
                        -0.084,
                        height * 0.5,
                        0.055,
                        0.12,
                        height - 0.102,
                        SPAR,
                    )
            else:
                column.box(
                    step * 0.5,
                    -0.036,
                    height * 0.5,
                    step * 0.61,
                    0.136,
                    height - 0.32,
                    ALLOY,
                )
            count += 1


def rim(q, w, d, r, z, coat, trim, glow, *, reach=0.72):
    """Insulated edge band with a recessed drainage slot and light below the sill."""
    q.taper(
        0,
        0,
        z - 0.54,
        w + reach,
        d + reach,
        r + 0.5 * reach,
        [(0.0, reach * 0.51), (0.26, 0.0), (0.524, 0.0), (0.66, 0.079)],
        coat,
        True,
        n=4,
    )
    q.rim(
        0,
        0,
        z - 0.20,
        w + reach + 0.048,
        d + reach + 0.048,
        0.125,
        r + reach * 0.5 + 0.024,
        0.09,
        trim,
        segs=4,
    )
    q.rim(
        0,
        0,
        z - 0.011,
        w + reach + 0.016,
        d + reach + 0.016,
        0.142,
        r + reach * 0.5 + 0.008,
        0.086,
        glow,
        segs=4,
    )


def chillers(q, w, d):
    """Raised exchanger screens, access curb and safety lamps, seen from a ship."""
    q.box(0, 0, 0.13, w + 0.41, d + 0.284, 0.36, SPAR, True, cut=0.962, segments=3)
    q.box(0, 0, 0.53, w, d, 0.74, SLATE, True, cut=0.85, segments=3)
    for sign in (-1, 1):
        tray = q.moved(x=0.229 * w * sign)
        tray.box(0, 0, 0.93, w * 0.421, d * 0.76, 0.27, IRON, cut=0.346, segments=2)
        for i in range(10):
            tray.box((i - 4.5) * 0.038 * w, 0, 1.103, 0.017 * w, 0.63 * d, 0.135, ALLOY)
        tray.box(0.22 * w * sign, 0, 0.78, 0.131, 0.53 * d, 0.617, BRASS)
        tray.box(0.225 * w * sign, 0, 1.11, 0.084, 0.46 * d, 0.065, ICE)
        tip(q, (w * 0.5 - 0.454) * sign, (d * 0.5 - 0.454) * sign, 0.96)
