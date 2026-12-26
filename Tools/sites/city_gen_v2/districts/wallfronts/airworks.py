"""Condensers, ducts and pipe runs. Nothing crosses the walk below the string."""
from __future__ import annotations

from math import cos, pi, sin, tau

from . import forge as f


def rotor(p, x, y, r, coat, trim, vane, *, blades=9, sides=28):
    """Cast bell mouth, twisted blades in a black throat, and a three-leg guard."""
    f.back(p, x, y, 2.06*r, 2.06*r, .018, f.INK, .62*r)
    f.hoop(p, x, y, r*1.09, .10*r, f.SEAT, .112, coat, sides, .016)
    q = p.moved(x, y)
    for i in range(blades):
        a = tau*i/blades
        def at(t, d, z):
            g = a+d
            return (t*r*cos(g), t*r*sin(g), z)
        rows = [(at(t, -.02, .072), at(t, .5*(1.05-.35*t), .018)) for t in (.24, .60, .955)]
        for (u, v), (s, t) in zip(rows, rows[1:]):
            q.face((u, s, t, v), vane)
    f.disc(q, 0., 0., .27*r, .0, .092, trim, 18, .02)
    # Guard rings are stood off, except where one has been broken away.
    for u in (.50, .74):
        f.hoop(q, 0., 0., u*r, .020, .094, .108, trim, sides-6, 0.)
    for i in range(3):
        a = tau*i/3.+pi*.5
        c, s = cos(a), sin(a)
        ring = [(c*u*r-s*v, s*u*r+c*v) for u, v in ((.2, -.013), (1.02, -.013), (1.02, .013), (.2, .013))]
        lo, hi = [(*b, .098) for b in ring], [(*b, .118) for b in ring]
        q.band(lo, hi, trim)
        q.face(hi, trim)
    f.disc(q, 0., 0., .115*r, .08, .122, coat, 12, .008)


def coil(p, x, y, w, h, coat, trim, fin, *, bent=None):
    f.frame(p, x, y, w, h, .05, f.SEAT, .112, coat, cut=.03, edge=.010)
    f.back(p, x, y, w-.10, h-.10, .006, f.INK)
    f.louvres(p, x, y, w-.13, h-.13, max(4, round((h-.13)/.105)), fin, z0=.014, z1=.086, bent=bent)
    f.post(p, ((x-.018, .06), (x-.018, .102), (x+.018, .102), (x+.018, .06)), y-h*.5+.05, y+h*.5-.05, trim)


def duct(p, x0, x1, y, h, z0, z1, coat, trim, *, joints=3):
    """Rectangular duct with cross-broken sheets between flanged joints."""
    n = joints
    s = (x1-x0)/n
    for i in range(n):
        a, b = x0+i*s+.018, x0+(i+1)*s-.018
        lo, hi = y-h*.5, y+h*.5
        f.course(p, ((lo, z0), (lo, z1-.02), (lo+.02, z1), (hi-.02, z1), (hi, z1-.02), (hi, z0)), a, b, coat)
        # The cross-break rises toward the middle of each sheet.
        c = (.5*(a+b), y, z1+.016)
        k = ((a+.03, lo+.04, z1), (b-.03, lo+.04, z1), (b-.03, hi-.04, z1), (a+.03, hi-.04, z1))
        for u, v in zip(k, (*k[1:], k[0])):
            p.face((u, v, c), coat)
    for i in range(n+1):
        x = min(max(x0+i*s, x0+.02), x1-.02)
        f.course(p, ((y-h*.5-.028, z0), (y-h*.5-.028, z1+.024), (y+h*.5+.028, z1+.024), (y+h*.5+.028, z0)),
                 x-.02, x+.02, trim)


