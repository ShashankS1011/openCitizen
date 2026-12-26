"""The Kestrel in layered armour: square where the Wyvern is scaled. NumPy only, metres, +X forward, +Y port, +Z up.

Her planes, openings, engines, guns and gear are those of kestrel_square_hull.py; that body becomes the dark frame. On it lie
flat plates as thick as a hand with corners cut at 45 degrees, square beams along every chine, and three yokes built up from
milled plate. No curve anywhere but on what turns.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from . import armour_kit as k, kestrel_square_hull as first
    from .flat_lines import Prism, box8, lines
    from .shrike_skin import Skin, Surface, inset, _area
except ImportError:
    import armour_kit as k
    import kestrel_square_hull as first
    from flat_lines import Prism, box8, lines
    from shrike_skin import Skin, Surface, inset, _area

X, Y, Z = np.eye(3)
SPINE = first.SPINE


def deeper(body, x, belly):
    """The same body with its keel lowered ahead of x. The half-width of the keel follows, so that the lower flanks stay planes."""
    rows = body.rows.copy()
    at = int(np.flatnonzero(np.isclose(rows[:, 0], x))[0])
    for i, z in zip(range(at+1, len(rows)), belly, strict=True):
        a, b, c = rows[i-1, [0, 1, 2]], rows[i-1, [0, 3, 4]], rows[i, [0, 3, 4]]
        n = np.cross(b-a, c-a)
        rows[i, 1:3] = (n@a-n[0]*rows[i, 0]-n[2]*z)/n[1], z
    return Prism([tuple(q[:9]) for q in rows], tuple(map(tuple, body.middle)))


# Both bows stay as deep as the hull almost to their ends: with the keel running up they looked long and thin.
CREW, GUNS = deeper(first.CREW, 3., (-.42, -.43, -.43, -.38, -.31)), deeper(first.GUNS, 3., (-.42, -.16))
GLASS, NOSE, sill = first.GLASS, first.NOSE, first.sill
canopy_glass, helm = first.canopy_glass, first.helm


# Where a busy field lies the dark skin is open: x from, to and the edges, on both halves of the body.
WELLS = {"crew": ((9.55, 10.96, 2.22, 2.94), (3.02, 3.86, 3.06, 3.95), (-4.05, -2.45, 2.26, 2.94)), "guns": ((7.25, 8.96, 2.22, 2.95), (-3.5, -1.6, 2.26, 2.95))}


def openings(name):
    return tuple((a+.03, b-.03, c+.03, d-.03) for a, b, c, d in WELLS[name])


class Face:
    """One plane of the body as a chart in metres. Points are given in the numbers of the body (x and edge, or share of the chord and span)."""

    def __init__(self, surface, a0, a1, b0, b1):
        p = surface.at(np.array((a0, a1, a1, a0)), np.array((b0, b0, b1, b1)))
        _, n, _, _ = surface.frame(np.array([[(a0+a1)/2., (b0+b1)/2.]]))
        flat = k.unit(np.cross(p[2]-p[0], p[3]-p[1]))
        self.n = flat if flat@n[0] > 0. else -flat
        self.o, self.surface = p.mean(0), surface
        self.x = k.unit(X-self.n*(X@self.n))
        self.y = np.cross(self.n, self.x)
        self.chart = k.plane(self.o, self.x, self.y)
        self.box = (a0, a1, b0, b1)

    def q(self, *pts):
        a = np.asarray(pts, float)
        p = self.surface.at(a[:, 0], a[:, 1])-self.o
        return np.column_stack((p@self.x, p@self.y))

    def quad(self, a0, a1, b0, b1, cut=0., margin=0.):
        """Four corners, `margin` metres smaller all round, each cut off by so many metres: (a0,b0), (a1,b0), (a1,b1), (a0,b1)."""
        q = self.q((a0, b0), (a1, b0), (a1, b1), (a0, b1))
        c = list(np.broadcast_to(np.asarray(cut, float), (4,)))
        if margin:
            turned = _area(q) < 0.
            q = inset(q[::-1], margin)[::-1] if turned else inset(q, margin)
        out = []
        for i in range(4):
            if c[i] <= 0.:
                out.append(q[i])
                continue
            for other in (q[i-1], q[(i+1) % 4]):
                d = other-q[i]
                out.append(q[i]+d/np.linalg.norm(d)*min(c[i], .45*np.linalg.norm(d)))
        return np.array(out)


def _over(outline, u):
    """From where to where an outline reaches across at the length u."""
    out = []
    for a, b in zip(outline, np.roll(outline, -1, 0)):
        if (a[0]-u)*(b[0]-u) <= 0. and abs(a[0]-b[0]) > 1.e-9:
            out.append(a[1]+(b[1]-a[1])*(u-a[0])/(b[0]-a[0]))
    return min(out), max(out)


def lay(f, skin, outline, paint, high=.055, sheets=(), foot=-.03, screws=True, bevel=.012, holes=(), seams=(), doors=(), group=()):
    """One plate of armour with a sharp broken edge; sheets: where its face is made of more than one, as shares of its length (positive) or width (negative).
    group: small things gathered at one place of it, (kind, 0 rear end or 1 front end, 0 or 1 which long edge), or several of them."""
    k.relief(f.chart, skin, outline, [k.Ring(0., foot, dirt=1.), k.Ring(0., high-bevel, rub=.75, dirt=.2), k.Ring(bevel, high, rub=1.), k.Ring(bevel+.02, high)], paint, holes)
    lo, hi = outline.min(0), outline.max(0)
    cuts = [((lo[0]+(hi[0]-lo[0])*s, 0.), (0., 1.)) if s > 0. else ((0., lo[1]-(hi[1]-lo[1])*s), (1., 0.)) for s in sheets]
    if cuts and not holes:
        k.field(f.chart, skin, outline, cuts, paint, high=high, up=.006, margin=.05, gap=.010, screws=screws)
    elif screws and not holes:
        k.flush(f.chart, skin, k.corners(outline, .055, f.chart), high, .010)
    # What a quiet slab may carry: a joint with one step in it, and a small door beside the joint. Given as shares of the slab.
    for s in seams:
        u = lo[0]+(hi[0]-lo[0])*s
        (a, _), (_, b) = _over(outline, u), _over(outline, u+.16)
        m = a+(b-a)*.58
        k.score(f.chart, skin, [(u, a+.012), (u, m-.08), (u+.16, m+.08), (u+.16, b-.012)], .007, high)
    for u, v, long, wide in doors:
        x = lo[0]+(hi[0]-lo[0])*u
        a, b = _over(outline, x)
        k.service(f.chart, skin, (x, a+(b-a)*v), (long, wide), high, paint, paint)
    for g in (group,) if group and isinstance(group[0], str) else group:
        gather(f, skin, outline, high, paint, *g)


# The small scale. A slab keeps its middle empty; at one of its corners lies all that the crew needs there. ---------------

def cap(c, skin, at, r=.040):
    """A filler cap: a ring, a disc with a slot for the key."""
    p, n, d, _ = c.frame([at])
    k.lathe(skin, p[0], n[0], [(1.45*r, -.002), (1.45*r, .004), (1.35*r, .008), (1.12*r, .008), (1.10*r, .001, "Seal"), (1.02*r, .001, "Seal"), (1.*r, .009), (.92*r, .012), (0., .012)], "Slate", 28, .6, .2, d[0])
    k.block(c, skin, at, (1.3*r, .26*r), "Seal", foot=.011, top=.0128, bevel=.0005)


def tie(c, skin, at, turn=0.):
    """A ring to lash her down with: a dished cup and a bar across it."""
    p, n, d, _ = c.frame([at])
    k.lathe(skin, p[0], n[0], [(.078, -.002), (.078, .006), (.070, .014), (.058, .014), (.050, .003, "Seal"), (0., .001, "Seal")], "Gun", 28, .7, .3, d[0])
    k.block(c, skin, at, (.112, .017), "Steel", foot=.002, top=.017, turn=turn, bevel=.004)


def hatch(c, skin, at, size, paint):
    """A door for the ground crew in a raised frame: two hinges, two catches, a stiffened cover."""
    a, b = size[0]/2., size[1]/2.
    box = lambda g, cut: k.rect(at[0]-a+g, at[0]+a-g, at[1]-b+g, at[1]+b-g, cut)
    k.relief(c, skin, box(0., .055), k.low(.020, -.004, .006), "Slate" if paint != "Slate" else "Stone", [(box(.032, .040), k.sunk(.020, .002, .003), "Seal")], shade=False)
    k.relief(c, skin, box(.038, .036), k.low(.012, -.002, .003), paint)
    k.relief(c, skin, box(.105, .030), k.low(.019, .010, .004), paint, shade=False)
    for s in (-1., 1.):
        k.hinge(c, skin, (at[0]+s*a*.52, at[1]+b-.018), .13, .019)
        k.block(c, skin, (at[0]+s*a*.52, at[1]-b+.052), (.075, .050), "Gun", foot=.010, top=.024, cut=.010, bevel=.004)
        k.block(c, skin, (at[0]+s*a*.52, at[1]-b+.048), (.050, .018), "Steel", foot=.022, top=.031, bevel=.004)


def louvre(c, skin, at, size):
    a, b = size[0]/2., size[1]/2.
    k.relief(c, skin, k.rect(at[0]-a, at[0]+a, at[1]-b, at[1]+b, .035), k.low(.022, -.004, .007), "Stone", [(k.rect(at[0]-a+.030, at[0]+a-.030, at[1]-b+.030, at[1]+b-.030, .012), k.sunk(.022, .001, .003), "Seal")], shade=False)
    n = max(3, int((size[0]-.07)/.052))
    for i in range(n):
        u = at[0]-a+.040+(size[0]-.105)*i/(n-1)
        k.bar(c, skin, [(u, at[1]-b+.030), (u, at[1]+b-.030)], [(-.002, .0), (.005, .0), (.026, .018), (.018, .020)], "Gun", fine=9., rub=.6)


def doubler(c, skin, outline, paint, screws=.24, high=.013):
    """A second thickness of plate, screwed on."""
    k.relief(c, skin, outline, k.low(high, -.004, .005), paint)
    k.flush(c, skin, k.along(outline, .028, screws, chart=c), high, .0072)


def mark(c, skin, quads, tone):
    """Paint: flat, a hair above the plate."""
    for q in quads:
        k.relief(c, skin, q, [k.Ring(0., .0002), k.Ring(.0004, .0009)], tone, shade=False)


def gather(f, skin, outline, high, paint, kind, end, side, size=1.):
    """A group in the corner of a slab. Its own chart: a runs from the end of the slab inwards, b from the edge inwards."""
    lo, hi = outline.min(0), outline.max(0)
    way = 1. if end == 0 else -1.
    u0, reach = (lo[0] if end == 0 else hi[0]), hi[0]-lo[0]
    off = .16
    e = []
    for u in (u0+way*off, u0+way*min(reach-.1, off+1.5)):
        e.append((u, _over(outline, u)[side]))
    room = min(abs(np.subtract(*_over(outline, u0+way*(off+d)))) for d in (0., min(.7, reach*.4)))
    g = float(np.clip(room/.80, .55, 1.15))*size
    ex = k.unit(np.subtract(e[1], e[0]))
    ey = np.array((-ex[1], ex[0]))
    ey = ey if (ey[1] > 0.) == (side == 0) else -ey
    o = f.o+f.n*high+f.x*e[0][0]+f.y*e[0][1]
    x, y = f.x*ex[0]+f.y*ex[1], f.x*ey[0]+f.y*ey[1]
    c = Surface(lambda a, b: o+np.asarray(a, float)[..., None]*x*g+np.asarray(b, float)[..., None]*y*g, (10., 10.), 1. if np.cross(x, y)@f.n > 0. else -1.)
    dark = "Slate" if paint in ("Ash", "Skid") else "Graphite"
    long = max(.9, (reach-2.*off)/g)
    if kind == "hatch":
        hatch(c, skin, (.36, .36), (.62, .40), paint)
        cap(c, skin, (.80, .24))
        cap(c, skin, (.80, .40), .030)
        tie(c, skin, (1.02, .32), .8)
        doubler(c, skin, k.rect(.02, min(1.55, long), .055, .115, .02), dark, .30)
        mark(c, skin, [np.array([(1.16+d, .24), (1.20+d, .24), (1.27+d, .40), (1.23+d, .40)]) for d in ((0., .085, .17) if long > 1.5 else ())], dark)
    elif kind == "vent":
        louvre(c, skin, (.30, .33), (.50, .30))
        doubler(c, skin, k.rect(.62, 1.10, .18, .48, (.0, .10, .0, .10)), paint, .20)
        cap(c, skin, (.78, .33), .034)
        k.block(c, skin, (.96, .33), (.10, .14), "Gun", foot=.01, top=.030, cut=.02, bevel=.006)
        doubler(c, skin, k.rect(.05, min(1.10, long), .055, .110, .02), dark, .30)
        if long > 1.4:
            mark(c, skin, [k.rect(1.18+d, 1.25+d, .20, .46) for d in (0., .11)], dark)
    else:      # "edge": a long second thickness with what is lashed or lifted there
        n = min(long*.72, 2.6)
        doubler(c, skin, np.array([(.02, .06), (n, .06), (n-.10, .20), (.55, .20), (.48, .27), (.02, .27)]), dark, .27, .016)
        tie(c, skin, (.18, .36), .0)
        k.block(c, skin, (.36, .165), (.16, .10), "Gun", foot=.014, top=.034, cut=.02, bevel=.006)
        cap(c, skin, (.13, .165), .032)
        mark(c, skin, [k.rect(.62+d, .72+d, .235, .262) for d in (0., .14, .28)], dark)


def beam(f, skin, a0, a1, b, wide=.17, high=.11, paint="Stone", caps=(), **kw):
    """A square beam along a line of the body, with clamps over it."""
    line = f.q((a0, b), (a1, b))
    k.bar(f.chart, skin, line, k.rail(wide, high, cut=.016, flange=.03, step=.030), paint, fine=9., rub=.7, shade=True, **kw)
    for t in caps:
        at = line[0]+(line[1]-line[0])*t
        d = line[1]-line[0]
        turn = math.atan2(d[1], d[0])
        k.block(f.chart, skin, at, (.16, wide+.08), "Graphite", foot=-.01, top=high+.022, turn=turn, cut=.02, bevel=.008)
        n = np.array((-math.sin(turn), math.cos(turn)))
        k.bolts(f.chart, skin, [at+n*wide*.30, at-n*wide*.30], high+.022, .011)


def bay(f, skin, outline, high, deep=.10, paint="Graphite", ribs=0., along=True):
    """A frame with a sunk floor; ribs: their pitch."""
    o = np.asarray(outline)
    o = o if _area(o) > 0. else o[::-1]
    inner = inset(o, min(.075, .16*np.ptp(o, 0).min(), .85*k._room(o)))
    k.relief(f.chart, skin, o, [k.Ring(0., -.03, dirt=1.), k.Ring(0., high-.010, rub=.5), k.Ring(.010, high, rub=.9), k.Ring(.028, high)], paint, [(inner, k.sunk(high, high-deep, .006), "Seal")])
    if ribs:
        lo, hi = inner.min(0)+.03, inner.max(0)-.03
        k.ribbed(f.chart, skin, lo[0], hi[0], lo[1], hi[1], "Slate", pitch=ribs, high=high-.02, foot=high-deep-.005, along=along)
    return inner


def works(f, skin, outline, high=.06, seed=0, deep=.15, paint="Graphite"):
    """A busy field between two quiet slabs: a deep square well, in it pipes, boxes, a cooler and their clamps."""
    inner = bay(f, skin, outline, high, deep, paint)
    lo, hi = inner.min(0)+.05, inner.max(0)-.05
    turn = hi[1]-lo[1] > hi[0]-lo[0]
    L, W = (hi-lo)[::-1] if turn else hi-lo
    c = k.plane(f.o+f.n*(high-deep)+f.x*lo[0]+f.y*lo[1], *((f.y, f.x) if turn else (f.x, f.y)))
    if turn:
        c = k.plane(f.o+f.n*(high-deep)+f.x*hi[0]+f.y*lo[1], f.y, -f.x)
    dice = np.random.default_rng(seed)
    # Along one side the pipes, on the other the boxes; what stands in the well stays below the armour.
    v = .04
    for r_, tone in zip((.028, .018, .018), ("Steel", "Slate", "Seal")):
        v += r_+.012
        k.tube(skin, k.route(c, [(0., v, r_+.02), (L, v, r_+.02)]), r_, tone, 14, .4, .4)
        v += r_
    for u in np.arange(.22, L-.05, .55):
        k.bar(c, skin, [(u, .01), (u, v+.03)], [(-.016, -.01), (.016, -.01), (.016, .080), (-.016, .080)], "Gun", rub=.6)
        k.bolts(c, skin, [(u, v+.018)], .080, .007)
    u, room = .02, W-v-.05
    while u < L-.18 and room > .12:
        w = min(float(dice.uniform(.24, .52)), L-u)
        if L-u-w < .20:
            w = L-u
        kind, q = int(dice.integers(3)), k.rect(u, u+w-.03, v+.05, v+.05+room, .025)
        if kind == 0 and w > .3:
            k.relief(c, skin, q, k.low(.065, -.01, .008), "Slate", shade=False)
            k.ribbed(k.plane(c.at(0., 0.)+f.n*.065, *(c.frame([(0., 0.)])[i][0] for i in (2, 3))), skin, u+.03, u+w-.06, v+.08, v+.02+room, "Gun", pitch=.045, high=.022, foot=-.004)
        elif kind == 1:
            k.relief(c, skin, q, k.low(.085, -.01, .012), "Steel" if dice.random() < .3 else "Slate", shade=False)
            k.bolts(c, skin, k.corners(q, .035, c), .085, .008)
            k.block(c, skin, (u+w/2., v+.05+room/2.), (w*.42, room*.40), "Graphite", foot=.08, top=.104, cut=.015, bevel=.006)
        else:
            m = (u+w/2.-.015, v+.05+room/2.)
            r_ = min(w-.05, room)*.44
            p, n, _, _ = c.frame([m])
            k.relief(c, skin, q, k.low(.020, -.01, .006), "Graphite", shade=False)
            k.lathe(skin, p[0]+n[0]*.02, n[0], [(r_, 0.), (r_, .05), (r_-.012, .062), (r_*.62, .062), (r_*.58, .040, "Seal"), (r_*.30, .040, "Seal"), (r_*.28, .070), (0., .070)], "Steel", 28, .5, .3)
        u += w


def hot(f, skin, x0, x1, end, s0, s1):
    """Over an engine: one long dark slab, and behind it bare ribs across, which carry the heat off."""
    lay(f, skin, f.quad(x0, x1, s0, s1, 0., .010), "Slate", .050, seams=(.55, ))
    n = int((x0-.05-end)/.145)
    for i in range(n):
        x = x0-.05-(i+.5)*(x0-.05-end)/n
        k.bar(f.chart, skin, f.q((x, s0), (x, s1)), [(-.045, -.02), (.045, -.02), (.034, .040), (.028, .046), (-.028, .046), (-.034, .040)], "Gun", fine=9., rub=.55, dirt=.15)


def engine(skin, x, centre):
    """A square engine. A box of four milled beams, a slide ring with its rams, a thick paddle above and one below that turn on
    pins, cheeks between them, and a ribbed throat with the flame behind bars. x: the end of the paddles."""
    y, z = centre
    wide, high, long = .74, .60, 1.45
    # The box and the ring behind it.
    for x0, x1, grow, thick, tone in ((x+1.08, x+1.50, .15, .17, "Slate"), (x+.88, x+1.05, .11, .12, "Gun")):
        m, half = (x0+x1)/2., (x1-x0)/2.
        for s in (1., -1.):
            k.prism(skin, (m, y, z+s*(high+grow-thick/2.)), X, Y, k.rect(-half, half, -wide-grow, wide+grow, .0), thick, tone, .020)
            k.prism(skin, (m, y+s*(wide+grow-thick/2.), z), X, Z, k.rect(-half, half, -high-grow+.02, high+grow-.02, .0), thick+.012, tone, .020)
    for s in (1., -1.):
        for a in (-.55, 0., .55):
            c = k.plane((x+1.29, y+a, z+s*(high+.15)), X, Y*s)
            k.bolts(c, skin, [(-.12, 0.), (.12, 0.)], 0., .018)
    # Paddles: a wedge as wide as the mouth, its skin in three lengths that take the colours of heat towards the lip.
    pin, lip = np.array((x+.86, high+.015)), np.array((x, high*.80))
    for s in (1., -1.):
        way = k.unit(lip-pin)
        reach = float(np.linalg.norm(lip-pin))
        ex, ez = np.array((way[0], 0., s*way[1])), None
        ez = np.cross(ex, Y)
        ez = ez if ez[2]*s > 0. else -ez
        o = np.array((pin[0], y, z+s*pin[1]))
        k.prism(skin, o, ex, ez, [(-.02, -.045), (reach, -.012), (reach, .012), (reach*.55, .055), (-.02, .075)], 2.*wide*.965, "Scorched", .010)
        for a0, a1, h0, h1, tone in ((.05, reach*.54, .078, .062, "Slate"), (reach*.56, reach*.80, .060, .040, "Straw"), (reach*.82, reach-.01, .038, .024, "Blued")):
            for i in range(3):
                b = y-wide*.95+wide*1.9*(i+.5)/3.
                d = k.unit(np.array((a1-a0, h1-h0)))
                p = o+ex*(a0+a1)/2.+ez*(h0+h1)/2.+Y*(b-y)
                k.prism(skin, p, ex*d[0]+ez*d[1], Y, k.rect(-(a1-a0)/2., (a1-a0)/2., -wide*.303, wide*.303, .03 if tone == "Slate" else 0.), .032, tone, .007)
        for b in (-.62, .62):
            # The arm the ram pushes, and the ram.
            foot, head = np.array((x+1.12, y+b*wide, z+s*(high+.21))), o+ex*reach*.42+ez*.16+Y*b*wide
            k.piston(skin, foot, head, .040)
            for end in (foot, head):
                k.prism(skin, end-ez*.05, ex, ez, [(-.08, -.09), (.08, -.09), (.045, .07), (-.045, .07)], .035, "Steel", .006)
        k.tube(skin, [o-Y*wide*1.02, o+Y*wide*1.02], .045, "Steel", 18, .5, .3)
    # Cheeks, cut back at a slant, a rib along each.
    for s in (1., -1.):
        out = np.array([(.90, high+.02), (.42, high*.84), (.22, high*.34), (.22, -high*.34), (.42, -high*.84), (.90, -high-.02)])
        k.prism(skin, (x, y+s*(wide+.035), z), X, Z, out, .075, "Graphite", .014)
        k.prism(skin, (x+.60, y+s*(wide+.085), z), X, Z, [(-.24, -.10), (.26, -.20), (.26, .20), (-.24, .10)], .05, "Slate", .012)
    ring = lambda at, grow: box8(at, centre, wide+grow, high+grow, .05)
    at = np.linspace(x+.90, x+1.62, 6)
    for i, (a, b) in enumerate(zip(at[:-1], at[1:])):
        s0, s1 = -.012*i-.012, -.012*i-.024
        first._tube(skin, [ring(a, s0), ring(b-.05, s1), ring(b-.04, s1-.035), ring(b, s1-.035)], "Scorched" if i < 3 else "Carbon", inward=True)
    end = x+1.62
    for h in (-.5, 0., .5):
        k.prism(skin, (end-.12, y, z+h*high), X, Y, k.rect(-.05, .02, -wide*.86, wide*.86, .01), .04, "Gun", .006)
    for h in (-.66, -.33, 0., .33, .66):
        k.prism(skin, (end-.09, y+h*wide, z), X, Z, k.rect(-.04, .02, -high*.84, high*.84, .01), .03, "Gun", .006)
    m = ring(end, -.10)
    i = np.arange(1, 7)
    skin.flat("Drive", np.stack((np.repeat(m[:1], 6, 0), m[i], m[i+1]), 1), np.tile(-X, (6, 1)))


def _flank(skin, body, half, x0, x1, *, tone="Slate", parts=1, high=.055, up=2.94, low=2.20, cut=(.0, .0, .0, .0), sheets=()):
    f = Face(half, x0, x1, 2., 3.)
    for i in range(parts):
        a, b = x0+(x1-x0)*i/parts, x0+(x1-x0)*(i+1)/parts
        lay(f, skin, f.quad(a, b, low, up, cut, .018), tone, high, sheets)
    return f


def crew(skin):
    b = CREW
    b.dark(skin, ((6.40, 13.0, 3., 5.), *openings("crew")))
    for half in b.halves:
        out = half is b.port
        # From the nose back: one long quiet slab each side of the pilot, one busy field between the seats, and under the
        # chine a jaw of heavy plate that carries the depth of the hull forward.
        f = Face(half, 13., NOSE, 2., 3.)
        lay(f, skin, f.quad(13.03, NOSE-.01, 2.12, 2.94, 0., .006), "Slate", .030, screws=False)
        f = Face(half, 11., 13., 2., 3.)
        lay(f, skin, f.quad(11.02, 12.98, 2.20, 2.94, (0., 0., 0., .22), .010), "Slate", .060, seams=(.62, ), group=("vent", 0, 1))
        f = Face(half, 9.5, 11., 2., 3.)
        works(f, skin, f.quad(9.55, 10.96, 2.22, 2.94, 0., .010), .045, 3)
        f = Face(half, 6.4, 9.5, 2., 3.)
        lay(f, skin, f.quad(6.42, 9.46, 2.20, 2.94, (.30, .0, .0, .30), .010), "Slate", .075, seams=(.62, ), group=("hatch", 1, 1))
        for x0, x1 in ((6.4, 9.5), (9.5, 11.), (11., 13.)):
            f = Face(half, x0, x1, 2., 3.)
            beam(f, skin, x0+.01, x1-.01, 2.08, wide=.13, high=.085, caps=(.94, ) if x0 < 7. else ())
        for x0, x1, s0, h, cut_ in ((13., NOSE, 1.12, .045, 0.), (11., 13., 1.12, .070, (0., 0., 0., .25)), (9.5, 11., 1.10, .040, 0.), (6.4, 9.5, 1.10, .055, (0., .25, 0., 0.))):
            g = Face(half, x0, x1, 1., 2.)
            lay(g, skin, g.quad(x0+.01, x1-.01, s0, 1.86, cut_, .008), "Slate", h, screws=x0 != 9.5, doors=((.35, .5, .30, .20), ) if x0 == 11. else ())
        # Behind the canopy the thickest plate of all, with a stepped edge; before it the vents of the cabin's air.
        f = Face(half, 3., 6.4, 2., 3.)
        o = f.quad(4.05, 6.38, 2.20, 2.94, (.34, 0., 0., 0.), .014)
        k.relief(f.chart, skin, o, k.terrace(.105, foot=-.03, step=.05, ledge=.06, bevel=.014), "Slate")
        k.flush(f.chart, skin, k.corners(o, .13, f.chart), .105, .011)
        if not out:
            bay(f, skin, f.quad(3.04, 3.98, 2.22, 2.94, .05, .010), .055, .10, ribs=.085)
        beam(f, skin, 3.02, 6.38, 2.07, caps=(.10, .72))
        g = Face(half, 3., 6.4, 3., 4.)
        lay(g, skin, g.quad(3.95, 6.28, 3.06, 3.95, (.42, 0., 0., .42), .012), "Ash", .075, group=("vent", 1, 1))
        works(g, skin, g.quad(3.02, 3.86, 3.06, 3.95, 0., .012), .045, 5, .12)
        g = Face(half, 3., 6.4, 1., 2.)
        lay(g, skin, g.quad(3.02, 6.38, 1.10, 1.84, (.0, .25, .0, .0), .012), "Slate", .050)
        # The long run past the wing: two slabs of unequal length and the trench between them.
        f = Face(half, -9., 3., 2., 3.)
        lay(f, skin, f.quad(-8.92, -4.15, 2.24, 2.94, (0., .30, 0., 0.), .012), "Slate", .075, seams=(.52, ), group=(("hatch", 1, 1), ("edge", 0, 0)))
        works(f, skin, f.quad(-4.05, -2.45, 2.26, 2.94, 0., .012), .055, 8)
        lay(f, skin, f.quad(-2.35, 2.95, 2.24, 2.94, (0., 0., 0., .30), .012), "Slate", .065, seams=(.5, ), group=(("vent", 1, 1), ("hatch", 0, 1)))
        g = Face(half, -9., 3., 3., 4.)
        lay(g, skin, g.quad(-6.02, -.85, 3.06, 3.95, (.24, 0., 0., .24), .012), "Ash", .065, seams=(.5, ), group=("edge", 1, 1))
        lay(g, skin, g.quad(-.70, 2.98, 3.06, 3.95, 0., .012), "Ash", .065, group=("hatch", 0, 1))
        bay(g, skin, g.quad(-8.95, -7.12, 3.08, 3.93, .05, .012), .050, .09, ribs=.085)
        g = Face(half, -9., 3., 1., 2.)
        for x0, x1 in ((-8.95, -3.2), (-3.1, 2.98)):
            lay(g, skin, g.quad(x0, x1, 1.08, 1.90, (.0, .25, .0, .0), .012), "Slate", .050, seams=(.45, ), group=("vent", 1, 1))
        # Aft, round the engine: dark, in short lengths that may be taken off.
        for s0, s1 in ((2.05, 2.95), (3.06, 3.95), (1.10, 1.92)):
            f = Face(half, -13.7, -9., math.floor(s0), math.floor(s0)+1.)
            hot(f, skin, -11.95, -9.02, -13.55, s0, s1)
    # The back of the boom: two square beams, between them the field over the engine.
    c = Face(b.back, -9., 3., 4., 6.)
    for s in (4.22, 5.78):
        beam(c, skin, -8.95, 2.95, s, wide=.22, high=.125, paint="Stone", caps=(.13, .30, .70, .87))
    for x0, x1 in ((-8.75, -7.15), (-5.95, -4.0), (-3.9, -1.85)):
        bay(c, skin, c.quad(x0, x1, 4.44, 5.56, .10), .075, .11, ribs=.085)
    for x0, x1 in ((-.65, 1.05), (1.15, 2.92)):
        lay(c, skin, c.quad(x0, x1, 4.44, 5.56, (.0, .18, .0, .18), .008), "Ash", .060, group=("edge", 0, 0))
    c = Face(b.back, 3., 6.4, 4., 6.)
    lay(c, skin, c.quad(4.12, 6.26, 4.04, 5.96, (.45, 0., 0., .45), .010), "Ash", .080, group=("hatch", 1, 0))
    c = Face(b.back, -13.7, -9., 4., 6.)
    hot(c, skin, -11.95, -9.02, -13.55, 4.05, 5.95)
    # Before the windscreen nothing stands up: the pilot looks along it.
    c = Face(b.back, 13., NOSE, 4., 6.)
    lay(c, skin, c.quad(13.05, NOSE, 4.05, 5.95, 0., .010), "Slate", .014, foot=-.02, bevel=.006)
    for half in b.halves:
        g = Face(half, 13., NOSE, 3., 4.)
        lay(g, skin, g.quad(13.05, NOSE, 3.06, 3.95, 0., .010), "Slate", .014, foot=-.02, bevel=.006)
    first._face(skin, b)
    b.close(skin, -13.70, "Seal")
    for half in b.halves:      # (inside, under the foot of the windscreen: see kestrel_square_hull)
        for a0, a1 in ((10.90, 11.95), (11.95, 13.05)):
            q = half.at(np.array((a0, a1, a1, a0)), np.array((2.02, 2.02, 2.98, 2.98)))
            _, n, _, _ = half.frame(np.array([[(a0+a1)/2., 2.5]]))
            q = q-n[0]*.018
            skin.flat("Seal", [(q[0], q[1], q[2]), (q[0], q[2], q[3])], np.tile(-n[0], (2, 1)))


def guns(skin):
    b = GUNS
    b.dark(skin, openings("guns"))
    b.close(skin, -12.30, "Seal")
    b.close(skin, 13.0, "Carbon")
    for half in b.halves:
        out = half is b.starboard
        # The bow of the boom is the heaviest armour she has: one slab in two steps from the collar to the muzzles.
        f = Face(half, 9., 13., 2., 3.)
        o = f.quad(9.04, 12.97, 2.18, 2.95, (0., 0., 0., .0), .010)
        k.relief(f.chart, skin, o, k.terrace(.110, foot=-.03, step=.050, ledge=.07, bevel=.016), "Slate")
        k.flush(f.chart, skin, k.corners(o, .14, f.chart), .110, .012)
        gather(f, skin, inset(o if _area(o) > 0. else o[::-1], .10), .110, "Slate", "hatch", 0, 1)
        beam(f, skin, 9.02, 12.98, 2.07, wide=.16, high=.11, caps=(.06, ))
        g = Face(half, 9., 13., 3., 4.)
        lay(g, skin, g.quad(9.02, 12.97, 3.06, 3.95, 0., .010), "Ash", .075, seams=(.5, ), group=("vent", 0, 1))
        g = Face(half, 9., 13., 1., 2.)
        lay(g, skin, g.quad(9.02, 12.97, 1.10, 1.86, (.0, .30, .0, .0), .012), "Slate", .070)
        f = Face(half, 3., 9., 2., 3.)
        works(f, skin, f.quad(7.25, 8.96, 2.22, 2.95, 0., .012), .060, 11, .17)
        lay(f, skin, f.quad(3.02, 7.15, 2.20, 2.95, (0., .30, .0, 0.), .012), "Slate", .085, seams=(.5, ), group=(("hatch", 0, 1), ("vent", 1, 1)))
        beam(f, skin, 3.02, 8.98, 2.07, wide=.16, high=.11, caps=(.10, .68))
        g = Face(half, 3., 9., 3., 4.)
        lay(g, skin, g.quad(4.55, 8.98, 3.06, 3.95, (.24, 0., 0., .24), .012), "Ash", .075, seams=(.5, ), group=("hatch", 1, 1))
        lay(g, skin, g.quad(3.95, 4.45, 3.06, 3.95, 0., .012), "Ash", .045, screws=False)
        g = Face(half, 3., 9., 1., 2.)
        lay(g, skin, g.quad(3.02, 8.98, 1.08, 1.86, (.0, .25, .0, .0), .012), "Slate", .055, (.60, ))
        f = Face(half, -8., 3., 2., 3.)
        lay(f, skin, f.quad(-7.95, -3.6, 2.24, 2.95, (0., .30, 0., 0.), .012), "Slate", .075, seams=(.52, ), group=(("vent", 1, 1), ("edge", 0, 0)))
        works(f, skin, f.quad(-3.5, -1.6, 2.26, 2.95, 0., .012), .055, 14)
        lay(f, skin, f.quad(-1.5, 2.95, 2.24, 2.95, (0., 0., 0., .30), .012), "Slate", .065, seams=(.5, ), group=("hatch", 1, 1))
        g = Face(half, -8., 3., 3., 4.)
        lay(g, skin, g.quad(-6.02, -.85, 3.06, 3.95, (.24, 0., 0., .24), .012), "Ash", .065, seams=(.5, ), group=("vent", 1, 1))
        lay(g, skin, g.quad(-.70, 2.98, 3.06, 3.95, 0., .012), "Ash", .065, group=("edge", 1, 1))
        lay(g, skin, g.quad(-7.95, -7.12, 3.06, 3.95, 0., .012), "Slate", .045)
        g = Face(half, -8., 3., 1., 2.)
        for x0, x1 in ((-7.95, -2.9), (-2.8, 2.98)):
            lay(g, skin, g.quad(x0, x1, 1.08, 1.90, (.0, .25, .0, .0), .012), "Slate", .055)
        for s0, s1 in ((2.05, 2.95), (3.06, 3.95), (1.10, 1.92)):
            f = Face(half, -12.3, -8., math.floor(s0), math.floor(s0)+1.)
            hot(f, skin, -10.75, -8.02, -12.15, s0, s1)
    c = Face(b.back, 3., 9., 4., 6.)
    for s in (4.20, 5.80):
        beam(c, skin, 4.1, 8.95, s, wide=.20, high=.115, paint="Stone", caps=(.2, .8))
    # Between the beams the feed of the rail guns: coils in a row under straps.
    inner = bay(c, skin, c.quad(4.25, 8.80, 4.42, 5.58, .10), .070, .12)
    for x in np.linspace(4.75, 8.35, 9):
        q = c.q((x, 5.))[0]
        p, n, _, _ = c.chart.frame([q])
        o = p[0]-n[0]*.045
        k.lathe(skin, o-c.y*.27, c.y, [(0., 0.), (.10, 0.), (.115, .015), (.115, .05), (.095, .06), (.095, .48), (.115, .49), (.115, .525), (.10, .54), (0., .54)], "Steel" if int(x*10) % 3 else "Ochre", 20, .4, .3)
    c = Face(b.back, 9., 13., 4., 6.)
    lay(c, skin, c.quad(9.02, 12.95, 4.05, 5.95, (0., .20, .20, 0.), .010), "Ash", .075, seams=(.5, ), group=("hatch", 0, 1))
    c = Face(b.back, -8., 3., 4., 6.)
    for s in (4.22, 5.78):
        beam(c, skin, -7.95, 2.95, s, wide=.22, high=.125, paint="Stone", caps=(.07, .24, .72, .87))
    for x0, x1 in ((-7.8, -7.15), (-5.95, -4.0), (-3.9, -1.85)):
        bay(c, skin, c.quad(x0, x1, 4.44, 5.56, .10), .075, .11, ribs=.085)
    for x0, x1 in ((-.65, 1.05), (1.15, 2.92)):
        lay(c, skin, c.quad(x0, x1, 4.44, 5.56, (.0, .18, .0, .18), .008), "Ash", .060, group=("edge", 0, 0))
    c = Face(b.back, -12.3, -8., 4., 6.)
    hot(c, skin, -10.75, -8.02, -12.15, 4.05, 5.95)
    rails(skin)
    cheeks(skin)


def rails(skin):
    """The block of the rail guns: two milled cheeks and four posts hold the two barrels; between them one sees the coils."""
    y, z = -4.80, .56
    for s in (1., -1.):
        o = np.array((13.70, y+s*.60, z))
        out = [(-1.30, -.27), (.55, -.27), (.86, -.12), (.86, .12), (.55, .27), (-1.30, .27)]
        k.prism(skin, o, X*s, Z, np.array(out)*(s, 1.), .11, "Slate", .014, [(k.rect(*sorted((s*-.62, s*.34)), -.11, .11, .05), "Graphite")])
        k.prism(skin, o+Y*s*.065+X*-.86, X*s, Z, k.rect(-.32, .32, -.20, .20, .06), .06, "Ash", .012)
    for x in (12.98, 13.55, 14.28):
        for h in (.245, -.245):
            k.prism(skin, (x, y, z+h), X, Y, k.rect(-.11, .11, -.58, .58, .03), .07, "Graphite", .010)
    # Two barrels: each slides in its own sleeve, with a buffer beside it that takes the kick; at the end a square brake.
    ahead = first.MUZZLE
    for s, (by, bz) in zip((-1., 1.), first.RAILS):
        o = (12.60, by, bz)
        k.lathe(skin, o, X, [(.150, 0.), (.150, 1.62), (.138, 1.64), (.138, 1.70, "Steel"), (.118, 1.72, "Steel"), (.118, 2.18, "Steel"), (.128, 2.19), (.128, 2.30), (.100, 2.33), (.090, 2.36), (.082, 3.02), (0., 3.02)], "Gun", 40, .5, .2)
        for x in (13.0, 13.62, 14.12):
            k.lathe(skin, (x, by, bz), X, [(.150, 0.), (.166, .006), (.166, .064), (.150, .070)], "Graphite", 40, .6, .2)
        # The jacket on top ends in a slant; the first metre of the barrel is all that stays bare.
        k.prism(skin, (14.10, by, bz+.135), X, Y, k.rect(-.95, .82, -.085, .085, (.0, .06, .06, .0)), .075, "Slate", .012)
        k.prism(skin, (ahead-.21, by, bz), X, Z, [(-.21, -.10), (.16, -.125), (.21, -.09), (.21, .09), (.16, .125), (-.21, .10)], .235, "Slate", .014, [(k.rect(-.115+d, -.055+d, -.075, .075, .012), "Seal") for d in (0., .115)])
        c = k.plane((ahead, by, bz), Y, Z)
        k.relief(c, skin, k.rect(-.085, .085, -.062, .062, .016), k.low(.012, -.002, .004), "Worn", [(k.rect(-.060, .060, -.034, .034, .008), k.sunk(.012, -.08, .004), "Seal")], shade=False)
        k.piston(skin, (13.15, by+s*.205, bz-.10), (14.82, by+s*.175, bz-.10), .040, share=.6)
        for h, r_ in ((.0, .018), (.05, .014)):
            k.hose(skin, [(12.95, by+s*.18, bz+.10+h), (13.6, by+s*.21, bz+.12+h), (14.25, by+s*.20, bz+.08+h), (14.74, by+s*.12, bz+.045+h*.4)], r_, bend=.18)
    k.prism(skin, (14.66, y, z), Y, Z, k.rect(-.42, .42, -.10, .10, .04), .09, "Graphite", .012)


def cheeks(skin):
    """The rotary guns on both flanks: a square housing in two plates on a pylon, a feed box behind."""
    for x, y, z in first.CHEEKS:
        s = -1. if y < -4.8 else 1.
        side = lambda dy: y-s*dy
        k.prism(skin, (x-1.62, side(.02), z), X, Z, [(-1.30, -.10), (-.95, -.23), (.98, -.23), (1.10, -.12), (1.10, .12), (.98, .23), (-.95, .23), (-1.30, .10)], .46, "Slate", .022)
        k.prism(skin, (x-1.55, side(-.22), z), X, Z, k.rect(-.80, .70, -.155, .155, .06), .05, "Ash", .010)
        k.prism(skin, (x-2.95, side(.12), z), X, Z, k.rect(-.42, .30, -.16, .16, .07), .30, "Graphite", .016)
        k.prism(skin, (x-.50, side(.02), z), Y, Z, k.rect(-.185, .185, -.175, .175, .05), .10, "Gun", .012)
        for i in range(5):
            a = i*math.tau/5.
            k.tube(skin, [(x-.50, y+.062*math.cos(a), z+.062*math.sin(a)), (x-.012, y+.062*math.cos(a), z+.062*math.sin(a))], .022, "Gun", 12)
        for dx in (-.30, -.08):
            k.lathe(skin, (x+dx, y, z), X, [(0., 0.), (.095, 0.), (.095, .035), (0., .035)], "Steel", 24)


def yoke(skin, x, wide=.96):
    """A cross member over the whole ship, built up from milled plate: the wide one below, a narrower one on it, feet that grip the beams of the booms."""
    c, g, b = lines(CREW.rows, x), lines(GUNS.rows, x), lines(SPINE.rows, x)
    yc, yg = float(CREW.line(x)), float(GUNS.line(x))
    a, d, e = float(c[7])+.10, float(g[7])+.10, float(b[7])+.17
    top = np.array([(yc+float(c[6])+.10, a-.10), (yc+float(c[6])-.04, a+.05), (yc-float(c[6])+.10, a+.05), (2.24, e), (-2.24, e), (yg+float(g[6])-.10, d+.05), (yg-float(g[6])+.04, d+.05), (yg-float(g[6])-.10, d-.10)])
    low = top[::-1]-np.array((0., .20))
    k.prism(skin, (x, 0., 0.), Y, Z, np.concatenate([top, low]), wide, "Graphite", .026)
    up = np.array([(yc+float(c[6])-.10, a), (yc+float(c[6])-.16, a+.11), (yc-float(c[6])+.14, a+.11), (2.20, e+.065), (-2.20, e+.065), (yg+float(g[6])-.14, d+.11), (yg-float(g[6])+.16, d+.11), (yg-float(g[6])+.10, d)])
    k.prism(skin, (x, 0., 0.), Y, Z, np.concatenate([up, up[::-1]-np.array((0., .16))]), wide*.60, "Stone", .022)
    # Bolts where it changes direction: that is where the load is.
    for i, j, f in ((2, 3, .10), (2, 3, .90), (4, 5, .10), (4, 5, .90), (3, 4, .04), (3, 4, .96)):
        p = top[i]+(top[j]-top[i])*f
        way = k.unit(np.array((0., *(top[j]-top[i]))))
        plane = k.plane((x, *p), X, -way if np.cross(X, -way)[2] > 0. else way)
        k.bolts(plane, skin, [(q, 0.) for q in (-.39, .39)], 0., .022)


def spine(skin):
    b = SPINE
    q = first.LOCK[2]/2.70
    n0, n1 = first.SLOT
    b.dark(skin, ((first.LOCK[0], first.LOCK[1], 0., q), (n0, n1, 4.10, 5.)))
    for at in b.halves:
        at.lay(skin, n0, n1, 4., 4.10, "Slate")
    p = b.back.at(np.array((n1, n1, n0, n0)), np.array((4.10, 5.90, 5.90, 4.10)))
    first._pit(skin, p[[1, 2, 3, 0]], X+Z, .40, slats=15, lean=0.)
    c = Face(b.back, -8., 5.4, 4., 6.)
    # The deck: slabs on both sides of a trench, each in two heights.
    bays = [(first.YOKES[0]+.52, first.YOKES[1]-.52), (first.YOKES[1]+.52, first.YOKES[2]-.52), (first.YOKES[2]+.52, 5.40)]
    flat = k.plane((0., 0., 2.965), X, Y)
    for s in (1., -1.):
        for i, (x0, x1) in enumerate(bays):
            m = x1-x0
            out = k.rect(x0, x1, *sorted((s*.80, s*2.18)), .0)
            k.relief(flat, skin, out, k.terrace(.125, foot=-.04, step=.06, ledge=.07, bevel=.016), "Ash")
            if m > 2.5:
                inner = k.rect(x0+.16, x0+.16+m*.56, *sorted((s*.98, s*2.02)), (.22, 0., .22, 0.) if s > 0 else (0., .22, 0., .22))
                k.relief(flat, skin, inner, k.slab(.185, foot=.10, gap=0., bevel=.014, wide=.03), "Ash")
                k.field(flat, skin, inner, [((x0+.16+m*.28, 0.), (0., 1.))], "Ash", high=.185, margin=.05)
                grate = k.rect(x0+.28+m*.56, x1-.16, *sorted((s*.98, s*2.02)), .08)
                k.relief(flat, skin, grate, k.low(.160, .10, .012), "Graphite", [(k.rect(x0+.36+m*.56, x1-.24, *sorted((s*1.06, s*1.94)), .04), k.sunk(.160, .075, .006), "Seal")])
                k.ribbed(k.plane((0., 0., 2.965+.11), X, Y), skin, x0+.38+m*.56, x1-.26, *sorted((s*1.08, s*1.92)), "Gun", pitch=.085, high=.035, foot=-.04)
    # In the trench: two pipes, the cables, a pump in every bay.
    for x0, x1 in bays:
        for v, r, tone in ((-.52, .060, "Steel"), (-.36, .035, "Slate"), (.50, .045, "Slate")):
            k.tube(skin, [(x0-.10, v, 2.965+.10), (x1+.10, v, 2.965+.10)], r, tone, 18, .4, .4)
            for x in np.arange(x0+.25, x1-.1, .75):
                k.bar(flat, skin, [(x, v-r-.03), (x, v+r+.03)], [(-.018, -.01), (.018, -.01), (.018, .10+r+.008), (-.018, .10+r+.008)], "Gun", rub=.5)
        for v in np.linspace(-.18, .20, 6):
            k.tube(skin, [(x0-.10, v, 2.965+.022), (x1+.10, v, 2.965+.022)], .020, "Seal", 10, .1, .5)
        if x1-x0 > 2.5:
            m = (x0+x1)/2.
            k.prism(skin, (m, .10, 2.965+.10), X, Y, k.rect(-.34, .34, -.22, .22, .06), .16, "Slate", .014)
            k.lathe(skin, (m-.10, .10, 2.965+.17), Z, [(.15, 0.), (.15, .035), (.135, .05), (.08, .05), (.075, .07), (0., .07)], "Steel", 28)
    # The slopes beside the deck, between the yokes: one slab in each, a pipe along its foot. Behind the last yoke the back falls
    # to the stern under two great plates and the radiators of the plant.
    for half in b.halves:
        g = Face(half, -8., 5.4, 3., 4.)
        for i, (x0, x1) in enumerate(bays):
            lay(g, skin, g.quad(x0+.04, min(x1, 5.36)-.04, 3.12, 3.94, (0., .16, 0., .16) if i != 1 else (.16, 0., .16, 0.), .010), "Ash", .055, group=("edge" if i else "vent", 0, 1))
        g = Face(half, -8., 5.4, 3., 4.)
        lay(g, skin, g.quad(-7.96, first.YOKES[0]-.54, 3.10, 3.94, 0., .010), "Ash", .055)
        g = Face(half, -12.3, -8., 3., 4.)
        lay(g, skin, g.quad(-12.2, -8.05, 3.08, 3.94, (0., 0., .3, 0.), .010), "Slate", .055, seams=(.4, ))
    g = Face(b.back, -8., 5.4, 4., 6.)
    lay(g, skin, g.quad(-7.96, first.YOKES[0]-.54, 4.05, 5.95, 0., .010), "Ash", .060)
    g = Face(b.back, -12.3, -8., 4., 6.)
    for s0, s1, side in ((4.05, 4.70, 0), (5.30, 5.95, 1)):
        lay(g, skin, g.quad(-12.18, -8.05, s0, s1, ((0., 0., .30, 0.), (0., .30, 0., 0.))[side], .010), "Slate", .070, seams=(.55, ), group=("hatch", 1, side))
    for x0, x1 in ((-12.15, -10.20), (-10.10, -8.10)):
        bay(g, skin, g.quad(x0, x1, 4.74, 5.26, .08, .008), .050, .09, ribs=.10)
    # The wedge: heavy glacis plates, the port two thirds higher than the rest, with the sensors' bay beside them.
    c = Face(b.back, 5.4, 10.2, 4., 6.)
    b0, b1, s0, s1 = 8.05, 9.45, 5.46, 5.84
    lay(c, skin, c.quad(n1, 8.0, 4.03, 5.34, (0., 0., .0, .30), .012), "Ash", .080, group=(("hatch", 1, 1), ("edge", 1, 0)))
    lay(c, skin, c.quad(8.0, 10.17, 4.03, 5.34, (0., .30, .0, .0), .012), "Ash", .080, seams=(.4, ), group=("vent", 0, 0))
    lay(c, skin, c.quad(n1, b0-.04, 5.38, 5.97, 0., .010), "Ash", .060)
    inner = bay(c, skin, c.quad(b0, b1, 5.38, 5.97, .06), .060, .16)
    m = inner.mean(0)
    k.relief(c.chart, skin, k.rect(m[0]-.40, m[0]+.12, m[1]-.17, m[1]+.17, .05), k.low(.050, -.10, .012), "Graphite", [(k.rect(m[0]-.33, m[0]+.05, m[1]-.11, m[1]+.11, .03), k.sunk(.050, .036, .004), "Optic")], shade=False)
    for v in (-.12, .10):
        k.block(c.chart, skin, (m[0]+.36, m[1]+v), (.24, .15), "Slate", foot=-.10, top=.02, cut=.02, bevel=.008)
    lay(c, skin, c.quad(b1+.04, 10.17, 5.38, 5.97, 0., .010), "Ash", .060)
    for half in b.halves:
        g = Face(half, 5.4, 10.2, 3., 4.)
        lay(g, skin, g.quad(5.45, 10.17, 3.06, 3.95, (0., .2, 0., 0.), .012), "Ash", .065, seams=(.5, ), group=("edge", 0, 0))
        g = Face(half, 5.4, 10.2, 2., 3.)
        lay(g, skin, g.quad(5.45, 10.17, 2.10, 2.95, 0., .012), "Slate", .045, (.5, ))
        # Between the back and the booms a shelf, so that nothing gapes; on it run the lines of the booms.
        body, side, a1, dz = (CREW, 1., 3., -.22) if half is b.port else (GUNS, -1., 5.2, -.16)
        for x0, x1 in ((-8., -3.9), (-3.9, 1.05), (1.05, a1)):
            pts = []
            for x_, near in ((x0, True), (x1, True), (x1, False), (x0, False)):
                r = lines(body.rows, x_)
                z_ = min(float(r[7]), 2.96)+dz
                pts.append((x_, side*2.30 if near else float(body.line(x_))-side*(float(r[6])-.25), z_))
            first.slab(skin, pts, "Graphite", Z, gap=.004, edge=.010, deep=.05)
    b.close(skin, 10.20, "Seal")
    front(skin)
    first._stern(skin, b)


def front(skin):
    """The blunt end of the wedge: a square lip, and in it upright blades that lean outwards."""
    b = SPINE
    r = b.rows[-1]
    c = k.plane((10.20, 0., 0.), Y, Z)
    out = np.array([(-r[1], r[2]), (r[1], r[2]), (r[3], (r[4]+r[6])/2.), (r[7], r[8]), (-r[7], r[8]), (-r[3], (r[4]+r[6])/2.)])
    k.relief(c, skin, inset(out, -.03), [k.Ring(0., -.20, dirt=1.), k.Ring(0., .05, rub=.8), k.Ring(.016, .066, rub=1.)], "Stone", [(inset(out, .055), k.sunk(.066, -.16, .006), "Seal")])
    low, top = out[:, 1].min(), out[:, 1].max()
    half = out[out[:, 0] > 0.]
    half = half[np.argsort(half[:, 1])]
    for i in range(6):
        z = low+(top-low)*(i+.5)/6.
        w = min(float(np.interp(z+d, half[:, 1], half[:, 0])) for d in (-.03, .03))-.09
        k.prism(skin, (10.15, 0., z), X, Y, k.rect(-.07, .07, -w, w, .01), .018, "Slate", .004)
    for y in (-.62, 0., .62):
        k.prism(skin, (10.16, y, (low+top)/2.), X, Z, k.rect(-.09, .05, low-(low+top)/2.+.06, top-(low+top)/2.-.06, .02), .05, "Graphite", .008)


def belly(skin):
    """Under her: big flat doors and plates of unequal size, some flush; over the wells the doors of the legs."""
    for body, runs in ((CREW, ((-13.7, -9.), (-9., 3.), (3., 6.4), (6.4, 9.5), (9.5, 11.), (11., 13.), (13., NOSE))), (GUNS, ((-12.3, -8.), (-8., 3.), (3., 9.), (9., 13.))), (SPINE, ((-12.3, -8.), (-8., 5.4), (5.4, 10.2)))):
        legs = [x for x, y in first.GEAR if abs(float(body.line(x))-y) < .5] if body is not SPINE else [4.15]
        for a, b in runs:
            f = Face(body.under, a, b, -1., 1.)
            at = [a]
            for x in sorted(legs):
                if a < x < b:
                    at += [max(a, x-1.02), min(b, x+1.02)]
            at.append(b)
            for x0, x1 in zip(at[:-1], at[1:]):
                if x1-x0 < .12 or any(x0 < x < x1 for x in legs):
                    continue
                n = max(1, round((x1-x0)/2.6))
                for i in range(n):
                    u0, u1 = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n
                    kind = (i+int(abs(x0)*3)) % 3 if u1-u0 > 1. else 0
                    if kind == 0:
                        lay(f, skin, f.quad(u0, u1, -.94, .94, .0, .012), "Skid", .030, group=("hatch", 1, 1) if n > 1 and i % 2 else ())
                    elif kind == 1:
                        for s0, s1 in ((-.94, -.03), (.03, .94)):
                            lay(f, skin, f.quad(u0, u1, s0, s1, .0, .012), "Skid", .060, group=("edge", 0, 0) if s0 > 0. and i % 2 == 0 else ())
                    else:
                        lay(f, skin, f.quad(u0, u1, -.94, .30, (0., .2, 0., 0.), .012), "Skid", .045, group=("vent" if body is GUNS else "hatch", 0, 0))
                        bay(f, skin, f.quad(u0+.05, u1-.05, .38, .92, .05), .035, .09, ribs=.09)
    for x, y in first.GEAR:
        well(skin, CREW if y > 0. else GUNS, x)
    for half in SPINE.halves:
        q = first.LOCK[2]/2.70
        half.lay(skin, first.LOCK[0], first.LOCK[1], q, 1., "Skid")
    g = Face(SPINE.under, -8., 5.4, -1., 1.)
    for half in SPINE.halves:
        for x0, x1 in ((-12.3, -8.), (-8., 5.4), (5.4, 10.2)):
            f = Face(half, x0, x1, 1., 2.)
            n = max(1, round((x1-x0)/3.2))
            for i in range(n):
                u0, u1 = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n
                lay(f, skin, f.quad(u0, u1, 1.06, 1.94, (0., .2, 0., .2), .015), "Slate", .050, (.5, ))
    turret(skin)


def well(skin, body, x):
    """Where a leg goes in: a square frame, its floor in the shadow between ribs, a milled collar round the leg. Before and behind it a slab with
    what the crew needs beside the wheel."""
    a, b = next((r0, r1) for r0, r1 in zip(body.rows[:-1, 0], body.rows[1:, 0]) if r0 <= x < r1)
    f = Face(body.under, a, b, -1., 1.)
    m = f.q((x, 0.))[0]
    wide = np.ptp(f.q((x, -1.), (x, 1.))[:, 1])/2.
    half = min(.62, wide-.07)
    k.relief(f.chart, skin, k.rect(m[0]-.80, m[0]+.62, m[1]-half, m[1]+half, .10), k.terrace(.085, foot=-.03, step=.045, ledge=.05, bevel=.012), "Slate",
             [(k.rect(m[0]-.66, m[0]+.48, m[1]-half+.13, m[1]+half-.13, .05), k.sunk(.085, .004, .006), "Seal")])
    v = half-.15
    for u in (-.56, -.38, .38):
        k.bar(f.chart, skin, [(m[0]+u, m[1]-v), (m[0]+u, m[1]+v)], k.shaped(.045, .0, .040, .008), "Graphite", rub=.4, dirt=.4)
    k.relief(f.chart, skin, k.rect(m[0]-.235, m[0]+.235, m[1]-.225, m[1]+.225, .07), k.low(.050, .0, .010), "Gun", [(k.rect(m[0]-.165, m[0]+.165, m[1]-.158, m[1]+.158, .06), k.sunk(.050, .006, .004), "Seal")], shade=False)
    k.bolts(f.chart, skin, [(m[0]+u, m[1]+w) for u in (-.198, 0., .198) for w in (-.190, .190)], .050, .012)
    k.flush(f.chart, skin, [(m[0]+u, m[1]+s*(half-.095)) for u in (-.60, -.09, .42) for s in (-1., 1.)], .085, .011, "Steel")
    for s in (-1., 1.):      # (hoses from the frame to the collar)
        k.hose(skin, k.route(f.chart, [(m[0]-.60, m[1]+s*v*.55, .030), (m[0]-.45, m[1]+s*v*.55, .062), (m[0]-.33, m[1]+s*.10, .062), (m[0]-.22, m[1]+s*.10, .035)], .06), .014)
    if x+1.02 < b:
        lay(f, skin, k.rect(m[0]+.65, m[0]+1.01, m[1]-wide*.94, m[1]+wide*.94), "Skid", .045)


def turret(skin):
    """The collar the turret hangs in: eight sides, two steps, bolts."""
    x, y, z = first.TURRET
    ring = lambda r: np.column_stack((r*np.cos((np.arange(8)+.5)*math.tau/8), r*np.sin((np.arange(8)+.5)*math.tau/8)))
    k.prism(skin, (x, y, -.20), X, Y, ring(.74), .24, "Slate", .020)
    k.prism(skin, (x, y, (z-.32)/2.), X, Y, ring(.62), abs(z)-.32+.004, "Graphite", .010)
    c = k.plane((x, y, -.32), X, -Y)
    k.bolts(c, skin, ring(.68), 0., .016)


def vane(skin, blade, tip, *, heavy=.06):
    """A wing: a wedge of armour in front in short blocks, a flat middle in big plates with one ribbed field, a hinged surface behind."""
    blade.dark(skin)
    a, b = blade.FOLD
    root, top = .5, blade.tip
    u = [root, *(t for t in blade.span[1:-1] if root < t < top), top]
    for at, over in ((blade.over, True), (blade.beneath, False)):
        tone = "Ash" if over else "Skid"
        for n, (u0, u1) in enumerate(zip(u[:-1], u[1:])):
            long = u1-u0
            f = Face(at, 0., a, u0, u1)
            m = max(1, round(long/1.7))
            for i in range(m):
                v0, v1 = u0+long*i/m, u0+long*(i+1)/m
                lay(f, skin, f.quad(.02, a, v0, v1, 0., .010), "Stone", heavy*.55, bevel=.010)
            f = Face(at, a, b, u0, u1)
            # In front one long pale shell, behind it what serves the flaps: dark, with ribs over the pump, and all the small things.
            m = a+(b-a)*.56
            if long > 1.2:
                lay(f, skin, f.quad(a, m, u0, u1, 0., .012), tone, heavy, seams=(.62, ) if long > 2.5 else (), group=("edge", 0, 0) if long > 2.5 else ())
            else:
                lay(f, skin, f.quad(a, m, u0, u1, 0., .012), tone, heavy)
            back = "Slate" if over else "Skid"
            if long > 2.5:
                w = .56 if n == 0 else .50
                lay(f, skin, f.quad(m, b, u0, u0+long*w, (0., 0., .16, 0.), .012), back, heavy*.6)
                bay(f, skin, f.quad(m+.01, b, u0+long*w+.05, u1-.05, .08), heavy*.75, .075, ribs=.11, along=True)
            else:
                lay(f, skin, f.quad(m, b, u0, u1, (0., 0., .16, 0.), .012), back, heavy*.6)
            # The surface that moves: thinner, a real slot before it, hinges in fairings below.
            f = Face(at, b, 1., u0, u1)
            m = 2 if long > 4. else 1
            for i in range(m):
                v0, v1 = u0+long*i/m, u0+long*(i+1)/m
                lay(f, skin, f.quad(b+.035, .992, v0, v1, (0., .10, .10, 0.), .020), "Slate" if over else "Graphite", heavy*.45, (-.5, ) if v1-v0 > 2.4 else (), bevel=.008)
                if not over:
                    for t in (.22, .78):
                        q = f.q((b+.03, v0+(v1-v0)*t), (b+.18, v0+(v1-v0)*t))
                        k.bar(f.chart, skin, q, k.rail(.10, .11, cut=.02, flange=.03, step=.03), "Gun", fine=9., rub=.6)
                        g = Face(at, a, b, u0, u1)
                        q = g.q((b-.14, v0+(v1-v0)*t), (b-.01, v0+(v1-v0)*t))
                        k.bar(g.chart, skin, q, k.rail(.14, .14, cut=.03, flange=.04, step=.04), "Slate", fine=9., rub=.6, taper=(.25, 0.))
    blade.shut(skin)
    first._front(skin, blade, "Stone")
    if tip is not None:
        tip.dark(skin)
        a, b = tip.FOLD
        for at in tip.faces:
            for f0, f1, h in ((.0, a, .022), (a, b, .035), (b, .995, .022)):
                f = Face(at, f0, f1, 0., tip.tip)
                lay(f, skin, f.quad(f0, f1, .0, tip.tip-.26, 0., .008), "Slate", h, bevel=.008)
                lay(f, skin, f.quad(f0, f1, tip.tip-.26, tip.tip, 0., .008), "Ochre", h, bevel=.008, screws=False)
        tip.shut(skin)
        first._front(skin, tip, "Slate")


def canopy_frame():
    """Machined frames, square as she is: under each a flange with bolts, on it the beam. Before the pilot only what holds the panes, slim and deep."""
    skin = k.Plating(5)
    for x, wide, high, dx in ((GLASS[0], .17, .085, .06), (GLASS[1], .115, .070, 0.), (GLASS[3], .13, .040, .03)):
        for surface, at, s0, s1 in ((CREW.port, -1., 3., 4.), (CREW.starboard, -1., 3., 4.), (CREW.back, 1., 4., 6.)):
            i = max(j for j, g in enumerate(GLASS) if g <= x+1.e-6) if x < GLASS[-1] else len(GLASS)-2
            f = Face(surface, GLASS[i], GLASS[i+1] if i+1 < len(GLASS) else x, s0, s1)
            x_ = x+dx if x < GLASS[-1] else x-dx
            line = f.q((x_, s0+.01), (x_, s1-.01))
            k.bar(f.chart, skin, line, k.rail(wide, high, cut=.014, flange=.022, step=.020), "Graphite", fine=9., rub=.7)
            way = line[1]-line[0]
            n = max(2, int(np.linalg.norm(way)/.22))
            side = k.unit(np.array((-way[1], way[0])))
            k.bolts(f.chart, skin, [line[0]+way*(j+.5)/n+side*sign*(wide/2.+.010) for j in range(n) for sign in (-1., 1.)], .020, .0065)
            if x < GLASS[-1]:
                for t in (0., 1.):      # a gusset in each corner
                    q = line[0]+way*(t+(.5-t)*2.*.075/np.linalg.norm(way))
                    k.block(f.chart, skin, q, (wide+.07, .13), "Slate", foot=0., top=high+.012, cut=.030, bevel=.008)
    for half in CREW.halves:
        for a0, a1 in zip(GLASS[:-1], GLASS[1:]):
            f = Face(half, a0, a1, 3., 4.)
            # The sill stands outside of the glass, below the pilot's line of sight.
            g = Face(half, a0, a1, 2., 3.)
            k.bar(g.chart, skin, g.q((a0, 2.965), (a1, 2.965)), k.rail(.12, .075, cut=.014, flange=.012, step=.020), "Graphite", fine=9., rub=.7)
            wide, high = (.028, .060) if a0 >= GLASS[2] else (.055, .055)
            k.bar(f.chart, skin, f.q((a0, 3.985), (a1, 3.985)), k.shaped(wide, -.02, high, .006), "Graphite", fine=9., rub=.6)
    return skin


def fin(skin, blade, foot):
    """A fin that turns as a whole: a plinth bolted to the hull, a hub in it, the blade with a rudder cut into its rear edge and a pod across its tip."""
    blade.dark(skin)
    a, b = blade.FOLD
    n = float(blade.tip)
    top = n-.10
    for at in blade.faces:
        front, mid, rear = Face(at, 0., a, 0., n), Face(at, a, b, 0., n), Face(at, b, 1., 0., n)
        lay(front, skin, front.quad(.03, a, .16, top, 0., .008), "Stone", .030, bevel=.010)
        lay(mid, skin, mid.quad(a, b, .62, top-.55, (.20, 0., 0., .20), .010), "Ash", .052, group=("vent", 1, 0, .8))
        lay(mid, skin, mid.quad(a, b, top-.50, top, 0., .010), "Ash", .036, screws=False)
        lay(mid, skin, mid.quad(a, b, .10, .56, 0., .010), "Ash", .036)
        # The rudder: shorter than the blade, a real slot all round it, two hinges.
        lay(rear, skin, rear.quad(b, .99, top-.50, top, 0., .008), "Slate", .024, screws=False)
        lay(rear, skin, rear.quad(b, .99, .10, .56, 0., .008), "Slate", .024, screws=False)
        r_ = rear.quad(b+.045, .985, .64, top-.58, (0., .12, .12, 0.), .010)
        lay(rear, skin, r_, "Slate", .034, bevel=.008)
        u = (.64+top-.58)/2.
        g = rear.q((b+.075, u-.2), (b+.075, u+.2), (.95, u-.2), (.95, u+.2))
        k.ribbed(rear.chart, skin, g[2:, 0].max(), g[:2, 0].min(), *sorted((g[0, 1], g[1, 1])), "Stone", pitch=.08, high=.050, foot=.02)
        for u in (.95, top-.95):
            q = mid.q((b-.09, u), (b-.005, u))
            k.bar(mid.chart, skin, q, k.rail(.13, .095, cut=.02, flange=.025, step=.03), "Gun", fine=9., rub=.7, taper=(.12, 0.))
        q = mid.q((a+.02, .60), (b-.02, .60))
        k.bar(mid.chart, skin, q, k.shaped(.05, -.01, .062, .010), "Ochre", fine=9., rub=.7)
    blade.shut(skin)
    first._front(skin, blade, "Slate")
    # Hub and plinth, in the axes of the blade.
    lead, trail = blade.at(0., 0., 1.), blade.at(1., 0., 1.)
    tl, tt = blade.at(0., n, 1.), blade.at(1., n, 1.)
    across_ = k.unit(blade.normal(np.array(0.)))
    up = k.unit((tl+tt)/2.-(lead+trail)/2.-X*(((tl+tt)/2.-(lead+trail)/2.)@X))
    chord = float((lead-trail)@X)
    m = (lead+trail)/2.
    for wide, low, high, shrink, tone in ((.86, -.45, .10, .02, "Slate"), (.60, .02, .24, .10, "Stone")):
        half = chord*(.5-shrink)
        k.prism(skin, m, X, up, [(-half, low), (half+.25, low), (half+.25, min(high, .04)), (half-.35, high), (-half+.20, high), (-half, high-.12)], wide, tone, .020)
    hub = m-X*chord*.06+up*.30
    k.lathe(skin, hub-across_*.40, across_, [(0., 0.), (.17, 0.), (.20, .02), (.20, .10), (.25, .11), (.25, .69), (.20, .70), (.20, .78), (.17, .80), (0., .80)], "Gun", 36, .6, .3)
    for s in (1., -1.):
        c = k.plane(hub+across_*s*.40, X, np.cross(across_*s, X))
        k.bolts(c, skin, [(.12*math.cos(q), .12*math.sin(q)) for q in np.arange(6)*math.tau/6.], 0., .014)
        k.piston(skin, m-X*chord*.40+up*.10+across_*s*.26, hub-X*.30+up*.24+across_*s*.20, .045)
    # The tip carries a square pod: aerials in it, a lamp at its end.
    long, tip = float((tl-tt)@X), (tl+tt)/2.
    k.prism(skin, tip+up*.02, X, up, [(-long/2.-.22, -.07), (long/2.-.05, -.07), (long/2.+.18, .0), (long/2.+.10, .09), (-long/2.-.10, .09), (-long/2.-.22, .03)], .26, "Slate", .016)
    k.prism(skin, tip+up*.13-X*.05, X, up, k.rect(-long*.34, long*.30, -.05, .03, (.0, .0, .03, .03)), .11, "Ochre", .008)
    k.prism(skin, tip+up*.01-X*(long/2.+.235), Y, Z, k.rect(-.07, .07, -.03, .03, .01), .03, foot, .004)


def blades(skin):
    vane(skin, first.WING_P, first.PLATE_P)
    vane(skin, first.WING_S, first.PLATE_S)
    fin(skin, first.TAIL, "Port")
    fin(skin, first.AERIAL, "Stbd")
    # Under the long wing a store as square as the ship, on a pylon.
    for x, long, w, h, tone in ((-1.9, 3.6, .72, .60, "Slate"), (-4.15, .8, .52, .44, "Graphite"), (.28, .64, .52, .44, "Graphite")):
        k.prism(skin, (x, -9.80, .30), Y, Z, k.rect(-w/2., w/2., -h/2., h/2., .10), long, tone, .03)
    k.prism(skin, (-1.9, -9.80, .74), X, Z, [(-1.4, -.18), (1.1, -.18), (.8, .20), (-1.2, .20)], .16, "Graphite", .012)


class Sheet:
    """Four corners in space as a surface of its own, for plates on what is not a body: (0, 0), (1, 0), (1, 1), (0, 1). out: about where outwards is."""

    def __init__(self, a, b, c, d, out):
        self.p, self.out = np.array((a, b, c, d), float), k.unit(out)

    def at(self, u, v):
        u, v = (np.asarray(w, float)[..., None] for w in (u, v))
        a, b, c, d = self.p
        return a*(1.-u)*(1.-v)+b*u*(1.-v)+c*u*v+d*(1.-u)*v

    def frame(self, q):
        return self.at(np.asarray(q)[:, 0], np.asarray(q)[:, 1]), np.tile(self.out, (len(q), 1)), None, None


def mouths(skin):
    """The intakes: raked boxes on the outer flanks. A lip as thick as a fist, plates of armour outside, in the throat blades that keep stones out."""
    old = Skin()
    first._mouths(old)
    skin.add(old)
    for body, side, x1, x0 in ((CREW, 1., 5.2, -1.6), (GUNS, -1., 7.0, -.6)):
        def ring(x, rake=0.):
            hull = float(body.line(x))+side*float(np.interp(x, body.rows[:, 0], body.rows[:, 3]))
            s = np.clip((x-x0)/(x1-x0), 0., 1.)
            y0, y1, z0, z1 = -.10, .06+.66*s, .66-.16*s, .80+.74*s
            p = np.array([(y0, z0), (y1, z0+.06), (y1, z1-.16), (y1-.18, z1), (y0, z1)])
            return np.column_stack((x-rake*(z1-p[:, 1])*.75-rake*(p[:, 0]-y0)*.30, hull+side*p[:, 0], p[:, 1]))
        aft, mid, lip = ring(x0), ring(x1-1.6), ring(x1, 1.)
        for i, way, high in ((0, -Z, .035), (1, Y*side, .055), (2, Y*side+Z, .045), (3, Z, .055)):
            f = Face(Sheet(mid[i], lip[i], lip[i+1], mid[i+1], way), 0., 1., 0., 1.)
            lay(f, skin, f.quad(.02, .84, .06, .94, 0., .008), "Ash" if i == 3 else "Slate", high, screws=i in (1, 3))
            lay(f, skin, f.quad(.86, .995, .0, 1., 0., .004), "Stone", high+.022, foot=-.05, bevel=.016, screws=False)
            f = Face(Sheet(aft[i], mid[i], mid[i+1], aft[i+1], way), 0., 1., 0., 1.)
            if i in (1, 3):
                lay(f, skin, f.quad(.30, .985, .08, .92, 0., .010), "Slate", high*.8, bevel=.008)
        # Upright blades in the mouth, one behind the other's shoulder.
        a, b = ring(x1-.75), ring(x1-1.05)
        for s in (.24, .48, .72):
            low = a[0]+(a[1]-a[0])*s
            top = a[4]+(a[3]-a[4])*s
            m = (low+top)/2.
            k.prism(skin, m, X, Z, k.rect(-.34, .16, -(top[2]-low[2])/2.+.05, (top[2]-low[2])/2.-.05, .02), .022, "Graphite", .006)


LAMPS = {"Lamp", "Port", "Stbd", "Drive", "Amber", "Rose", "Cool", "Lock"}


class Outside(k.Plating):
    """Her outer paints have names of their own: they read the wear in the vertex colours, which rooms and cockpit do not have."""

    def add_to(self, doc, name, palette, prefix="TYA_"):
        # (The lamps keep the yard's names: one material for all of them, and a mesh may not have more than 64.)
        lamps = k.Plating()
        for paint in LAMPS & set(self.p):
            for part, own in ((self.p, lamps.p), (self.n, lamps.n), (self.c, lamps.c)):
                own[paint] = part.pop(paint)
        if lamps.p:
            lamps.add_to(doc, name+"_lamps", palette)
        return super().add_to(doc, name, palette, prefix)


def outside():
    skin = Outside(11)
    spine(skin)
    for x in first.YOKES:
        yoke(skin, x)
    crew(skin)
    guns(skin)
    blades(skin)
    mouths(skin)
    belly(skin)
    for x, centre, r in first.NOZZLES.values():
        engine(skin, x, centre)
    return skin


if __name__ == "__main__":
    print(outside().count(), "triangles")
