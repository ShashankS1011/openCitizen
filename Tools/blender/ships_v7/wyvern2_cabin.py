"""The second Wyvern's rooms: calm padded walls, one ceiling with two light strips, a plain deck, and a lining without a gap.

The machinery, bulkheads, bunk, cargo grids and junction boxes of the first ship stay where the game knows them; this is what
stands around them. Every face looks into the room, for the game draws only the front of a face. Metres, +X forward, +Y port, +Z up.
"""
from __future__ import annotations

import numpy as np

import wyvern2_hull as hull
from shrike_hull import skin_box
from shrike_skin import Skin

X, Y, Z = np.eye(3)
GONE = ("wyv7_wall_", "wyv7_ceil_", "wyv7_floor_eng_", "wyv7_cond_", "wyv7_pilot_overhead")

HOLD, HAB, LOCK = (-4.86, -.98), (-.56, 4.52), (-6.90, -4.78)
# side (1 port), from, to, how high, how deep: where something stands in the wall
NICHES = ((1., -.52, 4.50, 1.90, 1.95), (-1., -4.54, -3.16, 1.90, 1.95), (-1., -2.86, -1.64, 1.90, 1.97), (-1., 1.44, 3.60, 2.24, 2.02), (-1., 3.60, 4.52, 1.90, 1.95))
DESK = 1.32          # the wall behind the desk stands further out than elsewhere
WALL = 1.26
EAVE, CEILING, STRIP = (.98, 2.30), 2.42, (.80, .64)


def _quad(skin, paint, p, towards):
    p = np.asarray(p, float)
    skin.flat(paint, [(p[0], p[1], p[2]), (p[0], p[2], p[3])], np.tile(np.asarray(towards, float), (2, 1)))


def plate(skin, p, towards, paint, gap=.004, edge=.006, proud=.012, back="Seal"):
    """A bevelled plate on a flat four-cornered field, with a dark joint around it."""
    p = np.asarray(p, float)
    n = np.cross(p[1]-p[0], p[3]-p[0])
    n = n/np.linalg.norm(n)
    n = n if np.dot(n, towards) > 0. else -n
    _quad(skin, back, p, n)
    u, v = p[1]-p[0], p[3]-p[0]
    long, wide = np.linalg.norm(u), np.linalg.norm(v)

    def field(by, lift):
        a, b = by/long, by/wide
        mix = lambda s, t: (p[0]*(1.-s)+p[1]*s)*(1.-t)+(p[3]*(1.-s)+p[2]*s)*t
        return np.array([mix(a, b), mix(1.-a, b), mix(1.-a, 1.-b), mix(a, 1.-b)])+n*lift
    low, mid, top = field(gap, 0.), field(gap, proud-edge), field(gap+edge, proud)
    middle = top.mean(0)
    for a, b in ((low, mid), (mid, top)):
        for i in range(4):
            j = (i+1) % 4
            _quad(skin, paint, (a[i], a[j], b[j], b[i]), (a[i]+b[j])/2.-middle+n*edge)
    _quad(skin, paint, top, n)


def _row(skin, x0, x1, a, b, paint, towards, pitch=1.24, **kw):
    """Plates between two lines (y, z) that run along the ship."""
    n = max(1, round((x1-x0)/pitch))
    for i in range(n):
        s, e = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n
        plate(skin, ((s, *a), (e, *a), (e, *b), (s, *b)), towards, paint, **kw)


def _standing(skin, side, x0, x1, w):
    """A wall people pass close by: kick strip, dark dado, rail, padding."""
    into = (0., -side, 0.)
    _quad(skin, "Carbon", ((x0, side*w, -.02), (x1, side*w, -.02), (x1, side*w, .13), (x0, side*w, .13)), into)
    _row(skin, x0, x1, (side*w, .13), (side*w, .96), "Slate", into)
    _row(skin, x0, x1, (side*w, 1.02), (side*w, 1.90), "Pad", into, edge=.016, proud=.026)
    _quad(skin, "Seal", ((x0, side*w, .96), (x1, side*w, .96), (x1, side*w, 1.02), (x0, side*w, 1.02)), into)
    if x1-x0 > .3:
        skin_box(skin, ((x0+x1)/2., side*(w-.012), .99), (x1-x0-.05, .024, .022), "Straw")


