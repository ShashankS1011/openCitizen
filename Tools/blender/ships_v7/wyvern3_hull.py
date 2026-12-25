"""The Wyvern in layered armour. NumPy only. Metres, +X forward, +Y port, +Z up, the cabin floor is z = 0.

The body, the openings and every place where something moves are those of wyvern2_hull.py. That hull becomes the dark first
layer; on it lies the armour in three sizes of form. Large: plates that overlap like scales in the direction of flight.
Middle: heavy frames that run on for metres and turn corners, a backbone, collars round the engines, ribbed fields, sunk
bays. Small: machines, in the trenches and at the joints only.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k, wyvern2_hull as first, wyvern3_lines as body, wyvern3_outline as outline, wyvern3_shoulder as shoulder, wyvern3_mouth
    from .ship_lines import _oval, nozzle
    from .shrike_skin import Skin
except ImportError:
    import armour_kit as k
    import wyvern2_hull as first
    import wyvern3_lines as body
    import wyvern3_outline as outline
    import wyvern3_mouth
    import wyvern3_shoulder as shoulder
    from ship_lines import _oval, nozzle
    from shrike_skin import Skin

X, Y, Z = np.eye(3)
FORE, MID = k.across(body.HULL_AT.back, 7.4, 5.), k.across(body.HULL_AT.back, -1., 5.)
COWL, WING, UNDER = shoulder.COWL, shoulder.WING, k.span(body.WING_PORT, -1.)
# The first layer in darker paints: what was pale is now the shade between the plates.
REPAINT = {"Ash": "Slate", "Stone": "Slate"}


def lines(chart, *pts):
    """Outline points given as (x, s): s counts the edges of the body, 2 the chine, 3 the shoulder, 4 the edge of the back."""
    return np.array([(x, chart.of(s)) for x, s in pts])


def box(chart, x0, x1, s0, s1, cut=0.):
    return k.rect(x0, x1, *sorted((chart.of(s0), chart.of(s1))), cut)


def _dark(skin):
    old = Skin()
    first._hull(old)
    out = Skin()
    for tone in old.p:
        out.p[REPAINT.get(tone, tone)] += old.p[tone]
        out.n[REPAINT.get(tone, tone)] += old.n[tone]
    skin.add(out)


def backbone(skin):
    """Two heavy frames from the canopy to the ramp with a trench between them. They stand apart around the turret."""
    c = MID
    beam = k.rail(.20, .125, cut=.028)
    for s in (-1., 1.):
        path = [(4.92, s*.42), (4.20, s*.42), (3.86, s*.86), (2.44, s*.86), (2.06, s*.50), (-5.62, s*.50), (-6.02, s*.30), (-6.50, s*.30)]
        # It rises out of the back behind the glass, is broadest beside the turret and runs out in the tail.
        k.bar(c, skin, path, beam, "Stone", fine=.10, rub=.5, shade=True, taper=(.45, .70), swell=((0., .8, .7), (1.0, 1.25, 1.25), (2.5, 1.25, 1.25), (3.2, 1., 1.), (8., .85, .85), (11.8, .6, .7)))
        for x in (.90, -1.55, -3.95):
            k.relief(c, skin, k.rect(x-.09, x+.09, *sorted((s*.37, s*.63)), .035), k.low(.142 if x > 0. else .130, -.01, .009), "Graphite", shade=False)
            k.bolts(c, skin, [(x+a, s*.5) for a in (-.05, .05)], .142 if x > 0. else .130, .009)
        # A second, lower step outside of it, broken where the frames of the hull are.
        for a, b in ((1.70, -.42), (-.62, -2.74), (-2.94, -5.30)):
            k.relief(c, skin, k.rect(b, a, *sorted((s*.70, s*.98)), .07), k.terrace(.085, step=.040), "Slate")
            k.field(c, skin, k.rect(b, a, *sorted((s*.70, s*.98)), .07), [((a-.55, 0.), (0., 1.))], "Graphite", high=.085, margin=.085)
        k.ribbed(c, skin, -.60, -.44, *sorted((s*.70, s*.98)), "Gun", pitch=.05, high=.05, along=False)
        k.ribbed(c, skin, -2.92, -2.76, *sorted((s*.70, s*.98)), "Gun", pitch=.05, high=.05, along=False)
    # In the trench between them: behind the turret the way out, then two bottles and their lines, then the radiator.
    hatch = k.soft(k.rect(1.02, 1.80, -.29, .29, .06), .03, 3)
    k.relief(c, skin, hatch, k.terrace(.075, step=.032, ledge=.035), "Graphite")
    k.field(c, skin, k.rect(1.02, 1.80, -.29, .29, .06), [], "Ash", high=.075, margin=.075)
    for v in (-.16, .16):
        k.hinge(c, skin, (1.055, v), .13, .036, math.pi/2.)
        k.latch(c, skin, (1.765, v), .038, math.pi)
    for v in (-.17, .17):
        q = k.route(c, [(x, v, .085) for x in (-.36, .72)])
        a, b = q[0], q[-1]
        way = k.unit(b-a)
        long = float(np.linalg.norm(b-a))
        k.lathe(skin, a, way, [(0., 0.), (.045, .004), (.088, .045), (.098, .090), (.098, long-.16), (.088, long-.115), (.045, long-.075), (.040, long-.070), (.040, long-.03), (.022, long-.03), (.022, long), (0., long)], "Steel", 28, .4, .3)
        for x in (-.18, .48):
            k.bar(c, skin, [(x, v-.13), (x, v+.13)], [(-.022, -.01), (.022, -.01), (.022, .188), (.016, .194), (-.016, .194), (-.022, .188)], "Slate", rub=.5)
        k.tube(skin, k.route(c, [(.72, v, .085), (.84, v, .085), (.84, 0., .050), (.98, 0., .030)], .06), .014, "Steel", 12, .4, .3)
    for v in (-.03, .0, .03):
        k.tube(skin, k.route(c, [(.80, v, .022), (-.62, v, .022)]), .010, "Seal", 10)
    for x in (-1.62, -2.55, -3.48, -4.41):
        k.bar(c, skin, [(x, -.40), (x, .40)], k.rail(.09, .060, cut=.014, flange=.02, step=.024), "Slate", rub=.5)
    # The turret stands on a stepped plinth.
    p, n, _, _ = c.frame([(3.15, 0.)])
    o = p[0]-Z*.03
    k.lathe(skin, o, Z, [(.80, 0.), (.80, .055), (.785, .070), (.735, .070), (.735, .110), (.715, .130), (.600, .130), (.585, .115), (.585, .03, "Seal")], "Graphite", 72, .5, .2)
    for i in range(12):
        a = math.tau*(i+.5)/12.
        k.bolts(k.plane(o, X, Y), skin, [(.655*math.cos(a), .655*math.sin(a))], .130, .010)


def arch(skin):
    """Where the glass ends: a slim frame of two parts with the seal between them, bolted, broken at the shoulder for the hinges."""
    c = MID
    v = c.of
    w = abs(v(3.06))
    b = abs(v(3.98))
    for y0, y1 in ((-w, -b-.05), (-b+.05, -.62), (-.56, .56), (.62, b-.05), (b+.05, w)):
        k.bar(c, skin, [(5.075, y0), (5.075, y1)], k.rail(.10, .042, cut=.012, flange=.018, step=.014), "Stone", fine=.05, rub=.6, shade=True)
        n = max(2, int((y1-y0)/.24))
        k.bolts(c, skin, [(5.075, y) for y in np.linspace(y0+.06, y1-.06, n)], .042, .0065)
    k.bar(c, skin, [(5.148, -w), (5.148, w)], k.shaped(.026, -.02, .020, .006), "Seal", fine=.05, rub=0.)
    k.bar(c, skin, [(5.200, -w), (5.200, w)], k.shaped(.060, -.02, .028, .009), "Graphite", fine=.05, rub=.6)
    for s in (-1., 1.):
        k.relief(c, skin, k.rect(4.96, 5.18, *sorted((s*(b-.10), s*(b+.10))), .03), k.low(.060, -.03, .008), "Gun", shade=False)
        k.hinge(c, skin, (5.07, s*b), .15, .060, math.pi/2.)


def cabin(skin):
    """The cabin, port: pale scales on the flat of the back, a guard over the edge, the flank under it dark."""
    c = MID
    v = c.of
    edge = v(4.)
    # Behind the canopy the ribbed fields, one on each side of the turret, sunk between two sills.
    k.relief(c, skin, k.rect(2.62, 4.86, edge+.16, -1.06, .10), k.low(.030, -.02, .010), "Graphite")
    k.ribbed(c, skin, 2.74, 4.74, edge+.22, -1.12, "Slate", pitch=.105, high=.045, foot=.02)
    # Three scales on the back. Each one's tail lies on the next one's nose.
    for x0, x1 in ((-.50, 2.40), (-3.02, -.38), (-5.70, -2.90)):
        q = k.lean(c, x0, x1, .060, .016)
        out = k.rect(x0, x1, edge+.13, -1.04, (.10, .0, .0, .10))
        k.relief(q, skin, out, k.slab(0., foot=-.065, bevel=.009, wide=.02), "Ash")
        k.field(q, skin, out, [((x0+.86, 0.), (0., 1.)), ((x0+1.72, 0.), (0., 1.))], "Ash", up=.006, margin=.045)
    # Aft of them the roof over the doorway: one dark plate, a hatch in it, vents towards the middle.
    q = k.lean(c, -6.62, -5.82, .034, .014)
    out = k.rect(-6.62, -5.80, edge+.13, -.62, (.16, .0, .0, .16))
    k.relief(q, skin, out, k.slab(0., foot=-.045, bevel=.009, wide=.02), "Slate")
    k.field(q, skin, out, [((0., (edge-.50)/2.), (1., 0.))], "Slate", up=.005, margin=.05)
    k.service(q, skin, (-6.20, edge+.46), (.36, .26), .005)
    # The guard over the edge: angle iron in four lengths, thicker where the ship is widest.
    for x0, x1, h in ((3.10, 4.90, .034), (.62, 3.04, .050), (-2.40, .56, .058), (-5.50, -2.46, .046)):
        k.relief(c, skin, [(x0, edge-.10), (x0+.16, edge-.24), (x1-.16, edge-.24), (x1, edge-.10), (x1, edge+.10), (x0, edge+.10)], k.slab(h, foot=-.03, bevel=.012, wide=.02), "Stone")
        k.flush(c, skin, [(x, edge+.055) for x in np.linspace(x0+.10, x1-.10, max(3, int((x1-x0)/.5)))], h, .008)
    # Below it the flank. The first plate is pale and ends in a slant; from there on the armour is dark.
    top = edge-.32
    foot = v(3.10)
    q = k.lean(c, 2.55, 5.02, .045, .016)
    out = [(3.30, foot), (5.00, foot), (5.00, v(3.80)), (4.70, top), (2.55, top)]
    k.relief(q, skin, out, k.slab(0., foot=-.05, bevel=.009, wide=.02), "Ash")
    k.field(q, skin, out, [((4.02, 0.), (0., 1.))], "Ash", up=.006, margin=.045)
    k.service(q, skin, (3.66, foot+.30), (.34, .24), .006)
    k.service(q, skin, (4.72, foot+.66), (.16, .16), .006, cover="Ember")
    k.bar(c, skin, [(3.15, foot), (2.40, top)], k.shaped(.070, -.02, .030, .009), "Ember", fine=.1, rub=.7)
    for x0, x1 in ((-.45, 2.18), (-3.20, -.30), (-5.90, -3.05)):
        q = k.lean(c, x0, x1, .050, .014)
        m = (top+foot)/2.
        out = [(x0+.14, foot), (x1+(.72 if x1 > 2. else 0.), foot), (x1, top), (x0+.30, top), (x0, top-.18), (x0, foot+.12)]
        k.relief(q, skin, out, k.slab(0., foot=-.055, bevel=.009, wide=.02), "Slate")
        k.field(q, skin, out, [((x0+1.30, 0.), (0., 1.)), ((0., m+.10), (1., 0.))], "Slate", up=.006, margin=.05)
    # One line runs the length of the flank: it comes out of the hull, thickens, turns down to the stern.
    k.bar(c, skin, [(2.30, top-.16), (-5.35, top-.16), (-5.85, top-.52), (-6.60, top-.52)], k.wedge(.13, .080, lean=.8), "Stone", fine=.10, rub=.5, shade=True, taper=(.9, .5), swell=((0., .8, .8), (4., 1.15, 1.1), (8.6, .9, .8)))


def deck(skin):
    """The arrow ahead of the engines, port: dark on top so that it does not glare at the pilot, pale along its edge."""
    c = FORE
    v = c.of
    for x0, x1 in ((7.50, 9.26), (5.90, 7.62), (4.12, 6.02)):
        q = k.lean(c, x0, x1, .034 if x1 < 9. else .022, .012 if x1 < 9. else -.004)      # (the first one lies in the pilot's view)
        out = lines(c, (x0, 2.36), (x1, 2.36), (x1, 2.90), (x0+.16, 2.90), (x0, 2.72))
        k.relief(q, skin, out, k.slab(0., foot=-.04, bevel=.007, wide=.02), "Slate")
        k.field(q, skin, out, [((x0+.62, 0.), (0., 1.))], "Slate", up=.005, margin=.045)
    # The edge itself: flat plates two fingers thick over the chine, and below them the guard of the channel.
    for x0, x1 in ((7.98, 9.26), (6.34, 7.92), (4.50, 6.28)):
        out = lines(c, (x0, 2.02), (x1, 2.02), (x1, 2.27), (x0+.10, 2.29), (x0, 2.22))
        k.relief(c, skin, out, k.slab(.030, foot=-.03, bevel=.008, wide=.02), "Ash")
        k.flush(c, skin, k.corners(out, .045, c), .030, .007)
        out = lines(c, (x0+.06, 1.80), (x1, 1.84), (x1, 1.975), (x0, 1.975))
        k.relief(c, skin, out, k.slab(.026, foot=-.03, bevel=.008, wide=.02), "Stone")
    # Below it a dark channel, then the armour of the flank.
    for x0, x1 in ((6.10, 9.10), (4.44, 6.04)):
        q = k.lean(c, x0, x1, .040, .014)
        out = lines(c, (x0, 1.18), (x1, 1.22), (x1, 1.60), (x0+.10, 1.62), (x0, 1.50))
        k.relief(q, skin, out, k.slab(0., foot=-.045, bevel=.009, wide=.02), "Dusk")
        k.field(q, skin, out, [((x0+(x1-x0)*.36, 0.), (0., 1.))], "Dusk", up=.005, margin=.045)
    # A pale strip on the lower edge catches the light from the ground: from afar she is not black below.
    for x0, x1 in ((7.36, 9.04), (4.50, 7.24)):
        out = lines(c, (x0, 1.045), (x1, 1.045), (x1-.06, 1.135), (x0+.06, 1.135))
        k.relief(c, skin, out, k.slab(.020, foot=-.03, bevel=.008, wide=.02), "Ash")
    # In the channel between them a line of small nozzles for turning on the spot.
    for x in (8.72, 8.56, 8.40):
        p, n, _, _ = c.frame([(x, v(1.71))])
        k.lathe(skin, p[0], n[0], [(.050, .0), (.050, .024), (.043, .030), (.032, .030), (.020, -.010, "Scorched"), (0., -.010, "Seal")], "Gun", 24, .5, .2)


def brow(skin):
    """The nose ahead of the glass. It stays flat: nothing here may stand in the pilot's way down."""
    c = FORE
    v = c.of
    k.bar(c, skin, [(9.035, v(3.16)), (9.035, -v(3.16))], k.shaped(.060, -.02, .006, .003), "Stone", fine=.06, rub=.5)
    k.relief(c, skin, k.rect(9.34, 9.76, -.30, .30, .05), k.low(.010, -.02, .004), "Graphite", [(k.rect(9.38, 9.72, -.26, .26, .03), k.sunk(.010, -.050, .004), "Seal")])
    k.ribbed(c, skin, 9.39, 9.71, -.25, .25, "Gun", pitch=.055, high=.004, foot=-.05)
    for s in (-1., 1.):
        out = [(9.12, s*.40), (9.78, s*.40), (9.78, s*abs(v(3.10))), (9.66, s*abs(v(2.92))), (9.12, s*abs(v(2.92)))]
        k.relief(c, skin, out, k.slab(.012, foot=-.03, bevel=.006, wide=.02), "Slate")
        k.field(c, skin, out, [((0., s*.86), (1., 0.))], "Slate", high=.012, up=.004, margin=.035)
        # Cheeks: the pale edge of the chine comes round the corner and ends in a slant.
        for x0, x1, s0, s1, h, tone in ((9.30, 9.84, 2.02, 2.27, .014, "Ash"), (9.30, 9.72, 2.36, 2.80, .008, "Slate"), (9.30, 9.84, 1.84, 1.975, .026, "Stone"), (9.32, 9.74, 1.16, 1.60, .020, "Dusk")):
            i, j = sorted((s*v(s0), s*v(s1)))
            k.relief(c, skin, k.rect(x0, x1, i, j, (0., .06, .06, 0.)), k.slab(h, foot=-.02, bevel=.007, wide=.02), tone)
    prow(skin)


