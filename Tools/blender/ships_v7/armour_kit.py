"""Armour laid in layers over a dark frame, and the machines that lie between the plates. NumPy only, metres.

shrike_skin draws one skin with fine grooves. A warship is built the other way round: a frame of hoops and stringers, a
first layer of plate on it, a second one bolted on where shots land, and trenches between them for pipes and cables.
Everything here is real geometry for Nanite, down to the bolts.

A chart is a Surface whose two coordinates are metres, so an angle cut at 45 degrees is one. Each corner of the mesh carries
three numbers for the paint (COLOR_0): how much this edge gets rubbed, how much dirt settles here, and the shade of the plate.
"""
from __future__ import annotations

from collections import defaultdict
import math

import numpy as np

try:
    from .shrike_skin import Skin, Surface, _area, _slice, inset, pchip
except ImportError:
    from shrike_skin import Skin, Surface, _area, _slice, inset, pchip

X, Y, Z = np.eye(3)


def unit(v):
    v = np.asarray(v, float)
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.e-12)


class Plating(Skin):
    """A Skin whose corners carry (rubbed, dirty, shade)."""

    def __init__(self, seed=7):
        super().__init__()
        self.c, self.shade, self._dice = defaultdict(list), .5, np.random.default_rng(seed)

    def next_shade(self, wide=.5):
        """Plates come from different batches and have weathered differently."""
        self.shade = float(np.clip(.5+wide*(self._dice.random()-.5), 0., 1.))

    def tris(self, paint, p, n, c=None):
        p, n = np.asarray(p, float), np.asarray(n, float)
        c = np.tile((0., 0.), (len(p), 3, 1)) if c is None else np.asarray(c, float)
        face = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
        ok = np.linalg.norm(face, axis=1) > 2.e-9
        p, n, c, face = p[ok], n[ok], c[ok], face[ok]
        back = np.sum(face*n.sum(1), 1) < 0.
        for a in (p, n, c):
            a[back] = a[back][:, ::-1]
        if len(p):
            self.p[paint].append(p)
            self.n[paint].append(n)
            self.c[paint].append(np.concatenate([c, np.full((len(p), 3, 1), self.shade)], 2))

    def _copy(self, points, normals):
        out = Plating()
        for paint in self.p:
            for p, n, c in zip(self.p[paint], self.n[paint], self.c[paint]):
                q, m = points(p), normals(n)
                turned = np.sum(np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0])*m.sum(1), 1).sum() < 0.
                k = slice(None, None, -1 if turned else 1)
                out.p[paint].append(q[:, k])
                out.n[paint].append(m[:, k])
                out.c[paint].append(c[:, k])
        return out

    def both(self):
        """With a second side: the game leaves out what is seen from behind. (.3 mm apart: at 1 mm the slot between the two shows as a line at their edge.)"""
        back = Plating()
        for paint in self.p:
            for p, n, c in zip(self.p[paint], self.n[paint], self.c[paint]):
                back.p[paint].append((p-.0003*n)[:, ::-1])
                back.n[paint].append(-n[:, ::-1])
                back.c[paint].append(c[:, ::-1])
        return self.add(back)

    def mirrored(self):
        return self._copy(lambda p: p*(1., -1., 1.), lambda n: n*(1., -1., 1.))

    def moved(self, place):
        o = place(np.zeros((1, 3)))
        return self._copy(lambda p: place(p.reshape(-1, 3)).reshape(p.shape), lambda n: (place(n.reshape(-1, 3))-o).reshape(n.shape))

    def add(self, other):
        for paint in other.p:
            self.p[paint] += other.p[paint]
            self.n[paint] += other.n[paint]
            self.c[paint] += other.c[paint] if isinstance(other, Plating) else [np.tile((0., 0., .5), (len(p), 3, 1)) for p in other.p[paint]]
        return self

    def add_to(self, doc, name, palette, prefix="TYR_"):
        try:
            from .wyvern_refit_mesh import to_y_up
        except ImportError:
            from wyvern_refit_mesh import to_y_up
        prims, counts = [], {}
        for paint in sorted(self.p):
            p, n, c = (np.concatenate(k[paint]) for k in (self.p, self.n, self.c))
            n = unit(n)
            axis = np.abs(n.sum(1)).argmax(1)
            uv = np.empty((len(p), 3, 2))
            for k in range(3):
                uv[axis == k] = p[axis == k][..., ((k+1) % 3, (k+2) % 3)]*.25
            c = np.rint(np.clip(c, 0., 1.)*255.)
            v, i = np.unique(np.concatenate([to_y_up(p), to_y_up(n), uv, c], 2).astype("<f4").reshape(-1, 11), axis=0, return_inverse=True)
            color, rough, metal = palette[paint]
            rgba = [(int(color[k:k+2], 16)/255.)**2.2 for k in (0, 2, 4)]
            tint = np.concatenate([v[:, 8:], np.full((len(v), 1), 255.)], 1).astype("u1")
            prims.append({"material": doc.material(prefix+paint, rgba, rough, metal),
                          "attributes": {"POSITION": doc.add(v[:, :3], "POSITION"), "NORMAL": doc.add(v[:, 3:6], "NORMAL"),
                                         "TEXCOORD_0": doc.add(v[:, 6:8], "TEXCOORD_0"), "COLOR_0": doc.add(tint, "COLOR_0", True)},
                          "indices": doc.add(i.reshape(-1).astype("<u4"), "indices")})
            counts[paint] = len(p)
        doc.doc["scenes"][doc.doc["scene"]]["nodes"].append(len(doc.doc["nodes"]))
        doc.doc["nodes"].append({"name": name, "mesh": len(doc.doc["meshes"])})
        doc.doc["meshes"].append({"name": name, "primitives": prims})
        return counts


# Edges are milled: a chamfer stays flat and meets its neighbours in a second, very small edge. Only that one is shaded round.
FINE, SOFT = .0085, .93


def _share(na, nb, la, lb):
    """The normal two neighbouring faces have in common at their edge, or None where the edge is hard."""
    dot = float(na@nb)
    if dot > SOFT:
        return na if la > 1.8*lb else nb if lb > 1.8*la else unit(na+nb)
    if dot > .55 and min(la, lb) <= FINE:
        return na if la > lb else nb
    return None


