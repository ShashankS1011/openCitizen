"""The outside of the Kestrel: a wide armoured back between two unequal booms. NumPy only, metres, +X forward, +Y port, +Z up.

To port the boom with the crew of two under one piece of glass, to starboard a heavier one with the rail guns and the tall
aerial. Both end short and blunt. Engines, gear, guns, turret and airlock stay where the first hull had them.
The skin is quiet: long plates, one pale line from each nose along the chine into the edge of the wing. Detail is kept for
engines, joints, landing gear, guns and the rim of the cockpit.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from .ship_lines import Blade, Body, loop, nozzle, plate, ribs, snout
    from .shrike_hull import _round, _tube, louvres, patch, port, skin_box, strip
    from .shrike_skin import Skin, Surface, pchip
except ImportError:
    from ship_lines import Blade, Body, loop, nozzle, plate, ribs, snout
    from shrike_hull import _round, _tube, louvres, patch, port, skin_box, strip
    from shrike_skin import Skin, Surface, pchip

X, Y, Z = np.eye(3)
GLASS = (6.42, 13.07)               # between the outer hoops
FRAMES = (6.45, 9.40, 13.04)        # hoops
NOZZLES = {"port": (-15.18, (3.10, .88), .66), "stbd": (-13.78, (-3.75, .96), .66)}
RAILS, MUZZLE = ((-5.08, .56), (-4.52, .56)), 15.95
CHEEKS = ((11.75, -6.22, .48), (10.90, -3.50, .36))
TURRET = (10.45, -4.80, -.44)
GEAR = ((10.20, 3.80), (-4.60, 3.80), (-3.80, -4.80), (5.80, -4.80))
LOCK = (3.15, 5.15, 1.05)           # the well of the airlock in the belly: x from, to, half-width

# x, half-width and height of: edge of the belly, chine, shoulder, edge of the spine; height of the middle of the top.
CREW = Body([
    (-14.28, .46, +.10, .84, .80, .72, 1.34, .40, 1.62, 1.66),
    (-12.60, .84, -.06, 1.24, .72, 1.05, 1.52, .60, 1.88, 1.92),
    (-10.00, 1.05, -.26, 1.50, .64, 1.28, 1.72, .74, 2.14, 2.18),
    (-6.00, 1.15, -.40, 1.62, .60, 1.36, 1.86, .80, 2.36, 2.42),
    (-1.50, 1.18, -.44, 1.66, .58, 1.38, 1.92, .82, 2.46, 2.52),
    (+2.80, 1.12, -.42, 1.58, .56, 1.28, 1.82, .80, 2.42, 2.50),
    (+5.00, 1.06, -.40, 1.50, .55, 1.12, 1.50, .70, 2.20, 2.34),
    (+6.50, 1.01, -.38, 1.44, .53, 1.03, 1.28, .62, 1.90, 2.00),
    (+8.30, .96, -.36, 1.39, .50, 1.00, 1.13, .58, 1.50, 1.60),
    (+9.53, .92, -.35, 1.35, .47, .98, 1.00, .56, 1.30, 1.38),
    (+11.43, .82, -.28, 1.20, .42, .84, .91, .48, 1.10, 1.14),
    (+12.68, .73, -.20, 1.09, .40, .75, .81, .42, .89, .91),
    (+13.23, .68, -.15, 1.03, .39, .71, .75, .40, .825, .838),
    (+13.90, .64, -.07, .97, .375, .68, .645, .39, .715, .725),
    (+14.35, .59, -.02, .89, .365, .63, .575, .37, .635, .643),
    (+14.62, .50, +.055, .77, .360, .55, .525, .33, .570, .576)],
    ((-14.28, 3.10), (-11.2, 3.42), (-8.5, 3.80), (14.7, 3.80)),
    arch=((1.50, 2.52), (3.40, 2.49), (5.20, 2.45), (6.30, 2.42), (7.40, 2.37), (8.60, 2.24), (9.60, 2.03), (10.30, 1.90), (11.43, 1.69), (12.13, 1.41), (12.73, 1.085), (13.08, .89), (13.23, .838)),
    over=((1.60, 6.30), (13.08, 13.58)))
GUNS = Body([
    (-12.88, .46, +.18, .84, .88, .72, 1.42, .40, 1.70, 1.74),
    (-11.40, .85, +.02, 1.25, .80, 1.05, 1.58, .62, 1.94, 1.98),
    (-9.00, 1.10, -.22, 1.62, .72, 1.35, 1.78, .78, 2.16, 2.20),
    (-5.80, 1.25, -.38, 1.84, .66, 1.50, 1.92, .86, 2.28, 2.32),
    (+1.80, 1.28, -.40, 1.92, .64, 1.55, 1.98, .88, 2.34, 2.38),
    (+6.00, 1.15, -.38, 1.78, .60, 1.42, 1.82, .80, 2.14, 2.18),
    (+8.40, 1.02, -.32, 1.58, .56, 1.28, 1.58, .72, 1.86, 1.90),
    (+10.80, .86, -.22, 1.30, .52, 1.05, 1.24, .62, 1.46, 1.50),
    (+12.20, .72, -.05, 1.06, .52, .87, 1.02, .54, 1.16, 1.18),
    (+13.00, .62, +.08, .91, .54, .75, .88, .48, .98, .99),
    (+13.35, .50, +.17, .74, .56, .62, .82, .42, .89, .895)],
    ((-12.88, -3.75), (-10.2, -4.28), (-7.8, -4.80), (13.4, -4.80)))
SPINE = Body([
    (-12.50, 1.10, +.32, 1.95, .74, 1.50, 1.22, .90, 1.54, 1.60),
    (-11.40, 2.10, +.02, 2.80, .72, 2.35, 1.52, 1.35, 2.02, 2.10),
    (-9.60, 2.60, -.28, 3.30, .68, 2.85, 1.80, 1.75, 2.56, 2.64),
    (-7.50, 2.75, -.46, 3.50, .62, 3.10, 1.98, 2.06, 2.98, 3.04),
    (-5.20, 2.80, -.52, 3.60, .60, 3.20, 2.02, 2.12, 3.10, 3.16),
    (-1.80, 2.80, -.54, 3.60, .58, 3.20, 2.02, 2.15, 3.14, 3.22),
    (+1.80, 2.80, -.54, 3.60, .56, 3.20, 1.98, 2.14, 3.10, 3.18),
    (+4.80, 2.70, -.52, 3.35, .54, 3.00, 1.88, 2.08, 2.99, 3.05),
    (+6.20, 2.50, -.42, 3.02, .50, 2.68, 1.62, 1.90, 2.62, 2.70),
    (+7.80, 2.05, -.26, 2.60, .44, 2.18, 1.14, 1.50, 1.92, 1.98),
    (+9.00, 1.70, -.08, 2.20, .38, 1.80, .80, 1.24, 1.26, 1.30),
    (+9.70, 1.36, +.08, 1.84, .34, 1.52, .58, 1.06, .84, .86),
    (+10.10, 1.10, +.20, 1.50, .325, 1.26, .44, .90, .56, .57)])
BODIES = (CREW, GUNS, SPINE)

# Front edge, rear edge, half thickness, from the root to the tip.
WING_P = Blade([
    (3.80, 4.60, .54, -6.80, 4.60, .50, .46), (1.60, 6.80, .76, -7.20, 6.80, .72, .34), (-1.20, 9.20, .50, -7.90, 9.20, .46, .21),
    (-2.80, 10.35, .32, -8.20, 10.35, .29, .13), (-3.90, 10.75, .22, -8.35, 10.75, .20, .07)])
WING_S = Blade([
    (5.40, -5.60, .58, -6.20, -5.60, .52, .50), (3.60, -7.60, .84, -6.60, -7.60, .78, .40), (1.40, -9.80, 1.10, -7.20, -9.80, 1.04, .32),
    (-2.20, -13.40, .64, -8.50, -13.40, .58, .21), (-6.10, -17.20, .10, -9.85, -17.20, .08, .115), (-7.50, -18.10, -.36, -10.25, -18.10, -.38, .05)])
TAIL = Blade([(-6.90, 3.95, 1.70, -11.40, 3.95, 1.70, .20), (-8.10, 4.12, 2.30, -11.55, 4.12, 2.30, .13), (-9.90, 4.58, 4.10, -12.10, 4.58, 4.10, .07), (-10.60, 4.74, 4.68, -12.20, 4.74, 4.68, .04)], (.06, .12))
AERIAL = Blade([(3.60, -5.30, 1.90, -4.30, -5.30, 1.90, .26), (2.20, -5.42, 2.60, -4.35, -5.42, 2.60, .17), (-.90, -5.82, 4.95, -4.95, -5.82, 4.95, .09), (-1.90, -5.93, 5.60, -5.10, -5.93, 5.60, .045)], (.05, .14))


def _at(blade, y=None, z=None):
    """The chart's u where the front edge passes y or z."""
    k = blade.rows[:, 1] if z is None else blade.rows[:, 2]
    v = y if z is None else z
    return float(np.interp(v, k, blade.span)) if k[-1] > k[0] else float(np.interp(-v, -k, blade.span))