def _niche(skin, side, x0, x1, high, deep):
    """A dark recess, shut on five sides."""
    a, b = side*(1.10 if high < 2. else .97), side*deep
    _quad(skin, "Liner", ((x0, b, -.02), (x1, b, -.02), (x1, b, high), (x0, b, high)), (0., -side, 0.))
    _quad(skin, "Carbon", ((x0, a, high), (x1, a, high), (x1, b, high), (x0, b, high)), (0., 0., -1.))
    _quad(skin, "Carbon", ((x0, a, -.004), (x1, a, -.004), (x1, b, -.004), (x0, b, -.004)), (0., 0., 1.))
    for x, way in ((x0, 1.), (x1, -1.)):
        for turn in (way, -way):
            _quad(skin, "Liner", ((x+.006*turn, a, -.02), (x+.006*turn, b, -.02), (x+.006*turn, b, high+.02), (x+.006*turn, a, high+.02)), (turn, 0., 0.))


def _overhead(skin, x0, x1):
    for side in (1., -1.):
        # The slope over the lockers, lower where nothing taller stands under it.
        cuts = sorted({x0, x1, *(x for s, a, b, high, _ in NICHES if s == side and high > 2. for x in (a, b) if x0 < x < x1)})
        for a, b in zip(cuts, cuts[1:]):
            tall = next((n[3] for n in NICHES if n[0] == side and n[3] > 2. and n[1] < (a+b)/2. < n[2]), 1.90)
            y = 1.26+(EAVE[0]-1.26)*(tall-1.90)/(EAVE[1]-1.90)
            _row(skin, a, b, (side*y, tall), (side*EAVE[0], EAVE[1]), "Pad" if tall < 2. else "Slate", (0., -side, -1.))
            if tall < 2.:
                _quad(skin, "Seal", ((a, side*1.40, tall), (b, side*1.40, tall), (b, side*1.24, tall), (a, side*1.24, tall)), (0., 0., -1.))
        _row(skin, x0, x1, (side*EAVE[0], EAVE[1]), (side*STRIP[0], CEILING), "Slate", (0., -side*.5, -1.))
        # The lamp: an even strip set into a dark channel, broken only at the frames.
        o, i = side*STRIP[0], side*STRIP[1]
        _quad(skin, "Seal", ((x0, o, CEILING+.03), (x1, o, CEILING+.03), (x1, i, CEILING+.03), (x0, i, CEILING+.03)), (0., 0., -1.))
        for y, way in ((o, -side), (i, side)):
            _quad(skin, "Seal", ((x0, y, CEILING), (x1, y, CEILING), (x1, y, CEILING+.03), (x0, y, CEILING+.03)), (0., way, 0.))
        n = max(1, round((x1-x0)/1.24))
        for k in range(n):
            s, e = x0+(x1-x0)*k/n+.05, x0+(x1-x0)*(k+1)/n-.05
            skin_box(skin, ((s+e)/2., (o+i)/2., CEILING+.022), (e-s, .085, .014), "Lamp")
    _row(skin, x0, x1, (STRIP[1], CEILING), (0., CEILING), "Liner", (0., 0., -1.))
    _row(skin, x0, x1, (0., CEILING), (-STRIP[1], CEILING), "Liner", (0., 0., -1.))


def _room(skin, x0, x1, w, walls=None):
    for side in (1., -1.):
        taken = sorted((n[1], n[2]) for n in NICHES if n[0] == side and n[1] < x1 and n[2] > x0)
        at = x0
        for a, b in (*taken, (x1, x1)):
            if a-at > .02:
                _standing(skin, side, at, a, (walls or {}).get(side, w))
            at = max(at, b)
        for x in {v for pair in taken for v in pair if x0+.05 < v < x1-.05}:
            skin_box(skin, (x, side*1.262, .95), (.05, .07, 1.90), "Graphite")
    _overhead(skin, x0, x1)