def prow(skin):
    """The blunt end: a machined lip, behind it the bay of the sensors. One group of windows to port, a scanner's slit to starboard."""
    h = body.HULL_AT
    at = h.bow-.0005
    s = np.unique(np.concatenate([np.linspace(q, q+1., 25) for q in range(10)]))
    edge = h._over(np.full_like(s, at), s)[:-1]
    mid = np.array((at, 0., .19))
    c = k.plane(mid, Y, Z)
    face = edge[:, 1:]-mid[1:]
    # The opening: every point of the edge drawn in to a long box with cut corners, so the lip closes round the sharp chine too.
    def opening(y1, low, high, cut):
        q = np.column_stack((np.clip(face[:, 0], -y1, y1), np.clip(face[:, 1], low, high)))
        over = np.abs(q[:, 0])+q[:, 1]-(y1+high-cut)
        return q-np.column_stack((np.sign(q[:, 0]), np.ones(len(q))))*np.maximum(over, 0.)[:, None]/2.
    pull = lambda by: face*(1.-by/np.array((1.32, .20)))
    rows = [(face, 0., None), (pull(.004), .014, "Stone"), (pull(.010), .020, "Stone"), (opening(1.15, -.130, .115, .16), .020, "Stone"), (opening(1.145, -.125, .110, .157), .014, "Worn"), (opening(1.145, -.125, .110, .157), -.120, "Graphite")]
    for (p0, h0, _), (p1, h1, tone) in zip(rows[:-1], rows[1:]):
        a, b = (mid+np.column_stack((np.full(len(p), h_), p)) for p, h_ in ((p0, h0), (p1, h1)))
        j = (np.arange(len(a))+1) % len(a)
        quad = np.concatenate([np.stack((a, a[j], b[j]), 1), np.stack((a, b[j], b), 1)])
        way = np.tile(X, (len(quad), 1)) if h1 >= h0-.007 else (mid-quad.mean(1))*(0., 1., 1.)
        skin.flat(tone, quad, way+(quad.mean(1)-mid)*(0., 1., 1.)*(2. if h0 < .013 and h1 > h0 else 0.))
    k.relief(c, skin, k.rect(-1.16, 1.16, -.14, .125), [k.Ring(0., -.130), k.Ring(0., -.118, dirt=.8), k.Ring(.01, -.118, dirt=.8)], "Carbon")
    # Port: a housing that stands out of the bay, with one wide window and two small ones in it.
    k.relief(c, skin, k.rect(.16, .99, -.105, .090, (.02, .02, .09, .03)), k.low(-.012, -.13, .007), "Slate",
             [(k.soft(k.rect(.215, .60, -.070, .060, .025), .008, 3), k.sunk(-.012, -.050, .007, .012, "Gun"), "Optic"), (k.round_hole((.715, .012), .048, 24), k.sunk(-.012, -.040, .005, .006, "Gun"), "Optic"), (k.soft(k.rect(.80, .93, -.066, -.028), .008, 3), k.sunk(-.012, -.035, .004, .004, "Gun"), "Optic")])
    k.bolts(c, skin, [(.185, -.085), (.185, .070), (.655, .070), (.655, -.085), (.80, .045), (.965, -.085)], -.012, .0055)
    k.bar(c, skin, [(.20, .083), (.90, .083)], [(-.012, -.02), (.012, -.02), (.012, .012), (.006, .018), (-.006, .018), (-.012, .012)], "Gun", rub=.6)
    # Starboard: the slit, under it cooling ribs.
    k.relief(c, skin, k.rect(-1.02, .02, .000, .092, (.0, .0, .0, .10)), k.low(-.030, -.13, .006), "Slate", [(k.rect(-.90, -.06, .030, .058, .008), k.sunk(-.030, -.075, .004, .006, "Gun"), "Optic")])
    k.ribbed(c, skin, -.98, -.06, -.110, -.018, "Gun", pitch=.046, high=-.055, foot=-.125, along=True)
    k.bolts(c, skin, [(x, .016) for x in (-.94, -.48, -.02)], -.030, .005)
    for q in (.075, .105):
        k.bar(c, skin, [(q, -.12), (q, .11)], k.shaped(.012, -.13, -.055, .003), "Steel", rub=.5)


