"""Opaque molten-glass menisci, folded streams and quenching troughs.

The changing radius of a falling stream encodes acceleration and the
small swell at the foot where it re-enters the melt. Warm bands follow
the flow around a single continuous surface, with cooler outer edges.
"""

from __future__ import annotations

from math import cos, sin, tau

from .forming import ANNEAL, CAST, DRAW, GLASS, haunch, point


def shade(t):
    return ANNEAL if t < 0.22 else CAST if t < 0.57 else DRAW if t < 0.84 else GLASS


def stream(q, profile, n=32):
    """Elliptical loft in descending order, striped in the local flow direction."""
    previous = None
    for j, (x, z, rx, ry) in enumerate(profile):
        h = j / (len(profile) - 1)
        edge = []
        for i in range(n):
            a = tau * i / n
            b = a + 0.137 * sin(2.337 * h + 3 * a) + 0.174 * sin(3.78 * h)
            d = 1.0 + 0.065 * cos(5 * b + h) + 0.043 * sin(7 * a - 1.72 * h)
            edge.append((x + rx * d * cos(b), ry * d * sin(b), z))
        if previous is None:
            for i in range(n):
                q.face([(x, 0.0, z), edge[i - 1], edge[i]], DRAW)
        else:
            for i in range(n):
                a = tau * (i - 0.5) / n
                value = (
                    0.587
                    + 0.277 * cos(4 * a - 0.72 * h)
                    + 0.164 * cos(12 * a + 0.81 * h)
                    + 0.089 * sin(7 * a - h)
                    + 0.061 * sin(3 * a - 2.31 * h)
                )
                if h > 0.89 or h < 0.14:
                    value -= 0.137
                q.face([edge[i - 1], edge[i], previous[i], previous[i - 1]], shade(value))
        previous = edge
    for i in range(n):
        q.face([(x, 0.0, z), previous[i], previous[i - 1]], CAST)


def pool(q, z, r, n=72):
    """Circular pool with a dark meniscus and interference from the incoming stream."""
    previous = None
    for j, (scale, height, heat) in enumerate(
        (
            (0.127, 0.041, 0.82),
            (0.223, 0.069, 0.73),
            (0.277, 0.044, 0.78),
            (0.399, 0.013, 0.86),
            (0.513, 0.022, 0.63),
            (0.579, 0.038, 0.703),
            (0.669, 0.02, 0.476),
            (0.736, 0.016, 0.635),
            (0.829, 0.011, 0.46),
            (0.919, 0.027, 0.395),
            (0.968, 0.018, 0.23),
            (1.0, 0.023, 0.13),
        )
    ):
        edge = []
        for i in range(n):
            w = tau * i / n
            wave = (
                0.47 * sin(3 * w + scale * 4)
                + 0.43 * cos(6 * w - scale * 3)
                + 0.1 * sin(17 * w + scale * 10)
            )
            s = scale + min(0.022, 1.0 - scale) * wave
            edge.append(point(r * s, 360 * i / n, z + height + 0.009 * wave))
        if previous is None:
            for i in range(n):
                q.face([(0.0, 0.0, z + height), edge[i - 1], edge[i]], GLASS)
        else:
            for i in range(n):
                w = tau * (i - 0.5) / n
                value = heat + 0.17 * cos(3 * w + scale * 3) + 0.135 * sin(7 * w - 4 * scale)
                q.face([previous[i - 1], edge[i - 1], edge[i], previous[i]], shade(value))
        previous = edge
    floor = [point(r, 360 * i / n, z - 0.078) for i in range(n)]
    q.band(floor, previous, ANNEAL)
    q.face(floor[::-1], ANNEAL)


def trough(q):
    """A refractory side tap above the lower catch tray."""
    haunch(
        q,
        [
            (1.069, 0.0, 1.775, 0.884, 0.474, 0.11),
            (1.704, 0.0, 1.784, 0.928, 0.449, 0.109),
            (2.328, 0.0, 1.64, 0.662, 0.292, 0.067),
            (2.602, 0.0, 1.584, 0.586, 0.201, 0.043),
        ],
        q.tire,
    )
    for side in (-1, 1):
        haunch(
            q,
            [
                (1.361, 0.391 * side, 1.979, 0.113, 0.309, 0.021),
                (1.805, 0.399 * side, 1.927, 0.144, 0.339, 0.029),
                (2.398, 0.251 * side, 1.785, 0.109, 0.306, 0.021),
                (2.628, 0.237 * side, 1.711, 0.11, 0.217, 0.027),
            ],
            q.bronze,
        )
    q.beam((1.659, 0.0, 1.967), (2.527, 0.0, 1.685), 0.527, CAST, 0.199)
    stream(
        q,
        [
            (2.396, 1.798, 0.13, 0.21),
            (2.488, 1.776, 0.153, 0.223),
            (2.609, 1.733, 0.162, 0.216),
            (2.716, 1.636, 0.157, 0.207),
            (2.814, 1.479, 0.135, 0.192),
            (2.878, 1.293, 0.11, 0.175),
            (2.932, 1.079, 0.096, 0.161),
            (2.962, 0.969, 0.131, 0.184),
            (2.989, 0.9, 0.204, 0.219),
            (3.034, 0.813, 0.356, 0.349),
        ],
        36,
    )
    # Broadening impact into a shallow, refractory-lined settling channel.
    q.box(3.269, 0.0, 0.696, 2.339, 1.42, 0.196, q.black, cut=0.418, segments=4)
    for side in (-1, 1):
        haunch(
            q,
            [
                (2.281, 0.435 * side, 0.827, 0.201, 0.299, 0.047),
                (2.736, 0.677 * side, 0.798, 0.172, 0.252, 0.043),
                (3.388, 0.616 * side, 0.799, 0.183, 0.237, 0.034),
                (4.28, 0.424 * side, 0.793, 0.152, 0.231, 0.037),
            ],
            q.graphite,
        )
    # Continuous fluid strip with cool margins.
    previous = None
    for j, (x, half, high, heat) in enumerate(
        (
            (2.182, 0.427, 0.812, 0.29),
            (2.705, 0.65, 0.824, 0.37),
            (2.822, 0.658, 0.87, 0.63),
            (2.977, 0.664, 0.904, 0.78),
            (3.214, 0.641, 0.874, 0.72),
            (3.27, 0.629, 0.835, 0.66),
            (3.395, 0.605, 0.87, 0.67),
            (3.587, 0.576, 0.824, 0.52),
            (3.921, 0.48, 0.811, 0.49),
            (4.412, 0.448, 0.807, 0.21),
        )
    ):
        strip = []
        for i in range(13):
            k = (i - 6) / 6
            strip.append((x, half * k, high + 0.022 * k * k + 0.006 * sin(i * 2 + j) - 0.033 * abs(k)))
        if previous is not None:
            for i in range(12):
                q.face(
                    [previous[i], strip[i], strip[i + 1], previous[i + 1]],
                    shade(heat - 0.36 * abs((i - 5.5) / 6) + 0.139 * sin(i * 1.47 + j * 0.34)),
                )
            for i in (0, -1):
                a, b = previous[i], strip[i]
                lip = [(a[0], a[1], 0.762), (b[0], b[1], 0.762), b, a]
                q.face(lip if i == 0 else lip[::-1], ANNEAL)
        else:
            for a, b in zip(strip, strip[1:]):
                q.face([a, b, (b[0], b[1], 0.762), (a[0], a[1], 0.762)], ANNEAL)
        previous = strip
    for a, b in zip(previous, previous[1:]):
        q.face([a, (a[0], a[1], 0.762), (b[0], b[1], 0.762), b], ANNEAL)
