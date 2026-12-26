"""Real laundry on a two-strand pulley line. All cloth is a closed thin shell.

A garment is cut as flat panels in the plane of the line (x, depth below the
line). Depth decides how far the folds swing out of that plane. Top edges sink
between their pegs. Panels pinch to an edge, so sleeves and legs look sewn.
"""

from __future__ import annotations

from math import cos, exp, pi, radians, sin
from random import Random

from .frame import SPACE
from .hardware import Slack, along, lead

HUB = 0.7
SPREAD = 0.25


class Drape:
    """Folds that start at the pegs and open towards a free hem."""

    def __init__(self, r, pegs, wave=0.3, depth=0.045, lean=0.0, droop=0.03):
        self.pegs = sorted(pegs)
        self.wave = wave * r.uniform(0.88, 1.14)
        self.phase = r.uniform(0.0, 6.28)
        self.twist = r.uniform(-1.4, 1.4)
        self.depth = depth
        self.lean = lean
        self.droop = droop
        self.skew = r.uniform(-0.05, 0.05)

    def sink(self, x):
        p = self.pegs
        for a, b in zip(p, p[1:]):
            if a <= x <= b:
                s = (x - a) / (b - a)
                return self.droop * 4.0 * s * (1.0 - s)
        edge = p[0] - x if x < p[0] else x - p[-1]
        return min(0.05, 0.42 * edge)

    def out(self, x, d):
        """Offset of the middle of the cloth out of the plane of the line."""
        g = self.depth * d / (d + 0.22)
        a = 2.0 * pi * x / self.wave
        b = a + self.phase + self.twist * d
        y = g * (sin(b) + 0.24 * sin(2.0 * b + 1.1) + 0.42 * sin(0.53 * a - 1.7 * self.phase + d))
        # Tight pleats run down from each peg and die out below the chest.
        for p in self.pegs:
            y += 0.02 * exp(-d / 0.3) * sin(min(1.0, 7.0 * d) * pi * 0.5) * exp(-((x - p) / 0.055) ** 2)
        return y + self.lean * d * (0.45 + 0.55 * d)


def panel(m, hang, us, vs, point, coat, thick=0.012):
    """Two skins that meet at the sides, the top and the bottom."""
    nu, nv = len(us) - 1, len(vs) - 1
    front, back = [], []
    for v in vs:
        rows = [], []
        for u in us:
            x, d, y = point(u, v)
            lens = thick * (4.0 * u * (1.0 - u)) ** 0.5
            lens *= min(1.0, 0.25 + 5.0 * v) * (0.35 if v == 1.0 else 1.0)
            px, py, pz = hang(x, d, y)
            rows[0].append((px, py - lens, pz))
            rows[1].append((px, py + lens, pz))
        front.append(rows[0])
        back.append(rows[1])
    for j in range(nv):
        for i in range(nu):
            c = coat(i, j) if callable(coat) else coat
            a, b = front[j], front[j + 1]
            # Split along the shorter fold so that no crease is bridged.
            m.face((b[i], b[i + 1], a[i + 1], a[i]), c)
            a, b = back[j], back[j + 1]
            m.face((a[i], a[i + 1], b[i + 1], b[i]), c)
    for row, flip in ((0, False), (nv, True)):
        for i in range(nu):
            q = (front[row][i], front[row][i + 1], back[row][i + 1], back[row][i])
            c = coat(i, min(row, nv - 1)) if callable(coat) else coat
            m.face(q[::-1] if flip else q, c)


def grid(n):
    return [i / n for i in range(n + 1)]


def mix(rows, v):
    """Piecewise linear profile given as (v, value)."""
    for (a, p), (b, q) in zip(rows, rows[1:]):
        if v <= b:
            return p + (q - p) * (v - a) / (b - a)
    return rows[-1][1]