def cowl(skin):
    """The engine, port: level on top, one sharp shoulder on each side; pale ahead and behind the exchanger, dark below."""
    body.ENGINE_PORT.dark(skin, depth=.125)
    c = COWL
    v = c.of
    lip, half, flat, edge, chine = first.INTAKE-.16, 4.04, v(6.), v(7.), v(8.)
    for s in (-1., 1.):
        for x0, x1 in ((1.40, 3.72), (-2.40, 1.40), (-7.60, -2.40)):
            k.plate(c, skin, k.rect(x0, x1, *sorted((s*2.44, s*half))), "Graphite", 0., bevel=.007)
        # (Outboard the trench is open between the shoulder and the wing.)
        for x0, x1 in ((1.40, 3.72),) if s < 0 else ((1.40, 3.72), (-2.40, 1.40), (-4.60, -2.40)):
            k.plate(c, skin, k.rect(x0, x1, *sorted((s*1.24, s*2.44))), "Slate", 0., bevel=.007)
        k.plate(c, skin, k.rect(-8.68, -7.60, *sorted((s*2.44, s*half))), "Slate", 0., bevel=.007)
    k.plate(c, skin, k.rect(1.40, 3.72, -1.24, 1.24), "Slate", 0., bevel=.007)
    k.plate(c, skin, k.rect(-8.68, -4.40, -2.44, 2.44), "Slate", 0., bevel=.007)
    # The mouth: a machined ring that is thick above and thin below, a gap with a seal, a second ring.
    round_ = [(lip-.150, -half), (lip-.150, half)]
    k.bar(c, skin, round_, [(-.145, -.02), (.145, -.02), (.145, .012), (.085, .070), (-.110, .070), (-.145, .035)][::-1], "Stone", fine=.05, rub=.6, shade=True, swell=((0., 1., .45), (half-edge-.2, 1., .7), (half-edge+.1, 1., 1.), (half+edge-.1, 1., 1.), (half+edge+.2, 1., .7), (2.*half, 1., .45)))
    k.bar(c, skin, [(lip-.325, -half), (lip-.325, half)], k.shaped(.024, -.02, .014, .005), "Seal", fine=.05, rub=0.)
    k.bar(c, skin, [(lip-.385, -half), (lip-.385, half)], k.shaped(.080, -.02, .030, .009), "Gun", fine=.05, rub=.5)
    k.bolts(c, skin, [(lip-.385, y) for y in np.linspace(-2.3, 2.3, 21)], .030, .007)
    # Two scales behind it, bent over the shoulders; each face of them is a sheet of its own. Between them the band of colour.
    for x0, x1, a in ((2.36, lip-.45, 2.38), (1.20, 2.28, 2.30)):
        q = k.lean(c, x0, x1, .050, .014)
        out = [(x0, -a+.30), (x0+.26, -a), (x1, -a), (x1, a), (x0+.26, a), (x0, a-.30)]
        k.relief(q, skin, out, k.slab(0., foot=-.06, bevel=.009, wide=.02), "Ash")
        sides = [((0., y), (1., 0.)) for y in (-edge, -flat, flat, edge)]
        cut = [((x0+.60, 0.), (0., 1.))] if x0 > 2. else [((x0+.44, 0.), (0., 1.))]
        parts = 10
        band = [n for n in range(parts) if x0 < 2. and n % 2 == 1]
        k.field(q, skin, out, sides+cut, "Ash", up=.006, margin=.04, only=[n for n in range(parts) if n not in band])
        if x0 > 2.:
            for y in (-(edge+chine)/2., (flat+edge)/2.):
                k.service(q, skin, (x0+.95, y), (.30, .20), .006)
        if band:
            k.field(q, skin, out, sides+cut, "Ember", up=.006, margin=.04, only=band)
    # Collars: highest over the crown, running out down the flanks.
    for x, a, high, paint in ((1.02, 2.10, .100, "Stone"), (-4.62, 1.80, .100, "Stone"), (-7.42, 3.85, .070, "Slate")):
        k.bar(c, skin, [(x, -a), (x, a)], k.rail(.15, high, cut=.022, flange=.028, step=.028), paint, fine=.05, rub=.6, shade=True, taper=(.30, .30), swell=((0., .8, .55), (a-edge+.12, .9, .75), (a-flat+.1, 1.1, 1.), (a+flat-.1, 1.1, 1.), (a+edge-.12, .9, .75), (2.*a, .8, .55)))
        for y in (-(flat+edge)/2., (flat+edge)/2.):
            k.relief(c, skin, k.rect(x-.12, x+.12, y-.085, y+.085, .025), k.low(high*.95, -.01, .008), "Graphite", shade=False)
            k.bolts(c, skin, [(x, y+d) for d in (-.045, .045)], high*.95, .010)
    # The tail: one scale, then fields of ribs where the heat goes.
    q = k.lean(c, -6.35, -4.80, .050, .014)
    a = 2.0
    out = [(-6.35, -a+.30), (-6.05, -a), (-4.80, -a), (-4.80, a), (-6.05, a), (-6.35, a-.30)]
    k.relief(q, skin, out, k.slab(0., foot=-.06, bevel=.009, wide=.02), "Ash")
    k.field(q, skin, out, [((0., y), (1., 0.)) for y in (-edge, -flat, flat, edge)]+[((-5.50, 0.), (0., 1.))], "Ash", up=.006, margin=.04)
    for a0, a1 in ((-2.30, -edge-.06), (-edge+.06, -flat-.05), (-flat+.05, flat-.05), (flat+.05, edge-.06), (edge+.06, 2.30)):
        k.relief(c, skin, k.rect(-7.24, -6.44, a0, a1, .05), k.low(.022, -.02, .007), "Graphite")
        k.ribbed(c, skin, -7.18, -6.50, a0+.05, a1-.05, "Gun", pitch=.085, high=.040, foot=.01)
    # Around the nozzle the plates step down twice.
    marks = [v(q) for q in (0.02, 1., 2., 3., 4., 6., 7., 8., 9., 9.98)]
    for x0, x1, h, paint in ((-8.12, -7.60, .045, "Graphite"), (-8.66, -8.16, .022, "Gun")):
        for a0, a1 in zip(marks[:-1], marks[1:]):
            k.relief(c, skin, k.rect(x0, x1, a0+.02, a1-.02, (.07, 0., 0., .07)), k.slab(h, foot=-.03, bevel=.009, wide=.02), paint)


