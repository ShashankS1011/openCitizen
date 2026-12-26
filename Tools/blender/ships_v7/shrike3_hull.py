"""The outside of the Shrike in thin fitted plates: low, smooth, few openings. NumPy only.

The third character of the fleet. The Wyvern wears thick armour and the Kestrel is cut from flat slabs; she is moulded. Her lines
start from those of shrike_hull.py, with a blunt deep bow, thicker wings and shoulders that swell into them. Over a dark skin lie
large plates with round edges, a finger thick; their joints are long curves that run with the form. What moves is shown where it
moves: the fold of the wings, the flaps, the blades, the petals. Machinery lies open in one place only, the trough along her back.
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np

try:
    from . import armour_kit as k, ship_lines
    from .shrike_skin import Skin, Surface, pchip, smooth
except ImportError:
    import armour_kit as k
    import ship_lines
    from shrike_skin import Skin, Surface, pchip, smooth

X, Y, Z = np.eye(3)


def _lines():
    """A copy of the first hull with lines of its own: the ship that flies today keeps hers."""
    spec = importlib.util.spec_from_file_location("shrike3_lines", Path(__file__).with_name("shrike_hull.py"))
    own = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(own)
    # The bow stays deep to its end and has a face there; it is 5 cm shorter.
    own.TIP = 5.97
    own.BODY = np.concatenate((own.BODY[own.BODY[:, 0] < 4.5], [
        (5.00, .58, -.330, .96, .150, .67, .425, .39, .480, .488),
        (5.40, .56, -.315, .90, .120, .63, .345, .37, .388, .394),
        (5.68, .53, -.285, .83, .095, .59, .285, .35, .318, .322),
        (5.84, .49, -.245, .75, .080, .54, .240, .33, .268, .271),
        (5.93, .44, -.195, .66, .070, .48, .200, .30, .222, .224),
        (5.97, .38, -.135, .55, .060, .40, .160, .26, .176, .177)]))
    own.WING[:, 4] = (.56, .53, .44, .37, .315, .260, .205, .150, .112, .080, .050)

    def wing(upper):
        def at(f, y):
            f, y = np.broadcast_arrays(np.asarray(f, float), np.asarray(y, float))
            w = own._planform(np.clip(y, own.WING[0, 0], own.WING[-1, 0]))
            g, x = np.clip(f, 0., 1.), w[..., 0]+(w[..., 1]-w[..., 0])*f
            high = np.where(g < .34, .34+.66*np.sin(np.pi/2.*(g/.34)**.80), 1.-.93*np.clip((g-.34)/.66, 0., 1.)**1.75)
            # A muscle over the hinge, and a shoulder that rises beside the cockpit and runs out along the wing.
            hump = np.exp(-((y-3.10)/.44)**2)*smooth(g, .04, .28)*(1.-smooth(g, .50, .80))
            swell = np.exp(-((y-1.30)/.52)**2)*smooth(3.5-x, .1, 2.3)*smooth(x, -2.8, -.1)
            z = w[..., 2]+(w[..., 3]*.54*high+.090*hump+.155*swell if upper else -w[..., 3]*.46*high-.030*hump)
            return np.stack((x, y, z), -1)
        return at
    own.wing = wing
    own.OVER, own.UNDER = Surface(wing(True), (.05, .15), side=-1.), Surface(wing(False), (.05, .15), side=1.)
    return own


first = _lines()
HATCH, GLASS, TIP = first.HATCH, first.GLASS, first.TIP
CAP, STERN = 5.30, -7.92
TROUGH = (-6.40, -1.62, .27)      # along the back: x from and to, half its width
DARK = .026                       # how far the dark skin lies under the lines


# Charts ----------------------------------------------------------------------------------------------------------------

class Girth(Surface):
    """The body in metres: x, and the way round the section from one of its lines, the same metre at the nose as at the wing."""

    def __init__(self, anchor):
        self.x, s = np.linspace(-7.95, TIP, 560), np.linspace(-1., 11., 1201)
        A, S = np.meshgrid(self.x, s, indexing="ij")
        p = self._body(A, S)
        way = np.concatenate((np.zeros((len(self.x), 1)), np.cumsum(np.linalg.norm(np.diff(p, axis=1), axis=2), axis=1)), 1)
        way -= np.array([np.interp(anchor, s, w) for w in way])[:, None]
        self.s, self.way, self.m = s, way, np.linspace(-3.2, 3.2, 1601)
        self.back = np.array([np.interp(self.m, w, s) for w in way])
        super().__init__(lambda a, b: self._body(a, self._look(self.back, a, b, self.m)), (.16, .05), -1.)

    @staticmethod
    def _body(x, s):
        return first._across(x, np.mod(np.asarray(s, float), 10.))

    def _look(self, table, a, b, across):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
        i = np.clip((a-self.x[0])/(self.x[1]-self.x[0]), 0., len(self.x)-1.001)
        j = np.clip((b-across[0])/(across[1]-across[0]), 0., len(across)-1.001)
        i0, j0 = i.astype(int), j.astype(int)
        u, v = i-i0, j-j0
        return (table[i0, j0]*(1.-u)+table[i0+1, j0]*u)*(1.-v)+(table[i0, j0+1]*(1.-u)+table[i0+1, j0+1]*u)*v

    def of(self, x, s):
        """Where a line of the section lies, in metres."""
        return self._look(self.way, x, s, self.s)

    def line(self, s, x0, x1, off=0., n=0):
        x = np.linspace(x0, x1, n or max(2, int(abs(x1-x0)/.22)+1))
        return [(float(a), float(b)+off) for a, b in zip(x, self.of(x, np.full_like(x, s)))]

    def between(self, x0, x1, s0, s1, off0=0., off1=0., lean0=0., lean1=0.):
        """The outline between two lines of the section. lean: how much further forward the upper end of that edge lies."""
        return np.array([*self.line(s0, x0, x1, off0), *self.line(s1, x1+lean1, x0+lean0, off1)])


SIDE, BACK, KEEL = Girth(2.), Girth(5.), Girth(0.)


def _wing(upper):
    at = (first.OVER if upper else first.UNDER).at

    def there(x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        w = first._planform(np.clip(y, first.WING[0, 0], first.WING[-1, 0]))
        return at((w[..., 0]-x)/(w[..., 0]-w[..., 1]), y)
    return Surface(there, (.16, .15), 1. if upper else -1.)


OVER, UNDER = _wing(True), _wing(False)
lead = lambda y: float(np.interp(y, first.WING[:, 0], first.WING[:, 1]))
trail = lambda y: float(np.interp(y, first.WING[:, 0], first.WING[:, 2]))


# Plates ----------------------------------------------------------------------------------------------------------------

def pillow(top, foot=-DARK, r=.011, gap=.006, wide=.035):
    """The rings of a plate with a round edge."""
    out = [k.Ring(gap, foot, dirt=1.), k.Ring(gap, max(foot+.004, top-r), rub=.35, dirt=.3)]
    for i in range(1, 6):
        a = i*math.pi/10.
        out.append(k.Ring(gap+r*(1.-math.cos(a)), top-r+r*math.sin(a), rub=.4+.5*math.sin(2.*a)))
    return out+[k.Ring(gap+r+wide, top)]


def lay(c, skin, outline, tone, top=.012, *, r=.05, screws=0., holes=(), foot=-DARK, edge=.011, gap=.006, by=.040):
    q = np.asarray(outline, float)
    q = k.soft(q, r) if r > 0. else q
    k.relief(c, skin, q, pillow(top, foot, edge, gap), tone, holes)
    if screws:
        k.flush(c, skin, k.along(q, by, screws, chart=c), top, .0060)


def door(c, skin, at, size, high, tone="Slate", turn=0., r=.035):
    """A flush cover in a plate: a dark joint round it, two quarter-turn locks, the line of its hinge."""
    a, b = size[0]/2., size[1]/2.
    spot = lambda q: k.turned(np.asarray(q, float)+at, turn, at)
    k.relief(c, skin, spot(k.soft(k.rect(-a-.007, a+.007, -b-.007, b+.007), r+.007)), [k.Ring(0., high-.003), k.Ring(0., high+.0006), k.Ring(.003, high+.0006, dirt=.8)], "Seal", shade=False)
    k.relief(c, skin, spot(k.soft(k.rect(-a, a, -b, b), r)), [k.Ring(0., high-.002, dirt=.6), k.Ring(0., high+.0015, rub=.4), k.Ring(.002, high+.0030, rub=.7)], tone)
    k.flush(c, skin, spot([(a-.045, -b*.45), (a-.045, b*.45)]), high+.003, .010, "Steel")
    for s in (-1., 1.):
        k.block(c, skin, tuple(spot([(-a+.004, s*b*.5)])[0]), (.016, .060), "Gun", foot=high, top=high+.007, turn=turn, bevel=.002)


def loft(skin, rows, tones, about, closed=True, rub=.4):
    """A smooth skin over matched rings (n, k, 3). tones: one for each band, or one for all. about: points inside it, one for each ring."""
    p = np.asarray(rows, float)
    n_ = p.shape[1]
    d = np.gradient(p, axis=0)
    e = np.roll(p, -1, 1)-np.roll(p, 1, 1) if closed else np.gradient(p, axis=1)
    m = k.unit(np.cross(d, e))
    out = p-np.asarray(about, float)[:, None]
    m = m*(1. if (m*out).sum() > 0. else -1.)
    i = np.arange(n_ if closed else n_-1)
    j = (i+1) % n_
    for a in range(len(p)-1):
        tone = tones if isinstance(tones, str) else tones[a]
        for tri in (((a, i), (a, j), (a+1, j)), ((a, i), (a+1, j), (a+1, i))):
            skin.tris(tone, np.stack([p[u][w] for u, w in tri], 1), np.stack([m[u][w] for u, w in tri], 1), np.tile((rub, .1), (len(i), 3, 1)))


def slats(c, skin, u0, u1, v, n, tone="Gun"):
    """Vanes across a slot, leaning back; v: (lower, upper) as functions of u."""
    for u in np.linspace(u0, u1, n+2)[1:-1]:
        k.bar(c, skin, [(u, v[0](u)), (u, v[1](u))], [(-.004, -.024), (.004, -.024), (.034, .006), (.032, .010), (.026, .010)], tone, fine=.06, rub=.5, dirt=.2)


def jet(c, skin, at, size=(.26, .15)):
    """A manoeuvring thruster: a round-cornered collar let into the plate, a scorched throat, three vanes."""
    a, b = size[0]/2., size[1]/2.
    spot = lambda x0, x1, y0, y1, r: k.soft(k.rect(at[0]+x0, at[0]+x1, at[1]+y0, at[1]+y1), r)
    k.relief(c, skin, spot(-a, a, -b, b, .045), pillow(.026, -.01, .010, 0., .008), "Gun", [(spot(-a+.030, a-.030, -b+.030, b-.030, .025), [k.Ring(0., .026, rub=.8), k.Ring(.004, .021, rub=.4), k.Ring(.010, .0135, "Scorched", dirt=.8)], "Seal")])
    for i in (-1., 0., 1.):
        k.block(c, skin, (at[0]+i*(a-.03)*.55, at[1]), (.016, size[1]-.074), "Scorched", foot=.012, top=.023, bevel=.004)


# Where the legs go in ----------------------------------------------------------------------------------------------------

BAY = 3.60, 4.97, .36      # in the bow: x from and to, share of the belly's half width
SHED = -3.31, -1.62, .27   # in the shoulder under the wing: x from and to, half its width


def doorway(name):
    """(chart, (x0, x1, v0, v1)): the opening a door closes. To port; the outer edge is v1."""
    if name == "gear_nose":
        half = float(KEEL.of((BAY[0]+BAY[1])/2., BAY[2]))
        return KEEL, (BAY[0], BAY[1], -half, half)
    c, mid = DUCT.chart, DUCT.way[-1]*.75
    return c, (SHED[0], SHED[1], mid-SHED[2], mid+SHED[2])


def well(skin, name, roof):
    """The walls round an opening, up to a roof under the plates of the wing; ribs and two lines along them."""
    c, (x0, x1, v0, v1) = doorway(name)
    q = np.concatenate([np.column_stack((np.linspace(x0, x1, 24)[:-1], np.full(23, v0))), np.column_stack((np.full(8, x1), np.linspace(v0, v1, 9)[:-1])),
                        np.column_stack((np.linspace(x1, x0, 24)[:-1], np.full(23, v1))), np.column_stack((np.full(8, x0), np.linspace(v1, v0, 9)[:-1]))])
    p, n, _, _ = c.frame(q)
    low = p-n*.002
    high = np.column_stack((p[:, :2], np.full(len(p), roof)))
    mid = low.mean(0)
    a, b, d, e = low, np.roll(low, -1, 0), np.roll(high, -1, 0), high
    way = np.cross(b-a, Z)
    way *= np.where(np.sum(way*(mid-a), 1) < 0., -1., 1.)[:, None]
    skin.flat("Graphite", np.concatenate((np.stack((a, b, d), 1), np.stack((a, d, e), 1))), np.tile(k.unit(way), (2, 1)))
    i = np.arange(1, len(high)-1)
    skin.flat("Seal", np.stack((np.repeat(high[:1], len(i), 0), high[i], high[i+1]), 1), np.tile(-Z, (len(i), 1)))
    y0, y1 = low[:, 1].min(), low[:, 1].max()
    for x in np.linspace(x0+.16, x1-.16, 6):
        for y, s in ((y0+.012, 1.), (y1-.012, -1.)):
            z = float(low[np.argmin(np.abs(low[:, 0]-x)+3.*np.abs(low[:, 1]-y)), 2])+.045
            k.prism(skin, (x, y, (z+roof)/2.), X, Z, k.rect(-.014, .014, (z-roof)/2., (roof-z)/2.), .026, "Slate", .004)
    for z, r in ((.045, .012), (.080, .009)):
        k.tube(skin, [(x0+.05, y0+.040, roof-z), (x1-.05, y0+.040, roof-z)], r, "Gun", 10)


# The body --------------------------------------------------------------------------------------------------------------

def _dark(skin):
    """The skin under the plates; cockpit, service bay and trough stay open."""
    at, h = first.BODY_AT, HATCH
    x = np.unique(np.concatenate((np.linspace(-7.95, BAY[0], 136), np.linspace(BAY[0], BAY[1], 18), np.linspace(BAY[1], first.BODY[-1, 0], 12))))
    at.grid(skin, "Seal", x, np.linspace(BAY[2], 3., 25), DARK)
    for a in (x[x <= BAY[0]], x[x >= BAY[1]]):
        at.grid(skin, "Seal", a, np.linspace(0., BAY[2], 4), DARK)
    at.lining(skin, np.linspace(.20, 4.60, 34), np.linspace(0., 2.97, 22), DARK+.010)
    for a0, a1, s0, s1 in ((-7.95, h[0], 3., 4.), (h[0], h[1], 3., h[2]), (h[1], GLASS[0], 3., 4.), (GLASS[1], first.BODY[-1, 0], 3., 5.), (TROUGH[1], GLASS[0], 4., 5.), (-7.95, TROUGH[0], 4., 5.)):
        at.grid(skin, "Seal", np.linspace(a0, a1, max(3, int((a1-a0)/.11))), np.linspace(s0, s1, max(2, int((s1-s0)*8))), DARK)
    BACK.grid(skin, "Seal", np.linspace(TROUGH[0], TROUGH[1], 46), np.linspace(-.62, -TROUGH[2]+.004, 5), DARK)


def nose(skin):
    """One moulding, thick at its lip; under a brow the eyes of the ship. Ahead of the glass one plate over the whole deck."""
    x = CAP+.012+(first.BODY[-1, 0]-.0005-CAP-.012)*np.sin(np.linspace(0., math.pi/2., 50))
    s = np.unique(np.concatenate([np.linspace(i, i+1., 13) for i in range(5)]))
    s[-1] = 4.9999
    tone = "Ash"
    first.BODY_AT.grid(skin, tone, x, s)
    p, n, _, _ = first.BODY_AT.frame(np.stack((np.full_like(s, x[0]), s), 1))
    low = p-n*DARK
    skin.flat(tone, np.concatenate([np.stack((p[:-1], p[1:], low[1:]), 1), np.stack((p[:-1], low[1:], low[:-1]), 1)]), np.tile(-X, (2*len(s)-2, 1)))
    # The joint behind it: a flat band of metal round the whole nose, with its bolts.
    c, full = KEEL, float(KEEL.of(CAP-.05, 5.))
    k.bar(c, skin, [(CAP-.055, 0.), (CAP-.055, full)], [(-.052, -DARK), (.052, -DARK), (.052, .002), (.046, .007), (-.046, .007), (-.052, .002)], "Gun", fine=.03, rub=.5, caps=False)
    k.flush(c, skin, [(CAP-.055, v) for v in np.linspace(.08, full-.08, 15)], .007, .0075, "Steel")


def face(skin):
    """The end of the bow: a rounded brow, under it one wide window for the seeker, below that the mouths of the two guns."""
    s = np.linspace(0., 10., 161)[:-1]
    edge = first._across(np.full_like(s, TIP-.0006), s)
    c = k.plane((TIP-.0006, 0., 0.), Y, Z)
    window = k.soft(k.rect(-.330, .330, .036, .118), .036)
    y0, z0 = first.GUN[1:]
    holes = [(window, [k.Ring(0., .0, rub=.9), k.Ring(.006, -.004, rub=.6), k.Ring(.014, -.060, "Gun", dirt=.6)], "Seal")]
    holes += [(k.round_hole((s_*y0, z0), .046, 28), [k.Ring(0., .0, rub=1.), k.Ring(.005, -.004, "Worn", rub=.8), k.Ring(.008, -.17, "Gun", dirt=.8)], "Seal") for s_ in (-1., 1.)]
    k.relief(c, skin, edge[:, 1:], [k.Ring(0., -.001), k.Ring(.004, .0)], "Ash", holes, shade=False)
    for y, r in ((-.23, .030), (0., .034), (.23, .030)):
        k.lathe(skin, (TIP-.058, y, .077), X, [(r, 0.), (r, .030), (r-.004, .034), (r-.009, .034), (r-.011, .020), (0., .024, "Optic")], "Gun", 28, .5, .2)
    for y in (-.115, .115):
        k.prism(skin, (TIP-.046, y, .077), Y, Z, k.rect(-.040, .040, -.018, .018, .006), .020, "Lamp", .003)
    for s_ in (-1., 1.):      # (the muzzle stands a hand inside)
        k.lathe(skin, (first.GUN[0]-.16, s_*y0, z0), X, [(.034, 0.), (.034, .150), (.030, .160), (.018, .160), (.016, .090, "Seal"), (0., .090, "Seal")], "Gun", 24, .6, .3)


def flank(skin):
    """From the nose to the engines: a keen edge, over it a slot with a line in it, then one long quiet face up to the glass."""
    c = SIDE
    a = CAP-.115
    # The edge: a runner of hard metal along the chine. The front of the wing takes it over.
    k.bar(c, skin, [(a, .0), (3.62, .0), (3.16, .0)], [(-.085, -.05), (.085, -.05), (.085, .004), (.030, .034), (.012, .040), (-.012, .040), (-.030, .034), (-.085, .004)], "Stone", fine=.06, rub=.85, shade=True)
    slot = (.100, .165)
    for r, v, tone in ((.013, .120, "Steel"), (.010, .148, "Seal")):
        k.tube(skin, k.route(c, [(a-.02, v, -.008), (2.2, v, -.008)], .05), r, tone, 10, .4, .4)
    for x in (4.75, 4.05, 3.35, 2.65):
        k.block(c, skin, (x, sum(slot)/2.), (.050, slot[1]-slot[0]+.02), "Gun", foot=-DARK, top=.010, bevel=.004)
    # One long seam rises from the nose to the glass and parts the brow from the cheek.
    top, up = -.055, slot[1]
    x = np.linspace(a, .55, 26)
    seam = pchip(np.array((.2, .55, 1.6, 2.8, 4.0, 5.3)), np.array((.60, .575, .50, .385, .285, .240)), x)
    line = list(zip(x, seam))
    lay(c, skin, [*line[::-1], *c.line(3., a, .55, top)], "Ash", .012, r=.04)
    lay(c, skin, [(-.52, up), (a, up), *[(u, v-.004) for u, v in line], *c.line(3., .50, -.52, top)], "Ash", .012, r=.04)
    k.flush(c, skin, [(u, v-.050) for u, v in line[2::4]], .012, .0065)
    jet(c, skin, (4.86, .30), (.25, .15))
        # A hold for the hand and two steps, where the pilot climbs in.
    for x in (1.62, 1.05):
        q = k.soft(k.rect(x-.13, x+.13, .30, .39), .04)
        k.relief(c, skin, q, [k.Ring(0., .010), k.Ring(0., .016, rub=.9), k.Ring(.008, .018, rub=.9)], "Slate", [(k.soft(k.rect(x-.105, x+.105, .323, .367), .02), k.sunk(.018, .0127, .002), "Seal")], shade=False)
    # The sill under the glass, as thick as a hand, bent with it.
    k.bar(c, skin, c.line(3., CAP-.13, -.10, -.026), [(-.030, -DARK), (.022, -DARK), (.022, .006), (.012, .018), (-.018, .018), (-.030, .008)], "Slate", fine=.06, rub=.6, shade=True)


def cowls(skin):
    """Over the engines: the exchanger along the shoulder, a calm shell above it, hot ribs at the end."""
    c = SIDE
    lo, hi = (lambda x: float(c.of(x, 2.60))+.012), (lambda x: float(c.of(x, 2.96))-.012)
    slats(c, skin, -6.36, -1.36, (lo, hi), 62)
    # Behind the vanes one sees what they cool: three pipes, each in its clips.
    for t, r, tone in ((.24, .011, "Straw"), (.52, .008, "Steel"), (.78, .011, "Straw")):
        k.tube(skin, k.route(c, [(x, lo(x)+(hi(x)-lo(x))*t, -.020) for x in np.linspace(-6.34, -1.38, 30)], .05), r, tone, 8, .5, .4)
    for s, off, way in ((2.60, -.014, 1.), (2.96, .014, -1.)):
        k.bar(c, skin, c.line(s, -6.44, -1.28, off), k.shaped(.052, -DARK, .020, .010), "Slate", fine=.08, rub=.6, shade=True)
    for x in (-6.46, -4.72, -3.02, -1.26):
        k.bar(c, skin, [(x, lo(x)-.05), (x, hi(x)+.05)], k.shaped(.070, -DARK, .024, .012), "Slate", fine=.06, rub=.6)
    # Down to the wing.
    lay(c, skin, c.between(-7.02, -3.42, 2.02, 2.60, 0., -.046, .0, .0), "Graphite", .010)
    lay(c, skin, c.between(-3.40, -.66, 2.02, 2.60, 0., -.046, .0, .0), "Graphite", .010)
    lay(c, skin, c.between(-1.20, -.54, 2.60, 3., -.044, -.055, .0, .12), "Slate", .010)
    # Between the exchanger and the lid of the bay.
    lay(c, skin, c.between(-6.40, HATCH[1]-.02, 2.96, HATCH[2], .042, -.004), "Ash", .010, r=.02, edge=.007)
    c = BACK
    ridge = lambda x: float(c.of(x, 4.))
    # Behind the bay one shell over the ridge, in it a door for whoever services the engine.
    q = [*c.line(3., -6.94, HATCH[0]-.012, .075), (HATCH[0]-.012, -.66), (-6.10, -.66), (-6.94, -.60)]
    lay(c, skin, q, "Ash", .036, r=.09, edge=.020)
    door(c, skin, (-5.42, -1.18), (.74, .34), .036, "Slate", r=.07)
    k.flush(c, skin, k.along(k.soft(np.array(q), .09), .06, .42, chart=c), .036, .007)
    # Ribs across where it is hot, then the last hoop.
    for s0, s1 in ((2.05, 2.97), (3.04, 3.97), (4.03, 5.)):
        n = 4
        for i in range(n):
            x = -7.07-.085*i-.02
            v0, v1 = float(SIDE.of(x, s0)), float(SIDE.of(x, s1))
            k.bar(SIDE, skin, [(x, v0), (x, v1)], [(-.030, -DARK), (.030, -DARK), (.020, .012), (.012, .018), (-.012, .018), (-.020, .012)], "Gun", fine=.05, rub=.5, dirt=.2)
    for s0, s1 in ((0., .98), (1.02, 1.98), (2.02, 2.98), (3.02, 3.98), (4.02, 5.)):
        lay(SIDE, skin, SIDE.between(STERN, -7.44, s0, s1), "Scorched", .012, r=.03, edge=.009)


def back(skin):
    """Behind the glass: a hoop, one shell over the whole back, the trough. Added once, both halves in it."""
    c = BACK
    wide = lambda x, s: abs(float(c.of(x, s)))
    # The deck before the glass: dull, for the pilot looks along it.
    x0, x1 = GLASS[1]+.014, CAP-.115
    lay(c, skin, [*c.line(3., x0, x1, .050), *c.line(7., x1, x0, -.050)], "Graphite", .010, r=.04)
    # The bed the canopy closes on lies flush.
    v = wide(.30, 3.)-.02
    k.bar(c, skin, [(.300, -v), (.300, v)], [(-.130, -DARK), (.110, -DARK), (.110, .000), (.102, .008), (-.122, .008), (-.130, .000)], "Graphite", fine=.03, rub=.4, shade=True)
    v = wide(-.35, 3.)-.055
    q = [(-1.24, -wide(-1.24, 3.)+.055), (-.52, -wide(-.52, 3.)+.055), (.165, -wide(.165, 3.)+.055), (.165, wide(.165, 3.)-.055), (-.52, wide(-.52, 3.)-.055), (-1.24, wide(-1.24, 3.)-.055)]
    lay(c, skin, q, "Ash", .036, r=.05, foot=-DARK, edge=.020)
    # Two covers in it, and the mouth of the air for the cabin.
    for s in (-1., 1.):
        door(c, skin, (-.55, s*.62), (.52, .30), .036, "Ash", r=.06)
    mouth = k.soft(np.array([(-1.02, -.15), (-.30, -.10), (-.30, .10), (-1.02, .15)]), .06)
    k.relief(c, skin, mouth, pillow(.056, .028, .012, 0., .006), "Slate", [(k.soft(np.array([(-.96, -.105), (-.35, -.065), (-.35, .065), (-.96, .105)]), .04), k.sunk(.056, .0375, .004), "Seal")])
    for x in np.linspace(-.90, -.42, 9):
        k.block(c, skin, (x, 0.), (.012, 2.*np.interp(x, (-.96, -.35), (.094, .058))), "Gun", foot=.034, top=.052, bevel=.003)
    # The shoulders of the trough from the shell to the engines.
    t0, t1, half = TROUGH
    for s in (-1., 1.):
        o = [(HATCH[0]+.012, s*half), (-1.262, s*half), (-1.262, s*(wide(-1.262, HATCH[3])-.008)), *[(a, s*(abs(b)-.008)) for a, b in c.line(HATCH[3], -1.262, HATCH[0]+.012)][1:]]
        lay(c, skin, o, "Slate", .010, r=.03, edge=.008)
        lay(c, skin, [(-6.96, s*half), (HATCH[0]-.012, s*half), (HATCH[0]-.012, s*.645), (-6.08, s*.645), (-6.96, s*.585)], "Slate", .010, r=.03, edge=.008)
        k.bar(c, skin, [(t0-.02, s*(half-.012)), (t1+.02, s*(half-.012))], k.shaped(.050, -.13, .022, .010), "Slate", fine=.08, rub=.6, shade=True)
    trough(skin)


def trough(skin):
    """The one open place: cooling lines, a manifold and the drive of the flaps, between three bridges and under a grille."""
    c = BACK
    t0, t1, half = TROUGH
    w = half-.03
    c.grid(skin, "Seal", np.linspace(t0-.02, t1+.02, 46), np.linspace(-half, half, 13), .125)
    for x, way in ((t0-.01, 1.), (t1+.01, -1.)):
        k.bar(c, skin, [(x, -half), (x, half)], k.shaped(.050, -.13, .022, .010), "Slate", fine=.05, rub=.6)
    # (Pipes run the whole length; their unions and clamps lie where one looks in.)
    for v, r, tone in ((-.170, .034, "Steel"), (-.090, .022, "Gun"), (-.040, .014, "Seal"), (.060, .040, "Graphite"), (.150, .017, "Steel"), (.195, .012, "Seal")):
        k.tube(skin, k.route(c, [(t0+.02, v, -.115+r), (t1-.02, v, -.115+r)], .05), r, tone, 14, .35, .4)
    for x in np.arange(t0+.30, t1-.1, .46):
        k.bar(c, skin, [(x, -w), (x, w)], k.shaped(.045, -.125, -.085, .006), "Gun", fine=.05, rub=.4, dirt=.4)
        for v in (-.130, .015, .105):
            k.bolts(c, skin, [(x, v)], -.085, .008)
    for x in (-4.55, -2.95):
        p = k.route(c, [(x, .060, -.075), (x+.16, .060, -.075)], .05)
        k.fitting(skin, p[0], p[-1], .040)
    for x in (-5.55, -3.85, -2.20):
        # A manifold: a milled block, its valves and the hoses that leave it.
        k.relief(c, skin, k.soft(k.rect(x-.20, x+.20, -.205, .010), .03), k.low(-.030, -.125, .010), "Slate")
        for i in (-.12, 0., .12):
            p, n, _, _ = c.frame([(x+i, -.10)])
            k.lathe(skin, p[0]-n[0]*.034, n[0], [(.042, 0.), (.042, .010), (.030, .013), (.030, .026), (.022, .030), (.012, .030), (.012, .022, "Seal"), (0., .022, "Seal")], "Steel", 18, .6, .2, X)
        k.hose(skin, k.route(c, [(x+.20, -.05, -.060), (x+.36, -.05, -.060), (x+.42, .145, -.080), (x+.56, .145, -.085)], .06), .012)
    # Bridges, bent with the back and bolted down on both sides; between them a grille one can step on.
    for x0, x1 in ((-6.42, -6.02), (-4.42, -3.98), (-2.02, -1.60)):
        q = k.soft(k.rect(x0, x1, -half-.085, half+.085), .06)
        k.relief(c, skin, q, pillow(.044, .004, .014, 0.), "Stone")
        k.flush(c, skin, [(x, s*(half+.035)) for s in (-1., 1.) for x in (x0+.07, x1-.07)], .044, .010, "Steel")
    for x0, x1 in ((-6.00, -5.05), (-2.86, -2.04)):
        for x in np.arange(x0+.04, x1, .062):
            k.bar(c, skin, [(x, -half+.01), (x, half-.01)], [(-.004, -.035), (.006, -.035), (.024, .010), (.022, .014), (.012, .014)], "Gun", fine=.05, rub=.5)


def belly(skin):
    """Below: a keel between long shells, the wells of the gear framed, doors where the crew works from the ground."""
    c = KEEL
    under = lambda x, s: float(c.of(x, s))
    # Side shells, chine to edge of the belly; darker than the top, as such machines are.
    for x0, x1, a, b in ((-1.02, CAP-.115, .0, .0), (-7.40, -1.04, .0, .0)):
        lay(c, skin, c.between(x0, x1, 1., 2., .008, -.090 if x1 > 4. else -.012, .16 if x0 > -7.3 else 0., .16 if x1 < 4. else 0.), "Graphite", .012)
    # The flat of the belly. (In the bow the door of the nose leg fills the middle.)
    keel = .115
    n0, n1 = BAY[0]-.008, BAY[1]+.008
    for x0, x1 in ((-7.40, -3.72), (-3.70, -1.31), (-1.29, n0-.004)):
        lay(c, skin, [(x0, keel), (x1, keel), *c.line(1., x1, x0, -.008)], "Slate", .012)
    lay(c, skin, [(n1+.004, .008), (CAP-.115, .008), *c.line(1., CAP-.115, n1+.004, -.008)], "Slate", .012, r=.02)
    half = doorway("gear_nose")[1][3]
    lay(c, skin, [(n0, half+.005), (n1, half+.005), *c.line(1., n1, n0, -.008)], "Slate", .012, r=.02)
    k.bar(c, skin, [(-7.34, 0.), (n0-.03, 0.)], [(-.100, -DARK), (.100, -DARK), (.100, .008), (.070, .030), (.050, .036), (-.050, .036), (-.070, .030), (-.100, .008)], "Stone", fine=.12, rub=.7, shade=True, taper=(.35, .35))
    for x in (-6.6, -5.0, -2.3, -.5, 1.2, 2.6):
        k.flush(c, skin, [(x, -.0), (x+.09, 0.)], .036, .011, "Steel")
    door(c, skin, (.55, .52), (.64, .36), .012, "Slate", r=.06)
    door(c, skin, (-5.55, .60), (.84, .46), .012, "Slate", r=.06)
    # Air out of the bay of the converter: a slot with vanes in a round frame.
    q = k.soft(k.rect(-2.92, -2.10, .34, .72), .10)
    k.relief(c, skin, q, pillow(.030, 0., .012, 0., .008), "Gun", [(k.soft(k.rect(-2.87, -2.15, .39, .67), .06), k.sunk(.030, .0135, .004), "Seal")])
    for x in np.linspace(-2.81, -2.21, 12):
        k.bar(c, skin, [(x, .40), (x, .66)], [(-.004, .010), (.004, .010), (.024, .026), (.014, .027)], "Gun", fine=.1, rub=.5)


# Wings and blades --------------------------------------------------------------------------------------------------------

def _fold(c, skin, over):
    """Where the wing folds: a channel along the chord with the pin in it, five knuckles, and a ram on either side of the spar."""
    y = 3.10
    a, b = lead(y)-.30, trail(y)+1.02
    p = k.route(c, [(a, y, .010), (b, y, .010)], .05)
    k.tube(skin, p, .022, "Steel", 12, .5, .4)
    n = 7
    for i in range(n):
        x0 = a-.06+(b-a+.12)*(i+.18)/n
        x1 = a-.06+(b-a+.12)*(i+.82)/n
        k.bar(c, skin, [(x0, y), (x1, y)], [(-.066, -.05), (.066, -.05), (.066, .014), (.046, .038), (.022, .048), (-.022, .048), (-.046, .038), (-.066, .014)], "Gun" if i % 2 else "Slate", fine=.10, rub=.7, shade=True)
        s = 1. if i % 2 else -1.
        k.bolts(c, skin, [(x0+(x1-x0)*t, y+s*.045) for t in (.2, .8)], .034, .008)


def bull(skin):
    """The front edge, as thick as the wing: rounded like a wing's, with a dark channel in its middle, lit over a stretch of it."""
    y = np.unique(np.concatenate((np.linspace(1.20, 7.10, 72), first.WING[1:-2, 0])))
    x = np.interp(y, first.WING[:, 0], first.WING[:, 1])
    a, b = OVER.at(x-.166, y), UNDER.at(x-.166, y)
    mid, half = (a[:, 2]+b[:, 2])/2., (a[:, 2]-b[:, 2])/2.+.010
    groove = np.minimum(.016, half*.34)
    rows = []
    turn = np.linspace(math.pi/2., 0., 9)
    for s in (1., -1.):
        part = [np.column_stack((x-.166+.196*math.cos(t)**.80, y, mid+s*np.maximum(half*math.sin(t)**.85, groove))) for t in turn]
        # (Its inside, below the wing's middle, tells the loft which way is out.)
        loft(skin, np.array(part), ["Ash"]*7+["Worn"], [np.array((-9., 4., .2-s*3.))]*9, closed=False, rub=.5)
        back = np.column_stack((x-.020, y, mid+s*groove*.8))
        rows.append(back)
        a, b = part[-1], back
        tri = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat("Seal", tri, np.tile(-Z*s, (len(tri), 1)))
        end = np.array(part)[:, -1]
        i = np.arange(1, len(end)-1)
        skin.flat("Ash", np.stack((np.repeat(end[:1], len(i), 0), end[i], end[i+1]), 1), np.tile(Y, (len(i), 1)))
    up, low = rows
    for j in range(len(y)-1):
        skin.flat("Rose" if 3.25 < y[j] < 4.55 else "Seal", [(up[j], up[j+1], low[j+1]), (up[j], low[j+1], low[j])], np.tile(X, (2, 1)))


