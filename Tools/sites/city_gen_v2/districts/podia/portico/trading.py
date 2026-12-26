"""Occupied shop fronts below, private reading bays and crew tables above."""

from __future__ import annotations

from ...crowns.saddle import ALLOY, BRASS, DARK, HONEY, INK, IRON, PEARL, SLATE, SPAR
from ..aspire.material import CUSHION
from ..banks import TOP
from . import passages, plan as p, showcases


def counter(q, s, width):
    """Frame a trading room. Its own mesh supplies doors, glass and equipment."""
    for j in (-1, 1):
        r = q.moved(x=j * width * 0.5)
        r.box(
            0.0, -0.138, 2.244, 0.21, 0.436, 4.388, s.rim, True, cut=0.074, segments=2
        )
        r.box(0.0, -0.361, 2.478, 0.103, 0.049, 3.58, s.trim, cut=0.018)
        r.box(0.0, -0.374, 3.432, 0.057, 0.037, 1.15, s.lamp)
        r.box(
            0.0, -0.152, 0.524, 0.285, 0.541, 0.782, IRON, True, cut=0.139, segments=3
        )
    q.box(0.0, -0.235, TOP - 0.036, width + 0.225, 0.976, 0.271, s.cladding, cut=0.12)
    q.box(0.0, -0.673, TOP - 0.131, width + 0.029, 0.194, 0.13, s.trim, cut=0.042)
    q.box(0.0, -0.605, TOP - 0.186, width - 0.34, 0.106, 0.073, HONEY)
    # Five projecting short louvers shade each light instead of a long stripe.
    for i in range(5):
        q.box((i - 2) * 0.214, -0.688, TOP - 0.204, 0.043, 0.288, 0.119, SLATE)


def ducts(r, s, depth):
    """Split the equipment wall into alternating intake and service covers."""
    h = p.DECK - 0.336
    r.box(0.0, 0.0, h * 0.5, depth - 0.019, 0.18, h, SPAR, True, cut=0.047)
    n = round(depth / 1.38)
    length = (depth - 0.174) / n
    for i in range(n):
        m = r.moved(x=length * (i + 0.5 - n * 0.5), y=-0.139)
        m.box(
            0.0,
            0.0,
            2.23,
            length - 0.023,
            0.097,
            3.947,
            s.rim if i % 3 else s.cladding,
            cut=0.043,
        )
        m.box(0.0, -0.079, 1.36, length - 0.118, 0.127, 1.768, DARK, cut=0.061)
        if i % 3:
            m.box(0.0, -0.065, 2.917, length - 0.129, 0.057, 1.144, ALLOY, cut=0.028)
            m.box(0.0, -0.086, 3.304, length - 0.28, 0.036, 0.116, INK)
            m.box(0.129, -0.111, 3.308, 0.231, 0.034, 0.021, s.lamp)
            m.box(0.28, -0.117, 2.624, 0.114, 0.097, 0.282, SPAR, cut=0.034)
        else:
            m.box(0.0, -0.079, 3.148, length - 0.204, 0.095, 1.339, INK, cut=0.023)
            for j in range(8):
                m.box(
                    0.0, -0.128, 2.586 + 0.158 * j, length - 0.25, 0.072, 0.042, SLATE
                )
    r.box(0.0, -0.212, 3.957, depth - 0.023, 0.144, 0.147, s.trim)
    r.box(0.0, -0.23, 0.643, depth - 0.203, 0.169, 0.166, ALLOY, cut=0.036)


def rooms(m, s):
    h = p.DECK - 0.324
    for r in p.islands(s):
        y = 0.5 * (r.start + r.stop) * r.end
        d = r.stop - r.start
        m.box(
            r.x,
            r.spine,
            h * 0.5,
            8.08,
            r.gap + 0.056,
            h,
            SPAR,
            True,
            cut=0.116,
            segments=2,
        )
        for side in (-1.0, 1.0):
            showcases.returns(
                m.moved(r.x + side * 4.104, y, yaw=side * 90.0),
                s,
                r,
                d,
                side == r.side,
                ducts,
            )
        for face, front, sign, width in r.fronts():
            # Normal runs into the room. Two four-metre units use the same
            # depth and outer piers as a single bank with a shared pier.
            q = m.moved(r.x, front, yaw=180.0 if sign > 0.0 else 0.0)
            counter(q, s, 6.0 if width == 6 else 8.0)
            if width == 4:
                q.box(0.0, -0.159, 2.233, 0.162, 0.409, 4.316, s.rim, True, cut=0.061)
                q.box(0.0, -0.375, 2.672, 0.072, 0.036, 2.539, s.trim)
            elif width == 6:
                for a in (-3.545, 3.545):
                    q.box(a, 2.008, h * 0.5, 1.058, 4.028, h, DARK, True, cut=0.114)
                    q.box(
                        a,
                        -0.05,
                        2.392,
                        0.789,
                        0.158,
                        3.48,
                        s.cladding,
                        cut=0.078,
                        segments=2,
                    )
                    for k in (-0.192, 0.0, 0.192):
                        q.box(
                            a + k, -0.154, 2.861, 0.067, 0.221, 2.775, s.trim, cut=0.02
                        )
                    q.box(a, -0.176, 0.82, 0.797, 0.292, 0.583, IRON, True, cut=0.127)
        # Cap wider workrooms with a sun shield anchored back into their core.
        if r.index >= 4:
            m.box(
                r.x,
                y,
                p.DECK - 0.143,
                9.239,
                d + 1.483,
                0.348,
                s.rim,
                True,
                cut=0.572,
                segments=3,
            )
            m.box(
                r.x,
                y,
                p.DECK + 0.038,
                9.184,
                d + 1.385,
                0.113,
                s.trim,
                cut=0.55,
                segments=3,
            )
            m.box(
                r.x,
                r.spine,
                (p.DECK + p.HEAD) * 0.5,
                3.993,
                2.647,
                p.HEAD - p.DECK,
                s.cladding,
                True,
                cut=0.676,
                segments=3,
            )
            for t in (-1.0, 1.0):
                m.box(
                    r.x,
                    y + t * d * 0.5,
                    p.DECK - 0.282,
                    7.97,
                    0.94,
                    0.449,
                    s.cladding,
                    True,
                    cut=0.173,
                )
                m.box(
                    r.x,
                    y + t * (d * 0.5 + 0.47),
                    p.DECK - 0.363,
                    7.459,
                    0.081,
                    0.049,
                    s.lamp,
                )


