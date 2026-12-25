"""What breaks the Wyvern's outline: guns with real barrels, aerials, pods at the wing tips, small surfaces. NumPy only, metres."""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k, wyvern2_hull as first, wyvern3_lines as lines
except ImportError:
    import armour_kit as k
    import wyvern2_hull as first
    import wyvern3_lines as lines

X, Y, Z = np.eye(3)


def barrel(skin, muzzle, r, free, brake=.24):
    """A gun pointing ahead: `free` metres of barrel in front of its shroud. The muzzle stays where the shots leave."""
    m = np.asarray(muzzle, float)
    turn = lambda x, prof, tone="Gun", n=24: k.lathe(skin, m+X*x, X, prof, tone, n, .5, .2, Z)
    turn(-free-.30, [(1.30*r, 0.), (1.25*r, .30+free*.45), (r, .33+free*.45), (.92*r, .30+free-brake)])
    b = brake
    turn(-b, [(.92*r, 0.), (1.5*r, .012), (1.5*r, .26*b), (1.15*r, .30*b), (1.15*r, .38*b), (1.5*r, .42*b), (1.5*r, .62*b), (1.15*r, .66*b), (1.15*r, .74*b), (1.6*r, .78*b), (1.6*r, .97*b), (1.45*r, b), (.70*r, b), (.55*r, b-.012, "Scorched"), (.52*r, b-.16, "Seal"), (0., b-.16, "Seal")])
    turn(-free*.62, [(1.1*r, 0.), (1.7*r, .004), (1.7*r, .05), (1.1*r, .055)], "Steel")
    # The rod that brings it back after a shot.
    k.piston(skin, m+X*(-free-.05)-Z*2.1*r, m+X*(-free*.55)-Z*2.1*r, .55*r, share=.5, paint="Graphite")


def guns(skin):
    """Under the chine a pair at the nose, in the wing roots a longer one; each in a faceted shroud."""
    x1, y0, z0 = first.GUNS["chin"]
    xw, yw, zw = first.GUNS["wing"]
    side = lambda a, b, c, d, low, high: [(a, -low*.3), (b, -low), (c, -low), (d, -low*.55), (d, high*.55), (c, high), (b, high), (a, high*.5)]
    k.prism(skin, (0., y0, z0-.010), X, Z, side(7.95, 8.30, 9.02, 9.20, .115, .105), .200, "Slate", .018)
    for s in (-1., 1.):
        k.prism(skin, (0., y0+s*.104, z0-.010), X, Z, side(8.34, 8.46, 8.92, 9.02, .080, .070), .016, "Graphite", .004)
    barrel(skin, (x1, y0, z0), .030, .62, .20)
    k.prism(skin, (0., yw, zw), X, Z, side(.90, 1.20, 1.62, 1.78, .130, .120), .230, "Slate", .020)
    for s in (-1., 1.):
        k.prism(skin, (0., yw+s*.119, zw), X, Z, side(1.12, 1.26, 1.56, 1.66, .080, .080), .016, "Graphite", .004)
    top = k.plane((0., yw, zw+.120), X, Y)
    k.ribbed(top, skin, 1.24, 1.56, -.07, .07, "Gun", pitch=.055, high=.018, foot=-.01, along=True)
    barrel(skin, (xw, yw, zw), .040, 1.05, .30)


def aerial(skin, foot, up, long, high, back=.45, thick=.022, paint="Graphite"):
    """A blade aerial that sweeps back, on a small plate with four screws."""
    foot, up = np.asarray(foot, float), k.unit(up)
    side = k.unit(np.cross(up, X))
    ahead = np.cross(side, up)
    c = k.plane(foot, ahead, np.cross(up, ahead))
    k.relief(c, skin, k.rect(-.62*long, .62*long, -.045, .045, .03), k.low(.010, -.03, .003), "Slate", shade=False)
    k.bolts(c, skin, [(a*long*.5, b*.028) for a in (-1., 1.) for b in (-1., 1.)], .010, .004)
    k.prism(skin, foot, ahead, up, [(-long/2., -.01), (long/2., -.01), (long/2.-high*back, high-.02), (long/2.-high*back-.02, high), (-long/2.-high*back*.6, high), (-long/2.-high*back*.6-.01, high-.02)], thick, paint, .005)


def aerials(skin):
    """On the middle line: two blades on the back, one below, and a whip aft that leans with the wind."""
    top = lambda x: lines.HULL_AT._over(np.array(x), np.array(5.))
    aerial(skin, top(-5.86)-Z*.01, Z, .34, .36)
    aerial(skin, top(2.02)-Z*.01, Z, .16, .15)
    low = lambda x: lines.HULL_AT._below(np.array(x), np.array(0.))
    aerial(skin, low(5.72)+Z*.01, -Z, .26, .20)
    aerial(skin, low(1.46)+Z*.01+Y*.0, -Z, .18, .13)