def radiator(c, skin, s, seam):
    """Long fins along the sweep in a pan sunk into the wing, under three straps."""
    aft = lambda y: float(np.interp(y, [q[1] for q in seam], [q[0] for q in seam]))+.10
    fore = lambda y: lead(y)-s-.13
    n = 11
    for i in range(n):
        t = (i+.5)/n
        line = [(fore(y)+(aft(y)-fore(y))*t, y) for y in np.linspace(3.95, 5.64, 12)]
        k.bar(c, skin, line, [(-.005, -.022), (.005, -.022), (.005, .003), (.003, .005), (-.003, .005), (-.005, .003)], "Gun", fine=.12, rub=.55, dirt=.2)
    # Between the fins the coolant's own pipes show, across them.
    for y0 in np.arange(4.14, 5.56, .110):
        k.tube(skin, k.route(c, [(fore(y0)-.02, y0, -.0155), (aft(y0)+.02, y0, -.0155)], .06), .0050, "Straw", 6, .5, .4)
    for y0 in (4.36, 4.80, 5.24):
        a, b = (fore(y0)+.035, y0), (aft(y0+.08)-.035, y0+.08)
        k.bar(c, skin, [a, b], [(-.028, .000), (.028, .000), (.028, .010), (.022, .016), (-.022, .016), (-.028, .010)], "Slate", fine=.05, rub=.7, shade=True)
        k.bolts(c, skin, [(a[0]-.018, a[1]), (b[0]+.018, b[1])], .016, .007)
    # Where the coolant comes in: a round trunk along the root, with a bolted cap in its middle.
    a, b = (fore(3.93)+.045, 3.93), (aft(4.05)-.045, 4.05)
    k.bar(c, skin, [a, b], [(-.036, -.022), (.036, -.022), (.036, -.004), (.026, .008), (.010, .013), (-.010, .013), (-.026, .008), (-.036, -.004)], "Stone", fine=.05, rub=.6, shade=True)
    m = ((a[0]+b[0])/2., (a[1]+b[1])/2.)
    k.relief(c, skin, k.soft(k.rect(m[0]-.075, m[0]+.075, m[1]-.048, m[1]+.048), .020), k.low(.022, -.015, .005), "Slate", shade=False)
    k.bolts(c, skin, [(m[0]+u, m[1]+v) for u in (-.052, .052) for v in (-.028, .028)], .022, .006)


