"""Shuttered house bays, with planting or a drying rack over the string course."""
from __future__ import annotations

from math import cos, pi, sin, tau
from random import Random

from . import forge as f

SILL, LINTEL = 1.04, 2.46


def leaf(p, x, y, w, h, coat, trim, *, hinge=-1., ajar=0., lost=None):
    """A louvred shutter on strap hinges. It may stand a hand's width open."""
    def z(u):
        return .034+ajar*(.5+hinge*-u/w)

    def slab(x0, x1, y0, y1, lift, tone, thick=.030):
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        lo = [(x+u, y+v, z(u)-thick) for u, v in ring]
        hi = [(x+u, y+v, z(u)+lift) for u, v in ring]
        p.band(lo, hi, tone)
        p.face(hi, tone)

    a, b, s = -.5*w, .5*w, .066
    for i in (-1., 1.):
        slab(*sorted((i*b, i*(b-s))), -.5*h, .5*h, .024, coat)
        slab(a+s, b-s, *sorted((i*.5*h, i*(.5*h-.085))), .021, coat)
    slab(a+s, b-s, -.09, -.02, .021, coat)
    low = [(x+u, y+v, z(u)-.028) for u, v in ((a+s, -.5*h+.08), (b-s, -.5*h+.08), (b-s, .5*h-.08), (a+s, .5*h-.08))]
    p.face(low, f.INK)
    for v0, v1, n in ((-.5*h+.09, -.095, 5), (-.015, .5*h-.09, 7)):
        t = (v1-v0)/n
        for i in range(n):
            if lost == (n, i):
                continue
            v = v0+(i+.5)*t
            q = [(a+s, v+.46*t, -.018), (a+s, v-.42*t, .014), (b-s, v-.42*t, .014), (b-s, v+.46*t, -.018)]
            p.face([(x+u, y+r, z(u)+d) for u, r, d in q], coat)
            p.face([(x+u, y+r, z(u)+d) for u, r, d in ((a+s, v-.42*t, .014), (a+s, v-.42*t-.012, .002),
                                                     (b-s, v-.42*t-.012, .002), (b-s, v-.42*t, .014))], coat)
    for v in (-.33*h, .33*h):
        slab(*sorted((hinge*b, hinge*(b-.30))), v-.017, v+.017, .032, trim)


def _blade(p, a, b, c, w, coat):
    """Folded strap leaf through three points. Both sides are close to the eye."""
    n = (b[2]-a[2], 0., a[0]-b[0])
    k = w/max(.001, (n[0]**2+n[2]**2)**.5)
    if abs(n[0])+abs(n[2]) < .02:
        n, k = (1., 0., 0.), w
    l, r = [(b[0]+s*k*n[0], b[1]+.004, b[2]+s*k*n[2]) for s in (-1., 1.)]
    for q in ((a, b, l), (b, c, l), (a, r, b), (b, r, c)):
        p.face(q, coat)
        p.face(q[::-1], coat)