class Rack:
    """One strand and everything pegged on it."""

    def __init__(self, m, line, seed, lean):
        self.m, self.line, self.r, self.lean = m, line, Random(seed), lean

    def hang(self, centre, drape):
        lx, line = centre, self.line

        def put(x, d, y=0.0):
            on = min(max(x, drape.pegs[0]), drape.pegs[-1])
            _, py, pz = line.at(lx + on)
            return lx + x + drape.skew * d, py + drape.out(x, d) + y, pz - 0.012 - drape.sink(x) - d

        return put

    def drape(self, pegs, **kw):
        return Drape(self.r, pegs, lean=self.lean * self.r.uniform(0.6, 1.35), **kw)

    def peg(self, centre, pegs):
        m = self.m
        for p in pegs:
            x, y, z = self.line.at(centre + p)
            q = m.moved(x, y, z - 0.012, self.r.uniform(-9.0, 9.0))
            t = self.r.uniform(-0.006, 0.006)
            q.beam((t, 0.0, -0.043), (-t, 0.0, 0.03), 0.013, m.brass, 0.034)

    def shirt(self, x, main, trim, long=True, size=1.0, height=0.68):
        pegs = (-0.185 * size, 0.185 * size)
        dr = self.drape(pegs, wave=0.27, depth=0.05, droop=0.0)
        put, m = self.hang(x, dr), self.m
        us = [0.0, 0.13, 0.25, 0.37, 0.5, 0.63, 0.75, 0.87, 1.0]
        vs = [0.0, 0.11, 0.32, 0.55, 0.78, 1.0]
        height *= size
        waist = [(0.0, 0.2), (0.11, 0.208), (0.32, 0.25), (0.6, 0.236), (1.0, 0.272)]

        def body(u, v):
            s = 2.0 * u - 1.0
            scoop = {0.37: 0.026, 0.5: 0.1, 0.63: 0.026}.get(u, 0.12 * max(0.0, abs(s) - 0.62))
            lower = 0.045 * (1.0 - s * s) * v
            return s * size * mix(waist, v), height * v + scoop * (1.0 - v) + lower, 0.0

        def coat(i, j):
            return trim if j == 0 and i in (3, 4) else main

        panel(m, put, us, vs, body, coat, 0.034)
        for side in (-1.0, 1.0):
            length = (0.53 if long else 0.25) * size
            a = radians(self.r.uniform(14.0, 31.0) if long else self.r.uniform(32.0, 46.0))
            bend, swing = self.r.uniform(-0.42, -0.02), self.r.uniform(-0.09, 0.09)

            def sleeve(u, v):
                w = mix([(0.0, 0.088), (0.2, 0.08), (0.85, 0.056 if long else 0.08), (1.0, 0.05 if long else 0.08)], v) * size
                s = (2.0 * u - 1.0) * w
                t = a + bend * v
                cx = 0.18 * size + length * v * sin(t)
                cy = 0.1 * size * (1.0 - 0.4 * v) + length * v * cos(t)
                return side * (cx + s * cos(t)), cy - s * sin(t) * 0.8, swing * v

            rows = grid(5 if long else 2)
            last = len(rows) - 2
            panel(m, put, grid(2) if side > 0 else grid(2)[::-1], rows, sleeve,
                  lambda i, j: trim if j == last else main, 0.036)
        self.peg(x, pegs)
        return put

    def trousers(self, x, main, trim, size=1.0, top=0.0):
        """Waistband, seat and two free legs. top adds a bib for a flight suit."""
        pegs = (-0.17 * size, 0.17 * size)
        dr = self.drape(pegs, wave=0.25, depth=0.036, droop=0.035)
        put, m = self.hang(x, dr), self.m
        seat = 0.3 * size
        us = grid(4)

        def hip(u, v):
            s = 2.0 * u - 1.0
            return s * size * (0.195 + 0.045 * v), top + seat * v, 0.0

        panel(m, put, us, [0.0, 0.16, 0.6, 1.0], hip, lambda i, j: trim if j == 0 else main, 0.04)
        long = (0.66 if top == 0.0 else 0.5) * size
        for side in (-1.0, 1.0):
            splay, swing = self.r.uniform(-0.01, 0.09), self.r.uniform(-0.1, 0.1)

            def leg(u, v):
                w = mix([(0.0, 0.12), (0.45, 0.098), (1.0, 0.094)], v) * size
                cx = 0.122 * size + splay * v
                return side * (cx + 0.02 * sin(5.0 * v)) + (2.0 * u - 1.0) * w, top + seat - 0.006 + long * v, swing * v * v + 0.02 * sin(6.0 * v)

            panel(m, put, us, grid(5), leg, lambda i, j: trim if j == 4 else main, 0.042)
        self.peg(x, pegs)

    def suit(self, x, main, trim, size=1.0):
        """A one-piece dock suit pegged at the shoulders, belt and cuffs in trim."""
        put = self.shirt(x, main, trim, True, size, 0.55)
        m = self.m
        top = 0.545 * size
        for side in (-1.0, 1.0):
            swing = self.r.uniform(-0.04, 0.05)

            def leg(u, v):
                w = mix([(0.0, 0.145), (0.4, 0.112), (1.0, 0.09)], v) * size
                return side * 0.133 * size + (2.0 * u - 1.0) * w, top + 0.62 * size * v, swing * v

            panel(m, put, grid(4), grid(4), leg, lambda i, j: trim if j in (0, 3) else main, 0.044)

    def robe(self, x, main, trim, size=1.0):
        pegs = (-0.16 * size, 0.16 * size)
        dr = self.drape(pegs, wave=0.2, depth=0.075, droop=0.0)
        put, m = self.hang(x, dr), self.m
        flare = [(0.0, 0.18), (0.12, 0.2), (0.35, 0.205), (1.0, 0.37)]

        def body(u, v):
            s = 2.0 * u - 1.0
            scoop = 0.08 * max(0.0, 1.0 - (s / 0.45) ** 2)
            return s * size * mix(flare, v), (0.97 + 0.03 * s * s) * size * v + scoop * (1.0 - v), 0.0

        panel(m, put, grid(8), [0.0, 0.12, 0.34, 0.6, 0.86, 1.0], body, lambda i, j: trim if j in (1, 4) else main, 0.03)
        for side in (-1.0, 1.0):

            def sleeve(u, v):
                w = (0.09 + 0.05 * v) * size
                t = radians(30.0)
                s = (2.0 * u - 1.0) * w
                return side * (0.17 * size + 0.3 * v * sin(t) + s * cos(t)), 0.11 * size + 0.3 * v * cos(t) - 0.7 * s * sin(t), 0.0

            panel(m, put, grid(2) if side > 0 else grid(2)[::-1], grid(2), sleeve,
                  lambda i, j: trim if j else main, 0.034)
        self.peg(x, pegs)

    def sheet(self, x, width, front, rear, main, trim, stripes=()):
        """Folded over the strand. Both free edges show, with an uneven hem."""
        half = 0.5 * width
        pegs = [-half + 0.05, *(half * t for t in ((0.0,) if width < 1.35 else (-0.34, 0.34))), half - 0.05]
        put_y = 0.018
        n = self.columns(width)
        # Both flaps share their folds, so the two layers never cross.
        dr = self.drape(pegs, wave=0.43, depth=0.085, droop=0.04)
        dr.skew = 0.0
        put = self.hang(x, dr)
        for side, length in ((-1.0, front), (1.0, rear)):
            slope = self.r.uniform(-0.05, 0.05)
            rows = [0.0, 0.14, 0.42, 0.8, 0.9, 1.0]

            def flap(u, v):
                s = 2.0 * u - 1.0
                draw = 1.0 - 0.055 * v
                return s * half * draw, length * v + slope * s * v, side * (put_y + 0.022 * v)

            panel(self.m, put, grid(n), rows, flap,
                  lambda i, j: trim if (i in stripes if stripes else j == 3) else main, 0.004)
        self.peg(x, pegs)

    @staticmethod
    def columns(width):
        return max(6, round(width / 0.112))

    def towel(self, x, width, length, main, trim):
        half = 0.5 * width
        pegs = (-half + 0.03, half - 0.03)
        dr = self.drape(pegs, wave=0.24, depth=0.055, droop=0.07)
        put = self.hang(x, dr)

        def flap(u, v):
            s = 2.0 * u - 1.0
            return s * half * (1.0 - 0.07 * v), length * v, 0.0

        panel(self.m, put, grid(5), [0.0, 0.15, 0.45, 0.74, 0.81, 0.92, 1.0], flap,
              lambda i, j: trim if j in (3, 5) else main, 0.005)
        self.peg(x, pegs)

    def socks(self, x, main, trim):
        pegs = (-0.1, 0.1)
        turn = self.r.choice((-1.0, 1.0))
        for p in pegs:
            dr = self.drape((p - 0.02, p + 0.02), depth=0.012, droop=0.0)
            put = self.hang(x, dr)

            def foot(u, v):
                w = 0.045
                t = max(0.0, v - 0.6) / 0.4
                a = 1.25 * t
                cx, cy = turn * 0.13 * t * sin(a * 0.9), 0.34 * v - 0.05 * t
                s = 2.0 * u - 1.0
                return p + cx + s * w * cos(a), cy + turn * s * w * sin(a), 0.0

            panel(self.m, put, grid(2), [0.0, 0.18, 0.6, 0.8, 1.0], foot,
                  lambda i, j: trim if j == 0 else main, 0.02)
        self.peg(x, pegs)


