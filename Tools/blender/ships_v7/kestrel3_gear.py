"""The four legs of the armoured Kestrel: a square casting, a short bright rod, two broad wheels, one door. NumPy only, metres.

Each leg is one piece that the game slides 1.25 m up into the hull. So nothing may stand higher or wider than the leg it replaces
(kestrel_v7_gear_*.glb), and the wheels end just above the skin of the belly when they are in.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k
except ImportError:
    import armour_kit as k

X, Y, Z = np.eye(3)
WHEEL, HALF, AT = .315, .098, .212      # radius, half the width of a tyre, how far out it stands
TOP = 1.47
LEGS = {"gear_nose_port": (10.20, 3.80), "gear_main_port": (-4.60, 3.80), "gear_main_stbd": (-3.80, -4.80), "gear_fore_stbd": (5.80, -4.80)}
GROUND = -1.648


def wheel(skin, s):
    """One wheel; s: 1 the outer, -1 the inner one."""
    o = np.array((0., s*AT-HALF, WHEEL))
    w, r = 2.*HALF, WHEEL
    tyre = [(.195, .012), (.245, .0), (r-.030, .012), (r-.004, .038)]
    for i in range(4):
        a = .038+(w-.076)*i/4.
        b = .038+(w-.076)*(i+1)/4.
        tyre += [(r, a+.006), (r, b-.010), (r-.012, b-.007), (r-.012, b-.001)]
    k.lathe(skin, o, Y, [*tyre, (r-.004, w-.038), (r-.030, w-.012), (.245, w), (.195, w-.012)], "Seal", 56, .15, .5)
    k.lathe(skin, o, Y, [(.196, .006), (.206, .010), (.206, w-.010), (.196, w-.006)], "Gun", 48, .6, .3)
    # The rim, dished on both sides, six bolts and six holes outside; the brake inside.
    out = o+Y*(w if s > 0. else 0.)
    k.lathe(skin, out-Y*s*.006, Y*s, [(.198, .0), (.198, .006), (.180, .006), (.165, -.030), (.095, -.034), (.090, .004), (.080, .012), (.040, .012), (.036, .024), (0., .024)], "Slate", 48, .7, .3)
    c = k.plane(out, X*(1. if s < 0. else -1.), Z)
    ring = lambda r_, n, off=0.: [(r_*math.cos(a), r_*math.sin(a)) for a in off+np.arange(n)*math.tau/n]
    k.bolts(c, skin, ring(.062, 6), .006, .009)
    for u in ring(.130, 8, .2):
        k.relief(c, skin, k.round_hole(u, .017, 14), [k.Ring(0., -.043), k.Ring(0., -.038, rub=.6), k.Ring(.003, -.038)], "Seal", shade=False)
    k.lathe(skin, o+Y*(0. if s > 0. else w), -Y*s, [(.198, -.004), (.185, .0), (.170, -.02), (.160, -.02), (.160, .012), (.085, .012), (.085, .0), (0., .0)], "Gun", 40, .4, .5)


def door(skin):
    """Hangs outside the wheels, a slab as thick as those of the belly; inside a frame, two ribs and the lugs of its rods."""
    way = k.unit((0., .13, -1.))
    o = np.array((0., .330, 1.28))
    out = np.cross(way, X)*(1. if np.cross(way, X)[1] > 0. else -1.)
    outer, inner = k.plane(o+out*.030, -X, -way), k.plane(o-out*.030, X, -way)
    edge = np.array([(-.36, .06), (.36, .06), (.36, -.62), (.27, -.71), (-.27, -.71), (-.36, -.62)])
    k.relief(outer, skin, edge, [k.Ring(0., -.060), k.Ring(0., -.012, rub=.6), k.Ring(.012, 0., rub=1.), k.Ring(.04, 0.)], "Skid")
    k.relief(outer, skin, k.rect(-.28, .28, -.56, -.05, (.10, .0, .10, .0)), k.low(.014, -.004, .006), "Slate")
    k.flush(outer, skin, [(x, y) for x in (-.325, .325) for y in (.02, -.30, -.60)], 0., .010)
    rim = k.rect(-.300, .300, -.640, .0, .06)
    k.relief(inner, skin, edge, [k.Ring(0., -.060), k.Ring(0., -.004, rub=.6), k.Ring(.004, 0., rub=.8)], "Slate", [(rim, k.sunk(0., -.030, .004), "Graphite")])
    for y in (-.20, -.43):
        k.bar(inner, skin, [(-.298, y), (.298, y)], k.shaped(.040, -.032, .0, .006), "Slate", rub=.5)
    for x in (-.15, .15):
        k.bar(inner, skin, [(x, -.63), (x, -.01)], k.shaped(.030, -.032, -.006, .005), "Slate", rub=.5)
    for x in (-.12, .12):
        head = o-out*.030+X*x-way*-.32
        k.prism(skin, head, k.unit(-out), way, [(-.02, -.035), (.040, -.020), (.040, .020), (-.02, .035)], .026, "Gun", .005)
        k.piston(skin, (x*.75, .125, .985), head-out*.030, .017, share=.5)


def leg():
    """Out is +Y, ahead +X, the ground at 0."""
    skin = k.Plating(31)
    for s in (1., -1.):
        wheel(skin, s)
    k.lathe(skin, (0., -AT-.05, WHEEL), Y, [(0., 0.), (.036, 0.), (.036, 2.*AT+.10), (0., 2.*AT+.10)], "Steel", 24, .5, .2)
    # The foot: a milled block on the axle, deeper than it is wide; on it the rod and its gland.
    k.prism(skin, (0., 0., WHEEL), X, Z, [(-.100, -.060), (-.060, -.090), (.060, -.090), (.100, -.060), (.100, .060), (.075, .150), (-.075, .150), (-.100, .060)], .180, "Slate", .012)
    for s in (1., -1.):
        k.bolts(k.plane((0., s*.090, WHEEL), -X*s, Z), skin, [(u, v) for u in (-.066, .066) for v in (-.045, .055)], 0., .011)
    k.lathe(skin, (0., 0., 0.), Z, [(.086, .460), (.098, .464), (.098, .492), (.082, .500), (.082, .512), (.070, .516), (.070, .82)], "Gun", 36, .6, .2)
    k.lathe(skin, (0., 0., 0.), Z, [(.0715, .516), (.0715, .80)], "Steel", 40, .05, 0.)
    # The casting: a square tube with its corners cut, a flange below, plates on two sides, a head that goes into the hull.
    octo = lambda a, c: k.rect(-a, a, -a*.92, a*.92, c)
    for z0, z1, a, tone in ((.735, .775, .150, "Gun"), (.770, 1.300, .118, "Slate"), (1.290, TOP, .160, "Graphite")):
        k.prism(skin, (0., 0., (z0+z1)/2.), X, Y, octo(a, a*.36), z1-z0, tone, .010)
    k.bolts(k.plane((0., 0., .735), X, -Y), skin, [(u, v) for u in (-.108, .108) for v in (-.098, .098)], 0., .012)
    for s in (1., -1.):
        side = k.plane((0., s*.1086, 1.03), -X*s, Z)
        k.relief(side, skin, k.rect(-.062, .062, -.21, .22, .03), k.low(.018, -.006, .006), "Ash" if s < 0. else "Slate")
        k.bolts(side, skin, [(u, v) for u in (-.040, .040) for v in (-.175, .185)], .018, .008)
        # Pressure and brake down the leg to the axle.
        k.hose(skin, [(-.135, s*.070, 1.18), (-.175, s*.080, 1.08), (-.185, s*.085, .74), (-.150, s*.090, .55), (-.092, s*.070, .40)], .013, bend=.09)
    # The scissors behind, a strut ahead that takes the braking.
    pins = [np.array((-.150, 0., .800)), np.array((-.300, 0., .625)), np.array((-.115, 0., .425))]
    for a, b, w in ((pins[0], pins[1], .100), (pins[2], pins[1], .064)):
        d, long = k.unit(b-a), float(np.linalg.norm(b-a))
        k.prism(skin, a, d, k.unit(np.cross(Y, d)), [(-.030, -.034), (long*.5, -.024), (long+.024, -.022), (long+.024, .022), (long*.5, .024), (-.030, .034)], w, "Slate", .007, [(k.rect(long*.30, long*.66, -.011, .011, .005), "Seal")])
    for p in pins:
        k.lathe(skin, p-Y*.066, Y, [(0., 0.), (.020, 0.), (.022, .003), (.022, .129), (.020, .132), (0., .132)], "Steel", 20, .6, .2)
    k.piston(skin, (.300, 0., 1.420), (.150, 0., .800), .034, share=.58)
    for p in ((.300, 0., 1.420), (.150, 0., .800)):
        k.prism(skin, p, X, Z, [(-.045, -.035), (.045, -.035), (.030, .05), (-.030, .05)], .095, "Gun", .006)
    # Two square lamps on a bracket, a bar before each.
    c = k.plane((.118, 0., 1.105), Y, Z)
    k.relief(c, skin, k.rect(-.105, .105, -.060, .060, .018), k.low(.050, -.01, .008), "Graphite", [(k.rect(y-.036, y+.036, -.034, .034, .010), k.sunk(.050, .034, .004, .004, "Steel"), "Lamp") for y in (-.050, .050)])
    door(skin)
    return skin


def placed(name):
    """The leg where it stands on the ship; on the starboard side it is the mirror image."""
    x, y = LEGS[name]
    skin = leg()
    skin = skin if y > 0. else skin.mirrored()
    return skin.moved(lambda p: p+np.array((x, y, GROUND)))


if __name__ == "__main__":
    s = leg()
    p = np.concatenate([q for v in s.p.values() for q in v]).reshape(-1, 3)
    print(sum(len(q) for v in s.p.values() for q in v), p.min(0), p.max(0))