def wing(skin):
    """Port wing. Two shells that fold against each other, each with a hard front edge; the flaps hang on arms one can see."""
    rear = lambda y: lead(y)-.70*(lead(y)-trail(y))
    slot = .70, .727      # (the gap before the flaps, in shares of the chord)

    def across(y0, g):
        """A joint across the outer wing runs square to its swept front edge, not along the flight."""
        y = y0+.30*g
        return lead(y)-g*(lead(y)-trail(y)), y
    for c, over in ((OVER, True), (UNDER, False)):
        main = "Ash" if over else "Graphite"
        f = np.linspace(0., 1., 40)**1.35
        bare, ys = first.OVER if over else first.UNDER, np.linspace(1.0, 7.72, 60)
        bare.grid(skin, "Seal", np.append(f[f < slot[0]-.01], slot[0]), ys, .020)
        bare.grid(skin, "Seal", np.append(slot[1], f[f > slot[1]+.01]), ys, .020)
        # The gap before the flaps is a gap: two walls and a floor a hand below.
        deep = lambda y: np.interp(y, (1., 4., 6.4, 7.72), (.10, .075, .045, .030))
        sides = []
        for g in slot:
            p, n, _, _ = bare.frame(np.column_stack((np.full(60, g), ys)))
            sides.append((p-n*.020, p-n*(.020+deep(ys))[:, None], n))
        for (a0, a1, n), way in ((sides[0], -X), (sides[1], X)):
            q = np.concatenate((np.stack((a0[:-1], a0[1:], a1[1:]), 1), np.stack((a0[:-1], a1[1:], a1[:-1]), 1)))
            skin.flat("Seal", q, np.tile(way, (len(q), 1)))
        a, b = sides[0][1], sides[1][1]
        q = np.concatenate((np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)))
        skin.flat("Seal", q, np.tile(sides[0][2][:-1], (2, 1)))
        top, foot, nose_ = .010, -.022, .165
        edge = lambda a, b, off: [(lead(y)-off, y) for y in np.linspace(a, b, 9)]
        # The front cap in four lengths, bolted, a tone of its own.
        for y0, y1 in ((1.30, 3.02), (3.18, 4.62), (4.63, 6.05), (6.06, 7.06)):
            cap = .27 if y1 < 6.5 else .20
            lay(c, skin, [*edge(y0, y1, nose_), *edge(y0, y1, nose_+cap)[::-1]], "Slate", top+.005, r=.02, foot=foot, edge=.008)
            k.flush(c, skin, [(lead(y)-nose_-cap*.5, y) for y in np.linspace(y0+.10, y1-.10, max(2, int((y1-y0)/.34)))], top+.005, .0065)
        # Inner shell, outer shell. One long joint in the outer one follows the spar.
        s = nose_+.27+.006
        ys = np.linspace(1.04, 3.02, 18)
        flow = list(zip(pchip(np.array((1.04, 1.3, 1.7, 2.3, 3.02)), np.array((2.2, .5, -1.0, -1.85, -2.18)), ys), ys))
        lay(c, skin, [*edge(1.04, 3.02, s), *flow[::-1]], main, top, r=.05, foot=foot)
        aft = [(x-.004, y) for x, y in flow if y > 1.35]      # (what lies further in is inside the body)
        lay(c, skin, [*aft, (rear(3.02), 3.02), (rear(aft[0][1]), aft[0][1])], main, top, r=.05, foot=foot)
        # Over the root a second skin: the spar's cover, drawn out to a point towards the bow, bolted along both edges.
        if over:
            y = np.linspace(1.62, 2.72, 12)
            inner = np.interp(y, (1.62, 2.0, 2.72), (.62, .30, .10))
            cover = [*[(lead(b)-s-.12-a*.5, b) for a, b in zip(inner, y)], *[(float(np.interp(b, ys, [f_[0] for f_ in flow]))+.16+a*.4, b) for a, b in zip(inner[::-1], y[::-1])]]
            lay(c, skin, cover, "Slate", top+.026, r=.07, foot=top-.004, edge=.016, gap=0.)
            k.flush(c, skin, k.along(k.soft(np.array(cover), .07), .055, .30, chart=c), top+.026, .0075, "Steel")
        # Outer wing: two shells along the sweep. In the fore one lies the radiator.
        g = lambda y: float(np.interp(y, (3.18, 4.6, 6.30), (.475, .50, .565)))
        seam = [(lead(y)-g(y)*(lead(y)-trail(y)), y) for y in np.linspace(3.18, across(6.05, .565)[1], 16)]
        field = [(lead(y)-s-.13, y) for y in np.linspace(3.86, 5.62, 9)]+[(x+.10, y) for x, y in seam[::-1] if 3.98 < y < 5.80]
        lay(c, skin, [*edge(3.18, across(6.05, .2)[1], s), *seam[::-1]], main, top, r=.05, foot=foot, holes=[(k.soft(np.array(field), .07), [k.Ring(0., top, rub=.7), k.Ring(.005, top-.005, rub=.5), k.Ring(.012, -.019, "Graphite", dirt=.8)], "Seal")] if over else ())
        lay(c, skin, [*[(x-.004, y) for x, y in seam], across(6.05, slot[0]), (rear(3.18), 3.18)], main, top, r=.05, foot=foot)
        if over:
            radiator(c, skin, s, seam)
        split = lambda y: lead(y)-.475*(lead(y)-trail(y))
        _fold(c, skin, over)
        door(c, skin, ((split(2.35)+rear(2.35))/2.+.10, 2.35), (.62, .36), top, main, r=.06)
        jet(c, skin, (lead(6.72)-.62, 6.70), (.24, .14))
        # Outside: the cut tip, dark, with aerials under it.
        lay(c, skin, [*edge(across(6.06, .2)[1], 7.06, nose_+.206), (trail(7.06)+.06, 7.06), across(6.245, .97), across(6.245, slot[0]), across(6.06, slot[0])], "Slate", top, r=.03, foot=foot)
        lay(c, skin, [*edge(7.08, 7.68, .06), (trail(7.68)+.04, 7.68), (trail(7.08)+.05, 7.08)], "Graphite", top, r=.03, foot=foot)
        lay(c, skin, [(lead(7.0)-.42, 6.985), (trail(7.0)+.30, 6.985), (trail(7.0)+.30, 7.035), (lead(7.0)-.42, 7.035)], "Wine", top+.002, r=.02, foot=top-.004, edge=.002)
        # Flaps: each a shell of its own with a real slot before it and a hard thin edge behind.
        for (y0, y1), (q0, q1) in (((1.72, 3.02), (0, 0)), ((3.18, 4.70), (0, 1)), ((4.73, 6.235), (1, 1))):
            at = lambda y, on, v: across(y, v) if on else (lead(y)-v*(lead(y)-trail(y)), y)
            v = slot[1]+.001
            a, b, d, e = at(y0, q0, v), at(y1, q1, v), at(y1, q1, .955), at(y0, q0, .955)
            lay(c, skin, [a, b, d, e], "Slate" if over else "Graphite", .008, r=.02, foot=foot, edge=.008)
            lay(c, skin, [(e[0]-.006, e[1]), (d[0]-.006, d[1]), at(y1, q1, .997), at(y0, q0, .997)], "Stone", .004, r=0., foot=-.010, edge=.004, gap=.003)
            k.bar(c, skin, [(a[0]+.004, a[1]+.02), (b[0]+.004, b[1]-.02)], [(-.012, -.05), (.012, -.05), (.012, -.006), (.004, .002), (-.012, .002)], "Stone", fine=.08, rub=.8)
            for t in (.22, .78):
                y = y0+(y1-y0)*t
                x = rear(y)
                k.bar(c, skin, [(x+.34, y), (x-.26, y)], [(-.058, -.012), (.058, -.012), (.056, .010), (.044, .030), (.020, .040), (-.020, .040), (-.044, .030), (-.056, .010)], "Slate", fine=.04, rub=.5, shade=True, taper=(.30, .24))
    # The closed rear and tip of the first wing.
    y = np.linspace(1., 7.72, 80)
    a, b = first.OVER.at(np.ones_like(y), y), first.UNDER.at(np.ones_like(y), y)
    t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
    skin.flat("Carbon", t, np.tile(-X, (len(t), 1)))
    f = np.linspace(0., 1., 40)
    a, b = first.OVER.at(f, np.full_like(f, 7.72)), first.UNDER.at(f, np.full_like(f, 7.72))
    t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
    skin.flat("Wine", t, np.tile(Y, (len(t), 1)))
    bull(skin)