def _belly(skin, body, cuts, tone="Graphite", s1=2., skip=()):
    for a0, a1 in zip(cuts[:-1], cuts[1:]):
        if (a0, a1) not in skip:
            plate(body.under, skin, a0, a1, -1., 1., tone)
        for half in body.halves:
            plate(half, skin, a0, a1, 1., s1, tone)


def _well(skin, body, x, wide=.52, long=1.95):
    """Doors of a landing leg: two leaves with a toothed joint beside the opening the leg stands in."""
    at = body.under
    z = float(body.section(x, 0.)[1][1])
    k = float(np.interp(x, body.rows[:, 0], body.rows[:, 1]))
    s = wide/k
    at.panel(skin, [(x-long/2., -s), (x+long/2., -s), (x+long/2., s), (x-long/2., s)], "Slate", lift=.020, edge=.012, gap=0.)
    at.panel(skin, [(x-.46, -s*.62), (x+.46, -s*.62), (x+.46, s*.62), (x-.46, s*.62)], "Seal", lift=.022, edge=.001, deep=.001, gap=0.)
    at.screws(skin, [(x-long/2., -s), (x+long/2., -s), (x+long/2., s), (x-long/2., s)], pitch=.22, off=.035, lift=.020)
    c = np.array((x, float(body.line(x)), z-.022))
    for r, tone in ((.40, "Carbon"), (.31, "Steel"), (.27, "Seal")):
        ring = c+np.column_stack((np.cos(np.arange(28)*math.tau/28)*r, np.sin(np.arange(28)*math.tau/28)*r, np.full(28, -.010*(1.+(r < .35)+(r < .30)*.2))))
        i = np.arange(1, 27)
        skin.flat(tone, np.stack((np.repeat(ring[:1], 26, 0), ring[i], ring[i+1]), 1), np.tile(-Z, (26, 1)))


