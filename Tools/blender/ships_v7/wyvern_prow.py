"""The Wyvern's nose.

The V7 airframe ran out to a long needle ahead of the canopy, and a first refit only bent that needle into a broad flat
bill. This takes the old nose off at the foot of the glass and builds a new one there: the hood carries the line of
the glass on down, in the same flat facets as the rest of the ship, and ends 1.3 m further on in a blunt, swept-back
front with a recessed sensor strip and a short chin raked under it. The guns sit in the cheeks.

Coordinates are Blender ship metres: +X forward, +Y port, +Z up.
"""
from __future__ import annotations

import copy
from collections import Counter

import numpy as np

if __package__:
    from .wyvern_refit_mesh import Glb, Mesh, norm
else:
    from wyvern_refit_mesh import Glb, Mesh, norm

X, Y, Z = np.eye(3)
CUT = 9.315            # foot of the glass: the old airframe ends here
TIP = 10.62
MUZZLE = (10.74, 1.02, -.105)

# Half sections, from the ridge round the chine to the keel. The first is the airframe's own edge, a hair proud of it.
_SILL = np.array(((9.27, 0., .800), (9.27, .60, .790), (9.27, 1.165, .775), (9.27, 1.682, .602), (9.27, 1.470, .098), (9.27, .945, -.305), (9.27, 0., -.318)))
_WAIST = np.array(((9.98, 0., .405), (9.98, .585, .398), (9.95, 1.055, .372), (9.86, 1.520, .270), (9.86, 1.395, -.075), (9.90, .925, -.372), (9.90, 0., -.390)))
_BROW = np.array(((TIP, 0., .010), (10.605, .520, .012), (10.44, .900, .060), (10.18, 1.300, .108), (10.13, 1.255, -.150), (10.20, .820, -.402), (10.27, 0., -.425)))
RIDGE, HOOD, CHINE, CHEEK, JAW, KEEL = range(6)


def _mirror(p, s):
    return np.asarray(p, dtype=float)*(1., s, 1.)


def facet(k, u, v, s=1., out=0.):
    """A point on one flat of the nose: u from the glass to the brow (0..1), v round the section, out from the skin."""
    a, b = ((_SILL, _WAIST) if u < .5 else (_WAIST, _BROW))
    t = u*2. if u < .5 else u*2.-1.
    ring = a+(b-a)*t
    p = ring[k]+(ring[k+1]-ring[k])*v
    n = np.cross(b[k]-a[k]+b[k+1]-a[k+1], ring[k+1]-ring[k])
    n = norm(n)
    if n[2]*(1. if k < CHEEK else -1. if k > CHEEK else 0.)+n[1]*(1. if k == CHEEK else 0.) < 0.:
        n = -n
    return _mirror(p+n*out, s), _mirror(n, s)


def _panel(m, k, s, u0, u1, v0, v1, paint, *, thick=.026, edge=.007, cut=(.0, .0, .0, .0), seat=.004):
    """An armour plate lying on a flat. cut takes a corner off, as a share of the plate: sill-in, sill-out, brow-out, brow-in."""
    corners = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
    uv = []
    for i, (u, v) in enumerate(corners):
        if cut[i] <= 0.:
            uv.append((u, v))
            continue
        for j in ((i-1) % 4, (i+1) % 4):
            uv.append((u+(corners[j][0]-u)*cut[i], v+(corners[j][1]-v)*cut[i]))
    pts = np.array([facet(k, u, v, s, seat+thick)[0] for u, v in uv])
    n = facet(k, (u0+u1)/2., (v0+v1)/2., s)[1]
    m.plate(pts, n, thick+.012, paint, edge)
    return pts, n


def _shell(m):
    """The dark skin under the plates. Every gap between them shows it."""
    for s in (-1., 1.):
        for a, b in ((_SILL, _WAIST), (_WAIST, _BROW)):
            for k in range(6):
                quad = [_mirror(p, s) for p in (a[k], b[k], b[k+1], a[k+1])]
                mid = np.mean(quad, axis=0)
                m.face(quad, "Seal", mid-np.array((mid[0]-.25, 0., .16)))