def _blade(blade, out):
    """A blade in metres: x, and the way up it."""
    root, tip, z0, z1, front, rear, _ = blade
    long = math.hypot(tip-root, z1-z0)
    at = first._fin(blade, out)
    fore, aft = (lambda u: np.interp(u/long, *zip(*front))), (lambda u: np.interp(u/long, *zip(*rear)))

    def there(x, u):
        x, u = np.broadcast_arrays(np.asarray(x, float), np.asarray(u, float))
        v = np.clip(u, 0., long)
        return at((fore(v)-x)/(fore(v)-aft(v)), v/long)
    c = Surface(there, (.16, .20), 1.)
    side = np.array((0., (z1-z0)/long, -(tip-root)/long))*out
    _, n, _, _ = c.frame([((fore(long*.5)+aft(long*.5))/2., long*.5)])
    c.side = 1. if n[0]@side > 0. else -1.
    return c, fore, aft, long, side


def fins(skin):
    """Port blade and keel. The blade grows out of a collar, its rear third turns; the keel is one plain piece."""
    old = Skin()
    first._fins(old)
    for tone in ("Seal", "Carbon", "Stone", "Worn"):      # (dark core, closed ends, the hard front edge)
        for p, n in zip(old.p.get(tone, []), old.n.get(tone, [])):
            skin.tris(tone, p, n)
    for out in (1., -1.):
        c, fore, aft, long, _ = _blade(first.BLADE, out)
        hinge = lambda u: fore(u)+(aft(u)-fore(u))*.62
        line = lambda f, a, b, off=0.: [(float(f(u))-off, u) for u in np.linspace(a, b, 8)]
        top = long-.10
        lay(c, skin, [*line(fore, .30, top, .18), *line(hinge, .30, top, -.02)[::-1]], "Slate", .012, r=.05, foot=-.010)
        lay(c, skin, [*line(hinge, .34, top, .035), *line(aft, .34, top, -.07)[::-1]], "Ash", .010, r=.04, foot=-.010)
        lay(c, skin, [*line(aft, .34, top, -.066), *line(aft, .34, top, -.006)[::-1]], "Stone", .006, r=0., foot=-.008, edge=.004, gap=.003)
        lay(c, skin, [*line(fore, top+.012, long-.006, .16), *line(aft, top+.012, long-.006, -.02)[::-1]], "Wine", .010, r=.02, foot=-.008, edge=.006)
        # The collar at its foot: two steps, then the hull.
        for u0, u1, high, tone in ((.02, .27, .030, "Graphite"), (-.0, .10, .055, "Slate")):
            lay(c, skin, [*line(fore, max(u0, .02), u1, .22), *line(aft, max(u0, .02), u1, -.10)[::-1]], tone, high, r=.03, foot=-.02, edge=.014)
        k.flush(c, skin, [(x, .19) for x in np.linspace(float(fore(.19))-.42, float(aft(.19))+.24, 9)], .030, .0075, "Steel")
        for u in (.52, long-.32):
            x = float(hinge(u))
            k.bar(c, skin, [(x+.20, u), (x-.24, u)], [(-.034, -.01), (.034, -.01), (.034, .016), (.022, .034), (-.022, .034), (-.034, .016)], "Gun", fine=.05, rub=.6, taper=(.14, .14))