def crisp(q, r=.0035, closed=True):
    """Every corner of a section replaced by a tiny flat of its own. Works on the first two numbers of each point."""
    out, n = [], len(q)
    for i, b in enumerate(q):
        if not closed and i in (0, n-1):
            out.append(b)
            continue
        a, c = np.asarray(q[i-1][:2], float), np.asarray(q[(i+1) % n][:2], float)
        o = np.asarray(b[:2], float)
        d, e = a-o, c-o
        ld, le = np.linalg.norm(d), np.linalg.norm(e)
        if min(ld, le) < 3.*r or d@e/(ld*le) < -.94:
            out.append(b)
        else:
            out += [(*(o+d/ld*r), *b[2:]), (*(o+e/le*r), *b[2:])]
    return out


# Charts -------------------------------------------------------------------------------------------------------------

def across(surface, x, s, wide=(0., 10.), step=(.16, .045)):
    """A body in metres: the first coordinate stays x, the second is the way round the section at x, counted from s."""
    k = np.linspace(*wide, 1601)
    p = surface.at(np.full_like(k, x), k)
    v = np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))))
    v -= np.interp(s, k, v)
    out = Surface(lambda a, b: surface.at(a, np.interp(b, v, k)), step, surface.side)
    out.of = lambda q: float(np.interp(q, k, v))
    return out


def span(blade, face=1., step=(.16, .20)):
    """A wing in metres: x, and the way along the span."""
    def at(x, u):
        x, u = np.broadcast_arrays(np.asarray(x, float), np.asarray(u, float))
        a, b = blade.of(np.clip(u, 0., blade.tip), (0,))[..., 0], blade.of(np.clip(u, 0., blade.tip), (3,))[..., 0]
        return blade.at((a-x)/(a-b), u, face)
    out = Surface(at, step, 1.)
    _, n, _, _ = out.frame([(float(blade.of(np.array(blade.tip/2.), (0,))[0])-1., blade.tip/2.)])
    out.side = 1. if n[0]@blade.normal(np.array(blade.tip/2.))*face > 0. else -1.
    return out


def plane(o, x, y, step=(10., 10.)):
    """A flat chart: for machines that stand free. Outwards is x cross y."""
    o, x, y = np.asarray(o, float), unit(x), unit(y)
    return Surface(lambda a, b: o+np.asarray(a, float)[..., None]*x+np.asarray(b, float)[..., None]*y, step, 1.)


def drum(o, axis, towards, r, step=(10., .03)):
    """The outside of a cylinder: metres along the axis, metres round it from `towards`."""
    o, axis, up = np.asarray(o, float), unit(axis), unit(towards)
    side = np.cross(axis, up)
    return Surface(lambda a, b: o+np.asarray(a, float)[..., None]*axis+r*(np.cos(np.asarray(b, float)/r)[..., None]*up+np.sin(np.asarray(b, float)/r)[..., None]*side), step, -1. if np.dot(np.cross(axis, side), up) < 0. else 1.)


# Outlines ------------------------------------------------------------------------------------------------------------

def rect(u0, u1, v0, v1, cut=0.):
    """cut: one number, or one for each corner: (u0,v0), (u1,v0), (u1,v1), (u0,v1)."""
    c = np.broadcast_to(np.asarray(cut, float), (4,))
    out = []
    for (u, v), k, (du, dv) in zip(((u0, v0), (u1, v0), (u1, v1), (u0, v1)), c, ((1., 1.), (-1., 1.), (-1., -1.), (1., -1.))):
        two = [(u, v+dv*k), (u+du*k, v)]
        out += [(u, v)] if k <= 0. else two if du*dv > 0. else two[::-1]
    return np.array(out)


def turned(outline, by, about=None):
    q = np.asarray(outline, float)
    o = q.mean(0) if about is None else np.asarray(about, float)
    c, s = math.cos(by), math.sin(by)
    return (q-o)@np.array([(c, s), (-s, c)])+o


def soft(outline, r, n=4):
    """Corners rounded with radius r, or as much of it as the edges allow."""
    q = np.asarray(outline, float)
    out = []
    for a, b, c in zip(np.roll(q, 1, 0), q, np.roll(q, -1, 0)):
        d, e = a-b, c-b
        ld, le = np.linalg.norm(d), np.linalg.norm(e)
        d, e = d/ld, e/le
        half = math.acos(float(np.clip(d@e, -1., 1.)))/2.
        if half > 1.50:
            out.append(b)
            continue
        t = min(r/math.tan(half), .45*ld, .45*le)
        p0, p1 = b+d*t, b+e*t
        k = np.linspace(0., 1., n+1)[:, None]
        out += list((1.-k)**2*p0+2.*k*(1.-k)*b+k**2*p1)
    return np.array(out)


def round_hole(c, r, n=20):
    a = np.arange(n)*math.tau/n
    return np.asarray(c, float)+r*np.stack((np.cos(a), np.sin(a)), 1)


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def _bridge(loop, hole):
    """The hole (clockwise) joined to the outline (counterclockwise) by one cut."""
    edges = [(loop[i], loop[(i+1) % len(loop)]) for i in range(len(loop))]+[(hole[i], hole[(i+1) % len(hole)]) for i in range(len(hole))]
    far = np.linalg.norm(loop[:, None]-hole[None], axis=2)
    for k in np.argsort(far, axis=None):
        i, j = np.unravel_index(k, far.shape)
        a, b = loop[i], hole[j]
        if not any(_cross(a, b, p)*_cross(a, b, q) < -1.e-16 and _cross(p, q, a)*_cross(p, q, b) < -1.e-16 for p, q in edges):
            return np.concatenate([loop[:i+1], hole[j:], hole[:j+1], loop[i:]])
    raise ValueError("A hole lies outside its plate")


def _ears(p):
    """Triangles of a counterclockwise outline that may touch itself along cuts."""
    left, out = list(range(len(p))), []
    while len(left) > 3:
        best = None
        for i in range(len(left)):
            a, b, c = left[i-1], left[i], left[(i+1) % len(left)]
            size = _cross(p[a], p[b], p[c])
            if size <= 1.e-12:
                if size > -1.e-12 and best is None:
                    best = (-1., i)
                continue
            q = p[[k for k in left if k not in (a, b, c)]]
            q = q[(np.abs(q-p[a]).max(1) > 1.e-9) & (np.abs(q-p[b]).max(1) > 1.e-9) & (np.abs(q-p[c]).max(1) > 1.e-9)]
            inside = np.ones(len(q), bool)
            for s, t in ((a, b), (b, c), (c, a)):
                inside &= (p[t, 0]-p[s, 0])*(q[:, 1]-p[s, 1])-(p[t, 1]-p[s, 1])*(q[:, 0]-p[s, 0]) > -1.e-12
            if inside.any():
                continue
            longest = max(np.sum((p[a]-p[b])**2), np.sum((p[b]-p[c])**2), np.sum((p[c]-p[a])**2))
            if best is None or size/longest > best[0]:
                best = (size/longest, i)
        if best is None:
            raise ValueError("An outline crosses itself")
        i = best[1]
        if best[0] > 0.:
            out.append((left[i-1], left[i], left[(i+1) % len(left)]))
        del left[i]
    out.append(tuple(left))
    return out


