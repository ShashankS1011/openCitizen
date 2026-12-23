"""The dash of the Wyvern: where the instrument console stands, and the shelf it stands in.

The console is modelled at full size around FROM (wyvern_helm.py, wyvern_bridge.py, the
faceplate and attitude kits). SpaceWyvernConsole.h mounts the live parts with the same scale
and place; here the fixed housings baked into the hull follow them, and a low anti-glare
shelf closes the space between the console, the walls and the foot of the windscreen.
Hull space in metres: +X forward, +Y port, +Z up.
"""
from __future__ import annotations

import numpy as np

if __package__:
    from .wyvern_ink import engrave
    from .wyvern_refit_mesh import Glb, Mesh, norm
else:
    from wyvern_ink import engrave
    from wyvern_refit_mesh import Glb, Mesh, norm

X, Y, Z = np.eye(3)
SCALE = .78
FROM = np.array((7.32, 0., 1.07))
TO = np.array((7.42, 0., 1.00))


def fit(p):
    """Where a point of the full-size console stands in the ship."""
    return (np.asarray(p, dtype=float)-FROM)*SCALE+TO


def fitted(m: Mesh):
    """The same mesh, standing where the console stands."""
    out = Mesh()
    for paint, faces in m.groups.items():
        out.groups[paint] = [tuple(fit(np.asarray(f))) for f in faces]
    return out


def seat_wrap(doc: Glb, name="wyv7_pilot_mfd_wrap"):
    """Move the original display pedestal with the console. Its foot stays on the deck."""
    node = next(n for n in doc.doc["nodes"] if n.get("name") == name)
    # Ship (x, y, z) is stored as (x, z, -y).
    at = np.asarray(node.get("translation", (0., 0., 0.)), dtype=float)
    ship = fit((at[0], -at[2], at[1]))
    node["translation"] = [float(ship[0]), float(ship[2]), float(-ship[1])]
    node["scale"] = [SCALE*float(k) for k in node.get("scale", (1., 1., 1.))]
    return ship.round(4).tolist()


# The shelf in section, from the lip over the pilot's knees to the foot of the glass:
# forward, height on the centre line, height at the wall, half-width at the wall.
RUN = (
    (7.700, .905, .985, 1.430),
    (7.760, .945, 1.020, 1.400),
    (8.120, .915, .985, 1.300),
    (8.480, .880, .940, 1.165),
    (8.800, .850, .895, 1.060),
    (9.120, .815, .850, .960),
)
ACROSS = (0., .30, .62, .80, 1.)
RISE = (0., .02, .30, .92, 1.)      # a flat valley ahead of the pilot, shoulders at the walls


def _at(f, u):
    """Point of the bare shelf at a run position and a share of the half-width."""
    k = np.interp(f, [r[0] for r in RUN], range(len(RUN)))
    i = min(int(k), len(RUN)-2)
    a, b = np.array(RUN[i]), np.array(RUN[i+1])
    x, mid, wall, wide = a+(b-a)*(k-i)
    return np.array((x, u*wide, mid+(wall-mid)*np.interp(u, ACROSS, RISE)))


def _pad(m, s, spots, lift, paint, thick=.016, edge=.004):
    """A raised cover following the shelf: spots are (forward, share of the half-width)."""
    p = np.array([_at(f, u) for f, u in spots])*(1., s, 1.)
    c = p.mean(axis=0)
    n = norm(np.cross(p[1]-p[0], p[2]-p[0]))
    n = n if n[2] > 0. else -n
    # Flat on top, whatever the fold beneath it does.
    p = p-np.outer((p-c)@n, n)
    top = c+n*(((np.array([_at(f, u) for f, u in spots])*(1., s, 1.)-c)@n).max()+lift)
    p = p+(top-c)
    m.plate(p, n, thick+lift+.012, paint, edge)
    return top, n