# Engines, mouths, guns ---------------------------------------------------------------------------------------------------

def exhaust(skin):
    """Round-cornered nozzles: the petals of the first, over their collar two rings of shells, a joint, and the rams of the petals."""
    centre, wide, high, power, x = (1.02, .25), .50, .335, 4.2, -8.80
    old = Skin()
    ship_lines.nozzle(old, x, centre, wide, high, power, long=1.15, petals=18, reach=1.95, rings=5)
    for tone in old.p:      # (its struts stood off like needles; a collar covers the roots of the petals instead)
        for p, n in zip(old.p[tone], old.n[tone]):
            m = p.mean(1)[:, 0]-x
            keep = (m > .50) | (np.ptp(p[:, :, 0], axis=1) > .30) if tone == "Steel" else np.ones(len(p), bool)
            skin.tris(tone, p[keep], n[keep])
    fine = np.linspace(0., math.tau, 1441)
    ring = lambda t, at: ship_lines._oval(t, at, centre, wide*1.10+.055, high*1.10+.055, power)
    way = np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(ring(fine, 0.), axis=0), axis=1))))
    long = way[-1]

    def there(a, v):
        a, v = np.broadcast_arrays(np.asarray(a, float), np.asarray(v, float))
        p = ring(np.interp(np.mod(v, long), way, fine).reshape(-1), 0.).reshape(*v.shape, 3)
        return p*(0., 1., 1.)+a[..., None]*X
    c = Surface(there, (1., .035), 1.)
    p, n, _, _ = c.frame([(x+1.2, .3)])
    c.side = 1. if n[0]@(p[0]-np.array((x+1.2, *centre))) > 0. else -1.
    n = 12
    for x0, x1, top, tone in ((x+.98, x+1.30, .012, "Slate"), (x+.70, x+.965, .024, "Gun")):
        for i in range(n):
            lay(c, skin, k.rect(x0, x1, long*i/n+.004, long*(i+1)/n-.004), tone, top, r=.02, foot=-.004, edge=.008, gap=.0)
    # A sleeve within the thickness of the petals: no light comes through between them.
    q = np.linspace(0., math.tau, 241)
    sleeve = [ship_lines._oval(q, x+a, centre, wide*m-.012, high*m-.012, power) for a, m in ((.030, 1.), (.17, 1.004), (.34, 1.006), (.70, 1.))]
    for inward in (False, True):
        first._tube(skin, sleeve, "Seal", inward=inward)
    # The collar: thick shells, each over a petal and a half, with the pins the petals turn on.
    for i in range(n):
        lay(c, skin, k.rect(x+.36, x+.69, long*i/n+.004, long*(i+1)/n-.004, (.05, .0, .0, .05)), "Slate", .014, r=.02, foot=-.085, edge=.010, gap=.0)
        k.bolts(c, skin, [(x+.62, long*(i+t)/n) for t in (.25, .75)], .014, .008)


