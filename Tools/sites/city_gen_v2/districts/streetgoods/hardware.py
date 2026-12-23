"""Shared metalwork and soft goods in local metres."""

from math import sin, hypot

from ...nightlane.metal import cubic


def eye(q, w, h, color, size=0.023):
    """A bent tube mounted at both ends to a local XY panel."""
    a = w * 0.5
    b = min(h * 0.68, a * 0.53)
    arc = cubic((-a, 0, h - b), (-a, 0, h - 0.35 * b), (b * 0.35 - a, 0, h), (b - a, 0, h), 4)
    path = [(-a, 0, -0.008), *arc, *((-x, y, z) for x, y, z in reversed(arc)), (a, 0, -0.008)]
    q.cable(path, size, color, 7)


def stud(q, radius, finish):
    """Hex socket screw with a recessed centre."""
    q.drum(0, 0, 0.002, radius, radius, 0.011, finish, 9)
    q.ring(0, 0, 0.008, radius * 0.94, radius * 0.94, radius * 0.51, 0.007, finish, 6)


def rag(q, w, h, color, hem, amplitude=0.01):
    """A double-sided dish cloth hanging from a bar at local z=0.

    Cross sections run from outside to inside over the lip. The narrow
    woven border follows the irregular edge and the same pleats.
    """
    stack = []
    for i in range(15):
        x = w * (i / 14.0 - 0.5)
        y = amplitude * (sin(i * 1.51) + 0.34 * sin(i * 0.8))
        low = -h + 1.43 * y + 0.17 * x
        stack.append(
            [
                (x, -0.023 + y, low),
                (x, -0.025 + y, low + 0.018),
                (x, -0.026 + y, low + 0.03),
                (x, -0.026 + y, -0.017),
                (x, -0.014 + y * 0.53, 0.014),
                (x, 0.014 + y * 0.53, 0.017),
                (x, 0.028 + y, -0.009),
                (x, 0.035 + y, low * 0.42),
            ]
        )
    # Follow the changing normal over the lip so that the two faces
    # stay apart on the inside of the fold. Close both selvedges.
    reverse = []
    for row in stack:
        inside = []
        for j, (x, y, z) in enumerate(row):
            _, y0, z0 = row[max(0, j - 1)]
            _, y1, z1 = row[min(len(row) - 1, j + 1)]
            shift = 0.003 / hypot(y1 - y0, z1 - z0)
            inside.append((x, y + shift * (z1 - z0), z - shift * (y1 - y0)))
        reverse.append(inside)
    for i in range(len(stack) - 1):
        a, b = stack[i : i + 2]
        c, d = reverse[i : i + 2]
        for j in range(len(a) - 1):
            slot = hem if j == 1 else color
            q.face((a[j], b[j], b[j + 1], a[j + 1]), slot)
            q.face((c[j + 1], d[j + 1], d[j], c[j]), slot)
            if i == 0:
                q.face((a[j], a[j + 1], c[j + 1], c[j]), slot)
            if i + 2 == len(stack):
                q.face((b[j + 1], b[j], d[j], d[j + 1]), slot)
        q.face((b[0], a[0], c[0], d[0]), color)
        q.face((a[-1], b[-1], d[-1], c[-1]), color)