# Plates --------------------------------------------------------------------------------------------------------------

class Ring:
    """One line of a relief: how far in from the outline, how high, what the band from the last one to it is painted with."""

    def __init__(self, inward, high, paint=None, rub=0., dirt=0.):
        self.inward, self.high, self.paint, self.rub, self.dirt = inward, high, paint, rub, dirt


def _room(p):
    """How far an outline can be drawn in before one of its short edges is used up."""
    e = p-inset(p, 1.e-3)
    d = np.roll(p, -1, 0)-p
    long = np.linalg.norm(d, axis=1)
    rate = np.sum((np.roll(e, -1, 0)-e)*d, 1)/np.maximum(long, 1.e-12)/1.e-3
    return float(np.min(np.where(rate > 1.e-6, long/np.maximum(rate, 1.e-6), 9.)))


def _apart(p, q):
    """The shortest way from the points q to the edges of p."""
    a, d = p, np.roll(p, -1, 0)-p
    t = np.clip(np.sum((q[:, None]-a)*d, 2)/np.maximum(np.sum(d*d, 1), 1.e-18), 0., 1.)
    return float(np.linalg.norm(a+d*t[..., None]-q[:, None], axis=2).min())


def _facets(chart, skin, loops, rings, paint, sign=1.):
    """Bands between matched outlines. sign -1: the walls of a hole."""
    at, heights = [], []
    for q, r in zip(loops, rings):
        p, n, _, _ = chart.frame(q)
        at.append(p+n*r.high)
        heights.append(n)
    q = loops[0]
    p, n, da, db = chart.frame(q)
    ex = unit(da)
    ey = unit(db-ex*np.sum(db*ex, 1)[:, None])
    m = chart.metric(q.mean(0))
    d = (np.roll(q, -1, 0)-q)@m.T
    d = d/np.maximum(np.linalg.norm(d, axis=1), 1.e-12)[:, None]
    # Outwards along each edge, at its start and at its end; round corners share theirs.
    raw = lambda e: ex*d[e][:, 1:2]-ey*d[e][:, 0:1]
    i = np.arange(len(q))
    start, end = raw(i), ex[(i+1) % len(q)]*d[:, 1:2]-ey[(i+1) % len(q)]*d[:, 0:1]
    before = np.sum(d*np.roll(d, 1, 0), 1) > .75
    s2 = start.copy()
    s2[before] = unit(start+np.roll(end, 1, 0))[before]
    e2 = end.copy()
    after = np.roll(before, -1)
    e2[after] = unit(end+np.roll(start, -1, 0))[after]
    j = (i+1) % len(q)
    slope = []
    for a, b in zip(rings[:-1], rings[1:]):
        k = np.array(((b.inward-a.inward), (b.high-a.high)))*sign
        slope.append(k/max(np.linalg.norm(k), 1.e-12))
    long = [math.hypot(b.inward-a.inward, b.high-a.high) for a, b in zip(rings[:-1], rings[1:])]
    def at_joint(a, b):
        if not 0 <= a < len(slope) or not 0 <= b < len(slope):
            return None
        return _share(slope[a], slope[b], long[a], long[b])
    for k in range(len(rings)-1):
        lo, hi = at_joint(k-1, k), at_joint(k, k+1)
        if k == len(rings)-2 and sign > 0. and slope[k][0] > .55:
            hi = np.array((1., 0.))
        lo, hi = slope[k] if lo is None else lo, slope[k] if hi is None else hi
        a, b, na, nb = at[k], at[k+1], heights[k], heights[k+1]
        out = lambda way, up, s: up*s[0]+way*s[1]
        quad = (a[i], a[j], b[j], b[i])
        norm = (out(s2, na[i], lo), out(e2, na[j], lo), out(e2, nb[j], hi), out(s2, nb[i], hi))
        ra, rb = (rings[k].rub, rings[k].dirt), (rings[k+1].rub, rings[k+1].dirt)
        c = (ra, ra, rb, rb)
        tone = rings[k+1].paint or paint
        for t in ((0, 1, 2), (0, 2, 3)):
            skin.tris(tone, np.stack([quad[x] for x in t], 1), np.stack([norm[x] for x in t], 1), np.tile(np.array([c[x] for x in t]), (len(q), 1, 1)))


def relief(chart, skin, outline, rings, paint, holes=(), top=True, shade=True):
    """A plate, a block, a frame: the outline carried along the rings from the foot to the top, and the top filled.

    holes: (outline, rings, floor paint) sunk into the top; their rings run from the edge downwards, the heights are those of
    the chart. floor None leaves the hole open.
    """
    if shade:
        skin.next_shade()
    if len(rings) > 3 and max(r.high for r in rings)-min(r.high for r in rings) > .03:
        rings = [Ring(*r) for r in crisp([(r.inward, r.high, r.paint, r.rub, r.dirt) for r in rings], closed=False)]
    q = np.asarray(outline, float)
    m = chart.metric(q.mean(0))
    back = np.linalg.inv(m).T
    flat = q@m.T
    if _area(flat) < 0.:
        flat = flat[::-1]
    room = .92*_room(flat)
    for line, _, _ in holes:
        room = min(room, _apart(flat, np.asarray(line, float)@m.T)-.003)
    corners = [inset(flat, min(r.inward, room*(.9+.1*i/len(rings))))@back for i, r in enumerate(rings)]
    first = chart._split(corners[0])
    loops = [first]+[chart._at_corners(corners[0], c, first) for c in corners[1:]]
    _facets(chart, skin, loops, rings, paint)
    if not top:
        return corners[-1]
    face = corners[-1]
    for hole in holes:
        line, down, floor = hole
        h = np.asarray(line, float)@m.T
        h = h if _area(h) < 0. else h[::-1]          # clockwise: "inwards" of the plate is away from the hole
        room = .92*_room(h[::-1])
        cut = [inset(h, -min(r.inward, room*(.9+.1*i/len(down))))@back for i, r in enumerate(down)]
        one = chart._split(cut[0])
        walls = [one]+[chart._at_corners(cut[0], c, one) for c in cut[1:]]
        _facets(chart, skin, walls, [Ring(-r.inward, r.high, r.paint, r.rub, r.dirt) for r in down], paint, -1.)
        if floor:
            fill(chart, skin, floor, cut[-1][::-1], down[-1].high, (down[-1].rub, down[-1].dirt))
        face = _bridge(face, cut[0])
    fill(chart, skin, paint, face, rings[-1].high, (rings[-1].rub, rings[-1].dirt))
    return corners[-1]


