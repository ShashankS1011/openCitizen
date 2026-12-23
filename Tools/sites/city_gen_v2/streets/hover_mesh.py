"""Cuts glass, doors, lamps and lift plates into the smooth hulls of hover_shapes.py.

A surface is a sheet of triangles in its chart. A cut splits them exactly where the distance to an outline passes zero, so every
edge is clean however coarse the sheet is. What lies inside gets another paint and is set in, with a dark gap round it whose sides
are real faces. Normals come from the smooth surface itself, never from the triangles. NumPy only.
"""
from __future__ import annotations

import numpy as np

if __package__:
    from . import hover_shapes as shapes
else:
    import hover_shapes as shapes


def rounded(outline, r=.10, n=7):
    p, out = np.array(outline, float), []
    for a, b, c in zip(np.roll(p, 1, 0), p, np.roll(p, -1, 0)):
        u, v = a-b, c-b
        k = [min(r, np.linalg.norm(q)*.46) for q in (u, v)]
        s, e = b+u/np.linalg.norm(u)*k[0], b+v/np.linalg.norm(v)*k[1]
        t = np.linspace(0., 1., n)[:, None]
        out += list((1-t)**2*s+2*t*(1-t)*b+t*t*e)
    return np.array(out)


def distance(outline, q):
    """Signed distance of points q (n, 2) to a closed outline: negative inside."""
    a, b = outline, np.roll(outline, -1, 0)
    best, odd = np.full(len(q), 1.e9), np.zeros(len(q), bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        dx, dy = x1-x0, y1-y0
        long = dx*dx+dy*dy
        if long < 1.e-14:
            continue
        t = np.clip(((q[:, 0]-x0)*dx+(q[:, 1]-y0)*dy)/long, 0., 1.)
        best = np.minimum(best, np.hypot(q[:, 0]-x0-t*dx, q[:, 1]-y0-t*dy))
        if y0 != y1:
            odd ^= ((y0 > q[:, 1]) != (y1 > q[:, 1])) & (q[:, 0] < dx*(q[:, 1]-y0)/dy+x0)
    return np.where(odd, -best, best)


class Mesh:
    """Triangles with their own normals, by paint."""

    def __init__(self):
        self.p, self.n, self.paint = [], [], []

    def add(self, p, n, paint):
        p, n = np.asarray(p, float), np.asarray(n, float)
        face = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
        ok = np.linalg.norm(face, axis=1) > 1.e-9
        p, n, face = p[ok], n[ok], face[ok]
        back = np.sum(face*n.sum(1), 1) < 0.
        p[back], n[back] = p[back][:, ::-1], n[back][:, ::-1]
        self.p.append(p)
        self.n.append(n)
        self.paint.append(np.broadcast_to(np.asarray(paint, dtype="<U12"), ok.shape)[ok])

    def quads(self, a, b, c, d, n, paint):
        for f in ((a, b, c), (a, c, d)):
            p = np.stack(f, 1)
            self.add(p, np.repeat(np.asarray(n)[:, None], 3, 1), paint)

    def grid(self, p, paint, out):
        """A sheet of points (i, j, 3), smooth, facing roughly away from the point or line out(points)."""
        du, dv = np.gradient(p, axis=0), np.gradient(p, axis=1)
        n = np.cross(du, dv)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1.e-12)
        if np.sum(n*(p-out)) < 0.:
            n = -n
        s = slice
        for f in (((s(None, -1), s(None, -1)), (s(1, None), s(None, -1)), (s(1, None), s(1, None))),
                  ((s(None, -1), s(None, -1)), (s(1, None), s(1, None)), (s(None, -1), s(1, None)))):
            self.add(np.stack([p[k].reshape(-1, 3) for k in f], 1), np.stack([n[k].reshape(-1, 3) for k in f], 1), paint)

    def box(self, lo, hi, paint, r=.02, n=5):
        lo, hi = np.array(lo, float), np.array(hi, float)
        c, h = (lo+hi)/2, (hi-lo)/2
        r = min(r, h.min()*.98)
        t = np.linspace(-np.pi/2, np.pi/2, 2*n)
        f = np.concatenate([np.linspace(k*np.pi/2, (k+1)*np.pi/2, n) for k in range(4)]+[[2*np.pi]])
        s = np.concatenate([[[1, 1], [-1, 1], [-1, -1], [1, -1]][k]*np.ones((n, 2)) for k in range(4)]+[np.ones((1, 2))])
        T, F = np.meshgrid(t, f, indexing="ij")
        nrm = np.stack((np.cos(T)*np.cos(F), np.cos(T)*np.sin(F), np.sin(T)), -1)
        side = np.stack(np.broadcast_arrays(s[None, :, 0], s[None, :, 1], np.where(np.arange(2*n) < n, -1., 1.)[:, None]), -1)
        p = c+side*(h-r)+nrm*r
        s = slice
        for g in (((s(None, -1), s(None, -1)), (s(1, None), s(None, -1)), (s(1, None), s(1, None))),
                  ((s(None, -1), s(None, -1)), (s(1, None), s(1, None)), (s(None, -1), s(1, None)))):
            self.add(np.stack([p[k].reshape(-1, 3) for k in g], 1), np.stack([nrm[k].reshape(-1, 3) for k in g], 1), paint)
        for z, i in ((-1., 0), (1., -1)):
            q = p[i]
            self.add(np.stack((np.repeat(q.mean(0)[None], len(q)-1, 0), q[:-1], q[1:]), 1), np.tile((0., 0., z), (len(q)-1, 3, 1)), paint)

    def mirrored(self):
        m = Mesh()
        m.p, m.n = [(p*(1, -1, 1))[:, ::-1] for p in self.p], [(n*(1, -1, 1))[:, ::-1] for n in self.n]
        m.paint = list(self.paint)
        return m

    def join(self, *others):
        for o in others:
            self.p, self.n, self.paint = self.p+o.p, self.n+o.n, self.paint+o.paint
        return self

    def all(self):
        return np.concatenate(self.p), np.concatenate(self.n), np.concatenate(self.paint)


