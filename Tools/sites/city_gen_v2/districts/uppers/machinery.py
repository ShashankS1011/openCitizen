"""Massing fitted to the exposed returns of the old MC6 shells.

No openings in the primary cores. Sheltered mechanical spaces follow the
external ducts, the original service floors and the opaque blank shoulders.
The wall planes below are measured in the host GLB, independently of yaw.
"""

from __future__ import annotations

from math import cos, pi, sin, sqrt
from Tools.sites.city_gen_v2.waterfront_mesh import rect
from Tools.sites.city_gen_v2.windward.frames import battered


def shell(p, rings, coat, *, cut=0.118):
    """Cross sections give height, lateral centre, width, back and forward reach."""
    p.loft(
        [rect(x, -(back + reach) * 0.5, z, w, reach - back, cut, 2) for z, x, w, back, reach in rings],
        coat,
    )


def exchanger(q, w, h, *, guard=True):
    """Inclined gills seated in a beveled dark well, behind two curved forearms."""
    q.box(0.0, -0.066, 0.0, w, 0.222, h, q.graphite, cut=0.077)
    q.box(0.0, -0.16, 0.0, w - 0.609, 0.15, h - 0.77, q.darkport)
    count = max(4, int(h / 1.44))
    step = (h - 1.678) / count
    for k in range(count):
        z = (k - (count - 1) * 0.5) * step
        width = w - 0.913
        q.loft(
            [
                rect(0.0, -0.708, z - 0.18, width, 0.919, 0.156),
                rect(0.0, -0.427, z + 0.216, width, 0.531, 0.098),
            ],
            q.steel if k % 4 == 3 else q.slate,
        )
        if k % 4 == 2:
            q.box(0.0, -0.29, z + 0.397, width * 0.686, 0.147, 0.104, q.warm)
    for side in (-1.0, 1.0):
        x = side * (w * 0.5 - 0.117)
        q.box(x, -0.462, 0.0, 0.56, 1.084, h + 0.261, q.slate, cut=0.141)
        q.box(x, -1.02, 0.0, 0.34, 0.143, h + 0.105, q.bronze, cut=0.031)
        if guard:
            path = (
                (-0.461, 0.872, 0.67),
                (-0.334, 1.204, 0.77),
                (0.284, 1.75, 0.71),
                (0.482, 0.655, 0.51),
            )
            shell(q, [(z * h, x, a, -0.042, b) for z, b, a in path], q.cobalt)
            shell(q, [(z * h, x, a * 0.54, b - 0.106, b + 0.144) for z, b, a in path], q.steel, cut=0.062)
    for sign in (-1.0, 1.0):
        q.box(0.0, -0.523, sign * (h * 0.5 - 0.007), w + 0.97, 1.284, 0.451, q.slate, cut=0.161)
        q.box(0.0, -1.161, sign * (h * 0.5 - 0.007), w + 0.12, 0.147, 0.218, q.bronze)


def cape(p):
    """A pressure manifold beneath the projecting shoulder, clear of the hood."""
    for sign in (-1.0, 1.0):
        for front in (True, False):
            direct = 0 if front else 180.0
            offset = 31.5 if front else 29.0
            # The shoulder *widens* over the podium to its waist at +32 m.
            slope = (-7.0 if front else -5.0) / 36.0
            axis = battered(p.moved(x=sign * 36.5, yaw=direct), offset, slope, 32.0)
            exchanger(axis.moved(z=24.58), 5.31, 10.711, guard=False)
            for side in (-1.0, 1.0):
                rib = axis.moved(side=side)
                course = (
                    (16.78, 2.34, 1.86, 0.527),
                    (18.64, 2.64, 1.88, 0.92),
                    (22.89, 4.42, 1.45, 1.56),
                    (29.83, 4.79, 1.472, 2.022),
                    (31.33, 4.79, 2.01, 1.07),
                )
                shell(rib, [(z, x, w, -0.116, d) for z, x, w, d in course], p.slate)
                shell(rib, [(z, x, w * 0.61, d - 0.204, d + 0.23) for z, x, w, d in course], p.steel)
                shell(
                    rib,
                    [(z, x, w * 0.147, d + 0.172, d + 0.261) for z, x, w, d in course],
                    p.bronze,
                    cut=0.032,
                )
                for z in (20.77, 27.441):
                    rib.box(4.72, -0.531, z, 0.24, 1.17, 0.22, p.graphite)
                    rib.box(5.948, -0.383, z, 0.37, 0.999, 4.166, p.bronze, cut=0.091)
            axis.box(0.0, -0.733, 30.639, 13.05, 1.827, 0.618, p.slate, cut=0.468, segments=3)
            axis.box(0.0, -1.636, 30.596, 6.99, 0.141, 0.142, p.warm)
            axis.box(0.0, -0.304, 17.265, 7.41, 0.741, 0.71, p.graphite, cut=0.255)
        # A pair of external ducts down the two terminal edges on each flank.
        # They frame and feed the retained turbine bank in the centre.
        local = p.moved(x=44.0 * sign, yaw=90.0 * sign, side=sign)
        for x in (-26.79, 25.06):
            q = local.moved(x=x)
            q.box(0.0, -0.143, 53.72, 2.28, 0.428, 71.31, p.graphite, cut=0.188)
            for u in (-0.49, 0.49):
                q.drum(u, -0.52, 54.0, 0.373, 0.372, 70.27, p.bronze, 12)
            # Bridge the existing bronze and pearl seams at their exact levels.
            for z in (20.34, 30.18, 46.18, 62.18, 78.18, 88.11):
                q.box(0.0, -0.409, z, 2.632, 1.264, 0.452, p.slate, cut=0.205)
                q.box(0.0, -0.99, z, 1.986, 0.304, 0.283, p.steel, cut=0.091)
            for z in (37.061, 70.31):
                q.box(0.0, -0.522, z, 2.296, 1.791, 3.967, p.slate, cut=0.499, segments=3)
                for j in range(4):
                    q.box(0.0, -1.435, z + (0.632 * j - 0.948), 1.288, 0.167, 0.245, p.steel)