def _plating(m, s):
    # Middle of the hood: dark, with louvres at the glass and one long access plate in front of them.
    _panel(m, RIDGE, s, .035, .27, .030, .965, "Slate", cut=(0., .0, .0, .0))
    _panel(m, RIDGE, s, .292, .885, .030, .965, "Slate", thick=.034, cut=(0., .0, .16, .0))
    _panel(m, RIDGE, s, .910, .985, .012, .985, "Keel", thick=.022)
    # A petrol stripe carries the line of the glass frame down to each lamp, with a copper tip.
    _panel(m, HOOD, s, .035, .49, .040, .955, "Wave", thick=.034)
    _panel(m, HOOD, s, .508, .815, .040, .955, "Wave", thick=.034, cut=(.0, .0, .0, .0))
    _panel(m, HOOD, s, .833, .868, .040, .955, "Copper", thick=.030, edge=.004)
    _panel(m, HOOD, s, .888, .980, .040, .955, "Keel", thick=.026)
    # Shoulders, pale, falling away to the chine.
    _panel(m, CHINE, s, .035, .49, .045, .94, "Ceramic", thick=.036, cut=(.0, .0, .0, .0))
    _panel(m, CHINE, s, .508, .815, .045, .94, "Ceramic", thick=.036, cut=(.0, .0, .24, .0))
    _panel(m, CHINE, s, .845, .975, .045, .94, "Keel", thick=.028)
    # Cheeks: a recess for the gun in the dark front half.
    _panel(m, CHEEK, s, .035, .40, .06, .93, "Slate", thick=.030, cut=(.0, .0, .16, .0))
    _panel(m, CHEEK, s, .43, .965, .06, .30, "Keel", thick=.028)
    _panel(m, JAW, s, .035, .36, .05, .95, "Slate", thick=.028, cut=(.0, .0, .14, .0))
    _panel(m, JAW, s, .39, .97, .42, .95, "Keel", thick=.028, cut=(.16, .0, .0, .0))
    _panel(m, KEEL, s, .035, .47, .03, .97, "Keel", thick=.022)
    _panel(m, KEEL, s, .49, .97, .03, .97, "Slate", thick=.022)
    # A small raised service lid on the shoulder, and grey pinstripes inside the petrol.
    _panel(m, CHINE, s, .16, .36, .24, .72, "Slate", thick=.052, cut=(.18, .18, .18, .18))
    for u0, u1 in ((.06, .475), (.522, .80)):
        a, n = facet(HOOD, u0, .115, s, .040)
        b, _ = facet(HOOD, u1, .115, s, .040)
        m.beam(a, b, .012, .006, "Ceramic", n, .002)


def _fittings(m, s):
    def at(k, u, v, out=0.):
        return facet(k, u, v, s, out)
    # Louvres in the slate plate at the foot of the glass: warm air for the canopy.
    for i in range(5):
        u = .085+i*.036
        a, n = at(RIDGE, u, .24, .036)
        b, _ = at(RIDGE, u, .80, .036)
        m.beam(a, b, .017, .020, "Keel", n, .004)
    # Screws and quarter-turn latches along the light plate.
    for u in (.36, .50, .66, .82):
        p, n = at(RIDGE, u, .905, .040)
        m.keeper(p, n, .012)
    for u in (.415, .72):
        a, n = at(RIDGE, u-.018, .50, .043)
        b, _ = at(RIDGE, u+.018, .50, .043)
        m.beam(a, b, .070, .014, "Seal", n, .012)
        a, n = at(RIDGE, u-.010, .50, .050)
        b, _ = at(RIDGE, u+.010, .50, .050)
        m.beam(a, b, .040, .012, "Copper", n, .006)
    for k, u, v in ((HOOD, .10, .12), (HOOD, .10, .88), (HOOD, .46, .90), (CHINE, .10, .14), (CHINE, .10, .84), (CHINE, .45, .14),
                    (HOOD, .54, .90), (HOOD, .78, .90), (CHINE, .54, .14), (CHINE, .54, .84), (CHINE, .45, .84), (CHEEK, .10, .20), (CHEEK, .10, .80), (CHEEK, .34, .20)):
        p, n = at(k, u, v, .040)
        m.keeper(p, n, .012)
    # Running light in the cheek: red to port, green to starboard.
    a, n = at(CHEEK, .09, .47, .036)
    b, _ = at(CHEEK, .335, .47, .036)
    m.beam(a, b, .120, .016, "Seal", n, .02)
    p, n = at(CHINE, .26, .48, .062)
    q, _ = at(CHINE, .30, .48, .062)
    m.beam(p, q, .05, .016, "Copper", n, .008)
    a, n = at(CHEEK, .11, .47, .046)
    b, _ = at(CHEEK, .315, .47, .046)
    m.beam(a, b, .052, .012, "Port" if s > 0 else "Stbd", n, .01)
    # Cooling fins over the gun.
    for i in range(9):
        u = .47+i*.052
        a, n = at(CHEEK, u, .095, .034)
        b, _ = at(CHEEK, u, .265, .034)
        m.beam(a, b, .016, .020, "Slate", n, .004)