def fill(chart, skin, paint, loop, high, c=(0., 0.)):
    cells = []
    loop = loop[np.linalg.norm(loop-np.roll(loop, 1, 0), axis=1) > 1.e-9]
    for tri in _ears(loop):
        t = loop[list(tri)]
        lo, hi = t.min(0), t.max(0)
        strips = [list(t)]
        for k in (0, 1):
            parts, step = [], chart.step[k]
            for poly in strips:
                for cell in range(math.floor(lo[k]/step+1.e-9), max(math.ceil(hi[k]/step-1.e-9), math.floor(lo[k]/step+1.e-9)+1)):
                    part = _slice(_slice(poly, k, cell*step, False), k, (cell+1)*step, True)
                    if len(part) > 2:
                        parts.append(part)
            strips = parts
        cells += [(s[0], s[i], s[i+1]) for s in strips for i in range(1, len(s)-1)]
    if cells:
        p, n, _, _ = chart.frame(np.array(cells).reshape(-1, 2))
        skin.tris(paint, (p+n*high).reshape(-1, 3, 3), n.reshape(-1, 3, 3), np.tile(np.asarray(c, float), (len(cells), 3, 1)))


def slab(top, *, foot=-.12, gap=.006, bevel=.010, rim=None, wide=.05):
    """The rings of a plate of armour. rim: a paint for the bevel, where it shows bare metal."""
    return [Ring(gap, foot, dirt=1.), Ring(gap, min(foot+.03, top-bevel-.002), dirt=.8), Ring(gap, top-bevel, rub=.7, dirt=.15), Ring(gap+bevel, top, rim, rub=1.), Ring(gap+bevel+wide, top)]


def low(top, foot, bevel=.004, gap=0.):
    """The rings of something small."""
    return [Ring(gap, foot, dirt=.6), Ring(gap, top-bevel, rub=.5, dirt=.1), Ring(gap+bevel, top, rub=.8)]


def sunk(top, floor, bevel=.004, draft=.0, tone=None):
    """The rings of a recess, from the face of the plate down."""
    return [Ring(0., top, rub=.7), Ring(bevel, top-bevel, rub=.5), Ring(bevel+draft, floor, tone, dirt=.8)]


def plate(chart, skin, outline, paint, top=0., holes=(), **kw):
    return relief(chart, skin, outline, slab(top, **kw), paint, holes)


def block(chart, skin, at, size, paint, *, foot=0., top=.02, turn=0., cut=0., bevel=.004, r=0., holes=()):
    """A small box that sits on the skin. size: along the first coordinate, along the second."""
    q = rect(at[0]-size[0]/2., at[0]+size[0]/2., at[1]-size[1]/2., at[1]+size[1]/2., cut)
    q = soft(q, r) if r > 0. else q
    relief(chart, skin, turned(q, turn, at) if turn else q, low(top, foot, bevel), paint, holes, shade=False)


# Bars, pipes, turned parts --------------------------------------------------------------------------------------------

def _norms(q, closed=True):
    """Normals for a section run through anticlockwise: at the start and the end of each of its edges."""
    d = np.roll(q, -1, 0)-q
    long = np.maximum(np.linalg.norm(d, axis=1), 1.e-12)
    n = np.stack((d[:, 1], -d[:, 0]), 1)/long[:, None]
    start, end = n.copy(), n.copy()
    for k in range(len(q)):
        a = k-1
        both = None if not closed and k == 0 else _share(n[a], n[k], long[a], long[k])
        if both is not None:
            end[a], start[k] = both, both
    return start, end


def _needed(chart, spots, must, near=.0012, turn=.9995):
    """Which of the spots along a line are wanted: a flat stretch needs none between its ends."""
    p, n, _, _ = chart.frame(spots)
    keep, i = [0], 0
    while i < len(p)-1:
        j = i+1
        while j < len(p)-1 and not must[j]:
            k = np.arange(i+1, j+1)
            way = p[j+1]-p[i]
            t = np.clip((p[k]-p[i])@way/max(way@way, 1.e-18), 0., 1.)
            if np.linalg.norm(p[i]+t[:, None]*way-p[k], axis=1).max() > near or n[i]@n[j+1] < turn:
                break
            j += 1
        keep.append(j)
        i = j
    return np.array(keep)


