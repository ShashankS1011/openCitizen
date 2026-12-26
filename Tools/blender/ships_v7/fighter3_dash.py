"""The dashes of the armoured fighters: the layers of the armoured Wyvern's (wyvern3_dash.py) round the helm of shrike_cockpit.py,
each in a form of its own. The Shrike: a sewn cover in one sweep, and under the displays one low curved band from side to side.
The Kestrel: a hood bent from flat sheet with straight edges, and under the displays square shelves full of switches. Displays and
switches stay where they are.

NumPy only, in the axes of shrike_cockpit.py: the pilot's eye at EYE, +X forward, +Y port, +Z up.
"""
from __future__ import annotations

import numpy as np

import fighter3_nest as nest
import seat_kit
import shrike_cockpit as cockpit
from armour_kit import Plating, Ring, X, Y, Z, bar, block, bolts, flush, hose, latch, low, plane, prism, rect, relief, route, shaped, sunk, tube, unit
from shrike_skin import Surface, pchip

# (|y|, x of the pilot's edge, height there). It ends in front of the sill of the narrowest seat.
RIM = ((0., 1.862, 1.127), (.06, 1.860, 1.127), (.18, 1.842, 1.127), (.29, 1.806, 1.124), (.36, 1.782, 1.112), (.44, 1.748, 1.108), (.515, 1.714, 1.101), (.575, 1.722, 1.076), (.630, 1.775, .960),
       (.70, 1.830, .820))
# The same, folded from sheet.
FOLDED = ((0., 1.862, 1.127), (.120, 1.862, 1.127), (.360, 1.780, 1.122), (.515, 1.712, 1.106), (.580, 1.720, 1.080), (.635, 1.775, .960), (.70, 1.830, .820))


def cover(site, flat=False):
    out = float(site.sill(np.array(1.9))[0])-.050
    side = float(site.sill(np.array(1.9))[1])-.035
    rim = tuple((FOLDED if flat else RIM)[:-1])+((.70, 1.830, max(.800, side+.03)), (out-.005, 1.850, side+.01))
    # (It ends inside the rolled edge of the sill and passes under it.)
    wide = lambda x: site.sill(np.asarray(x, float))[..., 0]-.058
    lid = lambda x, y: site.sill(x)[..., 1]-.036+1.5*np.maximum(site.sill(x)[..., 0]-.066-np.abs(y), 0.)

    def old(x, y):
        x = np.asarray(x, float)
        e = site.sill(x)
        mid = pchip([1.86, 1.98, 2.50, 3.10, 3.70, 4.10], [1.112, 1.112, .985, .815, .690, .640], x)
        k = np.clip((np.abs(y)/wide(x)-.34)/.64, 0., 1.)
        k = k*k*(3.-2.*k)
        return mid*(1.-k)+(e[..., 1]-.035)*k
    long = site.end > 3.5
    return seat_kit.Cover(rim, old, wide, site.end, seams=(.150, .400, .585), rows=(2.36, 2.28, 2.22), aft=(2.92, 2.84) if long else (site.end-.02, site.end-.06),
                          foot=3.58 if long else site.end-.02, blend=.50, hollow=.55, slot=long, lid=lid, flat=flat)


def _hole(a0, a1, b0, b1, cut, out):
    return np.array([(out*a, b) for a, b in rect(a0, a1, b0, b1, cut)])


