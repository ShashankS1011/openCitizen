"""Hulls, blades and engine nozzles in plates, for the ships after the Shrike. NumPy only, metres, +X forward, +Y port, +Z up.

A body is a table of half sections along the ship, the same six knots as on the Shrike: middle of the belly, its edge, chine,
shoulder, edge of the spine, middle of the top. A blade (wing, fin, strut) is a table of chords. Both give charts that
shrike_skin.Surface lays plates on.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from .shrike_hull import _corner, _round, _tube, skin_box
    from .shrike_skin import Surface, pchip, smooth
except ImportError:
    from shrike_hull import _corner, _round, _tube, skin_box
    from shrike_skin import Surface, pchip, smooth

X, Y, Z = np.eye(3)
ROUND = (0., .07, .014, .055, .10, .22)


class Body:
    """rows: x, y_b, z_bel, y_ch, z_ch, y_s, z_s, y_sp, z_sp, z_top. middle: (x, y) of the centreline.

    arch: (x, height) of a canopy over the shoulders; it takes over from the corners within over[0] and leaves within over[1].
    """

    def __init__(self, rows, middle=((0., 0.),), broken=ROUND, arch=None, over=None, step=(.14, .125), curve=(.82, .92)):
        self.rows = np.array(sorted(rows), float)
        self.middle, self.broken = np.array(sorted(middle), float), np.asarray(broken, float)
        self.arch, self.over, self.curve = None if arch is None else np.array(sorted(arch), float), over, curve
        self.port = Surface(lambda x, s: self._half(x, s, 1.), step, side=-1.)
        self.starboard = Surface(lambda x, s: self._half(x, s, -1.), step, side=1.)
        self.halves = (self.port, self.starboard)
        # From one side over the top to the other (s from 0 to 10), and across the belly from chine to chine (s from -2 to 2).
        self.back = Surface(self._over, step, side=-1.)
        self.under = Surface(self._below, step, side=-1.)

    @property
    def aft(self):
        return self.rows[0, 0]

    @property
    def bow(self):
        return self.rows[-1, 0]

    def line(self, x):
        m = self.middle
        return pchip(m[:, 0], m[:, 1], x) if len(m) > 1 else np.full_like(np.asarray(x, float), m[0, 1])

    def section(self, x, s):
        """x and (y from the centreline, z) of the port half."""
        x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
        k = pchip(self.rows[:, 0], self.rows[:, 1:], x)
        zero = np.zeros_like(x)
        knots = np.stack([np.stack(c, -1) for c in ((zero, k[..., 1]), (k[..., 0], k[..., 1]), (k[..., 2], k[..., 3]), (k[..., 4], k[..., 5]), (k[..., 6], k[..., 7]), (zero, k[..., 8]))], -2)
        at = np.clip(np.rint(s), 0, 5).astype(int)
        pick = lambda i: np.take_along_axis(knots, np.clip(i, 0, 5)[..., None, None].repeat(2, -1), -2)[..., 0, :]
        t = ((s-at)*2.)[..., None]
        over = zero if self.arch is None else smooth(x, *self.over[0])*(1.-smooth(x, *self.over[1]))
        broken = (self.broken[at]*np.where(at == 3, 1.-np.minimum(1., 5.*over), 1.))[..., None]
        q, p, r = pick(at), pick(at-1), pick(at+1)
        p = np.where((at == 0)[..., None], pick(np.ones_like(at))*(-1., 1.), p)
        r = np.where((at == 5)[..., None], pick(np.full_like(at, 4))*(-1., 1.), r)
        yz = _corner(p, q, r, broken, t)
        if self.arch is not None:
            a = np.clip((s-3.)/2., 0., 1.)*math.pi/2.
            top = pchip(self.arch[:, 0], self.arch[:, 1], x)
            arch = np.stack((k[..., 4]*np.cos(a)**self.curve[0], k[..., 5]+(top-k[..., 5])*np.sin(a)**self.curve[1]), -1)
            w = (over*(s > 3.))[..., None]
            yz = yz*(1.-w)+arch*w
        return x, yz

    def _half(self, x, s, side):
        x, yz = self.section(x, s)
        return np.stack((x, self.line(x)+side*yz[..., 0], yz[..., 1]), -1)

    def _over(self, x, s):
        x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
        x, yz = self.section(x, np.where(s > 5., 10.-s, s))
        return np.stack((x, self.line(x)+np.where(s > 5., -1., 1.)*yz[..., 0], yz[..., 1]), -1)

    def _below(self, x, s):
        x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
        x, yz = self.section(x, np.abs(s))
        return np.stack((x, self.line(x)+np.sign(s)*yz[..., 0], yz[..., 1]), -1)

    def dark(self, skin, windows=(), depth=.014, across=.16):
        """The skin under the plates, on both sides. windows: (x0, x1, s0, s1) that stay open."""
        a = sorted({self.aft, self.bow, *(w[0] for w in windows), *(w[1] for w in windows)})
        for half in self.halves:
            for a0, a1 in zip(a[:-1], a[1:]):
                shut = sorted((w[2], w[3]) for w in windows if w[0] < a1-1.e-6 and w[1] > a0+1.e-6)
                s0 = 0.
                for lo, hi in (*shut, (5., 5.)):
                    if lo > s0+1.e-6:
                        half.grid(skin, "Seal", np.linspace(a0, a1, max(3, int((a1-a0)/across))), np.linspace(s0, lo, max(2, int((lo-s0)*8))), depth)
                    s0 = max(s0, hi)

    def end(self, skin, x, paint, bulge=.004):
        """Closes the section at x with a flat face."""
        s = np.linspace(0., 10., 121)
        edge = self._over(np.full_like(s, x), s)
        way = X if x > self.rows[:, 0].mean() else -X
        tip = np.tile(edge.mean(0)+way*bulge, (len(s)-1, 1))
        skin.flat(paint, np.stack((edge[:-1], edge[1:], tip), 1), np.tile(way, (len(s)-1, 1)))

    def moulding(self, skin, start, paint="Graphite", s0=0., s1=5.):
        """The nose in one piece from start forwards: a window for sensors has no plates on it."""
        x = start+.009+(self.bow-.0005-start-.009)*np.sin(np.linspace(0., math.pi/2., 46))
        s = np.unique(np.concatenate([np.linspace(k, k+1., 13) for k in range(5)]))
        s = s[(s >= s0) & (s <= s1)]
        for half in self.halves:
            half.grid(skin, paint, x, s)
            p, n, _, _ = half.frame(np.stack((np.full_like(s, x[0]), s), 1))
            low = p-n*.014
            skin.flat(paint, np.concatenate([np.stack((p[:-1], p[1:], low[1:]), 1), np.stack((p[:-1], low[1:], low[:-1]), 1)]), np.tile(-X, (2*len(s)-2, 1)))


def plate(at, skin, a0, a1, s0, s1, tone, **kw):
    return at.panel(skin, [(a0, s0), (a1, s0), (a1, s1), (a0, s1)], tone, **kw)


def ribs(skin, at, paint, a0, a1, s0, s1, n, high=.030, wide=.45):
    """A field of upright fins in a well: a radiator."""
    for k in range(n):
        a = a0+(a1-a0)*(k+.5-wide/2.)/n
        plate(at, skin, a, a+(a1-a0)/n*wide, s0, s1, paint, gap=0., edge=.006, deep=.012, lift=high)


class Blade:
    """rows: front edge (x, y, z), rear edge (x, y, z), half thickness, from the root to the tip. Chart: share of the chord, metres of span."""

    def __init__(self, rows, step=(.05, .18), full=.34, tail=.07, belly=.85):
        self.rows = np.array(rows, float)
        mid = (self.rows[:, :3]+self.rows[:, 3:6])/2.*(0., 1., 1.)
        self.span = np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))))
        self.full, self.tail, self.belly = full, tail, belly
        n = np.cross(X, np.gradient(mid, self.span, axis=0))
        self.up = n/np.linalg.norm(n, axis=1)[:, None]
        if self.up[0]@(Z+.01*Y) < 0.:
            self.up = -self.up
        self.over, self.beneath = (Surface(lambda f, u, k=k: self.at(f, u, k), step) for k in (1., -1.))
        for face, k in ((self.over, 1.), (self.beneath, -1.)):
            _, n, _, _ = face.frame([(.45, self.tip*.5)])
            face.side = 1. if n[0]@self.normal(np.array(self.tip*.5))*k > 0. else -1.
        self.faces = (self.over, self.beneath)

    @property
    def tip(self):
        return float(self.span[-1])

    def of(self, u, k):
        return np.stack([np.interp(u, self.span, self.rows[:, i]) for i in k], -1)

    def normal(self, u):
        n = np.stack([np.interp(u, self.span, self.up[:, i]) for i in range(3)], -1)
        return n/np.linalg.norm(n, axis=-1, keepdims=True)

    def chord(self, u):
        return float(np.linalg.norm(self.of(u, (0, 1, 2))-self.of(u, (3, 4, 5))))

    def at(self, f, u, face):
        f, u = np.broadcast_arrays(np.asarray(f, float), np.asarray(u, float))
        g, v = np.clip(f, 0., 1.), np.clip(u, 0., self.tip)
        a, b = self.of(v, (0, 1, 2)), self.of(v, (3, 4, 5))
        high = np.where(g < self.full, np.sin(np.pi/2.*(g/self.full)**.80), 1.-(1.-self.tail)*np.clip((g-self.full)/(1.-self.full), 0., 1.)**1.75)
        # (Beyond the ends it runs straight on, for the derivatives there.)
        out = np.stack([np.gradient(self.rows[:, i], self.span)[-1]*(u > self.tip)+np.gradient(self.rows[:, i], self.span)[0]*(u < 0.) for i in (0, 1, 2)], -1)
        return a+(b-a)*f[..., None]+out*(u-v)[..., None]+self.normal(v)*(high*self.of(v, (6,))[..., 0]*(1. if face > 0. else self.belly)*face)[..., None]

    def dark(self, skin, depth=.011):
        for face in self.faces:
            face.grid(skin, "Seal", np.linspace(0., 1., 40)**1.35, np.linspace(0., self.tip, max(6, int(self.tip/.14))), depth)

    def shut(self, skin, rear="Carbon", tip="Carbon"):
        """Trailing edge and tip."""
        u = np.unique(np.concatenate((np.linspace(0., self.tip, 60), self.span)))
        f = np.linspace(0., 1., 40)
        for a, b, way, tone in ((self.over.at(np.ones_like(u), u), self.beneath.at(np.ones_like(u), u), -X, rear),
                                (self.over.at(f, np.full_like(f, self.tip)), self.beneath.at(f, np.full_like(f, self.tip)), (self.rows[-1, :3]-self.rows[-2, :3])*(0., 1., 1.), tip)):
            t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
            skin.flat(tone, t, np.tile(way, (len(t), 1)))

    def lead(self, back, u):
        """The share of the chord that lies `back` metres behind the front edge."""
        return min(back/self.chord(u), .30)

    def row(self, u0, u1, g):
        """Outline points along the span from u0 to u1 at g(u), with one wherever an edge bends."""
        return [(g(u), u) for u in np.unique(np.concatenate((np.linspace(u0, u1, 5), self.span[(self.span > u0) & (self.span < u1)])))]

    def armour(self, skin, u0, u1, back=.17, thick=(1., .5), glow=None):
        """A front edge that shows how thick the plating is: two lips and a dark channel, lit between glow[0] and glow[1]."""
        u = np.unique(np.concatenate((np.linspace(u0, u1, 60), self.span[(self.span > u0) & (self.span < u1)])))
        lead = self.of(u, (0, 1, 2))
        f = np.array([self.lead(back, k) for k in u])
        up, th = self.normal(u), np.interp(u, (u0, u1), thick)[:, None]
        for face, side in zip(self.faces, (1., -1.)):
            hind, n = face.at(f, u), up*side
            rows = [hind+n*.001, lead-X*.020+n*.050*th, lead+X*.030+n*.040*th, lead+X*.036+n*.017*th, lead-X*.045+n*.013*th]
            for (a, b), way, tone in zip(zip(rows[:-1], rows[1:]), (n+X*.1, n+X*.35, X+n*.1, -n), ("Stone", "Stone", "Worn", "Seal")):
                t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
                skin.flat(tone, t, np.concatenate((way[:-1], way[:-1])))
            for k, way in ((0, lead[0]-lead[1]), (-1, lead[-1]-lead[-2])):
                p = np.array([q[k] for q in rows])
                i = np.arange(1, len(p)-1)
                skin.flat("Stone", np.stack((np.repeat(p[:1], len(i), 0), p[i], p[i+1]), 1), np.tile(way, (len(i), 1)))
        a, b = lead-X*.040+up*.015*th, lead-X*.040-up*.015*th
        for k in range(len(lead)-1):
            tone = "Rose" if glow and glow[0] <= (u[k]+u[k+1])/2. < glow[1] else "Seal"
            skin.flat(tone, [(a[k], a[k+1], b[k+1]), (a[k], b[k+1], b[k])], np.tile(X, (2, 1)))


def loop(x, centre, wide, high, power=2., n=56):
    """A rounded outline across the ship. power 2: an ellipse, more: a box with round corners."""
    return _oval(np.arange(n)*math.tau/n+math.pi/n, x, centre, wide, high, power)


def _oval(t, x, centre, wide, high, power):
    c, s = np.cos(t), np.sin(t)
    return np.column_stack((np.full(len(t), x), centre[0]+wide*np.sign(c)*np.abs(c)**(2./power), centre[1]+high*np.sign(s)*np.abs(s)**(2./power)))


def _quads(a, b):
    return np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])


def nozzle(skin, x, centre, wide, high, power=2., *, long=1.5, petals=14, collar=1.10, rings=6, glow="Drive", reach=.98):
    """An engine as one looks into it from behind: a bolted collar, petals in the colours of heat with gaps between them, a
    ribbed throat that goes in for `long` metres, and at its end the flame holder.

    x: the end of the petals; everything lies ahead of it. wide, high: half the mouth. reach: where the collar meets the hull.
    """
    mid = np.array((0., *centre))
    ring = lambda at, k, d=0.: loop(at, centre, wide*k+d, high*k+d, power)
    _tube(skin, [ring(x+reach, collar, .045), ring(x+.66, collar, .055), ring(x+.63, collar, .040)], "Graphite")
    _tube(skin, [ring(x+.63, collar, .040), ring(x+.63, collar, -.010)], "Worn")
    _tube(skin, [ring(x+.63, collar, -.010), ring(x+.44, collar, .0), ring(x+.42, collar, -.012), ring(x+.42, .93)], "Carbon")
    ends = loop(x+.628, centre, wide*collar+.016, high*collar+.016, power, 2*petals)
    for p in ends:
        a = np.arange(6)*math.tau/6
        r = p-X*.008+np.column_stack((np.zeros(6), np.cos(a)*.013, np.sin(a)*.013))
        skin.flat("Steel", [(r[0], r[i], r[i+1]) for i in range(1, 5)], np.tile(-X, (4, 1)))
        for i in range(6):
            q, w = r[i], r[(i+1) % 6]
            skin.flat("Steel", [(q, w, w+X*.010), (q, w+X*.010, q+X*.010)], np.tile((q+w)/2.-p, (2, 1)))
    # Petals of equal length around the mouth, whatever its shape.
    fine = np.linspace(0., math.tau, 721)
    along = np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(_oval(fine, 0., centre, wide, high, power), axis=0), axis=1))))
    share = lambda f: np.interp(np.asarray(f)*along[-1], along, fine)
    for k in range(petals):
        t = share((k+np.linspace(.035, .965, 9))/petals)
        arch = .014*np.sin(np.pi*np.linspace(0., 1., 9))[:, None]
        rib = lambda at, m, d=0.: (lambda p: p+(p-mid-X*at)/np.linalg.norm(p-mid-X*at, axis=1)[:, None]*(arch+d))(_oval(t, at, centre, wide*m, high*m, power))
        outer = [rib(x+.50, 1.045), rib(x+.32, 1.06), rib(x+.17, 1.045), rib(x+.06, 1.02), rib(x, 1.)]
        inner = [rib(x, 1., -.024), rib(x+.17, .985, -.026), rib(x+.50, .945, -.026)]
        for a, b, paint in zip(outer[:-1], outer[1:], ("Graphite", "Gun", "Straw", "Blued")):
            q = _quads(a, b)
            skin.flat(paint, q, (q.mean(1)-mid)*(0., 1., 1.))
        skin.flat("Worn", _quads(outer[-1], inner[0]), np.tile(-X, (16, 1)))
        for a, b, paint in zip(inner[:-1], inner[1:], ("Blued", "Scorched")):
            q = _quads(a, b)
            skin.flat(paint, q, (mid-q.mean(1))*(0., 1., 1.))
        for edge, turn in ((0, 1.), (-1, -1.)):
            p = np.array([o[edge] for o in outer]+[i[edge] for i in inner])
            i = np.arange(1, len(p)-1)
            skin.flat("Seal", np.stack((np.repeat(p[:1], len(i), 0), p[i], p[i+1]), 1), np.tile((outer[1][0]-outer[1][-1])*turn, (len(i), 1)))
        # The strut that moves the petal.
        root, u = outer[1][4], (outer[1][4]-mid)*(0., 1., 1.)
        u = u/np.linalg.norm(u)
        turn = np.array([X, np.cross(u, X), u])
        skin_box(skin, root+X*.02+u*.026, (.22, .026, .024), "Steel", turn)
        skin_box(skin, root+X*.12+u*.030, (.06, .052, .036), "Carbon", turn)
    # Throat: a liner in hoops, darker the deeper it goes, then the flame holder before a glowing screen.
    at, size = np.linspace(x+.44, x+long, rings+1), np.linspace(.950, .80, rings+1)
    for k in range(rings):
        a, b, r, q = at[k], at[k+1], size[k], size[k+1]
        _tube(skin, [ring(a, r), ring(b-.05, q, .012), ring(b-.03, q, -.022), ring(b, q, -.022)], "Straw" if k == 0 else "Scorched" if k < 4 else "Carbon", inward=True)
    end, last = x+long, size[-1]
    for k in range(3):
        r = last*(.80-.26*k)
        w = .075*min(1., wide/.6)
        _tube(skin, [ring(end-.10, r, w), ring(end-.15, r, w*.5), ring(end-.10, r)], "Gun")
        _tube(skin, [ring(end-.10, r), ring(end-.04, r, w*.5), ring(end-.10, r, w)], "Scorched")
    for t in share((np.arange(6)+.5)/6.):
        d = (_oval(np.array([t]), 0., centre, wide, high, power)[0]-mid)*last
        way = d/np.linalg.norm(d)
        skin_box(skin, mid+X*(end-.085)+d*.5, (.045, np.linalg.norm(d), .030), "Gun", np.array([X, way, np.cross(X, way)]))
    mouth = ring(end, last)
    i = np.arange(1, len(mouth)-1)
    skin.flat(glow, np.stack((np.repeat(mouth[:1], len(i), 0), mouth[i], mouth[i+1]), 1), np.tile(-X, (len(i), 1)))


def snout(skin, body, lenses=((-.42, .10), (0., .13), (.42, .10)), lip="Stone"):
    """The blunt end of a nose: a lip as thick as the plating, and behind it, sunk in, the seeker's windows."""
    s = np.linspace(0., 10., 121)
    edge = body._over(np.full_like(s, body.bow-.0005), s)
    c = (edge.min(0)+edge.max(0))/2.
    half = (edge.max(0)-edge.min(0))/2.
    ring = lambda by, dx: c+(edge-c)*np.maximum(0., 1.-by/np.maximum(half, 1.e-3)*(0., 1., 1.))+X*dx
    rows = [edge, ring(.012, .012), ring(.030, .012), ring(.036, .004), ring(.036, -.060)]
    for a, b, tone in zip(rows[:-1], rows[1:], (lip, lip, "Worn", "Seal")):
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat(tone, t, np.tile(X*.6, (len(t), 1))+(t.mean(1)-c)*(0., 1., 1.)*(-3. if tone == "Seal" else 3.))
    back = rows[-1]
    skin.flat("Carbon", np.stack((back[:-1], back[1:], np.tile(back.mean(0), (120, 1))), 1), np.tile(X, (120, 1)))
    room = half[2]-.050
    for y, r in lenses:
        r = min(r, room)
        o = c+Y*y*half[1]*1.35-X*.060
        disc = lambda d, q: _round((o[1], o[2]), q, o[0]+d, 24)
        _tube(skin, [disc(.0, r), disc(.040, r), disc(.044, r-.010)], "Gun")
        _tube(skin, [disc(.044, r-.010), disc(.020, r-.016)], "Seal", inward=True)
        p = disc(.020, r-.016)
        skin.flat("Optic", np.stack((np.repeat(p[:1], 22, 0), p[1:23], p[2:24]), 1), np.tile(X, (22, 1)))
    for k in (-1., 1.):
        for q in (-.68, -.22, .22, .68):
            skin_box(skin, c+Y*q*half[1]-X*.045+Z*k*room*.86, (.020, .10, .012), "Slate")