def wing(skin):
    """The wing, port: a ribbed field at the root, scales that step down towards the tip, a spar one can see from below."""
    b = body.WING_PORT
    b.dark(skin, .012)
    base = Skin()
    first._wing(base)
    base.p["Slate"] += base.p.pop("Ember", [])
    base.n["Slate"] += base.n.pop("Ember", [])
    keep = Skin()
    a, e = shoulder.A, shoulder.B
    for tone in base.p:
        for p, n in zip(base.p[tone], base.n[tone]):
            c = p.mean(1)
            # (Along the trench the root stays open; the pieces there come from the shoulder.)
            open_ = (c[:, 0] > a-.02) & (c[:, 0] < e+.02) & (c[:, 1] < 5.60) & (c[:, 2] > 1.30)
            keep.tris(REPAINT.get(tone, tone), p[~open_], n[~open_])
    skin.add(keep)
    w = WING
    k.relief(k.lean(w, -4.10, 1.0, .0, .0), skin, [(-4.10, 1.52), (-.10, 1.52), (.42, 1.72), (.10, 2.30), (-.55, 2.80), (-4.10, 2.80)], k.terrace(.070, step=.032, bevel=.010), "Ash")
    k.field(w, skin, [(-4.10, 1.52), (-.10, 1.52), (.42, 1.72), (.10, 2.30), (-.55, 2.80), (-4.10, 2.80)], [((-2.95, 0.), (0., 1.)), ((-2.3, 1.95), (1.25, 1.))], "Ash", high=.070, margin=.085)
    k.service(w, skin, (-3.62, 2.32), (.34, .26), .070)
    k.relief(w, skin, [(-4.38, 2.92), (-.68, 2.92), (-1.92, 4.02), (-2.40, 4.46), (-4.66, 4.46), (-4.66, 3.10)], k.terrace(.055, step=.026, ledge=.035, bevel=.010), "Ash")
    k.field(w, skin, [(-4.38, 2.92), (-.68, 2.92), (-1.92, 4.02), (-2.40, 4.46), (-4.66, 4.46), (-4.66, 3.10)], [((0., 3.66), (1., 0.))], "Ash", high=.055, margin=.085)
    k.relief(w, skin, [(-5.18, 4.62), (-2.60, 4.62), (-3.22, 5.24), (-3.62, 5.62), (-5.40, 5.62)], k.slab(.030, foot=-.02, bevel=.009, wide=.03), "Ash")
    # The spar cover: a beam over two plates out to the tip.
    k.bar(w, skin, [(-1.70, 1.40), (-1.70, 2.20), (-3.36, 4.30), (-4.55, 5.60)], k.rail(.14, .085, cut=.022), "Stone", fine=.10, rub=.5, shade=True, taper=(.2, 1.1), swell=((0., 1.1, 1.1), (1.6, 1.25, 1.2), (3.4, .95, .95), (5.2, .7, .7)))
    k.bar(UNDER, skin, [(-1.70, .60), (-1.70, 2.20), (-3.36, 4.30), (-4.55, 5.60)], k.rail(.18, .095, cut=.024), "Slate", fine=.10, rub=.5, shade=True, taper=(.2, 1.1))
    for x0, x1, u0, u1 in ((-4.10, .60, .70, 2.05), (-4.30, -.90, 2.25, 3.40)):
        k.relief(UNDER, skin, k.rect(x0, x1, u0, u1, .20), k.terrace(.050, step=.022, ledge=.035), "Graphite")
    # The hinges of the flaps under wedges.
    for u in (.66, 2.46, 4.52):
        f = float(np.interp(first.HINGE, (0., 1.), (float(b.of(np.array(u), (0,))[0]), float(b.of(np.array(u), (3,))[0]))))
        q = k.lean(w, f-.34, f+.62, .115, .015)
        k.relief(q, skin, [(f-.05, u-.10), (f+.46, u-.10), (f+.62, u), (f+.46, u+.10), (f-.05, u+.10), (f-.05, u+.06), (f-.05, u-.06)], k.slab(0., foot=-.13, bevel=.010, wide=.02), "Graphite")
    # The rods that move the flaps, in the open beside each wedge.
    for u in (.86, 2.66, 4.32):
        f = float(np.interp(first.HINGE, (0., 1.), (float(b.of(np.array(u), (0,))[0]), float(b.of(np.array(u), (3,))[0]))))
        p, n, _, _ = w.frame([(f+.52, u), (f-.10, u)])
        k.piston(skin, p[0]+n[0]*.045, p[1]+n[1]*.050, .022)


