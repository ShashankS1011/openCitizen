"""Quiet signs for Port Meridian, drawn inside the envelope of an old lettered sign.

The caller supplies the same frame as for site_letters: loc(u, v) is a point on
the reading face, u to the reader's right and v up. Nothing is drawn in front of
that face or outside the width and height, so pivots, bounds and clearances of
the host stay as they were. Every raised line is a closed-edged strip which runs
back into the panel behind it. Shop and house names become a trade mark with one
line of the harbour hand. Transit signs keep small plain words beside a symbol.
"""

from __future__ import annotations

import math

import numpy as np

from .quiet_names import DESTINATIONS, FRONTS, find

CAP = 0.10  # tallest plain capital on any sign, in metres
SMALL = 0.12  # old inscriptions up to this height stay as they are
FINE = 0.021  # widest line which is inlaid instead of raised
SINK = 0.034  # reach behind the reading face when no panel is found yet


def _bend(a, b, c, d, n=6):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        out.append(
            tuple(u * u * (u * p + 3 * t * q) + t * t * (3 * u * r + t * s) for p, q, r, s in zip(a, b, c, d))
        )
    return out


def _arc(x, y, rx, ry, start, stop, n=8):
    return [
        (x + rx * math.cos(a), y + ry * math.sin(a))
        for a in (math.radians(start + (stop - start) * i / n) for i in range(n + 1))
    ]