def _radiator(skin, at, a0, a1, s0, s1):
    edge = (s1-s0)*.11
    for k0, k1 in ((s0, s0+edge), (s1-edge, s1)):
        plate(at, skin, a0, a1, k0, k1, "Slate", lift=.055, edge=.030)
    for k0, k1 in ((a0, a0+.35), (a1-.35, a1)):
        plate(at, skin, k0, k1, s0+edge, s1-edge, "Slate", lift=.030, edge=.016)
    ribs(skin, at, "Graphite", a0+.42, a1-.42, s0+edge*1.25, s1-edge*1.25, int((a1-a0-.84)/.16), high=.026)


def _crew(skin):
    """The port boom."""
    b = CREW
    b.dark(skin, [(GLASS[0], GLASS[1], 3., 5.)])
    for at in b.halves:
        at.lining(skin, np.linspace(5.8, 13.9, 48), np.linspace(0., 2.97, 22))
    cap = 14.02
    b.moulding(skin, cap)
    snout(skin, b)
    for at in b.halves:
        for a0, a1 in ((9.40, cap), (1.60, 9.40), (-6.40, 1.60), (-12.30, -6.40)):
            plate(at, skin, a0, a1, 2.24, 3., "Ash" if a0 > -10. else "Slate")
        plate(at, skin, 3.40, cap, 2., 2.24, "Stone", lift=.010, edge=.008)
        plate(at, skin, -12.30, 3.40, 2., 2.24, "Ash")
        strip(at, skin, (11.70, 2.275), (13.55, 2.275), .014, "Rose")
        port(at, skin, (13.68, 2.62), .24, .12)
        plate(at, skin, 13.24, cap, 3., 3.92, "Graphite")
        plate(at, skin, -.90, 6.42, 3., 4., "Ash")
        plate(at, skin, -9.40, -.90, 3., 4., "Ash")
        plate(at, skin, -12.30, -9.40, 3., 4., "Slate")
        for a0, a1 in ((-13.35, -12.30), (-14.26, -13.35)):
            for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
                plate(at, skin, a0, a1, s0, s1, "Graphite" if a0 > -13.4 else "Scorched")
    plate(b.back, skin, 13.24, cap, 3.92, 6.08, "Slate")
    for a0, a1, tone in ((-.90, 6.38, "Ash"), (-3.70, -.90, "Ash"), (-10.90, -9.40, "Slate"), (-12.30, -10.90, "Slate")):
        plate(b.back, skin, a0, a1, 4., 6., tone)
    # The radiator over the engine, in a frame that stands proud.
    _radiator(skin, b.back, -9.40, -3.70, 4., 6.)
    _belly(skin, b, (-12.30, -5.60, -3.60, 3.40, 9.20, 11.20, cap))
    b.under.panel(skin, [(12.30, -.52), (13.60, -.40), (13.60, .40), (12.30, .52)], "Optic", gap=0., lift=.018, edge=.014)
    for x, y in GEAR[:2]:
        _well(skin, b, x)