def face(skin):
    """Beside each display the plate it is let into, then the one for the side panel, turned to the pilot."""
    for s in (1., -1.):
        out = -s                                             # which way of a the ship's side lies
        c, r, u, f = cockpit.screen(s)
        chart = plane(c-f*.0045, r, u)
        q = np.array([(out*a, b) for a, b in ((-.1435, -.150), (.186, -.150), (.202, -.134), (.202, .104), (.186, .119), (-.1435, .119))])
        hole = np.array([(out*a, b) for a, b in ((-.1435, -.1100), (.1480, -.1100), (.1480, -.0800), (.1885, -.0800), (.1885, .0850), (.1480, .0850), (.1480, .1040), (-.1435, .1040))])
        if cockpit.NEST:        # (the larger glass and the row of keys under it take what was bare plate)
            q = np.array([(out*a, b) for a, b in ((-.1435, -.160), (.194, -.160), (.210, -.144), (.210, .104), (.194, .119), (-.1435, .119))])
            hole = np.array([(out*a, b) for a, b in ((-.1435, -.1510), (.1905, -.1510), (.1965, -.1450), (.1985, -.1230), (.1985, .0960), (.1965, .0985), (.1480, .0995), (-.1435, .0995))])
        # (Round the display and its two knobs a stepped edge; to the middle it is open, there the engine panel stands.)
        frame = np.array([q[1], q[2], q[3], q[4], q[5], hole[7], hole[6], hole[5], hole[4], hole[3], hole[2], hole[1], hole[0], q[0]])
        relief(chart, skin, frame, [Ring(0., -.050, dirt=.8), Ring(0., -.008, dirt=.4), Ring(0., -.0034, rub=.5), Ring(.0022, 0., rub=.9), Ring(.0045, 0.)], "Slate", shade=False)
        # Behind it a dark sheet: between the frames one looked out through the nose.
        back = plane(c-f*.034, r, u)
        o, n = back.frame([(0., 0.)])[0][0], back.frame([(0., 0.)])[1][0]
        q4 = np.array([o+r*out*a+u*b for a, b in ((-.150, -.120), (.215, -.120), (.215, .100), (-.150, .100))])
        old = Plating()
        old.tris("Seal", np.array((q4[[0, 1, 2]], q4[[0, 2, 3]])), np.tile(n, (2, 3, 1)))
        skin.add(old.both())
        if not cockpit.NEST:
            flush(chart, skin, [(out*a, b) for a, b in ((-.12, -.130), (-.03, -.130), (.06, -.130), (.15, -.130), (.195, -.09), (.195, .09))], 0., .0032)
            bar(chart, skin, [(out*-.128, -.1185), (out*.170, -.1185)], shaped(.0032, -.004, .004, .001), "Carbon", fine=.2)
        # The side panel in a thick ring of its own.
        c2, r2, u2, f2 = cockpit.wing(s)
        ring = plane(c2, r2, u2)
        relief(ring, skin, _hole(-.0835 if cockpit.NEST else -.094, .098, -.104, .102, .014 if cockpit.NEST else .022, out), [Ring(0., -.075, dirt=.8), Ring(0., -.002, rub=.4), Ring(.0045, .0045, rub=.9), Ring(.012, .0045)], "Slate",
               [(_hole(-.0770, .0770, -.0845, .0845, .016, out), sunk(.0045, -.030, .002), "Seal")])
        bolts(ring, skin, [(out*a, b) for a in ((.0875,) if cockpit.NEST else (-.0855, .0875)) for b in (-.070, .0, .070)], .0045, .0030)
        # Under it a rail for the hand.
        rail = [(-.066, -.100, -.010), (-.066, -.122, .014), (.066, -.122, .014), (.066, -.100, -.010)]
        tube(skin, route(ring, [(out*a, b, z) for a, b, z in rail], .015, .01), .0062, "Steel", 12, .8, .1)
        # Outside: the cheek runs from the ring forward under the cover.
        a = c2+r2*out*.094-f2*.030
        b = np.array((2.10, s*.640, 0.))
        a = np.array((a[0], a[1], 0.))
        way = unit(a-b)*(-s)
        long = float(np.linalg.norm(a-b))/2.
        wall = plane(np.array((*(a+b)[:2]/2., .90)), way, Z)
        e0 = (long, -long) if s < 0. else (-long, long)       # aft end, fore end
        cheek = Plating()
        relief(wall, cheek, np.array([(e0[0], -.18), (e0[1], -.18), (e0[1], -.128), (e0[0]*.4+e0[1]*.6, -.045), (e0[0], .060)]), [Ring(0., -.03), Ring(0., -.003, rub=.4), Ring(.004, .001, rub=.8), Ring(.02, .001)], "Graphite")
        skin.add(cheek.both())      # (from the second seat its back is seen past the displays)
        # Below the plates a lower tier closes the way to the panel over the knees.
        low, wide = (.160, .198) if cockpit.NEST else (.150, .19)
        p, q = c-u*low-f*.012, c2-u2*.104-f2*.020
        edge = np.array((c+r*out*-.150-u*low-f*.012, p+r*out*wide, q+r2*out*.085))
        foot = np.array((2.02, 0., .872))+np.array(((0., s*.02, 0.), (0., s*.36, 0.), (-.02, s*.60, 0.)))
        for i in range(2):
            quad = np.array((edge[i], edge[i+1], foot[i+1], foot[i]))
            n = unit(np.cross(quad[1]-quad[0], quad[3]-quad[0]))
            n = n*np.sign(-n[0])
            old = Plating()
            old.tris("Graphite", np.array((quad[[0, 1, 2]], quad[[0, 2, 3]])), np.tile(n, (2, 3, 1)))
            skin.add(old.both())


