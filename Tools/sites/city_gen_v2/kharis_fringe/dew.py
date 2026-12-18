"""The high water court. A bent rack of cold leaves over a buried still."""

from __future__ import annotations

from math import pi
import numpy as np

from ..kharis_windworks.clay import point, path
from ..kharis_street.sections import SIDES, boss, lip
from .forms import fired, roundel, connector, plate, buttress, spring


def heel(p, c):
    fired(
        p,
        [
            (-1.52, 3.52),
            (-0.15, 3.56),
            (0.27, 3.35),
            (0.36, 3.29),
            (0.47, 3.24),
            (0.58, 3.19),
            (2.41, 2.91),
            (2.72, 3.06),
            (2.88, 3.11),
            (3.02, 2.99),
            (3.09, 2.94),
            (3.43, 2.73),
            (3.51, 2.62),
        ],
        ["adobe", "adobe", "lime", "adobe", "sand", "sand", "sand", "lagoon", "lime", "lime", "adobe", "sand"],
        n=48,
    )
    c.pot((0.0, 0.0, 0.0), [(-1.52, 3.48), (0.18, 3.32), (2.62, 2.97), (2.89, 3.08), (3.49, 2.63)], "iron", 20)
    for i in range(6):
        a = 60 * i
        q = p.place(yaw=a)
        r = c.place(yaw=a)
        buttress(q, (2.83, 0.0, 0.0), 0.0, 2.64, 0.51, -1.5, 1.57, 0.42, "adobe", "lime")
        r.brace((3.54, 0.0, -1.42), (3.04, 0.0, 2.55), 0.69, 1.04, "iron", bevel=0.0)
        q = q.place(yaw=30.0)
        q2 = q.place((0.0, 0.0, 0.0), yaw=-90.0)
        if i == 1:
            # Flush, removable inspection door with a reading drum above it.
            cover = q2.front(0.0, 3.026, 1.29)
            cover.tile((0.0, 0.0, 0.054), (1.62, 1.78, 0.43), "bronze", 0.143, 0.057, 3, rim="brass")
            cover.tile((0.0, 0.0, 0.263), (1.46, 1.63, 0.132), "lagoon", 0.118, 0.046, 3, rim="sand")
            for j in range(3):
                lip(cover, (0.0, -0.37 + 0.218 * j, 0.339), (1.14, 0.148, 0.081), "iron", "bronze", 0.021)
                lip(cover, (0.0, -0.312 + 0.218 * j, 0.402), (1.22, 0.058, 0.109), "bronze", "brass", 0.013)
            boss(cover, (-0.26, 0.466, 0.354), 0.261, "lime", 6)
            for u in (0.19, 0.42):
                connector(cover, (u, 0.29, 0.43), (u, 0.66, 0.43), 0.063, "brass", "iron", n=8)
                for y in (0.28, 0.67):
                    cover.rod((u, y, 0.3), (u, y, 0.43), 0.067, "bronze", 7)
            for s in SIDES:
                for t in SIDES:
                    cover.disc((0.58 * s, 0.68 * t, 0.348), 0.06, 0.057, "iron", n=6, b=0.0)
        else:
            plate(q2, (0.0, 3.08, 1.56), 0.69, 0.39, "bronze", "brass", n=7)
            # Vents empty onto short clay catches. The spout bends into
            # the buried collector behind the step of the plinth.
            drain = path((0.0, 3.15, 0.97), (0.0, 3.39, 0.72), (0.0, 3.41, 0.29), (0.0, 3.32, -0.09), n=9)
            q2.tube(drain, 0.107, "bronze", n=9)
            q2.tile((0.0, 3.167, 0.889), (0.74, 0.284, 0.149), "adobe", 0.06, 0.029, 2, rim="brass")
            for k in SIDES:
                q2.rod((0.282 * k, 3.04, 0.85), (0.223 * k, 3.264, 1.01), 0.048, "brass", 7)
    # One valve to each side, brass service line back into the sand.
    for side in SIDES:
        q = p.place(yaw=31.0 * side)
        spout = path((0.0, 2.41, 3.22), (0.0, 3.91, 3.67), (0.0, 4.05, 2.32), (0.0, 4.07, 1.97))
        q.tube(spout, 0.256, "bronze", n=12)
        q.disc((0.0, 4.07, 1.87), 0.39, 0.66, "iron", n=14, b=0.09)
        connector(q, (0.0, 4.07, -0.98), (0.0, 4.07, 1.83), 0.29, "bronze", "brass")
        q.disc((0.0, 4.07, 0.02), 0.49, 0.8, "adobe", n=12, b=0.056)
        q.rod((0.0, 4.32, 1.99), (0.0, 4.61, 1.99), 0.107, "brass", n=10)
        q2 = q.front(0.0, 4.528, 1.99)
        boss(q2, (0.0, 0.0, 0.0), 0.243, "brass", 5)
        roundel(q2, 0.31, 0.093, 0.031, "lagoon", 20)
        for a in (0.0, 120.0, 240.0):
            q2.place(yaw=a).rod((0.105, 0.0, 0.087), (0.31, 0.0, 0.095), 0.029, "bronze", 7)
        c.place(yaw=31.0 * side).rod((0.0, 4.07, -0.84), (0.0, 4.07, 3.04), 0.341, "iron", 8)
    roundel(p, 2.97, 3.08, 0.083, "bronze", 44, 8)
    p.pot(
        (0.0, 0.0, 0.0),
        [
            (3.32, 2.51),
            (3.58, 2.58),
            (3.73, 2.48),
            (3.77, 2.11),
            (4.52, 1.91),
            (4.61, 2.11),
            (4.82, 2.08),
            (5.32, 1.46),
        ],
        ["iron", "brass", "iron", "bronze", "bronze", "brass", "iron"],
        n=36,
    )
    c.pot((0.0, 0.0, 0.0), [(3.39, 2.48), (3.79, 2.36), (5.32, 1.55)], "iron", 14)
    for i in range(16):
        q = p.place(yaw=i * 22.5)
        q.rod((2.22, 0.0, 3.62), (1.82, 0.0, 4.76), 0.127, "bronze", n=8)
        if i % 2:
            q.disc((2.33, 0.0, 3.77), 0.091, 0.16, "brass", n=6, b=0.0)