def _gun(m, s):
    """A short gun in an open trough along the cheek: a sleeve, the barrel and a slotted brake."""
    x, y, z = MUZZLE
    p = np.array((0., s*y, z))
    m.loft([[p+np.array((f, w*s, h)) for w, h in ((-.13, -.12), (.17, -.12), (.23, -.03), (.23, .06), (.13, .12), (-.13, .12))]
            for f in (9.72, 10.16)], "Keel")
    m.loft([[p+np.array((f, w*s*k, h*k)) for w, h in ((-.10, -.10), (.12, -.10), (.17, -.03), (.17, .05), (.10, .10), (-.10, .10))]
            for f, k in ((10.15, 1.), (10.30, .84))], "Slate")
    m.pipe(p+10.28*X, p+10.36*X, .074, "Copper", 18)
    m.pipe(p+10.34*X, p+10.58*X, .052, "Steel", 18)
    m.pipe(p+10.57*X, p+x*X, .068, "Keel", 18)
    for i in range(3):
        m.pipe(p+(10.60+i*.042)*X, p+(10.618+i*.042)*X, .073, "Steel", 18)
    m.pipe(p+(x-.001)*X, p+(x+.003)*X, .036, "Seal", 14)


# The front. Its upper edge is the brow, its lower edge the chin; both step back towards the cheeks.
_TOP = _BROW[[0, 1, 2, 3]]
_LOW = np.array((_BROW[6], _BROW[6]+(_BROW[5]-_BROW[6])*.66, _BROW[5], _BROW[4]))
_ACROSS = np.array((0., .40, .70, 1.))


def front(v, h, s=1., out=0.):
    """A point on the front: v from the middle to the cheek, h from chin to brow."""
    top = np.array([np.interp(v, _ACROSS, _TOP[:, i]) for i in range(3)])
    low = np.array([np.interp(v, _ACROSS, _LOW[:, i]) for i in range(3)])
    # Upright below the brow, then raked away under the ship.
    p = low+(top-low)*h
    p[0] = low[0]+(top[0]-low[0])*np.interp(h, (0., .36, 1.), (0., .80, 1.))
    i = min(2, max(0, int(np.searchsorted(_ACROSS, min(v, .9999), side="right"))-1))
    along = _TOP[i+1]-_TOP[i]
    n = norm(np.array((abs(along[1]), -along[0], 0.))) if abs(along[1]) > 1.e-6 else X
    return _mirror(p+n*out, s), _mirror(n, s)


def _face(m, s):
    def strip(h0, h1, out, paint, cols=((0., .40), (.40, .70), (.70, 1.)), deep=.05, trim=.006):
        for v0, v1 in cols:
            v1 -= 1.e-4 if v1 == 1. else 0.
            mid = (v0+v1)/2.
            n = front(mid, .7, s)[1]
            pts = []
            for v, h in ((v0, h0), (v1, h0), (v1, h1), (v0, h1)):
                # (both ends of a flat share its own normal, so the joints stay closed)
                p, _ = front(v, h, s)
                pts.append(p+n*out)
            pts = np.array(pts)
            m.plate(pts if s > 0 else pts[::-1], n, deep, paint, trim)
    strip(0., 1., -.055, "Seal", trim=0.)
    strip(.005, .325, .012, "Slate", trim=.010)
    strip(.345, .375, .004, "Copper", trim=.003)
    strip(.86, .995, .016, "Keel", trim=.010)
    # The strip of sensors, set back in shade: fins across the middle, a thin light line under them.
    for i in range(15):
        v = .018+i*.0415
        (a, n), (b, _) = front(v, .47, s, -.030), front(v, .82, s, -.030)
        m.beam(a, b, .017, .046, "Slate" if i % 2 else "Keel", n, .004)
    strip(.40, .425, -.012, "Cool", ((.0, .40), (.40, .64)), deep=.04, trim=.002)
    # Landing lamps at the corners, two lenses behind a frame.
    strip(.41, .82, -.018, "Keel", ((.71, .985),), deep=.04)
    for v0, v1 in ((.725, .842), (.856, .972)):
        strip(.455, .775, -.008, "Lamp", ((v0, v1),), deep=.04, trim=.008)


