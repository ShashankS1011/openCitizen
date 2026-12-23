#!/usr/bin/env python3
"""Wyvern split intake, swept wing shoulders and folding heat exchangers.

Generate on the CPU with Python and NumPy. Airframe coordinates are metres, X forward,
Y port and Z up. Unreal mirrors the transverse axis. Both gates share a hinge across the
ship. Each radiator mates to a separate bearing, just behind the inboard spoiler.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .build_wyvern_refit import X, Y, Z, PALETTE, YARD, mark, crest, _latch
    from .wyvern_refit_mesh import Glb, Mesh, ring, norm
    from . import wyvern_prow as prow
else:
    import wyvern_panelwork as pw
    from build_wyvern_refit import X, Y, Z, PALETTE, YARD, mark, crest, _latch
    from wyvern_refit_mesh import Glb, Mesh, ring, norm
    import wyvern_prow as prow


OUTPUT = YARD / "wyvern_induction"
PIVOT = (4.487, 3.786, 1.316)
HINGE = 0.432
OPEN_DEG = 66.0


def _around(rx, rz, bend, n=5):
    """Sample a rounded rectangle anticlockwise, starting along the base."""
    corners = []
    for i, (a, b) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        for j in range(n + 1):
            angle = (i - 1 + j / n) * math.pi * 0.5
            corners.append(((rx - bend) * a + bend * math.cos(angle), (rz - bend) * b + bend * math.sin(angle)))
    return np.asarray(corners)


def _strip(m, surface, us, vs, tone, outward):
    """Paint an inlaid stripe around an arbitrary curved panel."""
    rows = [[surface(u, v) for v in vs] for u in us]
    for a, b in zip(rows, rows[1:]):
        for i in range(1, len(vs)):
            m.face([a[i - 1], b[i - 1], b[i], a[i]], tone, outward)


def _intake(m, s):
    """Swept pressure lip, generously radiused at the top and on the inboard side."""
    px, py, pz = PIVOT

    def rim(x, yc, zc, w, h, radius, shear=0.0, crown=0.0):
        yz = _around(w, h, radius)
        u, v = yz.T
        # Upper lip and inboard shoulder lead the flow. Behind the lip,
        # the duct widens into the original rectangular engine section.
        a = u / w
        b = v / h
        y = yc + u + shear * (0.058 * b + 0.036 * a * b)
        z = zc + v - 0.046 * shear * a + crown * (1.0 - a * a) * np.maximum(0.0, b)
        sweep = shear * (-0.273 * a + 0.086 * b - 0.026 * a * a)
        return np.column_stack((x + sweep, y * s, z))

    shape = (
        # x     y     z   radius Y Z    bevel   rake    crown
        (0.517, 4.05, 1.691, 0.869, 0.721, 0.255, 0.0, 0.0),
        (1.244, 4.032, 1.542, 0.937, 0.958, 0.331, 0.0, 0.052),
        (2.166, 3.991, 1.541, 1.061, 0.901, 0.379, 0.173, 0.046),
        (2.953, 3.923, 1.461, 1.094, 0.866, 0.382, 0.286, 0.044),
        (3.776, 3.844, 1.383, 1.129, 0.797, 0.364, 0.547, 0.031),
        (4.449, 3.804, 1.329, 1.121, 0.712, 0.35, 0.832, 0.016),
        (4.897, 3.783, 1.304, 1.097, 0.667, 0.329, 0.976, 0.008),
        (5.048, 3.78, 1.299, 1.079, 0.648, 0.32, 0.995, 0.003),
        (5.118, 3.78, 1.297, 1.057, 0.627, 0.31, 1.0, 0.0),
        (5.149, 3.78, 1.296, 1.028, 0.597, 0.298, 1.0, 0.0),
        (5.163, 3.78, 1.296, 0.973, 0.539, 0.271, 1.0, 0.0),
        (5.157, 3.78, 1.296, 0.933, 0.497, 0.258, 1.0, 0.0),
        (5.132, 3.78, 1.297, 0.896, 0.468, 0.236, 1.0, 0.0),
        (5.074, 3.78, 1.303, 0.873, 0.447, 0.221, 0.981, 0.0),
        (4.91, 3.78, 1.31, 0.85, 0.427, 0.207, 0.677, 0.0),
        (4.694, 3.781, 1.316, 0.836, 0.446, 0.164, 0.24, 0.0),
        (4.576, py, pz, 0.875, 0.506, 0.126, 0.0, 0.0),
        (4.232, py, pz, 0.879, 0.487, 0.139, 0.0, 0.0),
        (4.033, py, pz, 0.838, 0.43, 0.142, 0.0, 0.0),
        (3.891, py, pz, 0.739, 0.382, 0.119, 0.0, 0.0),
    )
    shell = [rim(*a) for a in shape]
    colours = (
        "Keel",
        "Keel",
        "Keel",
        "Keel",
        "Keel",
        "Carbon",
        "Keel",
        "Slate",
        "Steel",
        "Keel",
        "Steel",
        "Steel",
        "Bronze",
        "Seal",
        "Keel",
        "Carbon",
        "Seal",
        "Seal",
        "Carbon",
    )
    for i, (a, b) in enumerate(zip(shell, shell[1:])):
        # Inner rings run in reverse longitudinal order, so orient each
        # panel by the original section winding, including the lip return.
        for j in range(len(a)):
            face = [a[j - 1], a[j], b[j], b[j - 1]]
            m.face(face if s > 0 else face[::-1], colours[i])
    m.face(shell[-1], "Carbon", X)
    m.face(shell[0], "Seal", -X)
    # Barrel liner blades converge on the two compressor wells.
    for k in (-1.0, 1.0):
        core = np.array((3.897, s * (py + k * 0.354), pz))
        for rad, end, paint in (
            (0.352, 0.012, "Seal"),
            (0.331, 0.021, "Slate"),
            (0.311, 0.029, "Carbon"),
            (0.254, 0.035, "Seal"),
        ):
            m.pipe(core, core + end * X, rad, paint, 24)
        for j in range(16):
            a = j * math.pi / 8.0

            def blade(r, t, h):
                return core + h * X + r * (s * math.cos(a + t) * Y + math.sin(a + t) * Z)

            p = [
                blade(0.301, 0.0, 0.033),
                blade(0.30, 0.311, 0.052),
                blade(0.106, 0.67, 0.067),
                blade(0.106, 0.308, 0.047),
            ]
            m.plate(p, X, 0.013, "Keel" if j % 3 else "Slate", 0.003)
        m.pipe(core, core + 0.074 * X, 0.121, "Carbon", 24)
        m.pipe(core + 0.074 * X, core + 0.079 * X, 0.093, "Bronze", 20)
        m.pipe(core + 0.078 * X, core + 0.082 * X, 0.066, "Keel", 20)
    for edge in (1.0, -1.0):
        y = py + edge * 0.816
        for h in (pz - HINGE, pz + HINGE):
            c = np.array((px, s * y, h))
            m.pipe(c - s * edge * 0.105 * Y, c + s * edge * 0.018 * Y, 0.069, "Seal", 14)
            m.pipe(c - s * edge * 0.082 * Y, c - s * edge * 0.056 * Y, 0.066, "Steel", 16)
    return shape, rim



ROTOR_X = 3.979
ROTOR_SEPARATION = 0.708


def impeller():
    """One swept rotor. Four copies sit just forward of the fixed stators.

    The constant chord break and one bronze tip make the rotation visible
    in a dark intake. A small annular gap separates the blade tips and lip.
    """
    m = Mesh()
    # Turned hub with a recessed bronze washer and hex retainer.
    for a, b, radius, paint, count in (
        (0., .016, .065, "Slate", 20),
        (.012, .049, .103, "Slate", 28),
        (.047, .054, .096, "Steel", 28),
        (.053, .061, .076, "Bronze", 24),
        (.060, .063, .046, "Slate", 16),
        (.062, .068, .031, "Steel", 6),
    ):
        m.pipe(X*a, X*b, radius, paint, count)

    spans = (.097, .146, .215, .269, .296)
    chords = (0., .43, .84, 1.)
    for i in range(9):
        clock = math.tau*i/9.

        def point(row, col):
            r = spans[row]
            v = chords[col]
            u = (r-spans[0])/(spans[-1]-spans[0])
            turn = clock + .21*u - .497*u*u + (.531-.219*u)*v
            x = .018 + .006*u + (.022-.007*u)*v + .004*math.sin(math.pi*v)
            y, z = math.cos(turn), math.sin(turn)
            return x*X + r*(y*Y + z*Z)

        for a in range(1, len(spans)):
            for b in range(1, len(chords)):
                paint = "Slate" if b == 1 else "Steel"
                if a == len(spans)-1 and i == 0:
                    paint = "Bronze"
                p = [point(a-1,b-1), point(a,b-1), point(a,b), point(a-1,b)]
                q = [v-.0054*X for v in p]
                m.face(p, paint, X)
                m.face(q, "Slate", -X)
                # Bridge only the free edges of the leaf. The inboard
                # edge is completely captured by the cylindrical hub.
                if b == 1:
                    m.face([p[1], p[0], q[0], q[1]], "Slate")
                if b == len(chords)-1:
                    m.face([p[3], p[2], q[2], q[3]], "Bronze")
                if a == len(spans)-1:
                    m.face([p[2], p[1], q[1], q[2]], paint)
    return m

def shutter():
    """One matched pair of doors about a common transverse axis. For
    the lower bank the whole assembly rotates 180 degrees about X."""
    m = Mesh()
    for s in (-1.0, 1.0):

        def p(y, z, x):
            return np.array((x, s * (PIVOT[1] + y), z))

        panel = [
            (-0.632, 0.013),
            (0.632, 0.013),
            (0.725, -0.152),
            (0.768, -0.399),
            (0.739, -0.428),
            (-0.739, -0.428),
            (-0.768, -0.399),
            (-0.725, -0.152),
        ]
        m.plate([p(y, z, 0.028) for y, z in panel], X, 0.054, "Carbon", 0.016)
        m.pipe(p(-0.692, 0.0, 0.0), p(0.692, 0.0, 0.0), 0.043, "Steel", 16)
        for k in (-1.0, 1.0):
            outline = [
                (0.018, -0.052),
                (0.603, -0.052),
                (0.695, -0.177),
                (0.722, -0.345),
                (0.667, -0.398),
                (0.053, -0.398),
                (0.018, -0.359),
            ]
            face = np.asarray([p(y * k, z, 0.043) for y, z in outline])
            m.plate(face, X, 0.031, "Keel", 0.007)
            m.beam(p(0.086 * k, -0.323, 0.044), p(0.645 * k, -0.323, 0.044), 0.035, 0.022, "Slate", X, 0.005)
            for t in range(3):
                y = k * (0.461 + 0.063 * t)
                m.beam(
                    p(y, -0.114, 0.046),
                    p(y + 0.067 * k, -0.237, 0.046),
                    0.037,
                    0.013,
                    "Bronze" if t == 2 else "Slate",
                    X,
                    0.003,
                )
            for y in (0.111, 0.414):
                m.keeper(p(y * k, -0.134, 0.047), X, 0.019, "Steel")
        m.beam(p(-0.682, -0.414, 0.03), p(0.682, -0.414, 0.03), 0.022, 0.018, "Copper", X, 0.004)
    # Share one dark edge and one warm alloy with the stamped gate.
    m.groups["Seal"].extend(m.groups.pop("Carbon"))
    m.groups["Copper"].extend(m.groups.pop("Bronze"))
    return m


def _soften(doc, degrees=38.0):
    """Preserve hard edges and use corner-angle weights around the pressure lip."""
    prim = doc.doc["meshes"][0]["primitives"]
    pos, raw, tris = [], [], []
    offset = 0
    for slot in prim:
        pos.append(doc.read(slot["attributes"]["POSITION"]))
        raw.append(doc.read(slot["attributes"]["NORMAL"]))
        tris.append(doc.read(slot["indices"]).reshape((-1, 3)) + offset)
        offset += len(pos[-1])
    points = np.concatenate(pos)
    ix = np.concatenate(tris)
    normals = np.concatenate(raw)
    a = points[ix]
    u, v = np.roll(a, 1, axis=1) - a, np.roll(a, -1, axis=1) - a
    w = np.arctan2(np.linalg.norm(np.cross(u, v), axis=2), np.sum(u * v, axis=2))
    weight = np.bincount(ix.ravel(), weights=w.ravel(), minlength=offset)
    _, group, count = np.unique(points, axis=0, return_inverse=True, return_counts=True)
    order = np.argsort(group.ravel(), kind="stable")
    start = np.cumsum(count) - count
    result = normals.copy()
    for degree in np.unique(count):
        if degree < 2:
            continue
        ids = order[start[count == degree, None] + np.arange(degree)]
        vectors = normals[ids]
        mask = vectors @ np.swapaxes(vectors, 1, 2) > math.cos(math.radians(degrees))
        smooth = mask @ (vectors * weight[ids, None])
        result[ids] = smooth / np.maximum(np.linalg.norm(smooth, axis=2, keepdims=True), 1.0e-9)
    offset = 0
    for dst in raw:
        dst[:] = result[offset : offset + len(dst)]
        offset += len(dst)


def _subdivide(lo, hi, cuts=()):
    return [lo, *[v for v in cuts if lo + 1.0e-5 < v < hi - 1.0e-5], hi]


def _skin(m, get, us, vs, paint, depth=0.028, gap=0.009, base="Seal"):
    """True curved seam and bevel across each panel, returning its surface tangents."""

    def normal(u, v):
        a = get(u, v)
        n = norm(np.cross(get(u, v + 0.0001) - a, get(u + 0.0001, v) - a))
        return n

    def position(u, v, h=depth):
        return get(u, v) + normal(u, v) * h

    pts = np.array([[position(u, v) for v in vs] for u in us])
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            m.face([pts[i, j], pts[i, j + 1], pts[i + 1, j + 1], pts[i + 1, j]], paint)
    for axis in (0, 1):
        for k in (0, -1):
            top = pts[:, k] if axis == 0 else pts[k, :]
            next_row = pts[:, 1 if k == 0 else -2] if axis == 0 else pts[1 if k == 0 else -2, :]
            inside = top - next_row
            normal_edge = inside / np.linalg.norm(inside, axis=1, keepdims=True)
            low = np.array(
                [
                    position(u, v, -0.014)
                    for u, v in ([(q, vs[k]) for q in us] if axis == 0 else [(us[k], q) for q in vs])
                ]
            )
            row = top + (low - top) * (gap / (depth + 0.014)) + normal_edge * gap
            low += normal_edge * gap
            for a, b, tone in ((top, row, paint), (row, low, base)):
                for j in range(1, len(top)):
                    m.face([a[j - 1], a[j], b[j], b[j - 1]], tone, inside[j])
    return position, normal


def _panel(m, s, shape, rim):
    def point(u, v):
        i = int(u)
        sec = rim(*((1.0 + i - u) * np.asarray(shape[i]) + (u - i) * np.asarray(shape[i + 1])))
        j = int(v)
        return sec[j] * (1.0 + j - v) + sec[(j + 1) % len(sec)] * (v - j)

    # The two upper ceramic shoulders sweep into a petrol-coloured centrepiece.
    # Tiny steps keep differently painted panels from sharing a depth surface.
    def contour(u, v):
        return point(u, v) if s > 0 else point(u, 24.0 - v)

    def row(a, b, c, d, tone, depth=0.028, step=0.009):
        low, high = (c, d) if s > 0 else (24.0 - d, 24.0 - c)
        us = _subdivide(a, b, range(len(shape)))
        vs = _subdivide(low, high, range(24))
        surf, n = _skin(m, contour, us, vs, tone, depth, step)
        return (
            lambda u, v, h=0.0: surf(u, v if s > 0 else 24.0 - v, depth + h),
            lambda u, v: n(u, v if s > 0 else 24.0 - v),
        )

    # A broad wash of bare alloy wraps the cooler throat.
    row(5.71, 5.94, 0.094, 22.906, "Slate", 0.014, 0.004)
    row(5.52, 5.635, 5.25, 18.34, "Copper", 0.019, 0.007)
    row(1.81, 3.23, 11.906, 16.96, "Slate")
    row(3.304, 5.443, 11.906, 16.96, "Keel")
    hood, normal = row(1.44, 3.48, 10.091, 11.876, "Wave")
    top, norm_top = row(3.574, 5.445, 10.091, 11.876, "Wave")
    row(1.84, 5.414, 9.553, 9.904, "Steel")
    row(2.71, 5.446, 7.177, 9.417, "Ceramic")
    row(3.867, 5.44, 5.07, 7.024, "Slate")
    row(3.50, 5.438, 1.81, 4.971, "Keel")
    row(3.48, 5.46, 0.213, 1.637, "Wave")
    # Recessed side formation light. A set of tiny hard ribs breaks up the
    # profile without adding another material or an active light component.
    arc, ns = row(4.62, 5.377, 5.055, 5.45, "Carbon", 0.061, 0.009)
    for a, b in ((4.716, 4.941), (5.022, 5.258)):
        m.beam(arc(a, 5.231), arc(b, 5.231), 0.046, 0.025, "Lamp", Y * s, 0.009)
    for u in (4.688, 5.289):
        for v in (5.102, 5.412):
            m.keeper(arc(u, v, 0.003), ns(u, v), 0.013, "Steel")
    # A keyed inspection plate. The top latches and recessed warning
    # comb can be serviced from the wing without entering the duct.
    row(2.033, 3.33, 11.162, 11.748, "Carbon", 0.054, 0.008)
    cover, cn = row(2.101, 3.271, 11.198, 11.71, "Slate", 0.071, 0.006)
    for u in (2.246, 3.143):
        for v in (11.252, 11.658):
            m.keeper(cover(u, v, 0.001), cn(u, v), 0.017, "Steel")
    for u in (2.358, 2.482, 2.606):
        a, b = cover(u, 11.312), cover(u + 0.081, 11.642)
        m.beam(a, b, 0.063, 0.029, "Seal", Z, 0.008)
        m.beam(a - X * 0.019 + 0.017 * Z, b - X * 0.019 + 0.017 * Z, 0.024, 0.016, "Steel", Z, 0.003)
    _latch(m, cover(2.978, 11.416, 0.013), Y, cn(2.978, 11.416), "Bronze", 0.591)
    for u in (1.775, 2.927, 3.373):
        m.keeper(hood(u, 11.069, 0.003), normal(u, 11.069), 0.021, "Steel")
    for u in (3.64, 4.47, 5.371):
        for v in (11.069, 11.829):
            m.keeper(top(u, v, 0.003), norm_top(u, v), 0.021, "Steel")
    _strip(m, lambda u, v: top(u, v, 0.005), [3.721, 3.768], [11.064, 11.839], "Ceramic", Z)
    _strip(m, lambda u, v: top(u, v, 0.005), [3.824, 4.0], [11.064, 11.839], "Keel", Z)
    centre = top(4.674, 11.435, 0.012)
    axis = norm_top(4.674, 11.435)
    right = norm(np.cross(X, axis))
    pw.port(m, centre-0.008*axis, right, norm(np.cross(axis, right)), 0.058, "Slate")


def _cuff(m, s):
    """Blended lifting body from the intake to the first wing joint."""
    # Half span, leading and trailing station, camber height, crown, keel drop.
    sections = (
        (4.434, 2.691, -3.941, 1.568, 0.939, 0.702),
        (4.606, 3.611, -4.016, 1.588, 0.935, 0.703),
        (4.788, 4.203, -4.231, 1.602, 0.904, 0.689),
        (4.974, 3.996, -4.318, 1.603, 0.801, 0.633),
        (5.172, 3.799, -3.435, 1.581, 0.647, 0.541),
        (5.282, 3.561, -1.723, 1.551, 0.572, 0.519),
        (5.379, 3.376, -1.109, 1.518, 0.539, 0.503),
        (5.632, 2.848, -0.706, 1.456, 0.491, 0.471),
        (5.937, 2.243, -0.488, 1.411, 0.442, 0.428),
        (6.186, 1.779, -0.363, 1.378, 0.394, 0.396),
        (6.408, 1.392, -0.26, 1.341, 0.362, 0.364),
        (6.661, 0.974, -0.208, 1.307, 0.326, 0.348),
        (6.914, 0.562, -0.154, 1.267, 0.293, 0.317),
        (7.163, 0.186, -0.306, 1.25, 0.251, 0.266),
    )
    arc = (
        (0.0, 0.0),
        (0.002, 0.138),
        (0.009, 0.271),
        (0.024, 0.392),
        (0.055, 0.523),
        (0.119, 0.686),
        (0.204, 0.791),
        (0.322, 0.891),
        (0.413, 0.945),
        (0.548, 0.989),
        (0.674, 1.0),
        (0.87, 0.937),
        (0.965, 0.811),
        (1.0, 0.539),
    )
    rows = np.array(sections).T

    def shape(y, f, k):
        lead, tail, mid, r, d = (np.interp(y, rows[0], row) for row in rows[1:])
        h = np.interp(f, *zip(*arc))
        return np.array((lead + (tail - lead) * f, y * s, mid + h * (r if k > 0.0 else -d)))

    def foil(y):
        return [shape(y, u, 1.0) for u, v in arc] + [shape(y, u, -1.0) for u, v in reversed(arc[1:])]

    for a, b in zip(rows[0], rows[0, 1:]):
        m.loft([foil(a), foil(b)], "Keel", cap=False)
    m.face(foil(rows[0, 0]), "Carbon", -s * Y)
    m.face(foil(rows[0, -1]), "Carbon", s * Y)

    def row(a, b, c, d, paint, k=1.0, lift=0.024):
        q = -k * s
        ys = _subdivide(a, b, rows[0])
        ts = _subdivide(c, d, [f for f, _ in arc])

        def point(y, t):
            return shape(y, t * q, k)

        at, n = _skin(m, point, ys, sorted(np.array(ts) * q), paint, lift)
        return (lambda y, u, h=0.0: at(y, u * q, h + lift), lambda y, u: n(y, u * q))

    # Roll the leading edge strip onto the underside to the spar.
    for a, b, tone in (
        (4.931, 5.278, "Slate"),
        (5.327, 5.838, "Wave"),
        (5.892, 6.489, "Slate"),
        (6.536, 6.885, "Keel"),
    ):
        outer, n = row(a, b, 0.009, 0.164, tone)
        lower, _ = row(a, b, 0.009, 0.186, "Slate", -1.0)
        for q in (outer, lower):
            _strip(m, lambda y, u: q(y, u, 0.006), _subdivide(a, b, rows[0]), [0.024, 0.047], "Steel", X + s * Y)
        for y in (a + 0.075, b - 0.075):
            m.keeper(outer(y, 0.125, 0.003), n(y, 0.125), 0.021, "Bronze")
    cap, n = row(4.654, 5.249, 0.188, 0.692, "Wave")
    row(4.788, 5.238, 0.745, 0.956, "Slate")
    seat, nseat = row(5.294, 5.857, 0.206, 0.539, "Keel")
    row(5.904, 6.391, 0.216, 0.494, "Slate")
    row(4.881, 5.791, 0.283, 0.651, "Keel", -1.0)
    for y in (4.842, 5.16):
        for f in (0.351, 0.642):
            m.keeper(cap(y, f, 0.002), n(y, f), 0.032, "Steel")
    # A tapered triangular seam runs out along the outermost flat panel.
    _strip(m, lambda y, u: cap(y, u, 0.009), [4.917, 4.974, 5.034], [0.413, 0.548, 0.637], "Ceramic", Z)
    _strip(m, lambda y, u: cap(y, u, 0.009), [5.063, 5.106], [0.413, 0.548, 0.637], "Keel", Z)
    for f in (0.272, 0.502):
        for y in (5.443, 5.764):
            m.keeper(seat(y, f, 0.002), nseat(y, f), 0.02, "Bronze")
    for f in (0.329, 0.374, 0.419):
        for y0, y1 in ((5.388, 5.632), (5.632, 5.762)):
            a, b = seat(y0, f, 0.011), seat(y1, f, 0.011)
            m.beam(a, b, 0.076, 0.021, "Seal", Z, 0.009)
            m.beam(a + Z * 0.011 + X * 0.012, b + Z * 0.011 + X * 0.012, 0.024, 0.019, "Steel", Z, 0.006)


RAD_AXIS = (-7.168, 5.169, 2.272)
RAD_SPAN = 2.633
RAD_TRAVEL = (51.7, 19.8)


def _trunnion(m, s):
    """The hinge bridges the nacelle seam above the aft inspection plate."""
    x, y, z = RAD_AXIS
    centre = np.array((x, s * y, z))

    def at(u=0.0, v=0.0, w=0.0):
        return centre + X * u + s * v * Y + Z * w

    # Mounting rail under the moving barrel. Its fore and aft feet
    # approach the two top plates from their sloped outer faces.
    m.loft(
        [
            ring(at(u, v, w), Y, Z, width, height, 0.086)
            for u, v, w, width, height in (
                (-1.999, -0.462, -0.03, 0.462, 0.289),
                (-1.46, -0.44, -0.021, 0.771, 0.424),
                (0.981, -0.399, 0.015, 0.72, 0.516),
                (1.67, -0.466, 0.005, 0.524, 0.418),
                (2.02, -0.667, -0.027, 0.473, 0.303),
            )
        ],
        "Keel",
    )
    for rear in (-1.0, 1.0):
        d = -1.651 if rear < 0.0 else 1.104
        m.box(at(d, -0.188, 0.007), (0.418, 0.566, 0.479), "Slate", 0.079, 0.053)
        m.pipe(at(d - 0.184), at(d + 0.184), 0.23, "Carbon", 16)
        m.pipe(at(d + 0.188 * rear), at(d + 0.249 * rear), 0.219, "Steel", 24)
        m.pipe(at(d + 0.249 * rear), at(d + 0.281 * rear), 0.171, "Keel", 24)
        m.pipe(at(d + 0.281 * rear), at(d + 0.291 * rear), 0.096, "Bronze", 20)
        m.pipe(at(d + 0.291 * rear), at(d + 0.303 * rear), 0.067, "Seal", 8)
    m.pipe(at(-1.495), at(0.955), 0.142, "Steel", 20)


def radiator():
    """One symmetric heat exchanger centred on its hinge, shared by both drives."""
    m = Mesh()
    # Radius, leading and trailing station, thickness per side. The first
    # few centimetres are buried inside the rotating spindle.
    bands = np.array(
        (
            (0.101, 0.824, -1.204, 0.118),
            (0.189, 0.776, -1.259, 0.137),
            (0.278, 0.795, -1.339, 0.151),
            (0.417, 0.679, -1.513, 0.147),
            (0.715, 0.368, -1.884, 0.132),
            (1.038, -0.019, -2.194, 0.115),
            (1.46, -0.559, -2.589, 0.098),
            (1.851, -0.992, -2.891, 0.083),
            (2.212, -1.326, -3.186, 0.074),
            (2.449, -1.526, -3.392, 0.063),
            (2.592, -1.698, -3.519, 0.056),
            (RAD_SPAN, -1.818, -3.443, 0.044),
        )
    ).T
    arc = np.array(
        (
            (0.0, 0.0),
            (0.01, 0.427),
            (0.035, 0.711),
            (0.087, 0.9),
            (0.194, 0.988),
            (0.326, 1.0),
            (0.616, 0.954),
            (0.797, 0.841),
            (0.925, 0.644),
            (0.978, 0.416),
            (1.0, 0.265),
        )
    ).T

    def pos(y, t, k):
        lead, tail, h = (np.interp(y, bands[0], r) for r in bands[1:])
        return np.array((lead + (tail - lead) * t, -y, k * h * np.interp(t, *arc)))

    def cross(y):
        return [pos(y, t, 1.0) for t in arc[0]] + [pos(y, t, -1.0) for t in arc[0, :0:-1]]

    m.loft([cross(y) for y in bands[0]], "Keel")
    m.pipe((-1.412, 0.0, 0.0), (0.872, 0.0, 0.0), 0.173, "Keel", 22)
    for x in (-1.06, -0.147, 0.638):
        m.pipe((x - 0.068, 0.0, 0.0), (x + 0.068, 0.0, 0.0), 0.196, "Steel", 20)

    def strip(a, b, c, d, tone, k, h=0.018):
        ys = _subdivide(a, b, bands[0])
        ts = _subdivide(c, d, arc[0])
        at, n = _skin(m, lambda y, v: pos(y, v * k, k), ys, sorted(np.array(ts) * k), tone, h, 0.005)
        return (lambda y, f, offset=0.0: at(y, f * k, h + offset), lambda y, f: n(y, f * k))

    for k in (-1.0, 1.0):
        strip(0.303, 2.565, 0.012, 0.073, "Steel", k)
        strip(0.359, 2.559, 0.098, 0.151, "Ceramic", k)
        for a, b, tone in ((0.367, 0.778, "Slate"), (0.821, 2.292, "Wave"), (2.339, 2.559, "Ceramic")):
            trim, n = strip(a, b, 0.17, 0.852, tone, k)
            for y in (a + 0.05, b - 0.05):
                for f in (0.242, 0.766):
                    m.keeper(trim(y, f, 0.002), n(y, f), 0.014, "Steel")
        # Copper-coloured insulation between titanium ribs trips to red
        # when the drive comes under sustained load.
        rail, n = strip(0.973, 2.181, 0.242, 0.782, "Keel", k, 0.04)
        for y in np.linspace(1.068, 2.082, 7):
            for f0, f1 in ((0.286, 0.413), (0.451, 0.713)):
                p = rail(y - 0.025, f0, 0.005)
                q = rail(y + 0.047, f1, 0.006)
                m.beam(p, q, 0.048, 0.021, "Slate", Z * k, 0.007)
                m.beam(p + 0.033 * Y, q + 0.033 * Y, 0.015, 0.013, "Amber", Z * k, 0.003)
        strip(0.39, 2.485, 0.878, 0.938, "Slate", k, 0.012)
    for a, b in ((0.529, 1.413), (1.496, 2.243)):
        ys = _subdivide(a, b, bands[0])
        for lo, hi in zip(ys, ys[1:]):
            p = (pos(lo, 1.0, 1.0) + pos(lo, 1.0, -1.0)) * 0.5
            q = (pos(hi, 1.0, 1.0) + pos(hi, 1.0, -1.0)) * 0.5
            m.beam(p, q, 0.081, 0.12, "Keel", Z, 0.024)
            m.beam(p - X * 0.043, q - X * 0.043, 0.054, 0.066, "Amber", Z, 0.009)
    m.groups["Keel"].extend(m.groups.pop("Seal"))
    return m


def _chine(m, s):
    """Tapered sacrificial shoes tuck under the rescue markings, outside the leg doors."""
    # Station, inner and outer radii, top edge and depth.
    rows = np.array(
        (
            (3.535, 1.454, 2.14, 0.137, 0.608),
            (4.122, 1.371, 2.622, 0.234, 0.855),
            (4.63, 1.269, 2.704, 0.258, 0.941),
            (5.034, 1.226, 2.62, 0.252, 0.951),
            (5.824, 1.174, 2.391, 0.231, 0.906),
            (6.591, 1.072, 2.162, 0.205, 0.847),
            (7.349, 1.013, 1.981, 0.178, 0.769),
            (8.187, 0.964, 1.852, 0.151, 0.694),
            (8.727, 0.93, 1.791, 0.138, 0.611),
            (9.382, 0.925, 1.726, 0.12, 0.528),
            (10.182, 0.94, 1.651, 0.10, 0.441),
            (10.964, 0.992, 1.584, 0.092, 0.351),
            (11.585, 1.041, 1.373, 0.126, 0.294),
            (12.076, 1.027, 1.231, 0.156, 0.229),
            (12.348, 1.032, 1.116, 0.162, 0.118),
        )
    ).T
    yz = np.array(
        (
            (0.651, 0.063),
            (0.809, 0.0),
            (0.93, 0.027),
            (0.983, 0.103),
            (1.0, 0.208),
            (0.981, 0.381),
            (0.938, 0.496),
            (0.862, 0.612),
            (0.668, 0.81),
            (0.427, 0.946),
            (0.259, 0.992),
            (0.093, 1.0),
            (0.009, 0.936),
            (0.0, 0.826),
            (0.494, 0.205),
        )
    ).T
    index = np.arange(yz.shape[1])

    def p(x, u):
        base, edge, h, depth = (np.interp(x, rows[0], r) for r in rows[1:])
        a, b = (np.interp(u, index, r) for r in yz)
        return np.array((x, s * (base + (edge - base) * a), h - depth * b))

    m.loft([[p(x, t) for t in index] for x in rows[0]], "Keel")

    def strip(a, b, c, d, tone, rise=0.02, bevel=0.006):
        xs = _subdivide(a, b, rows[0])
        us = _subdivide(c, d, index)
        at, n = _skin(m, lambda x, v: p(x, -s * v), xs, sorted(np.asarray(us) * (-s)), tone, rise, bevel)
        return (lambda x, f, h=0.0: at(x, f * (-s), h + rise), lambda x, f: n(x, f * (-s)))

    for a, b in ((4.236, 5.71), (5.764, 7.396), (7.44, 9.216), (9.276, 10.775), (10.814, 11.58)):
        edge, n = strip(a, b, 0.924, 2.576, "Steel", 0.017)
        strip(a, b, 2.919, 3.802, "Wave", 0.021)
        for x in (a + 0.121, b - 0.121):
            m.keeper(edge(x, 1.952, 0.002), n(x, 1.952), 0.014, "Bronze")
    for i, (a, b, tone) in enumerate(
        (
            (4.153, 4.924, "Slate"),
            (4.986, 6.42, "Wave"),
            (6.498, 7.55, "Ceramic"),
            (7.604, 8.831, "Ceramic"),
            (8.893, 9.539, "Slate"),
            (9.598, 10.91, "Keel"),
            (10.969, 11.911, "Wave"),
        )
    ):
        plate, n = strip(a, b, 4.171, 7.702, tone, 0.029)
        strip(a, b, 8.211, 10.638, "Slate" if i in (1, 4) else "Carbon", 0.022)
        for x in (a + 0.083, b - 0.083):
            for t in (4.711, 7.056):
                m.keeper(plate(x, t, 0.003), n(x, t), 0.019 if i < 5 else 0.012, "Steel")
        if i == 1:
            u, v = 5.734, 5.503
            normal = n(u, v)
            up = norm(np.cross(normal, -s * norm(plate(u + 0.02, v) - plate(u, v))))
            right = norm(np.cross(up, normal))
            pw.hatch(m, plate(u, v, 0.004), right, up, 0.52, 0.170, "Wave", screw=0.0085, pitch=0.17, latches=1)
        if i == 2:
            # Pale skin carries no dark gills: seen from ahead they read as writing.
            u, v = 7.0, 5.72
            normal = n(u, v)
            up = norm(np.cross(normal, -s * norm(plate(u + 0.02, v) - plate(u, v))))
            right = norm(np.cross(up, normal))
            pw.hatch(m, plate(u, v, 0.004), right, up, 0.60, 0.185, "Ceramic", gap=0.007, screw=0.0085, pitch=0.20, latches=2)
        if i == 5:
            for x in np.linspace(a + 0.235, b - 0.287, 5):
                start, end = plate(x, 4.723, 0.013), plate(x + 0.077, 6.773, 0.013)
                m.beam(start, end, 0.059, 0.042, "Seal", n(x, 5.0), 0.009)
                m.beam(
                    start - 0.018 * X + n(x, 5.0) * 0.021,
                    end - 0.018 * X + n(x, 5.0) * 0.021,
                    0.022,
                    0.013,
                    "Slate" if x > a + 0.4 else "Steel",
                    n(x, 5.0),
                    0.004,
                )
        if i == 3:
            _strip(m, lambda x, u: plate(x, u, 0.005), [7.974, 8.017], [4.206, 5.0, 6.0, 7.0, 7.66], "Wave", Y * s)


def _shoulder(m, s):
    """The pressure-side shoulder carries the sweep through to the canopy sill."""
    # x, inside, outside, base, crown. The narrow channel runs under
    # the ventilation comb on the bulkhead-facing side of the engine.
    rows = np.array(
        (
            (-7.523, 2.081, 3.328, 2.015, 2.537),
            (-6.827, 1.974, 3.461, 2.036, 2.705),
            (-5.772, 1.944, 3.476, 2.112, 2.717),
            (-4.486, 1.961, 3.439, 2.063, 2.698),
            (-3.896, 1.985, 3.394, 1.993, 2.666),
            (-2.143, 1.968, 3.418, 2.011, 2.674),
            (-1.513, 1.956, 3.443, 2.109, 2.729),
            (-0.842, 1.942, 3.481, 2.165, 2.767),
            (0.438, 1.926, 3.542, 2.162, 2.767),
            (1.612, 1.943, 3.592, 2.081, 2.719),
            (2.308, 1.962, 3.547, 1.968, 2.664),
            (3.147, 1.988, 3.334, 1.806, 2.518),
            (3.903, 2.013, 3.114, 1.714, 2.374),
            (4.367, 1.976, 2.843, 1.538, 2.282),
            (4.819, 1.884, 2.797, 1.196, 2.088),
            (5.116, 1.927, 2.688, 1.109, 1.853),
            (5.39, 1.973, 2.539, 0.936, 1.478),
            (5.657, 2.049, 2.419, 0.83, 1.133),
            (5.892, 2.074, 2.313, 0.788, 0.943),
            (6.331, 2.017, 2.164, 0.751, 0.823),
        )
    ).T
    # Interior shoulder to outboard painted edge, returning below the throat.
    frame = np.array(
        (
            (0.0, 0.367),
            (0.034, 0.658),
            (0.099, 0.827),
            (0.244, 0.968),
            (0.392, 1.0),
            (0.613, 0.991),
            (0.804, 0.937),
            (0.913, 0.817),
            (0.973, 0.663),
            (0.996, 0.478),
            (1.0, 0.231),
            (0.964, 0.094),
            (0.882, 0.023),
            (0.14, 0.0),
            (0.055, 0.079),
        )
    ).T
    cols = np.arange(frame.shape[1])

    def point(x, v):
        low, high, z, crown = (np.interp(x, rows[0], r) for r in rows[1:])
        w, t = (np.interp(v, cols, r) for r in frame)
        return np.array((x, s * (low + (high - low) * w), z + (crown - z) * t))

    m.loft([[point(x, v) for v in cols] for x in rows[0]], "Keel")

    def strip(a, b, c, d, tone, rise=0.029, bevel=0.009):
        us = _subdivide(a, b, rows[0])
        vs = _subdivide(c, d, cols)
        at, n = _skin(m, lambda x, v: point(x, -s * v), us, sorted(np.asarray(vs) * (-s)), tone, rise, bevel)
        return (lambda x, f, h=0.0: at(x, f * (-s), h + rise), lambda x, f: n(x, f * (-s)))

    for lo, hi in (
        (-7.491, -5.525),
        (-5.456, -4.11),
        (-4.036, -1.932),
        (-1.855, 0.537),
        (0.595, 2.461),
        (2.532, 4.201),
        (4.267, 5.871),
    ):
        strip(lo, hi, 2.092, 2.592, "Slate", 0.021, 0.006)
        strip(lo, hi, 6.389, 6.976, "Steel", 0.021, 0.006)
    for i, (lo, hi, color) in enumerate(
        (
            (-7.454, -5.947, "Slate"),
            (-5.873, -4.354, "Wave"),
            (-1.686, -0.837, "Wave"),
            (-0.758, 1.039, "Slate"),
            (1.114, 2.331, "Ceramic"),
            (2.394, 3.794, "Wave"),
            (3.86, 4.4, "Wave"),
            (4.474, 5.753, "Slate"),
        )
    ):
        plate, n = strip(lo, hi, 2.808, 6.181, color)
        for x in (lo + 0.079, hi - 0.079):
            for t in (3.184, 5.819):
                m.keeper(plate(x, t, 0.003), n(x, t), 0.016 if i > 5 else 0.021, "Steel")
        if i in (1, 4):
            for x in (lo + 0.292, lo + 0.392):
                _strip(
                    m,
                    lambda a, b: plate(a, b, 0.007),
                    _subdivide(x, x + 0.067, rows[0]),
                    [3.011, 4.0, 5.0, 5.91],
                    "Slate" if x < lo + 0.35 else "Slate",
                    Z,
                )
        if i in (2, 6):
            mid = (lo + hi) * 0.5
            _latch(m, plate(mid, 4.41, 0.007), X, n(mid, 4.41), "Bronze", 0.739 if i == 2 else 0.566)
        if i in (0, 3, 5):
            # The left hand cowl has an access blister instead of louvers.
            if s > 0.0 and i == 3:
                patch, up = strip(lo + 0.192, hi - 0.206, 3.192, 5.747, "Keel", 0.058)
                strip(lo + 0.234, hi - 0.265, 3.298, 5.656, "Slate", 0.079)
                _latch(m, patch(-0.068, 4.658, 0.032), X, up(-0.068, 4.658), "Bronze", 0.815)
                continue
            for x in np.linspace(lo + 0.246, hi - 0.371, 6):
                u, v = plate(x, 3.691, 0.007), plate(x + 0.122, 5.337, 0.007)
                m.beam(u, v, 0.107, 0.038, "Seal", Z, 0.014)
                m.beam(u + 0.03 * Z - 0.025 * X, v + 0.03 * Z - 0.025 * X, 0.047, 0.031, "Steel", Z, 0.012)
    # Each exchanger has a dark recess, paired hot rails and aluminium ribs.
    bed, up = strip(-4.271, -1.763, 2.874, 6.067, "Carbon", 0.021)
    for j in range(10):
        x = -4.112 + j * 0.239
        for a, b in ((3.241, 4.195), (4.746, 5.735)):
            p, q = bed(x, a, 0.014), bed(x + 0.086, b, 0.014)
            m.beam(p, q, 0.158, 0.077, "Keel", Z, 0.015)
            m.beam(p + Z * 0.036 - X * 0.03, q + Z * 0.036 - X * 0.03, 0.064, 0.031, "Slate", Z, 0.009)
    for v in (3.074, 4.312, 4.659, 5.877):
        us = _subdivide(-4.194, -1.845, rows[0])
        for a, b in zip(us, us[1:]):
            m.beam(
                bed(a, v, 0.031), bed(b, v, 0.031), 0.043, 0.062, "Bronze" if 4.0 < v < 5.0 else "Steel", Z, 0.009
            )
    for x in (-4.029, -3.21, -2.234, -1.956):
        m.beam(bed(x, 4.187, 0.067), bed(x, 4.775, 0.067), 0.109, 0.077, "Slate", Z, 0.016)
        m.keeper(bed(x, 4.493, 0.109), Z, 0.026, "Bronze")


def _dorsal(m, s):
    """Coolant return shoulders fair around the two circular secondary exits."""
    yc, zc = 2.66, 1.92

    def profile(x, w, h, r, j=0.0, t=0.0):
        yz = _around(w, h, r)
        y, z = yz.T
        return np.column_stack((x - j * y + t * z, s * (yc + y), zc + z))

    def tube(x, r):
        return np.array(
            [
                (x, s * (yc + r * math.cos(a)), zc + r * math.sin(a))
                for a in np.linspace(-math.pi * 0.32, math.pi * 1.68, 25)[:-1]
            ]
        )

    # A dark carbon throat and double-bevel rim, over the original working
    # drive. Keep at least a full nozzle radius clear through the lip.
    arcs = [
        profile(-6.804, 0.715, 0.596, 0.276, 0.211),
        profile(-7.279, 0.716, 0.635, 0.294, 0.219, -0.02),
        profile(-7.642, 0.634, 0.555, 0.292, 0.178, -0.06),
        profile(-7.834, 0.539, 0.484, 0.293, 0.093, -0.05),
        profile(-7.913, 0.461, 0.423, 0.281, 0.045, -0.031),
        tube(-7.956, 0.379),
        tube(-7.978, 0.339),
        tube(-7.981, 0.291),
        tube(-7.946, 0.272),
        tube(-7.756, 0.263),
        tube(-7.55, 0.317),
    ]
    paints = ("Keel", "Keel", "Slate", "Wave", "Keel", "Steel", "Slate", "Bronze", "Seal", "Carbon")
    for i, (a, b) in enumerate(zip(arcs, arcs[1:])):
        for v in range(len(a)):
            face = [a[v - 1], a[v], b[v], b[v - 1]]
            m.face(face[::-1] if s > 0.0 else face, paints[i])
    for j in range(12):
        a = math.tau * (j + 0.5) / 12.0
        radial = s * Y * math.cos(a) + Z * math.sin(a)
        m.keeper(np.array((-7.982, s * yc, zc)) + radial * 0.319, -X, 0.015, "Steel")
    for edge in (-1.0, 1.0):

        def glow(u, f):
            centre = np.array((-7.804, s * yc, zc))
            return centre + np.array((-0.032 * u - 0.061 * edge, 0.518 * s * edge, 0.237 * u)) + X * f

        a = glow(-1.0, 0.0)
        b = glow(1.0, 0.0)
        m.beam(a, b, 0.112, 0.147, "Carbon", -X, 0.021)
        for h in (-0.71, 0.0, 0.71):
            m.beam(glow(h - 0.231, -0.078), glow(h + 0.231, -0.078), 0.042, 0.031, "Drive", -X, 0.007)

    # Heel with a row of slatted fairings below the lip.
    def heel(y, z):
        return np.array((-7.309 - 0.286 * (y - 2.03) + 0.221 * (1.185 - z), y * s, z))

    n = norm(np.array((-1.0, -0.286 * s, -0.221)))
    lip = [
        heel(y, z)
        for y, z in (
            (2.098, 0.761),
            (2.279, 0.618),
            (3.08, 0.736),
            (3.216, 0.909),
            (3.242, 1.29),
            (2.998, 1.464),
            (2.315, 1.448),
            (2.074, 1.23),
        )
    ]
    m.plate(lip, n, 0.506, "Keel", 0.061)
    m.plate((np.asarray(lip) * 0.914 + np.mean(lip, axis=0) * 0.086 + n * 0.029), n, 0.061, "Slate", 0.02)
    for j in range(5):
        y = 2.342 + j * 0.131
        p, q = heel(y, 0.848) + n * 0.028, heel(y + 0.082, 1.264) + n * 0.028
        m.beam(p, q, 0.082, 0.052, "Seal", n, 0.014)
        m.beam(p - 0.019 * Y * s + n * 0.028, q - 0.019 * Y * s + n * 0.028, 0.038, 0.031, "Steel", n, 0.008)


def assembly():
    m = Mesh()
    for s in (1.0, -1.0):
        _panel(m, s, *_intake(m, s))
        _cuff(m, s)
        _trunnion(m, s)
        _chine(m, s)
        _shoulder(m, s)
        _dorsal(m, s)
    return m


def build(output=OUTPUT):
    output.mkdir(exist_ok=True, parents=True)
    result = {
        "palette": PALETTE,
        "gate_axis_bl_m": [PIVOT[0], 0.0, PIVOT[2]],
        "centre_bl_m": list(PIVOT),
        "bearing_m": HINGE,
        "open_deg": OPEN_DEG,
        "radiator_bl_m": list(RAD_AXIS),
        "travel_deg": list(RAD_TRAVEL),
        "span_m": RAD_SPAN,
        "rotor_bl_m": [ROTOR_X, PIVOT[1], PIVOT[2]],
        "rotor_pitch_m": ROTOR_SEPARATION,
        "meshes": {},
    }
    for part, fn, limit in (("induction", assembly, 11), ("shutter", shutter, 5), ("radiator", radiator, 6),
                            ("impeller", impeller, 3)):
        doc = Glb()
        name = "wyvern_" + part
        rec = fn().add_to(doc, name, PALETTE)
        _soften(doc)
        if part == "induction":
            prow.cut(doc)
        if len(doc.slots) > limit:
            raise ValueError(f"{name} exceeds {limit} material slots")
        for prim in doc.doc["meshes"][0]["primitives"]:
            normal = doc.read(prim["attributes"]["NORMAL"])
            if not np.isfinite(normal).all() or np.any(np.abs(np.linalg.norm(normal, axis=1) - 1.0) > 0.0001):
                raise ValueError(f"{name} has a collapsed corner normal")
        file = name + ".glb"
        doc.write(output / file)
        rec.update(filename=file, triangles=doc.triangles(), slots=len(doc.slots))
        result["meshes"][part] = rec
        print(f"{file}  {rec['triangles']:,} triangles  {len(doc.slots)} slots")
    (output / "manifest.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    build(parser.parse_args().output)
