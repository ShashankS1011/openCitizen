"""The armoured Wyvern's place for the pilot: the same layers as her outside, laid round the same live displays.

From the glass towards the pilot: a matt padded cover in sewn pieces, a hood that folds over both displays, one thick face plate in
which displays, pods and the attitude ball are set, a lower tier with doors and vents above the knees, and on each side a console
that turns towards the seat. Displays, pods and switches of the game keep their places (wyvern2_dash.py: TO, SCALE). Nothing here
rises above the front bow or the old cover, seen from the eye (test_wyvern_armour.py).

Metres, +X forward, +Y port, +Z up. Sides are built by s = +1, -1, not mirrored, because of the lettering.
"""
from __future__ import annotations

import math

import numpy as np

import seat_kit
import wyvern2_dash as was
import wyvern3_lines as lines
from armour_kit import Plating, Ring, Y, Z, bar, block, flush, hose, lathe, latch, plane, prism, rect, relief, route, shaped, soft_line, sunk, tube, unit
from build_wyvern_refit import mfd_frame
from build_wyvern_shade import DASH_UP, DASH_WIDTH
from seat_kit import key, knob, toggle, word
from shrike_skin import Surface, pchip
from wyvern_refit_mesh import Mesh

EYE = np.array((6.66, 0., 1.32))
K = was.SCALE
END = was.END

# The pilot's edge of the cover, and how high it stands: over the displays a hood, beside them low, so that one looks out over it.
RIM = ((0., 7.500, 1.197), (.06, 7.497, 1.197), (.20, 7.440, 1.197), (.33, 7.385, 1.195), (.415, 7.352, 1.187), (.480, 7.346, 1.152), (.535, 7.390, 1.035), (.590, 7.440, .945),
       (.70, 7.470, .902), (.95, 7.440, .885), (1.31, 7.400, .850))


def wide(x):
    """Half the width of the old cover, which fits the hull."""
    return np.interp(x, was._CUTS, was._WIDE)


def _old(x, y):
    x = np.clip(x, was.LIP, END)
    w = wide(x)
    return was._top(x, np.clip(y/w, -1., 1.))[..., 2]


COVER = seat_kit.Cover(RIM, _old, wide, END)
edge, high, top = COVER.edge, COVER.high, COVER.top


def _screen(s):
    """The plane of a display: a runs towards the middle of the ship... seen from the seat always to the right; b up. Zero is its front."""
    p, r, u, f = mfd_frame(s)
    at = (p-was.FROM)*K+was.TO
    return plane(at, r, u), at, r, u, f