def _guns(skin):
    """The starboard boom."""
    b = GUNS
    b.dark(skin)
    cap = 12.55
    for at in b.halves:
        out = at is b.starboard
        for a0, a1 in ((5.40, cap), (-3.40, 5.40), (-10.20, -3.40)):
            plate(at, skin, a0, a1, 2.24, 3., "Ash")
            plate(at, skin, a0, a1, 3., 4., "Ash")
        plate(at, skin, 4.75, cap, 2., 2.24, "Stone", lift=.010, edge=.008)
        plate(at, skin, -10.20, 4.75, 2., 2.24, "Ash")
        plate(at, skin, cap, 13.34, 0., 1., "Graphite", lift=.018, edge=.014)
        for s0, s1 in ((1., 2.), (2., 3.), (3., 4.)):
            plate(at, skin, cap, 13.34, s0, s1, "Graphite", lift=.018, edge=.014)
        for a0, a1 in ((-11.90, -10.20), (-12.86, -11.90)):
            for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
                plate(at, skin, a0, a1, s0, s1, "Graphite" if a0 > -12. else "Scorched")
        port(at, skin, (11.90, 2.66), .26, .13)
        if out:
            # The listening gear: three dark windows in a raised frame, an aerial of fine ribs behind it.
            at.panel(skin, [(8.60, 2.42), (10.70, 2.42), (10.50, 2.92), (8.80, 2.92)], "Slate", lift=.040, edge=.030, gap=0.)
            for x in (9.08, 9.66, 10.22):
                patch(at, skin, (x, 2.66), .46, .36, "Optic", clip=.05, lift=.043, edge=.004, deep=.002)
    for a0, a1, tone in ((5.40, cap, "Ash"), (-3.40, 5.40, "Ash"), (-10.20, -8.90, "Slate")):
        plate(b.back, skin, a0, a1, 4., 6., tone)
    plate(b.back, skin, cap, 13.34, 4., 6., "Graphite", lift=.018, edge=.014)
    _radiator(skin, b.back, -8.90, -3.40, 4., 6.)
    _belly(skin, b, (-10.20, -4.80, -2.80, 4.80, 6.80, cap))
    for x, y in GEAR[2:]:
        _well(skin, b, x)
    # The rail guns: the end of the boom is a frame, a shroud comes out of it, the rails out of the shroud.
    y0, z0 = -4.80, .56
    b.end(skin, b.bow-.0005, "Carbon")
    sh = lambda x, w, h: loop(x, (y0, z0), w, h, 6., 40)
    _tube(skin, [sh(13.34, .500, .205), sh(13.40, .500, .205), sh(13.41, .47, .180)], "Worn")
    _tube(skin, [sh(13.41, .455, .165), sh(14.62, .435, .150), sh(14.70, .420, .138)], "Graphite")
    _tube(skin, [sh(14.70, .420, .138), sh(14.70, .395, .115)], "Worn")
    _tube(skin, [sh(14.70, .395, .115), sh(14.52, .385, .108)], "Seal", inward=True)
    p = sh(14.52, .385, .108)
    skin.flat("Seal", np.stack((np.repeat(p[:1], 38, 0), p[1:39], p[2:40]), 1), np.tile(X, (38, 1)))
    for x in np.linspace(13.62, 14.42, 6):
        for k in (-1., 1.):
            skin_box(skin, (x, y0, z0+k*.156), (.050, .50, .020), "Seal")
    for y, z in RAILS:
        # Two rails in a jacket, held by three clamps, with a heavy block at the muzzle.
        tube = lambda x, w, h: loop(x, (y, z), w, h, 7., 32)
        _tube(skin, [tube(14.50, .088, .078), tube(15.62, .080, .070)], "Carbon")
        for x in (14.92, 15.24, 15.54):
            _tube(skin, [tube(x, .084, .074), tube(x+.008, .100, .090), tube(x+.082, .100, .090), tube(x+.090, .084, .074)], "Gun")
        _tube(skin, [tube(15.62, .080, .070), tube(15.63, .112, .098), tube(15.90, .108, .094), tube(MUZZLE-.01, .100, .086), tube(MUZZLE-.01, .078, .036)], "Slate")
        _tube(skin, [tube(MUZZLE-.01, .078, .036), tube(15.60, .070, .032)], "Seal", inward=True)
        q = tube(15.60, .070, .032)
        skin.flat("Seal", np.stack((np.repeat(q[:1], 30, 0), q[1:31], q[2:32]), 1), np.tile(X, (30, 1)))
        for k in (-1., 1.):
            for x in (15.70, 15.77, 15.84):
                skin_box(skin, (x, y+k*.108, z), (.030, .012, .100), "Seal")
    # Rotary guns, one on each flank, let into the armour; only the muzzles look out.
    for x, y, z in CHEEKS:
        side = -1. if y < -4.8 else 1.
        o = lambda at, w, h, dy=0.: loop(at, (y+side*dy, z), w, h, 4.5, 28)
        _tube(skin, [o(x-3.9, .06, .10, -.22), o(x-3.0, .20, .20, -.10), o(x-1.5, .24, .22), o(x-.55, .215, .20), o(x-.40, .19, .175)], "Graphite", cap=(0,))
        _tube(skin, [o(x-.40, .19, .175), o(x-.40, .150, .140)], "Worn")
        _tube(skin, [o(x-.40, .150, .140), o(x-.75, .140, .130)], "Seal", inward=True)
        q = o(x-.75, .140, .130)
        skin.flat("Seal", np.stack((np.repeat(q[:1], 26, 0), q[1:27], q[2:28]), 1), np.tile(X, (26, 1)))
        for k in range(5):
            a = k*math.tau/5.
            c = (y+.062*math.cos(a), z+.062*math.sin(a))
            _tube(skin, [_round(c, .022, x-.75, 12), _round(c, .022, x-.015, 12), _round(c, .017, x-.010, 12)], "Gun")
            _tube(skin, [_round(c, .017, x-.010, 12), _round(c, .012, x-.060, 12)], "Seal", inward=True)
        for at in (x-.42, x-.14):
            _tube(skin, [_round((y, z), .096, at, 24), _round((y, z), .100, at+.006, 24), _round((y, z), .100, at+.044, 24), _round((y, z), .096, at+.050, 24), _round((y, z), .040, at+.050, 24)], "Gun")
        for d in (2.5, 2.2, 1.9):
            skin_box(skin, (x-d, y+side*.225, z), (.10, .040, .16), "Seal")
    # The collar the turret hangs in.
    x, y, z = TURRET
    ring = lambda r, h: np.column_stack((x+r*np.cos(np.arange(40)*math.tau/40), y+r*np.sin(np.arange(40)*math.tau/40), np.full(40, h)))
    rows = np.array([ring(.66, -.16), ring(.64, -.30), ring(.58, -.40), ring(.56, z-.004)])
    for a, c, tone in zip(rows[:-1], rows[1:], ("Slate", "Graphite", "Carbon")):
        t = np.concatenate([np.stack((a, np.roll(a, -1, 0), np.roll(c, -1, 0)), 1), np.stack((a, np.roll(c, -1, 0), c), 1)])
        skin.flat(tone, t, t.mean(1)-np.array((x, y, z+.4)))
    i = np.arange(1, 39)
    skin.flat("Seal", np.stack((np.repeat(rows[-1][:1], 38, 0), rows[-1][i], rows[-1][i+1]), 1), np.tile(-Z, (38, 1)))


