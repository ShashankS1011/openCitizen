"""A side wall as a house would have it: upright bays by use, set in a second skin so that every window lies in a real recess.

Each bay runs through all floors and keeps its use: living rooms, bedrooms, baths, a stair with its windows at the half landings, a shaft.
The order of the bays is a plan with a middle stair and mirrored flats, never one window repeated. The skin follows the wall's own floors,
is broken wherever a door, a lamp or an old window stands, and carries dirt where the rain takes it: under sills, at the foot, below the eaves.
"""
from __future__ import annotations

import math
from random import Random

import numpy as np

from . import BRONZE, CELL, CHALK, CONCRETE, GLASS, IRON, LEAF, LIMESTONE, LIT, PAINTED, PANEL, PLASTER, RECESS, SAND, SLATE, SPLIT, TEAK, TEAL, TITAN, TRIM, Pen, bush, hood, plinth

PALE = 15                                               # terrazzo: the nearest to a pale cast stone
SKIN = .19                                              # how far the new skin stands before the old wall
JOINT = .022


class Dirt:
    """Where water leaves its marks, as a function of the place: kit.export writes it into the green vertex channel, which the materials read as grime."""

    def __init__(self, side): self.s, self.runs = side, []

    def add(self, u0, u1, top, length, strength): self.runs.append((u0, u1, top, length, strength))

    def at(self, x, y, z):
        u, best = self.s.along(x, y), 0.
        for a, b, top, length, k in self.runs:
            if a-.004 <= u <= b+.004:
                f = (top-z)/length
                if -.004 <= f < 1: best = max(best, k*(1-max(f, 0.))**1.3)
        return best


def skin(q, dirt, a, b, w, h0, h1, holes, mat, rnd, foot=False, eaves=False, joint=JOINT):
    """One bay of one floor: a sheet with its openings cut out. Vertices stand where the dirt begins and ends."""
    a, b, h0, h1 = a+joint, b-joint, h0+joint, h1-joint; f = w+SKIN; us, hs = {a, b}, {h0, h1}
    for x0, x1, z0, z1 in holes:
        us |= {x0, x1}; hs |= {z0, z1}; run = min(z0-h0, rnd.uniform(.9, 1.9))
        if run > .3:                                    # two streaks from the ends of the sill, a paler veil between them
            for x, k in ((x0, rnd.uniform(.75, 1.)), (x1, rnd.uniform(.6, 1.))): dirt.add(x-.05, x+.05, z0, run*rnd.uniform(.8, 1.), k); us |= {x-.16, x-.05, x+.05, x+.16}
            dirt.add(x0, x1, z0, run*.55, .42); hs |= {z0-run*.3, z0-run*.65, z0-run}
    if foot: dirt.add(a, b, h0+.01, 1., 0.); hs |= {h0+.45}
    if eaves: dirt.add(a, b, h1, .8, .55); hs |= {h1-.3, h1-.8}
    us = sorted(x for x in us if a-1e-6 <= x <= b+1e-6); hs = sorted(z for z in hs if h0-1e-6 <= z <= h1+1e-6)
    us = [x for i, x in enumerate(us) if not i or x-us[i-1] > 1e-4]; hs = [z for i, z in enumerate(hs) if not i or z-hs[i-1] > 1e-4]
    for i in range(len(us)-1):
        for j in range(len(hs)-1):
            x, z = (us[i]+us[i+1])/2, (hs[j]+hs[j+1])/2
            if not any(x0 < x < x1 and z0 < z < z1 for x0, x1, z0, z1 in holes): q.pane(us[i], us[i+1], f, hs[j], hs[j+1], mat)
    P = q.p; F = lambda *p: q.m.face([P(*v) for v in p], mat)
    F((a, w, h1), (a, f, h1), (b, f, h1), (b, w, h1)); F((a, w, h0), (b, w, h0), (b, f, h0), (a, f, h0)); F((a, w, h0), (a, f, h0), (a, f, h1), (a, w, h1)); F((b, w, h0), (b, w, h1), (b, f, h1), (b, f, h0))
    for x0, x1, z0, z1 in holes:                        # the reveals: they face into the opening
        F((x0, f, z1), (x0, w, z1), (x1, w, z1), (x1, f, z1)); F((x0, f, z0), (x1, f, z0), (x1, w, z0), (x0, w, z0))
        F((x0, f, z0), (x0, w, z0), (x0, w, z1), (x0, f, z1)); F((x1, f, z0), (x1, f, z1), (x1, w, z1), (x1, w, z0))


