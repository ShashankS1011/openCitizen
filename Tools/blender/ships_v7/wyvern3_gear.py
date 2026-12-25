"""The Wyvern's landing gear made anew: six pieces that fit the nose and both main wells. NumPy only, metres.

The game folds, springs and tilts them (SpaceLandingLeg.h), so every pin lies where build_wyvern_landing.py has it, and each
piece keeps within the old one's box. The origin is the ground under the uncompressed foot. Slots the game switches: "Lock"
on the shoe (weight on the foot) and "Lamp" on the yoke.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k
    from .build_wyvern_landing import ANKLE_Z, BASE_PIN_Z, LINK, LOWER_SEAL, PIN_X, TOP_PIN_Z, UPPER_SEAL
except ImportError:
    import armour_kit as k
    from build_wyvern_landing import ANKLE_Z, BASE_PIN_Z, LINK, LOWER_SEAL, PIN_X, TOP_PIN_Z, UPPER_SEAL

X, Y, Z = np.eye(3)
FLAT, DOWN = k.plane((0., 0., 0.), X, Y), k.plane((0., 0., 0.), X, -Y)


def pin(skin, p, wide, r, paint="Steel", head=True):
    """A pin along Y through p, with a cap and a cotter at either end."""
    p = np.asarray(p, float)
    for s in (-1., 1.):
        k.lathe(skin, p, Y*s, [(r, 0.), (r, wide/2.-.004), (r*.88, wide/2.), (r*.45, wide/2.), (r*.40, wide/2.-.004, "Seal"), (0., wide/2.-.004, "Seal")], paint, 24, .6, .2)
        if head:
            k.lathe(skin, p+Y*s*(wide/2.-.012), Y*s, [(r, 0.), (1.45*r, .001), (1.45*r, .008), (1.25*r, .010), (r, .010)], "Gun", 6, .6, .2)


def shoe(g=1.):
    """The foot: four treads, a pressed pan with ribs, a trunnion on which it rocks. g: how much broader its pan is (the main legs carry most
    and have a wide well; the nose leg folds in sideways and has not a centimetre to spare)."""
    skin = k.Plating(21)
    # Treads, each held by four screws from above; bars across so that they grip.
    for sx in (-1., 1.):
        for sy in (-1., 1.):
            c = k.plane((sx*.226*g, sy*.184*g, .040), X, -Y)
            k.relief(c, skin, k.rect(-.205*g, .205*g, -.165*g, .165*g, .05), k.low(.018, -.01, .006), "Seal")
            for j in range(m := round(7*g)):
                k.relief(c, skin, k.rect((j-(m-1)/2)*.052-.018, (j-(m-1)/2)*.052+.018, -.165*g+.025, .165*g-.025, .008), k.low(.040, .01, .005), "Seal", shade=False)
    out = [(-.462, -.27), (-.36, -.372), (.36, -.372), (.462, -.27), (.462, .27), (.36, .372), (-.36, .372), (-.462, .27)]
    out = [(x*g, y*g) for x, y in out]
    k.relief(DOWN, skin, np.asarray(out)*.97, [k.Ring(0., -.05), k.Ring(0., -.036, dirt=.8), k.Ring(.02, -.034, dirt=.9)], "Graphite")
    k.relief(FLAT, skin, out, [k.Ring(0., .040, dirt=.6), k.Ring(0., .098, rub=.8), k.Ring(.016, .114, rub=1.), k.Ring(.050, .114, dirt=.4), k.Ring(.058, .106, dirt=.8)], "Slate")
    # On the pan a cross of ribs that carries the trunnion, plates with grip between them.
    for s in (-1., 1.):
        k.prism(skin, (0., s*.118, ANKLE_Z), X, Z, [(-.395*g, -.120), (.395*g, -.120), (.395*g, -.092), (.200, -.066), (.082, .040), (.048, .062), (-.048, .062), (-.082, .040), (-.200, -.066), (-.395*g, -.092)], .034, "Ash", .007,
                holes=[(k.soft([(x*.10-.040, -.095), (x*.10+.040, -.095), (x*.085+.022, -.045), (x*.085-.022, -.045)], .008, 3), "Slate") for x in (-1., 1.)])
        k.lathe(skin, (0., s*.134, ANKLE_Z), Y*s, [(.056, 0.), (.056, .010), (.047, .018), (.034, .018), (.030, .010, "Seal"), (.016, .010, "Seal"), (.016, .022), (0., .022)], "Gun", 32, .7, .3)
        for x in (-.30*g, 0., .30*g):
            k.prism(skin, (x, s*.235, .128), Y*s, Z, [(-.10, -.022), (.115+.372*(g-1.), -.022), (.115+.372*(g-1.), -.012), (-.02, .030), (-.10, .030)], .018, "Slate", .004)
        for x in (-.20*g, .20*g):
            k.relief(FLAT, skin, k.rect(x-.075*g, x+.075*g, *sorted((s*.165, s*.325*g)), .02), k.low(.118, .10, .004), "Graphite", shade=False)
            for j in range(m := round(5*g)):
                k.block(FLAT, skin, (x+.026*(j-(m-1)/2), s*(.165+.325*g)/2.), (.010, .325*g-.195), "Gun", foot=.115, top=.123, bevel=.002)
        k.bolts(FLAT, skin, [(x*g, s*.345*g) for x in (-.33, -.11, .11, .33)], .114, .010)
        # A tow eye fore and aft, and the light that shows weight on this foot.
        c = k.plane((s*.462*g, 0., .069), Y*s, Z)
        k.relief(c, skin, k.rect(-.150, .150, -.024, .024, .008), k.low(.006, -.02, .003), "Graphite", [(k.rect(-.090, .090, -.010, .010, .004), k.sunk(.006, .001, .002), "Lock")])
        k.bolts(c, skin, [(-.125, 0.), (.125, 0.)], .006, .007)
        # Dampers from the cross to the rim: the foot levels itself in the air.
        for y in (-1., 1.):
            k.piston(skin, (s*.105, y*.085, .205), (s*.345*g, y*.085, .138), .015, share=.55)
    for s in (-1., 1.):
        side = k.plane((0., s*.372*g, .072), -X*s, Z)
        k.relief(side, skin, k.rect(-.30, .30, -.018, .018, .006), k.low(.004, -.02, .002), "Ember")
    pin(skin, (0., 0., ANKLE_Z), .232, .031, head=False)
    return skin


def piston():
    """The sliding leg: a fork at the ankle, the bright rod, a collar that keeps the dirt out."""
    skin = k.Plating(22)
    k.lathe(skin, (0., -.071, ANKLE_Z), Y, [(.030, 0.), (.064, 0.), (.069, .005), (.069, .137), (.064, .142), (.030, .142)], "Slate", 32, .6, .3)
    k.prism(skin, (0., 0., ANKLE_Z), X, Z, [(-.066, .02), (.066, .02), (.082, .085), (.082, .110), (-.082, .110), (-.082, .085)], .126, "Slate", .010)
    k.lathe(skin, (0., 0., 0.), Z, [(.070, .325), (.098, .328), (.100, .332), (.100, .352), (.094, .358), (.112, .360), (.114, .364), (.114, .376), (.104, .382), (.064, .382)], "Gun", 36, .6, .3)
    k.lathe(skin, (0., 0., 0.), Z, [(.063, .34), (.063, .978), (.058, .980), (0., .980)], "Steel", 40, .05, .0)
    k.lathe(skin, (0., 0., 0.), Z, [(.063, .386), (.0665, .387), (.0665, .398), (.063, .399)], "Straw", 36, .4)
    for s in (-1., 1.):
        c = k.plane((0., s*.063, .270), -X*s, Z)
        k.relief(c, skin, k.rect(-.048, .048, -.022, .040, .010), k.low(.012, -.01, .004), "Ash")
        k.bolts(c, skin, [(-.032, .020), (.032, .020)], .012, .006)
    # The ears for the lower link.
    a = np.array((PIN_X, 0., BASE_PIN_Z))
    k.prism(skin, a, X, Z, [(-.095, -.036), (.012, -.036), (.034, -.018), (.034, .018), (.012, .036), (-.095, .036)], .056, "Slate", .008)
    k.lathe(skin, a-Y*.031, Y, [(.018, 0.), (.036, 0.), (.039, .003), (.039, .059), (.036, .062), (.018, .062)], "Gun", 28, .7, .3)
    return skin


def seal():
    """The folded boot between the rod and its housing, with a clamp at both ends."""
    skin = k.Plating(23)
    h = UPPER_SEAL-LOWER_SEAL
    line = [(.079, .083), (.099, .084), (.099, .102)]
    n = 7
    for j in range(n):
        z, d = .106+j*(h-.112)/n, (h-.112)/n
        line += [(.090, z), (.093, z+.10*d), (.109, z+.42*d), (.111, z+.50*d), (.109, z+.58*d), (.093, z+.90*d)]
    k.lathe(skin, (0., 0., 0.), Z, line+[(.100, h-.004), (.100, h+.007), (.080, h+.008)], "Seal", 36, .15, .5)
    for z in (.087, h-.010):
        k.lathe(skin, (0., 0., z), Z, [(.098, 0.), (.1035, .001), (.1035, .011), (.098, .012)], "Steel", 36, .6, .3)
        k.block(k.plane((0., .1035, z+.006), -X, Z), skin, (0., 0.), (.030, .014), "Gun", foot=-.006, top=.010, bevel=.002)
    return skin


def link():
    """Half of the scissors that keep the foot from turning: one eye at its root, a fork at its end."""
    skin = k.Plating(24)
    k.lathe(skin, (0., -.031, 0.), Y, [(.018, 0.), (.038, 0.), (.042, .004), (.042, .058), (.038, .062), (.018, .062)], "Slate", 28, .7, .3)
    k.prism(skin, (0., 0., 0.), X, Z, [(.028, -.030), (.120, -.026), (.120, .026), (.028, .030)], .054, "Slate", .007)
    for s in (-1., 1.):
        k.prism(skin, (.128, s*.040, 0.), X, k.unit((0., 0., 1.)), [(-.034, -.026), (.040, -.030), (.040, .030), (-.034, .026)], .060, "Slate", .006)
        k.prism(skin, (0., s*.064, 0.), X, Z, [(.120, -.036), (.340, -.036), (.372, -.034), (.394, -.014), (.394, .014), (.372, .034), (.340, .036), (.120, .036)], .024, "Ash", .006,
                holes=[(k.soft(k.rect(.165, .235, -.020, .020, .010), .006, 3), "Slate"), (k.soft(k.rect(.255, .310, -.020, .020, .010), .006, 3), "Slate")])
        k.lathe(skin, (LINK, s*.074, 0.), Y*s, [(.034, 0.), (.034, .004), (.022, .004), (.020, .000, "Seal"), (0., .000, "Seal")], "Gun", 24, .6)
    k.lathe(skin, (LINK, -.070, 0.), Y, [(.021, 0.), (.021, .140)], "Steel", 24, .5)
    pin(skin, (0., 0., 0.), .062, .017, head=False)
    return skin


def yoke():
    """The housing: the cylinder in a milled casting, its spindle, the ears of the scissors, lines behind, the lamps in front."""
    skin = k.Plating(25)
    k.lathe(skin, (0., 0., 0.), Z, [(.080, .664), (.140, .664), (.148, .672), (.148, .700), (.136, .706), (.136, .735), (.146, .741), (.146, .770), (.134, .776), (.134, 1.10), (.150, 1.115), (.150, 1.300), (.120, 1.320), (0., 1.320)], "Slate", 40, .5, .3)
    k.lathe(skin, (0., 0., 0.), Z, [(.136, .708), (.139, .709), (.139, .732), (.136, .733)], "Straw", 40, .5)
    k.bolts(k.plane((0., 0., .664), X, -Y), skin, k.round_hole((0., 0.), .118, 10), 0., .008)
    for s in (-1., 1.):
        # A cheek with weight taken out of it runs from the ears up to the spindle.
        k.prism(skin, (0., s*.172, 0.), X, Z, [(-.105, .800), (-.030, .745), (.120, .745), (.185, .800), (.165, .880), (.125, 1.060), (.150, 1.170), (.130, 1.330), (.080, 1.370), (-.110, 1.370), (-.165, 1.320), (-.165, 1.160), (-.120, 1.020)], .040, "Ash", .009,
                holes=[(k.soft([(-.060, .830), (.080, .830), (.055, .960), (-.075, .960)], .015, 3), "Slate")])
        k.prism(skin, (0., s*.146, 0.), X, Z, [(-.10, .79), (.10, .79), (.08, 1.33), (-.12, 1.33)], .020, "Slate", .004)
        # The spindle with its cap, bolted all round.
        a = np.array((0., s*.190, 1.226))
        k.lathe(skin, a, Y*s, [(.118, 0.), (.118, .024), (.106, .036), (.080, .036), (.076, .026), (.052, .026), (.048, .052), (.030, .052), (.026, .040, "Seal"), (0., .040, "Seal")], "Gun", 40, .7, .3)
        k.bolts(k.plane(a, -X*s, Z), skin, k.round_hole((0., 0.), .093, 8), .036, .008)
        k.flush(k.plane((0., s*.192, 0.), -X*s, Z), skin, [(-s*x, z) for x, z in ((-.075, 1.04), (.085, 1.04), (.120, .795), (-.045, .795))], 0., .009)
        # The ears that hold the upper link.
        n = np.array((PIN_X, s*.058, TOP_PIN_Z))
        k.prism(skin, n, X, Z, [(-.085, -.040), (.010, -.040), (.036, -.016), (.036, .016), (.010, .040), (-.085, .052)], .030, "Slate", .006)
        k.lathe(skin, n+Y*s*.015, Y*s, [(.030, 0.), (.030, .010), (.026, .013), (.014, .013), (.012, .008, "Seal"), (0., .008, "Seal")], "Gun", 6, .6)
        # Pressure, return and the wire of the switch, down behind the cylinder.
        for i, r in enumerate((.016, .012)):
            y = s*(.045+.050*i)
            k.hose(skin, [(-.115, y, 1.190), (-.200, y, 1.170), (-.262-.026*i, y, 1.060), (-.262-.026*i, y, .860), (-.205, y*.9, .775), (-.118, y*.8, .752)], r, "Seal", .06, "Steel")
        k.clip(k.plane((-.262, 0., 0.), Z, Y), skin, (.955, s*.070, -.02), .110, -.018)
    k.lathe(skin, (0., -.200, 1.226), Y, [(.085, 0.), (.085, .400)], "Steel", 32, .4)
    # The block with the valves behind, where all lines end.
    c = k.plane((-.130, 0., .985), Z, Y)
    k.relief(c, skin, k.rect(-.075, .075, -.110, .110, .02), k.low(.050, -.05, .007), "Graphite")
    k.bolts(c, skin, [(u, v) for u in (-.055, .055) for v in (-.090, .090)], .050, .008)
    for v in (-.045, .045):
        o, n, _, _ = c.frame([(0., v)])
        k.lathe(skin, o[0]+n[0]*.05, n[0], [(.028, 0.), (.028, .020), (.022, .026), (.010, .026), (.010, .034), (0., .034)], "Ember" if v > 0. else "Steel", 8, .6)
    # The work lamps look along the way of flight, behind a guard.
    c = k.plane((.150, 0., 1.069), Y, Z)
    k.relief(c, skin, k.rect(-.135, .135, -.068, .068, .025), k.low(.078, -.03, .010), "Graphite", [(k.round_hole((y, 0.), .046, 28), k.sunk(.078, .058, .005, .006, "Steel"), "Lamp") for y in (-.062, .062)])
    for y in (-.062, .062):
        k.bar(c, skin, [(y, -.062), (y, .062)], k.shaped(.008, .070, .092, .002), "Gun", rub=.7)
    k.bolts(c, skin, [(y, z) for y in (-.118, 0., .118) for z in (-.048, .048)], .078, .006)
    return skin


def door():
    """The port leaf, shut; its twin turns round its own upright. Outside it is belly armour, inside ribs, the hinge at y = 0."""
    skin = k.Plating(26)
    y0, y1, x1 = -.539, -.012, .592
    under = k.plane((0., 0., -.070), X, -Y)
    out = np.array([(-x1, .012), (x1, .012), (x1, .47), (x1-.07, .539), (-x1+.07, .539), (-x1, .47)])
    k.relief(under, skin, out, [k.Ring(.004, -.050, dirt=.8), k.Ring(.004, -.002, rub=.4), k.Ring(.012, .006, rub=.8), k.Ring(.05, .006)], "Slate")
    k.relief(under, skin, [(-.50, .07), (.50, .07), (.50, .43), (.45, .48), (-.45, .48), (-.50, .43)], k.terrace(.034, foot=0., step=.018, ledge=.030, bevel=.008), "Graphite")
    k.field(under, skin, [(-.50, .07), (.50, .07), (.50, .43), (.45, .48), (-.45, .48), (-.50, .43)], [((-.12, 0.), (0., 1.))], "Graphite", high=.034, up=.005, margin=.055)
    top = k.plane((0., 0., -.024), X, Y)
    k.relief(top, skin, out*(1., -1.), [k.Ring(.004, -.02), k.Ring(.004, 0., rub=.7), k.Ring(.026, 0.), k.Ring(.030, -.012, dirt=.7)], "Graphite")
    # The inside: two long frames, ribs, lightening holes, the seal round the rim.
    for y in (-.13, -.42):
        k.bar(top, skin, [(-.55, y), (.55, y)], k.rail(.040, .040, -.014, .008, .012, .006), "Slate", rub=.5)
    for x in (-.42, -.14, .14, .42):
        k.bar(top, skin, [(x, -.50), (x, -.05)], k.rail(.036, .034, -.014, .007, .010, .004), "Slate", rub=.5)
        k.bolts(top, skin, [(x+a, y) for a in (-.026, .026) for y in (-.20, -.35)], -.006, .006)
    k.bar(top, skin, [(-.565, -.03), (-.565, -.455), (-.505, -.515), (.505, -.515), (.565, -.455), (.565, -.03)], k.shaped(.016, -.01, .012, .004), "Seal")
    # The hinge: a rod, three knuckles, the arm for the jack.
    a = np.array((0., -.030, -.021))
    k.tube(skin, [a-X*.575, a+X*.575], .020, "Steel", 16, .4)
    for x in (-.42, 0., .42):
        k.lathe(skin, a+X*(x-.075), X, [(.020, 0.), (.032, 0.), (.034, .003), (.034, .147), (.032, .150), (.020, .150)], "Gun", 24, .6, .3)
        k.block(top, skin, (x, -.085), (.110, .080), "Slate", foot=-.01, top=.026, cut=.015, bevel=.004)
        k.bolts(top, skin, [(x+u, -.095) for u in (-.035, .035)], .026, .007)
    return skin


PARTS = {"landing_yoke": yoke, "landing_piston": piston, "landing_shoe": shoe, "landing_shoe_main": lambda: shoe(1.33), "landing_seal": seal, "landing_link": link, "landing_door": door}
