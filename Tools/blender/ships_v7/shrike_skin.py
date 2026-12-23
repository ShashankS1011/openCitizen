"""Panelled skins on smooth surfaces, for the Shrike. NumPy only, metres, +X forward, +Y port, +Z up.

A surface is a function (a, b) -> points. A panel is an outline in (a, b): it becomes a plate that follows the surface,
with a broken edge and a gap to its neighbours, over a dark skin a little deeper. So every seam is a real groove: it
follows the form, catches light on its edge and holds up at arm's length.
"""
from __future__ import annotations

from collections import defaultdict
import math

import numpy as np


def pchip(x, y, at):
    """Smooth through the stations without overshooting. y may have columns."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    flat = y.ndim == 1
    y = y[:, None] if flat else y
    h, d = np.diff(x), np.diff(y, axis=0)/np.diff(x)[:, None]
    m = np.zeros_like(y)
    for k in range(1, len(x)-1):
        a, b = d[k-1], d[k]
        w1, w2 = 2.*h[k]+h[k-1], h[k]+2.*h[k-1]
        ok = a*b > 0.
        m[k, ok] = (w1+w2)/(w1/a[ok]+w2/b[ok])
    m[0], m[-1] = d[0], d[-1]
    at = np.clip(np.asarray(at, float), x[0], x[-1])
    k = np.clip(np.searchsorted(x, at, side="right")-1, 0, len(x)-2)
    t = ((at-x[k])/h[k])[..., None]
    t2, t3, hk = t*t, t*t*t, h[k][..., None]
    out = (2*t3-3*t2+1)*y[k]+(t3-2*t2+t)*hk*m[k]+(-2*t3+3*t2)*y[k+1]+(t3-t2)*hk*m[k+1]
    return out[..., 0] if flat else out


def smooth(t, a=0., b=1.):
    t = np.clip((np.asarray(t, float)-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


def _area(p):
    x, y = p[:, 0], p[:, 1]
    return .5*float(np.sum(x*np.roll(y, -1)-np.roll(x, -1)*y))


def inset(p, by):
    """Every edge moved inwards by the same distance. p runs counterclockwise."""
    d = np.roll(p, -1, 0)-p
    d /= np.maximum(np.linalg.norm(d, axis=1), 1.e-12)[:, None]
    n = np.stack((-d[:, 1], d[:, 0]), 1)
    before = np.roll(n, 1, 0)
    k = 1.+np.sum(n*before, 1)
    return p+(n+before)*(by/np.maximum(k, .35))[:, None]


def ears(p):
    """Triangles of a simple counterclockwise outline."""
    left, out = list(range(len(p))), []

    def cross(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    guard = 0
    while len(left) > 3 and guard < 4000:
        guard += 1
        best = None
        for i in range(len(left)):
            a, b, c = left[i-1], left[i], left[(i+1) % len(left)]
            size = cross(p[a], p[b], p[c])
            if size <= 1.e-12:
                continue
            if any(cross(p[a], p[b], p[k]) > -1.e-12 and cross(p[b], p[c], p[k]) > -1.e-12 and cross(p[c], p[a], p[k]) > -1.e-12
                   for k in left if k not in (a, b, c)):
                continue
            longest = max(np.sum((p[a]-p[b])**2), np.sum((p[b]-p[c])**2), np.sum((p[c]-p[a])**2))
            if best is None or size/longest > best[0]:
                best = (size/longest, i)
        if best is None:
            break
        i = best[1]
        out.append((left[i-1], left[i], left[(i+1) % len(left)]))
        del left[i]
    if len(left) == 3:
        out.append(tuple(left))
    return out


def _slice(poly, axis, at, keep_low):
    out = []
    for i in range(len(poly)):
        p, q = poly[i-1], poly[i]
        inp, inq = (p[axis] <= at+1.e-12) == keep_low or abs(p[axis]-at) < 1.e-12, (q[axis] <= at+1.e-12) == keep_low or abs(q[axis]-at) < 1.e-12
        if inp != inq:
            t = (at-p[axis])/(q[axis]-p[axis])
            cut = p+(q-p)*t
            cut[axis] = at
            out.append(cut)
        if inq:
            out.append(q)
    return out


class Skin:
    """Facets with their own normals, by paint."""

    def __init__(self):
        self.p, self.n = defaultdict(list), defaultdict(list)

    def tris(self, paint, p, n):
        """p, n: (k, 3, 3). Winding is turned to agree with the normals."""
        p, n = np.asarray(p, float), np.asarray(n, float)
        face = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
        ok = np.linalg.norm(face, axis=1) > 2.e-9
        p, n, face = p[ok], n[ok], face[ok]
        back = np.sum(face*n.sum(1), 1) < 0.
        p[back], n[back] = p[back][:, ::-1], n[back][:, ::-1]
        if len(p):
            self.p[paint].append(p)
            self.n[paint].append(n)

    def flat(self, paint, p, towards=None):
        p = np.asarray(p, float)
        n = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1.e-12)[:, None]
        if towards is not None:
            n *= np.where(np.sum(n*towards, 1) < 0., -1., 1.)[:, None]
        self.tris(paint, p, np.repeat(n[:, None], 3, 1))

    def mirrored(self):
        """The other side of the ship."""
        out = Skin()
        for paint in self.p:
            for p, n in zip(self.p[paint], self.n[paint]):
                out.p[paint].append((p*(1., -1., 1.))[:, ::-1])
                out.n[paint].append((n*(1., -1., 1.))[:, ::-1])
        return out

    def add(self, other):
        for paint in other.p:
            self.p[paint] += other.p[paint]
            self.n[paint] += other.n[paint]
        return self

    def moved(self, place):
        """place(points) -> points: a rigid move."""
        out, o = Skin(), place(np.zeros((1, 3)))
        for paint in self.p:
            for p, n in zip(self.p[paint], self.n[paint]):
                out.p[paint].append(place(p.reshape(-1, 3)).reshape(p.shape))
                out.n[paint].append((place(n.reshape(-1, 3))-o).reshape(n.shape))
        return out

    def count(self):
        return sum(len(p) for paint in self.p for p in self.p[paint])

    def add_to(self, doc, name, palette, prefix="TYR_"):
        from wyvern_refit_mesh import to_y_up
        prims, counts = [], {}
        for paint in sorted(self.p):
            p, n = np.concatenate(self.p[paint]), np.concatenate(self.n[paint])
            n = n/np.maximum(np.linalg.norm(n, axis=2), 1.e-12)[..., None]
            axis = np.abs(n.sum(1)).argmax(1)
            uv = np.empty((len(p), 3, 2))
            for k in range(3):
                uv[axis == k] = p[axis == k][..., ((k+1) % 3, (k+2) % 3)]*.25
            v, i = np.unique(np.concatenate([to_y_up(p), to_y_up(n), uv], 2).astype("<f4").reshape(-1, 8), axis=0, return_inverse=True)
            color, rough, metal = palette[paint]
            rgba = [(int(color[k:k+2], 16)/255.)**2.2 for k in (0, 2, 4)]
            prims.append({"material": doc.material(prefix+paint, rgba, rough, metal),
                          "attributes": {"POSITION": doc.add(v[:, :3], "POSITION"), "NORMAL": doc.add(v[:, 3:6], "NORMAL"), "TEXCOORD_0": doc.add(v[:, 6:8], "TEXCOORD_0")},
                          "indices": doc.add(i.reshape(-1).astype("<u4"), "indices")})
            counts[paint] = len(p)
        doc.doc["scenes"][doc.doc["scene"]]["nodes"].append(len(doc.doc["nodes"]))
        doc.doc["nodes"].append({"name": name, "mesh": len(doc.doc["meshes"])})
        doc.doc["meshes"].append({"name": name, "primitives": prims})
        return counts


class Surface:
    """at(a, b) -> points for arrays. side: 1 if the cross product of the two directions points outwards."""

    def __init__(self, at, step=(.10, .10), side=1.):
        self.at, self.step, self.side = at, step, side

    def frame(self, q):
        """Points, normals and both derivatives at chart points q (k, 2)."""
        q, e = np.asarray(q, float).reshape(-1, 2), 2.e-4
        a, b = q[:, 0], q[:, 1]
        da = (self.at(a+e, b)-self.at(a-e, b))/(2.*e)
        db = (self.at(a, b+e)-self.at(a, b-e))/(2.*e)
        n = np.cross(da, db)*self.side
        return self.at(a, b), n/np.maximum(np.linalg.norm(n, axis=1), 1.e-12)[:, None], da, db

    def metric(self, q):
        """A 2x2 matrix that takes chart offsets near q to metres in the tangent plane."""
        _, _, da, db = self.frame(np.asarray(q, float)[None])
        da, db = da[0], db[0]
        x = da/np.linalg.norm(da)
        across = db-x*np.dot(db, x)
        return np.array([[np.linalg.norm(da), np.dot(db, x)], [0., np.linalg.norm(across)]])

    def grid(self, skin, paint, a, b, depth=0.):
        """The bare surface between lines a and b."""
        A, B = np.meshgrid(a, b, indexing="ij")
        p, n, _, _ = self.frame(np.stack((A, B), -1).reshape(-1, 2))
        p = (p-n*depth).reshape(*A.shape, 3)
        n = n.reshape(p.shape)
        for v in ((slice(None, -1), slice(None, -1)), (slice(1, None), slice(None, -1)), (slice(1, None), slice(1, None))), \
                 ((slice(None, -1), slice(None, -1)), (slice(1, None), slice(1, None)), (slice(None, -1), slice(1, None))):
            skin.tris(paint, np.stack([p[k].reshape(-1, 3) for k in v], 1), np.stack([n[k].reshape(-1, 3) for k in v], 1))

    def lining(self, skin, a, b, depth=.024, paint="Dark"):
        """The same surface seen from within: the game draws only fronts, and through a slit in a room the sky would show."""
        t = Skin()
        self.grid(t, paint, a, b, depth)
        for p, n in zip(t.p[paint], t.n[paint]):
            skin.tris(paint, p, -n)

    def _split(self, loop):
        """An outline with a point wherever it crosses a line of the grid."""
        out = []
        for p, q in zip(loop, np.roll(loop, -1, 0)):
            ts = [0.]
            for k in (0, 1):
                lo, hi = sorted((p[k], q[k]))
                if hi-lo > 1.e-9:
                    lines = np.arange(math.ceil(lo/self.step[k]-1.e-9), math.floor(hi/self.step[k]+1.e-9)+1)*self.step[k]
                    ts += [t for t in (lines-p[k])/(q[k]-p[k]) if 1.e-6 < t < 1.-1.e-6]
            out += [p+(q-p)*t for t in sorted(ts)]
        return np.array(out)

    def fill(self, skin, paint, loop, lift=0.):
        """The inside of an outline, following the surface."""
        cells = []
        for tri in ears(loop):
            t = loop[list(tri)]
            lo, hi = t.min(0), t.max(0)
            strips = [list(t)]
            for k in (0, 1):
                parts = []
                first, last = math.floor(lo[k]/self.step[k]+1.e-9), math.ceil(hi[k]/self.step[k]-1.e-9)
                for poly in strips:
                    for c in range(first, last):
                        part = _slice(_slice(poly, k, c*self.step[k], False), k, (c+1)*self.step[k], True)
                        if len(part) > 2:
                            parts.append(part)
                strips = parts
            cells += [(c[0], c[i], c[i+1]) for c in strips for i in range(1, len(c)-1)]
        if not cells:
            return
        q = np.array(cells)
        p, n, _, _ = self.frame(q.reshape(-1, 2))
        skin.tris(paint, (p+n*lift).reshape(-1, 3, 3), n.reshape(-1, 3, 3))

    def panel(self, skin, outline, paint, *, gap=.009, edge=.004, deep=.014, lift=0., rim=None):
        """One plate. gap: its half of the groove. lift: proud of its neighbours. Returns the inner outline in the chart."""
        q = np.asarray(outline, float)
        m = self.metric(q.mean(0))
        back = np.linalg.inv(m)
        flat = q@m.T
        if _area(flat) < 0.:
            q, flat = q[::-1], flat[::-1]
        outer = self._split(inset(flat, gap)@back.T)
        # (Both loops are cut at the same places, or the bevel would be torn.)
        shift = self._at_corners(inset(flat, gap)@back.T, inset(flat, gap+edge)@back.T, outer)
        p0, n0, _, _ = self.frame(outer)
        p1, n1, _, _ = self.frame(shift)
        low, mid, top = p0-n0*deep, p0+n0*(lift-edge), p1+n1*lift
        for a, b in ((low, mid), (mid, top)):
            a2, b2 = np.roll(a, -1, 0), np.roll(b, -1, 0)
            centre = top.mean(0)
            skin.flat(rim or paint, np.concatenate([np.stack((a, a2, b2), 1), np.stack((a, b2, b), 1)]), np.tile((a+b)/2.-centre+n0*edge, (2, 1)))
        self.fill(skin, paint, self._clean(shift), lift)
        return shift

    @staticmethod
    def _clean(loop):
        keep = np.linalg.norm(loop-np.roll(loop, 1, 0), axis=1) > 1.e-7
        return loop[keep]

    @staticmethod
    def _at_corners(a, b, points):
        """Points on outline a carried to outline b, corner for corner."""
        out, k, n = [], 0, len(a)
        for p in points:
            while k < n:
                q, r = a[k], a[(k+1) % n]
                d = r-q
                t = float(np.dot(p-q, d)/max(np.dot(d, d), 1.e-18))
                if -1.e-6 <= t <= 1.+1.e-6 and np.linalg.norm(q+d*t-p) < 1.e-6 and not (t > 1.-1.e-6):
                    break
                k += 1
            if k >= n:
                raise ValueError("An outline lost its order")
            out.append(b[k]+(b[(k+1) % n]-b[k])*np.clip(t, 0., 1.))
        return np.array(out)

    def screws(self, skin, outline, paint="Fastener", *, off=.030, pitch=.13, radius=.0065, lift=0., corners=True):
        """Flush fasteners along the edge of a plate."""
        q = np.asarray(outline, float)
        m = self.metric(q.mean(0))
        flat = q@m.T
        if _area(flat) < 0.:
            flat = flat[::-1]
        loop, spots = inset(flat, off), []
        for a, b in zip(loop, np.roll(loop, -1, 0)):
            long = np.linalg.norm(b-a)
            if long < .05:
                continue
            n = max(1, int(round(long/pitch)))
            spots += [a+(b-a)*k/n for k in range(0 if corners else 1, n)]
        self.dots(skin, np.array(spots)@np.linalg.inv(m).T, paint, radius, lift)

    def dots(self, skin, q, paint="Fastener", radius=.0065, lift=0., sides=8):
        if not len(q):
            return
        p, n, da, _ = self.frame(q)
        x = da/np.linalg.norm(da, axis=1)[:, None]
        y = np.cross(n, x)
        turn = np.arange(sides)*math.tau/sides
        for size, rise, tone in ((1.42, .0006, "Seal"), (1., .0012, paint)):
            ring = p[:, None]+n[:, None]*(rise+lift)+(x[:, None]*np.cos(turn)[None, :, None]+y[:, None]*np.sin(turn)[None, :, None])*radius*size
            i = np.arange(1, sides-1)
            t = np.stack((np.repeat(ring[:, :1], sides-2, 1), ring[:, i], ring[:, i+1]), 2).reshape(-1, 3, 3)
            skin.tris(tone, t, np.repeat(n, (sides-2), 0)[:, None].repeat(3, 1))