def _ease(path, slack=0.0012):
    """Drop points which move a stroke by about a millimetre or less."""
    if len(path) < 3:
        return list(path)
    (ax, ay), (bx, by) = path[0], path[-1]
    k = math.hypot(bx - ax, by - ay)
    if k < 1e-6:
        far = [math.dist(p, path[0]) for p in path]
    else:
        far = [abs((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / k for x, y in path]
    i = max(range(1, len(path) - 1), key=far.__getitem__)
    if far[i] <= slack:
        return [path[0], path[-1]]
    return _ease(path[: i + 1], slack)[:-1] + _ease(path[i:], slack)


def _tablet(w, h, cut, n=4):
    """Counterclockwise outline of a plate with rounded corners."""
    cut = min(cut, 0.499 * w, 0.499 * h)
    out = []
    for sx, sy, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        out += _arc(sx * (w / 2 - cut), sy * (h / 2 - cut), cut, cut, a, a + 90, n)
    return out


def _solid(mesh):
    """Face arrays of the mesh with their boxes. Only new faces are converted."""
    if not hasattr(mesh, "_solid"):
        mesh._solid = {}
    for key, faces in mesh.faces.items():
        done = mesh._solid.setdefault(key, [0, []])
        if len(faces) > done[0]:
            q = np.asarray(faces[done[0] :], dtype=float)
            done[1].append((q, q.min(1), q.max(1)))
            done[0] = len(faces)
            if len(done[1]) > 24:
                done[1] = [tuple(np.concatenate(v) for v in zip(*done[1]))]
        yield from done[1]


class Face:
    """The reading face as a drawing plane. Z runs toward the reader and ends at 0."""

    def __init__(self, mesh, loc):
        self.mesh = mesh
        o, a, b = loc(0.0, 0.0), loc(1.0, 0.0), loc(0.0, 1.0)
        x = [p - q for p, q in zip(a, o)]
        y = [p - q for p, q in zip(b, o)]
        n = (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])
        self.o, self.x, self.y, self.n = o, x, y, n
        self.names = {m[0]: i for i, m in reversed(list(enumerate(mesh.materials)))}
        self.back, self.thin = -SINK if n[2] < 0.9 else -0.012, 1.0  # paint on a deck is shallow
        self.paint = False
        self.skin = None  # depth of an even surface under the writing

    def seat(self, w, h):
        """Find the panel behind the sign. Lines end 3 mm inside it, plates clear it."""
        o, x, y, n = map(np.array, (self.o, self.x, self.y, self.n))
        near = []
        reach = 0.5 * math.hypot(w, h) * max(1.0, np.linalg.norm(x), np.linalg.norm(y)) + 0.2
        for faces, lo, hi in _solid(self.mesh):
            faces = faces[((lo < o + reach) & (hi > o - reach)).all(1)]
            if len(faces):
                q = (faces - o) @ np.linalg.inv(np.stack((x, y, n)))
                lo, hi = q.min(1), q.max(1)
                keep = (lo[:, 0] < w / 2) & (hi[:, 0] > -w / 2) & (lo[:, 1] < h / 2) & (hi[:, 1] > -h / 2)
                keep &= (hi[:, 2] < 1e-5) & (lo[:, 2] > -0.16)
                near.append(q[keep])
        q = np.concatenate(near) if near else np.empty((0, 3, 3))
        depth = []
        for u, v in ((-0.42, 0.05), (-0.2, -0.21), (0.013, 0.03), (0.22, 0.2), (0.41, -0.07)):
            a, b, c = (q[:, i, :2] - (u * w, v * h) for i in range(3))
            k = [p[:, 0] * r[:, 1] - p[:, 1] * r[:, 0] for p, r in ((b, c), (c, a), (a, b))]
            area = sum(k)
            flat = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1)
            hit = (np.abs(area) > 0.5 * flat + 1e-7) & (np.minimum.reduce([t * np.sign(area) for t in k]) >= -1e-6 * np.abs(area))
            if hit.any():
                z = sum(k[i][hit] * q[hit, i, 2] for i in range(3)) / area[hit]
                depth.append(-z.max())
        if not depth and getattr(self.mesh, "sign_gap", 0):  # measured on the host mesh
            depth = [self.mesh.sign_gap] * 5
        if depth:
            self.back = -max(d for d in depth if d < min(depth) + 0.03) - 0.003
            self.thin = min(1.0, min(depth) / 0.0105)
        else:  # the host is another mesh: stay in the old letters' own plane
            self.skin, self.paint = -0.0031, True
        if n[2] > 0.9:  # paint on a deck
            self.skin, self.paint = -min(depth) if depth and min(depth) > 0.0034 else -0.0031, True
        elif depth:
            if len(depth) > 3 and max(depth) - min(depth) < 0.0015 and min(depth) > 0.0034:
                self.skin = -min(depth)

    def slot(self, *names):
        """First of the named finishes which this mesh palette knows."""
        return next(self.names[n] for n in names if n in self.names)

    def pt(self, u, v, z):
        return tuple(o + u * a + v * b + z * c for o, a, b, c in zip(self.o, self.x, self.y, self.n))

    def face(self, pts, slot):
        self.mesh.face([self.pt(*p) for p in pts], slot, collide=False)

    def slab(self, ring, top, slot, edge=0.004, back=None):
        """A thin plate with a bevelled front edge. A top of -0.007 means its nominal height."""
        back = self.back if back is None else back
        top *= self.thin
        edge = min(edge, 0.9 * (top - back))
        cx = sum(p[0] for p in ring) / len(ring)
        cy = sum(p[1] for p in ring) / len(ring)
        hw = max(abs(p[0] - cx) for p in ring)
        hh = max(abs(p[1] - cy) for p in ring)
        inner = [(cx + (x - cx) * (1 - edge / hw), cy + (y - cy) * (1 - edge / hh)) for x, y in ring]
        rows = [[(*p, back) for p in ring], [(*p, top - edge * 0.7) for p in ring], [(*p, top) for p in inner]]
        self.face(rows[0][::-1], slot)
        for a, b in zip(rows, rows[1:]):
            for i in range(len(ring)):
                self.face((a[i - 1], a[i], b[i], b[i - 1]), slot)
        self.face(rows[-1], slot)
        if hw > 0.06:  # a plate becomes the surface under the writing, a stud does not
            self.skin, self.paint = top, False

    def strip(self, path, width, top, slot, *, closed=False, back=None):
        """A line of constant width with mitred bends.

        Thin lines over an even surface are inlay, 3 mm proud of it. The rest
        are raised and their edges run back into the host.
        """
        flat = back is None and self.skin is not None and (self.paint or width <= FINE)
        back = self.back if back is None else back
        top = min(self.skin + 0.0031 + 0.1 * top, -0.0002) if flat else top * self.thin
        pts = [path[0]]
        for p in path[1:]:
            if math.dist(p, pts[-1]) > 0.0004:
                pts.append(p)
        if closed and math.dist(pts[0], pts[-1]) < 0.0004:
            pts.pop()
        n = len(pts)
        if n < 2:
            return
        half = width * 0.5
        left, right = [], []
        for i, (x, y) in enumerate(pts):
            before = pts[i - 1] if i or closed else None
            after = pts[(i + 1) % n] if i + 1 < n or closed else None
            d = []
            for a, b in ((before, (x, y)), ((x, y), after)):
                if a is not None and b is not None:
                    k = math.dist(a, b)
                    d.append(((b[0] - a[0]) / k, (b[1] - a[1]) / k))
            tx, ty = d[0][0] + d[-1][0], d[0][1] + d[-1][1]
            k = math.hypot(tx, ty)
            if k < 0.3:
                tx, ty, k = d[-1][0], d[-1][1], 1.0
            tx, ty = tx / k, ty / k
            reach = half / max(0.62, tx * d[0][0] + ty * d[0][1])
            left.append((x - ty * reach, y + tx * reach))
            right.append((x + ty * reach, y - tx * reach))
        # A slight fall along the stroke keeps crossings out of one plane.
        z = [top - 0.0007 * (1.0 if flat else self.thin) * i / (n - 1) for i in range(n)]
        if closed:
            z = [top] * n
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            a, b, c, d = right[i], right[j], left[j], left[i]
            self.face(((*a, z[i]), (*b, z[j]), (*c, z[j]), (*d, z[i])), slot)
            if flat:
                continue
            self.face(((*a, back), (*b, back), (*b, z[j]), (*a, z[i])), slot)
            self.face(((*c, back), (*d, back), (*d, z[i]), (*c, z[j])), slot)
        if not closed and not flat:
            for i, (a, b) in ((0, (left[0], right[0])), (n - 1, (right[-1], left[-1]))):
                self.face(((*a, back), (*b, back), (*b, z[i]), (*a, z[i])), slot)

    def rule(self, x0, x1, y, width, top, slot):
        if x1 - x0 > 2.5 * width:
            self.strip([(x0, y), (x1, y)], width, top, slot)

    def dot(self, x, y, r, top, slot, n=12):
        ring = _arc(x, y, r, r, 0, 360, n)[:-1]
        self.slab(ring, top, slot, edge=min(0.003, r * 0.3))


# --- plain words -----------------------------------------------------------
# A monoline route hand with rounded shoulders, on a cap height of one.
_O = _tablet(0.62, 1.0, 0.27, 4)
_O = [(x + 0.31, y + 0.5) for x, y in _O] + [(_O[0][0] + 0.31, _O[0][1] + 0.5)]


def _line(*p):
    return list(p)