def face(m: Mesh):
    """The whole of the new nose, built at its finished size."""
    _shell(m)
    for s in (-1., 1.):
        _plating(m, s)
        _fittings(m, s)
        _gun(m, s)
        _face(m, s)
    # A raised spine down the middle of the hood, in line with the post of the glass.
    for u0, u1 in ((.04, .30), (.325, .88)):
        a, b = facet(RIDGE, u0, 0., 1., .038)[0], facet(RIDGE, u1, 0., 1., .038)[0]
        steps = [facet(RIDGE, u, 0., 1., .038)[0] for u in np.linspace(u0, u1, 5)]
        del a, b
        for p, q in zip(steps, steps[1:]):
            m.beam(p, q, .046, .020, "Keel", Z, .006)
    return m


def _world(node):
    m = np.eye(4)
    if "matrix" in node:
        return np.array(node["matrix"], dtype=float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", (0., 0., 0., 1.))
    m[:3, :3] = np.array(((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)), (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)),
                          (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y))))*np.array(node.get("scale", (1., 1., 1.)))
    m[:3, 3] = node.get("translation", (0., 0., 0.))
    return m


def cut(doc: Glb):
    """Take off everything ahead of the foot of the glass. Returns the triangles removed.

    What crosses the cut ends tucked inside the new shell.
    """
    nodes, meshes = doc.doc["nodes"], doc.doc["meshes"]
    parent = {c: i for i, node in enumerate(nodes) for c in node.get("children", ())}
    uses = Counter(node["mesh"] for node in nodes if "mesh" in node)
    before = doc.triangles()
    for i, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        world, up = _world(node), parent.get(i)
        while up is not None:
            world, up = _world(nodes[up])@world, parent.get(up)
        turn, shift = world[:3, :3], world[:3, 3]
        back = np.linalg.inv(turn)

        def ship(index):
            return (doc.read(index).astype(float)@turn.T+shift)[:, (0, 2, 1)]*(1., -1., 1.)

        if max(ship(p["attributes"]["POSITION"])[:, 0].max() for p in meshes[node["mesh"]]["primitives"]) <= CUT:
            continue
        if uses[node["mesh"]] > 1:
            # Mirrored parts share a mesh. Give this one its own before cutting it.
            uses[node["mesh"]] -= 1
            meshes.append(copy.deepcopy(meshes[node["mesh"]]))
            node["mesh"] = len(meshes)-1
        kept, done = [], {}
        for prim in meshes[node["mesh"]]["primitives"]:
            a = prim["attributes"]
            old = ship(a["POSITION"])
            faces = doc.read(prim["indices"]).reshape(-1, 3)
            keep = (old[:, 0][faces] <= CUT-.02).any(axis=1)
            if not keep.any():
                continue
            if not keep.all():
                prim["indices"] = doc.add(faces[keep].reshape(-1).copy(), "indices")
            kept.append(prim)
            if a["POSITION"] not in done:
                past = old[:, 0] > CUT
                old[past] = np.stack((np.full(past.sum(), CUT), old[past, 1]*.93, .24+(old[past, 2]-.24)*.90), axis=-1)
                done[a["POSITION"]] = doc.add(((old[:, (0, 2, 1)]*(1., 1., -1.)-shift)@back.T).astype("<f4"), "POSITION")
            a["POSITION"] = done[a["POSITION"]]
            a.pop("TANGENT", None)
        if kept:
            meshes[node["mesh"]]["primitives"] = kept
        else:
            node.pop("mesh")
    if doc.triangles() != before:
        doc.compact()
    return before-doc.triangles()


def solid(m: Mesh):
    """What boots, rays and other hulls meet: the same facets, a hair inside the plates."""
    rings = []
    for ring in (_SILL-np.array((.25, 0., 0.)), _SILL, _WAIST, _BROW):
        half = ring*(1., 1.012, 1.)
        rings.append(np.concatenate((half, _mirror(half[-2:0:-1], -1.))))
    m.loft(rings, "Keel")
    return m
