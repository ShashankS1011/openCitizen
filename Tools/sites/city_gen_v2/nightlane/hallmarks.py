"""Original open tube marks. X and Y are horizontal and vertical on the face.

Each line is bent from a continuous length of luminous tube. The dark
return tube, a shallow stand-off and the retaining bars can be seen from
the other side of the street. No rectangular sign carrier.
"""

from __future__ import annotations

from .metal import cubic, radial


def drop(m, line):
    left = cubic((0.0, 0.434), (-0.096, 0.193), (-0.376, -0.026), (-0.245, -0.226), 10)
    tail = cubic(left[-1], (-0.154, -0.402), (0.156, -0.388), (0.241, -0.218), 10)
    right = cubic(tail[-1], (0.326, -0.064), (0.147, 0.118), (0.0, 0.434), 9)
    line(left + tail[1:] + right[1:], 0.051)
    for side in (-1.0, 1.0):
        line(
            cubic(
                (0.363 * side, -0.115),
                (0.509 * side, 0.043),
                (0.086 * side, 0.052),
                (0.056 * side, -0.073),
                8,
            ),
            0.037,
            m.white,
        )


def strands(m, line):
    for i in range(3):
        dy = i * 0.146
        p = cubic((-0.475, 0.132 - dy), (-0.127, 0.438 - dy), (-0.181, -0.116 - dy), (0.105, -0.041 - dy), 9)
        line(
            p + cubic(p[-1], (0.267, 0.012 - dy), (0.228, 0.281 - dy), (0.447, 0.215 - dy), 7)[1:],
            0.061,
            m.white if i == 1 else None,
        )
    line([(0.184, -0.319), (0.431, -0.223)], 0.038)


def bowl(m, line):
    line([(-0.47, 0.008), (0.475, 0.008)], 0.044)
    line(cubic((-0.374, 0.015), (-0.317, -0.425), (0.332, -0.426), (0.367, 0.012), 14), 0.05)
    line([(-0.164, -0.296), (-0.194, -0.377), (0.183, -0.377), (0.148, -0.292)], 0.046)
    for i in (-1.0, 0.0, 1.0):
        x = i * 0.172
        line(
            cubic((x, 0.087), (x + 0.124, 0.268), (x - 0.147, 0.219), (x, 0.408 - 0.127 * abs(i)), 9),
            0.042,
            m.white,
        )


def lens(m, line):
    a = cubic((-0.459, 0.0), (-0.187, 0.301), (0.182, 0.291), (0.459, 0.0), 12)
    line(a + cubic(a[-1], (0.182, -0.301), (-0.173, -0.289), a[0], 12)[1:], 0.055)
    line(radial(-18.0, 282.0, 0.131, 20), 0.048, m.white)
    line([(-0.244, -0.334), (0.243, 0.342)], 0.049)


def sprout(m, line):
    line([(0.0, -0.368), (0.0, 0.198)], 0.054)
    for s in (-1.0, 1.0):
        a = cubic((s * 0.006, -0.161), (s * 0.361, -0.172), (s * 0.399, 0.093), (s * 0.405, 0.259), 9)
        line(a + cubic(a[-1], (s * 0.112, 0.237), (s * 0.107, 0.086), (0.0, -0.125), 9)[1:], 0.044)
    line(radial(0.0, 360.0, 0.079, 14, centre=(0.0, 0.324)), 0.053, m.honey)
    line([(-0.216, -0.363), (0.206, -0.363)], 0.043)


def stator(m, line):
    line(radial(-118.0, 168.0, 0.332, 26), 0.052)
    line(radial(191.0, 396.0, 0.214, 17), 0.048, m.white)
    line(radial(0.0, 360.0, 0.078, 12), 0.059)
    line([(-0.375, -0.362), (0.0, 0.022), (0.365, 0.391)], 0.054)


def swift(m, line):
    line(
        [
            (-0.414, 0.091),
            (-0.009, 0.091),
            (-0.149, 0.343),
            (0.423, 0.0),
            (-0.168, -0.336),
            (0.0, -0.087),
            (-0.414, -0.087),
        ],
        0.054,
    )
    line([(-0.474, -0.219), (-0.277, -0.219)], 0.051, m.white)


def tap(m, line):
    line([(-0.164, -0.176), (-0.294, 0.332), (0.224, 0.332), (0.227, -0.236), (-0.158, -0.236)], 0.059)
    line(cubic((0.240, 0.197), (0.488, 0.243), (0.524, -0.169), (0.181, -0.138), 11), 0.051)
    line([(-0.098, 0.377), (-0.011, 0.059), (-0.138, 0.047), (0.069, -0.362)], 0.044, m.white)


def fish(m, line):
    a = cubic((-0.405, 0.0), (-0.281, 0.242), (0.074, 0.327), (0.418, -0.248), 12)
    line(a + [(0.418, 0.25)] + cubic((0.418, 0.25), (0.048, -0.313), (-0.281, -0.244), a[0], 12)[1:], 0.044)
    line(cubic((-0.071, 0.302), (0.014, 0.167), (0.014, -0.162), (-0.071, -0.282), 9), 0.053, m.white)


MARKS = dict(
    dye=drop,
    splice=strands,
    broth=bowl,
    optic=lens,
    garden=sprout,
    overhaul=stator,
    dispatch=swift,
    tap=tap,
    ice=fish,
)


def badge(q, key, diameter, lens):
    """Open marks on a steel spider. The anchorage itself is centred at local Z=0."""
    r = diameter
    for a in (0.0, 90.0) if key in ("broth", "dye", "tap") else (0.0, 53.0, 127.0):
        m = q.moved(yaw=a)
        m.box(0.0, 0.0, 0.012, 0.79 * r, 0.029, 0.045, q.graphite, cut=0.007)
        for s in (-1.0, 1.0):
            m.drum(s * 0.343 * r, 0.0, 0.03, 0.027, 0.027, 0.035, m.steel, 8)
    q.drum(0.0, 0.0, 0.012, 0.119 * r, 0.119 * r, 0.042, q.tire, 16)

    def line(stroke, diameter, material=None):
        # Raised light against dark returned conduit. Near the support
        # plane the ferrites intersect the bars or the central hub.
        points = [(x * r, y * r, 0.0) for x, y, *_ in stroke]
        thick = diameter * r
        q.cable([(x, y, 0.027) for x, y, _ in points], thick * 1.48, q.graphite, 7)
        q.cable(
            [(x, y, 0.027 + 0.791 * thick) for x, y, _ in points],
            thick,
            lens if material is None else material,
            7,
        )
        # Short dark tie lug to the nearest spider arm or hub.
        x, y, _ = min(points, key=lambda a: abs(a[1]) + 0.121 * abs(a[0]))
        q.beam((x, y, 0.023), (0.0, 0.0, 0.011), 0.018, q.tire)

    MARKS[key](q, line)


def word(q, title, width, h, ink, style="civic"):
    """Dimensional enamel caps tied individually to common horizontal bars."""
    for y in (-0.231, 0.264):
        q.box(0.0, y * h, -0.009, width * 0.961, 0.034, 0.031, q.tire, cut=0.007)
    q.inscription(title, width, h, ink, q.steel, 0.038, style)