def whips(skin):
    """Port and mirrored: a whip on the shoulder of the stern, and the group of pins beside it."""
    p, n, _, _ = lines.HULL_AT.port.frame([(-6.30, 4.12), (-6.05, 4.12), (-5.92, 4.12)])
    k.lathe(skin, p[0]-n[0]*.01, n[0], [(.040, 0.), (.040, .030), (.026, .040), (.020, .090), (.010, .100)], "Graphite", 18, .5)
    way = k.unit(n[0]-X*.62)
    k.tube(skin, [p[0]+n[0]*.085, p[0]+n[0]*.10+way*.10, p[0]+n[0]*.10+way*.62, p[0]+n[0]*.10+way*1.05], [.009, .008, .005, .003], "Gun", 10, .4)
    for q, m in zip(p[1:], n[1:]):
        k.lathe(skin, q-m*.01, m, [(.028, 0.), (.028, .026), (.010, .034), (.007, .16), (.012, .165), (.012, .185), (0., .19)], "Gun", 14, .5)


def pod(skin):
    """The pod in the bend of the port wing tip: a jammer with a dark radome, flat on its sides, two small fins."""
    b = lines.WING_PORT
    u = float(np.interp(9.94, b.rows[:, 1], b.span))
    a, e = b.of(np.array(u), (0, 1, 2)), b.of(np.array(u), (3, 4, 5))
    c = np.array((0., a[1], a[2]))
    n = 8
    k.lathe(skin, c+X*(e[0]-.36), X, [(0., 0.), (.055, .0), (.075, .02), (.075, .18), (.120, .34), (.135, .60), (.135, 3.50), (.128, 3.52)], "Slate", n, .6, .2, k.unit(Y+Z*math.tan(math.pi/8.)))
    k.lathe(skin, c+X*(e[0]-.36+3.54), X, [(.126, 0.), (.126, .50), (.118, .66), (.096, .82), (.062, .95), (.020, 1.03), (0., 1.04)], "Graphite", 24, .3, .1)
    for x in (.70, 1.75, 2.80):
        k.lathe(skin, c+X*(e[0]+x), X, [(.134, 0.), (.146, .006), (.146, .060), (.134, .066)], "Gun", n, .8, .2, k.unit(Y+Z*math.tan(math.pi/8.)))
    for s in (-1., 1.):
        k.prism(skin, c+X*(e[0]-.02)+Z*s*.10, X, Z*s, [(0., 0.), (.42, 0.), (.16, .26), (.02, .26)], .016, "Graphite", .004)
    tip = c+X*(e[0]-.36+3.54+1.03)
    k.tube(skin, [tip-X*.02, tip+X*.30], [.010, .006], "Steel", 10, .6)


def wicks(skin):
    """Along the trailing edges thin rods that let the charge go."""
    for b, spots in ((lines.WING_PORT, (5.6, 6.5, 7.5, 8.5, 9.2, 9.6)), (lines.FIN_PORT, None)):
        us = [float(np.interp(y, b.rows[:, 1], b.span)) for y in spots] if spots else [b.tip*q for q in (.62, .78, .92)]
        for u in us:
            p = b.of(np.array(u), (3, 4, 5))
            k.lathe(skin, p+X*.03, -X, [(.012, 0.), (.012, .045), (.007, .055), (.005, .070)], "Steel", 10, .5)
            k.tube(skin, [p-X*.03, p-X*.12, p-X*.24], [.0045, .0035, .0018], "Seal", 6)


def vane(skin, foot, out, front, rear, reach, thick, paint, tip="Slate"):
    """A small surface: a faceted plate from its foot outwards, with the pivot it turns on."""
    foot, out = np.asarray(foot, float), k.unit(out)
    k.prism(skin, foot, X, out, [(rear, -.04), (front, -.04), (front-.72*reach, reach*.94), (front-.72*reach-.05, reach), (rear+.02-.22*reach, reach), (rear-.22*reach, reach*.94)], thick, paint, .012)
    k.prism(skin, foot, X, out, [(rear+.10, .06), (front-.16, .06), (front-.66*reach-.06, reach*.70), (rear+.10-.15*reach, reach*.70)], thick+.014, tip, .005)
    k.lathe(skin, foot-out*.03+X*(front*.35+rear*.65), out, [(.11, 0.), (.11, .035), (.095, .050), (.060, .050), (.060, .075), (0., .075)], "Gun", 24, .6, .2)


def vanes(skin):
    """Ahead a short plane on the chine, aft a strake under the engine."""
    p = lines.HULL_AT._half(np.array(7.55), np.array(2.0), 1.)
    vane(skin, p-Y*.05, (0., 1., -.10), .42, -.36, .46, .040, "Ash")
    q = lines.ENGINE_PORT._half(np.array(-6.4), np.array(.80), 1.)
    vane(skin, q+(0., -.02, .03), (0., .42, -1.), .80, -.70, .52, .050, "Slate", "Graphite")


def side(skin):
    for build in (guns, whips, pod, wicks, vanes, drive, rear_field):
        build(skin)