_PLAIN = {
    "A": (0.62, [_line((0, 0), (0, 0.7)) + _arc(0.31, 0.7, 0.31, 0.3, 180, 0) + [(0.62, 0)], _line((0, 0.36), (0.62, 0.36))]),
    "B": (0.58, [_line((0, 0), (0, 1), (0.32, 1)) + _arc(0.32, 0.76, 0.22, 0.24, 90, -90, 6) + [(0, 0.52)],
                 _line((0.32, 0.52)) + _arc(0.32, 0.26, 0.26, 0.26, 90, -90, 6) + [(0, 0)]]),
    "C": (0.58, [_arc(0.31, 0.7, 0.29, 0.3, 25, 180, 7) + _arc(0.31, 0.3, 0.31, 0.3, 180, 335, 7)]),
    "D": (0.62, [_line((0, 0), (0, 1), (0.3, 1)) + _arc(0.3, 0.68, 0.32, 0.32, 90, 0, 5) + _arc(0.3, 0.32, 0.32, 0.32, 0, -90, 5) + [(0, 0)]]),
    "E": (0.52, [_line((0.52, 1), (0, 1), (0, 0), (0.52, 0)), _line((0, 0.52), (0.42, 0.52))]),
    "F": (0.5, [_line((0.5, 1), (0, 1), (0, 0)), _line((0, 0.5), (0.41, 0.5))]),
    "G": (0.62, [_arc(0.31, 0.7, 0.3, 0.3, 25, 180, 7) + _arc(0.31, 0.3, 0.31, 0.3, 180, 360, 8) + [(0.62, 0.47), (0.36, 0.47)]]),
    "H": (0.6, [_line((0, 0), (0, 1)), _line((0.6, 0), (0.6, 1)), _line((0, 0.52), (0.6, 0.52))]),
    "I": (0.02, [_line((0.01, 0), (0.01, 1))]),
    "J": (0.42, [_line((0.42, 1), (0.42, 0.26)) + _arc(0.2, 0.26, 0.22, 0.26, 0, -160, 6)]),
    "K": (0.56, [_line((0, 0), (0, 1)), _line((0.54, 1), (0.04, 0.48), (0.56, 0))]),
    "L": (0.48, [_line((0, 1), (0, 0), (0.48, 0))]),
    "M": (0.74, [_line((0, 0), (0, 1), (0.37, 0.36), (0.74, 1), (0.74, 0))]),
    "N": (0.6, [_line((0, 0), (0, 1), (0.6, 0), (0.6, 1))]),
    "O": (0.62, [_O]),
    "P": (0.56, [_line((0, 0), (0, 1), (0.29, 1)) + _arc(0.29, 0.73, 0.27, 0.27, 90, -90, 7) + [(0, 0.46)]]),
    "Q": (0.62, [_O, _line((0.38, 0.24), (0.64, -0.04))]),
    "R": (0.57, [_line((0, 0), (0, 1), (0.29, 1)) + _arc(0.29, 0.74, 0.26, 0.26, 90, -90, 7) + [(0, 0.48)], _line((0.28, 0.46), (0.57, 0))]),
    "S": (0.54, [_arc(0.27, 0.76, 0.25, 0.24, 30, 250, 8) + _arc(0.27, 0.27, 0.27, 0.27, 68, -150, 9)]),
    "T": (0.56, [_line((0, 1), (0.56, 1)), _line((0.28, 0.98), (0.28, 0))]),
    "U": (0.6, [_line((0, 1), (0, 0.3)) + _arc(0.3, 0.3, 0.3, 0.3, 180, 360, 8) + [(0.6, 1)]]),
    "V": (0.6, [_line((0, 1), (0.3, 0), (0.6, 1))]),
    "W": (0.84, [_line((0, 1), (0.21, 0), (0.42, 0.72), (0.63, 0), (0.84, 1))]),
    "X": (0.58, [_line((0, 0), (0.58, 1)), _line((0, 1), (0.58, 0))]),
    "Y": (0.58, [_line((0, 1), (0.29, 0.47), (0.58, 1)), _line((0.29, 0.48), (0.29, 0))]),
    "Z": (0.56, [_line((0, 1), (0.56, 1), (0, 0), (0.56, 0))]),
    "0": (0.62, [_O]),
    "1": (0.24, [_line((0, 0.8), (0.23, 1), (0.23, 0))]),
    "2": (0.54, [_arc(0.27, 0.73, 0.26, 0.27, 165, -30, 8) + [(0, 0), (0.54, 0)]]),
    "3": (0.54, [_arc(0.26, 0.76, 0.24, 0.24, 150, -90, 8) + _arc(0.26, 0.26, 0.28, 0.26, 90, -155, 9)]),
    "4": (0.58, [_line((0.42, 0), (0.42, 1), (0, 0.27), (0.58, 0.27))]),
    "5": (0.54, [_line((0.48, 1), (0.07, 1), (0.03, 0.56)) + _arc(0.25, 0.31, 0.29, 0.31, 100, -150, 9)]),
    "6": (0.56, [_arc(0.28, 0.3, 0.28, 0.3, 145, -215, 12) + [(0.12, 0.72), (0.4, 1)]]),
    "7": (0.52, [_line((0, 1), (0.52, 1), (0.17, 0))]),
    "8": (0.56, [_arc(0.28, 0.76, 0.23, 0.24, -90, 270, 12), _arc(0.28, 0.26, 0.28, 0.26, 90, 450, 12)]),
    "9": (0.56, [_arc(0.28, 0.7, 0.28, 0.3, -35, 325, 12) + [(0.44, 0.28), (0.16, 0)]]),
    "-": (0.34, [_line((0, 0.5), (0.34, 0.5))]),
    ".": (0.06, [_line((0, 0.03), (0.06, 0.03))]),
    "/": (0.36, [_line((0, -0.05), (0.36, 1.05))]),
    ":": (0.06, [_line((0, 0.25), (0.06, 0.25)), _line((0, 0.75), (0.06, 0.75))]),
}


def words(title, cap):
    """Strokes of a plain word and its length. The baseline is Y = -cap / 2."""
    x, out = 0.0, []
    for part in title.upper().split():
        for c in part:
            wide, strokes = _PLAIN[c]
            out += [[(x + u * cap, (v - 0.5) * cap) for u, v in s] for s in strokes]
            x += (wide + 0.31) * cap
        x += 0.42 * cap
    return out, x - 0.73 * cap


