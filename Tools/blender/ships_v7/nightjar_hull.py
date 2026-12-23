"""The outside of the Nightjar: one broad low back that carries wing, cabin and flight deck. NumPy only, metres, +X forward, +Y port, +Z up.

A blunt nose under the glass, a short cheek with a plasma gun on either side of it, and between them, out of sight from
below, the intakes. Aft two flat engines on booms stand beside the ramp, a hood lies over it. Cabin, ramp, gear and turret stay
where the first hull had them.
The skin is quiet: long plates, one pale line from the nose along the chine into the edge of the wing. Detail is kept for
engines, ramp, landing gear, guns and the rim of the flight deck.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from .kestrel_hull import _at, _belly, _pod, _radiator, _well, _wing
    from .ship_lines import Blade, Body, loop, nozzle, plate, snout
    from .shrike_hull import _tube, louvres, port, skin_box, strip
    from .shrike_skin import Skin, Surface
except ImportError:
    from kestrel_hull import _at, _belly, _pod, _radiator, _well, _wing
    from ship_lines import Blade, Body, loop, nozzle, plate, snout
    from shrike_hull import _tube, louvres, port, skin_box, strip
    from shrike_skin import Skin, Surface

X, Y, Z = np.eye(3)
GLASS = (6.42, 13.52)               # between the outer hoops
FRAMES = (6.45, 9.72, 13.49)        # hoops
NOZZLE = (-17.10, (3.45, 1.56), .98, .43)
GUN, MUZZLE = (4.00, .44), 15.75
RAIL = (6.95, 5.80, .67)            # the smaller gun in the edge of the wing
TURRET = (2.65, 0., 3.16)
GEAR = ((12.80, 0.), (1.80, 4.10), (-9.20, 3.70))
STERN, DOOR = -10.60, (1.95, 0., 2.65)      # the opening of the ramp: half-width, from, to

# x, half-width and height of: edge of the belly, chine, shoulder, edge of the spine; height of the middle of the top.
BACK = Body([
    (STERN, 3.10, -.50, 4.60, .62, 3.60, 2.12, 2.40, 3.02, 3.12),
    (-7.20, 3.30, -.62, 5.00, .60, 3.80, 2.15, 2.45, 3.12, 3.24),
    (-2.80, 3.40, -.68, 5.20, .58, 3.95, 2.13, 2.50, 3.17, 3.31),
    (+1.60, 3.30, -.66, 5.10, .56, 3.80, 2.06, 2.42, 3.12, 3.28),
    (+3.80, 3.10, -.62, 4.78, .55, 3.35, 1.90, 2.10, 2.96, 3.14),
    (+5.40, 2.90, -.58, 4.45, .54, 2.60, 1.66, 1.60, 2.66, 2.92),
    (+6.50, 2.70, -.54, 4.15, .53, 2.14, 1.48, 1.25, 2.30, 2.52),
    (+8.00, 2.42, -.48, 3.74, .50, 1.88, 1.37, 1.12, 2.02, 2.16),
    (+9.40, 2.12, -.42, 3.32, .48, 1.72, 1.27, 1.02, 1.78, 1.90),
    (+10.80, 1.86, -.36, 2.90, .46, 1.54, 1.14, .92, 1.50, 1.60),
    (+12.00, 1.62, -.29, 2.54, .43, 1.34, 1.02, .80, 1.24, 1.30),
    (+13.00, 1.44, -.23, 2.24, .41, 1.17, .92, .70, 1.05, 1.08),
    (+13.70, 1.33, -.18, 2.06, .40, 1.07, .845, .64, .945, .960),
    (+14.60, 1.20, -.10, 1.84, .385, .95, .745, .57, .820, .830),
    (+15.40, 1.06, -.01, 1.62, .37, .84, .650, .50, .710, .717),
    (+15.90, .92, +.085, 1.42, .365, .74, .580, .44, .630, .635)],
    arch=((1.30, 3.28), (3.00, 3.24), (4.60, 3.19), (6.00, 3.10), (6.50, 3.03), (8.00, 2.81), (9.40, 2.53), (10.80, 2.22), (12.00, 1.83), (12.80, 1.44), (13.30, 1.15), (13.55, 1.01), (13.70, .960)),
    over=((1.40, 6.30), (13.52, 14.02)))
CHEEK = Body([
    (-4.00, .30, .30, .55, .66, .42, 1.05, .25, 1.20, 1.24),
    (-.50, 1.00, -.46, 1.30, .56, 1.00, 1.18, .55, 1.46, 1.50),
    (+1.80, 1.10, -.60, 1.42, .55, 1.12, 1.26, .62, 1.54, 1.58),
    (+4.50, 1.05, -.52, 1.38, .54, 1.10, 1.24, .60, 1.52, 1.56),
    (+8.00, .95, -.38, 1.26, .51, 1.00, 1.10, .55, 1.33, 1.37),
    (+11.00, .82, -.26, 1.08, .48, .86, .95, .48, 1.12, 1.15),
    (+13.00, .68, -.12, .89, .46, .72, .82, .41, .94, .955),
    (+13.90, .58, -.02, .76, .45, .62, .74, .36, .835, .845),
    (+14.30, .46, +.09, .62, .445, .50, .68, .30, .755, .760)],
    ((-4., 4.10), (1.80, 4.10), (8., 4.00), (14.5, 4.00)))
BOOM = Body([
    (-16.05, .92, 1.02, 1.20, 1.50, 1.05, 1.95, .72, 2.12, 2.15),
    (-15.10, 1.00, .78, 1.30, 1.38, 1.12, 2.02, .74, 2.24, 2.28),
    (-13.40, 1.05, .36, 1.37, 1.18, 1.18, 2.08, .74, 2.44, 2.50),
    (-11.40, 1.10, -.12, 1.41, 1.02, 1.21, 2.10, .74, 2.58, 2.66),
    (-9.60, 1.13, -.42, 1.43, .95, 1.22, 2.08, .74, 2.62, 2.70),
    (-8.20, 1.13, -.46, 1.42, .92, 1.20, 2.04, .72, 2.58, 2.66),
    (-6.00, .98, -.20, 1.32, .92, 1.08, 1.92, .62, 2.38, 2.44),
    (-3.60, .60, .40, .80, 1.00, .62, 1.60, .35, 1.92, 1.96)],
    ((-16.1, 3.45), (-3.6, 3.45)))
HOOD = Body([
    (-13.60, 1.88, 2.70, 2.20, 2.76, 1.98, 2.83, 1.40, 2.87, 2.89),
    (-12.40, 1.98, 2.69, 2.34, 2.77, 2.12, 2.92, 1.70, 2.98, 3.02),
    (-10.40, 2.06, 2.68, 2.50, 2.78, 2.30, 3.00, 2.10, 3.06, 3.12)])

# Front edge, rear edge, half thickness, from the root to the tip.
WING = Blade([
    (8.40, 4.20, .54, -10.20, 4.20, .60, .56), (5.20, 6.60, .74, -8.90, 6.60, .76, .44), (.40, 9.90, 1.02, -8.30, 9.90, 1.02, .28),
    (-2.00, 11.60, 1.12, -9.10, 11.60, 1.08, .19), (-4.60, 13.10, .62, -9.30, 13.10, .56, .11), (-6.40, 13.95, .02, -9.20, 13.95, -.02, .05)])
FIN = Blade([(-10.70, 4.05, 2.00, -15.40, 4.05, 2.00, .21), (-11.45, 4.42, 2.70, -15.65, 4.42, 2.70, .15), (-13.70, 5.95, 5.45, -16.75, 5.95, 5.45, .08), (-14.40, 6.38, 6.15, -16.95, 6.38, 6.15, .045)], (.05, .12))


def _middle(skin):
    """The back from the stern to the nose, both sides of it."""
    b = BACK
    b.dark(skin, [(GLASS[0], GLASS[1], 3., 5.)])
    for at in b.halves:
        at.lining(skin, np.linspace(5.7, 14.2, 50), np.linspace(0., 2.97, 22))
    cap = 15.30
    b.moulding(skin, cap)
    snout(skin, b, ((-.46, .12), (-.16, .16), (.16, .16), (.46, .12)))
    for at in b.halves:
        for a0, a1 in ((9.72, cap), (4.60, 9.72), (-2.80, 4.60), (-10.20, -2.80)):
            plate(at, skin, a0, a1, 2.22, 3., "Ash")
        plate(at, skin, 6.80, cap, 2., 2.22, "Stone", lift=.010, edge=.008)
        plate(at, skin, -10.20, 6.80, 2., 2.22, "Ash")
        strip(at, skin, (12.60, 2.255), (14.70, 2.255), .014, "Line")
        plate(at, skin, 13.70, cap, 3., 3.92, "Graphite")
        for a0, a1 in ((.60, 6.42), (-5.10, .60), (-10.20, -5.10)):
            plate(at, skin, a0, a1, 3., 4., "Ash")
        for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
            plate(at, skin, STERN+.02, -10.20, s0, s1, "Slate")
    plate(b.back, skin, 13.70, cap, 3.92, 6.08, "Slate")
    # One dark window across the brow, where the ship listens.
    b.back.panel(skin, [(14.32, 3.55), (14.86, 3.65), (14.86, 6.35), (14.32, 6.45)], "Optic", gap=0., edge=.004, lift=.004)
    for a0, a1, tone in ((4.10, 6.38, "Ash"), (-5.10, .60, "Ash"), (-10.20, -5.10, "Ash")):
        plate(b.back, skin, a0, a1, 4., 6., tone)
    plate(b.back, skin, .60, 4.10, 4., 6., "Slate")
    # The ring the turret turns in.
    x, y, _ = TURRET
    ring = lambda r, h: np.column_stack((x+r*np.cos(np.arange(56)*math.tau/56), y+r*np.sin(np.arange(56)*math.tau/56), np.full(56, h)))
    rows = [ring(1.18, 3.10), ring(1.16, 3.300), ring(1.13, 3.318), ring(1.00, 3.318), ring(.985, 3.300), ring(.98, 3.165)]
    for a, c, tone in zip(rows[:-1], rows[1:], ("Graphite", "Graphite", "Slate", "Worn", "Seal")):
        t = np.concatenate([np.stack((a, np.roll(a, -1, 0), np.roll(c, -1, 0)), 1), np.stack((a, np.roll(c, -1, 0), c), 1)])
        out = t.mean(1)-np.array((x, y, 3.0))
        skin.flat(tone, t, -out if tone == "Seal" else out)
    i = np.arange(1, 55)
    skin.flat("Seal", np.stack((np.repeat(rows[-1][:1], 54, 0), rows[-1][i], rows[-1][i+1]), 1), np.tile(Z, (54, 1)))
    # Belly: long plates, the doors of the weapons bay, the leg under the nose.
    _belly(skin, b, (-10.20, -4.80, .60, 3.90, 7.30, 11.60, cap), skip=((3.90, 7.30), ))
    for k in (-1., 1.):
        b.under.panel(skin, [(3.92, k*.02), (7.28, k*.02), (7.28, k*.44), (3.92, k*.44)], "Slate", lift=.018, edge=.012)
        b.under.panel(skin, [(3.92, k*.46), (7.28, k*.46), (7.28, k), (3.92, k)], "Graphite")
        for x0 in np.linspace(4.3, 6.9, 5):
            b.under.panel(skin, [(x0-.10, k*.42), (x0+.10, k*.42), (x0+.10, k*.485), (x0-.10, k*.485)], "Carbon", gap=0., lift=.040, edge=.012)
    _well(skin, b, GEAR[0][0])


def _stern(skin):
    """The wall round the ramp, with lamps in its frame, and the hood over it."""
    s = np.linspace(0., 10., 241)
    edge = BACK._over(np.full_like(s, STERN+.012), s)
    c = np.array((0., 1.32))
    d = edge[:, 1:]-c
    w, low, high = DOOR
    half = np.array((w+.10, (high-low)/2.+.10))
    k = np.max(np.abs(d)/half, axis=1)
    hole = np.column_stack((edge[:, 0], c+d/k[:, None]))
    # (The corners of the opening are points of their own.)
    for q in ((half[0], half[1]), (half[0], -half[1]), (-half[0], half[1]), (-half[0], -half[1])):
        i = np.argmin(np.linalg.norm(hole[:, 1:]-c-q, axis=1))
        hole[i, 1:] = c+q
    t = np.concatenate([np.stack((edge[:-1], edge[1:], hole[1:]), 1), np.stack((edge[:-1], hole[1:], hole[:-1]), 1)])
    skin.flat("Graphite", t, np.tile(-X, (len(t), 1)))
    frame = lambda x, g: np.array([(x, y*(w+g), z) for y, z in ((1., low-g), (1., high+g), (-1., high+g), (-1., low-g))])
    _tube(skin, [frame(STERN+.05, .12), frame(STERN-.045, .12), frame(STERN-.055, .11), frame(STERN-.055, .012)], "Slate")
    _tube(skin, [frame(STERN-.055, .012), frame(STERN+.40, .0)], "Seal", inward=True)
    for k in (-1., 1.):
        skin_box(skin, (STERN-.058, k*(w+.062), 1.32), (.010, .022, 2.10), "Lamp")
    b = HOOD
    b.dark(skin)
    b.end(skin, b.aft, "Seal")
    for at in b.halves:
        plate(at, skin, -13.58, -10.62, 2., 4., "Slate")
    plate(b.back, skin, -13.58, -10.62, 4., 6., "Slate")
    for k0, k1 in ((-2., -1.), (-1., 1.), (1., 2.)):
        plate(b.under, skin, -13.58, -10.62, k0, k1, "Graphite")
    for k in (-1., 1.):
        strip(b.under, skin, (-13.2, k*.72), (-10.9, k*.72), .030, "Lamp", .003)


def _cheek(skin):
    """The port cheek: a short blunt body out of the wing, a gun in its end."""
    b = CHEEK
    b.dark(skin)
    cap = 13.42
    for at in b.halves:
        for a0, a1 in ((5.60, cap), (-3.98, 5.60)):
            plate(at, skin, a0, a1, 2.24, 3., "Ash")
            plate(at, skin, a0, a1, 3., 4., "Ash")
            plate(at, skin, a0, a1, 2., 2.24, "Ash")
        for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.)):
            plate(at, skin, cap, 14.29, s0, s1, "Graphite", lift=.018, edge=.014)
    for a0, a1 in ((5.60, cap), (-3.98, 5.60)):
        plate(b.back, skin, a0, a1, 4., 6., "Ash")
    plate(b.back, skin, cap, 14.29, 4., 6., "Graphite", lift=.018, edge=.014)
    port(b.port, skin, (12.70, 2.66), .26, .13)
    _belly(skin, b, (-3.98, .60, 3.00, 8.00, cap))
    _well(skin, b, GEAR[1][0])
    # The gun: a shroud out of the blunt end, a jacketed barrel out of the shroud.
    b.end(skin, b.bow-.0005, "Carbon")
    y, z = GUN
    sh = lambda x, w, h, p=5.: loop(x, (y, z), w, h, p, 40)
    _tube(skin, [sh(14.30, .36, .205), sh(14.36, .36, .205), sh(14.37, .335, .185)], "Worn")
    _tube(skin, [sh(14.37, .32, .175), sh(15.02, .285, .160), sh(15.10, .27, .148)], "Graphite")
    _tube(skin, [sh(15.10, .27, .148), sh(15.10, .245, .125)], "Worn")
    _tube(skin, [sh(15.10, .245, .125), sh(14.92, .235, .118)], "Seal", inward=True)
    q = sh(14.92, .235, .118)
    skin.flat("Seal", np.stack((np.repeat(q[:1], 38, 0), q[1:39], q[2:40]), 1), np.tile(X, (38, 1)))
    for k in (-1., 1.):
        for x in (14.54, 14.68, 14.82):
            skin_box(skin, (x, y, z+k*.170), (.050, .34, .020), "Seal")
    o = lambda x, r: sh(x, r, r, 2.)
    _tube(skin, [o(14.90, .098), o(15.34, .092)], "Carbon")
    _tube(skin, [o(15.34, .092), o(15.35, .124), o(15.60, .120), o(MUZZLE-.01, .108), o(MUZZLE-.01, .062)], "Slate")
    _tube(skin, [o(MUZZLE-.01, .062), o(15.30, .056)], "Seal", inward=True)
    q = o(15.30, .056)
    skin.flat("Seal", np.stack((np.repeat(q[:1], 38, 0), q[1:39], q[2:40]), 1), np.tile(X, (38, 1)))
    for x in (15.42, 15.50, 15.58):
        for a in (.25, .75, 1.25, 1.75):
            c, s = math.cos(a*math.pi), math.sin(a*math.pi)
            skin_box(skin, (x, y+c*.118, z+s*.118), (.030, .070, .020), "Seal", np.array([X, (0., -s, c), (0., c, s)]))


def _boom(skin):
    """The port engine on its boom."""
    b = BOOM
    b.dark(skin)
    for at in b.halves:
        for s0, s1 in ((2., 3.), (3., 4.)):
            plate(at, skin, -9.60, -3.62, s0, s1, "Ash")
            plate(at, skin, -13.30, -9.60, s0, s1, "Ash")
            plate(at, skin, -15.05, -13.30, s0, s1, "Slate")
        for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
            plate(at, skin, -16.03, -15.05, s0, s1, "Scorched")
    plate(b.back, skin, -5.60, -3.62, 4., 6., "Ash")
    plate(b.back, skin, -15.05, -12.10, 4., 6., "Slate")
    _radiator(skin, b.back, -12.10, -5.60, 4., 6.)
    _belly(skin, b, (-15.05, -10.40, -8.00, -3.62))
    _well(skin, b, GEAR[2][0])
    x, centre, wide, high = NOZZLE
    nozzle(skin, x, centre, wide, high, 4.6, long=1.8, petals=20, reach=1.10)


def _blades(skin):
    u = lambda y: _at(WING, y)
    _wing(skin, WING, u(5.05), (u(9.90), ), (u(5.6), u(8.2), u(10.9), u(13.0)), u(13.15), (u(6.6), u(9.5)), ((.50, u(12.6)), ))
    b = FIN
    b.dark(skin, .009)
    lead, tail = lambda k: b.lead(.15, k), lambda k: 1.-.07/b.chord(k)
    f, top, end = _at(b, z=2.95), _at(b, z=5.45), b.tip-.02
    for at in b.faces:
        for a0, a1, tone in ((0., f, "Graphite"), (f, top, "Slate"), (top, end, "Graphite")):
            at.panel(skin, [*b.row(a0, a1, lead), *b.row(a0, a1, tail)[::-1]], tone, lift=.014 if a0 == 0. else .004, edge=.010 if a0 == 0. else .004)
        at.panel(skin, [*b.row(0., end, tail), *b.row(0., end, lambda k: .9985)[::-1]], "Carbon", gap=.004, edge=.002)
    b.shut(skin)
    b.armour(skin, _at(b, z=2.45), end, .17, (1.1, .5))
    t = np.linspace(WING.tip-.46, WING.tip-.06, 6)
    p = WING.over.at(np.full_like(t, .010), t)
    for a, c in zip(p[:-1], p[1:]):
        skin.flat("Port", [(a+Z*.014, c+Z*.014, c-Z*.014+X*.004), (a+Z*.014, c-Z*.014+X*.004, a-Z*.014+X*.004)], np.tile(X, (2, 1)))


def _rail(skin):
    """The gun in the port wing: a slim housing let into the edge, two rails in a flat jacket."""
    x, y, z = RAIL
    o = lambda at, w, h: loop(at, (y, z), w, h, 4., 32)
    _tube(skin, [o(x-3.0, .05, .06), o(x-2.2, .16, .20), o(x-1.1, .20, .245), o(x-.62, .19, .225), o(x-.50, .165, .195)], "Slate", cap=(0,))
    _tube(skin, [o(x-.50, .165, .195), o(x-.50, .130, .155)], "Worn")
    _tube(skin, [o(x-.50, .130, .155), o(x-.72, .120, .145)], "Seal", inward=True)
    q = o(x-.72, .120, .145)
    skin.flat("Seal", np.stack((np.repeat(q[:1], 30, 0), q[1:31], q[2:32]), 1), np.tile(X, (30, 1)))
    _tube(skin, [o(x-.72, .082, .078), o(x-.16, .076, .072)], "Carbon")
    _tube(skin, [o(x-.16, .076, .072), o(x-.15, .098, .092), o(x-.01, .092, .086), o(x-.01, .070, .030)], "Gun")
    _tube(skin, [o(x-.01, .070, .030), o(x-.30, .062, .026)], "Seal", inward=True)
    q = o(x-.30, .062, .026)
    skin.flat("Seal", np.stack((np.repeat(q[:1], 30, 0), q[1:31], q[2:32]), 1), np.tile(X, (30, 1)))


def _mouth(skin):
    """The port intake: a raked mouth in the crook between nose and cheek."""
    x1 = 9.30

    def ring(x, grow, back=0.):
        t = np.clip((x1-x)/5.0, 0., 1.)
        hull = BACK.port.at(np.array(x), np.array(2.40))[1]
        low = float(np.interp(x, (4., x1), (.95, .72)))
        y0, y1, z0, z1 = hull-.10-.30*t, hull+.98-.35*t, low, low+.66-.10*t
        p = np.array([(y0, z0), (y1-.18, z0), (y1, z0+.17), (y1-.04, z1-.14), (y1-.20, z1), (y0-.05, z1+.02)])
        c = p.mean(0)
        p = c+(p-c)*(1.+grow/np.linalg.norm(p-c, axis=1)[:, None])
        rake = (p[:, 1]-z0)/(z1-z0)*.62-.30*(p[:, 0]-y0)/(y1-y0)
        return np.column_stack((np.full(6, x)+rake*back, p))
    _tube(skin, [ring(x, 0.) for x in np.linspace(x1-5.0, x1-1.41, 8)], "Ash", cap=(0,))
    _tube(skin, [ring(x1-1.40, 0.), ring(x1-.13, 0., 1.)], "Slate")
    _tube(skin, [ring(x1-.12, .004, 1.), ring(x1-.012, .002, 1.), ring(x1, -.010, 1.), ring(x1-.004, -.026, 1.)], "Stone")
    _tube(skin, [ring(x1-.004, -.026, 1.), ring(x1-.12, -.040, 1.), ring(x1-1.2, -.060), ring(x1-2.0, -.070)], "Seal", inward=True)
    fan = ring(x1-1.7, -.065)
    i = np.arange(1, 5)
    skin.flat("Carbon", np.stack((np.repeat(fan[:1], 4, 0), fan[i], fan[i+1]), 1), np.tile(X, (4, 1)))
    at = ring(x1-1.05, 0.)
    for y in np.linspace(at[:, 1].min()+.16, at[:, 1].max()-.16, 5):
        skin_box(skin, (x1-1.05, y, at[:, 2].mean()), (.40, .016, .56), "Graphite")


def _hoop(skin, x, wide, paint, proud=.014, deep=.055):
    """A frame across the glass, sill to sill, in one piece."""
    s = np.linspace(3., 7., 61)
    rows = []
    for a, lift in ((x-wide, -deep), (x-wide, proud-.006), (x-wide+.006, proud), (x+wide-.006, proud), (x+wide, proud-.006), (x+wide, -deep)):
        p, n, _, _ = BACK.back.frame(np.stack((np.full_like(s, a), s), 1))
        rows.append(p+n*lift)
    rows = np.array(rows)
    mid = rows.mean(0)
    for a, c in zip(rows, np.roll(rows, -1, 0)):
        t = np.concatenate([np.stack((a[:-1], a[1:], c[1:]), 1), np.stack((a[:-1], c[1:], c[:-1]), 1)])
        skin.flat(paint, t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))


def canopy_frame():
    skin = Skin()
    for x, w in zip(FRAMES, (.040, .032, .030)):
        _hoop(skin, x, w, "Graphite")
    x = np.linspace(GLASS[0], GLASS[1], 70)
    for half, side in ((BACK.port, 1.), (BACK.starboard, -1.)):
        p = half.at(x, np.full_like(x, 3.012))
        out = Y*side
        rows = np.array([p+out*.012-Z*.018, p+out*.012+Z*.030, p-out*.004+Z*.036, p-out*.034+Z*.030, p-out*.034-Z*.018])
        mid = rows.mean(0)
        for a, b in zip(rows, np.roll(rows, -1, 0)):
            t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
            skin.flat("Graphite", t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))
    return skin


def canopy_glass():
    """Two panes, fore and aft of the frame behind the pilot, each with an inner and an outer face."""
    skin = Skin()
    s = np.linspace(3.012, 6.988, 77)
    for a0, a1, n in ((FRAMES[0]+.035, FRAMES[1]-.027, 44), (FRAMES[1]+.027, FRAMES[2]-.022, 60)):
        a = np.linspace(a0, a1, n)
        BACK.back.grid(skin, "Glass", a, s)
        A, S = np.meshgrid(a, s, indexing="ij")
        p, m, _, _ = BACK.back.frame(np.stack((A, S), -1).reshape(-1, 2))
        p, m = (p-m*.012).reshape(*A.shape, 3), -m.reshape(*A.shape, 3)
        lo, hi = slice(None, -1), slice(1, None)
        for v in (((lo, lo), (hi, lo), (hi, hi)), ((lo, lo), (hi, hi), (lo, hi))):
            skin.tris("Glass", np.stack([p[k].reshape(-1, 3) for k in v], 1), np.stack([m[k].reshape(-1, 3) for k in v], 1))
    return skin


def outside():
    skin, half = Skin(), Skin()
    _middle(skin)
    _stern(skin)
    for part in (_cheek, _boom, _blades, _rail, _mouth):
        part(half)
    # (The yard's red trim is cold here, and there is less of it.)
    for k in (half.p, half.n):
        for old, new in (("Wine", "Graphite"), ("Rose", "Line")):
            k[new] += k.pop(old, [])
    other = half.mirrored()
    for k in (other.p, other.n):
        k["Stbd"] = k.pop("Port")
    return skin.add(half).add(other)
