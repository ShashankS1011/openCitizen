"""Access panels, ports and small signs of the Wyvern: what a hull carries where other ships carry lettering.

Everything is placed by a centre on the surface and the directions right and up as seen by somebody facing it,
like the markings of build_wyvern_refit.py. Lengths are in the unit of the mesh.
"""
from __future__ import annotations

import math

import numpy as np

if __package__:
    from .wyvern_refit_mesh import disc, norm, ring
else:
    from wyvern_refit_mesh import disc, norm, ring


def frame(right, up):
    right, up = np.asarray(right, float), np.asarray(up, float)
    return right, up, np.cross(right, up)


def hatch(m, c, right, up, width, height, paint="Slate", *, cut=None, gap=.010, lift=.009, screw=.011, pitch=.24, latches=0,
          fixing="Steel"):
    """Flush access panel: a dark parting line, a skin with a soft edge, captive screws at an even pitch, turn latches below."""
    right, up, n = frame(right, up)
    c = np.asarray(c, float)
    cut = min(width, height)*.13 if cut is None else cut
    axes = np.array([right, up, n])
    m.box(c-n*.012, (width+2.*gap, height+2.*gap, .030), "Seal", cut+gap*.6, 0., axes)
    m.box(c+n*(lift-.012), (width, height, .024), paint, cut, min(.005, lift*.6), axes)
    inset = max(screw*2.6, .16*cut)
    a, b = width*.5-inset, height*.5-inset
    corner = max(0., cut-inset*.4)
    if screw > 0.:
        across = np.linspace(-(a-corner), a-corner, max(2, int(round(2.*(a-corner)/pitch))+1))
        along = np.linspace(-(b-corner), b-corner, max(2, int(round(2.*(b-corner)/pitch))+1))
        seats = [(u, s*b) for u in across for s in (-1., 1.) if not (latches and s < 0.)]
        seats += [(s*a, v) for v in along for s in (-1., 1.)] if height > .30*width else []
        for u, v in seats:
            screwhead(m, c+right*u+up*v+n*lift, n, screw, fixing)
    for i in range(latches):
        u = (i-(latches-1)*.5)*width/latches
        latch(m, c+right*u-up*(height*.5-max(.050, .16*height))+n*lift, right, up, min(.16, .5*width/latches))


def screwhead(m, c, n, radius, paint="Steel"):
    """Countersunk screw, level with the skin: a dark rim, the head and its hexagon."""
    for h, r, finish, count in ((.0006, 1.22, "Seal", 8), (.0014, .92, paint, 8), (.0021, .46, "Seal", 6)):
        m.face(disc(c+n*h*max(1., radius/.011), n, radius*r, count), finish, n)


def latch(m, c, right, up, width, paint="Steel"):
    """Flat turn latch in a shallow dish: a finger slot and a pivot at one end."""
    right, up, n = frame(right, up)
    axes = np.array([right, up, n])
    h = width*.42
    m.box(c-n*.003, (width, h, .009), "Seal", h*.32, .001, axes)
    m.box(c+n*.002, (width*.86, h*.70, .009), paint, h*.24, .002, axes)
    m.box(c+right*width*.20+n*.0032, (width*.34, h*.30, .008), "Seal", h*.13, .0008, axes)
    m.keeper(np.asarray(c)-right*width*.27+n*.006, n, width*.075, "Bronze", 10)


def port(m, c, right, up, radius, paint="Keel", cap="Steel"):
    """Round capped fitting: dished flange with bolts, a cap and the slot for its key."""
    right, up, n = frame(right, up)
    c = np.asarray(c, float)
    r = radius
    m.lathe(c, n, [(0., r*1.42), (.05*r, r*1.42), (.10*r, r*1.36), (.10*r, r*1.06), (.02*r, r*1.02), (.02*r, 0.)], paint, 22)
    m.lathe(c, n, [(.02*r, r*.96), (.13*r, r*.96), (.19*r, r*.89), (.17*r, r*.60), (.13*r, r*.55), (.13*r, 0.)], cap, 20)
    m.box(c+n*(.15*r), (r*.92, r*.20, .10*r), "Seal", r*.09, 0., np.array([norm(right+up*.36), norm(up-right*.36), n]))
    for i in range(6):
        t = math.tau*(i+.5)/6.
        screwhead(m, c+(right*math.cos(t)+up*math.sin(t))*r*1.21+n*r*.10, n, r*.075)


