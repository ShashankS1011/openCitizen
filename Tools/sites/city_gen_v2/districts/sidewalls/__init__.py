"""Windows and structure for the bare sides of the stock buildings: added to the building itself, so every copy in the city has them.

A side is surveyed from its own mesh: how far out the outermost surface lies, every quarter metre. Openings go only where that surface is
one flat wall over their whole frame, in even bays and at the levels of the floors. Doors, lamps, pipes and old windows are left alone.
Nothing stands out more than REACH below head height, so that lanes and paths keep their width.
"""
from __future__ import annotations

import math

import numpy as np

from ..offices import BRONZE, CHALK, CONCRETE, GLASS, IRON, LEAF, LIGHT, LIMESTONE, LIT, PAINTED, PANEL, PLASTER, RECESS, SAND, SLATE, TEAK, TEAL, TITAN, TRIM, bush

CELL = .25
REACH = .28
SPLIT = 4.


class Side:
    """One side of a building: u runs along the wall to the right as one stands before it, h is the height, out is towards the viewer."""

    def __init__(self, tris, angle):
        a = math.radians(angle-90); self.n = np.array([math.cos(a), math.sin(a)]); self.t = np.array([-self.n[1], self.n[0]])
        q = np.stack([tris[..., :2]@self.t, tris[..., 2], tris[..., :2]@self.n], -1); lo, hi = q.reshape(-1, 3).min(0), q.reshape(-1, 3).max(0)
        self.u0, self.u1, self.top = lo[0], hi[0], hi[1]
        U = np.arange(self.u0+CELL/2, self.u1, CELL); H = np.arange(CELL/2, self.top, CELL); self.U, self.H = U, H
        D = np.full((len(H), len(U)), -1e3)
        for p in q[q[:, :, 1].max(1) > 0]:
            a, b, c = p; e = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
            if abs(e) < 1e-7: continue
            i = np.flatnonzero((U >= p[:, 0].min()) & (U <= p[:, 0].max())); j = np.flatnonzero((H >= p[:, 1].min()) & (H <= p[:, 1].max()))
            if not len(i) or not len(j): continue
            x, y = U[i][None], H[j][:, None]
            s = ((x-a[0])*(c[1]-a[1])-(c[0]-a[0])*(y-a[1]))/e; r = ((b[0]-a[0])*(y-a[1])-(x-a[0])*(b[1]-a[1]))/e
            ok = (s >= -1e-6) & (r >= -1e-6) & (s+r <= 1+1e-6); w = a[2]+s*(b[2]-a[2])+r*(c[2]-a[2]); v = D[np.ix_(j, i)]
            D[np.ix_(j, i)] = np.where(ok & (w > v), w, v)
        self.D = D; self.used = np.zeros(D.shape, bool); self.openings = []     # u0, u1, h0, h1, depth of the wall

    def place(self, u, w): return self.t*u+self.n*w

    def along(self, x, y): return x*self.t[0]+y*self.t[1]

    def plane(self, u0, u1, h0, h1, flat=.035):
        """The depth of the wall under a rectangle, or None when it is not one free flat wall."""
        i = (self.U > u0) & (self.U < u1); j = (self.H > h0) & (self.H < h1)
        if u0 < self.u0+.15 or u1 > self.u1-.15 or h1 > self.top or not i.any() or not j.any(): return None
        d = self.D[np.ix_(j, i)]
        if d.min() < -1e2 or np.ptp(d) > flat or self.used[np.ix_(j, i)].any(): return None
        return float(d.max())

    def take(self, u0, u1, h0, h1):
        self.used[np.ix_((self.H > h0) & (self.H < h1), (self.U > u0) & (self.U < u1))] = True

    def bare(self, below=9.):
        """Square metres of flat unbroken wall: cells whose neighbours over a metre all lie at the same depth."""
        from scipy import ndimage as nd
        d = self.D[self.H < below]; f = (nd.maximum_filter(d, 5)-nd.minimum_filter(d, 5) < .02) & (d > -1e2)
        return float((nd.binary_opening(f, np.ones((3, 3)))).sum()*CELL*CELL)