def _deck(skin):
    up = (0., 0., 1.)
    for a, b, paint in ((.48, -.48, "Slate"), (1.30, .50, "Carbon"), (-.50, -1.30, "Carbon")):
        _row(skin, HAB[0], 4.98, (a, -.012), (b, -.012), paint, up, pitch=1.10, edge=.003, proud=.010)
    for y in (.49, -.49):
        _quad(skin, "Seal", ((HAB[0], y-.01, -.008), (4.98, y-.01, -.008), (4.98, y+.01, -.008), (HAB[0], y+.01, -.008)), up)
    if not WHOLE:
        return
    for side in (1., -1.):
        _quad(skin, "Carbon", ((HOLD[0], side*.96, -.004), (HOLD[1]+.5, side*.96, -.004), (HOLD[1]+.5, side*1.34, -.004), (HOLD[0], side*1.34, -.004)), up)
    _quad(skin, "Seal", ((LOCK[0], -1.36, -.17), (HAB[0], -1.36, -.17), (HAB[0], 1.36, -.17), (LOCK[0], 1.36, -.17)), up)


def _lock(skin):
    """Behind the airlock's own fittings."""
    x0, x1, w, top = *LOCK, 1.37, 2.60
    for side in (1., -1.):
        _quad(skin, "Slate", ((x0, side*w, -.18), (x1, side*w, -.18), (x1, side*w, top), (x0, side*w, top)), (0., -side, 0.))
    _quad(skin, "Slate", ((x0, -w, top), (x1, -w, top), (x1, w, top), (x0, w, top)), (0., 0., -1.))
    # and round the opening into the hold
    for side in (1., -1.):
        _quad(skin, "Slate", ((x1-.02, side*1.22, -.18), (x1-.02, side*w, -.18), (x1-.02, side*w, top), (x1-.02, side*1.22, top)), (-1., 0., 0.))
    _quad(skin, "Slate", ((x1-.02, -w, 2.34), (x1-.02, w, 2.34), (x1-.02, w, top), (x1-.02, -w, top)), (-1., 0., 0.))


def _inner(x, s, by=.05):
    """Points of the hull drawn in by that much, port half: (x, y, z), and the way out."""
    body = hull.HULL_AT.port
    p, n, _, _ = body.frame(np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float)), -1).reshape(-1, 2))
    return p-n*by, n


def _flight_deck(skin):
    """Lining from the bulkhead to under the coaming, a floor, and the wall about the door."""
    half = Skin()

    def shell(xs, ss, paint, by=.05):
        A, B = np.meshgrid(xs, ss, indexing="ij")
        p, n = _inner(A.ravel(), B.ravel(), by)
        p, n = p.reshape(*A.shape, 3), -n.reshape(*A.shape, 3)
        for v in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))):
            pick = lambda q: np.stack([q[i:q.shape[0]-1+i, j:q.shape[1]-1+j].reshape(-1, 3) for i, j in v], 1)
            half.tris(paint, pick(p), pick(n))
    shell(np.linspace(4.96, 9.40, 26), np.linspace(0., 2.94, 22), "Carbon")
    shell(np.linspace(7.20, 9.40, 14), np.linspace(2.60, 2.995, 8), "Carbon", .022)
    shell(np.linspace(4.42, 5.32, 8), np.linspace(2.70, 5., 24), "Slate", .15)
    # Wall about the door: from the bulkhead's edge to the lining.
    s = np.linspace(0., 4.9999, 41)
    out, _ = _inner(np.full_like(s, 5.0), s, .03)
    out[:, 0] = 5.0
    c, w, h0, h1 = np.array((5.0, 0., 1.20)), 1.12, 0., 2.34
    d = out-c
    reach = np.minimum(w/np.maximum(np.abs(d[:, 1]), 1.e-9), np.where(d[:, 2] > 0., (h1-c[2])/np.maximum(d[:, 2], 1.e-9), (c[2]-h0)/np.maximum(-d[:, 2], 1.e-9)))
    near = c+d*np.minimum(reach, 1.)[:, None]
    for i in range(len(s)-1):
        _quad(half, "Pad" if near[i, 2] > .9 else "Slate", (near[i], out[i], out[i+1], near[i+1]), X)
    # The bulkhead's own corners are cut away; the wall closes them.
    half.flat("Pad", [((4.999, .86, 2.345), (4.999, 1.125, 2.345), (4.999, 1.125, 2.00))], X[None])
    skin.add(half).add(half.mirrored())
    # The floor, out to the lining at its own height.
    xs = np.linspace(4.96, 8.60, 15)
    edge = []
    for x in xs:
        q, _ = _inner(np.full(120, x), np.linspace(.2, 2.9, 120), .045)
        edge.append(np.interp(0., q[:, 2], np.abs(q[:, 1])))
    for a, b, u, v in zip(xs, xs[1:], edge, edge[1:]):
        _quad(skin, "Carbon", ((a, -u, -.006), (b, -v, -.006), (b, v, -.006), (a, u, -.006)), Z)


