"""The Wyvern's ramp made anew, let down, in the ship's own space. NumPy only, metres.

Two box beams, nine treads between them, a toe on a hinge, the eyes for the struts; its underside is the rear door when it is
shut. What people walk on is still the old plain leaf (wyvern_v7_ramp_main_c): the treads lie level with it.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k
except ImportError:
    import armour_kit as k

X, Y, Z = np.eye(3)
HINGE = np.array((-6.78, 0., 0.))
DOWN = k.unit(np.array((-4.34, 0., -1.45)))
UP = np.cross(DOWN, -Y)
TOP, UNDER = k.plane(HINGE, DOWN, -Y), k.plane(HINGE, DOWN, Y)
LONG, HALF = 4.44, 1.045                     # length of the beams, half the width between them
EYE = 1.94                                   # where along the ramp the struts take hold


def at(run, y, z):
    return HINGE+DOWN*run+Y*y+UP*z


def beams(skin):
    for s in (-1., 1.):
        o = at(0., s*(HALF+.068), 0.)
        side = [(.02, -.165), (3.90, -.165), (LONG, -.060), (LONG, .012), (4.24, .070), (.10, .070), (.02, .010)]
        k.prism(skin, o, DOWN, UP, side, .118, "Slate", .012)
        face = k.plane(o+Y*s*.059, DOWN*s, UP)
        run = lambda a, b: sorted((s*a, s*b))
        for a, b in ((.22, 1.02), (1.14, 1.70), (2.18, 2.98), (3.10, 3.84)):
            k.relief(face, skin, k.rect(*run(a, b), -.120, .030, .035), k.low(.007, -.01, .004), "Graphite", [(k.rect(*run(a+.035, b-.035), -.092, .004, .025), k.sunk(.007, -.012, .004), "Slate")])
        k.bolts(face, skin, [(s*x, z) for x in (.12, 1.08, 1.76, 2.12, 3.04, 3.90) for z in (-.110, .030)], 0., .010)
        # Along its top a wearing strip that boots and crates have polished.
        k.bar(k.plane(o+UP*.070, DOWN, -Y), skin, [(.14, 0.), (4.20, 0.)], k.shaped(.060, -.01, .008, .003), "Steel", rub=1.)
        # The eye of the strut: two ears and a pin on a doubler.
        k.prism(skin, at(EYE, s*(HALF+.068), .055), DOWN, UP, [(-.26, -.03), (.26, -.03), (.18, .030), (-.18, .030)], .126, "Graphite", .007)
        for e in (-.034, .034):
            k.prism(skin, at(EYE, s*(HALF+.068)+e, .100), DOWN, UP, [(-.085, -.03), (.085, -.03), (.040, .062), (.020, .078), (-.020, .078), (-.040, .062)], .018, "Slate", .004)
        k.lathe(skin, at(EYE, s*(HALF+.068)-.055, .142), Y, [(.012, 0.), (.022, .001), (.022, .109), (.012, .110)], "Steel", 18, .7)


def deck(skin):
    k.relief(TOP, skin, k.rect(.02, LONG-.02, -HALF, HALF), [k.Ring(0., -.060), k.Ring(0., -.030), k.Ring(.01, -.030, dirt=.8)], "Graphite")
    n = 9
    step = (LONG-.12)/n
    for i in range(n):
        a, b = .06+i*step, .06+(i+1)*step
        # Three plates across: plain in the middle where trolleys roll, bars for boots on either side.
        k.relief(TOP, skin, k.rect(a+.006, b-.006, -.300, .300, .012), k.slab(.0, foot=-.04, gap=0., bevel=.005, wide=.03), "Gun")
        for s in (-1., 1.):
            k.relief(TOP, skin, k.rect(a+.006, b-.006, *sorted((s*.312, s*(HALF-.075))), .012), k.slab(.0, foot=-.04, gap=0., bevel=.005, wide=.03), "Slate")
            for j in range(5):
                x = a+step*(j+.5)/5.
                k.bar(TOP, skin, [(x, s*.365), (x, s*(HALF-.125))], [(-.012, -.004), (.012, -.004), (.008, .009), (-.008, .009)], "Seal" if j % 2 else "Steel", rub=.8)
            # The kerb: every second length in the warning colour.
            k.relief(TOP, skin, k.rect(a+.004, b-.004, *sorted((s*(HALF-.066), s*(HALF-.004))), .004), k.low(.020, -.04, .005), "Ember" if i % 2 == 0 else "Graphite")
    # Rings to lash cargo to, let into the deck.
    for i in (2, 6):
        for s in (-1., 1.):
            c = (.06+(i+.5)*step, s*.20)
            k.lathe(skin, at(c[0], -c[1], .0), UP, [(.066, -.01), (.066, .004), (.060, .007), (.052, .007), (.049, -.006, "Seal"), (0., -.006, "Seal")], "Steel", 28, .8, .3)
            a = np.linspace(0., math.pi, 9)
            k.tube(skin, [at(c[0]+.036*math.cos(q), -c[1]+.036*math.sin(q)-.012, .004) for q in a], .0065, "Steel", 10, .8)


def under(skin):
    """Shut, this is what one sees from astern: armour in a frame, four latches, one line of colour."""
    k.relief(UNDER, skin, k.rect(.02, LONG-.30, -HALF, HALF, (.0, .22, .22, .0)), [k.Ring(0., .02), k.Ring(0., .158, rub=.5), k.Ring(.008, .165, rub=.8), k.Ring(.05, .165)], "Slate")
    out = [(.42, -.80), (3.30, -.80), (3.74, -.46), (3.74, .46), (3.30, .80), (.42, .80)]
    k.relief(UNDER, skin, out, k.terrace(.225, foot=.15, step=.188, ledge=.04, bevel=.012), "Ash")
    k.field(UNDER, skin, out, [((1.62, 0.), (0., 1.)), ((2.84, 0.), (0., 1.))], "Ash", high=.225, up=.006, margin=.075)
    k.bar(UNDER, skin, [(2.92, -.60), (2.92, .60)], k.shaped(.090, .22, .236, .003), "Ember", rub=.7)
    k.bar(UNDER, skin, [(.24, -.94), (3.42, -.94), (3.96, -.52), (3.96, .52), (3.42, .94), (.24, .94)], k.rail(.09, .235, .15, .018, .022, .185), "Stone", rub=.6, shade=True)
    k.ribbed(UNDER, skin, .58, 1.48, -.60, .60, "Gun", pitch=.13, high=.252, foot=.22)
    for x in (.98, 2.60):
        for s in (-1., 1.):
            k.relief(UNDER, skin, k.rect(x-.17, x+.17, *sorted((s*.84, s*1.03)), .03), k.low(.262, .15, .009), "Graphite")
            k.latch(UNDER, skin, (x, s*.935), .262)
    k.service(UNDER, skin, (2.22, -.48), (.34, .30), .231, cover="Slate")


def ends(skin):
    """The hinge at the sill and the toe that lies flat on the ground."""
    for y in (-.92, -.46, 0., .46, .92):
        k.lathe(skin, at(-.005, y-.11, -.055), Y, [(.026, 0.), (.050, 0.), (.053, .003), (.053, .217), (.050, .220), (.026, .220)], "Gun", 28, .7, .3)
    k.tube(skin, [at(-.005, -HALF, -.055), at(-.005, HALF, -.055)], .026, "Steel", 18, .4)
    o = at(LONG+.03, 0., -.030)
    k.tube(skin, [o-Y*1.02, o+Y*1.02], .020, "Steel", 16, .6)
    for y in (-.80, -.27, .27, .80):
        k.lathe(skin, o+Y*(y-.12), Y, [(.020, 0.), (.036, 0.), (.036, .240), (.020, .240)], "Gun", 20, .8, .3)
    c = k.plane(o, -X, -Y)                                     # level from here on
    k.relief(c, skin, [(.02, -.98), (.26, -.98), (.42, -.80), (.42, .80), (.26, .98), (.02, .98)], [k.Ring(0., -.040), k.Ring(0., -.004, rub=.9), k.Ring(.05, .014, "Steel", rub=1.), k.Ring(.08, .014)], "Slate")
    for x in (.12, .20, .28):
        k.bar(c, skin, [(x, -.74), (x, .74)], [(-.012, .008), (.012, .008), (.007, .022), (-.007, .022)], "Seal", rub=.8)


def ramp():
    skin = k.Plating(31)
    for part in (beams, deck, under, ends):
        part(skin)
    return skin


def strut():
    """One of the two struts beside the doorway, along +X from its eye in the ship to its eye on the ramp."""
    skin = k.Plating(32)
    o = lambda x, y=0., z=0.: np.array((x, y, z))
    k.piston(skin, o(0.), o(2.978), .062, share=.52)
    # Its line runs along the barrel in two clips, a guard over the gland.
    k.hose(skin, [o(.12, 0., .060), o(.16, 0., .098), o(1.36, 0., .098), o(1.42, 0., .068)], .012, "Seal")
    for x in (.42, .96):
        k.lathe(skin, o(x), X, [(.062, 0.), (.069, .001), (.069, .034), (.062, .035)], "Gun", 24, .5)
        k.block(k.plane(o(x+.017, 0., .066), X, Y), skin, (0., 0.), (.030, .044), "Gun", foot=-.01, top=.046, bevel=.004)
    return skin


def cover():
    """The door of the service bay in the port flank, shut. The game slides it on its two runners, so it keeps the old one's box."""
    skin = k.Plating(33)
    c = k.plane((3.25, 2.76, .15), -X, Z)
    half = lambda w, h, cut: k.rect(-w, w, -h, h, cut)
    k.relief(c, skin, half(.778, .390, .06), [k.Ring(0., .092), k.Ring(0., .108, dirt=.8), k.Ring(.02, .110, dirt=.8)], "Seal")
    for s in (-1., 1.):                                         # (the runners at either end)
        k.block(c, skin, (s*.782, .117), (.036, .552), "Steel", foot=.076, top=.139, bevel=.005)
        k.block(c, skin, (s*.780, .348), (.050, .090), "Gun", foot=.082, top=.142, bevel=.006)
    k.relief(c, skin, half(.764, .378, (.05, .05, .12, .12)), k.slab(.150, foot=.105, bevel=.012, wide=.022), "Slate")
    # Inside the frame one pale plate, a grille for the coolers behind it, the handle in its pocket.
    out = [(-.700, -.318), (.215, -.318), (.215, .318), (-.700, .318)]
    k.relief(c, skin, out, k.terrace(.176, foot=.145, step=.012, ledge=.022, bevel=.006), "Ash")
    k.field(c, skin, out, [((-.205, 0.), (0., 1.))], "Ash", high=.176, up=.004, margin=.05)
    k.ribbed(c, skin, -.160, .150, -.225, .225, "Gun", pitch=.052, high=.190, foot=.172)
    k.bar(c, skin, [(-.640, -.255), (-.265, -.255)], k.shaped(.032, .170, .1835, .002), "Ember", rub=.7)
    k.relief(c, skin, k.rect(.262, .690, -.300, .300, .05), k.low(.158, .14, .006), "Graphite", [(k.rect(.300, .652, -.200, .225, .04), k.sunk(.158, .118, .006), "Seal")])
    for y in (-.110, .135):
        k.block(c, skin, (.476, y), (.070, .055), "Gun", foot=.112, top=.176, bevel=.005)
    a, n = c.frame([(.476, -.110), (.476, .135)])[:2]
    k.tube(skin, [a[0]+n[0]*.172, a[1]+n[1]*.172], .017, "Ember", 16, .9)
    k.bolts(c, skin, [(x, y) for x in (.282, .672) for y in (-.275, .275)], .158, .008)
    k.latch(c, skin, (.476, -.256), .158)
    return skin