def box(p, x, w, h, coat, trim, flower, seed, *, lush=1.):
    """Planted trough set on the string datum. All growth stays above headroom."""
    y0, y1 = 2.665, 2.865
    f.course(p, ((y0, f.SEAT), (y0, .33), (y0+.03, .36), (y1, .40), (y1, f.SEAT)), x-w*.5, x+w*.5, coat)
    f.course(p, ((y1-.035, .385), (y1-.035, .413), (y1+.012, .418), (y1+.012, .37)), x-w*.5-.012, x+w*.5+.012, trim)
    for i in (-1., 0., 1.):
        u = x+i*(w*.5-.14)
        f.course(p, ((y0-.004, .10), (y0-.004, .345), (y1-.03, .413), (y1-.03, .38), (y0+.03, .10)), u-.018, u+.018, trim)
    p.face(((x-w*.5+.03, y1+.002, .37), (x+w*.5-.03, y1+.002, .37), (x+w*.5-.03, y1+.002, .02), (x-w*.5+.03, y1+.002, .02)), f.INK)
    r = Random(seed)
    top = h-.015
    n = round(lush*w/.036)
    for i in range(n):
        u = x-w*.5+.06+(w-.12)*(i+r.random())/n
        z = r.uniform(.10, .35)
        t = r.uniform(.17, .29)
        a = r.uniform(-1.25, 1.25)
        dx, dz = sin(a)*t, cos(a)*t*.55
        def at(k, q):
            return min(x+w*.5+.03, max(x-w*.5-.03, u+dx*k)), min(top, y1+q), min(.515, max(.02, z+dz*k))
        _blade(p, at(0., 0.), at(.45, t*.80), at(1., t*r.uniform(.45, 1.)), r.uniform(.028, .046), f.LEAF)
    steps = 6 if lush > .8 else 4
    # Trailing stems break the lower edge of the trough in loose groups.
    for i in range(round(9*lush)):
        u = x-w*.5+.10+(w-.2)*((i*.618+.13) % 1.)
        long = r.uniform(.10, .205)
        for j in range(steps):
            t = j/(steps-1.)
            v = y1+.03-long*t
            s = 1. if j % 2 else -1.
            q = .028*(1.-.35*t)
            z = .425+.03*sin(t*3.)
            _blade(p, (u, v, z), (u+s*q, v-.006, z+.022), (u+s*q*2.1, v-.030, z+.008), .021, f.LEAF)
    m = round(w*(.3+.7*lush)/.15)
    for i in range(m):
        u = x-w*.5+.08+(w-.16)*(i+r.random())/m
        v, z, q = r.uniform(y1+.07, top-.05), r.uniform(.26, .43), r.uniform(.028, .042)
        ring = [(u+q*cos(tau*j/6.), v+q*.8*sin(tau*j/6.), z+.012) for j in range(6)]
        for a, b in zip(ring, (*ring[1:], ring[0])):
            p.face((a, b, (u, v, z+.034)), flower)
            p.face((b, a, (u, v-.02, z-.02)), flower)


def rack(p, x, y, w, trim, cloths, seed, *, folds=5):
    """Three rails on folding arms. Short linen is kept above the walk."""
    for s in (-1., 1.):
        u = x+s*(w*.5-.05)
        f.course(p, ((y-.18, f.SEAT), (y-.18, .02), (y-.012, .47), (y+.016, .47), (y+.016, f.SEAT)), u-.011, u+.011, trim)
        f.block(p, u, y-.08, .055, .24, f.SEAT, .018, trim, edge=.004)
    rails = (.17, .31, .455)
    for z in rails:
        f.pipe(p, [(x-w*.5+.02, y+.024, z), (x+w*.5-.02, y+.024, z)], .022, trim, n=6)
    r = Random(seed)
    at = x-w*.5+.13
    i = 0
    while at < x+w*.5-.36:
        u = r.uniform(.25, .46)
        u = min(u, x+w*.5-.12-at)
        z = rails[(2, 0, 2, 1)[i % 4]]
        coat = cloths[i % len(cloths)]
        k = folds
        for side, drop in ((1., y-2.665), (-1., min(.17, y-2.70))):
            rows = []
            for j in range(k+1):
                t = j/k
                ruck = .010*sin(t*9.+i*2.)+.006*sin(t*21.)
                sag = .010*sin(t*pi)
                rows.append([(at+u*t, y+.037-sag*.4, z), (at+u*t, y+.026, z+side*.0135),
                             (at+u*(t*.985+.004), y-drop*.55, z+side*(.018+ruck)),
                             (at+u*(t*.97+.012), y-drop+.012*sin(t*5.+i), z+side*(.021+ruck*1.6))])
            for a, b in zip(rows, rows[1:]):
                for q in range(3):
                    c = (a[q], a[q+1], b[q+1], b[q])
                    p.face(c, coat)
                    p.face(c[::-1], coat)
        at += u+r.uniform(.05, .16)
        i += 1