# --- the harbour hand ------------------------------------------------------
_MORE = (
    # A looped ascender, a crossed stem and a long tail, for a livelier line.
    (0.58, (((0.0, 0.0), (0.34, 0.5), (0.46, 1.72), (0.24, 1.7)), ((0.24, 1.7), (0.08, 1.66), (0.12, -0.16), (0.58, 0.02)))),
    (0.78, (((0.0, 0.0), (0.2, 0.2), (0.1, 1.0), (0.42, 1.02)), ((0.42, 1.02), (0.8, 1.0), (0.72, 0.0), (0.4, 0.0)),
            ((0.4, 0.0), (0.16, 0.02), (0.3, 0.42), (0.78, 0.1)))),
    (0.7, (((0.0, 0.0), (0.22, 0.24), (0.3, 1.0), (0.52, 0.98)), ((0.52, 0.98), (0.6, 0.4), (0.5, -0.8), (0.18, -0.72)),
           ((0.18, -0.72), (0.02, -0.62), (0.3, -0.1), (0.7, 0.04)))),
    (0.6, (((0.0, 0.0), (0.2, 0.3), (0.24, 0.8), (0.26, 1.0)), ((0.26, 1.0), (0.4, 0.8), (0.52, 0.9), (0.44, 0.5)),
           ((0.44, 0.5), (0.36, 0.1), (0.42, -0.06), (0.6, 0.03)))),
)


def hand(title, x_height):
    """The same letters always give the same strokes, so a name has one spelling."""
    from .nightlane.hallmarks import _HAND

    signs = _HAND + _MORE
    x, out = 0.0, []
    for part in title.upper().split():
        run, last = [], None
        for i, c in enumerate(part[:9]):
            k = (ord(c) * 7 + (3 * i if c in "EATS" else 0)) % len(signs)
            if k == last:
                k = (k + 3) % len(signs)
            last = k
            step, strokes = signs[k]
            for s in strokes:
                bend = _bend(*((x + u * x_height, v * x_height) for u, v in s))
                run += bend if not run else bend[1:]
            x += step * x_height
        out.append(run)
        x += 0.62 * x_height
    return out, x - 0.62 * x_height


# --- line marks --------------------------------------------------------------
# Each mark is a list of (path, width) inside a unit box.
def _borrowed(key):
    from .nightlane.hallmarks import MARKS

    out = []

    class Ink:
        white = honey = None

    MARKS[key](Ink, lambda path, d, material=None: out.append(([(p[0], p[1]) for p in path], d)))
    return out


def _mark(*lines):
    return [(p, 0.05) for p in lines]