class Pen:
    """Draws on a side: x along the wall, y out of it, z up."""

    def __init__(self, m, side): self.m, self.s = m, side

    def p(self, u, w, h): q = self.s.place(u, w) if hasattr(self.s, "place") else self.s.t*u+self.s.n*w; return (float(q[0]), float(q[1]), float(h))

    def box(self, u0, u1, w0, w1, h0, h1, mat, solid=False):
        """Five faces: the one on the wall is never seen."""
        P = self.p; f = lambda *a: self.m.face([P(*q) for q in a], mat, solid)
        f((u0, w1, h0), (u1, w1, h0), (u1, w1, h1), (u0, w1, h1)); f((u0, w0, h1), (u0, w1, h1), (u1, w1, h1), (u1, w0, h1)); f((u0, w0, h0), (u1, w0, h0), (u1, w1, h0), (u0, w1, h0))
        f((u0, w0, h0), (u0, w1, h0), (u0, w1, h1), (u0, w0, h1)); f((u1, w0, h0), (u1, w0, h1), (u1, w1, h1), (u1, w1, h0))

    def pane(self, u0, u1, w, h0, h1, mat): self.m.face([self.p(u0, w, h0), self.p(u1, w, h0), self.p(u1, w, h1), self.p(u0, w, h1)], mat)

    def frame(self, u0, u1, w, h0, h1, t, out, mat):
        self.box(u0-t, u1+t, w, w+out, h1, h1+t, mat); self.box(u0-t, u1+t, w, w+out, h0-t, h0, mat)
        self.box(u0-t, u0, w, w+out, h0, h1, mat); self.box(u1, u1+t, w, w+out, h0, h1, mat)

    def pipe(self, u, w, h0, h1, r, mat, n=8):
        a = [(u+r*math.cos(k*math.tau/n), w+r*math.sin(k*math.tau/n)) for k in range(n)]
        self.m.loft([[self.p(x, y, h) for x, y in a[::-1]] for h in (h0, h1)], mat)


def hood(q, a, b, w, h0, h1, t, out, mat):
    """A deep surround with cut corners, one piece: reads as a pressed metal shell, not as a wooden frame."""
    c = .16; o = [(a-t+c, h0-t), (b+t-c, h0-t), (b+t, h0-t+c), (b+t, h1+t-c), (b+t-c, h1+t), (a-t+c, h1+t), (a-t, h1+t-c), (a-t, h0-t+c)]
    d = c*.45; k = [(a+d, h0), (b-d, h0), (b, h0+d), (b, h1-d), (b-d, h1), (a+d, h1), (a, h1-d), (a, h0+d)]
    for u in range(8):
        v = (u+1) % 8; P = q.p; f = lambda *z: q.m.face(list(z), mat)
        f(P(o[u][0], w+out, o[u][1]), P(o[v][0], w+out, o[v][1]), P(k[v][0], w+out*.8, k[v][1]), P(k[u][0], w+out*.8, k[u][1]))
        f(P(o[u][0], w, o[u][1]), P(o[v][0], w, o[v][1]), P(o[v][0], w+out, o[v][1]), P(o[u][0], w+out, o[u][1]))
        f(P(k[u][0], w+out*.8, k[u][1]), P(k[v][0], w+out*.8, k[v][1]), P(k[v][0], w+.02, k[v][1]), P(k[u][0], w+.02, k[u][1]))


def home(q, u, w, h, wide, high, k, coat):
    """A dwelling's window: a deep shell, one post off the middle, an outside blind let down to a different height in each, a light, a trough or a small cooler."""
    a, b = u-wide/2, u+wide/2; lit = k % 7 == 3; hood(q, a, b, w, h, h+high, .15, .24, coat); q.pane(a, b, w+.03, h, h+high, LIT if lit else GLASS)
    x = a+wide*(.36 if k % 2 else .64); q.box(x-.03, x+.03, w+.03, w+.1, h, h+high, IRON)
    down = (0., .3, .55, .18, .8)[k % 5]; n = int(high*down/.11)
    for i in range(n): z = h+high-.05-i*.11; q.m.face([q.p(a+.03, w+.15, z-.07), q.p(b-.03, w+.15, z-.07), q.p(b-.03, w+.08, z), q.p(a+.03, w+.08, z)], CHALK if k % 3 else TEAK)
    if k % 5 == 1 and h > 2.6:
        q.box(a+.02, b-.02, w+.02, w+.27, h-.3, h-.02, coat)
        for i in range(3): bush(q.m, *q.p(a+wide*(i+.6)/3.2, w+.15, h-.06), .2, 31*k+i)
    elif k % 8 == 5 and h > 2.6:                        # a cooler under the sill
        q.box(u-.36, u+.36, w, w+.27, h-.72, h-.2, PANEL)
        for i in range(5): q.box(u-.3, u+.3, w+.27, w+.285, h-.67+i*.09, h-.63+i*.09, IRON)


