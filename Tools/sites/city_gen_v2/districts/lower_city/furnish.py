"""Fit awnings, wall service, central instruments and public staircase."""

from __future__ import annotations

from math import ceil, sin, tau
from ..crowns.saddle import ALLOY, BRASS, DARK, HONEY, INK, IRON, SLATE, SPAR
from ..podia.portico.plan import ROSE
from ..streetgoods.hardware import rag
from .addresses import LOFT
from .merchants import FOLIO, GAUGE, GROW, ISSUE, KITCHEN, REPAIR, STORE, TEA
from . import backbar, cabinets, compact, gallery, lining, shelving, stalls


def _rear(m, q, v):
    h = LOFT - 0.43 if q.loft else q.head - 0.104
    x, y = stalls.pos(q)
    r = m.moved(x, q.depth - 0.031)
    # A booth without a stock aisle uses the existing operator wall for
    # samples instead. Keep the same clearance, including the side returns.
    display = backbar if any(shelving.displays(q, v)) or v.trade == GROW else compact
    display.back(r, v, h - 0.164, q.seed % 83)
    for sign in (-1, 1):
        r.box(
            sign * 1.224, -0.046, h * 0.482, 0.108, 0.192, h * 0.923, v.shell, cut=0.041
        )
        for i in range(5):
            r.box(
                sign * 1.222, -0.147, 0.367 + i * 0.221, 0.064, 0.059, 0.125, v.accent
            )
    if q.loft:
        width = q.width * 0.5 - 1.04
        p = m.moved(-0.5 * q.width + 0.49 + width * 0.5, q.depth - 0.204)
        p.box(0.0, 0.083, q.head - 1.659, width, 0.293, 2.754, v.counter)
        for i in range(ceil(width / 0.227)):
            k = i / (ceil(width / 0.227) - 1)
            a = 1.532 + 0.66 * sin(k * tau * 1.51 + q.seed * 0.37)
            z = q.head - 1.723
            p.box(
                (k - 0.5) * (width - 0.095),
                -0.068,
                z,
                0.102,
                0.114,
                a,
                BRASS if i % 3 else v.frame,
            )
            p.box(
                (k - 0.5) * (width - 0.095), -0.129, z, 0.042, 0.032, a - 0.422, v.lamp
            )
    elif q.head > 3.32:
        p = m.moved(0.0, q.depth - 0.063, q.head - 0.42)
        length = q.width - 0.617
        p.box(0.0, -0.154, 0.0, length, 0.382, 0.336, v.shell, cut=0.095)
        p.box(0.0, -0.315, -0.058, length - 0.112, 0.126, 0.084, DARK)
        p.box(0.0, -0.318, -0.058, length - 0.227, 0.131, 0.033, v.lamp)
    for sign in (-1, 1):
        # Permanent inventory and service spine at the two internal corners.
        if q.loft and sign < 0.0:
            continue
        r = m.moved(sign * (q.width * 0.5 - 0.422), q.depth - 0.364)
        r.box(0.0, 0.0, h * 0.49, 0.291, 0.496, h * 0.978, v.frame, True, cut=0.108)
        r.box(0.0, -0.209, h * 0.55, 0.213, 0.114, h * 0.75, v.counter)
        r.box(0.038, -0.272, h * 0.66, 0.044, 0.026, h * 0.316, v.lamp)


def _hood(m, q, v):
    # Leave headroom and the centreline of the access stair unobstructed.
    length = min(q.width - 0.734, 4.767)
    x = stalls.pos(q)[0] if q.loft else 0.0
    y = 1.04 if not q.loft else 1.759
    high = LOFT - 0.342 if q.loft else q.head - 0.178
    h = min(high - 0.162, 2.834)
    if h < 2.35:
        return
    p = m.moved(x, y, h)
    if v.trade in (KITCHEN, TEA, GROW):
        p.box(0.0, -0.254, 0.094, length, 0.139, 0.168, ROSE)
        p.box(0.0, 0.196, 0.139, length, 0.093, 0.126, BRASS)
        n = ceil(length / 0.317)
        for j in range(n):
            t = p.moved((j - (n - 1) * 0.5) * (length - 0.089) / n)
            t.beam(
                (0.0, -0.431, 0.019),
                (0.0, 0.238, 0.221),
                0.104,
                ROSE if j % 4 else v.accent,
                0.16,
            )
            if j % 2 == 0:
                t.box(0.0, -0.282, 0.127, 0.076, 0.052, 0.039, HONEY)
        if v.trade == KITCHEN and h > 2.57:
            for sign in (-1, 1):
                r = p.moved(x=(length * 0.5 - 0.405) * sign)
                r.beam((-0.34, -0.396, 0.027), (0.34, -0.396, 0.027), 0.035, BRASS, n=7)
                for k in (-1, 1):
                    rag(
                        r.moved(k * 0.164, -0.394, 0.042), 0.307, 0.362, SLATE, v.accent
                    )
    elif v.trade in (REPAIR, GAUGE):
        n = ceil(length / 1.11)
        p.box(0.0, 0.0, 0.089, length, 0.52, 0.204, IRON, cut=0.079)
        for i in range(n):
            r = p.moved((i - (n - 1) * 0.5) * length / n)
            r.box(
                0.0, -0.214, 0.076, length / n - 0.091, 0.163, 0.177, v.shell, cut=0.043
            )
            r.box(0.0, -0.287, 0.068, length / n - 0.247, 0.056, 0.051, v.lamp)
            r.box(-0.091, 0.0, -0.027, length / n - 0.328, 0.23, 0.07, ALLOY)
    else:
        p.box(0.0, 0.0, 0.09, length, 0.585, 0.216, v.frame, cut=0.117)
        p.box(0.0, -0.21, 0.018, length - 0.161, 0.215, 0.123, v.accent, cut=0.042)
        p.box(0.0, -0.272, 0.021, length - 0.287, 0.125, 0.064, v.lamp)
        for k in (-1.0, 1.0):
            for j in range(3):
                r = p.moved(k * (length * 0.5 - 0.169 - 0.137 * j))
                r.box(0.0, -0.009, 0.017, 0.065, 0.688, 0.159, DARK, cut=0.026)
    for side in (-1.0, 1.0):
        for offset in (0.233, 0.323):
            x = side * (length * 0.5 - offset)
            p.beam(
                (x, -0.092, 0.063),
                (x, -0.092, high - h + 0.104),
                0.043 if offset < 0.3 else 0.066,
                v.accent,
                n=6,
            )