_CIRCLE = _arc(0, 0, 0.42, 0.42, 0, 360, 24)
_OWN = {
    # transit
    "tram": _mark(_arc(0, 0.08, 0.27, 0.3, 0, 180, 10) + [(-0.27, -0.2), (0.27, -0.2), (0.27, 0.08)],
                  [(-0.27, 0.06), (0.27, 0.06)], [(-0.18, -0.22), (-0.3, -0.42)], [(0.18, -0.22), (0.3, -0.42)]),
    "ferry": _mark([(-0.42, -0.02), (0.42, -0.02), (0.26, -0.24), (-0.26, -0.24), (-0.42, -0.02)],
                   [(-0.2, 0.0), (-0.2, 0.2), (0.14, 0.2), (0.2, 0.0)],
                   _bend((-0.44, -0.4), (-0.2, -0.28), (-0.12, -0.52), (0.02, -0.4), 5) + _bend((0.02, -0.4), (0.18, -0.28), (0.26, -0.52), (0.44, -0.4), 5)[1:]),
    "ship": _mark([(0, 0.44), (0.13, 0.12), (0.4, -0.24), (0.1, -0.18), (0, -0.36), (-0.1, -0.18), (-0.4, -0.24), (-0.13, 0.12), (0, 0.44)]),
    "berth": _mark(_arc(0, 0, 0.4, 0.4, 62, 388, 22), [(0, 0.44), (0, -0.12)], [(-0.15, 0.04), (0, -0.14), (0.15, 0.04)]),
    "lift": _mark([(-0.26, 0.42), (0.26, 0.42), (0.26, -0.42), (-0.26, -0.42), (-0.26, 0.42)],
                  [(-0.1, 0.1), (0, 0.22), (0.1, 0.1)], [(-0.1, -0.1), (0, -0.22), (0.1, -0.1)]),
    "stair": _mark([(-0.42, -0.36), (-0.14, -0.36), (-0.14, -0.1), (0.14, -0.1), (0.14, 0.16), (0.42, 0.16), (0.42, 0.4)]),
    "bridge": _mark([(-0.46, -0.12), (0.46, -0.12)], _arc(0, -0.12, 0.34, 0.4, 0, 180, 12), [(0, 0.26), (0, -0.1)],
                    [(-0.19, 0.18), (-0.19, -0.1)], [(0.19, 0.18), (0.19, -0.1)]),
    "arrow": _mark([(-0.42, 0), (0.42, 0)], [(0.16, 0.24), (0.42, 0), (0.16, -0.24)]),
    "gate": _mark([(-0.32, -0.42), (-0.32, 0.12)] + _arc(0, 0.12, 0.32, 0.3, 180, 0, 10) + [(0.32, -0.42)], [(0, -0.36), (0, 0.12)], [(-0.12, -0.02), (0, 0.13), (0.12, -0.02)]),
    # civic and house
    "house": _mark([(-0.42, 0.04), (0, 0.4), (0.42, 0.04)], [(-0.28, 0.12), (-0.28, -0.38), (0.28, -0.38), (0.28, 0.12)]),
    "tern": _mark(_bend((-0.48, 0.06), (-0.3, 0.36), (-0.12, 0.26), (0, 0.06), 7) + _bend((0, 0.06), (0.12, 0.26), (0.3, 0.36), (0.48, 0.06), 7)[1:],
                  [(-0.13, -0.42), (0, -0.14), (0.13, -0.42)], [(0, 0.2), (0, -0.16)]),
    "book": _mark(_bend((0, 0.26), (-0.14, 0.38), (-0.3, 0.34), (-0.44, 0.28), 5) + [(-0.44, -0.28)] + _bend((-0.44, -0.28), (-0.3, -0.22), (-0.14, -0.2), (0, -0.32), 5)[1:]
                  + _bend((0, -0.32), (0.14, -0.2), (0.3, -0.22), (0.44, -0.28), 5)[1:] + [(0.44, 0.28)] + _bend((0.44, 0.28), (0.3, 0.34), (0.14, 0.38), (0, 0.26), 5)[1:], [(0, 0.24), (0, -0.3)]),
    "post": _mark([(-0.42, 0.28), (0.42, 0.28), (0.42, -0.28), (-0.42, -0.28), (-0.42, 0.28)], [(-0.38, 0.24), (0, -0.06), (0.38, 0.24)]),
    "crown": _mark([(-0.4, -0.26), (-0.42, 0.24), (-0.18, 0.0), (0, 0.38), (0.18, 0.0), (0.42, 0.24), (0.4, -0.26), (-0.4, -0.26)]),
    "star": _mark([(0, 0.46), (0.1, 0.1), (0.46, 0), (0.1, -0.1), (0, -0.46), (-0.1, -0.1), (-0.46, 0), (-0.1, 0.1), (0, 0.46)]),
    "sun": _mark(_arc(0, -0.16, 0.24, 0.24, 0, 180, 10), [(-0.46, -0.18), (0.46, -0.18)], [(0, 0.2), (0, 0.42)], [(-0.26, 0.12), (-0.38, 0.28)], [(0.26, 0.12), (0.38, 0.28)]),
    "wave": _mark(*[_bend((-0.46, y), (-0.22, y + 0.24), (-0.14, y - 0.24), (0.02, y), 6) + _bend((0.02, y), (0.18, y + 0.24), (0.26, y - 0.24), (0.46, y), 6)[1:] for y in (0.2, -0.02, -0.24)]),
    "ridge": _mark([(-0.46, -0.28), (-0.14, 0.26), (0.06, -0.04), (0.2, 0.14), (0.46, -0.28)], [(-0.36, -0.4), (0.36, -0.4)]),
    "delta": _mark([(-0.44, -0.34), (0, 0.42), (0.44, -0.34), (-0.44, -0.34)], _bend((0, 0.4), (-0.12, 0.1), (0.14, -0.06), (0, -0.33), 7), [(-0.02, 0.0), (-0.19, -0.33)], [(0.03, -0.08), (0.19, -0.33)]),
    "tree": _mark([(0, -0.44), (0, 0.06)], _arc(0, 0.16, 0.3, 0.28, -70, 250, 16), [(-0.12, 0.02), (0, -0.1), (0.12, 0.06)]),
    "column": _mark([(-0.38, 0.34), (0.38, 0.34)], [(-0.38, -0.38), (0.38, -0.38)], [(-0.24, 0.32), (-0.24, -0.36)], [(0, 0.32), (0, -0.36)], [(0.24, 0.32), (0.24, -0.36)]),
    # trades
    "clock": _mark(_CIRCLE, [(0, 0.26), (0, 0), (0.17, -0.1)]),
    "needle": _mark([(-0.38, -0.4), (0.3, 0.34)], _arc(0.335, 0.375, 0.07, 0.07, 0, 360, 10), _bend((0.38, 0.32), (0.52, -0.1), (0.0, -0.06), (-0.02, -0.4), 9)),
    "grain": _mark([(0, -0.46), (0, 0.44)], *[[(-0.24, y + 0.2), (0, y), (0.24, y + 0.2)] for y in (-0.2, 0.0, 0.2)]),
    "petal": _mark(*[[(0.09 * math.cos(a), 0.09 * math.sin(a))] + _bend((0.09 * math.cos(a), 0.09 * math.sin(a)), (0.4 * math.cos(a - 0.6), 0.4 * math.sin(a - 0.6)), (0.5 * math.cos(a - 0.2), 0.5 * math.sin(a - 0.2)), (0.44 * math.cos(a), 0.44 * math.sin(a)), 4)[1:] + _bend((0.44 * math.cos(a), 0.44 * math.sin(a)), (0.5 * math.cos(a + 0.2), 0.5 * math.sin(a + 0.2)), (0.4 * math.cos(a + 0.6), 0.4 * math.sin(a + 0.6)), (0.09 * math.cos(a), 0.09 * math.sin(a)), 4)[1:] for a in (math.pi / 2 + math.tau * i / 5 for i in range(5))]),
    "gem": _mark([(-0.42, 0.1), (-0.2, 0.34), (0.2, 0.34), (0.42, 0.1), (0, -0.4), (-0.42, 0.1)], [(-0.4, 0.1), (0.4, 0.1)], [(-0.14, 0.1), (0, -0.36), (0.14, 0.1)]),
    "cog": _mark(_arc(0, 0, 0.26, 0.26, 0, 360, 20), *[[(0.27 * math.cos(a), 0.27 * math.sin(a)), (0.44 * math.cos(a), 0.44 * math.sin(a))] for a in (math.tau * i / 8 for i in range(8))]),
    "harp": _mark([(-0.3, -0.4), (-0.3, 0.38)] + _bend((-0.3, 0.38), (0.0, 0.5), (0.04, 0.1), (0.38, 0.22), 8)[1:] + [(-0.3, -0.4)], [(-0.12, 0.3), (-0.12, -0.2)], [(0.06, 0.16), (0.06, 0.0)]),
    "loaf": _mark(_arc(0, -0.12, 0.42, 0.38, 0, 180, 14) + [(-0.42, -0.26), (0.42, -0.26), (0.42, -0.12)], [(-0.2, 0.06), (-0.1, 0.2)], [(0.0, 0.04), (0.1, 0.2)], [(0.2, 0.0), (0.28, 0.12)]),
    "lamp": _mark([(-0.36, -0.06), (-0.16, 0.34), (0.16, 0.34), (0.36, -0.06), (-0.36, -0.06)], _arc(0, -0.08, 0.13, 0.15, 180, 360, 8), [(0, 0.34), (0, 0.46)]),
    "kite": _mark([(0, 0.46), (0.28, 0.1), (0, -0.22), (-0.28, 0.1), (0, 0.46)], [(-0.26, 0.1), (0.26, 0.1)], _bend((0, -0.22), (0.12, -0.32), (-0.14, -0.36), (0.04, -0.48), 6)),
    "jar": _mark([(-0.16, 0.42), (0.16, 0.42)], [(-0.12, 0.42), (-0.12, 0.26)] + _bend((-0.12, 0.26), (-0.4, 0.1), (-0.36, -0.4), (-0.14, -0.42), 8)[1:] + [(0.14, -0.42)] + _bend((0.14, -0.42), (0.36, -0.4), (0.4, 0.1), (0.12, 0.26), 8)[1:] + [(0.12, 0.42)]),
}
for _k in ("needle", "petal"):
    _OWN[_k] = [(p, 0.042) for p, _ in _OWN[_k]]