def juliet(q, u, w, h, wide, high, k, coat):
    """A tall opening behind a shallow railing."""
    a, b = u-wide/2, u+wide/2; hood(q, a, b, w, h, h+high, .15, .22, coat); q.pane(a, b, w+.03, h, h+high, LIT if k % 6 == 2 else GLASS); x = a+wide*.62; q.box(x-.03, x+.03, w+.03, w+.1, h, h+high, IRON)
    q.box(a-.2, b+.2, w, w+.28, h-.2, h-.08, LIMESTONE)
    for z in (h+.12, h+1.02): q.box(a-.14, b+.14, w+.21, w+.25, z, z+.045, IRON)
    n = int(wide/.14)
    for i in range(n+1): x = a-.12+i*(wide+.24)/n; q.box(x-.012, x+.012, w+.215, w+.24, h+.15, h+1.02, IRON)


def strip(q, u, w, h, wide, high, k, coat):
    """A works window: a long band of small panes under a drip rail."""
    a, b = u-wide/2, u+wide/2; q.frame(a, b, w, h, h+high, .1, .17, coat); q.pane(a, b, w+.03, h, h+high, LIT if k % 5 == 2 else GLASS)
    n = max(3, round(wide/.8))
    for i in range(1, n): x = a+i*wide/n; q.box(x-.03, x+.03, w+.03, w+.11, h, h+high, coat)
    for i in range(1, 3): z = h+i*high/3; q.box(a, b, w+.03, w+.08, z-.025, z+.025, coat)
    q.box(a-.25, b+.25, w, w+.26, h+high+.1, h+high+.17, coat)


def louvre(q, u, w, h, wide, high, k, coat):
    a, b = u-wide/2, u+wide/2; q.frame(a, b, w, h, h+high, .1, .2, coat); q.pane(a, b, w+.02, h, h+high, RECESS); n = int(high/.17)
    for i in range(n):
        z = h+(i+.2)*high/n; q.m.face([q.p(a, w+.17, z), q.p(b, w+.17, z), q.p(b, w+.05, z+.13), q.p(a, w+.05, z+.13)], coat)


def slot(q, u, w, h, wide, high, k, coat):
    """A civic window: tall and narrow between two blades of bronze, lit from the foot."""
    a, b = u-wide/2, u+wide/2; q.pane(a, b, w+.03, h, h+high, GLASS)
    for x in (a-.09, b): q.box(x, x+.09, w, w+.27, h-.25, h+high+.35, coat)
    q.box(a, b, w, w+.12, h+high, h+high+.12, coat); q.box(a, b, w, w+.2, h-.25, h, LIMESTONE); q.pane(a+.04, b-.04, w+.045, h, h+.09, LIT)
    for i in range(1, int(high/1.5)): z = h+i*1.5; q.box(a, b, w+.03, w+.1, z, z+.05, coat)


def plinth(q, inside, high=.85, mat=CONCRETE):
    """A darker foot along the wall, wherever the wall is free: rain, boots and carts. Broken at doors."""
    s = q.s; i = 0
    while i < len(s.U):
        if not inside(s.U[i]): i += 1; continue
        w = s.plane(s.U[i]-CELL/2, s.U[i]+CELL/2, .1, high); j = i
        while w is not None and j+1 < len(s.U) and inside(s.U[j+1]):
            v = s.plane(s.U[j+1]-CELL/2, s.U[j+1]+CELL/2, .1, high)
            if v is None or abs(v-w) > .02: break
            j += 1
        if w is not None and (j-i)*CELL > 1.2:
            a, b = s.U[i]-CELL/2, s.U[j]+CELL/2; q.box(a, b, w, w+.07, 0., high-.06, mat); q.box(a, b, w, w+.11, high-.06, high, TRIM); s.openings.append((a, b, .05, high, w))
        i = j+1