def face(skin, marks):
    """One thick plate on each side of the middle; the display and its pod are let into it. Behind the ball it is open."""
    for s in (-1., 1.):
        chart, o, r, u, f = _screen(s)
        out = -s                                  # which way of a the outer side lies
        near, far, low, up_ = was.bounds()
        n0, a0, lo, hi = (near-was.OUT)*K+.0040, (far+was.OUT)*K+.0040, (low-was.DOWN)*K-.0040, (up_-was.DOWN)*K+.0040
        pod = np.array((DASH_WIDTH+was.POD, DASH_UP-.007))*K
        p1, pl, ph = pod[0]+.0330, pod[1]-.0395, pod[1]+.0400
        edge_ = .312
        # The opening: display and pod in one, stepped. Towards the middle the plate ends at the display.
        q = [(-n0, lo), (a0, lo), (a0, pl), (p1, pl), (p1, ph), (a0, ph), (a0, hi), (-n0, hi), (-n0, hi+.026), (edge_-.075, hi+.026), (edge_, hi-.046), (edge_, -.175), (edge_-.040, -.230), (-n0, -.230)]
        q = np.array([(out*a, b) for a, b in q])
        relief(chart, skin, q, [Ring(0., -.060, dirt=.9), Ring(0., -.0120, dirt=.6), Ring(0., -.0072, rub=.5), Ring(.0030, -.0042, rub=.9), Ring(.012, -.0042)], "Slate")
        relief(chart, skin, np.array([(out*a, b) for a, b in ((-.150, -.238), (.318, -.238), (.318, .125), (-.150, .125))]), [Ring(0., -.075), Ring(0., -.050)], "Seal")
        # Outside the pod: a small field of its own with two guarded switches, a vent above, screws.
        spot = lambda a, b: (out*a, b)
        sheet = plane(o-f*.0042, r, u)
        inner = np.array([spot(a, b) for a, b in ((.200, -.168), (.280, -.168), (.306, -.146), (.306, -.022), (.200, -.022))])
        relief(sheet, skin, inner, [Ring(0., -.002), Ring(0., .0022, rub=.4), Ring(.0018, .0040, rub=.8), Ring(.01, .0040)], "Graphite", [(np.array([spot(a, b) for a, b in rect(.211, .295, -.066, -.036, .006)]), sunk(.0040, -.0085, .0015), "Seal")])
        up = plane(o-f*.0002, r, u)
        for i in range(6):
            bar(up, skin, [spot(.213, -.0615+i*.0044), spot(.293, -.0615+i*.0044)], shaped(.0013, -.008, -.0008, .0004), "Carbon", rub=.2)
        flush(up, skin, [spot(.206, -.028), spot(.300, -.028), spot(.206, -.162), spot(.276, -.162)], 0., .0030)
        words = (("BUS A", "BUS B"), ("PUMP", "ICE")) if s > 0 else (("CABIN", "O2"), ("BEACON", "DUMP"))
        for i, b in enumerate((-.094, -.138)):
            for k, a in enumerate((.227, .279)):
                if i and k and s > 0 or not i or not k:
                    toggle(up, skin, spot(a, b), guard=(i, k) == (1, 0) and s < 0, up=(i+k) % 2 == 0)
                    word(marks, up, words[i][1-k if s > 0 else k], spot(a, b+(.0235 if (i, k) == (1, 0) and s < 0 else .0185)), .0046)
        # Five keys down the outer edge of the big frame.
        beside = plane(o+f*.0040, r, u)
        for i in range(5):
            key(beside, skin, spot(.1828, .0560-i*.0330), ("Cool", "Mark", "Cool", "Mark", "Cool")[i], (.0095, .0150))
        # Under the display one long lip carries the wrists; screws along the edges of the plate.
        flush(chart, skin, [spot(a, -.2170) for a in (-.12, -.04, .04, .12, .20)]+[spot(a, hi+.013) for a in (-.10, .0, .10, .20)], -.0042, .0034)
        bar(chart, skin, [spot(-.146, -.2070), spot(.262, -.2070)], [(-.004, -.006), (.004, -.006), (.004, .002), (.001, .006), (-.003, .006), (-.004, .003)], "Carbon", fine=.2)
        # What was open beside the hood is closed by a cheek that runs back to the low cover.
        a, b = o+r*out*.312-f*.020, np.array((7.62, s*.600, 0.))
        a = np.array((a[0]-.010, a[1], 0.))
        side = unit(a-b)*(-s)                     # to the right as one looks at it from outside
        c = plane(np.array((*(a+b)[:2]/2., .985)), side, Z)
        long = np.linalg.norm(a-b)/2.
        e0, e1 = (long, -long) if s < 0 else (-long, long)      # aft end, fore end
        # Its upper edge keeps under the cover all the way.
        rise = [(e, min(1.075, float(top(*(a[:2]*(1.-t)+b[:2]*t))))-.985-.030) for t, e in ((t, e0*(1.-t)+e1*t) for t in (1., .8, .6, .4, .2, 0.))]
        line = np.array([(e0, -.150), (e1, -.150)]+rise)
        relief(c, skin, line, [Ring(0., -.03), Ring(0., -.003, rub=.4), Ring(.004, .001, rub=.8), Ring(.02, .001)], "Graphite")
        flush(c, skin, [(e0*k+e1*(1.-k), z) for k, z in ((.92, -.135), (.92, .06), (.10, -.135))], .001, .0034)
    # Below the ball the two plates meet on a post.
    prism(skin, (7.505, 0., .895), Y, Z, rect(-.052, .052, -.075, .062, .012), .030, "Graphite", .004)
    prism(skin, (7.560, 0., .925), Y, Z, rect(-.090, .090, -.140, .035, .012), .020, "Graphite", .003)
    # And behind the ball, so that no hole shows beside it (the pointers over it run on their own strip).
    prism(skin, (7.735, 0., 1.000), Y, Z, rect(-.140, .140, -.120, .150, .012), .010, "Graphite", .003)