def mark(key):
    return _OWN[key] if key in _OWN else _borrowed(key)


def _finishes(f):
    s = f.slot
    return dict(
        brass=s("MI_PBR_CopperBrass", "mer_gold_trim"),
        bronze=s("MI_PBR_AnodizedBronze", "mer_grate_steel", "mer_gold_trim"),
        cobalt=s("MI_PBR_SCHull_PolarisBlue", "accent_teal", "mn_drain_grate"),
        dark=s("MI_PBR_SCHull_GunshipDark", "mn_drain_grate"),
        wine=s("MI_PBR_VelvetCrimson", "accent_red", "mn_drain_grate"),
        green=s("MI_PBR_VelvetEmerald", "olive_trim", "mn_drain_grate"),
        wood=s("MI_PBR_WalnutPolished", "mer_maritime_timber", "mn_drain_grate"),
        teak=s("MI_PBR_TeakMarine", "mer_maritime_timber", "mn_drain_grate"),
        linen=s("MI_PBR_LinenCream", "mer_plaza_travertine", "mn_sidewalk_curb"),
        stone=s("MI_PBR_TerrazzoTile", "mn_retaining_wall", "mn_sidewalk_curb"),
    )


class Line:
    """Mark and writing set out on one centre line, measured before drawing."""

    def __init__(self, item, h, plain, size=None):
        self.runs = []
        x = 0.0
        self.size = size or h
        if item.mark:
            k = self.size
            self.runs += [([(x + (a + 0.5) * k, b * k) for a, b in p], max(0.0065, d * k * 0.92), True) for p, d in mark(item.mark)]
            x += k * (1.34 if item.text else 1.0)
        if item.text:
            if plain:
                cap = min(CAP, 0.46 * h)
                strokes, n = words(item.text, cap)
                self.runs += [([(x + a, b) for a, b in s], max(0.0062, 0.092 * cap), False) for s in strokes]
            else:
                hh = 0.385 * h
                strokes, n = hand(item.text, hh)
                self.runs += [([(x + a, b - 0.42 * hh) for a, b in s], max(0.0068, 0.085 * hh), False) for s in strokes]
            x += n
        self.width = x

    def draw(self, f, x, top, ink, accent, y=0.0):
        for path, wide, own in self.runs:
            f.strip([(x + a, y + b) for a, b in _ease(path, max(0.0012, 0.13 * wide))], wide, top, accent if own else ink)
        return x + self.width


def _fit(item, h, plain, room):
    line = Line(item, h, plain)
    while line.width > room and h > 0.03:
        h *= max(0.6, min(0.96, room / line.width))
        line = Line(item, h, plain)
    return line, h


def _extent(title, width, height, style):
    from Tools.site_letters import outline

    pts, _ = outline(title, width, height, style)
    return [max(p[i] for p in pts) - min(p[i] for p in pts) for i in (0, 1)] if pts else (0.0, 0.0)


def draw(mesh, loc, title, width, height, slot, *, style=None, full=False, **change):
    """Replace one inscription. Keywords override its row in quiet_names.

    The old letters rarely filled the width they were given, and their panel may
    end where they did. So the new sign keeps to the letters' own extent, unless
    the caller knows that the full width is backed.
    """
    item = find(title)._replace(**change)
    if item.title in DESTINATIONS and height < 0.22:  # a direction, not the front of the house
        item = item._replace(look="ink", plain=True, text=item.title)
    elif item.title in FRONTS and height > 0.45:
        item = item._replace(look="ink", mark=FRONTS[item.title], plain=False, text=item.title)
    elif height > 1.2 and item.text and item.look == "ink" and not item.text.isdigit():
        # A pier head, read from the water: its name by hand, no small print.
        item = item._replace(plain=False, text=" ".join(t for t in item.text.split() if not t.isdigit()) or item.text)
    if not full:
        width = min(width, _extent(title, width, height, style or getattr(mesh, "lettering_style", "civic"))[0])
    f = Face(mesh, loc)
    f.seat(width, height)
    m = _finishes(f) if not isinstance(mesh, Loose) else dict.fromkeys(("brass", "bronze"), slot)
    w, h = width * 0.985, height * 0.985
    if item.look == "count" and width > 4.0:
        _pad(f, m, item, w, h, slot)
    else:
        LOOKS[item.look](f, m, item, w, h, slot)
    return item


def _ink(f, m, item, w, h, ink):
    """Raised line straight on the old panel, with a hairline to either end."""
    line, k = _fit(item, min(0.92 * h, max(0.52, 0.62 * h)), item.plain, 0.86 * w)
    x = -w / 2 if h < 0.24 and line.width > 0.3 * w else -line.width / 2
    end = line.draw(f, x, 0.0, ink, ink)
    gap = 0.32 * k
    for a, b in ((-w / 2, x - gap), (end + gap, w / 2)):
        if b - a > 0.09:
            f.rule(a, b, 0.0, 0.0065, -0.001, m["brass"])