def sides(skin, site):
    """Beside the knees, between the side panel and the sill: a low console that slopes to the pilot, with keys, one dial and a cable."""
    for s in (1., -1.):
        inner, outer = .600, float(site.sill(np.array(1.70))[0])-.105
        wide = outer-inner
        if wide < .10:
            continue
        tilt = unit((-.55, -s*.35, .76))
        r = unit(np.cross(Z, tilt))
        u = np.cross(tilt, r)
        o = np.array((1.60, s*(inner+outer)/2., .690))
        chart = plane(o, r, u)
        h = min(.5*wide+.02, .105)
        q = rect(-h, h, -.085, .085, .014)
        relief(chart, skin, q, [Ring(.004, -.09), Ring(0., -.004, rub=.4), Ring(.003, 0., rub=.9), Ring(.012, 0.)], "Graphite")
        n = int((2.*h-.03)//.029)
        for i in range(n):
            for j in range(2):
                seat_kit.key(chart, skin, ((i-(n-1)/2.)*.029, .020+j*.030), ("Lamp", "Stone", "Lamp", "Amber", "Stone", "Lamp")[(i+3*j+(2 if s < 0. else 0)) % 6], (.021, .021))
        seat_kit.knob(chart, skin, (-.028, -.040), .012, .6*s)
        seat_kit.knob(chart, skin, (.028, -.040), .012, -.8*s)


def _band(y, b):
    """The Shrike's band: along the ship's width y, across b (forward and up), its back a little round."""
    y, b = np.broadcast_arrays(np.asarray(y, float), np.asarray(b, float))
    x = pchip((0., .15, .34, .50, .60, .70, .80), (1.832, 1.806, 1.738, 1.668, 1.612, 1.545, 1.462), np.abs(y))
    z = pchip((0., .34, .50, .60, .70, .80), (.828, .828, .818, .800, .776, .748), np.abs(y))
    round_ = 3.2*b*b
    return np.stack((x+.55*b+.835*round_, y, z+.835*b-.55*round_), -1)


BAND = Surface(_band, (.03, .01), 1.)
if BAND.frame(np.array(((.1, 0.),)))[1][0][0] > 0.:
    BAND.side = -1.


def band(skin, site):
    """One low curved band under displays and side panels: keys in three groups, a padded part for the hand, a line of light below."""
    out = float(site.sill(np.array(1.50))[0])-.120
    y = np.linspace(-out, out, 49)
    ends = [(out+.012, -.018), (out+.012, .018)]
    q = np.array([(k, -.036) for k in y]+ends+[(k, .036) for k in y[::-1]]+[(-a, -b) for a, b in ends])
    relief(BAND, skin, q, [Ring(0., -.040, dirt=.6), Ring(0., -.0045, rub=.4), Ring(.0040, 0., rub=.9), Ring(.008, 0.)], "Slate")
    for s in (-1., 1.):
        pad = np.array([(s*k, -.026) for k in np.linspace(.200, .345, 9)]+[(s*k, .026) for k in np.linspace(.345, .200, 9)])
        relief(BAND, skin, pad, [Ring(0., -.002), Ring(0., .003), Ring(.0025, .0062), Ring(.007, .0078), Ring(.016, .0080)], "Hood")
        for i in range(4):
            for b in (-.0125, .0145):
                seat_kit.key(BAND, skin, (s*(.385+.030*i), b), ("Stone", "Lamp", "Stone", "Amber")[(i+(b > 0.)) % 4], (.022, .019))
        for i in range(3):
            seat_kit.key(BAND, skin, (s*(.058+.032*i), .0145), "Stone" if i else "Lamp", (.024, .019))
        for i in range(2):
            seat_kit.knob(BAND, skin, (s*(.066+.046*i), -.0150), .0085, s*(.5-.9*i))
        for i in range(3):
            seat_kit.toggle(BAND, skin, (s*(.530+.034*i), .004), up=i != 1)
        for i in range(4):
            for b in (-.0125, .0145):
                seat_kit.key(BAND, skin, (s*(.650+.029*i), b), ("Lamp", "Stone", "Stone")[(i+2*(b > 0.)) % 3], (.021, .019))
    bar(BAND, skin, [(k, -.0315) for k in y], shaped(.0014, -.004, .0008, .0003), "Faint", rub=0., fine=.03)


def shelves(skin):
    """The Kestrel's switches: under each display a square shelf of plate, screwed on, with toggles in a row over a row of keys."""
    for s in (-1., 1.):
        c, r, u, f = cockpit.screen(s)
        n = unit(f*.45+Z*.72)
        up = unit(np.cross(n, r))
        chart = plane(c+r*(-s)*.026-u*(.192 if cockpit.NEST else .158)+f*.028, r, up)
        out = -s
        q = rect(-.158, .158, -.036, .036, .009)
        relief(chart, skin, q, [Ring(0., -.050, dirt=.6), Ring(0., -.004, rub=.5), Ring(.004, 0., rub=1.), Ring(.012, 0.)], "Slate",
               [(rect(-.128, .128, -.0290, .0290, .004), sunk(0., -.0045, .0015), "Carbon")])
        bolts(chart, skin, [(a, b) for a in (-.143, .143) for b in (-.020, .020)], .0, .0052)
        floor = plane(chart.frame([(0., 0.)])[0][0]-n*.0045, r, up)
        for i in range(7):
            guard = i in (0, 6)
            seat_kit.toggle(floor, skin, (out*(-.108+.036*i), .0115), guard, i % 3 != 1, "Ochre" if guard else "Steel", "Wine")
        for i in range(9):
            seat_kit.key(floor, skin, (out*(-.112+.028*i), -.0165), ("Stone", "Lamp", "Stone", "Stone", "Amber")[(i+(s > 0.)) % 5], (.020, .014))
        for a in (-.054, .054):
            bar(floor, skin, [(a, -.001), (a, .026)], shaped(.0012, -.001, .0008, .0002), "Mark", rub=0.)
        # A straight rail before it: the hand rests on it when she shakes.
        rail = [(-.146, -.040, -.012), (-.146, -.056, .010), (.146, -.056, .010), (.146, -.040, -.012)]
        tube(skin, route(chart, rail, .010, .01), .0055, "Gun", 12, .8, .1)
        # Outside the side panel one more square plate of toggles, upright.
        c2, r2, u2, f2 = cockpit.wing(s)
        side = plane(c2-u2*.140+f2*.010, r2, unit(np.cross(unit(f2+Z*.5), r2)))
        relief(side, skin, rect(-.088, .088, -.024, .024, .007), [Ring(0., -.045, dirt=.6), Ring(0., -.004, rub=.5), Ring(.004, 0., rub=1.), Ring(.010, 0.)], "Graphite")
        for i in range(5):
            seat_kit.toggle(side, skin, (out*(-.060+.030*i), 0.), False, i % 2 == 0)


def _build(site, square):
    kept, cockpit.SITE = cockpit.SITE, site
    try:
        skin = Plating(11)
        c = cover(site, square)
        c.pads(skin)
        c.lip(skin)
        face(skin)
        if square:
            sides(skin, site)
            shelves(skin)
        else:
            band(skin, site)
        if cockpit.NEST:
            skin.add(nest.build(site, square))
            for d in (skin.p, skin.n, skin.c):       # (no colours inside but what warns)
                for old, new in (("Amber", "Lamp"), ("Ochre", "Steel")):
                    if old in d:
                        d.setdefault(new, []).extend(d.pop(old))
    finally:
        cockpit.SITE = kept
    return skin


def shrike(site=cockpit.SHRIKE):
    return _build(site, False)


def kestrel(site):
    return _build(site, True)
