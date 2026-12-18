"""Pieced copper and glazed clay. Relief faces are real slats and cut strips."""

from math import sin, cos
from ..harbour.metal import skin
from .craft import hand, button
from .plan import PITCH


def surge(p, width, height, night, phase=0.0, n=30):
    """The painted shoreline is a set of shallow curves in front of a disk."""
    length = width * 0.5
    c = 0.173 * width if night else -0.195 * width
    r = height * 0.306
    y = 0.131 * height
    p.drum(c, y, 0.033, r, r, 0.041, p.enamel if night else p.orange, 26)
    p.ring(c, y, 0.061, r * 1.163, r * 1.163, 0.019, 0.021, p.brass, 32)
    if night:
        p.drum(c + r * 0.314, y + r * 0.11, 0.06, 0.844 * r, 0.844 * r, 0.014, p.indigo, 24)
    for j in range(3):
        # Narrow separate folds turn and disappear behind the wave crest.
        w = width * (0.092 + 0.11 * j)
        x = c + (-1.0 if night else 1.0) * (w * 0.5 + r * 0.386)
        if abs(x) + w * 0.5 > length:
            continue
        p.box(x, y + (j - 0.5) * height * 0.079, 0.058, w, 0.047, 0.091, p.linen, cut=0.018)
    for j in range(3):
        bottom = []
        top = []
        for i in range(n + 1):
            t = 2 * i / n - 1.0
            x = t * length
            h = (
                -0.134
                - 0.099 * j
                + 0.161 * sin(t * 4.33 + j * 0.739 + phase)
                + 0.087 * cos(t * 9.6 + 0.423 * j)
            )
            h += 0.044 * sin(17.21 * t + j * 0.533 + 0.714 * phase)
            if night:
                h -= 0.062 * abs(sin(t * 28.0 + j))
            h = 0.651 * h + 0.031
            z = 0.086 + 0.018 * j
            top.append((x, height * h, z))
            bottom.append((x, height * max(-0.462, h - 0.132), z))
        slot = (p.blue, p.cobalt, p.tire)[j] if not night else (p.wood, p.bronze, p.tire)[j]
        skin(p, [bottom, top], 0.053, slot)
        p.cable(top, 0.033, p.brass if j else p.steel, 5)
    for j in range(8):
        x = 0.929 * length * sin(0.989 * j + 1.0)
        y = 0.173 * height + 0.236 * height * abs(cos(j * 0.701))
        p.drum(x, y, 0.031, 0.031, 0.031, 0.079, p.steel if j % 3 else p.warm, 7)


def art(p, width, h, night, phase, main=False):
    panel, wood, tint, wick = hand(p, night)
    p.plate(width + 0.11, h + 0.112, 0.093, p.graphite, 0.178, n=2)
    p.moved(z=0.062).plate(width, h, 0.073, p.indigo if night else p.cobalt, 0.109, 0.037)
    q = p.moved(z=0.113)
    surge(q, width - 0.132, h - 0.119, night, phase, 39 if main else 18)
    p.moved(z=0.092).banding(width + 0.036, h + 0.013, 0.096, 0.181, wood, 0.136, n=2)
    p.moved(z=0.196).banding(width - 0.047, h - 0.073, 0.039, 0.083, p.bronze, 0.107, n=2)
    for sign in (-1.0, 1.0):
        for v in (-1.0, 1.0):
            button(p.moved(sign * (width * 0.5 - 0.066), v * (h * 0.5 - 0.083), 0.279), 0.053, p.brass)