def leading(skin):
    """The wing's leading edge, port: a sheath of bare worn metal in three lengths. Seen from ahead it is all there is of the wing."""
    b = body.WING_PORT
    x = lambda f, u: float(b.of(np.array(u), (0,))[0])*(1.-f)+float(b.of(np.array(u), (3,))[0])*f
    for u0, u1 in ((1.62, 3.02), (3.05, 4.42), (4.45, 5.98)):
        for face in (WING, UNDER):
            k.relief(face, skin, [(x(.004, u0), u0), (x(.004, u1), u1), (x(.075, u1), u1), (x(.075, u0), u0)], k.slab(.010, foot=-.012, bevel=.004, gap=.004, wide=.02), "Worn", shade=False)


def fin(skin):
    """The fin, port: two layers on its flanks and a foot that grips the cowl."""
    base = Skin()
    first._fin(base)
    base.p["Slate"] += base.p.pop("Ember", [])
    base.n["Slate"] += base.n.pop("Ember", [])
    out = Skin()
    for tone in base.p:
        out.p[REPAINT.get(tone, tone)] += base.p[tone]
        out.n[REPAINT.get(tone, tone)] += base.n[tone]
    skin.add(out)
    b = body.FIN_PORT
    for face in (1., -1.):
        c = k.span(b, face)
        at = lambda f, u: (float(b.of(np.array(u), (0,))[0])*(1.-f)+float(b.of(np.array(u), (3,))[0])*f, u)
        u1, u2 = b.span[1], b.tip*.80
        k.relief(c, skin, [at(.16, u1+.04), at(.20, u2-.10), at(.62, u2-.10), at(.70, u2-.34), at(.70, u1+.04)], k.terrace(.050, step=.022, ledge=.030), "Ash")
        k.relief(c, skin, [at(.75, u1+.10), at(.75, u2-.40), at(.70, u2-.10), at(.90, u2-.10), at(.92, u1+.10)], k.slab(.028, foot=-.02, bevel=.010, wide=.02), "Slate")
        k.relief(c, skin, [at(.16, u2+.04), at(.20, b.tip-.05), at(.93, b.tip-.05), at(.93, u2+.04)], k.slab(.030, foot=-.02, bevel=.010, wide=.02), "Ash")
        k.relief(c, skin, [at(.18, u2+.10), at(.185, u2+.19), at(.92, u2+.19), at(.92, u2+.10)], k.low(.0335, .02, .002), "Ember")