def _spine(skin):
    """The back between the booms, over the cabin."""
    b = SPINE
    b.dark(skin, [(LOCK[0], LOCK[1], 0., LOCK[2]/2.72)])
    cap = 9.42
    b.moulding(skin, cap)
    snout(skin, b, ((-.34, .085), (-.12, .085), (.12, .085), (.34, .085)))
    b.back.panel(skin, [(9.56, 3.75), (9.86, 3.85), (9.86, 6.15), (9.56, 6.25)], "Optic", gap=0., edge=.003, lift=.003)
    for at in b.halves:
        for a0, a1, tone in ((4.95, cap, "Ash"), (-1.25, 4.95, "Ash"), (-7.45, -1.25, "Ash"), (-12.05, -7.45, "Slate")):
            plate(at, skin, a0, a1, 2., 3., tone)
            plate(at, skin, a0, a1, 3., 4., tone)
        # One long tile of armour along each edge of the deck, thick enough to throw a shadow.
        at.panel(skin, [(-7.45, 4.02), (4.95, 4.02), (4.55, 4.40), (-7.05, 4.40)], "Slate", lift=.085, edge=.045)
        plate(at, skin, -7.45, 4.95, 4.40, 4.60, "Graphite")
        louvres(skin, at, (-11.85, -10.5), (3.15, 3.80), 12, "Scorched")
    for a0, a1, tone in ((4.95, cap, "Ash"), (-9.60, -7.45, "Slate"), (-12.05, -9.60, "Slate")):
        plate(b.back, skin, a0, a1, 4., 6., tone)
    # The channel down the middle: heat sinks before and behind the trunk that ties the booms together.
    for a0, a1 in ((3.90, 4.95), (-1.75, -.35), (-7.45, -6.40)):
        plate(b.back, skin, a0, a1, 4.60, 5.40, "Slate", lift=.030, edge=.020)
    for a0, a1 in ((-.35, 3.90), (-6.40, -1.75)):
        ribs(skin, b.back, "Graphite", a0+.08, a1-.08, 4.64, 5.36, int((a1-a0)/.155), high=.030)
    for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
        for at in b.halves:
            plate(at, skin, -12.48, -12.05, s0, s1, "Scorched")
    b.end(skin, b.aft, "Seal")
    # Slats across the stern.
    for z in np.linspace(.56, 1.36, 6):
        w = float(np.interp(z, (.32, .74, 1.22, 1.54), (1.0, 1.75, 1.35, .80)))
        skin_box(skin, (-12.52, 0., z), (.09, 2.*w, .045), "Scorched", np.array([(.88, 0., -.47), (0., 1., 0.), (.47, 0., .88)]))
    _belly(skin, b, (-12.05, -5.80, 2.60))
    _belly(skin, b, (5.70, cap))
    q = LOCK[2]/2.72
    for at in b.halves:
        plate(at, skin, 2.60, 5.70, 1., 2., "Graphite")
        plate(at, skin, LOCK[0], LOCK[1], q, 1., "Graphite")
    for a0, a1 in ((2.60, LOCK[0]), (LOCK[1], 5.70)):
        plate(b.under, skin, a0, a1, -1., 1., "Graphite")
    # A frame round the airlock, with the lamp strip people find it by.
    for side in (-1., 1.):
        b.under.panel(skin, [(LOCK[0]-.02, side*q), (LOCK[1]+.02, side*q), (LOCK[1]+.02, side*(q+.055)), (LOCK[0]-.02, side*(q+.055))], "Stone", gap=0., lift=.022, edge=.012)
        strip(b.under, skin, (LOCK[0]+.25, side*(q+.027)), (LOCK[1]-.25, side*(q+.027)), .018, "Lamp", .025)
    for x in (LOCK[0]-.09, LOCK[1]+.09):
        b.under.panel(skin, [(x-.07, -q-.055), (x+.07, -q-.055), (x+.07, q+.055), (x-.07, q+.055)], "Stone", gap=0., lift=.022, edge=.012)


