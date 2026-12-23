"""The outside of the Halcyon: one broad pale shell laid over a slim dark keel. NumPy only, metres, +X forward, +Y port, +Z up.

The yard is that of the Wyvern, so the paints and the thin ember line are hers. The shell runs in one sweep from a blunt
wide nose over the bridge to four engines sunk into its stern; under its edge stands the keel with hold, engine room and
quarters, a pontoon on either side for the after legs, and forward a gun on either side below the bridge.
Large calm plates; detail at the engines, the ramp, the guns, the ring of the turret and the rim of the glass.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from .kestrel_hull import _belly, _radiator, _well
    from .ship_lines import Body, loop, nozzle, plate
    from .shrike_hull import _round, _tube, port, skin_box, strip
    from .shrike_skin import Skin
except ImportError:
    from kestrel_hull import _belly, _radiator, _well
    from ship_lines import Body, loop, nozzle, plate
    from shrike_hull import _round, _tube, port, skin_box, strip
    from shrike_skin import Skin

X, Y, Z = np.eye(3)
GLASS = (17.00, 23.10)              # between the outer hoops
FRAMES = (17.04, 19.42, 23.06)      # hoops: before the crew, behind the pilot, at the foot of the glass
BULKHEAD = 15.06                    # the wall between the corridor and the bridge
INNER = (-26.40, (3.85, 4.55), 1.36, 1.36)
OUTER = (-25.00, (8.35, 4.12), 1.44, 1.44)
GUN, MUZZLE = (4.48, .90), 16.80
TURRET, COLLAR = (-2.2, 0., 8.10), (7.95, 0., 7.42)
BELLY_RING = (2.8, 0., -1.66)
GEAR = ((7.80, 2.85), (-4.80, 7.10), (-11.60, 7.10))
STERN, DOOR = -16.62, (2.26, -.02, 2.84)

# x, half-width and height of: edge of the belly, chine, shoulder, edge of the spine; height of the middle of the top.
# (From the shoulder up the section is one arch from end to end, glass, nose and back alike, so the edge of the spine is only kept for the table's sake.)
TOP = ((-22.0, 6.68), (-18.5, 7.32), (-14.0, 7.74), (-8.5, 7.98), (-2.0, 8.04), (3.5, 7.76), (8.0, 7.30), (12.0, 6.80), (15.0, 6.40), (17.2, 6.08), (19.6, 5.66), (21.0, 5.16), (22.0, 4.62),
       (22.7, 4.23), (23.2, 3.94), (24.2, 3.34), (24.8, 2.96), (25.1, 2.75))
_ROWS = [
    (-22.00, 7.40, 3.24, 9.70, 3.95, 9.30, 4.44),
    (-18.50, 7.90, 3.08, 10.50, 3.85, 10.08, 4.36),
    (-14.00, 8.10, 2.96, 11.00, 3.78, 10.56, 4.30),
    (-8.50, 8.20, 2.86, 11.25, 3.70, 10.80, 4.24),
    (-2.00, 8.10, 2.78, 11.10, 3.60, 10.62, 4.20),
    (+3.50, 7.50, 2.62, 10.35, 3.46, 9.76, 4.20),
    (+8.00, 6.35, 2.36, 8.90, 3.28, 8.12, 4.22),
    (+12.00, 5.15, 1.98, 7.15, 3.06, 6.22, 4.24),
    (+15.00, 4.30, 1.62, 5.90, 2.88, 4.90, 4.24),
    (+17.20, 3.72, 1.34, 5.02, 2.74, 4.04, 4.18),
    (+19.60, 3.20, 1.10, 4.22, 2.58, 3.32, 4.02),
    (+21.60, 2.82, .98, 3.62, 2.46, 2.86, 3.78),
    (+23.00, 2.52, .98, 3.18, 2.36, 2.54, 3.46),
    (+24.20, 2.18, 1.14, 2.70, 2.26, 2.18, 3.02),
    (+24.80, 1.92, 1.34, 2.36, 2.18, 1.92, 2.70),
    (+25.10, 1.70, 1.54, 2.10, 2.12, 1.72, 2.50)]
SHELL = Body([(*r, r[5]*.5, r[6]+(dict(TOP).get(r[0], t)-r[6])*.88, t) for r in _ROWS for t in (float(np.interp(r[0], *zip(*TOP))),)],
             broken=(0., .20, .018, .0, .46, .50), arch=TOP, over=((-40., -39.), (39., 40.)), step=(.20, .125), curve=(.84, .92))
KEEL = Body([
    (STERN, 4.20, -.86, 5.05, .10, 5.10, 2.70, 3.00, 3.30, 3.34),
    (-13.00, 4.40, -1.12, 5.45, .02, 5.50, 2.75, 3.20, 3.32, 3.36),
    (-3.00, 4.40, -1.36, 5.52, -.05, 5.55, 2.80, 3.20, 3.34, 3.38),
    (+2.80, 4.25, -1.60, 5.35, -.06, 5.42, 2.80, 3.10, 3.34, 3.38),
    (+7.80, 3.90, -1.20, 4.85, .15, 5.00, 2.75, 2.80, 3.30, 3.34),
    (+11.50, 3.05, -.58, 4.00, .62, 4.25, 2.70, 2.40, 3.20, 3.24),
    (+14.50, 2.10, .22, 3.00, 1.15, 3.15, 2.62, 1.80, 3.10, 3.14),
    (+17.00, 1.25, .84, 1.95, 1.45, 2.10, 2.55, 1.10, 2.90, 2.94),
    (+19.20, .50, 1.16, .80, 1.45, .90, 2.50, .50, 2.70, 2.72)], broken=(0., .20, .05, .10, .10, .22), step=(.20, .125))
PONTOON = Body([
    (-16.40, .34, .22, .58, .75, .46, 1.35, .24, 1.72, 1.74),
    (-15.60, .74, -.58, 1.04, .38, .86, 1.62, .46, 2.14, 2.17),
    (-14.40, 1.00, -1.04, 1.34, .10, 1.14, 1.78, .64, 2.46, 2.50),
    (-12.80, 1.12, -1.17, 1.48, -.02, 1.28, 1.80, .75, 2.60, 2.64),
    (-4.60, 1.12, -1.17, 1.48, -.02, 1.28, 1.80, .75, 2.60, 2.64),
    (-3.80, .98, -1.02, 1.32, .06, 1.12, 1.74, .64, 2.42, 2.45),
    (-3.30, .76, -.70, 1.06, .24, .90, 1.62, .48, 2.16, 2.18),
    (-3.06, .50, -.32, .76, .44, .62, 1.48, .34, 1.88, 1.90)], ((-17., 7.05), (0., 7.05)), broken=(0., .34, .06, .24, .30, .34), step=(.16, .10))
CHIN = Body([
    (+4.60, .25, 1.20, .42, 1.50, .35, 2.00, .15, 2.40, 2.42),
    (+7.00, .60, .30, .88, .95, .74, 1.95, .40, 2.62, 2.66),
    (+9.50, .72, .02, 1.02, .82, .86, 1.92, .48, 2.70, 2.74),
    (+13.00, .66, .10, .94, .84, .80, 1.78, .45, 2.45, 2.48),
    (+14.60, .56, .28, .80, .88, .66, 1.52, .38, 1.90, 1.93),
    (+15.10, .44, .42, .64, .90, .53, 1.36, .32, 1.62, 1.64)], ((0., 4.48), (20., 4.48)), broken=(0., .30, .05, .22, .28, .34), step=(.16, .125))
POD_IN = Body([
    (-24.90, .92, 2.98, 1.62, 4.35, 1.28, 5.72, .66, 6.08, 6.12),
    (-23.60, 1.00, 2.72, 1.80, 4.35, 1.42, 5.92, .74, 6.34, 6.38),
    (-21.60, 1.05, 2.60, 1.90, 4.30, 1.48, 6.00, .78, 6.50, 6.55),
    (-17.00, 1.00, 2.66, 1.80, 4.20, 1.42, 5.90, .74, 6.40, 6.44),
    (-13.50, .60, 3.10, 1.10, 4.10, .90, 5.40, .45, 5.80, 5.82)], ((-30., 3.85), (0., 3.85)), broken=(0., .34, .22, .30, .30, .34), step=(.18, .125))
POD_OUT = Body([
    (-23.50, .98, 2.46, 1.70, 3.92, 1.34, 5.36, .70, 5.74, 5.78),
    (-22.20, 1.06, 2.20, 1.90, 3.92, 1.50, 5.60, .78, 6.04, 6.08),
    (-20.00, 1.10, 2.06, 2.02, 3.90, 1.58, 5.72, .82, 6.24, 6.29),
    (-15.50, 1.05, 2.12, 1.92, 3.85, 1.50, 5.62, .78, 6.16, 6.20),
    (-11.50, .60, 2.70, 1.10, 3.75, .90, 5.20, .45, 5.60, 5.62)], ((-30., 8.35), (0., 8.35)), broken=(0., .34, .22, .30, .30, .34), step=(.18, .125))

CAP = 24.62                         # the nose ahead of this is one moulding
CUTS = (-21.98, -14.90, -1.60, 9.60, 16.94)      # joints of the shell: few, the long seams along the flow do the rest
OPEN = (-16.40, 17.60, 0., .64)     # over the rooms the shell has no underside
RIM, CREST = 3.40, 4.70             # the long seams: over the darker field along the rim, and beside the spine


def _shell(skin):
    b = SHELL
    b.dark(skin, [(GLASS[0], GLASS[1], 3., 5.), OPEN])
    for at in b.halves:
        at.lining(skin, np.linspace(14.9, 24.3, 60), np.linspace(.66, 2.97, 20))
    b.moulding(skin, CAP, "Ash", 2.)
    b.moulding(skin, CAP, "Graphite", 0., 2.)
    _band(skin, b)
    cuts = (*CUTS[:-1], 20.30, CAP)
    for at in b.halves:
        for a0, a1 in zip(cuts[:-1], cuts[1:]):
            plate(at, skin, a0, a1, 1., 2., "Graphite")
            plate(at, skin, a0, a1, 2., 3., "Ash" if a0 > -14.95 else "Slate")
        # The field along the rim, wide at the stern and run out to a point beside the glass; over it one plate as long as it can be.
        for a0, a1 in zip(CUTS[:-1], CUTS[1:]):
            aft = a1 < -14.
            k0, k1 = (3.+(RIM-3.)*min(1., max(.02, (16.94-x)/14.)) for x in (a0, a1))
            at.panel(skin, [(a0, 3.), (a1, 3.), (a1, k1), (a0, k0)], "Slate" if aft else "Haze", gap=.009)
            at.panel(skin, [(a0, k0), (a1, k1), (a1, CREST), (a0, CREST)], "Slate" if aft else "Ash", gap=.009)
        strip(at, skin, (-14.60, 2.22), (16.60, 2.22), .045, "Ember", .003)
        port(at, skin, (23.55, 2.55), .46, .24)
        # Beside the glass and before it the pale skin comes up to the frame; only what the pilot looks across is dark.
        plate(at, skin, 23.16, CAP, 3., 3.62, "Ash")
    for a0, a1 in zip(CUTS[:-1], CUTS[1:]):
        plate(b.back, skin, a0, a1, CREST, 10.-CREST, "Slate")
    plate(b.back, skin, 23.16, CAP, 3.62, 6.38, "Slate")
    # Under the overhang: a plain ceiling over the ramp, with two lamps in it.
    for k0, k1 in ((-1., -.36), (-.36, .36), (.36, 1.)):
        plate(b.under, skin, -21.98, -16.66, k0, k1, "Graphite")
    for k in (-1., 1.):
        strip(b.under, skin, (-21.2, k*.33), (-17.4, k*.33), .060, "Lamp", .004)
    for a0, a1 in ((17.62, 21.2), (21.2, CAP)):
        plate(b.under, skin, a0, a1, -1., 1., "Graphite")
    # The flat stern between the engines, in slats.
    b.end(skin, b.aft, "Seal")
    for z in np.linspace(3.55, 6.15, 12):
        wide = float(np.interp(z, (3.3, 3.95, 4.42, 5.35, 6.2, 6.5), (7.5, 9.5, 9.1, 8.5, 6.2, 4.4)))
        skin_box(skin, (-22.02, 0., z), (.10, wide*2., .085), "Graphite")
    _ring(skin, TURRET, 1.72)
    _ring(skin, COLLAR, 1.02)


def _band(skin, body, eyes=((-.62, .11), (-.16, .27), (.40, .17), (.70, .07))):
    """The end of the nose: the skin rolls over into it, and one dark band lies deep in the middle, with ears and eyes of three sizes behind it."""
    s = np.linspace(0., 10., 161)
    edge = body._over(np.full_like(s, body.bow-.0005), s)
    c = (edge.min(0)+edge.max(0))/2.
    half = (edge.max(0)-edge.min(0))/2.
    by = lambda k, dx: c+(edge-c)*(1., 1.-k*.45/half[1], 1.-k/half[2])+X*dx
    rows = [edge, by(.05, .055), by(.13, .095), by(.24, .105), by(.262, .092), by(.285, -.24)]
    for a, b, tone in zip(rows[:-1], rows[1:], ("Ash", "Ash", "Ash", "Worn", "Seal")):
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        out = (t.mean(1)-c)*(0., 1., 1.)
        if tone in ("Ash", "Worn"):      # (the pale skin ends in it from above, the dark belly from below)
            low = t[:, :, 2].mean(1) < c[2]
            skin.flat("Graphite", t[low], X*.6+out[low])
            t, out = t[~low], out[~low]
        skin.flat(tone, t, -out if tone == "Seal" else X*.6+out)
    back = rows[-1]
    skin.flat("Carbon", np.stack((back[:-1], back[1:], np.tile(back.mean(0), (160, 1))), 1), np.tile(X, (160, 1)))
    room = half[2]-.31
    for y, r in eyes:
        o, r = back.mean(0)+Y*y*half[1], min(r, room)
        disc = lambda d, q: _round((o[1], o[2]), q, o[0]+d, 32)
        _tube(skin, [disc(.0, r), disc(.075, r), disc(.082, r-.012)], "Gun")
        _tube(skin, [disc(.082, r-.012), disc(.034, r-.024)], "Seal", inward=True)
        p = disc(.034, r-.024)
        skin.flat("Optic", np.stack((np.repeat(p[:1], 30, 0), p[1:31], p[2:32]), 1), np.tile(X, (30, 1)))
    # A bar across, that holds what is behind it.
    for k in (-1., 1.):
        skin_box(skin, (o[0]+.10, c[1], back.mean(0)[2]+k*room*.62), (.05, half[1]*1.55, .022), "Graphite")


def _ring(skin, at, r, up=1.):
    """A seat for a turret, or the lip of a lock: a collar let into the skin."""
    x, y, z = at
    ring = lambda k, h: np.column_stack((x+k*np.cos(np.arange(72)*math.tau/72), y+k*np.sin(np.arange(72)*math.tau/72), np.full(72, z+up*h)))
    rows = [ring(r+.22, -.34), ring(r+.20, -.030), ring(r+.16, .0), ring(r, .0), ring(r-.015, -.020), ring(r-.02, -.15)]
    for a, c, tone in zip(rows[:-1], rows[1:], ("Graphite", "Graphite", "Slate", "Worn", "Seal")):
        t = np.concatenate([np.stack((a, np.roll(a, -1, 0), np.roll(c, -1, 0)), 1), np.stack((a, np.roll(c, -1, 0), c), 1)])
        out = t.mean(1)-np.array((x, y, z-up*.4))
        skin.flat(tone, t, -out if tone == "Seal" else out)
    i = np.arange(1, 71)
    skin.flat("Seal", np.stack((np.repeat(rows[-1][:1], 70, 0), rows[-1][i], rows[-1][i+1]), 1), np.tile(Z*up, (70, 1)))
    for a in np.arange(12)*math.tau/12:
        skin_box(skin, (x+(r+.08)*math.cos(a), y+(r+.08)*math.sin(a), z+up*.004), (.05, .05, .012), "Fastener")


def _keel(skin):
    b = KEEL
    b.dark(skin, [(b.aft, b.bow, 3.02, 5.)])
    cuts = (STERN+.02, -10.40, -3.60, .0, 5.60, 10.40, 19.10)
    _belly(skin, b, cuts, "Graphite")
    for at in b.halves:
        for a0, a1 in zip(cuts[:-1], cuts[1:]):
            plate(at, skin, a0, a1, 2., 3., "Slate")
    # The sides of the lock in the flank stand in a frame of their own (the old collar).
    for k in (-1., 1.):
        _leg(skin, b, GEAR[0][0], k*GEAR[0][1])
    _ring(skin, BELLY_RING, .92, -1.)
    doorway(skin, b, STERN, DOOR)


def doorway(skin, b, stern, door, leg=2.30):
    """The wall round a ramp: the flat end of a body, with a lit frame in it."""
    s = np.linspace(0., 10., 241)
    edge = b._over(np.full_like(s, stern+.012), s)
    w, low, high = door
    c = np.array((0., (low+high)/2.))
    d = edge[:, 1:]-c
    half = np.array((w+.12, (high-low)/2.+.12))
    hole = np.column_stack((edge[:, 0], c+d/np.max(np.abs(d)/half, axis=1)[:, None]))
    for q in ((half[0], half[1]), (half[0], -half[1]), (-half[0], half[1]), (-half[0], -half[1])):
        hole[np.argmin(np.linalg.norm(hole[:, 1:]-c-q, axis=1)), 1:] = c+q
    t = np.concatenate([np.stack((edge[:-1], edge[1:], hole[1:]), 1), np.stack((edge[:-1], hole[1:], hole[:-1]), 1)])
    skin.flat("Slate", t, np.tile(-X, (len(t), 1)))
    frame = lambda x, g: np.array([(x, y*(w+g), z) for y, z in ((1., low-g), (1., high+g), (-1., high+g), (-1., low-g))])
    _tube(skin, [frame(stern+.05, .14), frame(stern-.055, .14), frame(stern-.065, .13), frame(stern-.065, .012)], "Stone")
    _tube(skin, [frame(stern-.065, .012), frame(stern+.60, .0)], "Seal", inward=True)
    for k in (-1., 1.):
        skin_box(skin, (stern-.070, k*(w+.070), (low+high)/2.), (.012, .030, leg), "Lamp")


def _leg(skin, b, x, y, wide=.72, long=2.3):
    """The doors of a leg that does not stand in the middle of its body."""
    at = b.under
    mid = y-float(b.line(x))
    k = float(np.interp(x, b.rows[:, 0], b.rows[:, 1]))
    s0, s1, c = (mid-wide)/k, (mid+wide)/k, mid/k
    at.panel(skin, [(x-long/2., s0), (x+long/2., s0), (x+long/2., s1), (x-long/2., s1)], "Slate", lift=.022, edge=.014, gap=0.)
    at.panel(skin, [(x-.62, c-.56/k), (x+.62, c-.56/k), (x+.62, c+.56/k), (x-.62, c+.56/k)], "Seal", lift=.024, edge=.001, deep=.001, gap=0.)
    at.screws(skin, [(x-long/2., s0), (x+long/2., s0), (x+long/2., s1), (x-long/2., s1)], pitch=.28, off=.05, lift=.022, radius=.010)


def _pontoon(skin):
    b = PONTOON
    b.dark(skin)
    b.end(skin, b.aft, "Seal")
    b.end(skin, b.bow, "Graphite")
    _belly(skin, b, (-16.38, -8.20, -3.08))
    for a0, a1 in ((-16.38, -8.20), (-8.20, -3.08)):
        plate(b.port, skin, a0, a1, 2., 3., "Slate")
        plate(b.port, skin, a0, a1, 3., 4., "Slate")
        plate(b.starboard, skin, a0, a1, 2., 3., "Slate")
    for x, y in GEAR[1:]:
        _leg(skin, b, x, y)
    strip(b.port, skin, (-13.2, 2.10), (-5.0, 2.10), .040, "Stone", .003)


def _chin(skin):
    """A gun in a blunt housing under the bridge."""
    b = CHIN
    b.dark(skin)
    b.end(skin, b.aft, "Seal")
    cap = 14.10
    for at in b.halves:
        for s0, s1 in ((2., 3.), (3., 4.)):
            plate(at, skin, 4.62, cap, s0, s1, "Ash" if s0 == 2. else "Slate")
        for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
            plate(at, skin, cap, 15.08, s0, s1, "Graphite", lift=.024, edge=.018)
    plate(b.back, skin, 4.62, cap, 4., 6., "Slate")
    _belly(skin, b, (4.62, 9.40, cap))
    strip(b.port, skin, (8.6, 2.46), (13.7, 2.46), .040, "Ember", .003)
    b.end(skin, b.bow-.0005, "Carbon")
    cannon(skin, GUN, b.bow, MUZZLE, 1.32)


def cannon(skin, centre, x, muzzle, k=1.):
    """A shroud out of a blunt end, a jacketed barrel out of the shroud. k: size over that of the Nightjar's."""
    y, z = centre
    fan = lambda q, way=X: np.stack((np.repeat(q[:1], len(q)-2, 0), q[1:-1], q[2:]), 1)
    shut = lambda q, tone: skin.flat(tone, fan(q), np.tile(X, (len(q)-2, 1)))
    sh = lambda at, w, h, p=5.: loop(at, (y, z), w*k, h*k, p, 40)
    long = (muzzle-x)*.52
    _tube(skin, [sh(x-.02, .36, .235), sh(x+.05, .36, .235), sh(x+.065, .335, .21)], "Worn")
    _tube(skin, [sh(x+.065, .32, .20), sh(x+long, .285, .18), sh(x+long+.09, .27, .165)], "Graphite")
    _tube(skin, [sh(x+long+.09, .27, .165), sh(x+long+.09, .245, .14)], "Worn")
    _tube(skin, [sh(x+long+.09, .245, .14), sh(x+long-.14, .235, .13)], "Seal", inward=True)
    shut(sh(x+long-.14, .235, .13), "Seal")
    for s in (-1., 1.):
        for t in (.30, .48, .66):
            skin_box(skin, (x+long*t, y, z+s*.195*k), (.065*k, .36*k, .022), "Seal")
    o = lambda at, r: sh(at, r, r, 2.)
    at = x+long-.14
    _tube(skin, [o(at, .105), o(muzzle-.36*k, .098)], "Carbon")
    _tube(skin, [o(muzzle-.36*k, .098), o(muzzle-.35*k, .132), o(muzzle-.12*k, .126), o(muzzle-.01, .112), o(muzzle-.01, .066)], "Slate")
    _tube(skin, [o(muzzle-.01, .066), o(muzzle-.45, .058)], "Seal", inward=True)
    shut(o(muzzle-.45, .058), "Seal")
    for d in (.28, .21, .14):
        for a in (.25, .75, 1.25, 1.75):
            c, s = math.cos(a*math.pi), math.sin(a*math.pi)
            skin_box(skin, (muzzle-d*k, y+c*.124*k, z+s*.124*k), (.030*k, .075*k, .020), "Seal", np.array([X, (0., -s, c), (0., c, s)]))


