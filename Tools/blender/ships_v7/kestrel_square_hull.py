"""The outside of the Kestrel in flat planes: the square, straight-lined ship of the first builder with the calm surfaces of
the Shrike. NumPy only, metres, +X forward, +Y port, +Z up.

A slab of a back with a wedge in front, to port a boom that ends in a chisel with the crew of two under flat panes, to
starboard a heavier one that ends in the block of the rail guns. Everything runs in long straight lines; where two planes
meet the edge is sharp and has a seam of its own. Engines, gear, guns, turret and airlock stay where the first hull had them.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from .flat_lines import Prism, Vane, bar, box8, lines, outlet, slab
    from .shrike_hull import _round, _tube, skin_box
    from .shrike_skin import Skin
except ImportError:
    from flat_lines import Prism, Vane, bar, box8, lines, outlet, slab
    from shrike_hull import _round, _tube, skin_box
    from shrike_skin import Skin

X, Y, Z = np.eye(3)
GLASS = (6.40, 9.50, 11.00, 13.00)      # hoop behind, hoop between the seats, fold of the windscreen, its foot
NOZZLES = {"port": (-15.18, (3.10, .88), .60), "stbd": (-13.78, (-3.75, .96), .60)}
RAILS, MUZZLE = ((-5.08, .56), (-4.52, .56)), 15.95
CHEEKS = ((11.75, -6.22, .48), (10.90, -3.50, .36))
TURRET = (10.45, -4.80, -.44)
GEAR = ((10.20, 3.80), (-4.60, 3.80), (-3.80, -4.80), (5.80, -4.80))
LOCK = (3.15, 5.15, 1.05)               # the well of the airlock in the belly: x from, to, half-width
NOSE, TIP = 14.30, 14.57                # where the planes of the crew's boom end, and the flat end of the bevels before them
STEP = 5.40                             # where the deck ends and the wedge begins
SLOT = (5.66, 6.26)                     # the slot across the wedge, along the ship
YOKES = (-6.55, -1.25, 3.55)            # the middles of the three yokes that tie the booms to the back

# x, half-width and height of: edge of the belly, chine, shoulder, edge of the top (which is flat). The odd numbers make
# every field between two stations one true plane (to 2 mm): solve again after a change.
CREW = Prism([
    (-13.700, 0.754, +0.204, 1.035, 0.780, 0.783, 1.287, 0.687, 1.569),
    (-9.000, 1.090, -0.335, 1.599, 0.709, 1.073, 1.765, 0.918, 2.221),
    (+3.000, 1.159, -0.439, 1.698, 0.666, 1.110, 1.847, 0.874, 2.545),
    (+6.400, 0.988, -0.374, 1.406, 0.482, 1.012, 1.275, 0.621, 2.427),
    (+9.500, 0.895, -0.328, 1.271, 0.442, 0.981, 1.024, 0.611, 2.117),
    (+11.000, 0.823, -0.261, 1.150, 0.408, 0.894, 0.921, 0.567, 1.889),
    (+13.000, 0.666, -0.144, 0.869, 0.271, 0.634, 0.742, 0.591, 0.871),
    (+14.300, 0.6167, -0.0595, 0.7769, 0.2677, 0.6123, 0.5974, 0.5753, 0.7069)],
    ((-13.70, 3.10), (-9.00, 3.80), (14.30, 3.80)))
GUNS = Prism([
    (-12.300, 0.739, +0.301, 1.058, 0.814, 0.892, 1.464, 0.651, 1.582),
    (-8.000, 1.192, -0.355, 1.846, 0.695, 1.535, 1.907, 0.827, 2.254),
    (+3.000, 1.278, -0.411, 1.944, 0.657, 1.583, 2.064, 0.875, 2.410),
    (+9.000, 1.018, -0.299, 1.558, 0.568, 1.298, 1.580, 0.745, 1.851),
    (+13.000, 0.599, +0.113, 0.848, 0.513, 0.744, 0.915, 0.489, 1.040)],
    ((-12.30, -3.75), (-8.00, -4.80), (13.00, -4.80)))
SPINE = Prism([
    (-12.300, 1.586, +0.292, 1.995, 0.811, 1.916, 1.118, 1.414, 1.575),
    (-8.000, 2.675, -0.480, 3.536, 0.610, 3.144, 2.131, 2.237, 2.957),
    (+5.400, 2.673, -0.499, 3.509, 0.560, 3.090, 2.188, 2.231, 2.970),
    (+10.200, 1.387, +0.063, 1.579, 0.307, 1.570, 0.344, 1.252, 0.633)])
BODIES = (CREW, GUNS, SPINE)

# Front edge, rear edge, half thickness, from the root to the tip: one fold each, straight edges, tips cut off square.
# Their rear edges begin where the booms break towards the engines: one line for both.
WING_P = Vane([(3.90, 4.60, .62, -9.00, 4.60, .62, .40), (1.67, 6.80, .84, -9.10, 6.80, .80, .30), (-2.20, 10.60, .26, -9.27, 10.60, .22, .12)])
WING_S = Vane([(5.40, -5.60, .62, -8.00, -5.60, .62, .44), (1.20, -9.80, 1.10, -8.62, -9.80, 1.04, .32), (-6.60, -17.60, .04, -9.78, -17.60, .02, .13)])
PLATE_P = Vane([(-2.05, 10.62, .50, -9.12, 10.62, .46, .06), (-4.00, 10.74, -.34, -8.90, 10.74, -.36, .05)])
PLATE_S = Vane([(-6.10, -17.62, .42, -9.94, -17.62, .38, .07), (-7.70, -18.08, -.62, -10.20, -18.08, -.64, .05)])
TAIL = Vane([(-7.20, 3.95, 1.80, -11.50, 3.95, 1.80, .17), (-9.90, 4.66, 4.40, -12.20, 4.66, 4.40, .06)])
AERIAL = Vane([(2.60, -5.35, 2.10, -4.10, -5.35, 2.10, .20), (-1.65, -5.95, 5.60, -5.05, -5.95, 5.60, .065)])


def sill(x):
    """Half-width and height of the edge the glass stands on."""
    return lines(CREW.rows, x)[..., 4:6]


def _well(skin, body, x, wide=.52, long=1.95):
    """Doors of a landing leg, and the opening the leg stands in."""
    at, z = body.under, float(body.section(x, 0.)[1][1])
    k = float(np.interp(x, body.rows[:, 0], body.rows[:, 1]))
    s = wide/k
    at.panel(skin, [(x-long/2., -s), (x+long/2., -s), (x+long/2., s), (x-long/2., s)], "Slate", lift=.020, edge=.012, gap=0.)
    at.panel(skin, [(x-.46, -s*.62), (x+.46, -s*.62), (x+.46, s*.62), (x-.46, s*.62)], "Seal", lift=.022, edge=.001, deep=.001, gap=0.)
    c = np.array((x, float(body.line(x)), z-.022))
    for r, tone, d in ((.40, "Carbon", .010), (.31, "Steel", .012), (.27, "Seal", .014)):
        t = np.arange(28)*math.tau/28
        ring = c+np.column_stack((np.cos(t)*r, np.sin(t)*r, np.full(28, -d)))
        i = np.arange(1, 27)
        skin.flat(tone, np.stack((np.repeat(ring[:1], 26, 0), ring[i], ring[i+1]), 1), np.tile(-Z, (26, 1)))


def _pit(skin, corners, out, deep, tone="Seal", slats=0, lean=.5):
    """A sunk opening with these corners: walls, a floor, and slats across it, which run from the first edge to the opposite one."""
    p = np.asarray(corners, float)
    n = np.cross(p[2]-p[0], p[3]-p[1])
    n /= np.linalg.norm(n)*(1. if n@np.asarray(out, float) > 0. else -1.)
    mid = p.mean(0)
    for a, b in zip(p, np.roll(p, -1, 0)):
        skin.flat("Graphite", [(a, b, b-n*deep), (a, b-n*deep, a-n*deep)], np.tile(mid-(a+b)/2., (2, 1)))
    q = p-n*deep
    skin.flat(tone, [(q[0], q[1], q[2]), (q[0], q[2], q[3])], np.tile(n, (2, 1)))
    for k in range(slats):
        t = (k+.5)/slats
        a, b = p[0]+(p[3]-p[0])*t, p[1]+(p[2]-p[1])*t
        way = (p[3]-p[0]+p[2]-p[1])/np.linalg.norm(p[3]-p[0]+p[2]-p[1])
        bar(skin, a-n*deep*.42, b-n*deep*.42, .035, deep*.62, "Carbon", up=n+way*lean)


def _skin(skin, body, cuts, tones, *, glass=None, belly="Skid", windows=(), bare=()):
    """The plates of one body: long fields between the cuts, a grey belly, a pale line along the chine."""
    body.dark(skin, windows)
    for half in body.halves:
        for s0, s1, tone in ((2., 3., "Slate"), (3., 4., "Ash")):
            for a0, a1 in zip(cuts[:-1], cuts[1:]):
                if s0 == 3. and glass and a0 >= glass[0]-1.e-6 and a1 <= glass[1]+1.e-6:
                    continue
                half.lay(skin, a0, a1, s0, s1, tones.get((a0, s0), tone))
        for a0, a1 in zip(cuts[:-1], cuts[1:]):
            half.lay(skin, a0, a1, 1., 2., belly)
    for a0, a1 in zip(cuts[:-1], cuts[1:]):
        if (a0, a1) not in bare and not (glass and a0 >= glass[0]-1.e-6 and a1 <= glass[1]+1.e-6):
            body.back.lay(skin, a0, a1, 4., 6., tones.get((a0, 4.), "Ash"))


def _ledge(skin, half, a0, a1, out=.10, high=.10, tone="Stone", run=1.5):
    """A straight strake along the chine that stands off the flank and throws a hard shadow on what is below it. Over the last
    stretch it runs out to a point: cut off square it looked like a strip that had been stuck on."""
    cuts = sorted({a0, a1-run, a1, *(k for k in half.folds[0] if a0 < k < a1)})
    size = lambda u: float(np.clip((a1-u)/run, .04, 1.))
    for u0, u1 in zip(cuts[:-1], cuts[1:]):
        a, b = half.at(np.array((u0, u1)), np.array((2., 2.)))
        side = np.array((0., math.copysign(1., a[1]-half.at(np.array(u0), np.array(5.))[1]), 0.))
        rows = [np.array([p+side*out*k+Z*high*.30*k, p+side*out*k-Z*high*.55*k, p-side*.05*k-Z*high*.55*k, p-side*.05*k+Z*high*1.1*k]) for p, k in ((a, size(u0)), (b, size(u1)))]
        _tube(skin, rows, tone, cap=(0, -1))


def _under(skin, body, cuts, skip=()):
    for a0, a1 in zip(cuts[:-1], cuts[1:]):
        if (a0, a1) not in skip:
            body.under.lay(skin, a0, a1, -1., 1., "Skid")
    # In its own shade only a light underside is seen at all: a middle grey, dark where the fields meet, one long pair of doors in every second one.
    for a in cuts[1:-1]:
        body.under.panel(skin, [(a-.045, -.96), (a+.045, -.96), (a+.045, .96), (a-.045, .96)], "Slate", lift=.012, edge=.006, gap=0.)
    for a0, a1 in list(zip(cuts[:-1], cuts[1:]))[1::2]:
        if (a0, a1) not in skip and a1-a0 > 1.6 and not any(a0-1. < x < a1+1. for x, _ in GEAR):
            m, l = (a0+a1)/2., min(a1-a0-.8, 2.6)/2.
            for v0, v1 in ((-.62, -.04), (.04, .62)):
                body.under.panel(skin, [(m-l, v0), (m+l, v0), (m+l, v1), (m-l, v1)], "Skid", lift=.020, edge=.010, gap=0.)


def _face(skin, b):
    """The end of the nose: bevels as broad as a hand on every side, and in the flat face between them a low deep bay for the
    seeker, with a landing lamp at each end."""
    y = float(b.line(NOSE))
    ring = b._over(np.full(9, NOSE), np.arange(1., 10.))
    c = ring.mean(0)
    at = lambda x, wide, high: np.column_stack((np.full(9, x), c[1]+(ring[:, 1]-c[1])*wide, c[2]+(ring[:, 2]-c[2])*high))
    i = np.arange(9)
    j = (i+1) % 9

    def band(a, d, tones, way):
        for k, tone in zip(i, tones):
            q = np.array([(a[k], a[j[k]], d[j[k]]), (a[k], d[j[k]], d[k])])
            skin.flat(tone, q, way((a[k]+a[j[k]])/2., q))
    outwards = lambda m, q: np.tile((m-c)*(0., 1., 1.)+X*.05, (2, 1))
    inwards = lambda m, q: np.tile(-(m-c)*(0., 1., 1.), (2, 1))
    ahead = lambda m, q: np.tile(X, (2, 1))
    # (A groove where the plates of the boom end.)
    lip, root, end = at(NOSE+.012, .985, .985), at(NOSE+.024, .985, .985), at(TIP, .80, .62)
    tones = ("Skid", "Slate", "Ash", "Ash", "Ash", "Ash", "Slate", "Skid", "Skid")
    band(ring, lip, ("Seal", )*9, outwards)
    band(lip, root, ("Seal", )*9, outwards)
    band(root, end, tones, outwards)
    frame, mouth, floor = at(TIP, .775, .585), at(TIP, .64, .36), at(TIP-.17, .62, .34)
    band(end, frame, ("Stone", )*9, ahead)
    band(frame, mouth, ("Graphite", )*9, ahead)
    band(mouth, floor, ("Seal", )*9, inwards)
    k = np.arange(1, 8)
    skin.flat("Carbon", np.stack((np.repeat(floor[:1], 7, 0), floor[k], floor[k+1]), 1), np.tile(X, (7, 1)))
    # Three eyes in square housings, the largest in the middle.
    z = float(floor[:, 2].min()+floor[:, 2].max())/2.
    high = float(np.ptp(floor[:, 2]))/2.
    for dy, w, r, out in ((0., .088, .070, .125), (-.185, .062, .044, .085), (.185, .062, .044, .085)):
        q = lambda x, w_, h_: box8(x, (y+dy, z), w_, h_, .018)
        x0 = TIP-.17
        w1, h1 = w, min(w, high*.92)
        _tube(skin, [q(x0, w1, h1), q(x0+out-.012, w1, h1), q(x0+out, w1-.012, h1-.012)], "Slate")
        front = q(x0+out, w1-.012, h1-.012)
        m = np.arange(1, 7)
        skin.flat("Graphite", np.stack((np.repeat(front[:1], 6, 0), front[m], front[m+1]), 1), np.tile(X, (6, 1)))
        eye = (y+dy, z)
        _tube(skin, [_round(eye, r, x0+out, 20), _round(eye, r, x0+out+.016, 20), _round(eye, r-.010, x0+out+.016, 20)], "Steel")
        _tube(skin, [_round(eye, r-.010, x0+out+.016, 20), _round(eye, (r-.010)*.75, x0+out+.022, 20), _round(eye, .004, x0+out+.026, 20)], "Optic")
    # Landing lamps: a dark housing with two narrow bars of light. A whole bright plate would glare white in full sun.
    for side in (-1., 1.):
        slab(skin, [(TIP-.10, y+side*a, z+h) for a, h in ((.315, -high*.76), (.395, -high*.76), (.425, 0.), (.395, high*.76), (.315, high*.76))], "Slate", X, gap=0., edge=.008, deep=.06, lift=.0)
        for h in (-.36, .36):
            slab(skin, [(TIP-.099, y+side*a, z+high*h+k) for a, k in ((.328, -.014), (.392, -.014), (.392, .014), (.328, .014))], "Lamp", X, gap=0., edge=.004, deep=.004, lift=.006)


def _crew(skin):
    b = CREW
    _skin(skin, b, (-13.70, -12.2, -9.0, -3.0, 3.0, 6.40, 9.50, 11.00, 13.0, NOSE), {(-13.70, 2.): "Graphite", (-13.70, 3.): "Graphite", (-13.70, 4.): "Graphite"},
          glass=(6.40, 13.0), windows=((6.40, 13.0, 3., 5.), ))
    _under(skin, b, (-13.70, -9., -5.6, -3.6, 3., 9.2, 11.2, 13., NOSE))
    _face(skin, b)
    for half in b.halves:
        _ledge(skin, half, 5.3 if half is b.port else 10.6, NOSE-.12)
    _ledge(skin, b.port, -13.4, -9.0)
    b.close(skin, -13.70, "Seal")
    # Inside, under the foot of the windscreen, the flank has a face as well: the second seat looks past the first one's shelf at it.
    for half in b.halves:
        for a0, a1 in ((10.90, 11.95), (11.95, 13.05)):
            q = half.at(np.array((a0, a1, a1, a0)), np.array((2.02, 2.02, 2.98, 2.98)))
            _, n, _, _ = half.frame(np.array([[(a0+a1)/2., 2.5]]))
            q = q-n[0]*.018
            skin.flat("Seal", [(q[0], q[1], q[2]), (q[0], q[2], q[3])], np.tile(-n[0], (2, 1)))
    for x, _ in GEAR[:2]:
        _well(skin, b, x)
    # Along each edge of the top a beam as thick as the armour, and between them the sunk field over the engine.
    for side in (4.04, 5.62):
        b.back.lay(skin, -8.9, 2.9 if side < 5. else -7.1, side, side+.34, "Slate", lift=.10, edge=.03, gap=0.)
    for k in np.linspace(-8.4, -3.4, 26):
        b.back.panel(skin, [(k, 4.46), (k+.11, 4.46), (k+.11, 5.54), (k, 5.54)], "Graphite", lift=.05, edge=.006, gap=0.)


def _guns(skin):
    b = GUNS
    _skin(skin, b, (-12.30, -10.8, -8.0, -2.6, 3.0, 9.0, 13.0), {(-12.30, 2.): "Graphite", (-12.30, 3.): "Graphite", (-12.30, 4.): "Graphite"})
    _under(skin, b, (-12.30, -8., -4.8, -2.8, 3., 4.8, 6.8, 9., 13.0))
    b.close(skin, -12.30, "Seal")
    b.close(skin, 13.0, "Carbon")
    for half in b.halves:
        _ledge(skin, half, 7.1 if half is b.starboard else 10.4, 12.9)
    _ledge(skin, b.starboard, -12.0, -8.0)
    for x, _ in GEAR[2:]:
        _well(skin, b, x)
    for side in (4.04, 5.62):
        b.back.lay(skin, -7.9, 2.9 if side > 5. else -7.1, side, side+.34, "Slate", lift=.10, edge=.03, gap=0.)
    for k in np.linspace(-7.5, -3.6, 21):
        b.back.panel(skin, [(k, 4.46), (k+.11, 4.46), (k+.11, 5.54), (k, 5.54)], "Graphite", lift=.05, edge=.006, gap=0.)
    # The block of the rail guns: a square shroud that stands off the end of the boom, open in front.
    c = (-4.80, .56)
    r = lambda x, w, h, k=.07: box8(x, c, w, h, k)
    _tube(skin, [r(12.4, .66, .30), r(13.10, .66, .30), r(14.55, .60, .25)], "Slate", cap=(0,))
    _tube(skin, [r(14.55, .60, .25), r(14.55, .54, .19)], "Worn")
    _tube(skin, [r(14.55, .54, .19), r(14.20, .52, .17)], "Seal", inward=True)
    p = r(14.20, .52, .17)
    i = np.arange(1, 7)
    skin.flat("Seal", np.stack((np.repeat(p[:1], 6, 0), p[i], p[i+1]), 1), np.tile(X, (6, 1)))
    for y, z in RAILS:
        q = lambda x, w, h, k=.02: box8(x, (y, z), w, h, k)
        _tube(skin, [q(14.1, .085, .10), q(15.62, .078, .092)], "Graphite")
        for x in (14.86, 15.20, 15.50):
            _tube(skin, [q(x, .08, .095), q(x, .104, .118), q(x+.09, .104, .118), q(x+.09, .08, .095)], "Gun")
        _tube(skin, [q(15.62, .078, .092), q(15.62, .115, .125), q(MUZZLE-.01, .108, .118), q(MUZZLE-.01, .074, .036)], "Slate")
        _tube(skin, [q(MUZZLE-.01, .074, .036), q(15.6, .068, .032)], "Seal", inward=True)
        m = q(15.6, .068, .032)
        skin.flat("Seal", np.stack((np.repeat(m[:1], 6, 0), m[i], m[i+1]), 1), np.tile(X, (6, 1)))
    # Rotary guns in square housings on both flanks.
    for x, y, z in CHEEKS:
        side = -1. if y < -4.8 else 1.
        o = lambda at, w, h, dy=0.: box8(at, (y-side*dy, z), w, h, .05)
        _tube(skin, [o(x-4.4, .06, .10, .30), o(x-3.2, .24, .22, .06), o(x-.62, .24, .22), o(x-.40, .20, .18)], "Slate", cap=(0,))
        _tube(skin, [o(x-.40, .20, .18), o(x-.40, .155, .140)], "Worn")
        _tube(skin, [o(x-.40, .155, .140), o(x-.75, .145, .130)], "Seal", inward=True)
        q = o(x-.75, .145, .130)
        skin.flat("Seal", np.stack((np.repeat(q[:1], 6, 0), q[i], q[i+1]), 1), np.tile(X, (6, 1)))
        for k in range(5):
            a = k*math.tau/5.
            at = (y+.062*math.cos(a), z+.062*math.sin(a))
            _tube(skin, [_round(at, .022, x-.75, 12), _round(at, .022, x-.015, 12), _round(at, .017, x-.010, 12)], "Gun")
            _tube(skin, [_round(at, .017, x-.010, 12), _round(at, .012, x-.060, 12)], "Seal", inward=True)
    # The collar the turret hangs in: eight-sided.
    x, y, z = TURRET
    ring = lambda r, h: np.column_stack((x+r*np.cos((np.arange(8)+.5)*math.tau/8), y+r*np.sin((np.arange(8)+.5)*math.tau/8), np.full(8, h)))
    rows = np.array([ring(.70, -.10), ring(.68, -.30), ring(.60, -.40), ring(.57, z-.004)])
    for a, c, tone in zip(rows[:-1], rows[1:], ("Slate", "Graphite", "Carbon")):
        t = np.concatenate([np.stack((a, np.roll(a, -1, 0), np.roll(c, -1, 0)), 1), np.stack((a, np.roll(c, -1, 0), c), 1)])
        skin.flat(tone, t, t.mean(1)-np.array((x, y, z+.4)))
    skin.flat("Seal", np.stack((np.repeat(rows[-1][:1], 6, 0), rows[-1][i], rows[-1][i+1]), 1), np.tile(-Z, (6, 1)))


def _yoke(skin, x0, x1):
    """A cross member over the whole ship: from the top of one boom over the deck to the top of the other, a hand higher than the plates."""
    def path(x):
        c, g, b = lines(CREW.rows, x), lines(GUNS.rows, x), lines(SPINE.rows, x)
        yc, yg = float(CREW.line(x)), float(GUNS.line(x))
        a, d = float(c[7])+.13, float(g[7])+.13
        e = float(b[7])+.21
        return np.array([(x, yc+.10, a-.13), (x, yc-.02, a), (x, yc-float(c[6])+.08, a), (x, 2.20, e), (x, -2.20, e), (x, yg+float(g[6])-.08, d), (x, yg+.02, d), (x, yg-.10, d-.13)])
    cut = .05
    top0, top1 = path(x0+cut), path(x1-cut)
    low0, low1 = path(x0)-Z*cut, path(x1)-Z*cut
    for tone, a, b, way in (("Ash", top0, top1, Z), ("Ash", low0, top0, Z-X), ("Ash", low1, top1, Z+X), ("Graphite", low0-Z*.55, low0, -X), ("Graphite", low1-Z*.55, low1, X)):
        for k in range(7):
            skin.flat(tone, [(a[k], a[k+1], b[k+1]), (a[k], b[k+1], b[k])], np.tile(way, (2, 1)))
    # Where it sits on the booms and turns down from the deck: a row of heavy bolts under covers.
    for k, (i, j, f) in enumerate(((2, 3, .16), (2, 3, .84), (4, 5, .16), (4, 5, .84))):
        a, b = top0[i]+(top0[j]-top0[i])*f, top1[i]+(top1[j]-top1[i])*f
        n = np.cross(top1[i]-top0[i], top0[j]-top0[i])
        n /= np.linalg.norm(n)*(1. if n[2] > 0. else -1.)
        bar(skin, a+(b-a)*.12+n*.012, a+(b-a)*.88+n*.012, .13, .05, "Slate", up=n, cut=.012)


def _spine(skin):
    b = SPINE
    q = LOCK[2]/2.70
    # The wedge: right under the edge of the deck one long slot breathes for the plant behind; below it a heavy plate covers
    # two thirds of the width, and in the bare third beside it lies the bay of the sensors.
    n0, n1 = SLOT
    part = 5.36
    b0, b1, s0, s1 = 8.05, 9.45, part+.10, 5.84
    _skin(skin, b, (-12.30, -10.6, -8.0, -1.3, STEP, n0, n1, 10.20), {(-12.30, 2.): "Graphite", (-12.30, 3.): "Slate", (-12.30, 4.): "Slate"}, bare=((n0, n1), (n1, 10.20)),
          windows=((LOCK[0], LOCK[1], 0., q), (n0, n1, 4.10, 5.), (b0, b1, 10.-s1, 10.-s0)))      # (to port the plate covers it)
    for at in b.halves:
        at.lay(skin, n0, n1, 4., 4.10, "Ash")
    p = b.back.at(np.array((n1, n1, n0, n0)), np.array((4.10, 5.90, 5.90, 4.10)))
    _pit(skin, p[[1, 2, 3, 0]], X+Z, .40, slats=15, lean=0.)
    b.back.lay(skin, n1, 9.84, 4., part, "Ash", lift=.034, edge=.026, deep=.09)      # (higher, its shadow along the whole edge broke into teeth)
    b.back.lay(skin, 9.84, 10.20, 4., part, "Slate")
    for a0, a1, c0, c1 in ((n1, b0, part, 6.), (b0, b1, part, s0), (b0, b1, s1, 6.), (b1, 10.20, part, 6.)):
        b.back.lay(skin, a0, a1, c0, c1, "Slate")
    p = b.back.at(np.array((b1, b1, b0, b0)), np.array((s0, s1, s1, s0)))
    _pit(skin, p, X+Z, .16, "Carbon")
    # In the bay: a square window that looks ahead and down, and two small boxes beside it.
    o, u, v = p.mean(0), (p[1]-p[0])/np.linalg.norm(p[1]-p[0]), (p[3]-p[0])/np.linalg.norm(p[3]-p[0])
    n = np.cross(v, u)
    n = n if n[2] > 0. else -n
    foot = o-n*.16
    box = lambda c, w, h, tall, tone: slab(skin, [c+u*i*w+v*j*h for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], tone, n, gap=0., edge=.02, deep=0., lift=tall)
    wide = np.linalg.norm(p[1]-p[0])/2.
    box(foot-u*wide*.30, wide*.50, .46, .13, "Graphite")
    box(foot-u*wide*.30+n*.13, wide*.36, .32, .012, "Optic")
    for k in (-.32, .06, .40):
        box(foot+u*wide*.62+v*k, wide*.20, .14, .09, "Slate")
    _under(skin, b, (-12.30, -8., -1.3, 2.6, STEP+.3, 10.20), skip=((2.6, STEP+.3), ))
    for half in b.halves:
        half.lay(skin, LOCK[0], LOCK[1], q, 1., "Skid")
    for a0, a1 in ((2.60, LOCK[0]), (LOCK[1], STEP+.3)):
        b.under.lay(skin, a0, a1, -1., 1., "Skid")
    b.close(skin, 10.20, "Seal")
    # The dark front breathes: broad blades across it and two posts, or it looks like an empty slot.
    ring = b._over(np.full(9, 10.20), np.arange(1., 10.))
    half = ring[:4][np.argsort(ring[:4, 2])]
    wide = lambda z: float(np.interp(z, half[:, 2], np.abs(half[:, 1])))
    low, top = float(ring[:, 2].min()), float(ring[:, 2].max())
    for k in range(5):
        z = low+(top-low)*(k+.5)/5.
        w = min(wide(z-.03), wide(z+.03))-.07
        bar(skin, (10.235, -w, z), (10.235, w, z), .085, .022, "Slate", up=Z+X*.75)
    for y in (-.52, .52):
        bar(skin, (10.225, y, low+.03), (10.225, y, top-.03), .05, .05, "Graphite", up=X)
    # The deck: four slabs of armour with a trench between them, and in front the slot that breathes, under their edge.
    high = lambda x: float(np.interp(x, b.rows[:, 0], b.rows[:, 8]))
    w = .48
    bays = [(a+w, c-w) for a, c in zip(YOKES[:-1], YOKES[1:])]
    for side in (1., -1.):
        for a0, a1 in (*bays, (YOKES[-1]+w, STEP+.16)):
            y0, y1 = side*.78, side*2.19
            h0, h1 = high(a0), high(min(a1, STEP))
            slab(skin, [(a0, y0, h0), (a1, y0, h1), (a1, y1, h1), (a0, y1, h0)], "Slate", Z, gap=.012, edge=.045, deep=.15, lift=.15)
    for a0, a1 in (*bays, (YOKES[-1]+w, STEP+.10)):
        for k in np.arange(a0+.10, a1-.15, .20):
            slab(skin, [(k, -.70, high(k)), (k+.10, -.70, high(k)), (k+.10, .70, high(k)), (k, .70, high(k))], "Graphite", Z, gap=0., edge=.006, deep=.02, lift=.07)
    for x in YOKES:
        _yoke(skin, x-w, x+w)
    # Between the back and the booms a shelf at the height of their shoulders, so that nothing gapes.
    for body, side, a1, dz in ((CREW, 1., 3.0, -.22), (GUNS, -1., 5.2, -.16)):
        for a0, c in zip((-8., -3.9, 1.05), (-3.9, 1.05, a1)):
            pts = []
            for x_, inner in ((a0, True), (c, True), (c, False), (a0, False)):
                r = lines(body.rows, x_)
                edge = float(body.line(x_))-side*float(r[6])
                z_ = min(float(r[7]), high(x_))+dz
                pts.append((x_, side*2.30 if inner else edge+side*.25, z_))
            slab(skin, pts, "Graphite", Z, gap=.004, edge=.010, deep=.05)
    # The lip of the wedge.
    p = b._over(np.full(9, 10.20), np.arange(1., 10.))
    for a, c in zip(p[:-1], p[1:]):
        bar(skin, a+X*.02, c+X*.02, .10, .06, "Stone", up=np.cross(X, c-a))
    _stern(skin, b)


def _stern(skin, b):
    """The flat end of the back: a well as deep as an arm, in it the gear that takes a barge in tow, and a cooler on each side."""
    x, deep = -12.30, .52
    edge = b._over(np.full(9, x), np.arange(1., 10.))
    c = (edge.min(0)+edge.max(0))/2.
    grow = lambda k, dx: np.column_stack((np.full(9, x+dx), *(c+(edge-c)*k)[:, 1:].T))
    _tube(skin, [edge, grow(.995, -.035), grow(.90, -.035)], "Stone")
    _tube(skin, [grow(.90, -.035), grow(.885, deep)], "Graphite", inward=True)
    back = grow(.885, deep)
    i = np.arange(1, 8)
    skin.flat("Seal", np.stack((np.repeat(back[:1], 7, 0), back[i], back[i+1]), 1), np.tile(-X, (7, 1)))
    half = np.argsort(back[:, 2])
    side = lambda z: float(np.interp(z, back[half, 2], np.abs(back[half, 1])))-.05      # (how wide the well is at a height)
    low, high = back[:, 2].min()+.07, back[:, 2].max()-.07
    # The coolers: upright fins that lean outwards at the top as the wall does, between two rails.
    for s in (1., -1.):
        for k in range(15):
            y = .54+k*.075
            z0, z1 = low, high
            while z1 > low+.2 and side(z1) < y+.03:
                z1 -= .02
            while z0 < z1-.2 and side(z0) < y+.03:
                z0 += .02
            if z1-z0 > .25:
                skin_box(skin, (x+.27, s*y, (z0+z1)/2.), (.40, .016, z1-z0), "Scorched" if k % 5 else "Steel")
        for z in (low+.24, high-.30):
            skin_box(skin, (x+.09, s*(.50+side(z))/2., z), (.045, side(z)-.50, .05), "Slate")
    # The tow gear: a housing between two cheeks, the drum with its line, and the hook folded up against it.
    m = (low+high)/2.
    for s in (1., -1.):
        skin_box(skin, (x+.22, s*.43, m), (.56, .07, high-low), "Slate")
    skin_box(skin, (x+.40, 0., m), (.24, .80, high-low), "Graphite")
    drum = lambda y, r: np.column_stack((x+.17+np.cos(np.arange(20)*math.tau/20)*r, np.full(20, y), m+.16+np.sin(np.arange(20)*math.tau/20)*r))
    _tube(skin, [drum(-.38, .155), drum(-.335, .155), drum(-.335, .12), drum(.335, .12), drum(.335, .155), drum(.38, .155)], "Steel")
    for y in np.linspace(-.29, .29, 13):
        _tube(skin, [drum(y-.020, .121), drum(y, .134), drum(y+.020, .121)], "Carbon")
    skin_box(skin, (x+.13, 0., m-.17), (.30, .34, .13), "Slate")
    for s in (1., -1.):
        skin_box(skin, (x-.02, s*.115, m-.17), (.17, .055, .10), "Steel")
    skin_box(skin, (x-.10, 0., m-.17), (.06, .285, .10), "Ochre")
    for s in (1., -1.):
        skin_box(skin, (x+.005, s*.43, high-.10), (.03, .05, .09), "Lamp")


def _front(skin, blade, tone):
    """The cut front edge between the upper and the lower plate, one straight strip from fold to fold."""
    u = blade.span
    top, low = blade.at(np.zeros(len(u)), u, 1.), blade.at(np.zeros(len(u)), u, -1.)
    out = (top-low)/np.linalg.norm(top-low, axis=1)[:, None]*.002
    top, low = top+out+X*.007, low-out+X*.007
    back = [a-X*.03 for a in (top, low)]
    for a, b, way in ((top, low, X), (back[0], top, Z), (low, back[1], -Z)):
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
        side = np.concatenate([(top-low)[:-1]]*2) if way is Z else np.concatenate([(low-top)[:-1]]*2) if way is not X else np.tile(X, (len(t), 1))
        skin.flat(tone, t, np.where((n*side).sum(1)[:, None] > 0., n, -n))


def _wing(skin, blade, root, plate_):
    blade.dark(skin)
    a, b = blade.FOLD
    tip = blade.tip
    u = (root, *(k for k in blade.span[1:-1] if k > root), tip)
    for at, over in ((blade.over, True), (blade.beneath, False)):
        lead = lambda k: .16/blade.chord(k)
        for u0, u1 in zip(u[:-1], u[1:]):
            tone = "Ash" if over else "Skid"
            at.panel(skin, [(0., u0), (lead(u0), u0), (lead(u1), u1), (0., u1)], "Stone", edge=.004)
            at.panel(skin, [(lead(u0), u0), (a, u0), (a, u1), (lead(u1), u1)], tone)
            at.panel(skin, [(a, u0), (b, u0), (b, u1), (a, u1)], tone)
            n = 2 if u1-u0 > 4. else 1
            for k in range(n):
                v0, v1 = u0+(u1-u0)*k/n, u0+(u1-u0)*(k+1)/n
                at.panel(skin, [(b, v0), (.9985, v0), (.9985, v1), (b, v1)], "Slate" if over else "Graphite", gap=.012)
    blade.shut(skin)
    _front(skin, blade, "Stone")
    # The tip is a plate of its own, set across the wing.
    plate_.dark(skin)
    for at in plate_.faces:
        at.lay(skin, 0., .9985, 0., plate_.tip-.26, "Slate")
        at.lay(skin, 0., .9985, plate_.tip-.26, plate_.tip, "Ochre")
    plate_.shut(skin)
    _front(skin, plate_, "Slate")


def _blades(skin):
    _wing(skin, WING_P, .5, PLATE_P)
    _wing(skin, WING_S, .6, PLATE_S)
    for blade in (TAIL, AERIAL):
        blade.dark(skin)
        a, b = blade.FOLD
        top = blade.tip-.42
        for at in blade.faces:
            at.panel(skin, [(0., 0.), (a, 0.), (a, top), (0., top)], "Ash")
            at.panel(skin, [(a, 0.), (b, 0.), (b, top), (a, top)], "Ash")
            at.panel(skin, [(b, 0.), (.9985, 0.), (.9985, top), (b, top)], "Slate", gap=.012)
            at.lay(skin, 0., .9985, top, blade.tip, "Ochre")
        blade.shut(skin)
        _front(skin, blade, "Ash")
    # Under the long wing a store as square as the ship.
    c = (-9.80, .30)
    r = lambda x, w, h, k=.09: box8(x, c, w, h, k)
    _tube(skin, [r(-4.6, .12, .10, .03), r(-3.7, .36, .30), r(-.1, .36, .30), r(.8, .22, .18, .05)], "Slate", cap=(0, -1))
    skin_box(skin, (-1.9, -9.80, .72), (2.4, .14, .46), "Graphite")


def _mouths(skin):
    """The intakes: raked boxes on the outer flanks, a splitter's width off the hull."""
    for body, side, x1, x0 in ((CREW, 1., 5.2, -1.6), (GUNS, -1., 7.0, -.6)):
        def ring(x, grow=0., rake=0.):
            hull = float(body.line(x))+side*float(np.interp(x, body.rows[:, 0], body.rows[:, 3]))
            t = np.clip((x-x0)/(x1-x0), 0., 1.)
            y0, y1, z0, z1 = -.10, .06+.66*t, .66-.16*t, .80+.74*t
            p = np.array([(y0, z0), (y1, z0+.06), (y1, z1-.16), (y1-.18, z1), (y0, z1)])
            m = p.mean(0)
            p = m+(p-m)*(1.+grow/np.linalg.norm(p-m, axis=1)[:, None])
            return np.column_stack((x-rake*(z1-p[:, 1])*.75-rake*(p[:, 0]-y0)*.30, hull+side*p[:, 0], p[:, 1]))
        _tube(skin, [ring(x0), ring(x1-1.6)], "Ash", cap=(0,))
        _tube(skin, [ring(x1-1.6), ring(x1, 0., 1.)], "Slate")
        _tube(skin, [ring(x1, 0., 1.), ring(x1, -.035, 1.)], "Stone")
        _tube(skin, [ring(x1, -.035, 1.), ring(x1-1.5, -.08), ring(x1-2.4, -.13)], "Seal", inward=True)
        m = ring(x1-2.4, -.13)
        i = np.arange(1, 4)
        skin.flat("Carbon", np.stack((np.repeat(m[:1], 3, 0), m[i], m[i+1]), 1), np.tile(X, (3, 1)))