def _wing(skin, blade, u0, breaks, flaps, tip, glow, jets):
    """One wing: two or three calm fields that fold against each other, a spar line, flaps with their actuators."""
    rear, chord = .74, blade.chord
    lead = lambda u: blade.lead(.15, u)
    end = blade.tip-.03
    blade.dark(skin)
    for at, over in ((blade.over, True), (blade.beneath, False)):
        edges = (u0, *breaks, tip)
        for k, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
            tone = "Graphite" if not over else "Slate" if b == tip else "Ash"
            at.panel(skin, [*blade.row(a, b, lead), *blade.row(a, b, lambda u: rear)[::-1]], tone, lift=.004)
            strip(at, skin, (.42, a+.12), (.42, b-.12), .034, "Carbon", .0056)
        for a, b in zip(flaps[:-1], flaps[1:]):
            m = lambda u: 1.-.055/chord(u)
            at.panel(skin, [*blade.row(a, b, lambda u: rear+.004), *blade.row(a, b, m)[::-1]], "Graphite", gap=.013)
            at.panel(skin, [*blade.row(a, b, m), *blade.row(a, b, lambda u: .9985)[::-1]], "Carbon", gap=.003, edge=.002)
            patch(at, skin, (rear-.004, (a+b)/2.), .92, .17, "Carbon", clip=.05, lift=.038, edge=.026)
        at.panel(skin, [*blade.row(tip, end, lead), *blade.row(tip, end, lambda u: .9985)[::-1]], "Graphite", edge=.003)
        strip(at, skin, (.10, tip-.06), (.97, tip-.06), .040, "Wine", .0056)
        for f, u in jets:
            port(at, skin, (f, u), .28, .14)
    blade.shut(skin)
    blade.armour(skin, u0, tip, .17, (1.15, .55), glow)


def _pod(skin, x0, x1, y, z, wide, high):
    """A long store under the wing, with a window in its blunt front."""
    c = (y, z)
    o = lambda x, k, dz=0.: loop(x, (y, z+dz), wide*k, high*k, 3.2, 40)
    long = x1-x0
    _tube(skin, [o(x0, .30, .05), o(x0+.03, .36, .05), o(x0+long*.16, .72, .02), o(x0+long*.36, .98), o(x0+long*.42, 1.)], "Slate", cap=(0,))
    _tube(skin, [o(x0+long*.424, 1.), o(x0+long*.74, 1.)], "Graphite")
    _tube(skin, [o(x0+long*.744, 1.), o(x0+long*.90, .92), o(x1-.10, .80), o(x1, .70)], "Slate")
    _tube(skin, [o(x0+long*.36, .965), o(x0+long*.80, .965)], "Seal")
    _tube(skin, [o(x1, .70), o(x1+.012, .66), o(x1+.012, .60)], "Stone")
    _tube(skin, [o(x1+.012, .60), o(x1-.05, .58)], "Seal", inward=True)
    p = o(x1-.05, .58)
    skin.flat("Optic", np.stack((np.repeat(p[:1], 38, 0), p[1:39], p[2:40]), 1), np.tile(X, (38, 1)))
    for k in np.linspace(.47, .69, 5):
        skin_box(skin, (x0+long*k, y-wide*.985, z), (.12, .035, high*.9), "Seal")


