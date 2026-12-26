"""Original open tube marks. X and Y are horizontal and vertical on the face.

Each line is bent from a continuous length of luminous tube. The dark
return tube, a shallow stand-off and the retaining bars can be seen from
the other side of the street. No rectangular sign carrier.
"""

from __future__ import annotations

from random import Random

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


# One pen stroke or two for each letter of the harbour hand. X runs along the
# line, Y is measured in x-heights. Nothing here is a Latin capital.
_HAND = (
    (0.86, (((0.0, 0.0), (0.05, 1.18), (0.71, 1.21), (0.67, 0.52)), ((0.67, 0.52), (0.62, -0.13), (0.21, -0.09), (0.86, 0.02)))),
    (0.62, (((0.0, 0.02), (0.29, 0.21), (0.32, 1.02), (0.31, 1.62)), ((0.31, 1.62), (0.3, 0.62), (0.24, -0.11), (0.62, 0.01)))),
    (0.94, (((0.0, 0.01), (0.21, 1.31), (0.41, 1.19), (0.44, 0.31)), ((0.44, 0.31), (0.51, 1.27), (0.88, 1.16), (0.94, 0.0)))),
    (0.71, (((0.0, 0.0), (0.72, 0.29), (0.61, 1.14), (0.29, 0.93)), ((0.29, 0.93), (-0.07, 0.61), (0.19, -0.18), (0.71, 0.03)))),
    (0.66, (((0.0, 0.0), (0.31, 0.12), (0.41, 0.71), (0.4, 0.98)), ((0.4, 0.98), (0.42, -0.02), (0.31, -0.74), (0.03, -0.55)), ((0.03, -0.55), (-0.1, -0.3), (0.4, -0.05), (0.66, 0.02)))),
    (0.52, (((0.0, 0.0), (0.16, 0.29), (0.21, 0.71), (0.22, 0.97)), ((0.22, 0.97), (0.2, 0.31), (0.22, -0.09), (0.52, 0.0)))),
)


NUDGE = {"optic_2": 0.0011, "splice_1": 0.0011, "splice_2": 0.0011}


def script(q, seed, x0, x1, base, height, z, tube, ink):
    """A joined line of local handwriting, thin enough to read as a pen mark."""
    rand = Random(4099 + 31 * seed)
    first = rand.randint(3, 5)
    total = first + rand.choice((0, 3, 4, 5))
    x, last, n = x0, None, 0
    run = []
    while n < total:
        choice = rand.choice([k for k in range(len(_HAND)) if k != last])
        last = choice
        step, strokes = _HAND[choice]
        if x + step * height > x1:
            break
        for stroke in strokes:
            bend = cubic(*((x + u * height, base + v * height) for u, v in stroke), 5)
            run.extend(bend if not run else bend[1:])
        if n == first - 1:
            q.cable([(a, b, z) for a, b in run], tube, ink, 6)
            run = []
            x += 0.55 * height
        x += step * height
        n += 1
    if len(run) > 1:
        q.cable([(a, b, z) for a, b in run], tube, ink, 6)
    return x


def word(q, title, width, h, ink, style="civic", *, key=None):
    """A slim enamel name plate with the trade's mark and one line of script."""
    from .catalogue import LEGENDS

    key = key or next(k for k, names in LEGENDS.items() if title in names)
    turn = LEGENDS[key].index(title)
    seed = 3 * list(LEGENDS).index(key) + turn
    face = (q.slip, q.cobalt, q.timber, q.graphite, q.wine)[seed % 5]
    height = max(0.168, 0.61 * h)
    # Two fixing bars reach the original posts behind the plate.
    for y in (-0.231, 0.264):
        q.box(0.0, y * h, -0.016, width * 0.861, 0.026, 0.024, q.tire, cut=0.006)
    q.plate(width * 0.941, height, 0.024, face, cut=height * (0.49 if turn == 1 else 0.17), edge=0.005, n=4)
    q.banding(width * 0.941, height, 0.009, 0.029, q.brass, height * (0.49 if turn == 1 else 0.17), 4)
    size = height * 0.67
    side = -1.0 if turn != 2 else 1.0
    x = side * (width * 0.4705 - height * 0.61)

    def line(stroke, diameter, material=None):
        q.cable([(x + a * size, b * size, 0.0265 + 0.0004 * (i % 2)) for i, (a, b, *_) in enumerate(stroke)], max(0.0075, diameter * size * 0.92), ink, 6)

    MARKS[key](q, line)
    left = -width * 0.4705 + (height * 1.21 if side < 0 else height * 0.38)
    right = width * 0.4705 - (height * 1.21 if side > 0 else height * 0.38)
    # (Three lines sit a hair further along: there one end cap lost its texture area when the engine rounded it.)
    left += NUDGE.get(f"{key}_{turn}", 0.0)
    end = script(q, seed, left, right, -0.12 * height, height * 0.315, 0.0265, 0.0082, ink)
    # A quiet hairline takes up whatever length the name leaves over.
    if right - end > 0.12:
        q.beam((end + 0.05, -0.02 * height, 0.0255), (right, -0.02 * height, 0.0255), 0.006, q.brass, 0.008)