def bar(chart, skin, line, section, paint, *, fine=.05, rub=.35, caps=True, dirt=0., shade=False, taper=(0., 0.), swell=()):
    """A strip along a line on the chart, mitred at its corners. section: (across to the left, height), anticlockwise as one
    looks along the line. taper: over so many metres at either end it sinks into the hull. swell: (metres along the line,
    width, height) as shares of the section, straight in between."""
    if shade:
        skin.next_shade()
    line, q = np.asarray(line, float), np.asarray(section, float)
    q = q[::-1] if _area(q) < 0. else q
    if np.ptp(q, 0).min() > .045:
        q = np.array(crisp(q))
    s, e = _norms(q)
    half = np.abs(q[:, 0]).max()
    m = chart.metric(line.mean(0))
    d = unit((np.roll(line, -1, 0)-line)[:-1]@m.T)
    c = np.tile((rub, dirt), (len(q), 3, 1))
    j = (np.arange(len(q))+1) % len(q)
    tri = np.array(_ears(q)) if caps else None
    reach = np.concatenate(([0.], np.cumsum(np.linalg.norm((np.diff(line, axis=0))@m.T, axis=1))))
    knots = [(float(w[0]), float(w[1]), float(w[2])) for w in swell] or [(0., 1., 1.), (reach[-1], 1., 1.)]
    at_ = lambda x, i: np.interp(x, [w[0] for w in knots], [w[i] for w in knots])
    fade = lambda x: np.minimum(np.where(taper[0] > 0., x/max(taper[0], 1.e-6), 1.), np.where(taper[1] > 0., (reach[-1]-x)/max(taper[1], 1.e-6), 1.)).clip(0., 1.)
    marks = np.array([w[0] for w in swell]+[taper[0], reach[-1]-taper[1]])
    for i, (a, b) in enumerate(zip(line[:-1], line[1:])):
        long = float(np.linalg.norm(m@(b-a)))
        lead, tail = (.62*half if i else 0.), (.62*half if i < len(line)-2 else 0.)
        n = max(1, int(math.ceil((long-lead-tail)/fine))) if long > lead+tail+.002 else 0
        inner = (marks-reach[i])/long
        must = np.concatenate(([0., 1.], [lead/long, 1.-tail/long] if n else [], inner[(inner > 1.e-4) & (inner < 1.-1.e-4)]))
        t = np.unique(np.concatenate((must, np.linspace(lead, long-tail, n+1)/long if n else [])))
        t = t[_needed(chart, a+(b-a)*t[:, None], np.isin(t, must))]
        p, up, da, db = chart.frame(a+(b-a)*t[:, None])
        ex = unit(da)
        ey = unit(db-ex*np.sum(db*ex, 1)[:, None])
        way = ex*d[i, 0]+ey*d[i, 1]
        left = np.cross(up, way)
        lean = left.copy()
        for k, other in ((0, i-1), (-1, i+1)):
            if 0 <= other < len(d):
                g = d[other]+d[i]
                g = g/max(np.linalg.norm(g), 1.e-9)
                w = ex[k]*g[0]+ey[k]*g[1]
                lean[k] = np.cross(up[k], w)/max(.45, float(g@d[i]))
        x = reach[i]+t*(reach[i+1]-reach[i])
        wide, high = at_(x, 1), at_(x, 2)*(.06+.94*fade(x))
        # (Only what stands above the skin grows and sinks; the foot stays in it.)
        lift = np.where(q[None, :, 1] > 0., q[None, :, 1]*high[:, None], q[None, :, 1])
        rows = p[:, None]+lean[:, None]*(q[None, :, 0]*wide[:, None])[..., None]+up[:, None]*lift[..., None]
        na, nb = (left[:, None]*k[None, :, :1]+up[:, None]*k[None, :, 1:] for k in (s, e))
        for k in range(len(p)-1):
            quad = (rows[k], rows[k][j], rows[k+1][j], rows[k+1])
            norm = (na[k], nb[k], nb[k+1], na[k+1])
            for x in ((0, 1, 2), (0, 2, 3)):
                skin.tris(paint, np.stack([quad[y] for y in x], 1), np.stack([norm[y] for y in x], 1), c)
        if caps:
            for k, sign, end in ((0, -1., i == 0), (-1, 1., i == len(line)-2)):
                if end:
                    skin.tris(paint, rows[k][tri], np.tile(way[k]*sign, (len(tri), 3, 1)), c[:1].repeat(len(tri), 0))


def shaped(wide, foot, top, cut=.006):
    """The section of a beam with broken upper edges."""
    w = wide/2.
    return [(-w, foot), (w, foot), (w, top-cut), (w-cut, top), (-w+cut, top), (-w, top-cut)]


def slat(deep, high, thick=.010, lean=.045):
    """The section of a louvre that leans over the next one."""
    return [(0., -deep), (thick, -deep), (thick+lean, high-.003), (thick+lean-.002, high), (lean-.004, high), (lean-.006, high-.004)]


def tube(skin, points, r, paint, n=14, rub=.2, dirt=.25, caps=True):
    """A pipe along points in space, smooth all round. r: one radius, or one for each point."""
    p = np.asarray(points, float)
    keep = np.concatenate(([True], np.linalg.norm(np.diff(p, axis=0), axis=1) > 1.e-6))
    p, r = p[keep], np.broadcast_to(np.asarray(r, float), (len(keep),))[keep]
    way = unit(np.gradient(p, axis=0))
    up = np.cross(way[0], Z if abs(way[0, 2]) < .8 else X)
    ups = []
    for w in way:
        up = unit(up-w*(up@w))
        ups.append(up)
    ups = np.array(ups)
    side = np.cross(way, ups)
    a = np.arange(n)*math.tau/n
    d = ups[:, None]*np.cos(a)[None, :, None]+side[:, None]*np.sin(a)[None, :, None]
    rows = p[:, None]+d*r[:, None, None]
    lean = np.gradient(r)/np.maximum(np.gradient(np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))))), 1.e-9)
    d = unit(d-way[:, None]*np.clip(lean, -1.5, 1.5)[:, None, None])
    j = (np.arange(n)+1) % n
    for k in range(len(p)-1):
        quad, norm = (rows[k], rows[k][j], rows[k+1][j], rows[k+1]), (d[k], d[k][j], d[k+1][j], d[k+1])
        for t in ((0, 1, 2), (0, 2, 3)):
            skin.tris(paint, np.stack([quad[x] for x in t], 1), np.stack([norm[x] for x in t], 1), np.tile((rub, dirt), (n, 3, 1)))
    if caps:
        i = np.arange(1, n-1)
        for k, sign in ((0, -1.), (-1, 1.)):
            skin.tris(paint, np.stack((np.repeat(rows[k][:1], n-2, 0), rows[k][i], rows[k][i+1]), 1), np.tile(way[k]*sign, (n-2, 3, 1)), np.tile((rub, dirt), (n-2, 3, 1)))


def lathe(skin, o, axis, profile, paint, n=24, rub=.3, dirt=.1, start=None):
    """A turned part: profile (radius, height along the axis[, paint of the band that ends here]) from its foot up and inwards."""
    o, axis = np.asarray(o, float), unit(axis)
    a0 = unit(np.cross(axis, Z if abs(axis[2]) < .8 else X)) if start is None else unit(start-axis*(np.asarray(start)@axis))
    b0 = np.cross(axis, a0)
    a = np.arange(n)*math.tau/n
    d = np.cos(a)[:, None]*a0+np.sin(a)[:, None]*b0
    q = np.array([k[:2] for k in profile], float)
    # Open section: the outside lies on the right as one goes up.
    s, e = _norms(np.concatenate([q, q[-1:]+(0., 1.e-9)]), closed=False)
    j = (np.arange(n)+1) % n
    for k in range(len(q)-1):
        tone = profile[k+1][2] if len(profile[k+1]) > 2 else paint
        lo, hi = o+d*q[k, 0]+axis*q[k, 1], o+d*q[k+1, 0]+axis*q[k+1, 1]
        nl, nh = d*s[k, 0]+axis*s[k, 1], d*e[k, 0]+axis*e[k, 1]
        quad, norm = (lo, lo[j], hi[j], hi), (nl, nl[j], nh[j], nh)
        for t in ((0, 1, 2), (0, 2, 3)):
            skin.tris(tone, np.stack([quad[x] for x in t], 1), np.stack([norm[x] for x in t], 1), np.tile((rub, dirt), (n, 3, 1)))