def sash(q, x0, x1, w, z0, z1, posts, bars, mat, pane):
    """The window itself, at the back of the recess."""
    t = .055; q.pane(x0, x1, w+.025, z0, z1, pane)
    for a, b, c, d in ((x0, x1, z1-t, z1), (x0, x1, z0, z0+t), (x0, x0+t, z0+t, z1-t), (x1-t, x1, z0+t, z1-t)): q.box(a, b, w+.025, w+.08, c, d, mat)
    for x in posts: q.box(x-.026, x+.026, w+.025, w+.085, z0+t, z1-t, mat)
    for z in bars: q.box(x0+t, x1-t, w+.025, w+.07, z-.02, z+.02, mat)


def sill(q, x0, x1, w, z, mat, out=.055): q.box(x0-.09, x1+.09, w+.02, w+SKIN+out, z-.075, z, mat)


def blind(q, x0, x1, w, z0, z1, down, mat):
    n = int((z1-z0-.08)*down/.115)
    for i in range(n): z = z1-.06-i*.115; q.m.face([q.p(x0+.05, w+.145, z-.075), q.p(x1-.05, w+.145, z-.075), q.p(x1-.05, w+.09, z), q.p(x0+.05, w+.09, z)], mat)


# ---- one opening of each use: (x offset, width, sill over the floor, height); a floor of a bay may hold two
def openings(use, floor, high, rnd):
    if use == "living": return [(0., rnd.choice((2.3, 2.5)), .5, 2.1)] if rnd.random() < .6 else [(-.72, 1.02, .5, 2.1), (.72, 1.02, .5, 2.1)]
    if use == "bed": return [(rnd.choice((-.3, 0., .3)), 1.25, .95, 1.5)]
    if use == "kitchen": return [(rnd.choice((-.25, .25)), 1.6, 1.15, 1.05)]
    if use == "bath": return [(0., .62, 1.6, .72)]
    if use == "stair": return [(0., .85, 2.15, 2.1)]    # half a floor up; the skin of this bay has its joints there too
    if use == "flat": return [(-1.2, .98, .14, 2.2), (.75, 1.6, .8, 1.54)]                # a front door on a gallery and the window beside it
    if use == "wash": return [(0., 2.6, 1.15, 2.3)]        # a shared laundry or workroom behind a tall window
    if use == "hall": return [(0., 3.5, 1.35, min(1.9, high-1.9))]
    if use == "office": return [(-.62, .95, .95, 1.45), (.62, .95, .95, 1.45)]
    if use == "clere": return [(0., 3.7, high-1.75, 1.15)]
    if use == "vent": return [(0., 1.5, .8, 1.5)]
    if use == "lane": return [(0., .75, .35, high-.8)]
    if use == "lanes": return [(-1.15, .62, .35, high-.8), (0., .62, .35, high-.8), (1.15, .62, .35, high-.8)]
    return []


GROUND = {"flat": "store", "living": "store", "bed": "store", "kitchen": "vent", "bath": None, "stair": "store", "office": "office", "hall": "yard", "clere": "yard", "vent": "vent", "lane": "lane", "lanes": "lanes", "shaft": None, "lift": None}
WIDTH = {"flat": 4.3, "living": 3.7, "bed": 2.9, "kitchen": 3., "bath": 1.7, "stair": 1.9, "shaft": 1.5, "hall": 4.5, "office": 3.4, "clere": 4.6, "vent": 2.6, "lift": 2.8, "lane": 1.5, "lanes": 3.7}


def plan(uses, length, rnd):
    """Bays for this length: the pattern from the middle outwards, mirrored about the stair, widened evenly to end at the corners."""
    middle, wing = uses; row = [middle]; k = 0
    while True:
        u = wing[k % len(wing)]
        if sum(WIDTH[x] for x in row)+2*WIDTH[u] > length: break
        row = [u]+row+[u]; k += 1
    rest = length-sum(WIDTH[x] for x in row)
    for u in wing[::-1]:
        if WIDTH[u] <= rest: row = row+[u] if rnd.random() < .5 else [u]+row; rest -= WIDTH[u]; break
    grow = rest/len(row); at, out = 0., []
    for u in row: out.append((u, at, at+WIDTH[u]+grow)); at += WIDTH[u]+grow
    return out


