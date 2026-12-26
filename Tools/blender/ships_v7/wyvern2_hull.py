"""The outside of the second Wyvern: one body from a short blunt nose to the ramp, an arrow from above. NumPy only.

The first one had been worked over so often that every surface carried something. This one starts again from the idea of
the ship: a courier with a cabin for two, a hold with a ramp, two big engines sunk into its shoulders, swept wings that
hang a little and turn up at the tips, two canted fins. The rooms, the ramp, the gear, the turret and the service bay
keep their places. Large calm plates; detail at the engines, the joints, the gear and around the glass, nowhere else.

Metres, +X forward, +Y port, +Z up, the cabin floor is z = 0.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from .ship_lines import Blade, Body, loop, nozzle, plate, ribs, snout
    from .shrike_hull import _round, _tube, louvres, patch, port, skin_box, strip
    from .shrike_skin import Skin, Surface
except ImportError:
    from ship_lines import Blade, Body, loop, nozzle, plate, ribs, snout
    from shrike_hull import _round, _tube, louvres, patch, port, skin_box, strip
    from shrike_skin import Skin, Surface

X, Y, Z = np.eye(3)
TIP, STERN = 10.02, -6.92
# x, belly edge (y, z), chine (y, z), shoulder (y, z), spine edge (y, z), top. The chine is the arrow; the shoulder is
# where the cabin rises out of the deck.
HULL = [
    (STERN, 2.60, .06, 4.10, .80, 2.05, 1.34, 1.56, 2.42, 2.50),
    (-6.20, 2.95, -.14, 4.55, .72, 2.17, 1.33, 1.63, 2.63, 2.72),
    (-4.60, 3.62, -.37, 4.95, .62, 2.31, 1.32, 1.70, 2.80, 2.91),
    (-3.10, 3.97, -.45, 4.98, .57, 2.37, 1.31, 1.72, 2.86, 2.98),
    (-1.30, 3.97, -.45, 4.80, .52, 2.40, 1.30, 1.73, 2.89, 3.02),
    (+0.60, 3.50, -.45, 4.25, .47, 2.42, 1.28, 1.80, 2.90, 3.03),
    (+2.20, 3.02, -.45, 3.50, .43, 2.42, 1.25, 1.83, 2.88, 3.01),
    (+3.25, 2.87, -.45, 3.10, .42, 2.40, 1.22, 1.84, 2.81, 2.95),
    (+4.20, 2.80, -.45, 3.02, .40, 2.24, 1.16, 1.70, 2.70, 2.84),
    (+5.10, 2.18, -.45, 2.62, .32, 1.99, 1.09, 1.50, 2.48, 2.62),
    (+6.70, 1.55, -.45, 2.12, .25, 1.60, .98, 1.10, 1.70, 1.90),
    (+8.20, 1.29, -.42, 1.82, .20, 1.36, .82, .86, 1.02, 1.05),
    (+9.00, 1.20, -.36, 1.68, .17, 1.22, .69, .77, .84, .86),
    (+9.40, 1.17, -.28, 1.60, .155, 1.19, .575, .75, .705, .72),
    (+9.72, 1.16, -.18, 1.52, .145, 1.195, .47, .735, .565, .58),
    (+9.91, 1.17, -.09, 1.44, .14, 1.20, .40, .72, .475, .487),
    (TIP, 1.17, .00, 1.32, .14, 1.17, .335, .70, .395, .40)]
BROKEN = (0., .12, .020, .10, .13, .30)
ARCH = [(3.60, 2.95), (4.20, 2.90), (5.00, 2.77), (5.80, 2.57), (6.60, 2.30), (7.40, 1.93), (8.20, 1.47), (8.80, 1.09), (9.10, .90), (9.30, .80)]
GLASS = (5.28, 8.95)
HOOP, BAR = 6.20, 4.10            # behind the pilot's eye (6.7), and where round the arch the two bars run (3 sill, 5 crown)
# An engine, from its middle line: the same six points. A shoulder that swells behind the intake and draws in to the nozzle;
# flat outside, low at the back, its keel buried in the deck.
ENGINE_AT, INTAKE, EXHAUST = 4.05, 4.30, -8.70
ENGINE = [
    (EXHAUST, .50, .76, .79, 1.20, .76, 1.84, .48, 2.24, 2.27),
    (-7.60, .58, .62, .93, 1.14, .87, 1.91, .55, 2.35, 2.39),
    (-5.60, .70, .42, 1.10, 1.05, .98, 1.98, .62, 2.48, 2.53),
    (-2.60, .78, .32, 1.21, 1.00, 1.06, 2.00, .68, 2.56, 2.61),
    (+0.40, .80, .32, 1.20, 1.00, 1.07, 1.96, .72, 2.50, 2.55),
    (+2.40, .80, .42, 1.13, 1.04, 1.04, 1.85, .76, 2.30, 2.34),
    (+3.60, .80, .54, 1.05, 1.08, 1.00, 1.74, .79, 2.09, 2.12),
    (INTAKE, .80, .60, 1.01, 1.10, .97, 1.67, .79, 1.95, 1.97)]
RAKE, SWEEP = .55, .62      # the upper lip of the intake stands ahead of the lower one, the inner ahead of the outer
# Front edge, rear edge, half thickness. The first metre is the root that grows out of the engine.
WING = [
    ((3.40, 4.55, 1.34), (-7.00, 4.55, 1.34), .62),
    ((2.15, 5.20, 1.36), (-6.72, 5.20, 1.40), .44),
    ((1.10, 5.80, 1.38), (-6.62, 5.80, 1.40), .31),
    ((-.15, 6.80, 1.27), (-6.82, 6.80, 1.27), .235),
    ((-3.45, 9.75, .85), (-7.55, 9.75, .85), .135),
    ((-3.98, 10.20, .85), (-7.70, 10.20, .85), .110),
    ((-4.85, 10.58, 1.06), (-7.94, 10.58, 1.06), .080),
    ((-6.30, 10.95, 1.82), (-8.36, 10.95, 1.82), .040)]
FIN = [
    ((-3.05, 4.42, 2.20), (-8.20, 4.42, 2.10), .19),
    ((-4.35, 4.60, 2.62), (-8.40, 4.60, 2.62), .125),
    ((-7.05, 5.74, 4.20), (-9.18, 5.74, 4.20), .058),
    ((-7.72, 5.93, 4.47), (-9.28, 5.93, 4.47), .036)]


def rows(table):
    return [(*a, *b, t) for a, b, t in table]


HULL_AT = Body(HULL, broken=BROKEN, arch=ARCH, over=((3.7, 5.3), (8.9, 9.25)), step=(.16, .125), curve=(.80, .90))


class Engine(Body):
    """The intake is cut on a slant: the front of the body leans forward with height."""

    def _lean(self, p):
        k = np.clip((p[..., 0]-1.2)/(INTAKE-1.2), 0., 1.)**2
        return p+X*(k*(RAKE*(p[..., 2]-1.28)/.70-SWEEP*(p[..., 1]-ENGINE_AT+.75)/1.6))[..., None]

    def _half(self, x, s, side):
        return self._lean(super()._half(x, s, side))

    def _over(self, x, s):
        return self._lean(super()._over(x, s))

    def _below(self, x, s):
        return self._lean(super()._below(x, s))


ENGINE_PORT = Engine(ENGINE, middle=((0., ENGINE_AT),), broken=(0., .16, .16, .20, .13, .30), step=(.16, .125))
WING_PORT, FIN_PORT = Blade(rows(WING), step=(.05, .20)), Blade(rows(FIN))


# Openings: the glass, the service bay to port, the doorway in the stern, the wells of the gear.
CAP = 9.30
BAY = (2.42, 4.08, 1.19, 2.17)
DOOR = (1.27, -.16, 2.30)                       # half width, floor and head
NOSE_WELL, MAIN_WELL = (6.86, 8.04, .56), (-3.04, -1.36, 2.55, 3.75)       # x, half width; x, y from and to
NOZZLE = (-9.65, (ENGINE_AT, 1.50), .665, .625)
GUNS = {"chin": (9.84, 1.27, -.105), "wing": (2.86, 5.30, 1.363)}
HINGE = .735                                    # the flaps, as a share of the chord
FLAPS = ((5.18, 6.94), (6.98, 9.06))


def hoop(skin, x, wide, paint, *, s0=3., proud=.014, deep=.055):
    """A frame around the arch, both halves in one."""
    s = np.linspace(s0, 10.-s0, 65)
    rows = []
    for a, lift in ((x-wide, -deep), (x-wide, proud-.006), (x-wide+.006, proud), (x+wide-.006, proud), (x+wide, proud-.006), (x+wide, -deep)):
        p, n, _, _ = HULL_AT.back.frame(np.stack((np.full_like(s, a), s), 1))
        rows.append(p+n*lift)
    rows = np.array(rows)
    mid = rows.mean(0)
    for a, c in zip(rows, np.roll(rows, -1, 0)):
        t = np.concatenate([np.stack((a[:-1], a[1:], c[1:]), 1), np.stack((a[:-1], c[1:], c[:-1]), 1)])
        skin.flat(paint, t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))


def _hull(skin):
    """Nose, flanks, cabin and belly. One long pale line runs from the nose along the chine under the engine."""
    b = HULL_AT
    g0, g1 = GLASS
    under = lambda x, y: y/float(np.interp(x, b.rows[:, 0], b.rows[:, 1]))
    m0, m1, my0, my1 = MAIN_WELL
    n0, n1, ny = NOSE_WELL
    main, nose = (under((m0+m1)/2., my0), under((m0+m1)/2., my1)), under((n0+n1)/2., ny)
    windows = [(g0, g1, 3., 5.), (m0, m1, *main), (n0, n1, 0., nose)]
    for half in b.halves:
        a = sorted({b.aft, b.bow, *(w[0] for w in windows), *(w[1] for w in windows), *BAY[:2]})
        for a0, a1 in zip(a[:-1], a[1:]):
            shut = sorted((w[2], w[3]) for w in (*windows, *([BAY] if half is b.port else [])) if w[0] < a1-1.e-6 and w[1] > a0+1.e-6)
            s0 = 0.
            for lo, hi in (*shut, (5., 5.)):
                if lo > s0+1.e-6:
                    half.grid(skin, "Seal", np.linspace(a0, a1, max(3, int((a1-a0)/.16))), np.linspace(s0, lo, max(2, int((lo-s0)*8))), .014)
                s0 = max(s0, hi)
    b.moulding(skin, CAP)
    snout(skin, b, lenses=((-.44, .10), (0., .12), (.44, .10)))
    for at in b.halves:
        to_port = at is b.port
        # The chine: armour ahead of the engine, plain behind it.
        plate(at, skin, 4.36, CAP, 2., 2.26, "Stone", lift=.012, edge=.010)
        plate(at, skin, -6.00, 2.14, 2., 2.26, "Graphite")
        # The deck between chine and cabin. To port the bay is cut into it.
        plate(at, skin, 6.62, CAP, 2.26, 3., "Ash")
        plate(at, skin, 4.10, 6.62, 2.26, 3., "Ash")
        plate(at, skin, 2.30, 4.10, 2.26, 3., "Ash")
        plate(at, skin, -6.00, 2.30, 2.26, 3., "Graphite")
        # The sill of the glass runs on along the foot of the cabin.
        plate(at, skin, -6.00, g0+.06, 2.955, 3.055, "Graphite", lift=.022, edge=.014, gap=0.)
        # Below the chine the hull is dark.
        for a0, a1 in ((7.60, CAP), (4.36, 7.60), (-1.36, 2.14), (-6.00, -1.36)):
            plate(at, skin, a0, a1, 1., 2., "Graphite")
        # The service bay to port, its twin to starboard is a fixed cover: a thick frame, and nothing else on this side.
        a0, a1, s0, s1 = BAY
        at.panel(skin, [(2.14, 1.), (4.36, 1.), (4.36, s0), (2.14, s0)], "Slate", lift=.018, edge=.014)
        at.panel(skin, [(2.14, s1), (4.36, s1), (4.36, 2.26), (2.14, 2.26)], "Slate", lift=.018, edge=.014)
        for k0, k1 in ((2.14, a0), (a1, 4.36)):
            at.panel(skin, [(k0, s0), (k1, s0), (k1, s1), (k0, s1)], "Slate", lift=.018, edge=.014)
        if not to_port:
            q = plate(at, skin, a0, a1, s0, s1, "Graphite", lift=.006)
            at.screws(skin, q, pitch=.16, lift=.006)
        # Cabin: three plates a side, rising to the spine.
        for a0, a1 in ((2.60, g0-.05), (-2.30, 2.60), (-6.00, -2.30)):
            plate(at, skin, a0, a1, 3., 4., "Ash")
        port(at, skin, (8.96, 2.62), .24, .12)
        # The stern: one ring of thick plate around the doorway.
        for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.)):
            plate(at, skin, STERN+.02, -6.00, s0, s1, "Slate", lift=.022, edge=.018)
        # Belly, laid around the wells.
        for a0, a1 in ((n1, CAP), (4.10, n0), (-1.36, 4.10), (-6.00, m0)):
            plate(at, skin, a0, a1, 0., 1., "Graphite")
        plate(at, skin, n0, n1, nose, 1., "Graphite")
        plate(at, skin, m0, m1, 0., main[0], "Graphite")
        plate(at, skin, m0, m1, main[1], 1., "Graphite")
    # Across the top in one piece. A dark spine with the radiator sunk into it runs from the glass to the ramp.
    plate(b.back, skin, GLASS[1]+.12, CAP, 3., 7., "Graphite")
    for s0, s1 in ((4., 4.52), (5.48, 6.)):
        for a0, a1 in ((2.60, g0-.05), (-2.30, 2.60), (-6.00, -2.30)):
            plate(b.back, skin, a0, a1, s0, s1, "Ash")
    plate(b.back, skin, 1.90, g0-.05, 4.52, 5.48, "Graphite")
    plate(b.back, skin, -.60, 1.90, 4.52, 5.48, "Graphite")
    for s0, s1 in ((4.52, 4.60), (5.40, 5.48)):
        plate(b.back, skin, -5.40, -.60, s0, s1, "Slate", lift=.020, edge=.014)
    ribs(skin, b.back, "Graphite", -5.30, -.70, 4.62, 5.38, 30, high=.012)
    plate(b.back, skin, -6.00, -5.40, 4.52, 5.48, "Graphite")
    plate(b.back, skin, STERN+.02, -6.00, 4., 6., "Slate", lift=.022, edge=.018)
    # The seat of the turret.
    for r, lift, tone in ((.52, .012, "Slate"), (.44, .022, "Carbon")):
        p, _, _, _ = b.back.frame([(3.15, 5.)])
        top = p[0]+Z*lift
        ring = lambda k, z: _ring(top, k, z)
        _tube(skin, [ring(r+.03, -.06), ring(r, .0)], tone)
        i = np.arange(1, 47)
        q = ring(r, 0.)
        skin.flat(tone, np.stack((np.repeat(q[:1], 46, 0), q[i], q[i+1]), 1), np.tile(Z, (46, 1)))


def _ring(centre, r, z, n=48):
    a = np.arange(n)*math.tau/n
    return centre+np.column_stack((np.cos(a)*r, np.sin(a)*r, np.full(n, z)))


def _stern(skin):
    """The wall at the back with the doorway in it, as deep as the plating."""
    s = np.linspace(0., 10., 161)
    edge = HULL_AT._over(np.full_like(s, STERN), s)
    w, z0, z1 = DOOR
    c = np.array((STERN, 0., (z0+z1)/2.))
    way = edge-c
    # The doorway's outline seen from its middle: a box with cut upper corners.
    box = np.minimum(w/np.maximum(np.abs(way[:, 1]), 1.e-9), (z1-z0)/2./np.maximum(np.abs(way[:, 2]), 1.e-9))
    box = np.minimum(box, (w+(z1-z0)/2.-.30)/np.maximum(np.abs(way[:, 1])+np.maximum(way[:, 2], 0.), 1.e-9))
    door = c+way*np.minimum(box, .985)[:, None]
    for a, b, tone in ((edge, edge+X*.10+(c-edge)*(0., .03, .03), "Slate"), (edge+X*.10+(c-edge)*(0., .03, .03), door+X*.10, "Carbon")):
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat(tone, t, np.tile(-X, (len(t), 1)))
    # Its frame, bright where boots and crates have rubbed it.
    lip = [door+X*.10, door-X*.035, door-X*.035+(c-door)*(0., .03, .03), door+X*.16+(c-door)*(0., .03, .03)]
    for a, b, tone in zip(lip[:-1], lip[1:], ("Slate", "Worn", "Seal")):
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat(tone, t, np.tile(-X, (len(t), 1))*.6+(t.mean(1)-c)*(0., 1., 1.)*(-1. if tone == "Seal" else 1.))


def _threshold(skin):
    """Beside the doorway: a lamp on each side, and to starboard the panel that works the ramp."""
    for k in (1., -1.):
        y = k*(DOOR[0]+.17)
        skin_box(skin, (STERN+.085, y, 1.18), (.05, .085, 1.42), "Seal")
        for i in range(9):
            skin_box(skin, (STERN+.055, y, 1.18+(i-4)*.150), (.02, .042, .138), "Lamp")
    c = np.array((STERN+.06, -(DOOR[0]+.44), 1.22))
    skin_box(skin, c, (.07, .26, .36), "Slate")
    skin_box(skin, c-X*.037, (.01, .21, .31), "Seal")
    skin_box(skin, c-X*.046+Z*.085, (.012, .150, .045), "Lock")
    skin_box(skin, c-X*.046+Z*.015, (.012, .150, .045), "Amber")
    skin_box(skin, c-X*.050-Z*.090, (.022, .150, .085), "Graphite")


def _wells(skin):
    """Linings of the gear wells, port and middle; the starboard one is mirrored."""
    def box(x0, x1, y0, y1, z, top, open_low=True):
        p = lambda x, y, h: np.array((x, y, h))
        for a, b, way in ((p(x0, y0, 0), p(x1, y0, 0), Y), (p(x1, y1, 0), p(x0, y1, 0), -Y), (p(x0, y1, 0), p(x0, y0, 0), X), (p(x1, y0, 0), p(x1, y1, 0), -X)):
            skin.flat("Carbon", [(a+Z*z, b+Z*z, b+Z*top), (a+Z*z, b+Z*top, a+Z*top)], np.tile(way, (2, 1)))
        skin.flat("Seal", [((x0, y0, top), (x1, y0, top), (x1, y1, top)), ((x0, y0, top), (x1, y1, top), (x0, y1, top))], np.tile(-Z, (2, 1)))
        for x in np.linspace(x0+.2, x1-.2, 5):
            skin_box(skin, (x, (y0+y1)/2., top-.04), (.05, y1-y0, .07), "Graphite")
    x0, x1, y0, y1 = MAIN_WELL
    box(x0, x1, y0, y1, -.44, .42)


def _bay(skin):
    """From the frame in the skin back to the tray that holds the modules."""
    a0, a1, s0, s1 = BAY
    line = [np.linspace(p, q, 13)[:-1] for p, q in (((a0, s0), (a1, s0)), ((a1, s0), (a1, s1)), ((a1, s1), (a0, s1)), ((a0, s1), (a0, s0)))]
    p, n, _, _ = HULL_AT.port.frame(np.concatenate(line))
    p = p+n*.016
    tray = np.column_stack((np.clip(p[:, 0], 2.46, 4.04), np.full(len(p), 2.72), np.clip(p[:, 2], -.25, .55)))
    c = p.mean(0)
    for a, b, tone in ((p, p+(tray-p)*.12, "Worn"), (p+(tray-p)*.12, tray, "Seal")):
        a2, b2 = np.roll(a, -1, 0), np.roll(b, -1, 0)
        t = np.concatenate([np.stack((a, a2, b2), 1), np.stack((a, b2, b), 1)])
        skin.flat(tone, t, (c-t.mean(1))*(1., 0., 1.)+Y*.2)


def _nose_well(skin):
    x0, x1, y = NOSE_WELL
    for a, b, way in (((x0, -y), (x1, -y), Y), ((x1, y), (x0, y), -Y), ((x0, y), (x0, -y), X), ((x1, -y), (x1, y), -X)):
        a, b = np.array((*a, 0.)), np.array((*b, 0.))
        skin.flat("Carbon", [(a-Z*.44, b-Z*.44, b-Z*.10), (a-Z*.44, b-Z*.10, a-Z*.10)], np.tile(way, (2, 1)))
    skin.flat("Seal", [((x0, -y, -.10), (x1, -y, -.10), (x1, y, -.10)), ((x0, -y, -.10), (x1, y, -.10), (x0, y, -.10))], np.tile(-Z, (2, 1)))


def _engine(skin):
    """The port engine: a clean cowl, a raked mouth, one dark field along the flank."""
    b = ENGINE_PORT
    b.dark(skin)
    outer, inner = b.halves
    lip = INTAKE-.16
    for at in b.halves:
        # Around the mouth a ring of pale armour.
        for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.)):
            plate(at, skin, lip-.40, lip, s0, s1, "Stone", lift=.014, edge=.012)
        for a0, a1 in ((.30, lip-.40), (-3.60, .30), (-7.55, -3.60)):
            plate(at, skin, a0, a1, 0., 1., "Graphite")
            plate(at, skin, a0, a1, 1., 2., "Graphite")
            plate(at, skin, a0, a1, 2., 3., "Ash")
            plate(at, skin, a0, a1, 3., 4., "Ash")
        for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.)):
            plate(at, skin, EXHAUST+.02, -7.55, s0, s1, "Graphite", lift=.020, edge=.016)
    plate(b.back, skin, lip-.40, lip, 4., 6., "Stone", lift=.014, edge=.012)
    plate(b.back, skin, EXHAUST+.02, -7.55, 4., 6., "Graphite", lift=.020, edge=.016)
    for a0, a1 in ((.30, lip-.40), (-7.55, -5.10)):
        plate(b.back, skin, a0, a1, 4., 6., "Ash")
    # Where the heat leaves: a field of slats on the back, in a thick frame.
    for s0, s1 in ((4., 4.22), (5.78, 6.)):
        plate(b.back, skin, -5.10, .30, s0, s1, "Ash")
    plate(b.back, skin, -.10, .30, 4.22, 5.78, "Slate", lift=.012, edge=.010)
    plate(b.back, skin, -5.10, -4.70, 4.22, 5.78, "Slate", lift=.012, edge=.010)
    ribs(skin, b.back, "Graphite", -4.62, -.18, 4.24, 5.76, 26, high=.010)
    # The one stroke of colour, along the cowl from the mouth back.
    strip(outer, skin, (-7.20, 2.90), (3.40, 2.90), .055, "Ember", .003)
    # The mouth.
    s = np.linspace(0., 10., 97)[:-1]
    def ring(x, by, grow=0.):
        p = b._over(np.full_like(s, x), s)
        c = p.mean(0)
        d = (p-c)*(0., 1., 1.)
        r = np.linalg.norm(d, axis=1)[:, None]
        return p-d/r*by+X*grow
    _tube(skin, [ring(lip-.01, -.010), ring(INTAKE-.05, -.004), ring(INTAKE, .012), ring(INTAKE-.004, .038)], "Stone")
    _tube(skin, [ring(INTAKE-.004, .038), ring(INTAKE-.14, .060), ring(INTAKE-.9, .085)], "Worn", inward=True)
    _tube(skin, [ring(INTAKE-.9, .085), ring(1.6, .11), ring(.6, .15)], "Carbon", inward=True)
    face = ring(.6, .15)
    i = np.arange(1, len(face)-1)
    skin.flat("Seal", np.stack((np.repeat(face[:1], len(i), 0), face[i], face[i+1]), 1), np.tile(X, (len(i), 1)))
    # Blades of the first stage deep inside, and three upright vanes in the mouth.
    c = face.mean(0)
    for k in range(18):
        a = math.tau*k/18
        out = np.array((0., math.cos(a), math.sin(a)))
        skin_box(skin, c+X*.06+out*.34, (.03, .11, .58), "Gun", np.array([X*.82+np.cross(X, out)*.57, np.cross(X, out)*.82-X*.57, out]))
    _tube(skin, [_round((c[1], c[2]), .15, .62, 24), _round((c[1], c[2]), .11, .80, 24), _round((c[1], c[2]), .02, .90, 24)], "Slate")
    for y in (-.36, 0., .36):
        lean = -SWEEP*(y+.75)/1.6
        skin_box(skin, (3.05+lean, ENGINE_AT+y, 1.29), (.90, .022, 1.24), "Graphite")
    x, centre, wide, high = NOZZLE
    nozzle(skin, x, centre, wide, high, 2.5, long=1.7, petals=16)
    b.end(skin, EXHAUST+.002, "Carbon", 0.)


def _wing(skin):
    b = WING_PORT
    b.dark(skin)
    u = lambda y: float(np.interp(y, b.rows[:, 1], b.span))
    hinge = lambda k: HINGE
    for at, over in ((b.over, True), (b.beneath, False)):
        lead = lambda k: b.lead(.17, k)
        tone = "Ash" if over else "Graphite"
        for y0, y1, paint in ((4.60, 6.60, tone), (6.60, 9.10, tone), (9.10, 10.20, "Graphite")):
            k0, k1 = u(y0), u(y1)
            rear = hinge if y1 < 9.2 else (lambda k: .9985)
            at.panel(skin, [*b.row(k0, k1, lead), *b.row(k0, k1, rear)[::-1]], paint, lift=.004)
        k0, k1 = u(10.20), b.tip-.012
        at.panel(skin, [*b.row(k0, k1, lead), *b.row(k0, k1, lambda k: .9985)[::-1]], "Ember" if over else "Graphite", lift=.004, edge=.003)
        # Flaps with a slot in front and a hard edge. The upper leaves lift as airbrakes and are pieces of their own.
        for y0, y1 in FLAPS:
            k0, k1 = u(y0), u(y1)
            edge = lambda k: 1.-.05/b.chord(k)
            if not over:
                at.panel(skin, [*b.row(k0, k1, lambda k: HINGE+.004), *b.row(k0, k1, edge)[::-1]], "Slate", gap=.012)
            at.panel(skin, [*b.row(k0, k1, edge), *b.row(k0, k1, lambda k: .9985)[::-1]], "Carbon", gap=.003, edge=.002)
        for y in (5.70, 8.00):
            patch(at, skin, (hinge(0.)-.004, u(y)), .66, .14, "Carbon", clip=.04, lift=.034, edge=.022)
        port(at, skin, (.50, u(9.66)), .24, .12)
    b.shut(skin, tip="Ember")
    b.armour(skin, u(5.05), u(10.15), thick=(1.05, .55))
    # Position light in the bend of the tip.
    p = b.of(np.array((u(10.28), u(10.52))), (0, 1, 2))+X*.012
    skin.flat("Port", [(p[0]+Z*.022, p[1]+Z*.022, p[1]-Z*.022), (p[0]+Z*.022, p[1]-Z*.022, p[0]-Z*.022)], np.tile(X, (2, 1)))


def airbrake():
    """The upper leaves of the port flaps, shut, with their ribs underneath."""
    skin, b = Skin(), WING_PORT
    u = lambda y: float(np.interp(y, b.rows[:, 1], b.span))
    under = Surface(b.over.at, b.over.step, -b.over.side)
    for y0, y1 in FLAPS:
        k0, k1 = u(y0), u(y1)
        edge = lambda k: 1.-.05/b.chord(k)
        b.over.panel(skin, [*b.row(k0, k1, lambda k: HINGE+.004), *b.row(k0, k1, edge)[::-1]], "Slate", gap=.012, deep=.030)
        f = np.linspace(HINGE+.012, edge(k0)-.008, 14)
        under.grid(skin, "Seal", f, np.linspace(k0+.02, k1-.02, 14), .028)
        for k in np.linspace(k0+.12, k1-.12, 6):
            p = b.over.at(f[::4], np.full(4, k))-b.normal(np.array(k))*.036
            for q, w in zip(p[:-1], p[1:]):
                way = w-q
                long = np.linalg.norm(way)
                way = way/long
                skin_box(skin, (q+w)/2., (long, .022, .016), "Graphite", np.array([way, np.cross(Z, way)/np.linalg.norm(np.cross(Z, way)), np.cross(way, np.cross(Z, way)/np.linalg.norm(np.cross(Z, way)))]))
    return skin


def airbrake_hinge():
    """A point and the direction of the line the port leaves turn on."""
    b = WING_PORT
    u = lambda y: float(np.interp(y, b.rows[:, 1], b.span))
    a, c = (b.over.at(np.array(HINGE+.004), np.array(u(y))) for y in (5.18, 9.06))
    way = c-a
    return a, way/np.linalg.norm(way)


def _fin(skin):
    b = FIN_PORT
    b.dark(skin)
    lead, tail = (lambda k: b.lead(.15, k)), (lambda k: 1.-.07/b.chord(k))
    cut = b.tip*.80
    for at in b.faces:
        at.panel(skin, [*b.row(b.span[1], cut, lead), *b.row(b.span[1], cut, tail)[::-1]], "Ash", lift=.004)
        at.panel(skin, [*b.row(0., b.span[1], lead), *b.row(0., b.span[1], tail)[::-1]], "Graphite", lift=.014, edge=.010)
        at.panel(skin, [*b.row(cut, b.tip-.01, lead), *b.row(cut, b.tip-.01, tail)[::-1]], "Ember", lift=.004)
        at.panel(skin, [*b.row(0., b.tip-.01, tail), *b.row(0., b.tip-.01, lambda k: .9985)[::-1]], "Carbon", gap=.004, edge=.002)
    b.shut(skin)
    b.armour(skin, b.span[1]*.6, b.tip-.04, back=.15, thick=(.95, .5))


def _guns(skin):
    """Chin guns in low shrouds under the chine, wing guns in the root: of both only the muzzle shows."""
    x1, y0, z0 = GUNS["chin"]
    box = lambda x, w, h, z=z0: loop(x, (y0, z), w, h, 4., 28)
    _tube(skin, [box(7.95, .02, .03, .02), box(8.40, .115, .135, -.045), box(9.24, .125, .125, -.075), box(x1-.10, .105, .100, z0), box(x1-.06, .092, .086, z0)], "Graphite")
    _tube(skin, [box(x1-.06, .092, .086), box(x1-.06, .074, .068)], "Worn")
    _tube(skin, [box(x1-.06, .074, .068), box(x1-.34, .068, .062)], "Seal", inward=True)
    q = box(x1-.34, .068, .062)
    skin.flat("Seal", np.stack((np.repeat(q[:1], 26, 0), q[1:27], q[2:28]), 1), np.tile(X, (26, 1)))
    xw, yw, zw = GUNS["wing"]
    for x, y, z, r, back in ((x1, y0, z0, .030, .40), (xw, yw, zw, .040, 1.2)):
        _tube(skin, [_round((y, z), r, x-back), _round((y, z), r, x-.004), _round((y, z), r-.005, x)], "Gun")
        _tube(skin, [_round((y, z), r-.005, x), _round((y, z), r*.55, x), _round((y, z), r*.5, x-.10)], "Seal", inward=True)
    for x in (xw-.05, xw-.13, xw-.21):
        _tube(skin, [_round((yw, zw), .040, x-.02), _round((yw, zw), .056, x-.014), _round((yw, zw), .056, x+.014), _round((yw, zw), .040, x+.02)], "Steel")
    sleeve = lambda x, r: _round((yw, zw), r, x, 24)
    _tube(skin, [sleeve(xw-1.6, .13), sleeve(xw-.62, .105), sleeve(xw-.58, .092), sleeve(xw-.58, .042)], "Graphite")


BRACE_AT = Body([
    (-7.50, .17, 1.72, .245, 1.84, .235, 2.00, .15, 2.10, 2.12),
    (-6.90, .25, 1.55, .36, 1.70, .34, 2.02, .22, 2.18, 2.20),
    (-5.00, .30, 1.30, .46, 1.50, .42, 1.98, .26, 2.16, 2.18),
    (-1.00, .30, 1.20, .46, 1.40, .42, 1.84, .26, 2.02, 2.04),
    (+2.20, .26, 1.05, .40, 1.20, .36, 1.50, .22, 1.66, 1.68),
    (+3.30, .12, .92, .20, 1.00, .17, 1.12, .10, 1.18, 1.19)], middle=((0., 2.66),), step=(.18, .25))


def _brace(skin):
    """The beam in the trench between cabin and engine, with the small thruster at its end."""
    b = BRACE_AT
    b.dark(skin)
    for a0, a1 in ((-7.48, -6.60), (-6.60, -3.0), (-3.0, .60), (.60, 3.28)):
        for at in b.halves:
            for s0, s1 in ((1., 2.), (2., 3.), (3., 4.)):
                plate(at, skin, a0, a1, s0, s1, "Slate" if a0 > -7. else "Graphite")
        plate(b.back, skin, a0, a1, 4., 6., "Slate" if a0 > -7. else "Graphite")
    b.end(skin, b.aft+.001, "Carbon", 0.)
    c = (2.66, 1.92)
    ring = lambda x, r: _round(c, r, x, 32)
    _tube(skin, [ring(-7.46, .215), ring(-7.60, .210), ring(-7.68, .200), ring(-7.68, .175)], "Gun")
    _tube(skin, [ring(-7.68, .175), ring(-7.50, .165), ring(-7.30, .10)], "Scorched", inward=True)
    p = ring(-7.30, .10)
    skin.flat("Drive", np.stack((np.repeat(p[:1], 30, 0), p[1:31], p[2:32]), 1), np.tile(-X, (30, 1)))


def _along(skin, x, s, wide, paint, *, proud=.012, deep=.030):
    """A slender bar on the pane from stern to bow, square to its surface."""
    p, n, _, _ = HULL_AT.port.frame(np.stack((x, s), 1))
    way = np.gradient(p, axis=0)
    out = np.cross(n, way/np.linalg.norm(way, axis=1, keepdims=True))
    rows = np.array([p+out*w+n*h for w, h in ((-wide, -deep), (-wide, proud-.005), (-wide+.005, proud), (wide-.005, proud), (wide, proud-.005), (wide, -deep))])
    mid = rows.mean(0)
    for a, c in zip(rows, np.roll(rows, -1, 0)):
        t = np.concatenate([np.stack((a[:-1], a[1:], c[1:]), 1), np.stack((a[:-1], c[1:], c[:-1]), 1)])
        skin.flat(paint, t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))


def canopy_frame():
    """Two hoops and the sills, a third hoop behind the seat, and from it a slender bar forward on each side of the view."""
    skin, side = Skin(), Skin()
    hoop(skin, HOOP, .026, "Graphite", proud=.012, deep=.034)
    x = np.linspace(HOOP, GLASS[1]-.02, 44)
    _along(side, x, np.full_like(x, BAR), .012, "Graphite")
    # The cut edge of the pane catches the light all the way round.
    for s in (3.040,):
        x = np.linspace(GLASS[0]+.07, GLASS[1]-.05, 50)
        _along(side, x, np.full_like(x, s), .0045, "Steel", proud=.005, deep=.0)
    for x in (GLASS[0]+.074, GLASS[1]-.056):
        hoop(skin, x, .0045, "Steel", s0=3.040, proud=.0085, deep=.0)
    hoop(skin, GLASS[0]+.01, .055, "Graphite")
    hoop(skin, GLASS[1]-.012, .035, "Graphite")
    x = np.linspace(GLASS[0], GLASS[1], 50)
    p, _, _, _ = HULL_AT.port.frame(np.stack((x, np.full_like(x, 3.012)), 1))
    rows = np.array([p+Y*.012-Z*.018, p+Y*.012+Z*.030, p-Y*.004+Z*.036, p-Y*.034+Z*.030, p-Y*.034-Z*.018])
    mid = rows.mean(0)
    for a, b in zip(rows, np.roll(rows, -1, 0)):
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        side.flat("Graphite", t, t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1)))
    side.add(side.mirrored())
    return skin.add(side)


def canopy_glass():
    """One blown piece, thick enough for the light to turn in its edge."""
    skin = Skin()
    a, s = np.linspace(GLASS[0]+.04, GLASS[1]-.03, 72), np.linspace(3.012, 6.988, 69)
    HULL_AT.back.grid(skin, "Shell", a, s, 0.)            # (what it reflects)
    HULL_AT.back.grid(skin, "Glass", a, s, .003)          # (rain, frost and the dark rim, from outside)
    Surface(HULL_AT._over, (.1, .1), 1.).grid(skin, "Glass", a, s, -.012)
    return skin


def outside():
    """Everything fixed on the outside, without the glass."""
    skin, side = Skin(), Skin()
    _hull(skin)
    _stern(skin)
    _threshold(skin)
    _nose_well(skin)
    _bay(skin)
    for build in (_wells, _engine, _wing, _fin, _guns, _brace):
        build(side)
    other = side.mirrored()
    other.p["Stbd"], other.n["Stbd"] = other.p.pop("Port"), other.n.pop("Port")
    return skin.add(side).add(other).add(canopy_frame())


# Rooms as people bump into them: x, y and z from and to. The outside of the walls is the hull itself.
ROOMS = ((-7.10, 5.30, 1.35, 1.95, -.15, 2.65), (-7.10, 5.30, -1.95, -1.35, -.15, 2.65), (-7.00, 5.20, -1.90, 1.90, 2.69, 2.86), (-7.00, 8.40, -1.60, 1.60, -.30, 0.),
         *((x, x+.24, a, b, c, d) for x in (-.88, 4.60) for a, b, c, d in ((-1.61, -.75, 0., 2.56), (-.78, .78, 2.25, 2.59), (.75, 1.61, 0., 2.56))))


def solid():
    """What boots, shots and other ships meet: a coarse skin of the same shape, open at the ramp, and boxes for the rooms."""
    skin, side = Skin(), Skin()
    for x0, x1, y0, y1, z0, z1 in ROOMS:
        skin_box(skin, ((x0+x1)/2., (y0+y1)/2., (z0+z1)/2.), (x1-x0, y1-y0, z1-z0), "Carbon")
    s = np.array((0., .5, 1., 1.5, 2., 2.5, 3., 3.5, 4., 4.5, 4.9999))
    for body, to, x in ((HULL_AT, skin, np.array((STERN, -6., -4.6, -3.1, -1.3, .6, 2.2, 3.25, 4.2, 5.1, 6., 6.7, 7.5, 8.2, 9., 9.4, 9.72, 9.91, TIP-.001))),
                        (ENGINE_PORT, side, np.linspace(EXHAUST, INTAKE, 9)), (BRACE_AT, side, np.linspace(BRACE_AT.aft, BRACE_AT.bow, 5))):
        for half in body.halves:
            half.grid(to, "Carbon", x, s)
        body.end(to, x[-1], "Carbon", 0.)
        if to is side:
            body.end(to, x[0], "Carbon", 0.)
    for blade in (WING_PORT, FIN_PORT):
        for face in blade.faces:
            face.grid(side, "Carbon", np.array((0., .06, .2, .4, .7, 1.)), blade.span)
        blade.shut(side)
    # The belly rises aft and would stand 6 cm over the deck inside the ramp's door, a step nobody gets over: within the deck's box it ends
    # just under the boots.
    for tris in skin.p["Carbon"]:
        inside = (tris[:, :, 0] < -5.99).all(1) & (abs(tris[:, :, 1]) < 1.6).all(1) & (tris[:, :, 2] < .1).all(1) & (tris[:, :, 2].max(1) > 0.)
        tris[inside, :, 2] = np.minimum(tris[inside, :, 2], -.02)
    x, centre, wide, high = NOZZLE
    _tube(side, [loop(x, centre, wide*1.05, high*1.05, 2.5, 16), loop(EXHAUST, centre, wide*1.1, high*1.1, 2.5, 16)], "Carbon", cap=(0,))
    return skin.add(side).add(side.mirrored())
