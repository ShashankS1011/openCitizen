"""The shoulder of the Wyvern's port engine in layered armour: the first square of the hull made this way. NumPy only.

From the crown outwards: a heat exchanger under slats in a thick surround, a plate bolted over each shoulder, then the joint
between engine and wing, left open as a trench with the pipes of the engine in it, then the wing's own armour. Small things
lie in the trench and round the exchanger; the plates beside them stay quiet.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k
    from .wyvern3_lines import ENGINE_PORT, WING_PORT
except ImportError:
    import armour_kit as k
    from wyvern3_lines import ENGINE_PORT, WING_PORT

X, Y, Z = np.eye(3)
COWL = k.across(ENGINE_PORT.back, -2.2, 5.)         # v = 0 on the crown, negative outboard
WING = k.span(WING_PORT)
A, B = -4.36, .92                                   # the open part, along the ship: between the two collars
SHOULDER, LIP, EDGE = -.73, -1.27, .98               # crown to shoulder, shoulder to trench, trench to wing plate
HEAT = (-3.86, -.74, .43)                           # the exchanger: x from and to, half its width


def frame(skin):
    """What shows through the gaps: the pressure skin, hoops and stringers."""
    # (The engine's own dark lining runs behind all this at .125. At the same depth the two showed through each other in jagged patches.)
    COWL.grid(skin, "Carbon", np.linspace(A, B, 44), np.linspace(-1.95, -1.10, 34), .115)
    COWL.grid(skin, "Seal", np.linspace(A, B, 44), np.linspace(-1.10, 1.40, 50), .115)
    WING.grid(skin, "Carbon", np.linspace(A, B, 44), np.linspace(.25, 1.20, 9), .115)
    for x in np.arange(A+.10, B, .40):
        k.bar(COWL, skin, [(x, -1.72), (x, 1.3)], k.shaped(.060, -.13, -.060, .010), "Slate", dirt=.5)
        k.bar(WING, skin, [(x, .42), (x, 1.1)], k.shaped(.060, -.12, -.055, .010), "Slate", dirt=.5)
    for v in (LIP-.035, SHOULDER+.015, -SHOULDER-.015):
        k.bar(COWL, skin, [(A, v), (B, v)], k.shaped(.050, -.13, -.030, .008), "Gun", dirt=.3)


def exchanger(skin):
    """Slats across the crown in three bays, in a surround that stands a hand high."""
    u0, u1, half = HEAT
    cross = (u0+(u1-u0)/3., u1-(u1-u0)/3.)
    for x in np.arange(u0+.05, u1-.03, .074):
        if min(abs(x-c) for c in cross) > .095:
            k.bar(COWL, skin, [(x, -half-.01), (x, half+.01)], k.slat(.10, .050, .010, .055), "Gun", rub=.55, dirt=.25)
    for v in (-.215, .215):
        k.bar(COWL, skin, [(u0, v), (u1, v)], k.shaped(.030, -.10, .020, .006), "Carbon", rub=.4)
    for x in cross:
        k.bar(COWL, skin, [(x, -half-.02), (x, half+.02)], k.rail(.12, .100, -.10, .022, .030, .050), "Slate", fine=.06, rub=.5)
    out = -SHOULDER
    for s in (-1., 1.):
        k.plate(COWL, skin, k.rect(A, B, *sorted((s*half, s*out))), "Slate", .015, foot=-.11, bevel=.010)
    for a, b in ((A, u0), (u1, B)):
        k.plate(COWL, skin, k.rect(a, b, -half, half), "Slate", .015, foot=-.11, bevel=.010)
    # The surround runs round in one piece; the long sides have a notch where the crew hooks on.
    w = half+.115
    path = [(-2.3, -w), (u1+.02, -w), (u1+.135, -w+.115), (u1+.135, w-.115), (u1+.02, w), (u0-.02, w), (u0-.135, w-.115), (u0-.135, -w+.115), (u0-.02, -w), (-2.3, -w)]
    k.bar(COWL, skin, path, k.rail(.15, .105, foot=-.01, cut=.026, flange=.030, step=.030), "Stone", fine=.07, rub=.5, shade=True)
    for s in (-1., 1.):
        for x in cross:
            k.relief(COWL, skin, k.rect(x-.13, x+.13, *sorted((s*(w-.12), s*(w+.12))), .04), k.low(.124, .02, .010), "Graphite")
            k.bolts(COWL, skin, [(x+a, s*w) for a in (-.075, .075)], .124, .010)


def crown(skin):
    """Ahead of the exchanger the hatch over the gearbox, between two ribbed fields."""
    u0, u1 = HEAT[1]+.30, B-.14
    k.relief(COWL, skin, k.rect(u0, u1, -.36, .36, .07), k.terrace(.070, step=.030, ledge=.035), "Graphite")
    grip = k.soft(k.rect(u1-.17, u1-.12, -.07, .07), .018, 3)
    q = k.soft(k.rect(u0+.14, u1-.085, -.26, .26, .05), .018, 3)
    k.relief(COWL, skin, q, k.slab(.092, foot=.06, bevel=.007, wide=.02), "Ash", [(grip, k.sunk(.092, .055, .004), "Seal")])
    k.bar(COWL, skin, [(u1-.145, -.074), (u1-.145, .074)], k.shaped(.016, .075, .090, .004), "Steel", rub=.8)
    for v in (-.17, .17):
        k.latch(COWL, skin, (u1-.085, v), .078, math.pi)
        k.hinge(COWL, skin, (u0+.135, v), .13, .080, math.pi/2.)
    for s in (-1., 1.):
        k.ribbed(COWL, skin, u0-.02, u1, *sorted((s*.44, s*.74)), "Gun", pitch=.085, high=.045, foot=.0)


def shoulders(skin):
    """The heaviest armour of the ship, over the bend of the cowl: long terraced blocks that overlap."""
    for s in (-1., 1.):
        for a, b in ((A, -2.70), (-2.70, -.95), (-.95, B)):
            k.plate(COWL, skin, k.rect(a, b, *sorted((s*-SHOULDER, s*-LIP))), "Slate", 0., bevel=.008)
        v = lambda w: s*w
        for n, (x0, x1) in enumerate(((-.98, B-.02), (-2.78, -.86), (A+.02, -2.66))):
            q = k.lean(COWL, x0, x1, .030, -.012)
            out = [(x0, v(.87)), (x0+.09, v(.81)), (x1, v(.81)), (x1, v(1.25)), (x0+.42, v(1.25)), (x0+.30, v(1.14)), (x0, v(1.14))]
            sink = [(k.soft(k.rect(-2.16, -1.72, *sorted((v(.955), v(1.105))), .035), .012, 3), k.sunk(.115, .060, .008, .012), "Slate")] if n == 1 else []
            k.relief(q, skin, out, k.terrace(.115, foot=-.06, step=.050, ledge=.040, bevel=.024), "Ash", sink)
        # A handhold in the sunk tray, a lifting lug on the front block.
        q = k.lean(COWL, -2.78, -.86, .030, -.012)
        k.block(q, skin, (-1.94, v(1.03)), (.26, .034), "Steel", foot=.060, top=.092, cut=.010, bevel=.005)
        q = k.lean(COWL, -.98, B-.02, .030, -.012)
        k.relief(q, skin, k.rect(.02, .46, *sorted((v(.89), v(1.15))), .05), k.low(.135, .10, .008), "Stone")
        k.bolts(q, skin, [(x, v(w)) for x in (.07, .41) for w in (.94, 1.10)], .135, .011)
        k.relief(q, skin, k.soft(k.rect(.15, .33, *sorted((v(.97), v(1.07))), .02), .015, 3), k.low(.168, .12, .008), "Gun", [(k.round_hole((.24, v(1.02)), .026), k.sunk(.168, .136, .004), "Seal")])


def valley(x, out=0.):
    """The bottom of the joint between cowl and wing at x, `out` metres up along the line that halves it; and that line."""
    x = np.atleast_1d(np.asarray(x, float))
    o, up = [], []
    for a in x:
        v, u = np.linspace(-1.95, -1.2, 300), np.linspace(.2, 1.6, 200)
        p, q = COWL.at(np.full(300, a), v), WING.at(np.full(200, a), u)
        i = int(np.argmax(p[:, 2] > np.interp(p[:, 1], q[:, 1], q[:, 2])))
        n = COWL.frame([(a, v[i])])[1][0]+WING.frame([(a, np.interp(p[i, 1], q[:, 1], u))])[1][0]
        o.append(p[i])
        up.append(k.unit(n*(0., 1., 1.)))
    o, up = np.array(o), np.array(up)
    side = np.cross(X, up)          # towards the cowl
    return o+up*out, up, side


def trench(skin):
    """The pipes of the engine in the joint. Everything here goes somewhere."""
    x = np.linspace(A, B, 76)
    o, up, side = valley(x)
    lane = lambda a, h, pick=slice(None): (o+up*h+side*a)[pick]
    # Two mains, one bright, one lagged; three cables beside them.
    k.tube(skin, lane(.020, .020), .050, "Steel", 20, .4, .35)
    k.tube(skin, lane(-.110, .030), .036, "Straw", 18, .4, .35)
    for i in range(3):
        wave = .006*np.sin(x*7.+i*2.)[:, None]
        k.tube(skin, lane(.105+.026*i, .055+.030*i)+up*wave, .0115, "Seal", 10, .1, .3)
    at = lambda q, a, h: (lambda m: (m[0]+m[1]*h+m[2]*a)[0])(valley(q))
    for q in (-3.86, -2.50, -1.10, .30):
        k.fitting(skin, at(q, .020, .020), at(q+.18, .020, .020), .051)
        k.fitting(skin, at(q+.31, -.110, .030), at(q+.42, -.110, .030), .037, "Gun")
    # Brackets from the hoops: a saddle under the mains, a strap over them.
    for q in np.arange(A+.50, B, .80):
        m, w, s = (v[0] for v in valley(q))
        flat = k.plane(m+w*.080, -X, s)
        k.block(flat, skin, (0., -.02), (.060, .32), "Slate", foot=-.02, top=.006, cut=.012, bevel=.003)
        k.block(flat, skin, (0., -.02), (.030, .32), "Steel", foot=.0, top=.013, bevel=.003)
        k.bolts(flat, skin, [(0., .10), (0., -.045), (0., -.150)], .013, .0085)
    for q in (-3.10, -.12):
        # The manifold: a milled block with two caps, a gauge line and the pipe that dives into the cowl.
        m, w, s = (v[0] for v in valley(q))
        top = k.plane(m+w*.075, -X, s)
        k.relief(top, skin, k.rect(-.17, .17, -.15, .12, (.06, .03, .03, .03)), k.low(.055, -.09, .008), "Slate")
        for u, v, r in ((-.09, .035, .044), (.055, .035, .044), (.09, -.09, .028)):
            k.lathe(skin, m+w*.130+X*u+s*v, w, [(1.25*r, 0.), (1.25*r, .008), (r, .012), (r, .040), (.88*r, .048), (.50*r, .048), (.50*r, .040, "Seal"), (0., .040, "Seal")], "Steel" if r > .03 else "Ember", 8 if r > .03 else 24, .6)
        k.bolts(top, skin, [(.145, -.115), (.145, .095), (-.145, .095), (.01, -.10)], .055, .008)
        p = np.array([m+w*.14-s*.09-X*.06, m+w*.18-s*.09-X*.06, m+w*.18+s*.05-X*.17, m+w*.14+s*.20-X*.22, m+w*.02+s*.26-X*.22])
        k.tube(skin, k.soft_line(p, .05), .013, "Steel", 12, .5)
    # The struts of the bleed flaps, and a lamp for whoever works in here.
    for q in (-2.10, .42):
        k.piston(skin, at(q, .055, .130), at(q+.50, .10, .140), .027)
    for q in (-3.42, -1.62, -.50):
        m, w, s = (v[0] for v in valley(q))
        c = k.plane(m+w*.12+s*.225, -X, k.unit(w+s*.5))
        k.block(c, skin, (0., 0.), (.20, .040), "Slate", foot=-.03, top=.012, cut=.008, bevel=.003)
        k.block(c, skin, (0., 0.), (.16, .018), "Lamp", foot=.0, top=.015, bevel=.002)
    # Covers bolted across, so the trench opens and shuts with the frames.
    for q0, q1 in ((-1.66, -.76), (-4.36, -3.70), (.58, .96)):
        e, g = COWL.frame([((q0+q1)/2., LIP+.03)]), WING.frame([((q0+q1)/2., EDGE-.02)])
        e, g = e[0][0]+e[1][0]*.012, g[0][0]+g[1][0]*.012
        c = k.plane((e+g)/2.*(0., 1., 1.), X, g-e)
        h = np.linalg.norm(e-g)/2.
        k.relief(c, skin, k.rect(q0, q1, -h-.05, h+.05, .11 if q0 == -1.66 else 0.), k.terrace(.085, foot=-.05, step=.036, bevel=.018), "Slate")
        if q1-q0 > .6:
            k.ribbed(c, skin, q0+.16, q1-.16, -h+.08, h-.08, "Gun", pitch=.080, high=.032, foot=.082)
            k.bolts(c, skin, [(u, v) for u in (q0+.15, q1-.15) for v in (-h-.012, h+.012)], .036, .008)


def root(skin):
    """The root of the wing along the trench: a dark first layer, on it a ribbed field and a heavy kerb."""
    for a, b in ((A, -2.60), (-2.60, B)):
        k.plate(WING, skin, k.rect(a, b, EDGE-.10, 1.56), "Slate", 0., foot=-.11, bevel=.008)
    k.bar(WING, skin, [(A, EDGE+.02), (-1.86, EDGE+.02), (-1.74, EDGE+.12), (-.68, EDGE+.12), (-.56, EDGE+.02), (B-.30, EDGE+.02)], k.rail(.12, .080, cut=.020, flange=.025, step=.028), "Stone", fine=.10, rub=.5, shade=True)
    k.ribbed(WING, skin, A+.10, -1.95, EDGE+.16, 1.46, "Slate", pitch=.105, high=.045, foot=-.01)
    k.ribbed(WING, skin, -.42, .10, EDGE+.16, 1.46, "Slate", pitch=.105, high=.045, foot=-.01)
    # Between them the service point: tank cap and breather.
    c, r = (-1.21, 1.33), .105
    k.relief(WING, skin, k.rect(-1.62, -.80, EDGE+.23, 1.50, .05), k.low(.050, -.01, .010), "Ash", [(k.round_hole(c, r, 28), k.sunk(.050, .006, .006), "Seal")])
    p, n, _, _ = WING.frame([c])
    k.lathe(skin, p[0]+n[0]*.004, n[0], [(.092, 0.), (.092, .026), (.084, .036), (.060, .036), (.056, .026), (0., .026)], "Graphite", 28, .5, .1, X)
    q = k.plane(p[0]+n[0]*.030, X, np.cross(n[0], X))
    k.block(q, skin, (0., 0.), (.095, .020), "Steel", top=.014, r=.008, bevel=.003, turn=.5)
    k.bolts(WING, skin, k.round_hole(c, .128, 8), .050, .006)


def build(skin):
    for part in (frame, exchanger, crown, shoulders, trench, root):
        part(skin)