def house(p, w, h, finish):
    """One shuttered opening in a rendered panel, below planting or a rack."""
    coat, trim, wall, soft = {
        "teak": (f.TEAK, f.IRON, f.LINEN, f.CRIMSON),
        "blue": (f.BLUE, f.BRONZE, f.CHALK, f.LINEN),
    }[finish]
    f.plinth(p, w, trim if finish == "teak" else coat, coat if finish == "teak" else trim)
    wide = w > 2.4
    opening = 1.52 if wide else 1.26
    mid, tall = .5*(SILL+LINTEL), LINTEL-SILL
    half = .5*opening
    f.block(p, 0., .5*(f.FOOT+f.STRING), w-.05, f.STRING-f.FOOT+.03, f.SEAT, .020, wall, edge=.006)
    f.frame(p, 0., mid, opening+.24, tall+.24, .115, .01, .086, wall, cut=.13, edge=.014, splay=.004)
    f.back(p, 0., mid, opening+.02, tall+.02, .022, f.INK, 0.)
    leaf(p, -.5*half, mid, half-.012, tall-.012, coat, trim, hinge=-1., lost=(7, 2) if not wide else None)
    leaf(p, .5*half, mid, half-.012, tall-.012, coat, trim, hinge=1., ajar=.048)
    # Pressed sill on folded brackets. A thin drip shelters the head.
    f.course(p, ((SILL-.150, .01), (SILL-.150, .118), (SILL-.138, HE), (SILL-.108, HE), (SILL-.090, .015)),
             -half-.20, half+.20, trim)
    for s in (-1., 1.):
        x = s*(half-.10)
        f.course(p, ((SILL-.40, .01), (SILL-.40, .030), (SILL-.15, .112), (SILL-.15, .01)), x-.014, x+.014, trim)
    f.course(p, ((LINTEL+.135, .01), (LINTEL+.110, .128), (LINTEL+.122, HE), (LINTEL+.165, .015)), -half-.17, half+.17, trim)
    if wide:
        # Slatted store on one hand, meter housing on the other.
        side = .5*(w-.05)-half-.13
        x = -(half+.12+.5*side)
        n = 5
        f.back(p, x, mid, side-.08, tall+.20, .023, f.INK, 0.)
        for i in range(n):
            u = x+(i+.5-n*.5)*(side-.09)/n
            f.post(p, ((u-.032, .02), (u-.026, .058), (u+.026, .058), (u+.032, .02)), mid-.5*tall-.11, mid+.5*tall+.11, coat)
        for y in (SILL+.16, LINTEL-.16):
            f.course(p, ((y-.022, .05), (y-.022, .076), (y+.022, .076), (y+.022, .05)), x-.5*side+.03, x+.5*side-.03, trim)
        x = half+.12+.5*(side-.10)
        f.block(p, x, 1.86, side-.17, .54, .016, .100, coat, cut=.045, edge=.012)
        f.disc(p, x, 1.95, .088, .09, .118, trim, 16, .008)
        f.disc(p, x, 1.95, .062, .11, .122, wall, 14, .004)
        f.course(p, ((1.68, .095), (1.68, .112), (1.71, .112), (1.71, .095)), x-.07, x+.07, trim)
        f.pipe(p, [(x, 1.60, .055), (x, 1.30, .055), (w*.5-.075, 1.12, .055)], .034, trim, r=.08, n=8)
    x = w*.5-.075
    f.pipe(p, [(x, f.FOOT-.02, .058), (x, f.STRING, .058)], .062, trim)
    for y in (.66, 1.62, 2.52):
        f.course(p, ((y-.02, 0.), (y-.02, .094), (y+.02, .094), (y+.02, 0.)), x-.04, x+.04, trim)
    if wide:
        f.course(p, ((f.STRING-.06, f.SEAT), (f.STRING-.06, .08), (f.STRING-.02, .10), (f.STRING-.02, f.SEAT)), -.5*w, .5*w, trim)
        f.course(p, ((f.STRING-.02, f.SEAT), (f.STRING-.02, .07), (f.STRING+f.BELT, .07), (h, .03), (h, f.SEAT)), -.5*w, .5*w, wall)
        box(p, 0., w-.24, h, coat, trim, soft, finish)
    else:
        f.belt(p, w, wall, trim, reach=.16)
        rack(p, 0., h-.065, w-.24, trim, (f.CRIMSON, f.LINEN) if finish == "teak" else (f.LINEN, f.BLUE), finish)


HE = f.HEEL-.002