def drive(skin):
    """Round the port nozzle, outside: the ring that moves the petals, its jacks, two bleed pipes, igniters."""
    x, (y, z), wide, high = first.NOZZLE
    o = np.array((0., y, z))
    ring = lambda a, grow: np.stack((np.zeros_like(a), np.cos(a)*(wide+grow), np.sin(a)*(high+grow)), -1)
    # (A hoop of flat links between the jacks.)
    a = np.linspace(0., math.tau, 57)
    k.tube(skin, o+X*(x+.30)+ring(a, .098), .015, "Steel", 8, .5, .4, caps=False)
    for i in range(14):
        t = math.tau*(i+.5)/14.
        c, d = ring(np.array(t), 0.), k.unit(ring(np.array(t), 0.))
        out = k.plane(o+X*(x+.30)+ring(np.array(t), .098), X, np.cross(d, X))
        k.block(out, skin, (0., 0.), (.060, .070), "Gun", foot=-.022, top=.022, bevel=.004)
        if i % 2 == 0:
            k.piston(skin, o+X*(x+1.02)+ring(np.array(t), .135), o+X*(x+.33)+ring(np.array(t), .118), .024, share=.60, paint="Graphite")
            k.block(k.plane(o+X*(x+1.02)+ring(np.array(t), .10), X, np.cross(d, X)), skin, (0., 0.), (.11, .10), "Slate", foot=-.04, top=.018, cut=.02, bevel=.004)
        elif i % 4 == 1:
            p = o+X*(x+.86)+ring(np.array(t), .085)
            k.lathe(skin, p, d, [(.032, -.02), (.032, .016), (.022, .024), (.016, .060), (.009, .064), (.009, .080), (0., .080)], "Straw", 6, .6)
    # Bleed pipes from the last collar to the nozzle, wrapped where it is hot.
    for t in (math.radians(38.), math.radians(62.), math.radians(205.)):
        q = [o+X*(x+at)+ring(np.array(t+turn), grow) for at, turn, grow in ((1.62, 0., .10), (1.42, 0., .165), (1.20, .10, .165), (.92, .10, .150), (.84, .10, .07))]
        k.tube(skin, k.soft_line(np.array(q), .07), .026, "Scorched", 14, .4, .4)
        k.tube(skin, [q[2]+(q[3]-q[2])*.2, q[2]+(q[3]-q[2])*.7], .034, "Straw", 14, .4, .4)


def rear(skin):
    """The rear half of the port wing: ahead of the flaps a field of ribs and two covers, on each flap a stiffened face with its horns."""
    b, w = lines.WING_PORT, k.span(lines.WING_PORT)
    u_ = lambda y: float(np.interp(y, b.rows[:, 1], b.span))
    x_ = lambda f, u: float(np.interp(f, (0., 1.), (float(b.of(np.array(u), (0,))[0]), float(b.of(np.array(u), (3,))[0]))))
    hinge = first.HINGE
    # (Between the root's armour and the hinge line; x falls towards the tail.)
    k.ribbed(w, skin, x_(hinge, 1.7)+.10, -4.24, 1.60, 2.34, "Slate", pitch=.105, high=.040, foot=-.005)
    for n, (y0, y1) in enumerate(first.FLAPS):
        for part, (a, c) in enumerate(((0., .47), (.53, 1.))):
            u0, u1 = u_(y0)+.07+(u_(y1)-u_(y0)-.14)*a, u_(y0)+.07+(u_(y1)-u_(y0)-.14)*c
            f0, f1 = hinge+.055, .945
            out = [(x_(f0, u0), u0), (x_(f0, u1), u1), (x_(f1, u1), u1), (x_(f1, u0), u0)]
            yield n, part, out


def flap_faces(skin):
    """On the leaves that lift as airbrakes: a pressed panel with ribs on the inner half, a plain one with a tab outside."""
    w = k.span(lines.WING_PORT)
    for n, part, out in rear(k.Plating()):
        q = np.array(out)
        k.relief(w, skin, q, k.slab(.012, foot=-.012, bevel=.005, wide=.02), "Slate" if (n+part) % 2 else "Graphite")
        if part == 0:
            a, b, c, d = q
            m = max(4, int(np.linalg.norm(b-a)/.11))
            for i in range(m):
                t = (i+.5)/m
                p0, p1 = a+(b-a)*t, d+(c-d)*t
                k.bar(w, skin, [p0+(p1-p0)*.14, p0+(p1-p0)*.86], [(-.022, .006), (.022, .006), (.011, .030), (-.011, .030)], "Slate", rub=.5)
        else:
            k.flush(w, skin, k.corners(q, .06, w), .012, .007)
            a, b, c, d = q
            tab = [d+(a-d)*.10+(c-d)*.18, d+(a-d)*.34+(c-d)*.18, d+(a-d)*.34+(c-d)*.82, d+(a-d)*.10+(c-d)*.82]
            k.relief(w, skin, tab, k.low(.020, .0, .004), "Ash")


def rear_field(skin):
    list(rear(skin))