def _kick(m, s):
    """What the pilot sees past the displays, below the lip: closed bays, a breaker rack, cables, a strip of light."""
    def on(u, t):
        """Point of the upper skirt, t from the lip down to the knee, and how it faces."""
        top = _at(RUN[0][0], u)*(1., s, 1.)
        low = top*(1., 1., 0.)+(.10, 0., .60)
        return top+(low-top)*t

    def facing(u):
        n = norm(np.cross(on(u+.01, .5)-on(u-.01, .5), on(u, 1.)-on(u, 0.)))
        return n if n[0] < 0. else -n

    def bay(u0, u1, t0, t1, paint, lift=.010, edge=.005):
        n = facing(.5*(u0+u1))
        p = np.array([on(u0, t0), on(u1, t0), on(u1, t1), on(u0, t1)])+n*lift
        m.plate(p, n, lift+.012, paint, edge)
        for u in (u0, u1):
            for t in (t0, t1):
                q = on(u+(.012 if u == u0 else -.012), t+(.045 if t == t0 else -.045))+n*(lift+.0006)
                m.keeper(q, n, .0046, "Steel")
        return n

    # The light sits up under the lip and shines down over the bays.
    for u, v in ((.40, .60), (.64, .795), (.82, .96)):
        n = facing(.5*(u+v))
        a, b = on(u, .085)+n*.014, on(v, .085)+n*.014
        m.beam(a, b, .026, .020, "Carbon", n, .006)
        m.beam(a+n*.008-.004*Z, b+n*.008-.004*Z, .008, .007, "Lamp", n, .002)
    bay(.36, .515, .20, .92, "Slate")
    bay(.53, .69, .20, .92, "Keel", .014)
    n = bay(.705, .79, .20, .92, "Slate")
    bay(.81, .97, .20, .92, "Keel", .008)
    # Breakers: three rows of small levers behind a rail.
    rack = facing(.61)
    for row in range(3):
        for k in range(7):
            q = on(.548+.0205*k, .33+.17*row)+rack*.0155
            m.box(q, (.012, .013, .021), "Carbon", .002)
            m.box(q+rack*.008+.004*Z*(1. if (3*row+k) % 5 else -1.), (.012, .006, .009), "Steel" if (row*7+k) % 6 else "Copper", .001)
        a, b = on(.542, .415+.17*row)+rack*.0150, on(.678, .415+.17*row)+rack*.0150
        m.beam(a, b, .003, .002, "Bronze", rack)
    m.beam(on(.545, .84)+rack*.030, on(.675, .84)+rack*.030, .009, .009, "Copper", rack, .002)
    for u in (.547, .673):
        m.beam(on(u, .84)+rack*.012, on(u, .84)+rack*.031, .009, .009, "Carbon", Z, .002)
    # Vents in the outer bay and a grab handle on the inner one.
    side = facing(.89)
    for k in range(9):
        a, b = (on(u, .34+.05*k)+side*.010 for u in (.84, .94))
        m.beam(a, b, .010, .006, "Seal" if k % 2 else "Carbon", side, .001)
    inner = facing(.44)
    a, b = on(.40, .50)+inner*.034, on(.475, .50)+inner*.034
    m.pipe(a, b, .0065, "Steel", 10)
    for q in (a, b):
        m.pipe(q-inner*.026, q, .0058, "Carbon", 8)
    m.beam(on(.40, .72)+inner*.0106, on(.475, .72)+inner*.0106, .012, .002, "Copper", inner)
    # Two cable runs along the knee fold, clipped at each seam.
    for h, r, paint in ((.965, .013, "Carbon"), (1.03, .010, "Bronze")):
        us = np.linspace(.36, .985, 12)
        pts = [on(u, h)+facing(u)*(.016+.004*np.sin(9.*u+h)) for u in us]
        for a, b in zip(pts, pts[1:]):
            m.pipe(a, b, r, paint, 8)
    for u in (.43, .522, .61, .698, .80, .89):
        n = facing(u)
        m.box(on(u, .995)+n*.018, (.030, .020, .062), "Slate", .004)