def slats(m, c, right, up, width, height, count, paint="Slate", *, lean=.0, recess="Keel"):
    """Cooling louvres in one framed opening. Every blade carries a lip that catches light from above."""
    right, up, n = frame(right, up)
    c = np.asarray(c, float)
    axes = np.array([right, up, n])
    cut = min(width, height)*.12
    m.box(c-n*.011, (width, height, .030), recess, cut, .003, axes)
    m.box(c-n*.0055, (width*.94, height*.86, .021), "Seal", cut*.8, 0., axes)
    step = width*.88/count
    for i in range(count):
        a = c+right*((i-(count-1)*.5)*step)
        tip = right*lean*height*.5+up*height*.37
        blade = norm(tip)
        side = norm(np.cross(blade, n))
        m.beam(a-tip+n*.006, a+tip+n*.006, step*.56, .010, paint, n, step*.12)
        m.beam(a-tip*.96+n*.012-side*step*.17, a+tip*.96+n*.012-side*step*.17, step*.15, .007, "Steel", n, step*.03)


def ticks(m, c, right, up, count, size, paint):
    """Counts instead of a number: short upright bars, five to a group."""
    right, up, n = frame(right, up)
    gap = size*.42
    at = [i*gap+(i//5)*gap*.8 for i in range(count)]
    for x in at:
        m.face(ring(np.asarray(c)+right*(x-at[-1]*.5), right, up, size*.17, size, size*.05), paint, n)


def _line(m, place, points, wide, paint, n, close=False):
    """Mitred stroke through the points, in the plane of the sign."""
    p = [np.asarray(q, float) for q in points]
    count = len(p)
    sides = []
    for i, q in enumerate(p):
        before = p[i-1] if i or close else None
        after = p[(i+1) % count] if i < count-1 or close else None
        d0 = norm(q-before) if before is not None else norm(after-q)
        d1 = norm(after-q) if after is not None else d0
        way = norm(d0+d1)
        sides.append(np.array([-way[1], way[0]])*wide*.5/max(.45, float(way@d1)))
    for i in range(count if close else count-1):
        j = (i+1) % count
        m.face([place(*(p[i]+sides[i])), place(*(p[j]+sides[j])), place(*(p[j]-sides[j])), place(*(p[i]-sides[i]))], paint, n)


def _arc(x, y, r, a, b, steps=14):
    return [(x+r*math.cos(math.radians(t)), y+r*math.sin(math.radians(t))) for t in np.linspace(a, b, steps)]


# Line drawings on a square of side 1 around the middle: open strokes, closed strokes, filled dots (x, y, radius).
SIGNS = {
    "crate": ([[(-.40, .10), (.40, .10)], [(-.12, .10), (-.12, -.12), (.12, -.12), (.12, .10)]],
              [[(-.40, -.34), (.40, -.34), (.40, .34), (-.40, .34)]], []),
    "ramp": ([[(-.44, -.34), (.44, -.34)], [(-.44, -.16), (.30, .24)], [(.06, .30), (.32, .25), (.22, .01)]], [], []),
    "compass": ([], [_arc(0., 0., .42, 0., 345., 24), [(-.10, -.20), (.10, -.06), (.10, .20), (-.10, .06)]], [(0., .0, .045)]),
    "turbine": ([[(.13*math.cos(t), .13*math.sin(t)), (.27*math.cos(t+.35), .27*math.sin(t+.35)), (.35*math.cos(t+.85), .35*math.sin(t+.85))]
                 for t in np.arange(5)*math.tau/5.], [_arc(0., 0., .43, 0., 345., 24)], [(0., 0., .095)]),
    "power": ([[(.09, .44), (-.20, .02), (.16, .02), (-.09, -.44)]], [], []),
    "shield": ([], [[(0., .43), (.34, .30), (.34, -.04), (.20, -.28), (0., -.44), (-.20, -.28), (-.34, -.04), (-.34, .30)]], [(0., .02, .07)]),
    "cooling": ([[(math.cos(t)*.43, math.sin(t)*.43), (-math.cos(t)*.43, -math.sin(t)*.43)] for t in (math.pi/2., math.pi/6., -math.pi/6.)],
                [], [(math.cos(t)*.34, math.sin(t)*.34, .06) for t in np.arange(6)*math.tau/6.+math.pi/6.]),
    "avionics": ([[(x, s*.28), (x, s*.44)] for x in (-.15, 0., .15) for s in (-1., 1.)]+[[(s*.28, x), (s*.44, x)] for x in (-.15, 0., .15) for s in (-1., 1.)],
                 [[(-.27, -.27), (.27, -.27), (.27, .27), (-.27, .27)]], [(-.13, .13, .045)]),
    "air": ([[(-.42, y), (-.24, y+.09), (-.05, y), (.14, y-.09), (.33, y), (.42, y+.05)] for y in (-.24, 0., .24)], [], []),
    "heat": ([[(x-.03, -.40), (x+.07, -.22), (x-.05, 0.), (x+.07, .22), (x-.03, .40)] for x in (-.26, 0., .26)], [], []),
    "charge": ([[(.36, .10), (.43, .10), (.43, -.10), (.36, -.10)], [(-.24, -.10), (-.24, .10)], [(-.07, -.10), (-.07, .10)], [(.10, -.10), (.10, .10)]],
               [[(-.42, -.23), (.34, -.23), (.34, .23), (-.42, .23)]], []),
    "jump": ([_arc(0., 0., .42, 25., 155.), _arc(0., 0., .42, 205., 335.)], [_arc(0., 0., .23, 0., 337., 16)], [(0., 0., .06)]),
    "bed": ([[(-.44, .26), (-.44, -.28)], [(-.44, -.10), (.44, -.10), (.44, -.28)], [(-.17, .06), (.30, .06), (.42, -.02)]], [], [(-.29, .07, .075)]),
    "drop": ([], [[(0., .44), (.19, .10), (.27, -.10), (.21, -.30), (0., -.41), (-.21, -.30), (-.27, -.10), (-.19, .10)]], []),
    "wrench": ([[(-.36, -.36), (.12, .12)], _arc(.24, .24, .19, 85., 365., 12)], [], []),
    "lock": ([_arc(0., .07, .19, 0., 180.)], [[(-.29, -.38), (.29, -.38), (.29, .07), (-.29, .07)]], [(0., -.15, .055)]),
    "lamp": ([[(-.10, -.40), (.10, -.40)], [(-.12, -.27), (.12, -.27)], [(-.11, -.16), (-.25, .06)], [(.11, -.16), (.25, .06)], _arc(0., .16, .27, -22., 202.)], [], []),
    "voice": ([_arc(-.16, 0., .32, -48., 48.), _arc(-.16, 0., .52, -48., 48.)], [[(-.42, -.12), (-.27, -.12), (-.10, -.28), (-.10, .28), (-.27, .12), (-.42, .12)]], []),
    "lift": ([[(-.36, -.38), (.36, -.38)], [(0., -.24), (0., .38)], [(-.22, .16), (0., .40), (.22, .16)]], [], []),
    "weight": ([_arc(0., .25, .12, -60., 240.)], [[(-.38, -.36), (.38, -.36), (.25, .12), (-.25, .12)]], []),
    "bottle": ([[(-.10, .40), (.10, .40)], [(0., .40), (0., .29)]], [[(-.17, -.42), (.17, -.42), (.17, .16), (.08, .28), (-.08, .28), (-.17, .16)]], []),
    "jar": ([[(-.26, .36), (.26, .36)], [(-.21, .06), (.21, .06)]], [[(-.21, -.40), (.21, -.40), (.21, .25), (-.21, .25)]], []),
    "case": ([[(-.13, .23), (-.13, .38), (.13, .38), (.13, .23)], [(-.42, -.02), (.42, -.02)]], [[(-.42, -.34), (.42, -.34), (.42, .23), (-.42, .23)]], []),
    "turn": ([_arc(0., 0., .34, -60., 200., 18), [(-.44, .08), (-.32, -.12), (-.14, .02)]], [], []),
}


def sign(m, what, c, right, up, size, paint, wide=.062):
    """Small enamelled line drawing."""
    right, up, n = frame(right, up)
    c = np.asarray(c, float)

    def place(x, y):
        return c+(right*x+up*y)*size
    strokes, loops, dots = SIGNS[what]
    for points in strokes:
        _line(m, place, points, wide, paint, n)
    for points in loops:
        _line(m, place, points, wide, paint, n, True)
    for x, y, r in dots:
        m.face(disc(place(x, y), n, r*size, 14), paint, n)


def signs(m, what, c, right, up, size, paint, pitch=1.75):
    """Several signs in a row, with thin rules beside a single one."""
    right = np.asarray(right, float)
    for i, name in enumerate(what):
        sign(m, name, np.asarray(c, float)+right*((i-(len(what)-1)*.5)*size*pitch), right, up, size, paint)


def arrows(m, c, right, up, size, count, paint, pitch=.62):
    """Thin chevrons pointing along right: this way to the handle."""
    right, up, n = frame(right, up)
    for i in range(count):
        a = np.asarray(c, float)+right*((i-(count-1)*.5)*size*pitch)

        def place(x, y):
            return a+(right*x+up*y)*size
        _line(m, place, [(-.20, .5), (.20, 0.), (-.20, -.5)], .15, paint, n)


def hazard(m, c, right, up, width, height, paint, lean=.8):
    """Narrow band of slanted bars at an edge that moves or gets hot."""
    right, up, n = frame(right, up)
    step = height*1.45
    count = max(2, int(width/step))
    for i in range(count):
        a = np.asarray(c, float)+right*((i-(count-1)*.5)*step)
        k = lean*height*.5
        m.face([a+right*(x*height*.5+y*k)+up*y*height*.5 for x, y in ((-.62, -1.), (.62, -1.), (.62, 1.), (-.62, 1.))], paint, n)