class Sheet:
    def __init__(self, at, a, b, paint, towards=None):
        """paint: a name, or a function of the chart points of the triangles' middles."""
        self.at = at
        A, B = np.meshgrid(a, b, indexing="ij")
        q, s = np.stack((A, B), -1), slice
        t = [np.stack([q[k].reshape(-1, 2) for k in f], 1) for f in (
            ((s(None, -1), s(None, -1)), (s(1, None), s(None, -1)), (s(1, None), s(1, None))),
            ((s(None, -1), s(None, -1)), (s(1, None), s(1, None)), (s(None, -1), s(1, None))))]
        self.q = np.concatenate(t)
        self.paint = np.asarray(paint(self.q.mean(1)) if callable(paint) else np.full(len(self.q), paint), dtype="<U12")
        self.deep = np.zeros(len(self.q))
        self.walls = Mesh()
        self.side = 1.
        mid = self.normal(self.q[len(self.q)//2:len(self.q)//2+1].mean(1))
        p = self.at(*self.q[len(self.q)//2].mean(0))
        if np.dot(mid[0], towards(p)) < 0.:
            self.side = -1.

    def normal(self, q):
        e = 2.e-4
        da = self.at(q[:, 0]+e, q[:, 1])-self.at(q[:, 0]-e, q[:, 1])
        db = self.at(q[:, 0], q[:, 1]+e)-self.at(q[:, 0], q[:, 1]-e)
        n = np.cross(da, db)*self.side
        return n/np.maximum(np.linalg.norm(n, axis=1), 1.e-15)[:, None]

    def corners(self, q):
        """Normals at the corners, looked up a little inside each triangle: a crisp edge stays crisp."""
        return self.normal((q+.03*(q.mean(1, keepdims=True)-q)).reshape(-1, 2)).reshape(-1, 3, 3)

    def field(self, outline, plane):
        """Distance along the surface to an outline drawn in two of the three axes."""
        def f(q):
            q = q.reshape(-1, 2)
            d = distance(outline, self.at(q[:, 0], q[:, 1])[:, plane])
            near = np.abs(d) < .12
            if near.any():
                k, e, g = q[near], 1.e-3, 0.
                p = self.at(k[:, 0], k[:, 1])
                da = (self.at(k[:, 0]+e, k[:, 1])-p)/e
                db = (self.at(k[:, 0], k[:, 1]+e)-p)/e
                n = np.cross(da, db)
                n /= np.maximum(np.linalg.norm(n, axis=1), 1.e-12)[:, None]
                o = 1.e-4
                flat = p[:, plane]
                g = np.stack([(distance(outline, flat+np.eye(2)[i]*o)-distance(outline, flat-np.eye(2)[i]*o))/(2*o) for i in (0, 1)], 1)
                full = np.zeros((len(k), 3))
                full[:, plane] = g
                full -= n*np.sum(full*n, 1)[:, None]
                d[near] /= np.clip(np.linalg.norm(full, axis=1), .2, 1.)
            return d
        return f

    def split(self, value, level=0.):
        """Cuts every triangle at value == level. Returns which are inside (below) and the cut's segments (chart, inside triangle)."""
        v = value(self.q).reshape(-1, 3)-level
        v = np.where(np.abs(v) < 1.e-6, 1.e-6, v)
        low = (v < 0.).sum(1)
        keep = (low == 0) | (low == 3)
        q, paint, deep, inside = [self.q[keep]], [self.paint[keep]], [self.deep[keep]], [low[keep] == 3]
        cuts, self.cut_paint = [], []
        for one in (1, 2):              # one corner inside, or two
            k = np.flatnonzero(low == one)
            if not len(k):
                continue
            tri, val = self.q[k], v[k]
            lone = np.argmax(val < 0. if one == 1 else val > 0., axis=1)
            i = np.arange(len(k))
            a, b, c = (tri[i, (lone+j) % 3] for j in range(3))
            va, vb, vc = (val[i, (lone+j) % 3] for j in range(3))
            ab, ac = a+(b-a)*(va/(va-vb))[:, None], a+(c-a)*(va/(va-vc))[:, None]
            for t, mine in ((np.stack((a, ab, ac), 1), True), (np.stack((ab, b, c), 1), False), (np.stack((ab, c, ac), 1), False)):
                q.append(t)
                paint.append(self.paint[k])
                deep.append(self.deep[k])
                inside.append(np.full(len(k), mine == (one == 1)))
            cuts.append((ab, ac, a if one == 1 else b, self.deep[k]))
            self.cut_paint.append(self.paint[k])
        self.q, self.paint, self.deep = np.concatenate(q), np.concatenate(paint), np.concatenate(deep)
        return np.concatenate(inside), cuts

    def wall(self, cuts, low, high, paint, inward):
        """The side of a gap, from depth low to depth high, facing the inside of the cut (inward) or away from it."""
        for a, b, within, deep in cuts:
            na, nb = self.normal(a), self.normal(b)
            pa, pb = self.at(a[:, 0], a[:, 1]), self.at(b[:, 0], b[:, 1])
            face = np.cross(pb-pa, na)
            face /= np.maximum(np.linalg.norm(face, axis=1), 1.e-15)[:, None]
            to = self.at(within[:, 0], within[:, 1])-(pa+pb)/2
            flip = np.sum(face*to, 1) < 0.
            face[flip] *= -1.
            face = face if inward else -face
            d = [(deep+v)[:, None] for v in (low, high)]
            self.walls.quads(pa-na*d[0], pb-nb*d[0], pb-nb*d[1], pa-na*d[1], face, paint)

    def inlay(self, outline, plane, paint, *, gap=.012, deep=.034, set_in=.014, only=None, gap_paint="gap", edge="gap"):
        """Another paint inside the outline, set in, with a gap round it."""
        f = self.field(outline, plane)
        if only is not None:
            near = f
            f = lambda q: np.where(only(q.reshape(-1, 2)), near(q), 1.)
        inside, cuts = self.split(f)
        old = self.deep.copy()
        self.wall(cuts, 0., deep, edge, True)
        self.deep = np.where(inside, old+deep, old)
        self.paint = np.where(inside, gap_paint, self.paint)
        within, cuts = self.split(f, -gap)
        self.wall([(a, b, w, d-deep) for a, b, w, d in cuts], set_in, deep, edge, False)
        self.deep = np.where(within, self.deep-deep+set_in, self.deep)
        self.paint = np.where(within, paint, self.paint)

    def line(self, outline, plane, *, wide=.009, deep=.014, paint="gap"):
        """A thin seam along the outline, over whatever is there."""
        f = self.field(outline, plane)
        self.split(f)           # first along its middle: a seam is thinner than a triangle and would be passed over
        inside, cuts = self.split(lambda q: np.abs(f(q))-wide/2)
        opaque = [f_ != "glass" for f_ in self.cut_paint]
        self.wall([tuple(v[o] for v in c) for c, o in zip(cuts, opaque)], 0., deep, paint, True)
        clear = self.paint == "glass"
        self.deep = np.where(inside & ~clear, self.deep+deep, self.deep)
        self.paint = np.where(inside, np.where(clear, "frame", paint), self.paint)

    def tint(self, outline, plane, paint):
        """Another paint on the hull inside the outline, flush."""
        inside, _ = self.split(self.field(outline, plane))
        self.paint = np.where(inside & (self.paint == "hull"), paint, self.paint)

    def below(self, height, paint):
        """Everything under that height in another paint, with a clean edge."""
        low, _ = self.split(lambda q: self.at(q.reshape(-1, 2)[:, 0], q.reshape(-1, 2)[:, 1])[:, 2]-height)
        self.paint = np.where(low, paint, self.paint)

    def mesh(self):
        n, p = self.corners(self.q), self.at(self.q[..., 0], self.q[..., 1])
        flat = self.normal(self.q.reshape(-1, 2)).reshape(p.shape)      # one direction per point, so that set-in faces stay closed
        m = Mesh()
        m.add(p-flat*self.deep[:, None, None], n, self.paint)
        return m.join(self.walls)


XZ, YZ, XY = [0, 2], [1, 2], [0, 1]


def hull(h, step=.045, lift=True):
    """One hull with everything that is cut into it. Open inside."""
    lo, hi = h.ends()
    na = int((hi-lo)/step)
    b = np.concatenate((np.linspace(0, .25, 12, endpoint=False), np.linspace(.25, .5, 11, endpoint=False), np.linspace(.5, 1., int(1.4/step)+1)))
    s = Sheet(h.at, np.linspace(0, 1, na+1), b, lambda q: np.where(q[:, 1] < .25, "under", "hull"), lambda p: (0, p[1], p[2]-.9))
    for g in h.glass:
        s.inlay(rounded(g), XZ, "glass")
    for d in h.doors:
        s.line(rounded(d, .07), XZ)
    if lift:
        half = h.lines[:, 4].max()
        for x in (lo+.20*(hi-lo), lo+.80*(hi-lo)):
            w = .115*(hi-lo) if hi-lo > 3. else .10*(hi-lo)
            s.inlay(rounded([(x-w, half*.26), (x+w, half*.26), (x+w, half*.64), (x-w, half*.64)], .10), XY, "glow", gap=.05, deep=.03, set_in=.02,
                    only=lambda q: q[:, 1] < .2, gap_paint="metal")
    for paint, o in h.tints:
        s.tint(rounded(o, .02), XZ, paint)
    m = s.mesh()
    for i, w in enumerate(m.paint):         # the seams in the glass are seen from both sides
        k = w == "frame"
        if k.any():
            m.p.append(m.p[i][k][:, ::-1])
            m.n.append(-m.n[i][k][:, ::-1])
            m.paint.append(w[k])
    m.join(m.mirrored())
    for end, cuts in ((1., h.front), (0., h.back)):
        m.join(face(h, end, cuts))
    return m


def face(h, end, cuts):
    """The flat end of a hull: a narrow rim that turns the corner, then the face with its lamps, panel and doors."""
    b = np.concatenate((np.linspace(0, .25, 14, endpoint=False), np.linspace(.25, .5, 12, endpoint=False), np.linspace(.5, 1., 40)))
    ring = h.at(np.full(len(b), end), b)
    ring = np.concatenate((ring, (ring*(1, -1, 1))[::-1][1:]))
    u = np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))))
    u /= u[-1]
    c, way = ring.mean(0), 1. if end else -1.
    size = np.ptp(ring[:, 2])

    def at(r, v):
        r, v = np.broadcast_arrays(np.asarray(r, float), np.asarray(v, float))
        edge = np.stack([np.interp(np.clip(v, 0, 1).ravel(), u, ring[:, k]) for k in range(3)], 1).reshape(*r.shape, 3)
        k = np.clip(r, -.01, 1.)[..., None]
        p = edge+(c-edge)*k
        p[..., 0] += way*min(.05*size, .035)*(1.-(1.-k[..., 0])**2.4)       # a slight crown: no mirror-flat face
        return p
    s = Sheet(at, np.concatenate((np.linspace(0., .2, 7, endpoint=False), np.linspace(.2, .97, 14), [.998])), np.linspace(0, 1, 121),
              "hull", lambda p: (way, 0, 0))
    s.below(float(h.at(end, .25)[2]), "under")
    r = .03
    for o in cuts.get("panel", ()):
        s.inlay(rounded(o, .06), YZ, "under", gap=.010, deep=.03, set_in=.018)
    for o in cuts.get("leaves", ()):
        s.inlay(rounded(o, .03), YZ, "hull", gap=.008, deep=.02, set_in=-.004)
    for o in cuts.get("glass", ()):
        s.inlay(rounded(o), YZ, "glass")
    for o in cuts.get("lamp", ()):
        s.inlay(rounded(o, r), YZ, "lamp", gap=.006, deep=.025, set_in=.010)
    for o in cuts.get("tail", ()):
        s.inlay(rounded(o, r), YZ, "tail", gap=.006, deep=.025, set_in=.010)
    return s.mesh()


