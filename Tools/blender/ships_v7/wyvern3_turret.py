"""The Wyvern's dorsal turret made anew: the mount that turns and the twin guns that tilt. NumPy only, metres.

Pivots, muzzles and reach are the first one's (v7_turret_splitter.py): the guns hinge at (.12, 0, .56) above the mount, the
muzzles lie at (2.18, +-.26, 0) from the hinge. Everything that turns or slides shows how it does so: bearing caps, a toothed
ring, motors, recoil rods, feed chutes with links, hoses with slack in them.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k
except ImportError:
    import armour_kit as k

X, Y, Z = np.eye(3)
PIVOT, MUZZLE = np.array((.12, 0., .56)), (2.18, .26)


def base():
    skin = k.Plating(3)
    # The bearing: a skirt, the toothed ring, the turntable.
    k.lathe(skin, (0., 0., 0.), Z, [(.575, 0.), (.575, .030), (.560, .045), (.520, .045), (.520, .055, "Seal"), (.500, .055, "Seal"), (.500, .085, "Seal")], "Graphite", 72, .5, .2)
    for i in range(60):
        a = math.tau*i/60.
        d = np.array((math.cos(a), math.sin(a), 0.))
        k.block(k.plane(d*.500+Z*.070, np.cross(Z, d), Z), skin, (0., 0.), (.022, .028), "Steel", foot=-.01, top=.018, bevel=.003)
    k.lathe(skin, (0., 0., .085), Z, [(.530, 0.), (.545, .012), (.545, .040), (.530, .055), (.440, .055), (.440, .070), (.425, .080), (0., .080)], "Slate", 72, .5, .1)
    k.bolts(k.plane((0., 0., .140), X, Y), skin, k.round_hole((0., 0.), .488, 20), 0., .010)
    top = k.plane((0., 0., .165), X, Y)
    # The bed the cheeks stand on.
    bed = [(-.40, -.20), (-.32, -.30), (.28, -.30), (.38, -.20), (.38, .20), (.28, .30), (-.32, .30), (-.40, .20)]
    k.relief(top, skin, bed, k.terrace(.070, foot=-.01, step=.030, ledge=.025, bevel=.012), "Graphite")
    k.ribbed(top, skin, -.06, .26, -.10, .10, "Gun", pitch=.052, high=.018, foot=.068)
    for s in (-1., 1.):
        # A cheek: profile in the plane of the ship's length, two layers and the cap of the bearing.
        at = np.array((0., s*.375, 0.))
        side = [(-.34, .17), (.33, .17), (.36, .24), (.27, .46), (.26, .62), (.19, .70), (.04, .70), (-.04, .62), (-.15, .44), (-.34, .34)]
        k.prism(skin, at, X, Z, side, .050, "Slate", .010, holes=[(k.soft([(-.25, .22), (-.02, .22), (.01, .30), (-.10, .36), (-.25, .29)], .02, 3), "Carbon")])
        outer = [(-.02, .20), (.29, .20), (.31, .25), (.225, .45), (.215, .60), (.17, .655), (.06, .655), (.01, .60), (.00, .44)]
        k.prism(skin, at+Y*s*.036, X, Z, outer, .030, "Ash", .008)
        cap = PIVOT*(1., 0., 1.)+at+Y*s*.049
        k.lathe(skin, cap, Y*s, [(.098, 0.), (.098, .016), (.088, .026), (.066, .026), (.062, .018), (.046, .018), (.042, .034), (.020, .034), (.017, .024, "Seal"), (0., .024, "Seal")], "Gun", 40, .7, .2)
        k.bolts(k.plane(cap, -X*s, Z), skin, k.round_hole((0., 0.), .076, 8), .026, .0065)
        k.flush(k.plane(at+Y*s*.051, -X*s, Z), skin, [(-s*x, z) for x, z in ((.03, .23), (.265, .23), (.20, .43))], 0., .008)
        # The motor that turns the mount stands behind it, geared to the ring.
        m = np.array((-.36, s*.18, .15))
        k.lathe(skin, m, Z, [(.070, 0.), (.070, .030), (.058, .036), (.058, .150), (.066, .156), (.066, .176), (.050, .186), (.030, .186), (.030, .205), (0., .205)], "Steel" if s > 0. else "Gun", 28, .5, .2)
        for z in np.arange(.045, .145, .017):
            k.lathe(skin, m+Z*z, Z, [(.058, 0.), (.068, .001), (.068, .007), (.058, .008)], "Slate", 28, .5, .2)
        k.hose(skin, [m+Z*.205, m+Z*.26, m+np.array((.10, s*.05, .30)), m+np.array((.16, s*.10, .20)), m+np.array((.17, s*.12, .10))], .012, "Seal")
        # Outside, a box with the drive's electronics, its fins to the wind.
        b = k.plane(np.array((-.19, s*.400, .29)), -X*s, Z)
        k.relief(b, skin, k.rect(-.10, .10, -.075, .075, .02), k.low(.055, -.02, .008), "Graphite")
        for z in np.arange(-.050, .055, .020):
            k.block(b, skin, (0., z), (.150, .009), "Gun", foot=.05, top=.074, bevel=.002)
    # The strut that lifts the guns, on the middle line behind the drum.
    k.piston(skin, (-.30, 0., .24), (-.12, 0., .40), .030, share=.62, paint="Graphite")
    # A crash bar at the back.
    k.tube(skin, k.soft_line([(-.44, -.25, .165), (-.47, -.25, .30), (-.47, .25, .30), (-.44, .25, .165)], .06), .016, "Steel", 14, .6)
    return skin


def gun(skin, s):
    """One barrel with its cradle; the bore lies at y = s*.26."""
    a, end = np.array((0., s*MUZZLE[1], 0.)), MUZZLE[0]
    turn = lambda x, prof, tone="Gun", n=28: k.lathe(skin, a+X*x, X, prof, tone, n, .5, .2, Z)
    # Barrel, brake and bore: the last ring ends at the muzzle.
    turn(.60, [(.046, 0.), (.044, .60), (.036, .64), (.034, 1.20)])
    turn(end-.40, [(.034, 0.), (.050, .010), (.056, .020), (.056, .070), (.046, .078), (.046, .100), (.056, .108), (.056, .165), (.046, .173), (.046, .195), (.056, .203), (.056, .255), (.046, .263), (.046, .285), (.060, .296), (.060, .388), (.054, .400), (.026, .400), (.022, .390, "Scorched"), (.020, .28, "Seal"), (0., .28, "Seal")], "Gun", 32)
    turn(1.40, [(.036, 0.), (.052, .006), (.052, .060), (.036, .066)], "Straw")
    # The shroud: four rails and rings round the barrel, so one sees through to it.
    for x in np.linspace(.74, 1.32, 5):
        turn(x, [(.046, 0.), (.070, .001), (.070, .021), (.046, .022)], "Slate")
    for i in range(4):
        t = math.pi/4.+i*math.pi/2.
        d = np.array((0., math.cos(t), math.sin(t)))
        c = k.plane(a+X*1.02+d*.066, X, np.cross(d, X))
        k.block(c, skin, (0., 0.), (.66, .030), "Ash", foot=-.004, top=.014, cut=.010, bevel=.005)
    # Recoil rod above, gas tube below.
    k.prism(skin, a+np.array((1.30, 0., .072)), X, Z, [(-.034, -.040), (.034, -.040), (.022, .026), (.010, .040), (-.010, .040), (-.022, .026)], .030, "Gun", .004)      # (the lug that ties the rod to the barrel)
    k.piston(skin, a+np.array((.34, 0., .098)), a+np.array((1.30, 0., .098)), .019, share=.45, paint="Graphite")
    k.tube(skin, [a+np.array((.50, 0., -.085)), a+np.array((1.35, 0., -.085))], .013, "Steel", 14)
    turn(1.34, [(.046, 0.), (.078, .002), (.078, .040), (.046, .042)], "Graphite", 8)
    # The receiver: a milled block in three lengths, a cover on it with a latch, the feed from the inside.
    for x0, x1, w, z0, z1, tone in ((-.40, .02, .068, -.100, .092, "Slate"), (.02, .44, .074, -.120, .110, "Ash"), (.44, .72, .066, -.092, .080, "Slate")):
        k.prism(skin, a+X*(x0+x1)/2., Y, Z, k.rect(-w, w, z0, z1, .026), x1-x0-.006, tone, .009)
    top = k.plane(a+Z*.110, X, Y)
    k.relief(top, skin, k.rect(.06, .40, -.050, .050, .015), k.low(.018, -.01, .005), "Graphite")
    k.latch(top, skin, (.31, 0.), .018)
    k.hinge(top, skin, (.075, 0.), .08, .010, math.pi/2.)
    rear = a-X*.40
    k.lathe(skin, rear, -X, [(.055, 0.), (.055, .018), (.040, .024), (.018, .024), (.016, .016, "Seal"), (0., .016, "Seal")], "Gun", 24, .5, .3)


def guns():
    skin = k.Plating(5)
    for s in (-1., 1.):
        gun(skin, s)
        # The feed: links from the drum in the middle, under a guard.
        for i in range(7):
            t = i/6.
            p = np.array((-.10+.02*math.sin(t*math.pi), s*(.120+.070*t), .115+.050*math.sin(t*math.pi)))
            k.block(k.plane(p, X, Y), skin, (0., 0.), (.110, .0105), "Straw" if i % 2 else "Gun", foot=-.012, top=.012, bevel=.002)
        k.lathe(skin, (0., s*.330, 0.), Y*s, [(.060, 0.), (.060, .010), (.048, .010), (.048, .018), (0., .018)], "Steel", 28, .5, .2)
    # Between the guns the body with the drum and, ahead of it, the eye.
    body = [(-.38, -.12), (-.26, -.17), (.30, -.17), (.46, -.09), (.46, .06), (.34, .135), (-.10, .165), (-.30, .135), (-.38, .06)]
    k.prism(skin, (0., 0., 0.), X, Z, body, .30, "Graphite", .016)
    k.prism(skin, (.02, 0., .018), X, Z, [(-.24, .10), (.29, .075), (.40, .02), (.44, .02), (.44, .075), (.35, .140), (-.08, .178), (-.24, .160)], .235, "Ash", .012)
    # The eye: a hooded window, a rangefinder beside it.
    eye = np.array((.46, -.045, -.015))
    k.lathe(skin, eye, X, [(.066, -.02), (.066, .050), (.060, .060), (.050, .060), (.046, .042, "Seal"), (0., .046, "Optic")], "Gun", 36, .6, .2)
    k.lathe(skin, (.46, .078, -.030), X, [(.032, -.02), (.032, .040), (.028, .046), (.022, .046), (.020, .036, "Seal"), (0., .038, "Optic")], "Slate", 24, .6, .2)
    k.block(k.plane((.47, -.045, .058), X, Y), skin, (.030, 0.), (.12, .150), "Graphite", foot=0., top=.012, cut=.020, bevel=.004)
    k.ribbed(k.plane((.05, 0., -.170), X, -Y), skin, -.20, .20, -.09, .09, "Gun", pitch=.050, high=.018, foot=-.01)
    # Cross beam in front that keeps the barrels parallel.
    k.prism(skin, (.665, 0., 0.), Y, Z, k.rect(-.335, .335, -.052, .052, .026), .070, "Slate", .010)
    k.bolts(k.plane((.700, 0., 0.), Y, Z), skin, [(y, 0.) for y in (-.12, -.06, .06, .12)], 0., .0095)
    # Lines from the body to the guns.
    for s in (-1., 1.):
        k.hose(skin, [(-.20, s*.14, .06), (-.24, s*.17, .13), (-.30, s*.22, .15), (-.30, s*.24, .09)], .010, "Seal")
        k.hose(skin, [(.36, s*.14, -.10), (.42, s*.17, -.15), (.54, s*.24, -.14), (.58, s*.26, -.085)], .009, "Seal")
    return skin