def _side(m, q, v):
    # Service sockets are recessed between the lining posts. Furnish exposed
    # returns only where merchandise cases do not already fill that interval.
    for sign in (-1, 1):
        p = m.moved(sign * (q.width * 0.5 - 0.326), 0.891, 0.0, -sign * 90.0)
        bottom = max(0.364, 0.324 + lining.ramp_z(q, sign * q.reveal, 0.614))
        p.box(0.0, 0.0, 1.552, 0.751, 0.112, 2.034, v.counter, cut=0.047)
        p.box(0.0, -0.066, 1.558, 0.613, 0.081, 1.811, INK, cut=0.038)
        p.box(0.0, -0.09, 1.972, 0.474, 0.091, 0.647, SPAR, cut=0.031)
        for j in range(7):
            p.box(-0.129, -0.147, 1.766 + 0.07 * j, 0.163, 0.043, 0.026, ALLOY)
        p.box(0.118, -0.147, 1.993, 0.133, 0.041, 0.367, v.lamp)
        for j in range(2):
            p.beam(
                (0.154 * j - 0.079, -0.036, 0.958),
                (0.154 * j - 0.079, -0.154, 0.958),
                0.143,
                v.accent,
                n=10,
            )
        p.box(0.0, 0.012, bottom, 0.761, 0.149, 0.146, DARK)
        if q.width < 5.41:
            r = p.moved(x=(1.732 if q.depth < 5 else 2.34) * -sign)
            for k in range(5):
                r.box(
                    (k - 2) * 0.173,
                    0.033,
                    1.684,
                    0.113,
                    0.121,
                    1.945,
                    BRASS if k == 2 else v.frame,
                )
                r.box(
                    (k - 2) * 0.173,
                    -0.035,
                    1.661,
                    0.041,
                    0.041,
                    1.346,
                    v.lamp if k % 2 else ALLOY,
                )
        if q.loft:
            p = p.moved(z=LOFT, y=-0.011)
            p.box(0.0, -0.018, 1.52, 0.592, 0.16, 2.917, v.shell)
            p.box(0.0, -0.101, 1.551, 0.177, 0.04, 2.391, v.lamp)


def build(m, q, v):
    lining.line(m, q, v)
    if q.loft:
        gallery.build(m, q, v)
    _rear(m, q, v)
    _side(m, q, v)
    _hood(m, q, v)


def _cabinets(q, v, racks):
    """Prefer a machine beside the desk. Larger rooms also have space for a
    complementary trade on another wall or on the reading floor.
    """
    if not racks:
        return {}
    x = stalls.pos(q)[0]

    def home(i):
        name, (u, _, z, yaw) = racks[i]
        return (
            z != 0.0,
            name != v.trade,
            yaw != 0.0,
            abs(u - x),
            u if q.seed % 2 else -u,
        )

    primary = min(range(len(racks)), key=home)
    chosen = {primary: v.trade}
    if len(racks) < 4:
        return chosen

    # Preserve the existing pairing when present, e.g. a reading collection
    # above a tea bar. Otherwise choose equipment with a shared purpose.
    companion = next((name for name, _ in racks if name != v.trade), None)
    if companion is None:
        companion = {
            REPAIR: GAUGE,
            GAUGE: REPAIR,
            FOLIO: GAUGE,  # calibration and chart reading
            STORE: ISSUE,
            ISSUE: STORE,  # EVA transport cases
            TEA: GROW,
            GROW: TEA,  # herb blends
            KITCHEN: GROW if q.span.zone == "midtown_residential" else TEA,
        }[v.trade]

    def side(i):
        name, (u, y, z, yaw) = racks[i]
        return (
            z == 0.0,
            name != companion,
            u * racks[primary][1][0] >= 0.0,
            yaw == 0.0,
            y,
        )

    secondary = min((i for i in range(len(racks)) if i != primary), key=side)
    chosen[secondary] = companion
    return chosen


def fixtures(q, v):
    yield stalls.PREFIX + v.trade, (*stalls.pos(q), 0.0, 0.0)
    racks = tuple(shelving.displays(q, v))
    chosen = _cabinets(q, v, racks)
    for i, (name, pose) in enumerate(racks):
        if i in chosen:
            yield cabinets.PREFIX + chosen[i], pose
        else:
            yield shelving.PREFIX + name, pose