def dress(m, side, style, seed=0, half=None, third=None):
    q = Pen(m, side); L = side.u1-side.u0-.5; o = side.u0+.25; made = 0; dirt = Dirt(side); m.grime = dirt.at
    of = 6 if isinstance(third, float) else 3; third = None if third is None else round(third*of/3)
    part = lambda u: third is None or side.u0+(side.u1-side.u0)*third/of <= u < side.u0+(side.u1-side.u0)*(third+1)/of+(.01 if third == of-1 else 0)
    if half in (None, "low") and style.get("plinth", True): plinth(q, part)
    row = [(use, a+o, b+o) for use, a, b in plan(style["bays"], L, Random(seed))]
    found = [storeys(side, a, b, style.get("storey", 3.6)) if style["skin"] is not None else [] for _, a, b in row]
    for n, (use, a, b) in enumerate(row):
        c = (a+b)/2; free = found[n]
        if not part(c): continue
        top = max((z1 for _, z1, _ in free), default=0.)
        for z0, z1, w in free:
            low = z0 < 2.5
            if half is not None and (half == "low") != low: continue
            rnd = Random(seed*7919+n*131+round(z0*10)); holes = cut(use, n, c, z0-.8 if low and z0 > .7 else z0, z1, low, rnd, style.get("ground")); holes = [h for h in holes if h[0] > a+.12 and h[1] < b-.12 and h[2] > z0+.12 and h[3] < z1-.1]
            if not holes and (low and use != "lift" and not style.get("whole") or z1-z0 < 2.6): continue
            left, right = spread(side, found, n, a, b, z0, z1, w)
            made += field(q, side, dirt, ((style.get("ground") or GROUND)[use] if low else use) or use, left, right, w, z0, z1, holes, style["base"] if low else style["tower"] if use in ("stair", "lift", "shaft") else style["skin"], style, rnd, not low, z1 == top)
            if low and (style.get("ground") or {}).get(use) == "back": door(q, c-.75, w, .14, (TEAK, TEAL, SLATE, PANEL)[rnd.randrange(4)], style["frame"], rnd); side.openings.append((c-1.4, c-.05, .1, 2.5, w))
        for f, z0 in enumerate(style["floors"]):        # between these, windows on their own where a door, a lamp or an old window leaves room
            low = f == 0; z1 = style["floors"][f+1] if f+1 < len(style["floors"]) else z0+3.5
            if half is not None and (half == "low") != low or any(x0 < z1-.6 and x1 > z0+.6 for x0, x1, _ in free) or z1 > side.top: continue
            rnd = Random(seed*7919+n*131+f*17)
            for x0, x1, y0, y1 in cut(use, n, c, z0, z1, low, rnd):
                for shift in (0., .3, -.3, .6, -.6, .9, -.9):
                    w = side.plane(x0+shift-.24, x1+shift+.24, y0-.3, y1+.24)
                    if w is not None: made += field(q, side, dirt, ((style.get("ground") or GROUND)[use] if low else use) or use, x0+shift-.14, x1+shift+.14, w, y0-.14, y1+.14, [(x0+shift, x1+shift, y0, y1)], None, style, rnd, not low, False); break
    return made


def spread(side, found, n, a, b, z0, z1, w, most=3.5):
    """Where the next bay finds no room on this storey, this one runs on to the corner."""
    ends = []
    for x, way, k in ((a, -1, n-1), (b, 1, n+1)):
        if not (0 <= k < len(found) and any(p < z1-.3 and r > z0+.3 for p, r, _ in found[k])):
            while abs(x-(a if way < 0 else b)) < most:
                v = side.plane(min(x, x+way*CELL)-.01, max(x, x+way*CELL)+.01, z0+.05, z1-.05)
                if v is None or abs(v-w) > .035: break
                x += way*CELL
        ends.append(x)
    return ends


def storeys(side, a, b, height):
    """The free flat stretches of this bay from the ground up, each divided into storeys: (z0, z1, depth). They follow the building's own ledges."""
    i = (side.U > a) & (side.U < b); D, used = side.D[:, i], side.used[:, i].any(1); flat = (D.min(1) > -1e2) & (np.ptp(D, axis=1) < .035) & ~used & (side.H > .9) & (side.H < side.top-.15); d = D.max(1); out, k = [], 0
    while k < len(flat):
        if not flat[k]: k += 1; continue
        e = k
        while e+1 < len(flat) and flat[e+1] and abs(d[e+1]-d[k]) < .035: e += 1
        z0, z1 = max(side.H[k]-CELL/2, .9), side.H[e]+CELL/2; n = max(1, round((z1-z0+(.8 if z0 < 1.3 else 0.))/height)); cuts = [z0+(z1-z0)*t/n for t in range(n+1)]
        if n > 1 and z0 < 1.3: first = min(3.1, z1-z0); cuts = [z0]+[z0+first+(z1-z0-first)*t/(n-1) for t in range(n)]
        if (z1-z0)/n > 1.7 or n > 1: out += [(p, r, float(d[k:e+1].max())) for p, r in zip(cuts, cuts[1:]) if r-p > 1.7]
        k = e+1
    return out