def canopy_frame():
    """Two hoops, sills and thin beads along the folds of the glass."""
    skin = Skin()
    for x, w in ((GLASS[0]+.04, .10), (GLASS[1], .075), (GLASS[3]-.02, .06)):
        p = CREW._over(np.full(5, x), np.array((3., 4., 5., 6., 7.)))
        for a, b in zip(p[:-1], p[1:]):
            n = np.cross(X, b-a)
            n = n if n@(p.mean(0)-a+Z) > 0. and n[2] >= 0. else -n if n[2] < 0. else n
            bar(skin, a, b, w, .055, "Graphite", up=n, cut=.008)
    for half in CREW.halves:
        for a0, a1 in zip(GLASS[:-1], GLASS[1:]):
            # (Before the pilot the bead along the fold is as thin as it can be: it stands left and right of where one looks.)
            for s, w, h in ((3., .05, .06), (4., .018 if a0 >= GLASS[2] else .026, .022)):
                a, b = half.at(np.array((a0, a1)), np.array((s, s)))
                bar(skin, a, b, w, h, "Graphite")
    return skin


def canopy_glass():
    """Flat panes, folded along straight lines, each with an inner and an outer face."""
    skin = Skin()
    for a0, a1 in zip(GLASS[:-1], GLASS[1:]):
        for at, s0, s1 in ((CREW.port, 3., 4.), (CREW.starboard, 3., 4.), (CREW.back, 4., 6.)):
            q = np.array([(a0, s0), (a1, s0), (a1, s1), (a0, s1)])
            p = at.at(q[:, 0], q[:, 1])
            _, n, _, _ = at.frame(q.mean(0)[None])
            skin.flat("Shell", [(p[0], p[1], p[2]), (p[0], p[2], p[3])], np.tile(n[0], (2, 1)))
            p = p-n[0]*.012
            skin.flat("Glass", [(p[0], p[1], p[2]), (p[0], p[2], p[3])], np.tile(-n[0], (2, 1)))
    return skin


def outside():
    skin = Skin()
    _spine(skin)
    _crew(skin)
    _guns(skin)
    _blades(skin)
    _mouths(skin)
    for x, centre, r in NOZZLES.values():
        outlet(skin, x, centre, .74, .60)
    return skin


if __name__ == "__main__":
    for name, body in zip(("crew", "guns", "spine"), BODIES):
        print(name, "off its planes by at most", round(body.twist()*1000), "mm")
    print(outside().count(), "triangles")


def helm(m):
    """In both seats, in the axes of shrike_cockpit.py: a warm strip along the foot of the displays, out of the pilot's sight behind them."""
    for y in (-.19, .19):
        m.box((1.935, y, .892), (.022, .280, .010), "Carbon", .003, .002)
        m.box((1.935, y, .8855), (.012, .262, .004), "Lamp")