def slate(p):
    """External condenser stacks with deep intakes between the old banks."""
    for sign in (-1.0, 1.0):
        q = battered(p.moved(yaw=90.0 * sign), 35.0, 2.0 / 110.0, 16.0)
        for lo, hi in ((19.0, 45.74), (66.6, 85.39), (106.56, 121.17)):
            mid = (lo + hi) * 0.5
            inner = q.moved(z=mid)
            exchanger(inner, 8.44, hi - lo - 2.55)
            for side in (-1.0, 1.0):
                brace = inner.moved(side=side)
                brace.beam(
                    (0.317, -1.774, (hi - lo) * 0.217),
                    (5.751, 0.093, (hi - lo) * 0.39),
                    0.327,
                    p.steel,
                    depth=0.33,
                )
                brace.beam(
                    (0.317, -1.774, -(hi - lo) * 0.216),
                    (5.82, 0.076, -(hi - lo) * 0.311),
                    0.327,
                    p.steel,
                    depth=0.33,
                )
            inner.box(0.0, -1.738, 0.0, 0.876, 0.723, (hi - lo) * 0.523, p.bronze, cut=0.177, segments=2)
            inner.box(0.0, -2.105, 0.0, 0.407, 0.176, (hi - lo) * 0.461, p.steel)
        for end in (-1.0, 1.0):
            # Measured 45-degree chamfer. A fin tapers into the sloping
            # mechanical floor before the upper hood begins at z=126.
            frame = p.moved(x=31.5 * sign, y=19.5 * end, yaw=90.0 * sign + 45.0 * sign * end)
            plane = battered(frame, 0.0, 3.5 / (sqrt(2) * 110.0), 16.0)
            for j in range(4):
                lo = 19.122 + j * 26.27
                seg = plane.moved(z=lo)
                shell(
                    seg,
                    [
                        (0.0, 0.0, 1.06, -0.118, 0.54),
                        (3.0, 0.0, 1.927, -0.292, 1.15),
                        (19.0, 0.0, 1.681, -0.367, 1.89),
                        (24.51, 0.0, 0.893, -0.112, 0.49),
                    ],
                    p.slate,
                )
                shell(
                    seg,
                    [(3.01, 0.0, 1.161, 0.92, 1.311), (18.98, 0.0, 0.706, 1.796, 2.042)],
                    p.steel,
                    cut=0.069,
                )
                for offset in (4.0, 18.0):
                    seg.box(0.0, -0.632, offset, 2.093, 1.574, 0.303, p.graphite, cut=0.21)
                    seg.box(0.0, -1.477, offset, 0.966, 0.261, 0.129, p.bronze)