def cut(use, n, c, z0, z1, low, rnd, own=None):
    """The openings of one bay in one storey."""
    what = (own or GROUND)[use] if low else use
    if what == "store": holes = [(rnd.choice((-.3, 0., .3)), 1.05, 1.95, .62)]
    elif what == "back": holes = [(1., 1.15, 1.3, .95)] if n % 2 else [(1.05, .8, 1.55, .6)]
    elif what == "yard": holes = [(0., 3.3, 1.75, 1.15)] if n % 3 else [(0., 2., 1.1, 1.7)]
    elif what in ("lane", "lanes") and low: holes = [(x, w, 1.35, 2.5) for x, w, _, _ in openings(what, 0, 4., rnd)]
    else: holes = openings(what, 1, z1-z0, rnd)
    if what in ("bed", "bath", "kitchen") and rnd.random() < .08: holes = []
    holes = [(c+x-w/2, c+x+w/2, z0+s, min(z0+s+h, z1-.2)) for x, w, s, h in holes]; return [h for h in holes if h[3]-h[2] > .4]


def door(q, x, w, z, coat, frame, rnd):
    """A back door before the skin: leaf in two panels with a small light, a surround, a worn step, a lamp under its hood."""
    f = w+SKIN; h = 2.15; q.box(x-.5, x+.5, w, f+.02, z, z+h, coat); q.box(x-.38, x+.38, f+.02, f+.035, z+.2, z+.95, frame); q.pane(x-.24, x+.24, f+.03, z+1.35, z+1.85, LIT if rnd.random() < .3 else GLASS)
    for a, b in ((x-.62, x-.5), (x+.5, x+.62)): q.box(a, b, w, f+.07, z, z+h, frame)
    q.box(x-.62, x+.62, w, f+.07, z+h, z+h+.12, frame); q.box(x-.7, x+.7, w, f+.09, z+h+.3, z+h+.35, frame); q.box(x-.16, x+.16, w, f+.06, z+h+.2, z+h+.3, LIT); q.box(x+.36, x+.42, f+.02, f+.08, z+1., z+1.16, IRON)
    q.box(x-.7, x+.7, w, f+.085, z-.08, z+.05, LIMESTONE)


def field(q, side, dirt, use, a, b, w, z0, z1, holes, mat, style, rnd, floor, last):
    if not holes and not style.get("blank", True): return 0
    if mat is None: hood(q, holes[0][0], holes[0][1], w, holes[0][2], holes[0][3], .1, SKIN+.02, style["loose"])   # alone on the old wall: a pressed surround
    else: skin(q, dirt, a, b, w, z0, z1, holes, mat, rnd, eaves=last)
    side.take(a, b, z0, z1); side.openings.append((a, b, z0, z1, w)); frame = style["frame"]
    for x0, x1, y0, y1 in holes:
        wide, high = x1-x0, y1-y0; lit = rnd.random() < .13; pane = LIT if lit else GLASS
        if use == "vent" or use == "yard" and wide < 2.4:
            q.pane(x0, x1, w+.02, y0, y1, RECESS); n = int(high/.17)
            for i in range(n): z = y0+(i+.2)*high/n; q.m.face([q.p(x0, w+.16, z), q.p(x1, w+.16, z), q.p(x1, w+.05, z+.13), q.p(x0, w+.05, z+.13)], frame)
            sill(q, x0, x1, w, y0, frame, .03); continue
        if use in ("hall", "yard", "clere", "wash"):
            n = max(3, round(wide/.85)); posts = [x0+i*wide/n for i in range(1, n)]; sash(q, x0, x1, w, y0, y1, posts, [y0+high*.62], frame, pane)
            if rnd.random() < .3:                       # one pane tilted open, one boarded up: used rooms
                i = rnd.randrange(n); p = x0+i*wide/n; q.box(p+.03, p+wide/n-.03, w+.03, w+.1, y0+.06, y0+high*.6, rnd.choice((TEAK, PANEL, frame)))
        elif use in ("lane", "lanes"): sash(q, x0, x1, w, y0, y1, [], [y0+high*k/3 for k in (1, 2)], frame, pane)
        elif use == "stair": sash(q, x0, x1, w, y0, y1, [], [y0+high/3, y0+high*2/3], frame, LIT if rnd.random() < .5 else GLASS)
        elif use in ("bath", "store"):
            sash(q, x0, x1, w, y0, y1, [], [], frame, pane)
            if use == "store":
                for i in range(1, 5): q.box(x0+i*wide/5-.014, x0+i*wide/5+.014, w+.11, w+.14, y0, y1, IRON)
        else:
            posts = [x0+wide*rnd.choice((.36, .5, .64))] if wide < 2 else [x0+wide/3, x0+wide*2/3]; sash(q, x0, x1, w, y0, y1, posts, [], frame, pane)
            down = rnd.choice((0., 0., .25, .4, .7, 1.)); blind(q, x0, x1, w, y0, y1, down, rnd.choice((CHALK, CHALK, TEAK, SAND)))
        sill(q, x0, x1, w, y0, style["sill"])
        if use == "living" and floor and high > 1.8:    # a railing before the tall window
            f = w+SKIN
            for z in (y0+.12, y0+.98): q.box(x0-.05, x1+.05, f+.02, f+.05, z, z+.04, IRON)
            n = int(wide/.13)
            for i in range(n+1): x = x0+i*wide/n; q.box(x-.01, x+.01, f+.025, f+.045, y0+.14, y0+.98, IRON)
        elif use in ("bed", "kitchen") and rnd.random() < .22:
            q.box(x0+.05, x1-.05, w+.03, w+SKIN+.08, y0, y0+.17, style["tower"])
            for i in range(3): bush(q.m, *q.p(x0+wide*(i+.6)/3.2, w+.15, y0+.15), .15, rnd.randrange(999))
        elif use == "office" and rnd.random() < .16: q.box(x0+.1, x1-.1, w+SKIN, w+.28, y0-.72, y0-.2, PANEL); dirt.add(x0, x1, y0-.7, .9, .8)
    if use in ("shaft", None) and not holes and z1-z0 > 2: q.pipe((a+b)/2+.3, w+SKIN+.045, z0, z1, .045, style["frame"], 6); q.box((a+b)/2-.35, (a+b)/2, w+SKIN, w+SKIN+.03, z0+.9, z0+1.25, IRON)
    if use == "lift":                                   # a closed hoist shaft: broad ribs
        for k in (.2, .5, .8): x = a+(b-a)*k; q.box(x-.05, x+.05, w+SKIN, w+SKIN+.07, z0+.05, z1-.05, style["frame"])
    return 1+len(holes)