CABINS = {     # floor height, back wall, dashboard, seats (x, y, height of the hips, turned round)
    "car": (.43, -1.02, .95, [(-.02, .40, .50, 0), (-.02, -.40, .50, 0)]),
    "cab": (.44, -1.98, 1.95, [(1.15, .44, .70, 0), (.52, -.40, .70, 1), (.52, .40, .70, 1), (-1.28, .46, .70, 0), (-1.28, 0., .70, 0), (-1.28, -.46, .70, 0)]),
    "van": (.47, 1.62, 2.72, [(2.26, .48, .82, 0), (2.26, -.48, .82, 0)]),
    "sled": (.47, 1.72, 3.22, [(2.66, .54, .86, 0), (2.66, -.54, .86, 0)])}


def tube(m, path, r, paint, n=12):
    p = np.array(path, float)
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    u = np.cross(way, (.13, .21, .97))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(way, u)
    a = np.linspace(0, 2*np.pi, n+1)
    o = p[:, None]+r*(np.cos(a)[None, :, None]*u[:, None]+np.sin(a)[None, :, None]*v[:, None])
    m.grid(o, paint, p[:, None])


def seat(m, x, y, z, turned, floor):
    """Cushion, back and head rest on one foot. x, z: where the hips of a sitting person are."""
    s = -1. if turned else 1.

    def slab(points, half, thick, paint):
        """A bent, padded plate along points (x, z), rounded at its edges."""
        t = np.linspace(0, 1, 13)
        mid = shapes.bspline([np.tile(q, (13, 1)) for q in np.array(points, float)], t)
        way = np.gradient(mid, axis=0)
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        a = np.linspace(0, 2*np.pi, 29)
        ca, sa = np.sign(np.cos(a))*np.abs(np.cos(a))**.45, np.sign(np.sin(a))*np.abs(np.sin(a))**.7
        end = np.sqrt(np.clip(np.minimum(t, 1-t)/.10, 0, 1))*.5+.5
        o = np.zeros((13, 29, 3))
        o[..., 0] = x+s*(mid[:, :1]-way[:, 1:]*sa*thick*end[:, None])
        o[..., 1] = y+ca*half*end[:, None]
        o[..., 2] = z+mid[:, 1:]+way[:, :1]*sa*thick*end[:, None]
        axis = np.stack((x+s*np.repeat(mid[:, :1], 29, 1), np.full((13, 29), y), z+np.repeat(mid[:, 1:], 29, 1)), -1)
        m.grid(o, paint, axis)
        for i, j in ((0, 1), (-1, -2)):
            c, ring, n = axis[i, 0], o[i], axis[i, 0]-axis[j, 0]
            m.add(np.stack((np.repeat(c[None], 28, 0), ring[:-1], ring[1:]), 1), np.tile(n/np.linalg.norm(n), (28, 3, 1)), paint)
    slab([(.44, -.10), (.36, -.09), (.12, -.14), (-.10, -.15), (-.17, -.11)], .235, .055, "seat")
    slab([(-.17, -.12), (-.20, .0), (-.25, .30), (-.31, .52)], .225, .05, "seat")
    slab([(-.31, .575), (-.315, .62), (-.325, .68), (-.33, .72)], .12, .038, "seat")
    m.box((x+s*.12-.10, y-.09, floor), (x+s*.12+.10, y+.09, z-.17), "metal", r=.03)