def sister(p):
    """Polished corner fins on the residential tower's unserviced return."""
    for x in (-1.0, 1.0):
        # Each side has an original beam on the front corner and a bank
        # of adjustable blades on its flank. Reserve those two surfaces.
        for y in (-1.0, 1.0):
            q = battered(p.moved(x=21.75 * x, y=15.816 * y, yaw=90.0 * x), 0.0, 1.5 / 122.0, 12.0)
            points = [
                (17.1, 0.0, 0.726, -0.12, 0.514),
                (20.3, 0.0, 1.008, -0.18, 1.219),
                (57.3, 0.0, 0.822, -0.13, 0.684),
                (69.6, 0.0, 1.11, -0.14, 0.966),
                (110.4, 0.0, 0.697, -0.108, 1.38),
                (120.8, 0.0, 0.542, -0.112, 0.451),
            ]
            shell(q, points, p.slate)
            shell(
                q,
                [(z, 0.0, w * 0.51, d - 0.123, d + 0.124) for z, _, w, _, d in points],
                p.steel,
                cut=0.056,
            )
            for k in range(6):
                z = 29.0 + 17.0 * k
                q.box(0.0, -0.269, z, 1.088, 0.856, 1.362, p.graphite, cut=0.182)
                q.box(0.0, -0.664, z, 0.864, 0.113, 0.101, p.bronze)
        # The long recessed loggia looks out between the two side shells.
        # A curved rib ties the back of the core into its floor transfers.
        q = battered(p.moved(x=15.3 * x, yaw=180.0, side=x), 21.25, 1.25 / 122.0, 12.0)
        for j in range(6):
            z = 30.0 + 18.0 * j
            q.box(0.0, -0.154, z, 3.265, 0.647, 0.728, p.bronze, cut=0.175)
            q.box(0.0, -0.486, z, 3.03, 0.232, 0.387, p.hull, cut=0.06)
            q.box(0.0, -0.592, z, 1.2, 0.065, 0.115, p.warm)
            pts = [
                (-0.162, -0.184, z),
                (-0.31, -0.99, z - 1.616),
                (-0.678, -1.172, z - 5.381),
                (-0.67, -0.826, z - 9.243),
                (-0.15, 0.096, z - 12.22),
            ]
            for a, b in zip(pts, pts[1:]):
                q.beam(a, b, 0.317, p.slate, depth=0.524)


def wing(p):
    """A tall, bifurcated tail on each end of the curved residential gallery."""
    theta = 36.5 * pi / 180.0
    cx, cy = sin(theta) * 61.0, 60.0 - cos(theta) * 61.0
    for side in (-1.0, 1.0):
        end = p.moved(side=side).moved(cx, cy, yaw=-36.5)
        cap = battered(end.moved(yaw=180.0), 16.5, 2.0 / 84.0, 8.0)
        # The side louvres remain open. Stack the collars on the adjacent
        # slab datum and draw the end profile in two expanding arcs.
        cap.box(0.0, -0.051, 50.7, 3.18, 0.33, 61.87, p.graphite, cut=0.146)
        for flank in (-1.0, 1.0):
            q = cap.moved(side=flank)
            edge = []
            for k in range(13):
                f = k / 12.0
                arc = sin(pi * f)
                edge.append(
                    (
                        18.74 + 64.13 * f,
                        0.792 + 2.513 * arc**1.3,
                        0.744 + 0.404 * arc,
                        0.712 + 1.042 * arc,
                    )
                )
            shell(q, [(z, x, w, -0.116, d) for z, x, w, d in edge], p.cobalt)
            shell(q, [(z, x, w * 0.596, d - 0.082, d + 0.194) for z, x, w, d in edge], p.hull, cut=0.046)
            q.box(0.452, -0.218, 50.26, 0.389, 0.306, 58.16, p.bronze, cut=0.078)
            for k in range(8):
                z = 24.83 + 7.8 * k
                q.box(0.452, -0.354, z, 0.157, 0.119, 3.99, p.warm if k % 3 == 0 else p.steel)
        for k in range(1, 9):
            z = 14.0 + 7.8 * k
            w = 3.58 + 4.18 * sin(k * pi / 9.0)
            cap.box(0.0, -0.728, z, w, 1.826, 0.391, p.slate, cut=0.289, segments=3)
            cap.box(0.0, -1.619, z, w * 0.839, 0.313, 0.266, p.bronze, cut=0.069)
        # Cast vanes on the outboard flank finish well below the roof.
        # The source has working intakes at +28..44 and +58..74 metres.
        sidewall = battered(end.moved(yaw=90.0), 8.0, 1.25 / 84.0, 8.0)
        for j, z in enumerate((23.67, 51.02, 79.28)):
            w = 7.42 if j != 1 else 8.32
            q = sidewall.moved(x=6.41, z=z)
            shell(
                q,
                [
                    (-2.186, 0.0, w - 0.849, -0.131, 0.858),
                    (-0.618, 0.0, w + 0.848, -0.082, 1.31),
                    (0.324, 0.0, w + 0.181, -0.028, 1.353),
                    (2.023, 0.0, w - 0.909, -0.131, 0.636),
                ],
                p.slate,
            )
            for i in range(4):
                q.box((i - 1.5) * 1.412, -1.262, -0.166, 0.513, 0.448, 1.796, p.steel, cut=0.122)
            q.box(0.112, -1.43, -0.274, w + 0.316, 0.29, 0.34, p.bronze, cut=0.113)