class _Duct:
    """The lines of the intake and of what lies behind it: a round-cornered tunnel that swells round the main leg and runs out along the belly."""
    at = np.array((-5.45, -4.4, -3.4, -2.4, -.8, .7, 2.05))
    form = np.array(((1.66, .17, .07, .04), (1.72, .08, .33, .17), (1.75, .00, .47, .27), (1.72, -.055, .51, .305), (1.52, -.09, .455, .285), (1.49, -.105, .45, .285), (1.49, -.105, .44, .275)))
    lip = 1.90

    def __init__(self):
        self.turn = np.linspace(0., math.tau, 721)
        loop = self.ring(-2.4)
        self.way = np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))))
        self.chart = Surface(self._there, (.16, .04), 1.)
        n = self.chart.frame([(-2.4, self.way[-1]*.75)])[1]
        self.chart.side = 1. if n[0]@-Z > 0. else -1.

    def ring(self, x, grow=0., q=None, rake=0.):
        q = self.turn if q is None else np.asarray(q)
        y, z, w, h = (v[..., None] for v in np.moveaxis(pchip(self.at, self.form, np.asarray(x, float)), -1, 0))
        c, s = np.cos(q), np.sin(q)
        dy, dz = np.sign(c)*np.abs(c)**.62, np.sign(s)*np.abs(s)**.62
        up = np.asarray(x, float)[..., None] if np.ndim(x) else x
        return np.stack(np.broadcast_arrays(up+rake*dz*.30, y+(w+grow)*dy, z+(h+grow)*dz), -1)

    def _there(self, a, v):
        a, v = np.broadcast_arrays(np.asarray(a, float), np.asarray(v, float))
        q = np.interp(np.mod(v, self.way[-1]), self.way, self.turn).reshape(-1)
        y, z, w, h = pchip(self.at, self.form, a.reshape(-1)).T
        c, s = np.cos(q), np.sin(q)
        dy, dz = np.sign(c)*np.abs(c)**.62, np.sign(s)*np.abs(s)**.62
        rake = .30*smooth(a.reshape(-1), .4, self.lip-.2)
        return np.column_stack((a.reshape(-1)+rake*dz, y+w*dy, z+h*dz)).reshape(*a.shape, 3)