def cabin(m, h, name):
    """What one sees through the glass: a dark lining, a floor, seats, a low dashboard with one thin line of light, a wheel."""
    floor, back, dash, seats = CABINS[name]
    lo, hi = h.ends()
    a = np.linspace(.004, .996, 90)
    b = np.concatenate((np.linspace(.28, .5, 8, endpoint=False), np.linspace(.5, 1., 40)))
    s = Sheet(h.at, a, b, "lining", lambda p: (0, p[1], p[2]-.9))
    t = Mesh()
    for g in h.glass:       # the lining ends just inside the gap round the glass, and turns up to it
        inside, cuts = s.split(s.field(rounded(g), XZ), -.017)
        s.wall(cuts, .012, .05, "lining", True)
        s.q, s.paint, s.deep = s.q[~inside], s.paint[~inside], s.deep[~inside]
    q = s.q
    n = s.normal(q.reshape(-1, 2)).reshape(-1, 3, 3)
    t.join(s.walls)
    t.add(s.at(q[..., 0], q[..., 1])-n*.05, -n, "lining")
    m.join(t, t.mirrored())
    side = h.at(np.linspace(0, 1, 60), np.full(60, .30))
    x = np.linspace(max(lo+.10, back-.05), hi-.12, 24)
    y = np.interp(x, side[:, 0], side[:, 1])-.03
    m.grid(np.stack((np.stack((x, y, np.full(24, floor)), 1), np.stack((x, -y, np.full(24, floor)), 1)), 1), "lining", np.array((0., 0., -9.)))
    along = np.linspace(0, 1, 400)
    ring = h.at(np.full(60, np.interp(back, h.x(along), along)), np.linspace(.27, 1., 60))      # the back wall, as wide as the hull there
    ring[:, 0] = back
    wall = np.stack((ring, ring*(1, -1, 1)), 1)*(1, .97, 1)
    m.add(np.concatenate((np.stack((wall[:-1, 0], wall[1:, 0], wall[1:, 1]), 1), np.stack((wall[:-1, 0], wall[1:, 1], wall[:-1, 1]), 1))),
          np.tile((1., 0., 0.), (118, 3, 1)), "lining")
    top = float(np.interp(dash, h.lines[:, 0], h.lines[:, 2]))+.10
    crown = h.at(along, np.ones(400))
    front = min(dash+.95, float(crown[crown[:, 2] > top+.05, 0].max()))-.05       # as far as the shelf fits under the hull
    v = np.linspace(-1, 1, 25)
    shelf = [(front, top-.02), (dash+.30, top+.015), (dash+.06, top+.02), (dash-.02, top-.03), (dash+.04, top-.16), (dash+.22, top-.34)]
    inner = h.at(along, np.full(400, .54))
    wide = [float(np.interp(px, inner[:, 0], inner[:, 1]))-.045 for px, _ in shelf]
    m.grid(np.stack([np.stack((px+(.10*(1-v*v)-.05)*(px < dash+.29), v*w, np.full(25, pz)), 1) for (px, pz), w in zip(shelf, wide)], 0), "dash", np.array((dash+.35, 0., top-.25)))
    for x, y, z, turned in seats:
        seat(m, x, y, z, turned, floor)
    x, y, z, _ = seats[0]       # an open wheel on a short stem before the driver
    a = np.linspace(-.25*np.pi, 1.25*np.pi, 25)
    c = np.array((x+.50, y, z+.30))
    up = np.array((-.42, 0., .908))
    tube(m, c+.155*(np.cos(a)[:, None]*(0., 1., 0.)+np.sin(a)[:, None]*up), .014, "metal")
    tube(m, [c+(.0, -.12, .0), c+(.01, -.04, -.01), c+(.01, .04, -.01), c+(.0, .12, .0)], .012, "metal", 8)
    tube(m, [c, c+(.12, 0., -.05), (dash+.10, y, top-.10)], .02, "metal", 8)
    m.box((dash-.055, y-.20, top+.005), (dash-.035, y+.20, top+.085), "display", r=.008)