def air(p, w, h, finish):
    """One large rotor beside its coil. Their risers feed the duct above."""
    coat, trim, vane, pipe = {
        "blue": (f.BLUE, f.SPAR, f.ALLOY, f.COPPER),
        "chalk": (f.CHALK, f.SLATE, f.ALLOY, f.BRONZE),
    }[finish]
    f.plinth(p, w, f.IRON, coat)
    r = .77
    x = -w*.5+.98
    cy = 1.70
    f.block(p, 0., .5*(f.FOOT+f.STRING), w-.03, f.STRING-f.FOOT+.03, f.SEAT, .016, trim, edge=.004)
    # The casing is a cut plate made of four corner facings around the mouth.
    f.frame(p, x, cy, 1.88, 1.90, .10, f.SEAT, .098, coat, cut=.16, edge=.014, splay=.03)
    rotor(p, x, cy, r, coat, trim, vane)
    for i in (-1., 1.):
        for j in (-1., 1.):
            f.bolt(p, x+i*.80, cy+j*.81, .09, .022, f.ALLOY)
    f.block(p, x, .535, 1.86, .36, .0, .10, coat, cut=.05, edge=.012)
    for i in range(7):
        u = x-.42+i*.14
        f.block(p, u, .535, .070, .19, .09, .108, f.INK, cut=.03, edge=.003)
    x1 = x+.98
    lot = w*.5-.02-x1
    # Insulated flow and return beside the coil.
    px = x1+.14
    for i, (d, c) in enumerate(((.088, pipe), (.064, f.ALLOY))):
        u = px+i*.125-.02
        f.pipe(p, [(u, f.FOOT-.02, .066), (u, f.STRING+.42, .066), (u, f.STRING+.42, .20)], d, c, r=.10)
    for y in (.72, 1.62, 2.46):
        f.saddle(p, px+.045, y, .27, trim, .118)
    cx = px+.24+.5*(lot-.38)
    cw = lot-.40
    coil(p, cx, 2.03, cw, 1.24, coat, trim, vane, bent=(6, .05))
    coil(p, cx, .845, cw, .98, coat, trim, vane)
    f.belt(p, w, trim, pipe)
    duct(p, -w*.5+.03, w*.5-.03, 3.29, .50, .06, .45, coat, trim, joints=3)
    for i in (-1., 1.):
        f.course(p, ((2.88, f.SEAT), (2.88, .10), (2.985, .47), (3.02, .47), (3.02, f.SEAT)), i*w*.32-.022, i*w*.32+.022, trim)
    f.course(p, ((h-.24, f.SEAT), (h-.24, .13), (h-.20, .16), (h-.03, .16), (h, .11), (h, f.SEAT)), -.5*w, .5*w, trim)
    f.course(p, ((h-.16, .15), (h-.16, .172), (h-.10, .172), (h-.10, .15)), -.5*w+.1, .5*w-.1, pipe)


def pipes(p, w, h, finish):
    """Mains rise past an isolator board and turn along the cable tray."""
    coat, trim, one, two = {
        "copper": (f.SLATE, f.SPAR, f.COPPER, f.ALLOY),
        "teal": (f.PAINT, f.IRON, f.TEAL, f.AMBER),
    }[finish]
    f.plinth(p, w, f.IRON, one)
    # Folded backing strips keep saddles off the masonry, open between them.
    for y in (.62, 1.54, 2.44):
        f.course(p, ((y-.055, f.SEAT), (y-.055, .02), (y-.04, .034), (y+.04, .034), (y+.055, .02), (y+.055, f.SEAT)),
                 -w*.5+.03, w*.5-.03, trim)
    tray = f.STRING+.075
    runs = ((-.865, .096, one), (-.725, .070, two), (-.615, .070, f.ALLOY), (.84, .090, one), (.70, .052, f.IRON))
    for x, d, c in runs:
        z = min(.034+d*.5, f.HEEL-.012-d*.5)
        f.pipe(p, [(x, f.FOOT-.02, z), (x, h-.02, z)], d, c, r=.1)
    for y in (.62, 1.54, 2.44):
        f.saddle(p, -.74, y, .40, trim, f.HEEL-.002, .044)
        f.saddle(p, .775, y, .235, trim, .128, .044)
    # A crossover with a hand valve breaks the vertical rhythm once.
    f.pipe(p, [(-.865, 1.10, .076), (.10, 1.10, .076), (.10, .42, .076), (.84, .42, .076)], .068, two, r=.13)
    for x in (-.865, .84):
        f.block(p, x, 1.10 if x < 0 else .42, .15, .13, .03, .130, trim, cut=.03, edge=.01)
    f.block(p, -.30, 1.10, .13, .105, .03, .118, trim, cut=.03, edge=.008)
    f.hoop(p, -.30, 1.10, .104, .024, .112, .132, one, 18, .006)
    for a in (0., pi*.5):
        c, s = cos(a), sin(a)
        ring = [(-.30+c*u-s*v, 1.10+s*u+c*v) for u, v in ((-.085, -.009), (.085, -.009), (.085, .009), (-.085, .009))]
        p.band([(*b, .114) for b in ring], [(*b, .126) for b in ring], one)
        p.face([(*b, .126) for b in ring], one)
    # Junction board: a deep box, a broken-out cover and the glands beneath.
    bx, by = .06, 1.98
    f.block(p, bx, by, .86, .74, f.SEAT, .082, coat, cut=.05, edge=.012)
    f.block(p, bx-.17, by+.03, .40, .54, .078, .108, coat, cut=.035, edge=.010)
    for i in range(4):
        v = by-.12+.052*i
        f.course(p, ((v, .10), (v-.004, .118), (v+.012, .118), (v+.018, .10)), bx-.29, bx-.05, trim)
    f.block(p, bx+.22, by+.13, .27, .34, .078, .096, trim, cut=.02, edge=.005, front=f.INK)
    for i in range(3):
        f.block(p, bx+.145+.075*i, by+.13, .042, .22, .094, .116, two if i == 1 else f.ALLOY, cut=.008, edge=.004)
    f.block(p, bx+.22, by-.20, .27, .15, .078, .104, one, cut=.03, edge=.006)
    for i in range(5):
        x = bx-.26+.12*i
        f.disc(p, x, by-.395, .028, .02, .07, f.ALLOY, 8, .006)
        f.pipe(p, [(x, by-.36, .045), (x, by-.43-.022*abs(i-3), .045), (.345+.012*(i-2), 1.30-.03*abs(i-3), .030), (.345+.012*(i-2), 1.17, .030)],
               .024, f.IRON, r=.07, n=8, k=2)
    # The tails leave through one loom behind the crossover.
    f.pipe(p, [(.345, 1.21, .022), (.345, f.FOOT-.02, .022)], .038, f.IRON, n=8)
    f.block(p, .345, 1.20, .105, .065, .0, .054, f.ALLOY, edge=.006)
    # Cable tray on brackets, with loose loops, and a slim drip above.
    for x in (-w*.33, 0., w*.33):
        f.course(p, ((f.STRING-.03, f.SEAT), (f.STRING-.03, .05), (tray-.03, .33), (tray+.02, .33), (tray+.02, f.SEAT)), x-.016, x+.016, trim)
    f.course(p, ((tray+.02, .13), (tray+.02, .34), (tray+.034, .34), (tray+.034, .13)), -.5*w, .5*w, coat)
    for z in (.135, .335):
        f.course(p, ((tray+.02, z-.008), (tray+.02, z+.008), (tray+.092, z+.008), (tray+.092, z-.008)), -.5*w, .5*w, coat)
    for i, (z, d, c) in enumerate(((.175, .044, f.IRON), (.228, .052, two), (.288, .046, f.IRON))):
        f.pipe(p, [(-.5*w, tray+.036+d*.5, z), (.5*w, tray+.036+d*.5, z)], d, c, n=8)
    # The mains are capped by a small weathering at the head of the course.
    f.course(p, ((h-.05, f.SEAT), (h-.05, .15), (h-.03, .165), (h, .10), (h, f.SEAT)), -.5*w, .5*w, trim)