def shelf(m: Mesh):
    for s in (-1., 1.):
        for (a, *_), (b, *_) in zip(RUN, RUN[1:]):
            for u, v in zip(ACROSS, ACROSS[1:]):
                quad = np.array((_at(a, u), _at(b, u), _at(b, v), _at(a, v)))*(1., s, 1.)
                m.face(quad[:3], "Seal", Z)
                m.face(quad[[0, 2, 3]], "Seal", Z)
        # A folded skirt from the lip down to the deck, open for the pilot's feet.
        lip = [_at(RUN[0][0], u)*(1., s, 1.) for u in ACROSS]
        for a, b in zip(lip, lip[1:]):
            knee = [p*(1., 1., 0.)+(.10, 0., .60) for p in (a, b)]
            foot = [p*(1., 1., 0.)+(.42, 0., .02) for p in (a, b)]
            m.face((a, b, knee[1], knee[0]), "Keel", -X)
            m.face((knee[0], knee[1], foot[1], foot[0]), "Seal", -X)
        _kick(m, s)
        # Rolled lip with a thin bright return.
        for u, v in zip(ACROSS[1:], ACROSS[2:]):
            a, b = (_at(7.722, k)*(1., s, 1.) for k in (u, v))
            m.beam(a+.004*Z, b+.004*Z, .050, .026, "Carbon", cut=.009)
            m.beam(a+(-.026, 0., .002), b+(-.026, 0., .002), .004, .005, "Steel", cut=.001)
        # Two covers a side with an open seam between them, then the bar along the glass.
        _pad(m, s, ((7.80, .035), (7.80, .285), (8.44, .285), (8.44, .035)), .006, "Keel")
        _pad(m, s, ((7.80, .315), (7.80, .600), (8.34, .600), (8.44, .520), (8.44, .315)), .007, "Keel")
        c, n = _pad(m, s, ((7.80, .820), (7.80, .975), (8.40, .975), (8.40, .820)), .010, "Slate", edge=.006)
        _pad(m, s, ((8.47, .035), (8.47, .600), (8.70, .600), (8.70, .035)), .005, "Keel")
        along = norm((_at(8.40, .9)-_at(7.80, .9))*(1., s, 1.))
        across = np.cross(n, along)
        for d in (-.24, .24):
            for w in (-.075, .075):
                m.keeper(c+along*d+across*w+n*.001, n, .0062, "Steel")
        m.beam(c-along*.20+n*.001, c+along*.20+n*.001, .030, .004, "Seal", n, .008)
        m.beam(c-along*.19+n*.003, c-along*.09+n*.003, .008, .003, "Copper", n, .002)
        for f, u in ((7.83, .06), (7.83, .262), (8.41, .06), (8.41, .262), (7.83, .34), (8.41, .34), (7.83, .575)):
            m.keeper(_at(f, u)*(1., s, 1.)+(0., 0., .0075), norm((.09, 0., 1.)), .0052, "Steel")
        # Warm air for the windscreen comes up through a slot along its foot.
        for u, v in ((.05, .30), (.33, .60)):
            a, b = (_at(8.80, k)*(1., s, 1.) for k in (u, v))
            up = norm((.10, 0., 1.))
            m.beam(a+.004*up, b+.004*up, .108, .018, "Slate", up, .010)
            m.beam(a+.009*up, b+.009*up, .070, .010, "Seal", up, .006)
            count = int(np.linalg.norm(b-a)/.026)
            for i in range(1, count):
                p = a+(b-a)*(i/count)+.012*up
                m.beam(p-.032*X, p+.032*X+.006*s*Y, .006, .008, "Carbon" if i % 4 else "Steel", up, .001)
        a, b = (_at(8.93, k)*(1., s, 1.) for k in (.0, .62))
        m.beam(a+.006*Z, b+.006*Z, .060, .022, "Keel", cut=.007)
    return m


CAPTIONS = (("POWER", "SHIELD", "DRIVE", "COOL", "AIR"), ("FUEL", "DATA", "GEAR", "RAMP", "ARMS"))


def captions(m: Mesh):
    """Warning captions over the pilot, on the blind screen of the original breaker panel (pilot_overhead).

    Dark, as such a panel is while nothing is wrong: this is part of the hull and cannot follow the ship."""
    lean = np.radians(52.)
    out = np.array((-np.cos(lean), 0., -np.sin(lean)))
    up = np.array((-np.sin(lean), 0., np.cos(lean)))
    right = np.cross(up, out)
    basis = np.array((right, up, out))
    middle = np.array((6.40, 0., 2.06))+.66*(.10*up+.014*out)
    m.box(middle+.005*out, (.372, .114, .012), "Carbon", .008, .002, basis)
    for row, line in enumerate(CAPTIONS):
        for k, word in enumerate(line):
            c = middle+right*(.0695*(k-2))+up*(.025*(1-2*row))+.0115*out
            m.box(c+.0010*out, (.064, .044, .005), "Slate", .004, .0012, basis)
            m.box(c+.0022*out, (.058, .038, .004), "Seal", .003, .0008, basis)
            engrave(m, word, c+.0046*out+.004*up, right, up, .0092, "Steel", 14., .2)
            m.box(c+.0044*out-.0125*up, (.036, .0032, .0012), "Slate", .001, .0003, basis)
    for s in (-1., 1.):
        for t in (-1., 1.):
            m.keeper(middle+right*s*.181+up*t*.052+.0112*out, out, .0032, "Steel")