def centre(skin, marks):
    """Under the ball, over the seam between the two frames, one strip with what the engines need, down into the pedestal.
    (The starter itself is a live switch and stays on the port frame.)"""
    tilt = unit((.334, 0., .943))
    o = np.array((7.424, 0., .905))
    c = plane(o, -Y, tilt)
    f = np.cross(-Y, tilt)
    low_, high_, wide_ = -.150, .1080, .0400
    relief(c, skin, np.array([(-wide_, low_), (wide_, low_), (wide_, high_-.010), (wide_-.010, high_), (-wide_+.010, high_), (-wide_, high_-.010)]),
           [Ring(0., -.070), Ring(0., .0030, rub=.4), Ring(.0028, .0058, rub=.9), Ring(.012, .0058)], "Slate",
           [(rect(-.0325, .0325, .0560, .0990, .006), sunk(.0058, -.0060, .002), "Seal"), (rect(-.0325, .0325, -.0480, .0480, .005), sunk(.0058, .0028, .0012), "Graphite")])
    # Fire: a handle to pull, in a well.
    at = lambda a, b, d: o-Y*a+tilt*b+f*d
    for a in (-.0150, .0150):
        prism(skin, at(a, .0775, .004), -Y, tilt, rect(-.0024, .0024, -.0045, .0045), .012, "Steel", .0006)
    prism(skin, at(0., .0775, .0150), -Y, tilt, rect(-.0240, .0240, -.0080, .0080, .0040), .0085, "Guard", .0022)
    word(marks, plane(at(0., 0., .0194), -Y, tilt), "FIRE", (0., .0775), .0062)
    on = plane(at(0., 0., .0028), -Y, tilt)
    for i, a in enumerate((-.0170, .0170)):
        toggle(on, skin, (a, .0190), guard=True)
        word(marks, on, ("ENG 1", "ENG 2")[i], (a, .0415), .0044)
        toggle(on, skin, (a, -.0230))
        word(marks, on, ("FUEL", "X-FEED")[i], (a, -.0420), .0044)
    # The auxiliary unit has a round key with a thin ring of light.
    p = at(0., -.0780, .0058)
    lathe(skin, p, f, [(.0185, 0.), (.0185, .0030), (.0165, .0046), (.0140, .0046), (.0135, .0020)], "Steel", 32, .8, .1)
    lathe(skin, p, f, [(.0132, .0010), (.0132, .0040), (.0116, .0042)], "Faint", 32, .1, 0.)
    lathe(skin, p, f, [(.0115, .0010), (.0115, .0062), (.0102, .0074), (0., .0070)], "Graphite", 32, .7, .1)
    word(marks, plane(at(0., 0., .0058), -Y, tilt), "AUX", (0., -.1040), .0050)
    flush(c, skin, [(a, b) for a in (-.0345, .0345) for b in (-.0560, .0520, -.1350)], .0058, .0026)


def _apron(t, v):
    """From the pilot's edge (0) back over the knees to the old apron (1) and down to the deck (2). v: share of the half width."""
    t, v = np.broadcast_arrays(np.asarray(t, float), np.asarray(v, float))
    y = v*1.235
    under = pchip((0., .44, .50, .58, .75, 1.31), (.853, .853, .858, .850, .835, .800), np.abs(y))
    front = pchip((0., .06, .20, .33, .45, .52, .60, .75, 1.31), (7.452, 7.440, 7.375, 7.330, 7.300, 7.350, 7.440, 7.475, 7.410), np.abs(y))
    a, b = np.clip(t, 0., 1.), np.clip(t-1., 0., 1.)
    belly = .055*np.sin(a*np.pi)
    x = front*(1.-a)+7.775*a+(8.08-7.775)*b+belly*.5
    z = under*(1.-a)+.600*a+(.02-.600)*b-belly
    return np.stack((x, y*(1.-.02*a-.08*b), z), -1)


APRON = Surface(_apron, (.10, .05), 1.)
if APRON.frame(np.array(((.5, .1),)))[1][0][2] > 0.:
    APRON.side = -1.