def plain(name, parked=False):
    """The far version: the same outline and paints without any cut, about a thousand faces."""
    m = Mesh()
    for h in shapes.FLEET[name]:
        a, b = np.linspace(.003, .997, 20), np.array([0., .12, .25, .38, .5, .56, .64, .73, .84, 1.])
        s = Sheet(h.at, a, b, lambda q: np.where(q[:, 1] < .25, "under", "hull"), lambda p: (0, p[1], p[2]-.9))
        for g in h.glass:
            inside, _ = s.split(s.field(np.array(g), XZ))
            s.paint = np.where(inside, "glassfar", s.paint)
        for paint, o in h.tints:
            s.tint(np.array(o), XZ, paint)
        t = s.mesh()
        m.join(t, t.mirrored())
        for end, cuts, way in ((.997, h.front, 1.), (.003, h.back, -1.)):
            ring = h.at(np.full(len(b), end), b)
            ring = np.concatenate((ring, (ring*(1, -1, 1))[::-1][1:-1]))
            c, n = ring.mean(0), (way, 0., 0.)
            m.add(np.stack((np.repeat(c[None], len(ring), 0), ring, np.roll(ring, -1, 0)), 1), np.tile(n, (len(ring), 3, 1)), "hull")
            for k in ("lamp", "tail"):
                for o in cuts.get(k, ()):
                    o = np.array(o)
                    q = np.column_stack((c[0]+way*.02+h.rake[way < 0]*(o[:, 1]-c[2]), o))
                    m.add(q[[[0, 1, 2], [0, 2, 3]]], np.tile(n, (2, 3, 1)), k)
    if name == "sled":
        m.box((-3.55, -1.02, .89), (-1.45, 1.02, 1.98), "load", r=.01, n=2)
        m.box((-1.30, -1.02, .89), (.20, 1.02, 1.60), "load2", r=.01, n=2)
    if parked:
        m.p = [p+(0., 0., shapes.PARKED) for p in m.p]
    return m