def yoke(m, half, spread, slot, trim):
    """Hub, two bridle wires and a spreader with a running wheel at each end."""
    ends = []
    for s in (-1.0, 1.0):
        hub = s * (half - HUB)
        bar = s * (half - HUB - 0.19)
        q = along(m, hub, -s)
        q.lathe(((-0.045, 0.012), (-0.035, 0.026), (0.012, 0.026), (0.035, 0.014)), trim, 8)
        for y in (-spread, spread):
            m.beam((hub, 0.0, 0.0), (bar, y, 0.0), 0.011, slot, n=4)
            m.drum(bar, y, 0.0, 0.043, 0.043, 0.016, trim, 8)
            m.drum(bar, y, 0.0, 0.02, 0.02, 0.05, slot, 6)
        m.beam((bar, -spread, 0.0), (bar, spread, 0.0), 0.026, slot, 0.02)
        ends.append(bar)
    return ends


# Order from one wall to the other for each strand. Widths include the gap.
# Colours index the five textiles of that length. Never two alike in a row.
LINES = {
    4: (("linen", "carpet", "wine", "hide", "indigo"),
        [("shirt", 0, 2), ("trousers", 1, 3), ("shirt", 3, 0)],
        [("towel", 0, 2), ("sheet", 1, 0, 0.96)]),
    6: (("linen", "hide", "fabric", "carpet", "wine"),
        [("sheet", 0, 3, 1.35), ("shirt", 4, 0), ("trousers", 3, 1), ("socks", 1, 4)],
        [("trousers", 1, 0), ("short", 2, 0), ("robe", 0, 3), ("gap", 0.4)]),
    8: (("linen", "indigo", "hide", "carpet", "wine"),
        [("shirt", 3, 0), ("suit", 2, 1), ("socks", 0, 4), ("sheet", 0, 4, 1.62), ("trousers", 1, 3), ("short", 4, 0)],
        [("gap", 0.6), ("sheet", 3, 0, 1.2), ("gap", 0.9), ("robe", 4, 1), ("towel", 0, 1)]),
    10: (("linen", "carpet", "hide", "fabric", "wine"),
         [("sheet", 1, 0, 1.5), ("shirt", 0, 3), ("trousers", 2, 1), ("robe", 4, 1), ("towel", 0, 2), ("suit", 3, 2)],
         [("gap", 0.9), ("short", 4, 0), ("towel", 1, 0), ("gap", 0.7), ("sheet", 0, 4, 1.3), ("gap", 1.1), ("shirt", 1, 2), ("socks", 2, 0)]),
    12: (("linen", "indigo", "hide", "wine", "carpet"),
         [("shirt", 0, 3), ("trousers", 4, 1), ("sheet", 0, 1, 1.7), ("short", 3, 0), ("suit", 1, 2), ("towel", 2, 0), ("shirt", 4, 0), ("robe", 4, 0)],
         [("towel", 4, 0), ("gap", 0.5), ("sheet", 2, 0, 1.2), ("gap", 1.3), ("towel", 0, 3), ("gap", 0.5), ("trousers", 1, 4), ("gap", 1.4), ("towel", 0, 4)]),
}
WIDTH = {"shirt": 0.98, "short": 0.84, "trousers": 0.56, "suit": 0.98, "robe": 0.92, "towel": 0.58, "socks": 0.36}