def knees(skin):
    """The lower tier: doors with latches in front of the shins, padded where a knee may touch, vents outside."""
    old = Plating()
    APRON.grid(old, "Seal", np.linspace(0., 2., 25), np.linspace(-1., 1., 61), .010)
    skin.add(old.both())
    plate = lambda up=.012: [Ring(.004, -.012, dirt=.8), Ring(.004, up-.004, rub=.4, dirt=.2), Ring(.0075, up, rub=.8), Ring(.03, up)]
    for s in (-1., 1.):
        q = lambda *k: np.array([(t, s*v) for t, v in k])
        relief(APRON, skin, q((.05, .112), (.05, .360), (.93, .360), (.93, .112)), plate(), "Slate", [(q((.22, .150), (.22, .322), (.80, .322), (.80, .150)), sunk(.012, .001, .003), None)])
        relief(APRON, skin, q((.24, .154), (.24, .318), (.78, .318), (.78, .154)), [Ring(0., -.004), Ring(0., .008), Ring(.004, .013), Ring(.012, .016), Ring(.04, .016)], "Pad")
        relief(APRON, skin, q((.05, .368), (.05, .560), (.93, .560), (.93, .368)), plate(), "Graphite", [(q((.25, .400), (.25, .530), (.72, .530), (.72, .400)), sunk(.012, -.012, .003), "Seal")])
        for t in np.linspace(.29, .68, 9):
            bar(APRON, skin, [(t, s*.402), (t, s*.528)], [(-.003, -.020), (.001, -.020), (.007, .010), (.003, .011)] if s > 0 else [(-.007, .010), (-.003, .011), (.003, -.020), (-.001, -.020)], "Carbon", rub=.4)
        # Behind its blades a dim warm lamp.
        bar(APRON, skin, [(.262, s*.405), (.262, s*.525)], shaped(.0060, -.011, -.0085, .0006), "Faint", rub=0., fine=.04)
        relief(APRON, skin, q((.05, .568), (.05, .985), (.93, .985), (.93, .568)), plate(), "Slate")
        latch(APRON, skin, (.50, s*.76), .012, math.pi/2.)
        for v in (.60, .95):
            block(APRON, skin, (.87, s*v), (.05, .05), "Gun", foot=.01, top=.017, bevel=.002)
        # The lower wall: two sheets and a kick rail.
        relief(APRON, skin, q((1.03, .112), (1.03, .545), (1.80, .545), (1.80, .112)), plate(), "Carbon")
        relief(APRON, skin, q((1.03, .555), (1.03, .985), (1.80, .985), (1.80, .555)), plate(), "Carbon")
        spots = [(t, s*v) for t in (.09, .89) for v in (.130, .345, .385, .545, .590, .965)]+[(t, s*v) for t in (1.08, 1.74) for v in (.13, .33, .525, .575, .78, .965)]
        flush(APRON, skin, spots, .012, .0045)
        # A dim line of light for the feet under the edge.
        bar(APRON, skin, [(.030, s*.13), (.030, s*.97)], shaped(.0014, -.004, .0008, .0003), "Faint", rub=0., fine=.04)
        for i, (v, r) in enumerate(((.565, .010), (.578, .0065), (.589, .008))):
            hose(skin, route(APRON, [(.90, s*v, .022), (1.15, s*v, .030), (1.55, s*(v+.02*i), .026), (1.92, s*(v+.03*i), .018)], .05, .03), r, "Seal" if i != 1 else "Graphite")
        for t in (1.12, 1.45, 1.75):
            bar(APRON, skin, [(t, s*.545), (t, s*.625)], shaped(.018, .010, .040, .002), "Steel", rub=.6)
    # In the middle a deep door over the cables to the pedals.
    q = np.array(((.05, -.104), (.05, .104), (1.80, .104), (1.80, -.104)))
    relief(APRON, skin, q, plate(), "Graphite", [(np.array(((1.12, -.065), (1.12, .065), (1.62, .065), (1.62, -.065))), sunk(.012, -.010, .003), "Seal")])
    for t in np.linspace(1.17, 1.57, 8):
        bar(APRON, skin, [(t, -.062), (t, .062)], shaped(.006, -.012, .009, .002), "Carbon")
    flush(APRON, skin, [(t, v) for t in (.12, .85, 1.74) for v in (-.085, .085)], .012, .0045)


def _wing(s):
    """The plane of the side console: towards the seat, its far edge no higher than the cover behind it was."""
    f = unit((-.74, -s*.40, .56))
    r = unit(np.cross(Z, f))
    u = np.cross(f, r)
    o = np.array((7.560, s*.835, .950))
    return plane(o, r, u), o, r, u, f