def blade(u, side):
    """Profile stations along each cheek, from pivot to broken crown."""
    u = np.asarray(u)
    fan = np.sin(0.848 * pi * u)
    x = side * (1.44 + 2.97 * fan + u * 0.34) - 1.71 * u**2 + 0.39 * side * np.sin(1.25 * pi * u)
    y = -0.2 - 1.34 * np.sin(0.931 * pi * u) + 2.68 * u**3
    z = 4.54 + u * 16.91
    return point(x, y, z)


def cheek(p, c, side):
    # Dry-jointed ceramic troughs collect water from the serrated slats.
    end = 1.135 if side < 0.0 else 0.963
    t = np.linspace(0.0, end, 33)
    radii = np.clip(1.0 - t * 0.6, 0.27, 1.0)
    q = blade(t, side)
    w = radii + 0.53
    d = 2.64 * radii + 0.84
    spring(p, q, w, d, "lime", bevel=0.131)
    spring(c, q[::4], w[::4], d[::4], "iron", bevel=0.0)
    for sign in SIDES:
        lipline = q + point(0.0, sign * (d * 0.5 - 0.063), 0.0)
        p.tube(lipline, 0.14 + 0.087 * radii, "bronze", n=10)
        # Scale on the side of the clay casting comes in short fitted
        # segments. The intervening pale courses remain in the joint.
        for j in range(2, 30, 4):
            a = slice(j, j + 4)
            seam = q[a] + point(side * (w[a] * 0.5 - 0.053), sign * 0.25 * d[a], 0.0)
            p.tube(seam, 0.126, "lagoon" if j in (10, 14, 26) else "sand", n=8)
    guard = q + point(side * (w * 0.5 + 0.053), 0.0, 0.0)
    p.tube(guard, 0.164 + 0.067 * radii, "brass", n=9)
    for i in range(2, 32, 4):
        p.rod(guard[i] - (0.0, 0.0, 0.105), guard[i] + (0.0, 0.0, 0.105), 0.274, "bronze", n=10)
        p.rod(q[i] + (side * 0.38, 0.0, 0.0), guard[i], 0.15, "bronze", n=8)
    # The pair of forward prongs stop at different elevations.
    q0 = blade(end - 0.073, side)
    q1 = blade(end + 0.008, side)
    q2 = q1 + [-0.22, 0.5, 0.49]
    spring(p, np.array([q0, q1, q2]), [1.0, 0.94, 0.52], [1.95, 1.67, 0.41], "lagoon", bevel=0.107)
    p.rod(q1, q2 + (-0.11, 0.63, 0.38), 0.138, "brass", n=9)
    # Raked risers behind the casting take the load back to a cast shoe.
    at = blade(0.36, side)
    connector(p, (1.06 * side, -1.0, 4.19), at - (0.0, 0.63, 0.28), 0.34, "iron", "brass")
    boss(p.front(side * 2.12, 0.91, 5.15), (0.0, 0.0, 0.0), 0.734, "lagoon", 8)
    c.rod((1.21 * side, -1.0, 4.25), at - (0.0, 0.63, 0.28), 0.36, "iron", 6)