def _blades(skin):
    u = lambda y: _at(WING_P, y)
    _wing(skin, WING_P, u(5.15), (u(7.25), ), (u(5.75), u(7.25), u(8.95), u(10.2)), u(10.25), (u(7.5), u(9.0)), ((.50, u(9.75)), ))
    v = lambda y: _at(WING_S, y)
    _wing(skin, WING_S, v(-6.35), (v(-9.80), v(-13.40)), (v(-6.9), v(-9.7), v(-13.3), v(-16.9)), v(-17.0), (v(-10.0), v(-12.2)), ((.50, v(-16.2)), ))
    for blade, foot, tone in ((TAIL, 2.30, "Slate"), (AERIAL, 2.60, "Slate")):
        blade.dark(skin, .009)
        lead, tail = lambda k: blade.lead(.15, k), lambda k: 1.-.07/blade.chord(k)
        f, end = _at(blade, z=foot), blade.tip-.02
        for at in blade.faces:
            at.panel(skin, [*blade.row(0., f, lead), *blade.row(0., f, tail)[::-1]], "Graphite", lift=.014, edge=.010)
            top = _at(blade, z=blade.rows[-2, 2])
            at.panel(skin, [*blade.row(f, top, lead), *blade.row(f, top, tail)[::-1]], tone, lift=.004)
            at.panel(skin, [*blade.row(top, end, lead), *blade.row(top, end, tail)[::-1]], "Graphite", lift=.004)
            strip(at, skin, (.16, top-.07), (.96, top-.07), .034, "Wine", .0056)
            at.panel(skin, [*blade.row(0., end, tail), *blade.row(0., end, lambda k: .9985)[::-1]], "Carbon", gap=.004, edge=.002)
            if blade is AERIAL:
                # The aerial itself: one dark window, flush in the skin.
                a, b = _at(blade, z=2.95), _at(blade, z=4.55)
                at.panel(skin, [(.24, a), (.80, a), (.76, b), (.30, b)], "Carbon", lift=.012, edge=.006, gap=.012)
        blade.shut(skin)
        blade.armour(skin, _at(blade, z=blade.rows[0, 2]+.45), end, .17, (1.1, .5))
    _pod(skin, -4.6, .9, -9.80, .30, .34, .30)
    skin_box(skin, (-1.9, -9.80, .66), (2.6, .12, .40), "Graphite")
    for blade, tone, way in ((WING_P, "Port", Y), (WING_S, "Stbd", -Y)):
        t = np.linspace(blade.tip-.42, blade.tip-.06, 6)
        p = blade.over.at(np.full_like(t, .010), t)
        for a, b in zip(p[:-1], p[1:]):
            skin.flat(tone, [(a+Z*.014, b+Z*.014, b-Z*.014+X*.004), (a+Z*.014, b-Z*.014+X*.004, a-Z*.014+X*.004)], np.tile(X, (2, 1)))


def _mouths(skin):
    """The intakes: raked mouths on the outer flanks ahead of the wings, standing off the hull."""
    for body, side, x1 in ((CREW, 1., 5.35), (GUNS, -1., 7.10)):
        def ring(x, grow, back=0.):
            _, q = body.section(np.array(min(x, body.bow)), np.array(2.45))
            hull = float(body.line(x))+side*float(q[0])
            t = np.clip((x1-x)/4.6, 0., 1.)
            y0, y1, z0, z1 = .09-.35*t*t, .72-.42*t*t, .74+.02*t, 1.42-.16*t
            p = np.array([(y0, z0+.06), (y0+.06, z0), (y1-.16, z0), (y1-.02, z0+.13), (y1-.06, z1-.12), (y1-.17, z1), (y0+.06, z1), (y0, z1-.06)])
            c = p.mean(0)
            p = c+(p-c)*(1.+grow/np.linalg.norm(p-c, axis=1)[:, None])
            rake = (p[:, 1]-z0)/(z1-z0)*.50-.22*(p[:, 0]-y0)/(y1-y0)
            return np.column_stack((np.full(8, x)+rake*back, hull+side*p[:, 0], p[:, 1]))
        _tube(skin, [ring(x, 0.) for x in np.linspace(x1-4.6, x1-2.2, 7)], "Graphite", cap=(0,))
        _tube(skin, [ring(x, 0.) for x in np.linspace(x1-2.19, x1-1.0, 4)], "Slate")
        _tube(skin, [ring(x1-.99, 0.), ring(x1-.13, 0., 1.)], "Ash")
        _tube(skin, [ring(x1-.12, .004, 1.), ring(x1-.012, .002, 1.), ring(x1, -.010, 1.), ring(x1-.004, -.024, 1.)], "Stone")
        _tube(skin, [ring(x1-.004, -.024, 1.), ring(x1-.12, -.036, 1.), ring(x1-1.2, -.055), ring(x1-2.0, -.065)], "Seal", inward=True)
        fan = ring(x1-1.7, -.06)
        i = np.arange(1, 7)
        skin.flat("Carbon", np.stack((np.repeat(fan[:1], 6, 0), fan[i], fan[i+1]), 1), np.tile(X, (6, 1)))
        at = ring(x1-1.05, 0.)
        for y in np.linspace(at[:, 1].min()+.12, at[:, 1].max()-.12, 5):
            skin_box(skin, (x1-1.05, y, 1.08), (.40, .016, .62), "Graphite")