def route(chart, spots, bend=.05, fine=.02):
    """Points in space for a pipe that follows the skin: spots are (u, v, height); corners are bent with radius `bend`."""
    q = np.asarray(spots, float)
    line = soft_line(q, bend, fine)
    p, n, _, _ = chart.frame(line[:, :2])
    return p+n*line[:, 2:]


def soft_line(q, bend, fine=.02):
    q = np.asarray(q, float)
    out = [q[0]]
    for a, b, c in zip(q[:-2], q[1:-1], q[2:]):
        d, e = a-b, c-b
        t = min(bend, .48*np.linalg.norm(d), .48*np.linalg.norm(e))
        k = np.linspace(0., 1., 7)[:, None]
        p0, p1 = b+unit(d)*t, b+unit(e)*t
        out += list((1.-k)**2*p0+2.*k*(1.-k)*b+k**2*p1)
    out.append(q[-1])
    more = [out[0]]
    for a, b in zip(out[:-1], out[1:]):
        n = max(1, int(np.linalg.norm(b-a)/max(fine*4., .08)))
        more += [a+(b-a)*k/n for k in range(1, n+1)]
    return np.array(more)


# Fittings ------------------------------------------------------------------------------------------------------------

def bolts(chart, skin, spots, high=0., r=.009, paint="Fastener", n=10):
    """Socket heads on washers."""
    q = np.asarray(spots, float).reshape(-1, 2)
    if not len(q):
        return
    p, nn, da, _ = chart.frame(q)
    for o, up, x in zip(p, nn, da):
        lathe(skin, o+up*high, up, [(1.55*r, -.001), (1.55*r, .0018), (1.45*r, .0028), (r, .0028), (r, .55*r+.002), (.82*r, .72*r+.002), (.52*r, .72*r+.002), (.48*r, .25*r, "Seal"), (0., .25*r, "Seal")], paint, n, .5, .3, x)


def along(outline, by, pitch, corners=True, chart=None, only=None):
    """Spots for bolts: a line `by` inside an outline, one near each corner and the rest evenly between."""
    q = np.asarray(outline, float)
    m = np.eye(2) if chart is None else chart.metric(q.mean(0))
    f = q@m.T
    f = f[::-1] if _area(f) < 0. else f
    f, out = inset(f, by), []
    for k, (a, b) in enumerate(zip(f, np.roll(f, -1, 0))):
        long = np.linalg.norm(b-a)
        if long < .07 or only is not None and k not in only:
            continue
        n = max(1, int(round(long/pitch)))
        out += [a+(b-a)*(i+.0)/n for i in range(0 if corners else 1, n)]
    return np.array(out).reshape(-1, 2)@np.linalg.inv(m).T


def hinge(chart, skin, at, long, high, turn=0., paint="Gun"):
    """Two leaves and five knuckles on a pin that lies along `turn`."""
    c, s = math.cos(turn), math.sin(turn)
    spot = lambda a, b: (at[0]+a*c-b*s, at[1]+a*s+b*c)
    for k in (-1., 1.):
        block(chart, skin, spot(0., k*.032), (long, .050), paint, foot=high-.01, top=high+.008, turn=turn, cut=.010, bevel=.002)
        bolts(chart, skin, [spot(a*long*.34, k*.036) for a in (-1., 1.)], high+.008, .0065)
    p = route(chart, [(*spot(a, 0.), high+.012) for a in (-long/2., long/2.)])
    p = np.linspace(p[0], p[-1], 11)
    for k in range(5):
        tube(skin, np.linspace(p[2*k], p[2*k+2], 4)[[0, 3]]+(p[-1]-p[0])*(.004, .004, .004), .0125, paint, 12)
    tube(skin, [p[0]-(p[-1]-p[0])*.02, p[-1]+(p[-1]-p[0])*.02], .007, "Steel", 10)


def latch(chart, skin, at, high, turn=0., paint="Steel"):
    """An over-centre catch in its own tray: base, lever, claw, two pins."""
    c, s = math.cos(turn), math.sin(turn)
    spot = lambda a, b=0.: (at[0]+a*c-b*s, at[1]+a*s+b*c)
    block(chart, skin, at, (.150, .064), "Gun", foot=high-.01, top=high+.005, turn=turn, cut=.010, bevel=.002)
    for k in (-1., 1.):
        block(chart, skin, spot(-.030, k*.021), (.050, .007), "Gun", foot=high+.004, top=high+.022, turn=turn, bevel=.0015)
    block(chart, skin, spot(.004), (.092, .030), paint, foot=high+.009, top=high+.020, turn=turn, cut=(.006, .012, .012, .006), bevel=.003)
    block(chart, skin, spot(.062), (.020, .040), paint, foot=high+.004, top=high+.024, turn=turn, bevel=.004)
    p = route(chart, [(*spot(-.030, k*.029), high+.014) for k in (-1., 1.)])
    tube(skin, p[[0, -1]], .005, "Fastener", 10)
    bolts(chart, skin, [spot(-.064, k*.020) for k in (-1., 1.)]+[spot(.066, k*.026) for k in (-1., 1.)], high+.005, .0045)


def clip(chart, skin, at, wide, high, turn=0.):
    """A strap over pipes: a flat band on two feet."""
    c, s = math.cos(turn), math.sin(turn)
    spot = lambda b: (at[0]-b*s, at[1]+b*c)
    line = [spot(-wide/2.), spot(wide/2.)]
    bar(chart, skin, line, shaped(.030, high-.006, high, .002), "Steel", rub=.6)
    for k in (-1., 1.):
        block(chart, skin, spot(k*wide/2.), (.034, .026), "Gun", foot=at[2], top=high+.002, turn=turn, bevel=.002)
        bolts(chart, skin, [spot(k*wide/2.)], high+.002, .006)