def airbrake():
    """The upper leaves of the port flaps, shut, with their pressed faces. They turn on the second Wyvern's hinge."""
    with body.laid():
        leaf = first.airbrake()
        leaf.p.pop("Seal"), leaf.n.pop("Seal")          # (its lower sheet lay over it; the pieces below carry it where it belongs)
        skin, b = k.Plating(17).add(leaf), body.WING_PORT
        under = first.Surface(b.over.at, b.over.step, -b.over.side)
        for y0, y1 in first.FLAPS:
            k0, k1 = (float(np.interp(y, b.rows[:, 1], b.span)) for y in (y0, y1))
            under.grid(skin, "Seal", np.linspace(first.HINGE+.012, 1.-.05/b.chord(k0)-.008, 14), np.linspace(k0+.02, k1-.02, 14), -.026)
        outline.flap_faces(skin)
        return skin


def outside():
    """Everything fixed on the outside, without the glass."""
    with body.laid():
        return _outside()


def _outside():
    skin, side = k.Plating(), k.Plating(11)
    _dark(skin)
    first._stern(skin)
    first._threshold(skin)
    first._nose_well(skin)
    first._bay(skin)
    for build in (backbone, arch, brow, stern, belly, outline.aerials):
        build(skin)
    for build in (first._wells, cabin, deck, flank, cowl, shoulder.build, wing, leading, tips, fin, glow, outline.side, first._brace):
        build(side)
    mouth(side)
    other = side.mirrored()
    for d in (other.p, other.n, other.c):
        d["Stbd"] = d.pop("Port")
    return skin.add(side).add(other).add(first.canopy_frame())


def mouth(skin):
    """The lining of the intake as it was (first._engine) without the plates and the old fan, but pale as in any aircraft, or the
    mouth is a black hole at noon; and the nozzle with its whole throat, which the end of the engine's body used to close."""
    old = Skin()
    first._engine(old)
    at = first.INTAKE
    for tone in old.p:
        for p, n in zip(old.p[tone], old.n[tone]):
            q = body.ENGINE_PORT
            c = p.mean(1)
            # What lies inside the mouth or behind the hull is machinery; the rest was skin.
            r = np.maximum(np.abs(c[:, 1]-first.ENGINE_AT)/1.0, np.abs(c[:, 2]-1.30)/.62)
            inner = (r < .93) & (c[:, 0] > 2.) & (c[:, 0] < at+.7) & (tone not in ("Graphite", "Gun", "Slate")) | (c[:, 0] > 3.95) & (tone in ("Worn", "Carbon", "Seal"))
            lining = (c[:, 0] < at-.10) & (tone in ("Worn", "Carbon"))
            skin.tris(tone, p[inner & ~lining], n[inner & ~lining])
            skin.tris("Ash", p[inner & lining], n[inner & lining])
    wyvern3_mouth.build(skin)
    x, centre, wide, high = first.NOZZLE
    jet = Skin()
    nozzle(jet, x, centre, wide, high, 2.5, long=1.7, petals=16)
    skin.add(jet)
    # From the body's end to the throat.
    s, end = np.linspace(0., 10., 121), first.EXHAUST+.002
    edge = body.ENGINE_PORT._over(np.full_like(s, end), s)
    turn = np.arctan2((edge[:, 2]-centre[1])/high, (edge[:, 1]-centre[0])/wide)
    hole = _oval(turn, end, centre, .93*wide, .93*high, 2.5)
    q = np.concatenate((np.stack((edge[:-1], edge[1:], hole[1:]), 1), np.stack((edge[:-1], hole[1:], hole[:-1]), 1)))
    skin.flat("Carbon", q, np.tile(-X, (len(q), 1)))


def stern(skin):
    """Around the ramp: a trench with the lamps in it, outside of it a heavy frame, and the wall in two steps."""
    c = k.plane((first.STERN+.10, 0., 0.), -Y, Z)
    for s in (-1., 1.):
        path = [(s*1.93, -.02), (s*1.93, 1.28), (s*1.50, 2.24)]
        k.bar(c, skin, path if s > 0. else path[::-1], k.rail(.15, .150, foot=-.02, cut=.030, flange=.025, step=.045), "Stone", fine=.2, rub=.6, shade=True)
        k.relief(c, skin, k.rect(*sorted((s*2.10, s*3.10)), .10, 1.02, (.10, .22, .22, .10)), k.terrace(.070, foot=-.02, step=.030), "Slate")
        k.ribbed(c, skin, *sorted((s*2.26, s*2.94)), .26, .86, "Gun", pitch=.075, high=.045, foot=.06, along=False)
        # Two lines run up beside the lamps and turn into the wall.
        for i, r in enumerate((.018, .012)):
            y = s*(1.62+.05*i)
            spots = np.array([(y, .05, .03), (y, .92, .03)] if s > 0. else [(y, .05, .03), (y, 1.62, .03), (y-s*.10, 1.86, .03)])
            k.tube(skin, k.route(c, spots, .06), r, "Steel" if i == 0 else "Seal", 12, .4, .3)


