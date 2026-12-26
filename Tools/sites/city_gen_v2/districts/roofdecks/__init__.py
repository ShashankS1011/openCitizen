"""Whole roofs for buildings whose tops were bare sheets: paving and planting on every level that is open to the sky, with things people put there.

One part per building type and variant, laid out on the levels measured from the building's own mesh. Variant "x" has the ground cover only, for
roofs where the city already keeps something of its own.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
from pathlib import Path
import pickle
import tempfile

import numpy as np
import shapely as s

from ...quarters.wards import unit
from ..offices import BRONZE, CHALK, CONCRETE, DECK_MATT, GLASS, LEAF, LIGHT, LIMESTONE, PLASTER, SAND, SLATE, TEAK, TITAN, TRIM, bush, panels, rail
from ..rooflife import BUILDERS, SIZES, layout

PREFIX = "ub49_rooflife_deck_"
# short name, manner, rail along open edges, lowest level that counts as a roof
HOSTS = {
    "cdi3_hillside_terrace_townhomes_24m": ("hillside", "home", True, 7.),
    "cdi2_cantilever_research_lab_32m": ("lab", "good", True, 20.),
    "cdi_civic_library_pavilion_32m": ("library", "good", False, 15.),
    "cdi3_harbor_maritime_guildhouse_28m": ("harbour", "work", False, 10.),
    "cdi_stepped_terrace_apartments_32m": ("stepped", "home", True, 15.),
    "st2_trade_guildhall_32m": ("guild", "good", False, 15.),
    "cg1_sorting_warehouse_interior_44m": ("sorting", "work", False, 12.),
    "cdi2_artdeco_residential_crescent_32m": ("crescent", "good", False, 20.),
    "st2_arcade_townhouse_narrow_12m": ("narrow", "home", False, 7.),
    "st2_arcade_townhouse_wide_20m": ("wide", "home", False, 10.),
}
COVER = {                                               # what the fields of a roof are laid with, by manner
    "home": ((TEAK, SAND, PLASTER, LEAF), (LIMESTONE, TEAK, LEAF, CONCRETE), (SAND, CONCRETE, TEAK, LIMESTONE)),
    "good": ((LEAF, LIMESTONE, SAND, LEAF), (LIMESTONE, LEAF, TEAK, LEAF), (SAND, LEAF, LIMESTONE, CONCRETE)),
    "work": ((CONCRETE, DECK_MATT, SAND, CONCRETE), (DECK_MATT, CONCRETE, TRIM, SAND), (CONCRETE, SAND, DECK_MATT, SLATE)),
}
SETS = {
    "home": (("washing", "beds", "corner", "tank"), ("garden", "pergola", "stores", "washing"), ("greenhouse", "corner", "beds", "plant")),
    "good": (("garden", "pergola", "skylights", "corner", "beds", "plant"), ("greenhouse", "beds", "pergola", "skylights", "garden", "plant"), ("pergola", "garden", "beds", "corner", "skylights", "tank")),
    "work": (("plant", "tank", "stores", "mast"), ("skylights", "plant", "stores", "corner"), ("tank", "skylights", "plant", "stores")),
}
VARIANTS = "abcx"


@lru_cache(None)
def levels(key, folders):
    """(height, whole slab, part open to the sky) of every roof level of at least 14 square metres."""
    from .. import casings
    from ...walkin_survey import read_triangles
    raw = casings.carrier(key, folders).read_bytes(); low = HOSTS[key][3]; kept = Path(tempfile.gettempdir())/f"roof_{hashlib.sha256(raw).hexdigest()[:16]}_{low:.0f}_2.pickle"
    if kept.exists(): return pickle.loads(kept.read_bytes())        # half a minute for the finest meshes
    t = read_triangles(raw)
    up = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); z = t[:, :, 2]; top = z.max(1)
    flat = (np.ptp(z, axis=1) < .002) & (up[:, 2] > .01) & (top > low); high = np.round(top, 2); out = []
    for h in np.unique(high[flat])[::-1]:
        take = flat & (high == h)
        if up[take, 2].sum() < 28.: continue
        slab = s.union_all(s.polygons(t[take][:, :, :2]), grid_size=.002)
        over = t[top > h+.05][:, :, :2]
        if len(over):
            lo, hi = over.min(1)-.12, over.max(1)+.12; x0, y0, x1, y1 = slab.bounds
            near = (lo[:, 0] < x1) & (hi[:, 0] > x0) & (lo[:, 1] < y1) & (hi[:, 1] > y0)
            big = near & (np.maximum(*(hi-lo).T) > 3.)
            cover = [s.convex_hull(s.multipoints(over[big]+np.array([[0, 0], [0, .003], [.003, 0]]))).tolist() if big.any() else [], s.box(*np.unique(np.hstack([lo, hi])[near & ~big].round(2), axis=0).T).tolist() if (near & ~big).any() else []]
            clear = slab.difference(s.union_all([c.buffer(.08) for part in cover for c in part], grid_size=.002))
        else: clear = slab
        for p in s.get_parts(clear):
            whole = p.buffer(-.55, join_style="mitre")
            if p.geom_type == "Polygon" and p.area >= 14. and not whole.is_empty and whole.area > 5.: out.append((float(h), slab, p))
    kept.write_bytes(pickle.dumps(tuple(out)))
    return tuple(out)


def rooms(x0, y0, x1, y1, seed, n=0):
    """The roof as fields: halves of halves, never thinner than two metres."""
    w, d = x1-x0, y1-y0; u = unit(seed, f"cut{n}")
    if max(w, d) < 4.6 or (max(w, d) < 8. and u < .3) or n > 60: return [(x0, y0, x1, y1)]
    c = .36+.28*unit(seed, f"at{n}")
    if w > d: m = x0+w*c; a, b = (x0, y0, m, y1), (m, y0, x1, y1)
    else: m = y0+d*c; a, b = (x0, y0, x1, m), (x0, m, x1, y1)
    return rooms(*a, seed, 2*n+1)+rooms(*b, seed, 2*n+2)


def cover(m, clear, z, mats, seed, manner):
    """Slabs, boards or planting in each field, with a path of plain slabs left between them."""
    field = clear.buffer(-.32, join_style="mitre")
    for i, (x0, y0, x1, y1) in enumerate(rooms(*field.bounds, seed)):
        mat = mats[int(unit(seed, f"mat{i}")*len(mats))]; area = s.intersection(field, s.box(x0+.22, y0+.22, x1-.22, y1-.22))
        for part in s.get_parts(area):
            if part.geom_type != "Polygon" or part.area < 1.2 or part.buffer(-.5).is_empty: continue      # no slivers
            a0, b0, a1, b1 = part.bounds; along = (a1-a0) >= (b1-b0)
            if mat == LEAF:                             # a planted field: kerb, soil, low mounds
                h = .16; ring = list(part.exterior.coords)[:-1]
                m.band([(x, y, z) for x, y in ring], [(x, y, z+h) for x, y in ring], LIMESTONE)
                for t in s.get_parts(s.constrained_delaunay_triangles(part)) if hasattr(s, "constrained_delaunay_triangles") else (): m.face([(x, y, z+h) for x, y in list(s.geometry.polygon.orient(t).exterior.coords)[:3]], LEAF)
                rng = np.random.default_rng([seed, i])
                for k in range(int(part.area/2.6)):
                    x, y = rng.uniform(a0+.4, max(a0+.41, a1-.4)), rng.uniform(b0+.4, max(b0+.41, b1-.4))
                    if part.buffer(-.35).contains(s.Point(x, y)): bush(m, x, y, z+h-.05, .28+.3*rng.random(), int(1000*seed+100*i+k) % 90000)
                continue
            wide, long, h = (.22, 3.1, .07) if mat == TEAK else (1.18, 1.18, .05); n = int(np.ceil((b1-b0 if along else a1-a0)/wide)); q = int(np.ceil((a1-a0 if along else b1-b0)/long))
            for r in range(n):
                for c in range(q):
                    o = (r % 2)*long*.5 if mat == TEAK else 0.; u0, u1 = max(0, c*long-o), min((a1-a0) if along else (b1-b0), (c+1)*long-o); v0, v1 = r*wide, min((r+1)*wide, (b1-b0) if along else (a1-a0))
                    if u1-u0 < .12 or v1-v0 < .06: continue
                    e = s.box(a0+u0, b0+v0, a0+u1, b0+v1) if along else s.box(a0+v0, b0+u0, a0+v1, b0+u1)
                    if not part.buffer(.01).contains(e):              # cut the piece to the edge where the rest is still a plain rectangle
                        e = s.intersection(part, e)
                        if e.geom_type != "Polygon" or e.area < .06 or e.area < .96*s.box(*e.bounds).area: continue
                    x2, y2, x3, y3 = e.bounds; g = .012; f = [(x2+g, y2+g), (x3-g, y2+g), (x3-g, y3-g), (x2+g, y3-g)]
                    m.band([(x, y, z) for x, y in f], [(x, y, z+h) for x, y in f], mat); m.face([(x, y, z+h) for x, y in f], mat)


RIDGES = ((-12.9, -9.8, 9.8, 12.9), (-9.8, 9.8), (-9.8, 9.8, 12.9), ())     # between the old plant at the ends and the old skylights in the middle


def hall(m, clear, z, v, boxes):
    """The roof of a large works hall: long glass ridges over the floor and a walkway beside them."""
    x0, y0, x1, y1 = clear.bounds; lane = x0+1.5 if v % 2 else x1-1.5; u0, u1 = (lane+1.6, x1-1.6) if lane < 0 else (x0+1.6, lane-1.6)
    for k in range(int((y1-y0-14.)/1.25)): m.box(lane, y0+7.6+k*1.25, z+.05, 1.3, 1.17, .06, DECK_MATT)
    for y in RIDGES[v]:
        w, h = 1.25, 1.35
        if not clear.contains(s.box(u0, y-w, u1, y+w)): continue
        m.box((u0+u1)/2, y, z+.2, u1-u0+.2, 2*w+.2, .4, TITAN)                          # kerb, two panes, gables and bars
        for q in (-1, 1):
            f = [(u0, y+q*w, z+.4), (u1, y+q*w, z+.4), (u1, y, z+.4+h), (u0, y, z+.4+h)]; m.face(f if q < 0 else f[::-1], GLASS)
            for x in np.linspace(u0, u1, round((u1-u0)/1.5)+1): m.beam((x, y+q*(w+.02), z+.42), (x, y+q*.02, z+.44+h), .035, BRONZE if v == 1 else TITAN)
        for x, q in ((u0, 1), (u1, -1)): f = [(x, y+w, z+.4), (x, y-w, z+.4), (x, y, z+.4+h)]; m.face(f if q > 0 else f[::-1], LIGHT)
        m.beam((u0, y, z+.45+h), (u1, y, z+.45+h), .06, TITAN); boxes.append((u0, y-w, u1, y+w, z+.1, z+.5+h))


def build(m, key, variant, folders):
    """Returns the boxes of everything taller than the cover: (x0, y0, x1, y1, z0, z1)."""
    short, manner, railing, _ = HOSTS[key]; v = "abcx".index(variant); boxes = []; seed = 700+37*v+sum(map(ord, short))
    for i, (z, slab, clear) in enumerate(levels(key, folders)):
        if big := manner == "work" and clear.area > 600.: hall(m, clear, z, v, boxes)
        else: cover(m, clear, z, COVER[manner][v % 3], seed+11*i, manner)
        if railing:
            for ring in s.get_parts(slab):
                p = np.array(s.geometry.polygon.orient(s.simplify(ring, .03)).exterior.coords[:-1])
                if ring.area < 14.: continue
                for a, b in zip(p, np.roll(p, -1, 0)):  # only where nothing stands higher along the edge
                    L = float(np.hypot(*(b-a)));
                    if L < 1.2: continue
                    t = (b-a)/L; nrm = np.array([t[1], -t[0]]); mid = s.LineString([a-nrm*.3+t*.4, b-nrm*.3-t*.4])
                    if s.intersection(clear, mid).length < .7*mid.length: continue
                    c, d = a-nrm*.12, b-nrm*.12; k = max(1, round(L/1.8))
                    for h, r in ((1.05, .05), (.72, .025), (.42, .025)): m.beam((*c, z+h), (*d, z+h), r, TITAN)
                    for j in range(k+1): q = c+(d-c)*j/k; m.box(*q, z+.52, .05, .05, 1.04, TITAN)
        q = clear.buffer(-.6); q = (clear if q.is_empty else q).representative_point(); m.box(q.x, q.y, z+.02, .6, .6, .04, LIMESTONE, solid=True)   # every roof part has a collision shape
        if variant == "x" or big: continue
        roles = SETS[manner][v]; roles = roles[i % 2:]+roles[:i % 2]; roles = roles if clear.area > 150 else roles[:3 if clear.area > 60 else 2]
        roof = layout.Roof(key, seed+i, (0, 0, 0, 0), z, clear, clear)
        for role, x, y, turn in layout.pack(roof, roles, seed+i):
            BUILDERS[role](m.moved(x, y, z+.05, turn)); w, d, h = SIZES[role]; a, b = (w, d) if turn % 180 == 0 else (d, w); boxes.append((x-a/2, y-b/2, x+a/2, y+b/2, z+.1, z+h))
        if manner != "home" and clear.area > 150:
            x0, y0, x1, y1 = clear.bounds; used = s.union_all([s.box(*b[:4]) for b in boxes if b[4] < z+.2 and b[4] > z]) if boxes else s.Polygon()
            for y in np.arange(y0+2.4, y1-2.4, 2.9):
                for x in np.arange(x0+3.4, x1-3.4, 5.6):
                    e = s.box(x-2.6, y-1.2, x+2.6, y+1.2)
                    if unit(seed, f"pv{x:.1f}{y:.1f}") < .34 and clear.contains(e.buffer(.3)) and not used.intersects(e.buffer(.5)): panels(m, z+.05, x, y, 1, 3); boxes.append((*e.bounds, z+.1, z+1.4))
    return boxes