def dress(m, side, style, seed=0, half=None, third=None):
    """Lay out one side. style: rows (sill height, kinds, pitch, size), coat, pipes, ribs. half: "low" for what lies below SPLIT, "high" for the rest;
    third: 0, 1 or 2 draws only that part of the length, of the same design; 0., .5, 1. to 2.5 only that half of a third."""
    q = Pen(m, side); L = side.u1-side.u0; made = 0; kinds = dict(home=home, juliet=juliet, strip=strip, louvre=louvre, slot=slot)
    low_, high_ = half in (None, "low"), half in (None, "high")
    of = 6 if isinstance(third, float) else 3; third = None if third is None else round(third*of/3)     # 0., .5, 1. ...: the six halves of the thirds
    inside = lambda u: third is None or side.u0+L*third/of <= u < side.u0+L*(third+1)/of+(.01 if third == of-1 else 0)
    if low_ and style.get("plinth", True): plinth(q, inside)
    for f, row in enumerate(style["rows"]):
        pitch, wide, high, z = row["pitch"], row["wide"], row["high"], row["z"]
        if not (low_ if z < SPLIT else high_): continue
        n = max(1, int((L-1.6)/pitch)); first = (side.u0+side.u1)/2-(n-1)*pitch/2
        for i in range(n):
            k = seed+f*17+i*5; name = row["kinds"][(i+f) % len(row["kinds"])]
            if name is None: continue
            pad = .34 if name != "strip" else .28; tall = high; low = z
            if name == "juliet": low, tall = z-.75, high+.75
            for shift in (0., .5, -.5, 1., -1., 1.5, -1.5):
                u = first+i*pitch+shift; w = side.plane(u-wide/2-pad, u+wide/2+pad, low-.3, low+tall+.3)
                if w is not None: break
            else: continue
            if not inside(u): side.take(u-wide/2-pad-.2, u+wide/2+pad+.2, low-.35, low+tall+.35); continue
            kinds[name](q, u, w, low, wide, tall, k, row.get("coat", style["coat"])); side.take(u-wide/2-pad-.2, u+wide/2+pad+.2, low-.35, low+tall+.35); made += 1
            side.openings.append((u-wide/2-.2, u+wide/2+.2, low-.3, low+tall+.25, w))
    if high_ and style.get("ribs"):                     # a warehouse wall: upright ribs between the openings
        gap, mat = style["ribs"]
        for x in np.arange(side.u0+gap/2, side.u1, gap):
            if not inside(x): continue
            run = [h for h in np.arange(SPLIT, side.top-.5, .5) if side.plane(x-.17, x+.17, h, h+.5) is not None]
            while run:
                a = run.pop(0); b = a; w = side.plane(x-.17, x+.17, a, a+.5)
                while run and run[0]-b < .51 and abs(side.plane(x-.17, x+.17, run[0], run[0]+.5)-w) < .02: b = run.pop(0)
                if b-a > 1.6: q.box(x-.13, x+.13, w, w+.2, a, b+.5, mat); made += 1; side.openings.append((x-.13, x+.13, a, b+.5, w))
    for u in style.get("pipes", ()) if low_ else ():    # rain pipes, from the highest free wall to the ground
        x = side.u0+u*L
        if not inside(x): continue
        hs = [h for h in np.arange(1., side.top, .5) if side.plane(x-.2, x+.2, h, h+.5) is not None]
        if hs:
            w = side.plane(x-.2, x+.2, hs[0], hs[0]+.5); run = []
            for h in hs:
                if run and h-run[-1] > .51: break
                if abs(side.plane(x-.2, x+.2, h, h+.5)-w) < .02: run.append(h)
            if len(run) > 4:
                q.pipe(x, w+.13, .12, run[-1]+.4, .07, BRONZE)
                for h in np.arange(1., run[-1], 2.1): q.box(x-.12, x+.12, w, w+.16, h, h+.07, IRON)
                q.box(x-.2, x+.2, w, w+.26, run[-1]+.35, run[-1]+.7, BRONZE); made += 1; side.openings.append((x-.2, x+.2, .1, run[-1]+.7, w))
    return made