def belly(skin):
    """Seen from the ground: two keels, plates between them, frames round the wells."""
    c = k.across(body.HULL_AT.under, -1., 0., (-2., 2.))
    f = k.across(body.HULL_AT.under, 6., 0., (-2., 2.))
    for s in (-1., 1.):
        k.bar(c, skin, [(4.05, s*1.45), (-5.60, s*1.45), (-6.10, s*1.15), (-6.80, s*1.15)], k.rail(.20, .110, cut=.026), "Slate", fine=.2, rub=.6, shade=True)
        k.joints(c, skin, [(4.05, s*1.45), (-5.60, s*1.45)], 1.6, .23, .122)
        x0, x1, y0, y1 = first.MAIN_WELL
        q = [(x1+.12, s*(y0-.12)), (x1+.12, s*(y1+.12)), (x0-.12, s*(y1+.12)), (x0-.12, s*(y0-.12)), (x1+.12, s*(y0-.12))]
        k.bar(c, skin, q, k.shaped(.10, -.02, .045, .012), "Slate", fine=.2, rub=.6)
        # Outside of the keels: a long flush plate cut off slantwise, a small thick one before it, and aft of the well one with a step.
        out = [(-.95, s*1.72), (2.35, s*1.72), (2.02, s*2.62), (-.95, s*2.62)]
        k.relief(c, skin, out if s > 0. else out[::-1], k.slab(.030, foot=-.03, bevel=.008, gap=.005, wide=.03), "Graphite")
        k.field(c, skin, out if s > 0. else out[::-1], [((.10, 0.), (0., 1.))], "Graphite", high=.030, margin=.05)
        out = [(2.47, s*1.72), (3.60, s*1.72), (3.60, s*2.40), (3.38, s*2.62), (2.14, s*2.62)]
        k.relief(c, skin, out if s > 0. else out[::-1], k.terrace(.060, step=.028, ledge=.05), "Slate")
        k.relief(c, skin, k.rect(-4.30, -3.40, *sorted((s*1.72, s*2.70)), (.05, .05, .05, .05)), k.slab(.026, foot=-.03, bevel=.008, gap=.005, wide=.03), "Graphite")
        k.relief(c, skin, k.rect(-5.40, -4.38, *sorted((s*1.72, s*2.50)), .12), k.terrace(.050, step=.022, ledge=.05), "Slate")
        k.relief(c, skin, k.rect(-2.95, -1.45, *sorted((s*1.70, s*2.20)), .06), k.low(.030, -.02, .010), "Graphite")
        k.ribbed(c, skin, -2.85, -1.55, *sorted((s*1.76, s*2.14)), "Gun", pitch=.085, high=.040, foot=.02)
    # Two plates right across, and between them four that leave the pipes free.
    # No two alike: aft a thick shield with cut corners, forward a flush skin with one raised door in it, beside the pipes long flush strips and short thick covers.
    shield = [(-5.90, -.62), (-5.90, .62), (-5.34, 1.18), (-3.86, 1.18), (-3.60, .92), (-3.60, -.92), (-3.86, -1.18), (-5.34, -1.18)][::-1]
    k.relief(c, skin, shield, k.terrace(.075, step=.030, ledge=.070), "Slate")
    k.field(c, skin, shield, [((-5.10, 0.), (0., 1.))], "Slate", high=.075, margin=.14)
    flat = k.rect(1.60, 3.90, -1.18, 1.18, .05)
    k.relief(c, skin, flat, k.slab(.026, foot=-.03, bevel=.008, gap=.005, wide=.03), "Graphite")
    k.field(c, skin, flat, [((3.02, 0.), (0., 1.)), ((1.60, .40), (1., 0.))], "Graphite", high=.026, margin=.06)
    k.relief(c, skin, k.rect(1.86, 2.78, -.98, .20, .09), k.terrace(.052, step=.022, ledge=.045), "Slate")
    for s in (-1., 1.):
        for a, b, thick in ((-3.40, -1.62, False), (-1.50, -.62, True), (-.50, 1.40, False)) if s > 0. else ((-3.40, -2.66, True), (-2.54, .30, False), (.42, 1.40, True)):
            out = k.rect(a, b, *sorted((s*.52, s*1.18)), .09 if thick else .03)
            if thick:
                k.relief(c, skin, out, k.terrace(.058, step=.024, ledge=.035), "Slate")
                k.bolts(c, skin, [(x, s*y) for x in (a+.14, b-.14) for y in (.66, 1.04)], .058, .010)
            else:
                k.relief(c, skin, out, k.slab(.026, foot=-.03, bevel=.008, gap=.005, wide=.03), "Graphite")
                k.flush(c, skin, k.corners(out, .05, c), .026, .0075)
    for a, b in ((8.22, 9.10), (4.30, 6.66)):
        k.relief(f, skin, k.rect(a, b, -.80, .80, .14), k.terrace(.050, step=.022, ledge=.035), "Graphite")
    # One long bay down the middle is open: pipes to the wells, a pump, brackets over them.
    k.relief(c, skin, k.rect(-3.30, 1.20, -.46, .46, .10), k.low(.078, -.03, .008), "Stone", [(k.rect(-3.18, 1.08, -.36, .36, .07), k.sunk(.078, .006, .006), "Seal")])
    for y, r, tone in ((-.24, .046, "Steel"), (-.12, .030, "Straw"), (.02, .022, "Seal"), (.07, .022, "Seal"), (.22, .058, "Gun")):
        k.tube(skin, k.route(c, [(x, y, r+.008) for x in np.linspace(-3.14, 1.04, 12)]), r, tone, 16, .4, .5)
    for x in (-2.60, -1.75, -.95, -.10, .70):
        k.bar(c, skin, [(x, -.36), (x, .36)], [(-.030, .0), (.030, .0), (.030, .118), (.022, .126), (-.022, .126), (-.030, .118)], "Slate", rub=.6)
        k.bolts(c, skin, [(x, y) for y in (-.31, .13, .31)], .126, .009)
    for x, y in ((-2.18, .22), (.30, -.24)):
        p, n, da, _ = c.frame([(x, y)])
        k.lathe(skin, p[0]+n[0]*.050-X*.11, X, [(.0, 0.), (.062, 0.), (.074, .012), (.074, .060), (.066, .066), (.066, .154), (.074, .160), (.074, .208), (.062, .220), (0., .220)], "Slate", 10, .6, .4)
    # Where she is jacked up and lashed down: four hard points.
    for x, y in ((3.10, 1.45), (-4.85, 1.45)):
        for s in (-1., 1.):
            p, n, _, _ = c.frame([(x, s*y)])
            k.lathe(skin, p[0]+n[0]*.095, n[0], [(.115, 0.), (.115, .020), (.100, .034), (.060, .034), (.054, .016, "Seal"), (0., .016, "Seal")], "Steel", 8, .9, .3)
    x0, x1, y = first.NOSE_WELL
    k.bar(f, skin, [(x1+.09, -y-.09), (x1+.09, y+.09), (x0-.09, y+.09), (x0-.09, -y-.09), (x1+.09, -y-.09)], k.shaped(.09, -.02, .040, .012), "Slate", fine=.2, rub=.6)
    # The walls of the wells: posts, a pressed panel in each field, lines along the top, one lamp to see the leg by. (No deeper than 5 cm: the leg folds in here.)
    x, u = first.MAIN_WELL, first.NOSE_WELL
    for a0, a1, b0, b1, low, w in ((x[0], x[1], x[2], x[3], -.30, .42), (x[0], x[1], -x[3], -x[2], -.30, .42), (u[0], u[1], -u[2], u[2], -.40, -.10)):
        for o, along, long, lit in (((a0, b0), X, a1-a0, True), ((a1, b1), -X, a1-a0, False), ((a0, b1), -Y, b1-b0, False), ((a1, b0), Y, b1-b0, False)):
            wall = k.plane((*o, 0.), along, Z)
            n = max(2, round(long/.42))
            for i in range(n+1):
                t = .05+(long-.10)*i/n
                k.bar(wall, skin, [(t, low), (t, w-.02)], k.rail(.050, .036, -.01, .008, .010, .004), "Stone", rub=.4)
                if i < n:
                    k.relief(wall, skin, k.rect(t+.06, t+(long-.10)/n-.06, low+.04, max(w-.16, low+.12), .03), k.low(.012, -.01, .005), "Slate")
            for z, r, tone in ((w-.10, .016, "Steel"), (w-.055, .011, "Straw")):
                k.tube(skin, k.route(wall, [(.03, z, .050-r), (long-.03, z, .050-r)]), r, tone, 12, .4, .4)
            if lit:
                k.relief(wall, skin, k.rect(long*.36, long*.64, w-.24, w-.17, .01), k.low(.046, .0, .004), "Gun", [(k.rect(long*.36+.02, long*.64-.02, w-.222, w-.188, .006), k.sunk(.046, .040, .003), "Lamp")])