# The armoured ship brings its own hold, lock and cabin (wyvern3_hold.py, wyvern3_cabin.py); deck and flight deck are these.
WHOLE = True


def build():
    skin = Skin()
    if WHOLE:
        _lock(skin)
        _room(skin, *HOLD, WALL)
        _room(skin, *HAB, WALL, {-1.: DESK})
        for niche in NICHES:
            _niche(skin, *niche)
    _deck(skin)
    _flight_deck(skin)
    skin.add(sides())
    return skin


def strip(doc):
    """Take the first ship's walls, ceilings, decks and pipes out."""
    gone = 0
    for node in doc.doc["nodes"]:
        if "mesh" in node and node.get("name", "").startswith(GONE):
            node.pop("mesh")
            gone += 1
    if gone != 18:
        raise ValueError(f"{gone} of 18 pieces of the old rooms found")


def fit(mesh):
    """The later fittings of the first cockpit under the new canopy: no captions where the overhead panel hung, sills inside the glass."""
    s = np.linspace(0., 4.9999, 121)
    lines = {}

    def room(x, z):
        k = round(x*20.)
        if k not in lines:
            c = hull.HULL_AT.section(np.full_like(s, k/20.), s)[1]
            up = c[np.argmax(c[:, 0]):]
            lines[k] = up[:, 1], up[:, 0]
        return float(np.interp(z, *lines[k]))-.035
    for paint, faces in mesh.groups.items():
        kept, number = [], {}
        for old, face in enumerate(faces):
            p = np.array(face, float)
            if (np.abs(p[:, 1]) < .45).all() and (p[:, 2] > 1.95).all() and (p[:, 0] > 6.1).all():
                continue
            for q in p:
                if 6.2 < q[0] < 9.2 and q[2] > .84:
                    q[1] = np.clip(q[1], -room(q[0], q[2]), room(q[0], q[2]))
            number[old] = len(kept)
            kept.append(p)
        mesh.groups[paint] = kept
        mesh.round[paint] = {number[k] for k in mesh.round[paint] if k in number}


# Beside the seats: x, how far out the wall stands, how high the sill lies (as before, for the swing of chair and desk).
SILL = np.array(((5.00, 1.276, 1.037), (5.82, 1.266, 1.037), (6.674, 1.256, 1.003), (7.431, 1.086, .851)))


# The light line below the sills: its paint and how high it is. The armoured ship has a dim, thin one.
GLOW = "Lamp", .012