def wings(skin, marks):
    """A console on each side of the seat with its own small hood: keys, rotary switches, guarded toggles, and a rail to hold on to."""
    for s in (-1., 1.):
        chart, o, r, u, f = _wing(s)
        out = -s
        spot = lambda a, b: (out*a, b)                # a: from its middle towards the hull
        q = np.array([spot(a, b) for a, b in ((-.205, -.112), (.215, -.112), (.215, .060), (.165, .098), (-.165, .098), (-.205, .062))])
        body = [Ring(.012, -.190), Ring(0., -.150), Ring(0., -.004, rub=.4), Ring(.004, 0., rub=.9), Ring(.02, 0.)]
        relief(chart, skin, q, body, "Graphite", [(np.array([spot(a, b) for a, b in ((-.188, -.096), (.198, -.096), (.198, .052), (.156, .080), (-.156, .080), (-.188, .054))]), sunk(0., -.007, .002), "Carbon")])
        c = plane(o-f*.007, r, u)
        parts = (((-.184, -.052, -.092, .002), "Slate"), ((-.046, .072, -.092, .002), "Slate"), ((.078, .194, -.092, .002), "Slate"), ((-.150, .150, .010, .074), "Slate"))
        for (a0, a1, b0, b1), tone in parts:
            relief(c, skin, np.array([spot(a, b) for a, b in rect(a0, a1, b0, b1, .006)]), [Ring(0., -.002), Ring(0., .0024, rub=.4), Ring(.0016, .0040, rub=.8), Ring(.01, .0040)], tone)
            flush(c, skin, [spot(a, b) for a in (a0+.008, a1-.008) for b in (b0+.008, b1-.008)], .0040, .0024)
        up = plane(o-f*.003, r, u)
        for i, name in enumerate(("1", "2", "3", "4", "5")):
            toggle(up, skin, spot(-.112+i*.056, .034), guard=i == (4 if s > 0 else 0), up=i != 2)
        names = (("LIGHTS", "NAV", "TAXI", "POD", "FIRE") if s > 0 else ("SEAL", "AIR L", "AIR R", "WARM", "AUX"))
        for i in range(5):
            # Read from the left on both sides.
            word(marks, up, names[i], (-.112+i*.056, .0595), .0046)
        for i in range(4):
            for j in range(3):
                key(up, skin, spot(-.164+i*.031, -.077+j*.032), ("Cool", "Cool", "Mark", "Cool", "Mark", "Mark", "Cool", "Mark", "Cool", "Mark", "Cool", "Cool")[(i*3+j+(5 if s < 0 else 0)) % 12], (.023, .022))
        for i, turn in enumerate((-.9, .4)):
            knob(up, skin, spot(-.014+i*.056, -.040), .0150, turn*s)
            word(marks, up, (("TRIM", "GAIN") if s > 0 else ("TEMP", "FLOW"))[i], spot(-.014+i*.056, -.080), .0046)
        # A dial in a thick ring.
        p = c.frame([spot(.136, -.045)])[0][0]
        lathe(skin, p, f, [(.043, .002), (.043, .010), (.040, .013), (.036, .013), (.034, .008, "Seal"), (0., .008, "Seal")], "Carbon", 40, .7, .1)
        d = plane(p+f*.0082, r, u)
        for k in np.linspace(-2.2, 2.2, 23):
            w = np.array((math.sin(k), math.cos(k)))
            block(d, skin, w*.0290, (.0009, .0060 if round((k+2.2)/.2) % 5 == 0 else .0032), "Mark" if k < 1.5 else "Guard", foot=0., top=.0005, turn=-k, bevel=.0001)
        w = np.array((math.sin(-.7), math.cos(-.7)))
        block(d, skin, w*.0105, (.0016, .0290), "Mark", foot=.001, top=.0020, turn=.7, bevel=.0003)
        lathe(skin, p+f*.0082, f, [(.0050, 0.), (.0050, .003), (.0040, .004), (0., .004)], "Gun", 16)
        # The hood over it, padded like the big one, and the rail.
        q = [(-.214, .058), (-.172, .104), (.172, .104), (.222, .062)]
        line = route(chart, [(*spot(a, b), .012) for a, b in q], .03, .02)
        tube(skin, line, .0115, "Hood", 14, 0., .1)
        back = route(chart, [(*spot(a, b), -.080) for a, b in q], .03, .02)
        for k in range(len(line)-1):
            t = np.array((line[k], line[k+1], back[k+1], line[k], back[k+1], back[k])).reshape(2, 3, 3)
            old = Plating()
            n = unit(np.cross(line[k+1]-line[k], back[k]-line[k]))
            old.tris("Hood", t+u*.008, np.tile(n*(1. if n@u > 0. else -1.), (2, 3, 1)))
            skin.add(old)
        rail = [(*spot(-.150, -.112), -.020), (*spot(-.150, -.140), .010), (*spot(.150, -.140), .010), (*spot(.150, -.112), -.020)]
        tube(skin, route(chart, rail, .022, .01), .0085, "Steel", 14, .8, .1)
        # What it stands on: a leg back into the dash and the bundle of cables that comes out of it.
        prism(skin, o-f*.17-u*.10, r, u, rect(-.17, .17, -.12, .10, .03), .10, "Carbon", .01)
        for i in range(3):
            a = o-f*.150+r*out*(.150+.020*i)-u*.03
            hose(skin, [a, a-u*.10-f*.04, np.array((7.62+.02*i, s*(1.06+.02*i), .74)), np.array((7.76, s*(1.10+.02*i), .55))], (.009, .006, .007)[i], ("Seal", "Seal", "Graphite")[i])