def _engines(skin, pods=((POD_IN, INNER, -23.55), (POD_OUT, OUTER, -22.15))):
    for b, (x, centre, wide, high), hot in pods:
        b.dark(skin)
        end = b.aft
        for at in b.halves:
            for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
                plate(at, skin, end+.02, hot, s0, s1, "Scorched")
                plate(at, skin, hot, b.bow-.02, s0, s1, "Graphite" if s0 < 2. else "Slate")
        nozzle(skin, x, centre, wide, high, 2.3, long=2.6, petals=22, reach=b.aft-x+.06)


def _hoop(skin, x, wide, paint, proud=.018, deep=.085, body=SHELL):
    """A frame across the glass, sill to sill, in one piece."""
    s = np.linspace(3., 7., 81)
    rows = []
    for a, lift in ((x-wide, -deep), (x-wide, proud-.008), (x-wide+.008, proud), (x+wide-.008, proud), (x+wide, proud-.008), (x+wide, -deep)):
        p, n, _, _ = body.back.frame(np.stack((np.full_like(s, a), s), 1))
        rows.append(p+n*lift)
    rows = np.array(rows)
    mid = rows.mean(0)
    for a, c in zip(rows, np.roll(rows, -1, 0)):
        t = np.concatenate([np.stack((a[:-1], a[1:], c[1:]), 1), np.stack((a[:-1], c[1:], c[:-1]), 1)])
        skin.flat(paint, t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))