def sides():
    """One padded wall under one plain sill on either side, a light line below its lip, and a post for the navigator's lamp."""
    half = Skin()
    way = np.array((0., -1., 0.))
    cuts = np.array((5.00, 5.82, 6.674, 7.431))
    y, h = (np.interp(cuts, SILL[:, 0], SILL[:, k]) for k in (1, 2))
    s = np.linspace(0., 4.9999, 161)
    out = []
    for x, z in zip(cuts, h):
        c = hull.HULL_AT.section(np.full_like(s, x), s)[1]
        k = int(np.argmax(c[:, 0]))
        out.append(float(np.interp(z, c[k:, 1], c[k:, 0]))-.04)
    for i in range(len(cuts)-1):
        a, b = cuts[i], cuts[i+1]
        at = lambda k, d, z: (cuts[k], y[k]+d, z)
        band = lambda d0, z0, d1, z1: (at(i, d0, z0(h[i])), at(i+1, d0, z0(h[i+1])), at(i+1, d1, z1(h[i+1])), at(i, d1, z1(h[i])))
        _quad(half, "Carbon", band(.05, lambda _: -.01, .05, lambda _: .12), way)
        plate(half, band(.05, lambda _: .12, .03, lambda t: t*.46), way, "Slate")
        if WHOLE:
            plate(half, band(.03, lambda t: t*.46, .015, lambda t: t-.150), way, "Pad", edge=.016, proud=.026)
        _quad(half, "Seal", band(.045, lambda t: t-.150, .045, lambda t: t-.062), way)
        _quad(half, "Seal", band(.045, lambda t: t-.062, -.012, lambda t: t-.062), -Z)
        _quad(half, GLOW[0], band(.040, lambda t: t-.070-GLOW[1], .040, lambda t: t-.070), way)
        # The sill: a rounded lip and a flat top out to the glass.
        for (d0, z0), (d1, z1), n in (((-.012, -.062), (-.012, -.020), (0., -1., 0.)), ((-.012, -.020), (.008, 0.), (0., -1., 1.))):
            _quad(half, "Graphite", band(d0, lambda t, z0=z0: t+z0, d1, lambda t, z1=z1: t+z1), n)
        _quad(half, "Graphite", ((a, y[i]+.008, h[i]), (b, y[i+1]+.008, h[i+1]), (b, out[i+1], h[i+1]), (a, out[i], h[i])), Z)
    x = cuts[0]
    _quad(half, "Slate", ((x, y[0]-.012, -.01), (x, out[0], -.01), (x, out[0], h[0]), (x, y[0]-.012, h[0])), -X)
    x = cuts[-1]
    _quad(half, "Slate", ((x, y[-1]-.012, -.01), (x, out[-1], -.01), (x, out[-1], h[-1]), (x, y[-1]-.012, h[-1])), X)
    # Seen from the seat the far end shows its back, and between sill and glass one looked into the hull's side.
    _quad(half, "Slate", ((x-.001, y[-1]-.012, -.01), (x-.001, out[-1], -.01), (x-.001, out[-1], h[-1]), (x-.001, y[-1]-.012, h[-1])), -X)
    xs = np.linspace(cuts[0], 7.72, 28)
    foot = hull.HULL_AT.section(xs, np.full_like(xs, 3.012))[1]
    low = np.column_stack((xs, np.interp(xs, cuts, out)-.002, np.interp(xs, cuts, h)-.012-.8*np.maximum(xs-cuts[-1], 0.)))
    high = np.column_stack((xs, foot[:, 0]-.033, foot[:, 1]+.012))
    for a, b, c, d in zip(low, low[1:], high[1:], high):
        half.flat("Graphite", ((a, b, c), (a, c, d)), np.tile(-Y+.3*Z, (2, 1)))
    skin = Skin().add(half).add(half.mirrored())
    skin_box(skin, (6.034, 1.475, 1.33), (.052, .050, .62), "Slate")
    skin_box(skin, (6.034, 1.475, 1.045), (.120, .110, .024), "Graphite")
    return skin


def calm(kick):
    """The skirt below the displays with its closed bays and lamps, without breakers, cables and screws."""
    def only_bays(mesh, side):
        whole = type(mesh)()
        kick(whole, side)
        for paint in ("Slate", "Keel", "Carbon", "Lamp"):
            for old, face in enumerate(whole.groups.get(paint, ())):
                p = np.asarray(face, float)
                if np.ptp(p, axis=0).max() > .045 and old not in whole.round[paint]:      # (turned parts are pipes)
                    mesh.groups[paint].append(face)
    return only_bays