def screen(p, w, h, finish):
    """Tall adjustable sun blades over a dark plenum. One has slipped its pin."""
    coat, trim, fin, lamp = {
        "chalk": (f.CHALK, f.BRONZE, f.ALLOY, f.HONEY),
        "ink": (f.SPAR, f.TEAL, f.SLATE, f.ICE),
    }[finish]
    f.plinth(p, w, f.IRON if finish == "ink" else f.STONE, trim)
    y0, y1 = f.FOOT+.03, f.STRING-.03
    k = 2
    u = (w-.05)/k
    for i in range(k):
        x = (i-.5)*u
        f.frame(p, x, .5*(y0+y1), u-.03, y1-y0, .055, f.SEAT, .128, coat, cut=.05, edge=.012)
        f.back(p, x, .5*(y0+y1), u-.12, y1-y0-.09, .004, f.INK)
        # Blades stop at a transom on the sill datum used by the houses.
        for a, b, n, bent in ((1.13, y1-.07, 11, (4, .075) if i == 1 else None), (y0+.07, 1.03, 6, None)):
            f.louvres(p, x, .5*(a+b), u-.16, b-a, n, fin, z0=.010, z1=.098, bent=bent)
        f.course(p, ((1.04, .0), (1.04, .112), (1.055, .124), (1.105, .124), (1.12, .112), (1.12, .0)),
                 x-u*.5+.06, x+u*.5-.06, trim)
    f.post(p, ((-.018, .06), (-.018, .126), (0., .133), (.018, .126), (.018, .06)), y0, y1, trim)
    f.belt(p, w, coat, trim, reach=.24)
    f.course(p, ((f.STRING-.052, .02), (f.STRING-.052, .06), (f.STRING-.034, .06), (f.STRING-.034, .02)), -.36*w, .36*w, lamp)
    top = f.STRING+f.BELT
    if h > top:
        f.course(p, ((top-.01, f.SEAT), (top-.01, .06), (h-.008, .06), (h, .05), (h, f.SEAT)), -.5*w+.02, .5*w-.02, trim)