def flank(skin):
    """Below the chine from the service bay aft, port: dark armour with one sunk machine bay."""
    c = MID
    v = c.of
    for x0, x1 in ((.35, 2.06), (-5.90, -4.20)):
        q = k.lean(c, x0, x1, .070, .020)
        out = box(c, x0, x1, 1.16, 1.84, (.0, .0, .12, .12))
        k.relief(q, skin, out, k.slab(0., foot=-.075, bevel=.016, wide=.03), "Dusk")
        k.field(q, skin, out, [((x0+.90, 0.), (0., 1.))], "Dusk")
    k.bar(c, skin, [(.22, v(1.10)), (.22, v(1.90)), (-4.08, v(1.90)), (-4.08, v(1.10)), (.22, v(1.10))], k.rail(.12, .100, cut=.024, flange=.025, step=.035), "Slate", fine=.1, rub=.6, shade=True)
    for x in (-1.20, -2.64):
        k.bar(c, skin, [(x, v(1.14)), (x, v(1.86))], k.rail(.10, .085, cut=.020, flange=.02, step=.03), "Slate", fine=.1, rub=.6)
    k.ribbed(c, skin, -1.10, .12, v(1.20), v(1.80), "Gun", pitch=.095, high=.050)
    k.ribbed(c, skin, -3.98, -2.74, v(1.20), v(1.80), "Gun", pitch=.095, high=.050)
    for i, r in enumerate((.050, .036, .036, .022)):
        k.tube(skin, k.route(c, [(x, v(1.30+.145*i), .040) for x in np.linspace(-2.64, -1.20, 8)]), r, ("Steel", "Straw", "Gun", "Steel")[i], 18, .4, .4)
    for x in (-1.60, -2.24):
        k.bar(c, skin, [(x, v(1.18)), (x, v(1.82))], k.shaped(.045, .02, .100, .008), "Slate", rub=.5)
    # Over the service bay, in the shadow of the cowl, a lamp under a small hood: it lights the door and whoever works at it.
    out = box(c, 2.72, 3.78, 2.235, 2.330, .02)
    k.relief(c, skin, out, k.low(.052, -.02, .006), "Gun", [(box(c, 2.78, 3.72, 2.250, 2.300, .008), k.sunk(.052, .030, .003), "Lamp")])
    k.bar(c, skin, [(2.70, v(2.350)), (3.80, v(2.350))], k.shaped(.045, -.02, .095, .006), "Slate", rub=.6)


def glow(skin):
    """What burns while her running lights are on, besides red and green: flat strips that show her outline in the dark, port."""
    def strip(c, a, b, wide=.050, up=0.):
        way = k.unit(np.subtract(b, a))
        side = np.array((-way[1], way[0]))*wide
        a, b = np.asarray(a, float), np.asarray(b, float)
        frame = np.array((a-side-way*.03, b-side+way*.03, b+side+way*.03, a+side-way*.03))
        inner = np.array((a-side*.55, b-side*.55, b+side*.55, a+side*.55))
        k.relief(c, skin, frame, k.low(up+.014, -.02, .004), "Gun", [(inner, k.sunk(up+.014, up+.009, .002), "Lamp")], shade=False)
    v = MID.of
    strip(FORE, (7.10, FORE.of(1.71)), (7.70, FORE.of(1.71)), .034)                 # the bow, in the channel under the chine
    strip(MID, (-5.55, v(3.60)), (-4.95, v(3.60)), .040, .050)                      # the stern's flank
    b = body.WING_PORT
    at = lambda f, u: (float(b.of(np.array(u), (0,))[0])*(1.-f)+float(b.of(np.array(u), (3,))[0])*f, u)
    for face in (WING, UNDER):
        strip(face, at(.30, 5.86), at(.52, 5.86), .036)
    b = body.FIN_PORT
    for face in (1., -1.):
        u = b.tip*.80+.02
        strip(k.span(body.FIN_PORT, face), at(.34, u-.30), at(.56, u-.30), .036, .050)


def tips(skin):
    """The turned up ends of the wings: armour like the rest, with one line of colour."""
    b = body.WING_PORT
    for face in (1., -1.):
        c = k.span(b, face)
        at = lambda f, u: (float(b.of(np.array(u), (0,))[0])*(1.-f)+float(b.of(np.array(u), (3,))[0])*f, u)
        k.relief(c, skin, [at(.14, 6.16), at(.16, 6.80), at(.93, 6.80), at(.93, 6.16)], k.slab(.022, foot=-.012, bevel=.008, wide=.02), "Ash")