def bars(skin):
    """The bars through the view have a back: a beam on their inner side with screws, a cable in clips and a handle at the foot."""
    from wyvern2_hull import BAR, GLASS, HOOP
    for s in (-1., 1.):
        x = np.linspace(HOOP+.02, GLASS[1]-.06, 40)
        p, n, _, _ = lines.HULL_AT.port.frame(np.stack((x, np.full_like(x, BAR)), 1))
        p, n = p*(1., s, 1.), n*(1., s, 1.)
        way = unit(np.gradient(p, axis=0))
        # It leans to the eye, so its depth does not take any more of the view than the bar itself.
        inward = unit(EYE-p)
        inward = unit(inward-way*np.sum(inward*way, 1)[:, None])
        side = np.cross(way, inward)
        w = .0125
        section = [(-w, .026), (w, .026), (w, .064), (w-.004, .068), (-w+.004, .068), (-w, .064)]
        rows = np.array([p+side*a+inward*b for a, b in section])
        mid = rows.mean(0)
        for a, b in zip(rows, np.roll(rows, -1, 0)):
            t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
            face_ = unit(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]))
            face_ *= np.sign(np.sum(face_*(t.mean(1)-np.tile((mid[:-1]+mid[1:])/2., (2, 1))), 1))[:, None]
            skin.tris("Graphite", t, np.repeat(face_[:, None], 3, 1), np.tile((.45, .1), (len(t), 3, 1)))
        for k in range(4, 40, 5):
            lathe(skin, p[k]+inward[k]*.068, inward[k], [(.0052, 0.), (.0052, .0012), (.0030, .0030), (.0022, .0014, "Seal"), (0., .0014, "Seal")], "Fastener", 10, .5, .2)
        # To pull oneself up by: it stands off towards the eye, behind the bar as the pilot sees it.
        a, b = 9, 17
        grip = [p[a]+inward[a]*.060, p[a]+inward[a]*.118, p[b]+inward[b]*.118, p[b]+inward[b]*.060]
        tube(skin, soft_line(np.array(grip), .020), .0105, "Hood", 14, .1, .1)
        for i in (a, b):
            lathe(skin, p[i]+inward[i]*.066, inward[i], [(.019, 0.), (.019, .005), (.014, .009), (.0105, .010)], "Steel", 18, .6, .2)
        cable = p+inward*.050+side*(w+.0045)*s
        tube(skin, cable[3:-2], .0034, "Seal", 8, .1, .2)
        for k in range(6, 38, 5):
            lathe(skin, cable[k]-way[k]*.006, way[k], [(.0034, 0.), (.0056, .0005), (.0056, .0115), (.0034, .0120)], "Steel", 10, .5, .2)


def build():
    """Everything of the dash that belongs to the hull."""
    skin, marks = Plating(11), Mesh()
    COVER.pads(skin)
    COVER.lip(skin)
    face(skin, marks)
    centre(skin, marks)
    knees(skin)
    wings(skin, marks)
    bars(skin)
    for part in (was._faced(marks), was._faced(was.kerbs())):
        skin.add(part)
    return skin