def bridge(q, night):
    panel, wood, tint, lamp = hand(q, night)
    for i in range(15):
        p = q.moved(x=(i - 7) * 0.502)
        p.box(0.0, 0.0, 2.501, 0.491, 0.114, 4.637, p.slate, cut=0.017)
        p.box(0.0, -0.049, 0.674, 0.471, 0.077, 0.827, wood, cut=0.013)
        for j in (-1.0, 1.0):
            p.box(j * 0.174, -0.084, 0.701, 0.041, 0.039, 0.647, p.bronze)
            p.box(j * 0.171, -0.059, 3.941, 0.031, 0.036, 0.706, p.brass)
    art(q.elevation(y=0.009, z=2.233), 6.587, 2.061, night, 0.094, True)
    for side in (-1.0, 1.0):
        p = q.moved(3.463 * side)
        p.box(0.0, -0.081, 2.224, 0.201, 0.197, 2.946, p.graphite, cut=0.049)
        p.box(0.0, -0.184, 2.221, 0.109, 0.068, 2.821, p.bronze, cut=0.024)
        p.box(0.0, -0.19, 2.194, 0.049, 0.064, 1.821, p.warm)
    # A narrow cove light. The aisle beneath stays wider than the cabin door.
    q.box(0.0, -0.123, 3.558, 7.474, 0.371, 0.214, q.graphite, cut=0.041)
    q.box(0.0, -0.186, 3.496, 6.923, 0.349, 0.137, q.bronze, cut=0.049)
    q.box(0.0, -0.29, 3.417, 5.753, 0.141, 0.053, q.warm, cut=0.027)
    q.box(0.0, -0.026, 0.307, 7.274, 0.141, 0.219, q.slate)
    q.box(0.0, -0.117, 0.449, 7.066, 0.071, 0.051, q.brass)
    # Slim mechanical shutter crank on the upper edge of each return.
    for side in (-1.0, 1.0):
        f = q.moved(4.583 * side, -0.097)
        f.box(0.0, 0.071, 2.471, 1.53, 0.144, 4.332, q.tire, cut=0.021)
        f.box(0.0, -0.113, 2.183, 1.443, 0.41, 3.73, panel, cut=0.072)
        f.solid(0.0, -0.042, 1.819, 1.481, 0.614, 3.223)
        for i in range(6):
            f.box(0.0, -0.302, 2.638 + i * 0.143, 1.043, 0.137, 0.091, wood, cut=0.021)
        g = f.elevation(y=-0.301, z=1.406)
        g.plate(1.211, 1.334, 0.094, q.slate, 0.153)
        g.ring(0.0, 0.0, 0.118, 0.423, 0.423, 0.053, 0.093, q.bronze, 16)
        g.drum(0.0, 0.0, 0.124, 0.344, 0.344, 0.121, q.graphite, 16)
        for i in range(7):
            a = g.moved(yaw=i * 360.0 / 7.0)
            a.box(0.211, 0.0, 0.179, 0.224, 0.091, 0.059, q.steel, cut=0.036)
        g.drum(0.0, 0.0, 0.201, 0.141, 0.141, 0.104, tint, 10)


def tunnel(p, night):
    panel, wood, tint, lamp = hand(p, night)
    for i in range(3):
        a = p.moved((i - 1) * 1.216)
        a.box(0.0, 0.0, 1.293, 1.177, 0.146, 2.229, p.slate, cut=0.044)
        a.box(0.0, -0.078, 1.346, 1.054, 0.093, 1.711, p.graphite, cut=0.024)
        a.box(0.0, -0.139, 1.287, 0.861, 0.043, 1.414, wood)
        for j in range(5):
            a.box((j - 2) * 0.174, -0.144, 1.217, 0.054, 0.084, 1.316 - 0.041 * j, p.bronze, cut=0.021)
    p.box(0.0, -0.117, 1.997, 3.738, 0.194, 0.223, p.tire, cut=0.041)
    p.box(0.0, -0.177, 1.993, 3.587, 0.094, 0.053, p.warm)
    # Flank the landing with utilitarian, six-panel pressure returns.
    for side in (-1.0, 1.0):
        f = p.moved(side * 3.717)
        f.box(0.0, 0.0, 2.414, 3.666, 0.141, 4.669, panel)
        f.box(0.0, -0.077, 0.629, 3.721, 0.114, 1.037, p.graphite)
        for j in range(10):
            a = f.moved((j - 4.5) * 0.356)
            a.box(0.0, -0.133, 0.63, 0.264, 0.119, 0.871, wood, cut=0.026)
            a.box(0.0, -0.181, 0.789, 0.117, 0.064, 0.339, tint if not j % 4 else p.bronze, cut=0.023)
        art(f.elevation(y=0.0, z=2.663), 2.987, 2.114, night != (side < 0), 0.131 + side)
        f.box(0.0, -0.077, 3.981, 3.471, 0.473, 0.179, p.tire, cut=0.033)
        f.box(0.0, -0.288, 3.936, 2.814, 0.104, 0.141, p.bronze, cut=0.031)
        f.box(0.0, -0.241, 3.891, 2.407, 0.104, 0.069, p.warm)
        for j in range(2):
            f.beam(
                (-1.837, -0.192, 4.184 + 0.244 * j), (1.871, -0.192, 4.184 + 0.244 * j), 0.133, p.steel, n=7
            )
        for j in range(4):
            f.box((j - 1.5) * 0.979, -0.11, 4.301, 0.133, 0.476, 0.469, p.graphite, cut=0.033)


def build(m, night):
    tunnel(m.moved(y=9.681), night)
    bridge(m.moved(y=9.693, z=PITCH), night)