def _low(f, m, item, w, h, ink):
    """Small writing at the left, over one low lit line."""
    k = min(0.7 * h, 0.4)
    line, k = _fit(item, k, item.plain, 0.92 * w)
    half, x = w / 2, -w / 2 + 0.012
    if w > 1.6 and line.width < 0.5 * w:  # a long board: gather the group in the middle
        half, x = min(half, 0.72 * line.width), -line.width / 2
    line.draw(f, x, 0.0, ink, ink, y=h * 0.5 - 0.5 * k - 0.008)
    f.rule(-half, half, -h / 2 + 0.007, 0.0095, -0.001, ink)


def _enamel(f, m, item, w, h, ink):
    """A slim enamel plate with a thin brass rim, mark at one end."""
    ph = max(0.15, min(0.94 * h, 0.52)) if h > 0.16 else h
    line, k = _fit(item, 0.76 * ph, item.plain, w - 1.0 * ph)
    pw = min(w, max(line.width + 1.9 * ph, 0.52 * w))
    round_ = ph * (0.49 if item.turn % 2 else 0.2)
    f.slab(_tablet(pw, ph, round_), -0.007, m[item.coat])
    t = 0.0075
    f.strip(_tablet(pw - 2.6 * t, ph - 2.6 * t, max(0.01, round_ - 1.3 * t)), t, -0.003, m["brass"], closed=True)
    x = -pw / 2 + 0.52 * ph
    end = line.draw(f, x, 0.0, ink, ink)
    f.rule(end + 0.3 * k, pw / 2 - 0.42 * ph, 0.0, 0.0065, -0.002, m["brass"])


def _timber(f, m, item, w, h, ink):
    """An oiled board with inlaid brass, the mark between two lines of the hand."""
    ph = min(0.94 * h, 0.66)
    board = _tablet(w, ph, 0.16 * ph, 2)
    f.slab(board, -0.007, m["wood"], edge=0.006)
    for s in (-1, 1):
        f.rule(-w / 2 + 0.3 * ph, w / 2 - 0.3 * ph, s * 0.4 * ph, 0.007, -0.003, m["brass"])
    line, k = _fit(item, 0.64 * ph, item.plain, w - 1.6 * ph)
    x = -line.width / 2
    end = line.draw(f, x, 0.0, ink, ink)
    for s, a in ((-1, x), (1, end)):
        a += s * 0.36 * ph
        b = s * (w / 2 - 0.42 * ph)
        if s * (b - a) > 0.2:
            f.rule(min(a, b), max(a, b), 0.0, 0.0065, -0.003, m["brass"])
            f.dot(b, 0.0, 0.014, -0.001, m["brass"], 8)


def _blade(f, m, item, w, h, ink):
    """A dark glass blade lit along its lower edge."""
    ph = max(min(h, 0.13), min(0.84 * h, 0.5))
    line, k = _fit(item, 0.7 * ph, item.plain, w - 0.9 * ph)
    y = 0.0
    f.slab([(-w / 2, y - ph / 2), (w / 2 - 0.5 * ph, y - ph / 2), (w / 2, y + ph / 2), (-w / 2 + 0.5 * ph, y + ph / 2)],
           -0.007, m["dark"], edge=0.003)
    f.rule(-w / 2 + 0.05, w / 2 - 0.5 * ph - 0.03, y - ph / 2 + 0.012, 0.0105, -0.001, ink)
    x = -w / 2 + 0.62 * ph if item.turn % 2 else -line.width / 2
    line.draw(f, x, 0.0, ink, ink, y=y + 0.035 * ph)


def _lintel(f, m, item, w, h, ink):
    """A stone tablet with one inlaid mark and paired bronze lines. No writing."""
    ph = min(0.78 * h, 0.5)
    pw = min(w, 5.4 * ph)
    e = 0.24 * ph
    a, b = pw / 2, ph / 2
    ring = [(-a + e, -b), (a - e, -b), (a, -b + e), (a, b - e), (a - e, b), (-a + e, b), (-a, b - e), (-a, -b + e)]
    f.slab(ring, -0.007, m["stone"], edge=0.006)
    r = 0.37 * ph
    f.strip(_arc(0, 0, r, r, 0, 360, 32), 0.0095, -0.002, m["bronze"], closed=True)
    k = 1.3 * r
    for p, d in mark(item.mark):
        f.strip([(x * k, y * k) for x, y in p], max(0.0075, d * k), 0.0, m["bronze"])
    for s in (-1, 1):
        for j, y in enumerate((0.0, 0.11 * ph, -0.11 * ph)):
            x0, x1 = r + (0.16 + 0.1 * bool(j)) * ph, a - (0.44 + 0.3 * bool(j)) * ph
            if x1 - x0 > 0.05:
                f.rule(*sorted((s * x0, s * x1)), y, 0.0085 if j == 0 else 0.0062, -0.003, m["bronze"])
        if a - 0.36 * ph > r + 0.3 * ph:
            c = s * (a - 0.3 * ph)
            f.slab([(c, -0.024), (c + 0.024, 0), (c, 0.024), (c - 0.024, 0)], -0.002, m["bronze"], edge=0.003)