def settee(m, s):
    # Keep the ray test on the actual cushion top. The two heads are clear
    # of the individual reading lights under the wind shield.
    for side in (-1, 1):
        q = m.moved(x=side * 1.37)
        q.box(0.0, 0.071, 0.178, 0.44, 0.625, 0.37, SPAR, True, cut=0.107, segments=3)
        q.box(0.0, 0.071, 0.062, 0.59, 0.748, 0.131, s.trim, cut=0.134, segments=3)
    m.box(0.0, 0.054, 0.328, 4.48, 0.941, 0.142, DARK, True, cut=0.261, segments=3)
    m.box(0.0, -0.401, 0.331, 3.825, 0.066, 0.042, HONEY, cut=0.029)
    m.box(
        0.0, 0.528, 0.72, 4.607, 0.198, 1.027, s.cladding, True, cut=0.078, segments=3
    )
    m.box(0.0, 0.502, 1.167, 4.62, 0.327, 0.115, s.trim, cut=0.128, segments=3)
    for u in passages.BENCH:
        q = m.moved(x=u)
        q.box(
            0.0,
            0.005,
            passages.SEAT_H - 0.064,
            1.956,
            0.772,
            0.128,
            CUSHION,
            True,
            cut=0.23,
            segments=4,
        )
        q.box(0.0, 0.412, 0.746, 1.938, 0.161, 0.54, INK, True, cut=0.08, segments=3)
        q.box(0.0, 0.379, 0.794, 1.914, 0.16, 0.394, CUSHION, cut=0.073, segments=3)
        for z in (0.738, 0.822):
            q.box(0.0, 0.299, z, 1.51, 0.006, 0.011, BRASS)
    for u in (0.0, -2.134, 2.134):
        m.box(u, 0.063, 0.532, 0.102, 0.545, 0.42, ALLOY, True, cut=0.048)
        m.box(u, -0.021, 0.739, 0.139, 0.741, 0.078, s.rim, True, cut=0.067, segments=3)
        m.box(u, -0.247, 0.776, 0.062, 0.148, 0.014, s.lamp)
    # A shared small tray, a turned carafe and two enamel cups.
    q = m.moved(x=2.74, y=-0.292)
    q.drum(0.0, 0.0, 0.086, 0.31, 0.31, 0.158, SPAR, 14, True)
    q.drum(0.0, 0.0, 0.387, 0.091, 0.091, 0.64, ALLOY, 12, True)
    q.drum(0.0, 0.0, 0.681, 0.414, 0.414, 0.106, s.trim, 22, True)
    q.drum(0.0, 0.0, 0.739, 0.387, 0.387, 0.019, p.ROSE, 22)
    q.moved(y=0.131, z=0.749).lathe(
        [(0.0, 0.094), (0.216, 0.074), (0.277, 0.059), (0.36, 0.053)], PEARL, 16
    )
    for x in (-0.127, 0.112):
        a = q.moved(x, -0.105, 0.749)
        a.lathe(
            [
                (0.0, 0.046),
                (0.104, 0.056),
                (0.119, 0.055),
                (0.119, 0.049),
                (0.035, 0.042),
            ],
            ALLOY,
            12,
        )
        a.drum(0.0, 0.0, 0.104, 0.048, 0.048, 0.003, INK, 12)


def seating(m, s):
    for side, end in p.CORNERS:
        x = s.ox + side * passages.SEAT_X
        q = m.moved(
            x,
            end * passages.SEAT_Y,
            p.DECK,
            yaw=180.0 if end < 0 else 0.0,
            side=end * side,
        )
        settee(q, s)
        # A curved high back and lights protect each booth from the street
        # below while leaving the edges of the landing open to views.
        for u in (-2.294, 2.294):
            r = q.moved(x=u, y=0.704)
            r.box(0.0, 0.0, 1.57, 0.15, 0.194, 3.24, SLATE, True, cut=0.039)
            r.box(0.0, -0.109, 1.899, 0.045, 0.036, 1.714, s.lamp)
            r.beam((0.0, 0.0, 1.963), (0.0, -1.0, 2.63), 0.127, ALLOY, 0.195)
        q.box(0.0, -0.063, 2.73, 4.936, 1.968, 0.185, s.rim, cut=0.377, segments=3)
        for u in passages.BENCH:
            q.box(u, -0.304, 2.637, 0.919, 0.637, 0.039, INK, cut=0.273, segments=3)
            q.box(u, -0.304, 2.607, 0.711, 0.415, 0.043, HONEY, cut=0.205, segments=3)
        for j in range(15):
            q.box(
                (j - 7) * 0.286,
                0.722,
                1.917,
                0.112,
                0.093,
                1.63,
                p.ROSE if j % 4 else s.trim,
                cut=0.023,
            )