def canopy_frame(body=SHELL, frames=FRAMES, glass=GLASS):
    skin = Skin()
    for x, w in zip(frames, (.070, .055, .050)):
        _hoop(skin, x, w, "Graphite", body=body)
    x = np.linspace(glass[0], glass[1], 80)
    for half, side in ((body.port, 1.), (body.starboard, -1.)):
        p = half.at(x, np.full_like(x, 3.012))
        out = Y*side
        rows = np.array([p+out*.016-Z*.028, p+out*.016+Z*.045, p-out*.006+Z*.055, p-out*.050+Z*.045, p-out*.050-Z*.028])
        mid = rows.mean(0)
        for a, b in zip(rows, np.roll(rows, -1, 0)):
            t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
            skin.flat("Graphite", t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))
    return skin


def canopy_glass(body=SHELL, frames=FRAMES):
    """Two panes, fore and aft of the frame behind the pilot, each with an inner and an outer face."""
    skin = Skin()
    s = np.linspace(3.012, 6.988, 91)
    for a0, a1, n in ((frames[0]+.060, frames[1]-.046, 40), (frames[1]+.046, frames[2]-.040, 64)):
        a = np.linspace(a0, a1, n)
        body.back.grid(skin, "Glass", a, s)
        body.back.lining(skin, a, s, .016, "Glass")
    return skin


def outside():
    skin, half = Skin(), Skin()
    _shell(skin)
    _keel(skin)
    for part in (_pontoon, _chin, _engines):
        part(half)
    # Position lamps in the widest part of the rim.
    t = np.linspace(-9.6, -8.4, 7)
    p = SHELL.port.at(t, np.full_like(t, 2.0))+Y*.014
    for a, c in zip(p[:-1], p[1:]):
        half.flat("Port", [(a+Z*.030, c+Z*.030, c-Z*.030), (a+Z*.030, c-Z*.030, a-Z*.030)], np.tile(Y, (2, 1)))
    other = half.mirrored()
    for k in (other.p, other.n):
        k["Stbd"] = k.pop("Port")
    # Radiators along the back, abaft of the turret.
    for s0, s1 in ((4.735, 4.95), (5.05, 5.265)):
        _radiator(skin, SHELL.back, -14.60, -8.00, s0, s1)
    return skin.add(half).add(other)