DUCT = _Duct()


def intake(skin):
    """A round-cornered mouth under each shoulder: a thick lip raked back, shells that run out along the belly, in the throat a fan."""
    c, ring, way, lip = DUCT.chart, DUCT.ring, DUCT.way, DUCT.lip
    _, (x0, x1, v0, v1) = doorway("gear_port")
    vs = np.unique(np.concatenate((np.linspace(0., v0, 58), np.linspace(v0, v1, 7), np.linspace(v1, way[-1], 18))))
    for a, v in ((np.linspace(DUCT.at[0]+.02, x0, 12), vs), (np.linspace(x0, x1, 12), vs[vs <= v0]), (np.linspace(x0, x1, 12), vs[vs >= v1]), (np.linspace(x1, lip-.20, 24), vs)):
        c.grid(skin, "Seal", a, v, .016)
    # Shells from the lip along the shoulder that hides the leg: a long one outside, one towards the body, the door between them.
    lo, hi, end = way[-1]*.46, way[-1]*1.04, DUCT.at[0]
    lay(c, skin, [(end+.55, lo+.10), (-.50, lo), (-.34, v0-.006), (end+.30, v0-.006)], "Ash", .010, r=.04, foot=-.016)
    lay(c, skin, [(end+.30, v1+.006), (-.34, v1+.006), (-.50, hi), (end+.55, hi-.10)], "Ash", .010, r=.04, foot=-.016)
    lay(c, skin, [(end+.30, v0+.002), (x0-.004, v0+.002), (x0-.004, v1-.002), (end+.30, v1-.002)], "Ash", .010, r=.03, foot=-.016)
    lay(c, skin, [(x1+.004, v0+.002), (-.332, v0+.002), (-.332, v1-.002), (x1+.004, v1-.002)], "Ash", .010, r=.03, foot=-.016)
    lay(c, skin, [(-.494, lo), (lip-.24, lo), (lip-.24, hi), (-.494, hi), (-.326, v1), (-.326, v0)], "Ash", .010, r=.04, foot=-.016)
    well(skin, "gear_port", .045)
    door(c, skin, (.85, way[-1]*.76), (.50, .26), .010, "Ash")
    # The lip: round, a hand thick, bright where stones hit it.
    n_ = 72
    q = np.linspace(0., math.tau, n_+1)[:-1]
    rows = [ring(lip-.235, .012, q, 1.), ring(lip-.10, .014, q, 1.)]
    for i in range(1, 9):
        a = i*math.pi/9.
        rows.append(ring(lip-.03+.030*math.sin(a), .014-.027*(1.-math.cos(a)), q, 1.))
    rows += [ring(lip-.16, -.042, q, 1.), ring(lip-.55, -.060, q, .6)]
    p = np.array(rows)
    d, e = np.gradient(p, axis=0), np.roll(p, -1, 1)-np.roll(p, 1, 1)
    m = k.unit(np.cross(d, e))
    m = m*(1. if m[1, 0]@(p[1, 0]-p[1].mean(0)) > 0. else -1.)
    j = (np.arange(n_)+1) % n_
    for i in range(len(p)-1):
        tone = "Stone" if i < 9 else "Seal"
        for tri in (((i, None), (i, j), (i+1, j)), ((i, None), (i+1, j), (i+1, None))):
            skin.tris(tone, np.stack([p[u] if w is None else p[u][w] for u, w in tri], 1), np.stack([m[u] if w is None else m[u][w] for u, w in tri], 1), np.tile((.8 if 3 < i < 8 else .3, .1), (n_, 3, 1)))
    # The throat, a hub and its blades.
    inner = [ring(lip-.55, -.060, q, .6), ring(.75, -.070, q), ring(.45, -.075, q)]
    first._tube(skin, inner, "Seal", inward=True)
    o = np.array((.50, 1.49, -.105))
    k.lathe(skin, o, X, [(.115, 0.), (.115, .02), (.095, .09), (.055, .15), (0., .17)], "Gun", 28, .4, .3)
    for a in np.arange(18)*math.tau/18.:
        way_ = Y*math.cos(a)+Z*math.sin(a)
        reach = .20 if abs(math.sin(a)) > .7 else .29
        k.prism(skin, o+way_*(.10+reach/2.), way_, k.unit(np.cross(way_, X)+X*.7), k.rect(-reach/2., reach/2., -.035, .035, .004), .008, "Gun", .002)
    back = ring(.45, -.075, q)
    i = np.arange(1, n_-1)
    skin.flat("Seal", np.stack((np.repeat(back[:1], len(i), 0), back[i], back[i+1]), 1), np.tile(X, (len(i), 1)))