def dewcomb(m):
    p, c = m.pair()
    heel(p, c)
    for side in SIDES:
        cheek(p, c, side)
    # Each lamella is a rain lip over a deeply recessed second return.
    # Let sunlight pass between them. The raked tips reach forward and
    # rise as the collector curves, overhanging the edge of each trough.
    for j, u in enumerate(np.linspace(0.11, 0.947, 15)):
        left = blade(u, -1.0)
        right = blade(u, 1.0)
        mid = (left + right) * 0.5
        a = np.linspace(-1.0, 1.0, 13)
        axis = mid + point(
            a * (right[0] - left[0]) * 0.5,
            0.49 + 0.432 * (1.0 - a * a) + 0.071 * np.sin(pi * a),
            -0.32 * (1.0 - a * a) + 0.128 * a,
        )
        # Spring's section is in the YZ plane here.
        v = point(0.0, 0.36, 0.132)
        cross = point(0.0, 0.5 + 0.48 * u, 0.39)
        spring(
            p,
            axis + v,
            0.173,
            0.63 + 0.73 * u,
            "lagoon" if j in (2, 3, 9, 13) else "bronze",
            bevel=0.048,
            forward=(0.0, 0.93, 0.37),
        )
        p.tube(axis + v + 0.492 * cross, 0.076, "brass" if j % 5 == 1 else "lime", n=8)
        p.tube(axis - v * 0.38 - (0.0, 0.35, 0.11), 0.158, "iron", n=8)
        if j % 2:
            for k in (3, 6, 9):
                p.rod(axis[k] + v, axis[k] - v * 0.38 - (0.0, 0.35, 0.11), 0.054, "bronze", n=6)
        if j % 2 == 0:
            c.brace(left + (0.0, 0.49, 0.06), right + (0.0, 0.49, 0.06), 1.21, 0.238, "iron", bevel=0.0)
    # Rear collection pipes converge at a single service port.
    for t in (0.871, 0.546, 0.285):
        left, right = blade(t, -1.0), blade(t, 1.0)
        connector(p, left - (0.0, 0.684, 0.0), right - (0.0, 0.684, 0.0), 0.196, "iron", "brass", n=11)
    for i in range(5):
        f = i * 0.195 + 0.114
        t = np.linspace(0.051, 0.87, 23)
        left = blade(t, -1.0)
        right = blade(t, 1.0)
        line = left * (1.0 - f) + right * f + point(0.0, -0.89 + np.square(t) * 0.35, 0.0)
        p.tube(line, 0.123, "brass" if i % 2 else "bronze", n=8)
        for j in (7, 15):
            p.rod(line[j] - (0.0, 0.0, 0.079), line[j] + (0.0, 0.0, 0.079), 0.182, "iron", 8)
        p.rod(line[0], (line[0, 0], line[0, 1], 4.44), 0.132, "bronze", 9)
    # Hinged vanes on the upper service side, joined by short links.
    last = None
    for i, t in enumerate((0.748, 0.847, 0.946, 1.046)):
        cheek_at = blade(t, -1.0)
        root = cheek_at + (-0.623, 0.17, 0.0)
        connector(p, cheek_at, root + (-0.3, 0.0, 0.0), 0.289, "bronze", "brass", n=10)
        pivot = p.place(root, yaw=11.0, pitch=22.0 + i * 2.6)
        edge = (-1.55 - 0.14 * i, 0.0, 0.0)
        pivot.rod((0.0, 0.0, 0.0), edge, 0.12, "iron", n=9)
        pivot.tile(
            (edge[0] * 0.5, 0.0, 0.0), (-edge[0] - 0.28, 1.14, 0.106), "lagoon", 0.22, 0.034, 3, rim="brass"
        )
        for s in SIDES:
            pivot.brace((-0.22, 0.0, 0.0), (0.61 * edge[0], 0.571 * s, 0.0), 0.13, 0.176, "bronze", bevel=0.024)
        if last is not None:
            p.tube(path(last, last + (-0.21, -0.03, 1.1), pivot.at(edge)), 0.048, "iron", n=7)
        last = pivot.at(edge)
    # Cables to a ceramic comb guard on the high side.
    pivot = blade(1.06, -1.0) + (-0.16, -0.56, 0.13)
    for offset in (-0.36, 0.0, 0.36):
        p.tube(
            path(
                pivot + (0.0, offset, 0.0),
                (-4.05, -3.27 + offset, 19.46),
                blade(0.68, 1.0) + (0.0, offset - 0.74, 0.0),
            ),
            0.045,
            "iron",
            n=6,
        )