def _saddles(skin):
    """Fairings that close the valleys between the back and the booms and sink away at both ends."""
    for mine, body, x0, x1 in ((SPINE.port, CREW.starboard, -9.9, 5.6), (SPINE.starboard, GUNS.port, -9.9, 7.4)):
        def at(x, t):
            x, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(t, float))
            f = np.minimum(np.clip((x-x0)/3.4, 0., 1.), np.clip((x1-x)/3.8, 0., 1.))[..., None]
            low, high = body.at(x, np.full_like(x, 3.60)), mine.at(x, np.full_like(x, 3.62))
            return high+(low-high)*(t[..., None]*1.10-.05)-Z*(.10*np.sin(np.pi*t)[..., None]+1.10*(1.-f)**2)
        web = Surface(at, (.14, .12), side=1.)
        _, n, _, _ = web.frame([(-1., .5)])
        web.side = 1. if n[0][2] > 0. else -1.
        web.grid(skin, "Seal", np.linspace(x0, x1, 70), np.linspace(0., 1., 9), .013)
        cuts = np.linspace(x0+.1, x1-.1, 4)
        for a, b in zip(cuts[:-1], cuts[1:]):
            web.panel(skin, [(a, .02), (b, .02), (b, .98), (a, .98)], "Slate", lift=.004)


def _hoop(skin, x, wide, paint, proud=.014, deep=.055):
    """A frame across the glass, sill to sill, in one piece."""
    s = np.linspace(3., 7., 61)
    rows = []
    for a, lift in ((x-wide, -deep), (x-wide, proud-.006), (x-wide+.006, proud), (x+wide-.006, proud), (x+wide, proud-.006), (x+wide, -deep)):
        p, n, _, _ = CREW.back.frame(np.stack((np.full_like(s, a), s), 1))
        rows.append(p+n*lift)
    rows = np.array(rows)
    mid = rows.mean(0)
    for a, c in zip(rows, np.roll(rows, -1, 0)):
        t = np.concatenate([np.stack((a[:-1], a[1:], c[1:]), 1), np.stack((a[:-1], c[1:], c[:-1]), 1)])
        skin.flat(paint, t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))


def canopy_frame():
    skin = Skin()
    for x, w in zip(FRAMES, (.035, .030, .028)):
        _hoop(skin, x, w, "Graphite")
    x = np.linspace(GLASS[0], GLASS[1], 60)
    for half, side in ((CREW.port, 1.), (CREW.starboard, -1.)):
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
    s = np.linspace(3.012, 6.988, 67)
    for a0, a1, n in ((FRAMES[0]+.03, FRAMES[1]-.025, 40), (FRAMES[1]+.025, FRAMES[2]-.02, 60)):
        a = np.linspace(a0, a1, n)
        CREW.back.grid(skin, "Glass", a, s)
        A, S = np.meshgrid(a, s, indexing="ij")
        p, m, _, _ = CREW.back.frame(np.stack((A, S), -1).reshape(-1, 2))
        p, m = (p-m*.012).reshape(*A.shape, 3), -m.reshape(*A.shape, 3)
        lo, hi = slice(None, -1), slice(1, None)
        for v in (((lo, lo), (hi, lo), (hi, hi)), ((lo, lo), (hi, hi), (lo, hi))):
            skin.tris("Glass", np.stack([p[k].reshape(-1, 3) for k in v], 1), np.stack([m[k].reshape(-1, 3) for k in v], 1))
    return skin


def outside():
    skin = Skin()
    _spine(skin)
    _crew(skin)
    _guns(skin)
    _blades(skin)
    _mouths(skin)
    _saddles(skin)
    for x, centre, r in NOZZLES.values():
        nozzle(skin, x, centre, r, r, long=1.7, petals=15)
    return skin
