"""Crucible • ferric works and engineering gallery.

Two faceted, counter-raked shafts transfer their eccentric loads to a
common base. A double-height test gallery sits in the cradle between them.
Above the gallery, the unused half of the eastern roof holds a collector.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import point
from ..meridian_conservatory.casting import edge
from .atelier import hoop, ringwall, storey

# Occupied storey stations. The eastern plenum takes the final course.
# Index 11 and 12 share the continuous upper deck.
X = (4.8, 4.98, 5.36, 6.22, 6.85, 7.20, 7.27, 7.04, 6.71, 6.28, 5.87, 5.41, 5.17, 5.37, 5.56, 5.52)
SPAN = (8.0, 8.15, 7.2, 6.54, 6.0, 5.43, 5.24, 5.56, 5.88, 6.29, 6.67, 7.03, 7.0, 6.42, 5.82, 5.49)
HEIGHT = 4.4


def site(index):
    return 6.0 + index * HEIGHT


def dock(i):
    """Counter-lean in Y brings both bearings into line at transfer levels."""
    return 0.888 * np.sin(pi * (i - 2) / 9.0) if 1 < i < 11 else -0.377 if i < 2 else 0.174


def depth(i):
    return 10.26 - 1.66 * np.sin(pi * (i - 1) / 11.0) ** 2 if i < 11 else 9.37 - 0.48 * (i - 11)


def inclined(q, low, upper, w, d, coat, n=0.0):
    q.brace(low, upper, w, d, coat, bevel=n, up=(0.0, 1.0, 0.0))


def truss(p, s):
    """Outer box chords, braces and replaceable ceramic radiation fins."""
    a = p.place(mirror=s < 0.0)
    index = np.arange(len(X))
    z = 6.0 + HEIGHT * (index + 0.3)
    x = np.asarray(X) + 0.5 * np.asarray(SPAN) - 0.348
    y = np.array([dock(i) for i in index]) * s
    d = np.array([depth(i) for i in index]) * 0.445
    z[0] = 5.793
    z[-1] = 76.551 if s < 0 else 72.19
    x[-1] -= 0.243
    z[-2] -= 0.42 if s > 0 else 0.0
    stations = point(x, y, z)
    # A central cast tube carries the service lifts. Horizontal collars
    # at each storey step keep the diagonal cage continuous.
    q = a.place()
    section = edge(1.469, 2.964, 0.364)
    shape = point(*section.T, 0.0)[None, :, :] + stations[:, None, :]
    q.loft(shape, "shadow", smooth=False)
    for j in (-1, 1):
        points = stations + point(0.028, j * d, 0.0)
        shape = point(*edge(1.042, 1.214, 0.199).T, 0.0)[None, :, :] + points[:, None, :]
        q.loft(shape, "bronze", smooth=False)
        tape = point(*edge(0.531, 0.233, 0.067).T, 0.0)[None, :, :] + points[:, None, :] + [0.0, j * 0.608, 0.0]
        if not p.collision:
            q.loft(tape, "hull", smooth=False)
        for i in range(0, 14, 2):
            stem = points[i]
            elbow = stations[i + 1] + [0.386, 0.0, 0.012]
            tip = points[i + 2]
            for end in (stem, tip):
                inclined(q, end, elbow, 0.683, 0.564, "steel")
                if not p.collision:
                    inclined(q, end + [0.319, 0.0, 0.0], elbow + [0.319, 0.0, 0.0], 0.194, 0.318, "orange")
            if p.collision:
                continue
            q.tile(stem, (1.382, 1.556, 1.029), "steel", 0.258, 0.094, 1)
            q.block(stem + [0.521, j * 0.042, 0.0], (0.417, 1.111, 0.589), "cobalt")
            q.block(stem + [0.0, j * 0.782, 0.0], (0.861, 0.1, 0.121), "warm")
            for dz in (-0.286, 0.286):
                q.block(stem + [0.0, j * 0.691, dz], (1.226, 0.253, 0.103), "brass")
    if p.collision:
        return
    for i in range(len(X) - 1):
        # The cassette turns the same corner as the two outer chords.
        a0 = stations[i]
        a1 = stations[i + 1]
        for u in (0.091, 0.317, 0.543, 0.769):
            pos = a0 * (1.0 - u) + a1 * u
            q.block(pos + [0.68, 0.0, 0.0], (0.339, 2.126, 0.612), "cobalt")
            q.block(pos + [0.811, 0.0, 0.191], (0.293, 2.591, 0.116), "brass")
        if i % 2:
            pos = 0.95 * a0 + 0.05 * a1
            q.place(pos, pitch=90.0).disc((0.0, 0.0, 0.743), 0.883, 0.676, "bronze", 12, 0.077)
            q.place(pos, pitch=90.0).disc((0.0, 0.0, 1.087), 0.569, 0.114, "steel", 12, 0.021)


def facework(p, s):
    """Folding load paths across the south and north returns."""
    for rear in (False, True):
        q = p.place(yaw=180.0 if rear else 0.0, mirror=s < 0.0)
        # Front braces extend to both transfer levels. The casing
        # reaches into the corresponding occupied volumes.
        links = []
        for i in (1, 2, 4, 6, 8, 10, 11):
            run = 0.5 * SPAN[i]
            dx = -1.0 if i in (1, 4, 8, 11) else 1.0
            y = -6.066
            socket = np.array([X[i] + dx * run * 0.623, y, site(i) + 0.195])
            body_y = dock(i) * s - depth(i) * 0.5 + 0.47
            q.block((socket[0], 0.5 * (y + body_y), socket[2]), (0.763, body_y - y, 0.754), "cobalt")
            links.append(socket)
        for i, (lo, hi) in enumerate(zip(links[:-1], links[1:], strict=True)):
            thick = 0.764 if 1 <= i < 5 else 0.83
            inclined(q, lo, hi, thick, 0.567, "bronze")
            if not p.collision:
                inclined(
                    q,
                    lo - [0.0, 0.291, 0.0],
                    hi - [0.0, 0.291, 0.0],
                    0.477,
                    0.189,
                    "orange" if i in (1, 2, 3, 4) else "brass",
                )
                if i in (0, 2, 5):
                    inclined(q, lo - [0.0, 0.371, 0.0], hi - [0.0, 0.371, 0.0], 0.079, 0.046, "warm")
        if not p.collision:
            for j, pos in enumerate(links):
                q.tile(pos, (1.273, 1.106, 1.319), "shadow", 0.147, 0.033, 1)
                k = q.place(pos, roll=90)
                k.disc((0.0, 0.0, 0.563), 0.451, 0.097, "brass", 10, 0.015)
                k.disc((0.0, 0.0, 0.613), 0.339, 0.094, "cobalt", 8, 0.012)
                k.disc((0.0, 0.0, 0.68), 0.169, 0.048, "warm" if j % 2 == 0 else "steel", 10)
        # The front of the suspended gallery is pulled up through a
        # broad end shoe, with two tension stays over each observation room.
        anchor = np.array([7.408, -5.974, 71.369])
        end = np.array([1.571, -6.023, 54.128])
        if not p.collision:
            for v in (anchor, end):
                plate = q.place(v, roll=90.0)
                plate.disc((0.0, 0.0, 0.665), 0.469, 0.07, "cobalt", 8)
                plate.disc((0.0, 0.0, 0.707), 0.339, 0.084, "orange", 8)
                plate.disc((0.0, 0.0, 0.761), 0.2, 0.083, "warm", 8)
        for i in (-1.0, 1.0):
            off = [i * 0.231, 0.0, 0.0]
            q.rod(anchor + off, end + off, 0.128, "steel", 8)
            if not p.collision:
                q.rod(end + off, 0.87 * end + 0.13 * anchor + off, 0.195, "brass", 9)
        q.tile(end, (1.233, 1.361, 1.344), "bronze", 0.261, 0.0, 1)
        q.tile(anchor, (1.148, 1.342, 1.465), "bronze", 0.229, 0.0, 1)
        q.brace((7.177, -2.326, 71.68), anchor, 0.984, 0.912, "cobalt", bevel=0.0)
        q.brace((1.57, -3.519, 54.649), end, 0.882, 0.611, "steel", bevel=0.0)


def gallery(p):
    """Two full rows of viewing bays sit on an angular underslung cradle."""
    for i in (11, 12):
        z = site(i)
        span = 17.914 if i == 11 else 17.556
        f = edge(span, 10.019 if i == 11 else 10.575, 1.97)
        storey(p, f, z, HEIGHT, "crucible", i, lip=0.421, solid=(1, 3, 5, 7), cap="hull")
    ring = edge(15.907, 10.916, 2.32)
    # A vaned falling-keel analogue of the metal press in the west lobby.
    stations = [
        (50.01, 0.259, 0.426),
        (50.658, 0.359, 0.538),
        (51.382, 0.391, 0.579),
        (52.037, 0.486, 0.744),
        (53.64, 0.924, 0.952),
        (54.509, 1.0, 1.0),
    ]
    shape = [point(*(ring * [w, d]).T, z) for z, w, d in stations]
    p.loft(shape, "bronze" if p.collision else ["bronze", "steel", "orange", "cobalt", "bronze"], smooth=False)
    for reverse in (False, True):
        a = p.place(yaw=180.0 if reverse else 0.0)
        for s in (-1, 1):
            r = a.place(mirror=s < 0)
            start = np.array([2.123, -2.625, 50.601])
            end = np.array([6.303, -3.805, 53.936])
            inclined(r, start, end, 0.912, 0.841, "steel")
            if not p.collision:
                inclined(r, start - [0.0, 0.426, 0.0], end - [0.0, 0.426, 0.0], 0.519, 0.098, "brass")
                inclined(r, start - [0.0, 0.489, 0.0], end - [0.0, 0.489, 0.0], 0.14, 0.116, "warm")
            eave = np.array([4.227, -5.153, 58.441])
            r.block(eave, (6.317, 0.783, 0.739), "cobalt")
            if not p.collision:
                r.block(eave - [0.0, 0.427, 0.147], (6.126, 0.143, 0.167), "orange")
                for i in range(9):
                    r.block(
                        eave + [0.682 * i - 2.647, -0.41, 0.079],
                        (0.452, 0.128, 0.203),
                        "brass" if i % 3 else "warm",
                    )
    if p.collision:
        return
    a = p.place((0.0, 0.0, 50.068))
    a.disc((0.0, 0.0, -0.073), 1.988, 0.385, "shadow", 16, 0.065)
    a.disc((0.0, 0.0, -0.257), 1.328, 0.182, "bronze", 16, 0.044)
    for r in (0.396, 0.994, 1.689):
        hoop(a, (0.0, 0.0, -0.298), r, r, 0.098, "warm" if r > 1 else "orange", n=30)


def recovery(w, k, sense):
    """A turned throat with a captured, backward-swept heat-recovery rotor."""
    z = k - 0.517
    w.disc((0.0, 0.0, z - 0.216), 1.164, 0.164, "shadow", n=12, b=0.0)
    if w.collision:
        w.disc((0.0, 0.0, z + 0.032), 1.173, 0.242, "steel", n=12, b=0.0)
        return
    ringwall(
        w,
        (0.0, 0.0, z),
        [(1.013, -0.163), (1.178, -0.163), (1.201, 0.213), (1.091, 0.213), (1.009, 0.091)],
        ["shadow", "bronze", "steel", "brass", "cobalt"],
        24,
    )
    w.pot(
        (0.0, 0.0, z),
        [(-0.272, 0.319), (0.083, 0.34), (0.131, 0.317), (0.162, 0.252), (0.27, 0.187), (0.281, 0.11)],
        ["bronze", "brass", "steel", "bronze", "brass"],
        20,
    )
    w.disc((0.0, 0.0, z + 0.284), 0.094, 0.04, "warm", 16)
    hoop(w, (0.0, 0.0, z + 0.089), 1.024, 1.024, 0.034, "warm", n=24)
    t = np.linspace(0, 1, 6)
    v = np.linspace(-1, 1, 4)[:, None]
    radius = 0.28 + 0.692 * t + 0.013 * v * (1 - 2 * t)
    for i in range(11):
        a = 2 * pi * i / 11 + sense * (0.541 * t * t - 0.29 * t) + v * (0.241 + 0.038 * t)
        h = z + 0.037 * t - 0.025 * v * v + sense * v * (0.079 - 0.018 * t)
        surface = point(radius * np.cos(a), radius * np.sin(a), h)
        w.ribbon(surface, surface - [0.0, 0.0, 0.054], "steel", "cobalt", "brass")
    hoop(w, (0.0, 0.0, k - 0.251), 1.472, 1.472, 0.076, "orange", n=12)
    hoop(w, (0.0, 0.0, k * 0.772), 1.068, 1.068, 0.062, "brass", n=12)
    # These thin ribs line up with corner seams in the spun sheet.
    chest = k * 0.77
    for i in range(12):
        q = w.place(yaw=30.0 * i)
        ft = np.array([1.689, 0.0, 2.19])
        neck = np.array([1.051, 0.0, chest])
        q.brace(ft, neck, 0.114, 0.173, "cobalt" if i % 3 else "brass", bevel=0.0)
        if i % 3:
            q.brace(neck, [1.509, 0.0, k - 0.216], 0.113, 0.091, "steel", bevel=0.0)
    for i, f in enumerate((0.072, 0.165, 0.776)):
        z1 = 2.182 + (chest - 2.182) * f
        r1 = 1.71 - 0.647 * f
        hoop(w, (0.0, 0.0, z1), r1, r1, 0.057 if i != 1 else 0.039, "bronze" if i != 1 else "orange", n=12)


def baffle(w, start, stop):
    """Three deep heat shields, with open duct brackets on the inside."""
    front = start + [0.0, 0.611, 0.0]
    tip = stop + [0.0, 0.611, -0.237]
    for i in range(4):
        w.brace(front[i], tip[i], 0.218, 0.301, "steel", bevel=0.029)
    for f in (0.104, 0.541, 0.934):
        v = front + (tip - front) * f
        for i in range(3):
            a, b = v[i : i + 2] + [0.0, 0.048, 0.0]
            w.brace(a, b, 0.189, 0.244, "bronze", bevel=0.022)
    for i in (1, 2):
        for f in (0.28, 0.654):
            a = (1 - f) * front[i] + f * front[i + 1] + [0.0, 0.053, 0.0]
            b = (1 - f) * tip[i] + f * tip[i + 1] + [0.0, 0.053, 0.0]
            w.brace(a, b, 0.112, 0.154, "brass", bevel=0.0)
    # Catch brackets along the rake. Their near end is buried in the
    # return flange. The opposite foot bears on the horizontal casting.
    for v in (0.18, 0.52):
        a = front[1] + (tip[1] - front[1]) * v
        b = front[2] + (tip[2] - front[2]) * v
        seed = 0.5 * (a + b)
        for foot in (a, b):
            w.brace(foot, seed + [0.0, 0.413, -0.18], 0.178, 0.182, "cobalt", bevel=0.0)
        w.brace(seed + [0.0, 0.413, -0.18], seed + [0.0, 0.63, -0.58], 0.244, 0.301, "steel", bevel=0.035)


def kiln(p, s):
    """A split, swept roof exchanger above a recessed heat recovery crown."""
    z = 76.4 if s < 0 else 72.0
    h = 88.0 - z if s < 0 else 8.51
    q = p.place((5.446 * s, 0.112, z), mirror=s < 0.0)
    q.pot(
        (0.0, 0.0, -0.201),
        [(0.0, 2.906, 3.131), (0.587, 3.17, 3.751), (1.431, 2.666, 3.203)],
        "bronze",
        n=10,
        smooth=False,
    )
    # A pair of open throats share one casting. No closed cylinders visible
    # from orbit. A heat recovery fan sits below the upper ring.
    for j in (-1, 1):
        w = q.place((-0.318, 1.547 * j, 0.0))
        k = h * (0.51 if j * s < 0 else 0.685)
        profile = [
            (1.27, 0.973),
            (1.71, 2.182),
            (1.063, k * 0.77),
            (1.513, k - 0.221),
            (1.513, k),
            (1.263, k),
            (1.224, k - 0.239),
            (0.834, k * 0.701),
            (0.794, 2.046),
            (0.715, 0.973),
        ]
        ringwall(
            w,
            (0.0, 0.0, 0.0),
            profile,
            ["shadow", "steel", "bronze", "brass", "steel", "warm", "bronze", "shadow", "blue", "shadow"],
            n=12,
            smooth=False,
        )
        recovery(w, k, j * s)
    for side in (-1.0, 1.0):
        # Slender angular walls protect the outlets in the crosswind.
        # The taller cheek is the maximum of the physical envelope.
        ht = h if side < 0 else h * 0.734
        lower = [(-2.724, 3.094, 0.14), (-2.489, 4.025, 0.14), (0.283, 4.389, 0.14), (2.861, 3.123, 0.14)]
        upper = [
            (-0.96, 3.598, ht * 0.72),
            (-0.77, 3.887, ht * 0.736),
            (1.524, 4.192, ht * 0.858),
            (4.342, 3.37, ht),
        ]
        # Extruded in narrow, planar tapered strips to retain the rake
        # without tessellating a non-planar top.
        w = q.place(yaw=0 if side < 0 else 180.0, mirror=side > 0)
        start = np.array(lower) * [1.0, -1.0, 1.0]
        stop = np.array(upper) * [1.0, -1.0, 1.0]
        top = np.stack([start, 0.543 * start + 0.457 * stop, stop])
        bottom = top + [0.0, 0.611, 0.0]
        w.ribbon(top, bottom, "bronze", "shadow", "brass")
        if not p.collision:
            baffle(w, start, stop)
            for index in range(4):
                w.brace(start[index], stop[index] - [0.0, 0.0, 0.153], 0.34, 0.341, "steel", bevel=0.035)
            for i, t in enumerate(np.linspace(0.1, 0.958, 11)):
                v = start * (1.0 - t) + t * stop
                for j in range(3):
                    u = v[j] - [0.0, 0.081, 0.0]
                    y = v[j + 1] - [0.0, 0.081, 0.0]
                    w.brace(u, y, 0.242, 0.174, "orange" if i == 8 else "warm" if i == 9 else "cobalt", bevel=0.0)


def build(p, g):
    for i in (0, 1):
        f = edge(17.266 + i * 0.971, 10.421 + 0.441 * i, 2.074)
        storey(p, f, site(i), HEIGHT, g.family, i, lip=0.441, solid=(3, 7), cap="hull")
    for i in (*range(2, 11), 13, 14, 15):
        for s in (-1.0, 1.0):
            if i == 15 and s > 0:
                continue
            a = p.place((s * X[i], s * dock(i), 0.0), mirror=s < 0)
            f = edge(SPAN[i], depth(i), min(1.361, SPAN[i] * 0.187))
            storey(
                a,
                f,
                site(i),
                HEIGHT,
                g.family,
                i + int(s),
                lip=0.25,
                solid=(1, 2, 3),
                cap="hull" if i in (4, 9, 14) else None,
            )
    for s in (-1.0, 1.0):
        truss(p, s)
        facework(p, s)
        kiln(p, s)
    gallery(p)
    hearth(p)
    braces(p)
    service(p)


def hearth(p):
    """The ribbed underside is visible from the street along the slot."""
    a = p.place((0.0, 0.0, 49.39))
    a.pot(
        (0.0, 0.0, 0.0),
        [
            (-2.678, 0.817),
            (-2.403, 1.23),
            (-2.044, 1.28),
            (-1.706, 1.929),
            (-0.958, 2.323),
            (0.211, 2.238),
            (1.576, 1.898),
        ],
        "bronze" if p.collision else ["steel", "orange", "brass", "shadow", "bronze", "steel"],
        16,
    )
    for s in (-1.0, 1.0):
        for d in (-1.0, 1.0):
            a.brace(
                (s * 1.332, d * 1.068, -1.056), (s * 6.387, d * 3.644, 4.897), 0.484, 0.42, "bronze", bevel=0.0
            )
    if p.collision:
        return
    for h, r, col in ((-0.566, 2.271, "warm"), (-1.53, 2.04, "brass"), (-2.273, 1.241, "warm")):
        hoop(a, (0.0, 0.0, h), r, r, 0.102, col, n=32)
    for i in range(16):
        b = a.place(yaw=22.5 * i)
        b.brace((1.978, 0.0, -1.69), (2.656, 0.0, 1.16), 0.356, 0.283, "cobalt", bevel=0.041)
        b.brace((2.315, 0.0, -0.667), (2.627, 0.0, 0.674), 0.117, 0.246, "orange", bevel=0.0)
        b.brace((2.634, 0.0, 1.033), (1.763, 0.0, 1.844), 0.183, 0.213, "steel", bevel=0.013)


def braces(p):
    # Longitudinal channels below the widened inspection gallery.
    for s in (-1.0, 1.0):
        a = p.place(yaw=180 if s < 0 else 0.0)
        for flip in (True, False):
            q = a.place(mirror=flip)
            x = 0.5 * X[3]
            lo = (x - 0.164, -5.529, 14.49)
            hi = (x + 0.674, -4.014, 19.232)
            inclined(q, lo, hi, 0.826, 0.764, "cobalt")
            if p.collision:
                continue
            # Return from the outward-facing brace to the load wall.
            q.block((x + 0.207, -3.818, 18.613), (1.344, 2.882, 0.688), "bronze")
            for j in range(5):
                d = np.array([2.978 + j * 0.671, -5.618, 10.032])
                q.block(d, (0.212, 0.411, 0.526), "brass")
                q.block(d - [0.0, 0.114, 0.067], (0.151, 0.29, 0.286), "warm")
            q.block((4.312, -5.319, 10.062), (4.119, 0.568, 0.697), "cobalt")


def service(p):
    """A split process header bridges both return pipes. A walk is left
    around it on the upper and lower tie decks."""
    from ..kharis_windworks.clay import path

    for n, z in enumerate((14.8, 63.2)):
        a = p.place((0.0, 0.19, z), yaw=180 if n else 0.0)
        a.tile((0.0, 0.0, 0.14), (2.89, 7.219, 0.47), "cobalt", 0.516, 0.0, 1)
        a.tile((0.0, 0.0, 0.619), (2.288, 4.783, 0.974), "bronze", 0.383, 0.0, 1)
        for d in (-1.0, 1.0):
            b = a.place(mirror=d < 0)
            for y in (-1.32, 1.32):
                b.tube(
                    path(
                        (0.64, y, 0.92),
                        (0.67, y, 1.678),
                        (1.238, y, 1.914),
                        (1.581, y, 1.96),
                        (3.6, y, 1.96),
                        n=7,
                    ),
                    0.211,
                    "steel",
                    n=8,
                )
                if not p.collision:
                    b.place((1.667, y, 1.939), pitch=90.0).disc((0.0, 0.0, 0.0), 0.316, 0.213, "brass", n=10)
        if p.collision:
            continue
        a.tile((0.0, 0.0, 1.09), (1.846, 4.373, 0.201), "shadow", 0.184, 0.039, 1)
        for i in range(9):
            a.block((0.0, -0.45 * 4 + 0.45 * i, 1.215), (1.634, 0.225, 0.121), "warm" if i in (1, 7) else "brass")
        for d in (-1.0, 1.0):
            y = 3.982 * d
            a.rod((-3.621, y, 1.153), (3.621, y, 1.153), 0.065, "brass", n=8)
            a.rod((-3.621, y, 0.615), (3.621, y, 0.615), 0.034, "steel", n=7)
            for x in np.linspace(-3.6, 3.6, 7):
                a.rod((x, y, -0.047), (x, y, 1.17), 0.063, "steel", n=8)
    # Split bearing plates expose the cable path above the occupied span.
    for side in (-1.0, 1.0):
        a = p.place(yaw=180.0 if side < 0 else 0.0)
        for sign in (-1.0, 1.0):
            q = a.place(mirror=sign < 0.0)
            q.brace((6.902, -3.494, 68.834), (7.404, -5.982, 71.334), 0.43, 0.481, "bronze", bevel=0.0)
            if not p.collision:
                for i in (0.0, 1.0, 2.0):
                    q.rod(
                        (7.439, -5.809, 71.347 - 0.427 * i),
                        (7.056, -2.371, 71.712 - 0.427 * i),
                        0.109,
                        "brass" if i == 1 else "steel",
                        n=8,
                    )