HOMES = dict(bays=("stair", ("bath", "living", "bed", "shaft", "kitchen", "living")), floors=(.1, 4.0, 7.9, 11.8, 15.2), skin=PLASTER, tower=CHALK, base=LIMESTONE, frame=BRONZE, sill=LIMESTONE, loose=BRONZE)
STEPS = dict(HOMES, skin=CHALK, tower=PLASTER, base=PALE, bays=("stair", ("bath", "bed", "living", "shaft", "living", "kitchen")))
WORKS = dict(bays=("lift", ("hall", "hall", "stair", "office")), floors=(.1, 4.05, 7.5, 11.0, 14.5), skin=PANEL, tower=SLATE, base=PALE, frame=IRON, sill=TITAN, loose=SLATE)
QUAYS = dict(WORKS, bays=("stair", ("hall", "office", "lift", "hall")), skin=PALE, tower=TITAN, base=PANEL)
TRADE = dict(bays=("stair", ("office", "bath", "office", "shaft", "bed")), floors=(.1, 4.0, 7.5, 11.0, 14.5, 18.), skin=None, tower=LIMESTONE, base=None, frame=BRONZE, sill=LIMESTONE, loose=BRONZE)
LANES = dict(TRADE, bays=("stair", ("bed", "shaft", "kitchen", "bath", "living")))
STORE = dict(bays=("lift", ("clere", "vent", "clere", "shaft", "clere")), floors=(.1, 4.6, 8.6, 12.4), storey=4., skin=PANEL, tower=SLATE, base=PAINTED, frame=IRON, sill=TITAN, loose=SLATE)
# Behind the shops: back doors and stores below, the shopkeepers' rooms above.
SHOPS = dict(bays=("stair", ("living", "shaft", "kitchen", "bed", "bath", "living")), ground={"living": "back", "bed": "store", "kitchen": "vent", "bath": None, "stair": "store", "shaft": None}, whole=True, floors=(.1, 3.5), storey=3.2, skin=PLASTER, tower=CHALK, base=PALE, frame=BRONZE, sill=LIMESTONE, loose=BRONZE)
CIVIC = dict(bays=("lanes", ("shaft", "lanes", "lane", "shaft", "lane")), floors=(.1, 5.1, 9.6, 14.2), skin=LIMESTONE, tower=LIMESTONE, base=LIMESTONE, frame=BRONZE, sill=BRONZE, loose=BRONZE, blank=False)