def _pennant(f, m, item, w, h, ink):
    """Woven tails on a brass rod. The mark is stitched on the middle one."""
    rod = 0.44 * h
    f.skin = None  # raised thread, the cloth hangs in front of the board
    f.rule(-w / 2, w / 2, rod, 0.017, -0.001, m["brass"])
    big = min(0.86 * h, 0.62)
    n = max(3, 2 * int(0.5 * w / (0.78 * big)) - 1)
    step = min(w / n, 0.98 * big)
    cloth = (m[item.coat], m["linen"], m["teak"])
    for i in range(n):
        c = i - n // 2
        drop = big * (1.0 if c == 0 else 0.76 if c % 2 else 0.6)
        half = 0.5 * step * (0.93 if c == 0 else 0.8)
        x, y = c * step, rod - 0.005
        z = (-0.0055 - 0.0015 * (abs(c) % 2)) * f.thin
        slot = cloth[0] if c == 0 else cloth[1 + abs(c) % 2]
        notch = 0.16 * drop
        left = [(x - half, y), (x - half, y - drop), (x, y - drop + notch), (x, y)]
        right = [(x, y), (x, y - drop + notch), (x + half, y - drop), (x + half, y)]
        for q in (left, right):
            f.face([(*p, z) for p in q], slot)
            f.face([(*p, f.back) for p in q[::-1]], slot)
        rim = [left[0], left[1], left[2], right[2], right[3]]
        for a, b in zip(rim, rim[1:]):
            f.face(((*a, f.back), (*b, f.back), (*b, z), (*a, z)), slot)
        if c == 0:
            k = 0.54 * big
            for p, d in mark(item.mark):
                f.strip([(x + u * k, y - 0.44 * drop + v * k) for u, v in p], max(0.0075, d * k), 0.0, ink)
        else:
            f.strip([(x - 0.72 * half, y - 0.24 * drop), (x, y - 0.17 * drop), (x + 0.72 * half, y - 0.24 * drop)], 0.008, -0.003, m["brass"])


def _pad(f, m, item, w, h, ink):
    """Painted landing mark: open ring, heading and one tick for each number."""
    r = 0.5 * min(w, h)
    t = 0.036 * r
    for a in (28, 208):
        f.strip(_arc(0, 0, r - t, r - t, a, a + 124, 28), t, 0.0, ink)
    f.strip([(-0.2 * r, 0.52 * r), (0, 0.72 * r), (0.2 * r, 0.52 * r)], t, 0.0, ink)
    n = int("".join(c for c in item.title if c.isdigit()) or 1)
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.17 * r
        f.strip([(x, -0.22 * r), (x, 0.2 * r)], t, 0.0, ink)


def _count(f, m, item, w, h, ink):
    """A bay number as a small plain figure inside a fine ring."""
    r = 0.5 * min(w, h, 0.36)
    ring = r > 0.075
    if ring:
        f.strip(_arc(0, 0, r - 0.004, r - 0.004, 0, 360, 28), 0.0072, -0.001, ink, closed=True)
    cap = min(CAP, (0.9 if ring else 1.7) * r)
    strokes, n = words(item.text, cap)
    for s in strokes:
        f.strip([(a - n / 2, b) for a, b in s], max(0.0064, 0.092 * cap), 0.0, ink)


LOOKS = dict(ink=_ink, low=_low, enamel=_enamel, timber=_timber, blade=_blade, lintel=_lintel, pennant=_pennant, count=_count)


def replaces(title, width, height, style="civic"):
    """True when the old capitals would stand taller than a small plate."""
    return _extent(title, width, height, style)[1] > SMALL


def on(p, title, width, height, depth, slot, **change):
    """Draw on a modelling frame whose own Z already points at the reader."""
    if p.flip:
        raise ValueError("A sign must face the reader")
    return draw(p.mesh, lambda u, v: p.pt(u, v, depth), title, width, height, slot, **change)


def column(p, x, y, z, width, height, title, slot, accent=None):
    """A tall blade facing -Y: an upright mark, then the name written upward."""
    if p.flip:
        raise ValueError("A sign must face the reader")
    k = min(0.86 * width, 0.42)
    f = Face(p.mesh, lambda u, v: p.pt(x + u, y, z + v))
    f.seat(width, height)
    top = 0.5 * height - 0.5 * k
    for path, d in mark(find(title).mark):
        f.strip([(a * k, top + b * k) for a, b in path], max(0.0075, d * k * 0.92), 0.0, slot if accent is None else accent)
    rest = height - 1.3 * k
    low = z - 0.5 * height + 0.5 * rest
    return draw(p.mesh, lambda u, v: p.pt(x - v, y, low + u), title, rest, width, slot, full=True, mark=None, look="low")


class Loose:
    """Collects triangles by slot name, for signs added to an archived mesh."""

    flip = False

    def __init__(self, *slots, gap):
        self.materials = [(s,) for s in slots]
        self.faces, self.sign_gap, self.mesh = {}, gap, self

    def face(self, pts, slot, collide=False):
        self.faces.setdefault((slot, collide), []).extend((pts[0], pts[i], pts[i + 1]) for i in range(1, len(pts) - 1))


def roundel(p, key, r, depth, plate, rim, slot):
    """A turned disc with a fine rim and one raised mark."""
    p.drum(0.0, 0.0, 0.5 * depth, r, r, depth, plate, 32)
    f = Face(p.mesh, lambda u, v: p.pt(u, v, depth + 0.006))
    f.back = -0.008
    f.strip(_arc(0, 0, 0.93 * r, 0.93 * r, 0, 360, 32), 0.05 * r, 0.0, rim, closed=True)
    for path, d in mark(key):
        f.strip([(a * 1.3 * r, b * 1.3 * r) for a, b in path], 1.3 * d * r, 0.0, slot)


def rooftop(p, title, height, depth, slot, *, key=None, start=None, stop=None):
    """Tube writing across two rails. Each word is one unbroken stroke.

    The line begins at start, ends at stop, or is centred on the frame.
    """
    f = Face(p.mesh, lambda u, v: p.pt(u, v, depth))
    f.back = -depth - 0.012
    size = 0.385 * height
    strokes, length = hand(title, size)
    room = 0.74 * height if key else 0.0
    gap = 0.4 * height if key else 0.0
    x = start if start is not None else stop - length - room - gap if stop is not None else -0.5 * (length + room + gap)
    if key:
        for path, d in mark(key):
            f.strip([(x + (a + 0.5) * room, b * room) for a, b in path], 0.9 * d * room, 0.0, slot)
    for path in strokes:
        path = [(x + room + gap + a, b - 0.42 * size) for a, b in path]
        f.strip(_ease(path, 0.006), 0.085 * size, 0.0, slot)