def vehicle(name, parked=False, load=True, inside=True):
    m = Mesh()
    if inside:
        cabin(m, shapes.FLEET[name][-1], name)
    for h in shapes.FLEET[name]:
        m.join(hull(h))
    lo = min(h.ends()[0] for h in shapes.FLEET[name])
    hi = max(h.ends()[1] for h in shapes.FLEET[name])
    half = max(h.lines[:, 4].max() for h in shapes.FLEET[name])
    for y in (-half*.70, half*.70):         # runners: tucked in under way, on the ground when it is parked
        low = .25 if parked else .345
        m.box((lo+.24*(hi-lo), y-.045, low), (hi-.24*(hi-lo), y+.045, .40), "metal", r=.03)
    if name == "van":
        m.box((-3.45, -.72, .47), (-3.20, .72, .515), "metal", r=.02)       # the step
        for y in (-.035, .035):
            m.box((-3.335, y-.012, 1.20), (-3.29, y+.012, 1.62), "metal", r=.01)        # two pull handles
    if name == "sled":
        for y in (-1.155, 1.155):
            m.box((-3.80, y-.035, .86), (1.35, y+.035, .955), "metal", r=.02)
        if load:
            m.box((-3.55, -1.02, .89), (-1.45, 1.02, 1.98), "load", r=.05)
            m.box((-1.30, -1.02, .89), (.20, 1.02, 1.60), "load2", r=.05)
    if parked:
        m.p = [p+(0., 0., shapes.PARKED) for p in m.p]
    return m