def guns(skin):
    """The pods in the bend of the wing, each with two clamps. (The guns of the nose are in its face.)"""
    n = 44
    a = np.linspace(0., math.tau, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    ring = lambda x, w, u, d, g=0.: np.column_stack((np.full(n, x), 3.14+(w+g)*np.sign(c)*np.abs(c)**.72, .46+(np.where(s > 0., u, d)+g)*np.sign(s)*np.abs(s)**.72))
    at = np.array((-3.6, -2.6, -1.4, -.4, .06))
    size = np.array(((.02, .02, .03), (.17, .10, .13), (.265, .14, .215), (.262, .14, .205), (.225, .13, .180)))
    here = lambda x: pchip(at, size, np.array(x))
    xs = np.concatenate((np.linspace(-3.58, -2.6, 9), np.linspace(-2.45, .06, 12)))
    mids = lambda v: [np.array((x, 3.14, .46)) for x in v]
    loft(skin, [ring(x, *here(x)) for x in xs], "Ash", mids(xs))
    # The mouth: a rounded lip, the shroud of the barrel in the dark.
    lip = [ring(.06+.028*math.sin(q), *here(.06), -.028*(1.-math.cos(q))) for q in np.linspace(0., math.pi, 9)]
    loft(skin, lip, "Stone", [np.array((-.4, 3.14, .46))]*4+[np.array((.02, 3.14, .46))]*5, rub=.8)
    deep = [lip[-1], ring(-.30, *here(.06), -.075)]
    first._tube(skin, deep, "Seal", inward=True)
    i = np.arange(1, n-1)
    skin.flat("Seal", np.stack((np.repeat(deep[1][:1], len(i), 0), deep[1][i], deep[1][i+1]), 1), np.tile(X, (len(i), 1)))
    for x in (-.22, -1.40):
        w = here(x)
        band = [ring(x+u, *w, g) for u, g in ((-.050, -.01), (-.048, .010), (-.036, .017), (.036, .017), (.048, .010), (.050, -.01))]
        loft(skin, band, "Gun", mids([x]*6), rub=.7)


def lamps(skin):
    old = Skin()
    first._lights(old)
    skin.add(old)


# What the game moves -------------------------------------------------------------------------------------------------------

def hatch(skin=None):
    """The lid of the port service bay, shut: one shell, its catches, and the frame inside it."""
    skin = Outside(5) if skin is None else skin
    old = first.hatch(Skin())
    for tone in old.p:      # (the frame inside and the inner face)
        for p, n in zip(old.p[tone], old.n[tone]):
            c = first.BODY_AT.frame(np.column_stack((p.mean(1)[:, 0], np.full(len(p), sum(HATCH[2:])/2.))))[1]
            if tone == "Graphite" or n.mean() == 9.:
                keep = np.sum(n.mean(1)*c, 1) < .2
                skin.tris(tone, p[keep], n[keep])
    c = BACK
    a0, a1, s0, s1 = HATCH
    q = [*c.line(s0, a0, a1, .004), *c.line(s1, a1, a0, -.004)]
    lay(c, skin, q, "Ash", .012, r=.05, foot=-.030, by=.045, screws=.34)
    for x in (a0+.62, a1-.62):
        k.latch(c, skin, (x, float(c.of(x, s0))+.10), .012, math.pi/2.)
    door(c, skin, ((a0+a1)/2., -1.12), (.70, .30), .012, "Ash", r=.07)
    return skin


def canopy_frame():
    """What moves with the glass: one hoop behind it, slim sills, in front only a seal."""
    skin = Outside(6)
    c = BACK
    v = abs(float(c.of(GLASS[0]+.030, 3.)))
    k.bar(c, skin, [(GLASS[0]+.030, -v), (GLASS[0]+.030, v)], [(-.030, -.040), (.030, -.040), (.030, .004), (.020, .014), (-.020, .014), (-.030, .004)], "Graphite", fine=.025, rub=.6)
    # (In front the glass has no frame, only its seal.)
    v = abs(float(c.of(GLASS[1]-.012, 3.)))
    k.bar(c, skin, [(GLASS[1]-.012, -v), (GLASS[1]-.012, v)], [(-.012, -.040), (.012, -.040), (.012, .002), (.008, .006), (-.008, .006), (-.012, .002)], "Seal", fine=.025, rub=.2)
    for s in (3., 7.):
        k.bar(c, skin, c.line(s, GLASS[0]+.03, GLASS[1]-.03, .012 if s < 5. else -.012), [(-.013, -.036), (.013, -.036), (.013, .004), (.007, .010), (-.007, .010), (-.013, .004)], "Graphite", fine=.05, rub=.6)
    return skin


canopy_glass, pistons, piston = first.canopy_glass, first.pistons, first.piston
HINGE, OPEN = first.HINGE, first.OPEN
LAMPS = {"Lamp", "Port", "Stbd", "Drive", "Amber", "Rose"}


class Outside(k.Plating):
    """Her outer paints have names of their own: they read the wear in the vertex colours, which the cockpit does not have."""

    def _copy(self, points, normals):
        out = Outside()
        half = super()._copy(points, normals)
        out.p, out.n, out.c = half.p, half.n, half.c
        return out

    def add_to(self, doc, name, palette, prefix="TYA_"):
        for part in (self.p, self.n, self.c):      # (the kit's collar on a union has the Wyvern's orange)
            part["Wine"] = part.get("Wine", [])+part.pop("Ember", [])
            if not part["Wine"]:
                del part["Wine"]
        lit = k.Plating()
        for paint in LAMPS & set(self.p):
            for part, own in ((self.p, lit.p), (self.n, lit.n), (self.c, lit.c)):
                own[paint] = part.pop(paint)
        more = lit.add_to(doc, name+"_lamps", palette) if lit.p else {}
        return {**super().add_to(doc, name, palette, prefix), **more}


def outside():
    skin = Outside(3)
    for piece in (_dark, nose, flank, cowls, belly, wing, fins, exhaust, intake, guns, lamps):
        piece(skin)
    other = skin.mirrored()
    for part in (other.p, other.n, other.c):
        part["Stbd"] = part.pop("Port")
    # (To starboard the lid of the bay is a fixed cover, over the same dark skin.)
    lid = Outside(5)
    hatch(lid)
    first.BODY_AT.grid(lid, "Seal", np.linspace(HATCH[0], HATCH[1], 28), np.linspace(HATCH[2], HATCH[3], 9), .034)
    whole = Outside(9)
    well(whole, "gear_nose", .15)
    face(whole)
    back(whole)
    bay = Skin()
    first._bay(bay)
    whole.add(bay)
    return skin.add(other).add(lid.mirrored()).add(whole)


if __name__ == "__main__":
    print(outside().count(), "triangles")