def hem(m, length):
    half = 0.5 * length
    names, *racks = LINES[length]
    dye = [getattr(m, k) for k in names]
    lead(m, half, HUB, m.tire)
    left, right = yoke(m, half, SPREAD, m.tire, m.brass)
    reach = right - left
    for i, (row, y) in enumerate(zip(racks, (-SPREAD, SPREAD))):
        sag = (0.036 + 0.008 * i) * reach + 0.03
        line = Slack((left, y, 0.0), (right, y, 0.0), sag, 0.04 * (1 - 2 * i))
        line.draw(m, 0.013, m.tire, 0.7, 4)
        rack = Rack(m, line, f"wash {length} {i}", 0.1)
        used = sum(q[-1] if q[0] in ("sheet", "gap") else WIDTH[q[0]] for q in row)
        space = (reach - 0.16 - used) / (len(row) + 1)
        x = left + 0.08 + space
        for item in row:
            kind = item[0]
            w = item[-1] if kind in ("sheet", "gap") else WIDTH[kind]
            c = x + 0.5 * w + rack.r.uniform(-0.25, 0.25) * max(0.0, space)
            limit = SPACE["hem"][1] - 0.06 + line.at(c)[2]
            x += w + space
            if kind == "gap":
                continue
            a, b = dye[item[1]], dye[item[2]]
            if kind == "sheet":
                h = min(limit - 0.06, rack.r.uniform(0.92, 1.12))
                n = rack.columns(w - 0.1)
                rack.sheet(c, w - 0.1, h, h * rack.r.uniform(0.62, 0.86), a, b,
                           stripes=(1, 3, n - 4, n - 2) if length in (8, 12) else ())
            elif kind == "shirt":
                rack.shirt(c, a, b, True, rack.r.uniform(0.94, 1.08))
            elif kind == "short":
                rack.shirt(c, a, b, False, rack.r.uniform(0.86, 1.0))
            elif kind == "trousers":
                rack.trousers(c, a, b, rack.r.uniform(0.95, 1.06))
            elif kind == "suit":
                rack.suit(c, a, b, min(1.0, limit / 1.22))
            elif kind == "robe":
                rack.robe(c, a, b, min(1.0, limit / 1.12))
            elif kind == "towel":
                rack.towel(c, 0.47, rack.r.uniform(0.7, 0.88), a, b)
            else:
                rack.socks(c, a, b)
    # A power lead somebody has looped over the wheels, and its loose coil.
    r = Random(f"lead {length}")
    span = Slack((left, 0.02, 0.03), (right, -0.04, 0.03), 0.066 * reach + 0.05, 0.12)
    span.draw(m, 0.021, m.tire, 0.9, 4)
    x = left + reach * r.uniform(0.3, 0.6)
    _, y, z = span.at(x)
    loop = [(x + 0.02 * sin(1.3 * t), y + 0.085 * sin(t), z - 0.1 + 0.1 * cos(t)) for t in (i * pi / 4.0 for i in range(17))]
    m.cable(loop, 0.014, m.tire, 4)
    # Cloth gives way. Only the strands themselves are solid.
    m.solid(0.0, 0.0, -0.08, 2.0 * right, 2.0 * SPREAD, 0.05)