def fitting(skin, a, b, r, paint="Steel"):
    """A union on a pipe between two points: hexagon nuts at both sides of a collar."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    way, long = unit(b-a), np.linalg.norm(b-a)
    lathe(skin, a, way, [(r, 0.), (1.55*r, .001), (1.62*r, .12*long), (1.62*r, .34*long), (1.30*r, .37*long), (1.30*r, .63*long), (1.62*r, .66*long), (1.62*r, .88*long), (1.55*r, long-.001), (r, long)], paint, 6, .6, .3)
    lathe(skin, a+way*long*.36, way, [(1.30*r, 0.), (1.44*r, .02*long), (1.44*r, .26*long), (1.30*r, .28*long)], "Ember", 18, .3, .2)


def piston(skin, foot, head, r, *, share=.55, paint="Graphite", rod="Steel"):
    """A strut from its foot to its head: eye, barrel with gland and port, bright rod, eye."""
    a, b = np.asarray(foot, float), np.asarray(head, float)
    way, long = unit(b-a), np.linalg.norm(b-a)
    end = long*share
    lathe(skin, a, way, [(.0, .3*r), (.62*r, .3*r), (.62*r, 1.3*r), (1.*r, 1.6*r), (1.*r, end-1.5*r), (1.18*r, end-1.4*r), (1.18*r, end-.35*r), (1.05*r, end-.1*r), (.70*r, end, "Seal"), (.60*r, end+.02*r, rod), (.60*r, long-1.6*r, rod), (.85*r, long-1.5*r, rod), (.85*r, long-.4*r, rod), (0., long-.4*r, rod)], paint, 22)
    side = unit(np.cross(way, Z if abs(way[2]) < .8 else X))
    for p in (a, b):
        lathe(skin, p-side*.7*r, side, [(0., 0.), (.95*r, 0.), (1.05*r, .1*r), (1.05*r, 1.3*r), (.95*r, 1.4*r), (.5*r, 1.4*r), (.5*r, 1.55*r, "Fastener"), (0., 1.55*r, "Fastener")], "Gun", 20)
    up = np.cross(way, side)
    lathe(skin, a+way*(end-1.1*r)+up*1.1*r, up, [(.30*r, 0.), (.30*r, .35*r), (.22*r, .4*r), (.22*r, .8*r)], "Steel", 10)


def score(chart, skin, line, wide=.005, high=0., paint="Seal"):
    """A joint between two sheets of the same plate."""
    bar(chart, skin, line, [(-wide/2., high-.004), (wide/2., high-.004), (wide/2., high+.0007), (-wide/2., high+.0007)], paint, rub=0., dirt=.6, caps=False)


def flush(chart, skin, spots, high=0., r=.0065, paint="Fastener", n=10):
    """Countersunk screws, level with the plate: a dark ring, the head, its socket."""
    q = np.asarray(spots, float).reshape(-1, 2)
    if not len(q):
        return
    p, nn, da, _ = chart.frame(q)
    for o, up, x in zip(p, nn, da):
        lathe(skin, o+up*(high+.0004), up, [(1.35*r, .0, "Seal"), (r, .0004, "Seal"), (.45*r, .0005), (.40*r, .0003, "Seal"), (0., .0003, "Seal")], paint, n, .3, .3, x)


def corners(outline, by, chart=None):
    """One spot in each corner that is not cut off by a short edge: where a quiet plate shows its screws."""
    q = np.asarray(outline, float)
    m = np.eye(2) if chart is None else chart.metric(q.mean(0))
    f = q@m.T
    f = f[::-1] if _area(f) < 0. else f
    inner = inset(f, by)
    d = np.linalg.norm(np.roll(f, -1, 0)-f, axis=1)
    out = [p for k, p in enumerate(inner) if d[k] > 3.*by or d[k-1] > 3.*by]
    kept = []
    for p in out:
        if all(np.linalg.norm(p-o) > 2.5*by for o in kept):
            kept.append(p)
    return np.array(kept)@np.linalg.inv(m).T


# The middle size: frames, steps, ribs and wedges from a hand's breadth to a metre ---------------------------------------

def rail(wide, high, foot=-.02, cut=.022, flange=.035, step=.034):
    """The section of a machined frame: a flange, a step, upright cheeks, a 45 degree chamfer, a flat top."""
    w, f = wide/2., wide/2.+flange
    c = min(1.25*cut, .8*(high-step), .7*w)
    return [(-f, foot), (f, foot), (f, step-.008), (f-.008, step), (w, step), (w, high-c), (w-c, high), (-w+c, high), (-w, high-c), (-w, step), (-f+.008, step), (-f, step-.008)]


def wedge(wide, high, foot=-.02, lean=.7, flange=.02, step=.018):
    """A frame whose left cheek slopes and whose right one stands upright: light from one side, shadow on the other."""
    w = wide/2.
    c = .010
    return [(-w-flange, foot), (w+flange, foot), (w+flange, step), (w, step), (w, high-c), (w-c, high), (-w+lean*high, high), (-w, step), (-w-flange, step)]


def terrace(top, *, foot=-.03, step=None, ledge=.045, bevel=.018, gap=.006, rim=None, wide=.03):
    """The rings of a thick plate with one step on its way up."""
    step = top*.42 if step is None else step
    return [Ring(gap, foot, dirt=1.), Ring(gap, step-.007, rub=.5, dirt=.3), Ring(gap+.007, step, rub=.7), Ring(gap+ledge, step, dirt=.45), Ring(gap+ledge, top-bevel, rub=.5, dirt=.1),
            Ring(gap+ledge+bevel, top, rim, rub=1.), Ring(gap+ledge+bevel+wide, top)]


def lean(chart, u0, u1, h0, h1):
    """The same chart lifted by h0 at u0 and by h1 at u1: for plates that overlap like scales."""
    def at(a, b):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
        p, n, _, _ = chart.frame(np.stack((a, b), -1).reshape(-1, 2))
        h = h0+(h1-h0)*np.clip((a.reshape(-1)-u0)/(u1-u0), -.3, 1.3)
        return (p+n*h[:, None]).reshape(*a.shape, 3)
    return Surface(at, chart.step, chart.side)


def ribbed(chart, skin, u0, u1, v0, v1, paint, *, pitch=.10, high=.035, foot=-.01, along=True, share=.62):
    """A field of flat ribs with sloping sides. along: they run in the direction of the second coordinate."""
    a0, a1, b0, b1 = (u0, u1, v0, v1) if along else (v0, v1, u0, u1)
    m = chart.metric(np.array(((u0+u1)/2., (v0+v1)/2.)))
    unit_ = abs(m[0, 0]) if along else np.linalg.norm(m[:, 1])
    n = max(1, int(round(abs(a1-a0)*unit_/pitch)))
    w = abs(a1-a0)*unit_/n*share/2.
    for k in range(n):
        a = a0+(a1-a0)*(k+.5)/n
        line = [(a, b0), (a, b1)] if along else [(b0, a), (b1, a)]
        bar(chart, skin, line, [(-w, foot), (w, foot), (w-.45*high, high-.003), (w-.45*high-.004, high), (-w+.45*high+.004, high), (-w+.45*high, high-.003)], paint, fine=.08, rub=.35, dirt=.1)


def halves(outline, p, d):
    """A convex outline cut in two by the line through p along d."""
    q, p, d = np.asarray(outline, float), np.asarray(p, float), np.asarray(d, float)
    side = (q-p)@np.array((-d[1], d[0]))
    out = ([], [])
    for i in range(len(q)):
        j = (i+1) % len(q)
        for n, sign in enumerate((1., -1.)):
            if side[i]*sign >= -1.e-9:
                out[n].append(q[i])
        if side[i]*side[j] < -1.e-12:
            c = q[i]+(q[j]-q[i])*side[i]/(side[i]-side[j])
            out[0].append(c)
            out[1].append(c)
    return [np.array(o) for o in out if len(o) > 2 and abs(_area(np.array(o))) > 1.e-3]


def field(chart, skin, outline, cuts, paint, *, high=0., up=.007, margin=.055, gap=.011, only=None, screws=True):
    """The face of a plate made of sheets: each stands a little proud, with a real gap to the next, and has its own shade."""
    q = np.asarray(outline, float)
    q = q if _area(q) > 0. else q[::-1]
    m = chart.metric(q.mean(0))
    back = np.linalg.inv(m).T
    parts = [inset(q@m.T, margin)@back]
    for p, d in cuts:
        parts = [h for part in parts for h in halves(part, p, d)]
    for n, part in enumerate(parts):
        if only is not None and n not in only:
            continue
        relief(chart, skin, part, [Ring(gap/2., high-.004, dirt=.9), Ring(gap/2., high+up-.004, rub=.45, dirt=.2), Ring(gap/2.+.004, high+up, rub=.8), Ring(gap/2.+.03, high+up)], paint)
        if screws:
            flush(chart, skin, corners(part, .035, chart), high+up, .0055)


def joints(chart, skin, path, every, wide, high, paint="Graphite", long=.085, start=None):
    """Clamps over a rail, evenly along its straight runs."""
    line = np.asarray(path, float)
    m = chart.metric(line.mean(0))
    for a, b in zip(line[:-1], line[1:]):
        d = m@(b-a)
        reach = np.linalg.norm(d)
        n = int(reach//every)
        for i in range(n):
            c = a+(b-a)*(i+.5)/n
            q = rect(-long/2., long/2., -wide/2., wide/2., .018)
            turn = math.atan2(d[1], d[0])
            r = np.array([(math.cos(turn), -math.sin(turn)), (math.sin(turn), math.cos(turn))])
            relief(chart, skin, (q@r.T)@np.linalg.inv(m).T+c, low(high, -.01, .007), paint, shade=False)


# Machines: parts that stand free ----------------------------------------------------------------------------------------

def prism(skin, o, x, y, outline, thick, paint, bevel=.008, holes=(), rub=.8):
    """A milled plate, `thick` deep and centred on o, with the outline in the plane of x and y; both faces broken all round.

    holes: (outline, paint of the walls), right through."""
    o, x, y = np.asarray(o, float), unit(x), unit(y)
    h = thick/2.
    for sign in (1., -1.):
        c = plane(o, x*sign, y)
        q = np.asarray(outline, float)*(sign, 1.)
        cut = [(np.asarray(line, float)*(sign, 1.), [Ring(0., h, rub=.7), Ring(min(bevel, .004), h-min(bevel, .004), rub=.5), Ring(min(bevel, .004), -.0005, tone, dirt=.7)], None) for line, tone in holes]
        relief(c, skin, q, [Ring(0., -.0005, dirt=.2), Ring(0., h-bevel, rub=.5), Ring(bevel, h, rub=rub), Ring(bevel+.015, h)], paint, cut, shade=sign > 0.)


def hose(skin, points, r, paint="Seal", bend=.05, end="Steel"):
    """A flexible line with a crimped sleeve and a nut at either end."""
    line = soft_line(points, bend, .015)
    tube(skin, line, r, paint, 12, .1, .3)
    for a, b in ((line[0], line[1]), (line[-1], line[-2])):
        lathe(skin, a, b-a, [(0., 0.), (1.5*r, 0.), (1.7*r, .3*r), (1.7*r, 1.6*r), (1.35*r, 1.8*r), (1.35*r, 4.*r), (1.1*r, 4.3*r)], end, 6, .6, .3)


def service(chart, skin, at, size, high, paint="Slate", cover="Stone", turn=0.):
    """A small door for the ground crew: a frame let into the plate, the cover in it, hinge on one side, two quarter-turn locks."""
    a, b = size[0]/2., size[1]/2.
    spot = lambda q: turned(np.asarray(q, float)+at, turn, at) if turn else np.asarray(q, float)+at
    cut = min(size)*.18
    relief(chart, skin, spot(rect(-a, a, -b, b, cut)), low(high+.006, high-.02, .003), paint, [(spot(rect(-a+.018, a-.018, -b+.018, b-.018, cut*.8)), sunk(high+.006, high-.004, .002), "Seal")], shade=False)
    relief(chart, skin, spot(rect(-a+.022, a-.022, -b+.022, b-.022, cut*.75)), low(high+.004, high-.006, .002), cover)
    flush(chart, skin, spot([(a-.045, -b*.5), (a-.045, b*.5)]), high+.004, .010, "Steel")
    for k in (-1., 1.):
        block(chart, skin, spot([(-a+.020, k*b*.45)])[0], (.022, .040), "Gun", foot=high, top=high+.012, turn=turn, bevel=.002)
