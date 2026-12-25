"""What surrounds the pilot of the armoured fighters below the dash: chair, side walls, consoles and the wall behind the head.

The Shrike: one moulded shell from the sill over the console down to the floor, long soft pads in it, few seams, one line of light.
The Kestrel: folded sheet between upright ribs, brown leather in straight fields, breakers in rows, a chair with cut side plates.
Chair, grips, elbow rests and pedals are laid round the pilot as the game seats them (SpaceFighterSeat.h; the pose was recorded from a
flight and test_fighter_nest.py holds it against all this): hips against the pad, elbows bent, soles on the treads.

NumPy only, in the axes of shrike_cockpit.py: the pilot's eye at EYE, +X forward, +Y port, +Z up.
"""
from __future__ import annotations

import numpy as np

import build_wyvern_grips as moulded
from armour_kit import Plating, Ring, X, Y, Z, bar, block, bolts, flush, lathe, plane, prism, rect, relief, shaped, soft, soft_line, sunk, tube, turned, unit
from shrike_skin import Surface, _slice, pchip, smooth
from wyvern_refit_mesh import Mesh

CONSOLE = .372, .700, .585            # inner edge, outer edge, height of its top
FLOOR = -.02
HUG = lambda up, r=.014: [Ring(0., -.004, dirt=.5), Ring(0., up-.55*r), Ring(.10*r, up-.28*r), Ring(.34*r, up-.09*r), Ring(r, up), Ring(2.4*r, up+.0012)]
TIGHT = lambda up: [Ring(0., -.004, dirt=.6), Ring(0., up-.0045), Ring(.0012, up-.0016), Ring(.0042, up), Ring(.020, up+.0008)]

HIDE = lambda up: HUG(up, .012)                # leather over foam between straight seams


def _towards(chart, at, way):
    """The chart with its outside on the side of `way`."""
    if chart.frame([at])[1][0]@np.asarray(way, float) < 0.:
        chart.side = -chart.side
    return chart


def _clip(poly, lo, hi, axis=1):
    return np.array(_slice(_slice([np.asarray(p, float) for p in poly], axis, lo, False), axis, hi, True))


def _belt(skin, chart, spots, paint, wide=.044, sway=()):
    """Webbing that hangs: spots are (across, along, height over the chart). It bends between them, lies hollow across its width and turns
    a little on its way (`sway`: degrees at each spot), with a sewn edge on either side."""
    q = soft_line(np.asarray(spots, float)[:, :3], .045, .012)
    o, n, _, _ = chart.frame(q[:, :2])
    p = o+n*q[:, 2:]
    for _ in range(6):
        p[1:-1] = .5*p[1:-1]+.25*(p[2:]+p[:-2])
    t = unit(np.gradient(p, axis=0))
    side = unit(np.cross(n, t))
    a = np.radians(np.interp(np.linspace(0., 1., len(p)), np.linspace(0., 1., len(sway)), sway)) if len(sway) else np.zeros(len(p))
    up = unit(np.cross(t, side))
    side, up = side*np.cos(a)[:, None]+up*np.sin(a)[:, None], up*np.cos(a)[:, None]-side*np.sin(a)[:, None]
    across = np.array((-1., -.86, -.80, -.4, 0., .4, .80, .86, 1.))*wide/2.
    high = np.array((.0004, .0012, .0004, -.0009, -.0014, -.0009, .0004, .0012, .0004))
    for face in (1., -1.):
        g = p[:, None]+side[:, None]*across[None, :, None]+up[:, None]*(high[None, :, None]+.0011*face)
        m = np.gradient(g, axis=1)
        m = unit(np.cross(np.gradient(g, axis=0), m))
        m *= np.sign(np.sum(m*up[:, None], -1))[..., None]*face
        _sheet(skin, paint, g, m, (.25, .15))
    for k in (0, -1):
        e = side*across[k]+up*high[k]
        g = np.stack((p+e-up*.0011, p+e+up*.0011), 1)
        _sheet(skin, paint, g, np.repeat((side*np.sign(across[k]))[:, None], 2, 1), (.5, .1))
    return p, side, up


def _sheet(skin, paint, g, m, wear=(0., 0.)):
    """A grid of points and normals."""
    c = lambda a: np.stack((a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, :-1], a[1:, 1:], a[:-1, 1:]), 2).reshape(-1, 3, 3)
    t = c(g)
    skin.tris(paint, t, c(m), np.tile(wear, (len(t), 3, 1)))


def _on(belt, at):
    """The chart of a place on a belt: across it, and along it."""
    p, side, up = belt
    i = int(round(at*(len(p)-1)))
    return plane(p[i], side[i], unit(np.cross(up[i], side[i])))


def _slide(skin, chart, wide, paint="Steel"):
    """An adjuster: a frame with a bar across, the webbing goes under, over and back."""
    w = wide/2.
    relief(chart, skin, rect(-w-.007, w+.007, -.017, .017, .004), [Ring(0., -.002), Ring(0., .0030, rub=.7), Ring(.0012, .0042, rub=1.), Ring(.003, .0042)], paint,
           [(rect(-w-.001, w+.001, a, a+.0095, .001), sunk(.0042, .0010, .001), "Seal") for a in (-.0125, .0030)])


def _release(skin, chart, sides):
    """The lock all belts meet in: a round case with a turning cap, a tongue for each belt."""
    for x, y in sides:
        d = unit(np.array((x, y)))
        q = np.array([(.020, -.013), (.056, -.022), (.064, -.022), (.064, .022), (.056, .022), (.020, .013)])
        relief(chart, skin, np.stack((q[:, 0]*d[0]-q[:, 1]*d[1], q[:, 0]*d[1]+q[:, 1]*d[0]), 1), [Ring(0., .004), Ring(0., .0085, rub=.8), Ring(.0012, .0100, rub=1.), Ring(.003, .0100)], "Steel")
    o, n, x, _ = chart.frame([(0., 0.)])
    lathe(skin, o[0]+n[0]*.001, n[0], ((.030, 0.), (.0325, .003), (.0325, .012), (.030, .0150), (.0265, .0155), (.0260, .0140), (.0245, .0140), (.0235, .0205), (.020, .0225), (0., .0225)), "Gun", 40, rub=.6)
    for k in range(3):
        a = np.pi*(.5+2.*k/3.)
        block(chart, skin, (.0145*np.cos(a), .0145*np.sin(a)), (.012, .0042), "Mark", foot=.0222, top=.0229, turn=a, bevel=.0003)


def _sewn(chart, skin, line, high, by=(0.,), bend=.02):
    """Threads along a seam in what lies `high` over the chart."""
    line = soft_line(np.asarray(line, float), bend, .02)
    d = np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))))
    way = np.gradient(line, d, axis=0)
    for a in np.arange(.012, d[-1]-.012, .0115):
        p, w = (np.array([np.interp(a, d, k[:, i]) for i in (0, 1)]) for k in (line, way))
        w = unit(w)
        for side in by:
            block(chart, skin, p+side*np.array((-w[1], w[0])), (.0068, .0017), "Thread", foot=high-.002, top=high+.0010, turn=np.arctan2(w[1], w[0]), bevel=.0004)


def _worked(part, paint, move, shade, step=.022):
    """Leather that has been sat on: its triangles cut small, the points moved, and a lighter tone where it is rubbed.
    move(points, normals) -> points; shade(points) -> 0 deep in a seam .. 1 worn."""
    for p, n, c, k in [(p, n, c, k) for k in range(len(part.p[paint])) for p, n, c in [(part.p[paint][k], part.n[paint][k], part.c[paint][k])]]:
        all_ = np.concatenate((p, n, c), 2)
        while True:
            e = np.linalg.norm(all_[:, [1, 2, 0], :3]-all_[:, :, :3], axis=2)
            i = e.argmax(1)
            big = e.max(1) > step
            if not big.any():
                break
            t, i = all_[big], i[big]
            r = np.arange(len(t))
            a, b, o = t[r, i], t[r, (i+1) % 3], t[r, (i+2) % 3]
            m = (a+b)/2.
            all_ = np.concatenate((all_[~big], np.stack((a, m, o), 1), np.stack((m, b, o), 1)))
        q, m, w = all_[..., :3], unit(all_[..., 3:6]), all_[..., 6:]
        new = move(q, m)
        h = .004
        x = unit(np.cross(m, np.where(np.abs(m[..., 2:]) < .9, Z, X)))
        y = np.cross(m, x)
        g = np.cross((move(q+x*h, m)-move(q-x*h, m)), (move(q+y*h, m)-move(q-y*h, m)))
        g = unit(g)
        g *= np.sign(np.sum(g*m, -1))[..., None]
        tone = np.clip(shade(q), 0., 1.)
        w[..., 1], w[..., 2] = .72*(1.-tone)**1.4, tone      # (dark where grease and dust stay, light where it is polished)
        part.p[paint][k], part.n[paint][k], part.c[paint][k] = new, g, w
    return part


# The Shrike --------------------------------------------------------------------------------------------------------------

def _moulded(site, r1=.075, r2=.036):
    """The liner as one surface: metres forward, and metres along its section from the sill inwards and down. Port side."""
    def corners(x):
        e = site.sill(x)
        c = lambda y, z: np.stack(np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)), -1)
        flat = np.ones_like(x)
        return c(e[..., 0]-.060, e[..., 1]+.004), c(CONSOLE[1]*flat, CONSOLE[2]), c(CONSOLE[0]*flat, CONSOLE[2]), c((CONSOLE[0]+.012)*flat, .02)
    ref = corners(np.array(1.2))
    span = [float(np.linalg.norm(b-a)) for a, b in zip(ref, ref[1:])]
    stops = np.cumsum([0., span[0]-r1, 1.62*r1, span[1]-r1-r2, 1.62*r2, span[2]-r2])

    def at(x, q):
        x, q = np.broadcast_arrays(np.asarray(x, float), np.asarray(q, float))
        p = corners(x)
        d = [unit(b-a) for a, b in zip(p, p[1:])]
        a0, a1 = p[1]-d[0]*r1, p[1]+d[1]*r1
        b0, b1 = p[2]-d[1]*r2, p[2]+d[2]*r2
        t = [((q-stops[k])/(stops[k+1]-stops[k]))[..., None] for k in range(5)]
        turn = lambda a, m, b, s: a*(1.-s)**2+2.*m*s*(1.-s)+b*s*s
        yz = [p[0]+(a0-p[0])*t[0], turn(a0, p[1], a1, np.clip(t[1], 0., 1.)), a1+(b0-a1)*t[2], turn(b0, p[2], b1, np.clip(t[3], 0., 1.)), b1+(p[3]-b1)*t[4]]
        yz = np.select([(q < s)[..., None] for s in stops[1:5]], yz[:4], yz[4])
        return np.concatenate((x[..., None], yz), -1)
    chart = _towards(Surface(at, (.06, .012), 1.), (1.2, stops[2]+.10), Z)
    return chart, stops


def _smooth_side(site):
    skin = Plating(5)
    m, s = _moulded(site)
    top = lambda y: s[2]+(CONSOLE[1]-.075)-y          # the place on the console with this |y|
    end = 1.975
    relief(m, skin, rect(.476, end, .002, s[5]-.004), [Ring(0., -.012), Ring(0., 0.)], "Trim", shade=False)
    # One long pad beside the arm, in two rolls.
    low = s[1]-.008
    relief(m, skin, soft(rect(.545, 1.925, .056, .122), .034), HUG(.016), "Hood")
    relief(m, skin, soft(rect(.545, 1.925, .126, low), .034), HUG(.016), "Hood")
    # The line of light lies in the hollow where wall and console meet.
    bar(m, skin, [(.56, (s[1]+s[2])/2.), (1.92, (s[1]+s[2])/2.)], [(-.0020, -.004), (.0020, -.004), (.0016, .0010), (-.0016, .0010)], "Faint", rub=0., fine=.05)
    # Under the elbow: where the forearm comes in from the side of the chair.
    rest = soft(rect(.885, 1.205, top(.505), top(.394)), .046)
    relief(m, skin, rest, [Ring(0., -.002), Ring(0., .050), Ring(.004, .064), Ring(.012, .078), Ring(.026, .087), Ring(.044, .091)], "Hood")
    # The lid: two covers whose parting line swings round stick and throttle as the hand does.
    turnout = lambda x: .560+.075*smooth(x, 1.20, 1.36)*(1.-smooth(x, 1.50, 1.64))-.030*smooth(x, 1.62, 1.80)
    x = np.linspace(.852, 1.636, 50)
    part = np.stack((x, top(turnout(x))), 1)
    lip = [Ring(0., -.002, dirt=.7), Ring(0., .0012), Ring(.0012, .0026, rub=.7), Ring(.0040, .0032, rub=.3), Ring(.016, .0036)]
    # (.0025 to either side of the line: the shadow between them)
    relief(m, skin, np.concatenate((part+(0., -.0014), [(1.636, top(.676)), (.852, top(.676))][::1])), lip, "Trim")
    near = soft(rect(1.232, 1.560, top(.522), top(.394)), .058)
    relief(m, skin, np.concatenate((part+(0., .0014), [(1.636, top(.386)), (.852, top(.386))])), lip, "Trim", [(near, sunk(.0036, .0010, .0016), "Hood")])
    # What the hand rests on round the grip is felt, sewn down along its edge.
    ring = near+unit(near.mean(0)-near)*.007
    _sewn(m, skin, np.concatenate((ring, ring[:1])), .0010, bend=.004)
    # Trim and throttle marks in one flush strip of glass outside the hand, lit from within.
    glass = soft(rect(1.236, 1.590, top(.668), top(.6455)), .010)
    relief(m, skin, glass, [Ring(0., .0010), Ring(0., .0040, rub=.5), Ring(.0008, .0046, rub=.7), Ring(.0022, .0044)], "Glass", shade=False)
    for k in range(17):
        block(m, skin, (1.258+.0194*k, top(.6528)), (.0010, .0088 if k % 4 == 0 else .0046), "Mark", foot=.0040, top=.0047, bevel=.0001)
    bar(m, skin, [(1.258, top(.6618)), (1.568, top(.6618))], [(-.0007, .0040), (.0007, .0040), (.0007, .0047), (-.0007, .0047)], "Faint", rub=0., fine=.1)
    relief(m, skin, np.array([(1.408, top(.6640)), (1.418, top(.6640)), (1.413, top(.6572))]), [Ring(0., .0040), Ring(0., .0049)], "Lamp", shade=False)
    # A thread along each long pad, where the two rolls meet.
    _sewn(m, skin, [(.585, .1170), (1.885, .1170)], .0145)
    # A shallow rim round what is let into the console, one for both plates behind the elbow.
    for x0, x1 in ((.538, .838), (1.650, 1.832)):
        relief(m, skin, soft(rect(x0+.006, x1-.006, top(.674), top(.396)), .022), [Ring(0., -.002), Ring(0., .0010), Ring(.0018, .0030, rub=.6), Ring(.0050, .0030)], "Slate", shade=False)
    # Where knees and boots pass: one low plate, and slots for warm air at its fore end.
    f = s[4]
    relief(m, skin, soft(rect(.56, 1.93, f+.215, s[5]-.030), .040), [Ring(0., -.002), Ring(0., .0025, dirt=.4), Ring(.0025, .0050, rub=.7), Ring(.010, .0050, dirt=.3)], "Slate")
    for k in range(5):
        relief(m, skin, soft(rect(1.60+.026*k, 1.612+.026*k, f+.075, f+.165), .0055), [Ring(0., .0002), Ring(.001, .0010)], "Seal", shade=False)
    return skin


# The line of the seat in side view, where the pads are fixed: from under the knees back, up, and to the head.
SPINE = ((1.500, .330), (1.496, .412), (1.455, .446), (1.390, .456), (1.270, .446), (1.165, .440), (1.080, .468), (.975, .600), (.885, .760), (.850, .905), (.828, 1.030), (.815, 1.115), (.832, 1.225), (.836, 1.345))


def _spine():
    p = np.asarray(SPINE, float)
    d = np.concatenate(([0.], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))))
    return d, p


def _seat():
    """Chart of the Shrike's chair: metres across (at the hips), metres along the line of its side view."""
    d, p = _spine()
    wide = lambda v: pchip(d, [.200, .234, .248, .252, .252, .250, .248, .244, .236, .220, .186, .146, .138, .122], v)/.25

    def at(a, v):
        a, v = np.broadcast_arrays(np.asarray(a, float), np.asarray(v, float))
        line = lambda k: pchip(d, p, k)
        c, t = line(v), unit(line(v+.012)-line(v-.012))
        n = np.stack((t[..., 1], -t[..., 0]), -1)
        up = .034*smooth(np.abs(a), .13, .25)*pchip(d, [0., .2, .5, .6, .8, 1., 1., 1., 1., .7, .3, .2, .5, .3], v)
        xz = c+n*up[..., None]
        return np.stack((xz[..., 0], a*wide(v), xz[..., 1]), -1)
    chart = _towards(Surface(at, (.024, .028), 1.), (0., d[4]), Z)
    return chart, d


def _smooth_chair():
    skin = Plating(6)
    c, d = _seat()
    whole = soft(rect(-.25, .25, .0, d[-1]), .045)
    relief(c, skin, whole, [Ring(0., -.026), Ring(0., -.004, rub=.4), Ring(.004, 0., rub=.8), Ring(.010, 0.)], "Carbon")
    c.lining(skin, np.linspace(-.243, .243, 13), np.linspace(.012, d[-1]-.012, 34), .026, "Carbon")
    lay = lambda a0, a1, v0, v1, r=.030, up=.030: relief(c, skin, soft(rect(a0, a1, v0, v1), r), HUG(up, .020), "Hood")
    # A broad middle, two long bolsters, one seam across the small of the back.
    lay(-.128, .128, d[1]-.020, d[5]+.030)
    lay(-.128, .128, d[6]-.022, d[8]-.030)
    lay(-.128, .128, d[8]-.026, d[10]-.012)
    for s in (-1., 1.):
        a = sorted((s*.132, s*.238))
        lay(*a, d[1]-.020, d[5]+.030)
        lay(*a, d[6]-.022, d[9]+.050)
    lay(-.200, .200, d[11]-.045, d[13]-.024, .045, .034)
    for s, line in ((1., (.130, .238)), (-1., (-.238, -.130))):
        _sewn(c, skin, [(sum(line)/2., d[6]+.012), (sum(line)/2., d[9]+.020)], .0305, (-.006, .006))
    _sewn(c, skin, [(-.105, d[8]-.034), (.105, d[8]-.034)], .0205)
    # Belts: from the slot under the headrest over the pads, slack, to the lock that lies in the seat.
    hip = d[5]-.045
    lock = plane(*(lambda o, n, x, y: (o[0]+n[0]*.046, x[0], np.cross(n[0], x[0])))(*c.frame([(.012, hip)])))
    _release(skin, lock, ((-.9, .75), (.9, .75), (-1., -.05), (1., -.05)))
    for s in (-1., 1.):
        run = _belt(skin, c, [(s*.066, d[10]+.020, .012), (s*.070, d[10]-.050, .040), (s*.090, d[9]-.02, .034), (s*.104, d[8]-.010, .037), (s*.112, d[7]+.030, .040), (s*.090, d[6]+.055, .046), (s*.082, d[6]-.010, .070), (.012+s*.050, hip+.042, .052)], "Graphite", .042, (0., s*4., 0., s*-6., s*-10., s*-4., s*14., 0.))
        _slide(skin, _on(run, .46), .042, "Stone")
        lap = _belt(skin, c, [(s*.234, d[6]-.020, .026), (s*.205, d[5]+.030, .036), (s*.150, d[5]-.040, .038), (s*.095, d[5]-.075, .050), (.012+s*.056, hip-.004, .050)], "Graphite", .042, (s*30., s*8., 0., s*8., 0.))
        _slide(skin, _on(lap, .52), .042, "Stone")
        # The end one pulls: it hangs from the adjuster over the front of the pad.
        q = c.frame([(0., 0.)])
        _belt(skin, c, [(s*.128, d[5]-.052, .045), (s*.150, d[5]-.098, .044), (s*.166, d[4]-.020, .036), (s*.160, d[4]-.075, .036)], "Graphite", .030, (0., s*-16., s*10., s*22.))
        relief(c, skin, soft(rect(s*.066-.032, s*.066+.032, d[10]+.006, d[10]+.030), .010), [Ring(0., .001), Ring(0., .030), Ring(.002, .033, rub=.6), Ring(.006, .033)], "Slate", [(soft(rect(s*.066-.025, s*.066+.025, d[10]+.013, d[10]+.022), .004), sunk(.033, .020, .001), "Seal")], shade=False)
    # Foot and mast.
    prism(skin, (0., .0, .0), X, Z, np.array([(1.040, -.02), (1.380, -.02), (1.320, .290), (1.300, .412), (1.140, .408), (1.050, .290)]), .300, "Slate", .024)
    prism(skin, (0., .0, .0), X, Z, np.array([(.470, .300), (.570, .300), (.790, .600), (.846, .760), (.812, .920), (.790, 1.030), (.776, 1.115), (.700, 1.130), (.640, 1.060), (.640, .860), (.560, .640), (.470, .560)]), .170, "Slate", .022)
    return skin


def _smooth_wall(site):
    """Behind the head: three broad rolls each side of the mast, following the arch."""
    skin = Plating(7)
    chart = plane((.434, 0., 0.), Y, Z)
    b = site.hoop(np.linspace(3., 4.98, 17))
    edge = [(max(y-.045, 0.), min(z, site.wall)-.030) for _, y, z in b]
    edge = [q for q in edge if q[0] > .150]
    top = np.interp(.150, [q[0] for q in edge[::-1]], [q[1] for q in edge[::-1]])
    shape = [(.150, .600), (edge[0][0], .600)]+edge+[(.150, float(top))]
    high = max(z for _, z in shape)
    for lo, hi in ((.600, .846), (.850, 1.096), (1.100, high+.01)):
        q = _clip(shape, lo, hi)
        if len(q) > 2:
            relief(chart, skin, soft(q, .034), HUG(.030, .022), "Hood")
    # Air for the head, and a lamp that shines over the shoulder on the console.
    for k in range(5):
        block(chart, skin, (.440+.026*k, 1.180), (.0095, .076), "Seal", foot=.028, top=.0318, r=.0045, bevel=.0008)
    relief(chart, skin, soft(rect(.215, .305, 1.165, 1.195), .014), [Ring(0., .028), Ring(0., .0335), Ring(.002, .0350, rub=.7), Ring(.006, .0350)], "Slate")
    block(chart, skin, (.260, 1.180), (.070, .010), "Lamp", foot=.034, top=.0362, r=.0045, bevel=.0005)
    return skin


# The Kestrel -------------------------------------------------------------------------------------------------------------

def _folded_side(site, breakers=True):
    skin = Plating(8)
    straight = _towards(Surface(lambda x, t: _flat_wall(site, x, t), (.20, .30), 1.), (1.2, .5), -Y)
    e = float(np.linalg.norm(np.diff(_flat_wall(site, np.array(1.2), np.array([0., 1.])), axis=0)))
    ribs = (.500, .800, 1.180, 1.560, 1.940)
    for a, b, kind in zip(ribs, ribs[1:], ("plate", "hide", "hide", "plate")):
        a, b = a+.018, b-.018
        relief(straight, skin, rect(a-.010, b+.010, .035, .975), [Ring(0., -.010), Ring(0., -.002)], "Seal", shade=False)
        if kind == "hide":
            # Leather over board: a narrow field above a broad one, turned in at the edges.
            for t0, t1 in ((.110, .400), (.414, .955)):
                relief(straight, skin, rect(a, b, t0, t1), HIDE(.014), "Pad")
        else:
            relief(straight, skin, rect(a, b, .050, .955, .012), [Ring(0., -.002, dirt=.5), Ring(0., .003, rub=.6), Ring(.0025, .0055, rub=1.), Ring(.010, .0055)], "Trim",
                   [(rect(a+.030, b-.030, .200, .800), sunk(.0055, .0005, .002), "Carbon")] if kind == "plate" and a < .6 else ())
            flush(straight, skin, [(x, t) for x in (a+.014, b-.014) for t in (.11, .5, .89)], .0055, .0040)
    if breakers:
        # Two rows of breakers: pulled ones would show a white collar.
        for i in range(7):
            for t in (.36, .64):
                o, n, _, _ = straight.frame([(.563+.0285*i, t)])
                lathe(skin, o[0]+n[0]*.0005, n[0], ((.0088, 0.), (.0088, .0030), (.0070, .0036), (.0056, .0040), (.0056, .0130), (.0044, .0145), (0., .0145)), "Gun", 12, rub=.6)
                block(straight, skin, (.563+.0285*i, t+.10), (.010, .012), "Mark", foot=.0002, top=.0009, bevel=.0001)
    for x in ribs:
        bar(straight, skin, [(x, .0), (x, 1.)], shaped(.030, -.010, .020, .005), "Slate", rub=.8, fine=.3)
        bolts(straight, skin, [(x, .10), (x, .90)], .020, .0042)
    # A straight rail on brackets under the sill, to climb in by.
    line = [straight.frame([(x, .045)]) for x in (.86, 1.50)]
    ends = [k[0][0]+k[1][0]*.052 for k in line]
    tube(skin, ends, .0095, "Gun", 14, .8, .1)
    for x in (.90, 1.18, 1.46):
        o, n, _, _ = straight.frame([(x, .045)])
        prism(skin, o[0]+n[0]*.026, n[0], unit(np.cross(X, n[0])), rect(-.030, .036, -.012, .012, .005), .012, "Slate", .002)
    # The console: an angle along its inner edge, trays with raised rims, screwed down, each a little different in height.
    inner, outer, z = CONSOLE
    lid = plane((0., 0., z), X, Y)
    for x0, x1, up in ((.520, .845, .006), (1.632, 1.850, .009)):
        relief(lid, skin, rect(x0, x1, .392, .680, .006), [Ring(0., -.002, dirt=.6), Ring(0., up-.002, rub=.6), Ring(.002, up, rub=1.), Ring(.012, up)], "Slate",
               [(rect(x0+.018, x1-.018, .405, .667, .003), sunk(up, .0012, .0015), None)])
        bolts(lid, skin, [(x, y) for x in (x0+.009, x1-.009) for y in (.420, .652)], up, .0040)
    relief(lid, skin, rect(1.252, 1.618, .392, .680, .006), [Ring(0., -.002, dirt=.6), Ring(0., .002, rub=.6), Ring(.002, .004, rub=1.), Ring(.012, .004)], "Graphite")
    flush(lid, skin, [(x, y) for x in (1.268, 1.435, 1.602) for y in (.407, .665)], .004, .0042)
    side = _towards(plane((0., inner-.002, 0.), -X, Z), (0., 0.), -Y)
    for a, b in ((.52, .96), (.98, 1.42), (1.44, 1.88)):
        bar(side, skin, [(-b, z-.020), (-a, z-.020)], shaped(.034, -.004, .007, .003), "Slate", rub=.9, fine=.3)
        bolts(side, skin, [(-b+.03, z-.020), (-a-.03, z-.020)], .007, .0040)
        bar(side, skin, [(-b+.05, z-.052), (-a-.05, z-.052)], shaped(.0032, -.004, .0040, .001), "Faint", rub=0., fine=.3)
        relief(side, skin, rect(-b+.012, -a-.012, .070, .500, .022), [Ring(0., -.004, dirt=.7), Ring(0., .003, rub=.6), Ring(.003, .007, rub=1.), Ring(.012, .007)], "Slate",
               [(rect(-b+.052, -a-.052, .110, .460, .030), sunk(.007, -.002, .003), "Graphite")])
        bolts(side, skin, [(x, h) for x in (-b+.032, -a-.032) for h in (.095, .285, .475)], .007, .0042)
    # A pocket for the maps, strapped, on the middle flank.
    relief(side, skin, rect(-1.360, -1.040, .130, .360, .004), TIGHT(.022), "Pad")
    relief(side, skin, np.array([(-1.366, .300), (-1.034, .300), (-1.034, .392), (-1.366, .392)]), TIGHT(.029), "Pad")
    for x in (-1.290, -1.110):
        bar(side, skin, [(x, .200), (x, .386)], [(-.012, .020), (.012, .020), (.012, .0325), (-.012, .0325)], "Thread", rub=.2, fine=.2)
        block(side, skin, (x, .262), (.034, .022), "Steel", foot=.026, top=.0360, cut=.003, bevel=.001)
    # Under the elbow: a tray of sheet, leather in two straight fields with a seam between, rubbed where the arm lies.
    relief(lid, skin, rect(.866, 1.224, .388, .512, .004), [Ring(0., -.002), Ring(0., .050, rub=.6), Ring(.002, .052, rub=1.), Ring(.02, .052)], "Slate")
    arm = Plating(3)
    for a, b in ((.870, 1.010), (1.013, 1.220)):
        relief(lid, arm, rect(a, b, .392, .508), [Ring(0., .050), Ring(0., .0855), Ring(.0014, .0890), Ring(.0050, .0912), Ring(.020, .0922)], "Pad")
    dip = lambda p: np.exp(-((p[..., 0]-1.115)/.075)**2-((p[..., 1]-.450)/.036)**2)
    skin.add(_worked(arm, "Pad", lambda p, n: p-n*(.0055*dip(p)*(p[..., 2] > .660))[..., None], lambda p: .40+.62*dip(p)+.35*smooth(p[..., 2], .670, .6745)*smooth(np.abs(p[..., 1]-.450), .040, .053), .016))
    _sewn(lid, skin, [(1.0215, .398), (1.0215, .502)], .0922)
    return skin


def _flat_wall(site, x, t):
    x, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(t, float))
    e = site.sill(x)
    a = np.stack((x, e[..., 0]-.058, e[..., 1]-.010), -1)
    b = np.stack((x, np.minimum(e[..., 0]-.105, CONSOLE[1]), np.full_like(x, CONSOLE[2]+.004)), -1)
    return a+(b-a)*t[..., None]


PAN = np.array((1.270, 0., .4440)), unit(np.array((-1., 0., -.045)))
BACK = np.array((.885, 0., .8130)), unit(np.array((-.371, 0., .928)))
HEAD = np.array((.842, 0., 1.2150)), unit(np.array((-.060, 0., .998)))


def _folded_chair():
    skin = Plating(9)
    pan, back, head = (plane(o, Y, way) for o, way in (PAN, BACK, HEAD))
    # Backing sheets with turned edges.
    for chart, w, a, b in ((pan, .240, -.232, .225), (back, .236, -.345, .235), (head, .138, -.100, .118)):
        relief(chart, skin, rect(-w, w, a, b, .010), [Ring(0., -.024), Ring(0., -.002, rub=.7), Ring(.002, 0., rub=1.), Ring(.02, 0.)], "Slate")
        flip = plane(chart.frame([(0., 0.)])[0][0]-chart.frame([(0., 0.)])[1][0]*.024, -Y, chart.frame([(0., 0.)])[3][0])
        relief(flip, skin, rect(-w, w, a, b, .010), [Ring(0., -.002), Ring(0., 0.)], "Graphite", shade=False)
    # Leather in broad fields right across, each a little hollow from use, lighter where trousers and shoulders have polished it.
    def cover(chart, w, vs, up, sag, worn):
        o, n, _, y = chart.frame([(0., 0.)])
        hide = Plating(4)
        for c, d in zip(vs, vs[1:]):
            relief(chart, hide, rect(-w, w, c+.0018, d-.0018), [Ring(0., -.004, dirt=.5), Ring(0., up-.017), Ring(.0020, up-.0100), Ring(.0075, up-.0040), Ring(.016, up-.0004), Ring(.028, up+.0014), Ring(.042, up+.0020)], "Pad")
        at = lambda p: (p[..., 1]/w, (p-o[0])@y[0], (p-o[0])@n[0])
        field = lambda v: np.clip(np.searchsorted(vs, v)-1, 0, len(vs)-2)

        def move(p, normal):
            u, v, h = at(p)
            i = field(v)
            t = (v-np.asarray(vs)[i])/np.diff(vs)[i]
            bowl = np.clip(1.-(np.abs(u)-.10)**2*1.2, 0., 1.)*np.sin(np.pi*np.clip(t, 0., 1.))**.7
            # Small creases run in from the seams and die out.
            fold = np.sin(u*w*170.+3.*np.sin(v*31.+i))*np.exp(-np.minimum(t, 1.-t)*9.)*np.clip(1.-np.abs(u)**4, 0., 1.)
            return p-n[0]*((sag*bowl+.0020*fold)*smooth(h, .5*up, up))[..., None]

        def shade(p):
            u, v, h = at(p)
            i = field(v)
            t = np.clip((v-np.asarray(vs)[i])/np.diff(vs)[i], 0., 1.)
            return .22+.22*smooth(np.minimum(t, 1.-t)*np.diff(vs)[i], .002, .030)+worn(u, v)
        skin.add(_worked(hide, "Pad", move, shade))
        return chart
    cover(pan, .222, (-.222, -.108, .060, .205), .034, .0120, lambda u, v: .62*np.exp(-((v+.205)/.040)**2)*np.exp(-((np.abs(u)-.50)/.34)**2)+.28*np.exp(-((v+.02)/.10)**2-((np.abs(u)-.42)/.3)**2))
    cover(back, .218, (-.332, -.205, -.050, .105, .222), .034, .0105, lambda u, v: .42*np.exp(-((v-.10)/.09)**2-((np.abs(u)-.55)/.28)**2)+.20*np.exp(-((v+.18)/.08)**2-(u/.6)**2))
    cover(head, .118, (-.070, .092), .036, .0090, lambda u, v: .45*np.exp(-(u/.6)**2-(v/.05)**2))
    for chart, vs, w in ((pan, (-.108, .060), .205), (back, (-.205, -.050, .105), .200)):
        for v in vs:
            _sewn(chart, skin, [(-w, v), (w, v)], .0262, (-.0115, .0115))
    # Cheeks of sheet, cut out to save weight.
    cheek = np.array([(1.500, .355), (1.507, .462), (1.465, .488), (1.150, .480), (1.075, .560), (.872, .970), (.842, 1.032), (.788, 1.026), (.800, .930), (.935, .580), (1.000, .400), (1.060, .355)])
    holes = [(rect(1.150+.105*k, 1.220+.105*k, .378, .438, .016), "Gun") for k in range(3)]+[(np.array(q), "Gun") for q in ([(.950, .620), (.996, .620), (.942, .742), (.903, .742)], [(.889, .776), (.925, .776), (.872, .892), (.844, .892)])]
    for s in (-1., 1.):
        prism(skin, (0., s*.2440, 0.), X, Z, cheek, .008, "Slate", .0016, holes)
        # Wings beside the head, square posts behind the back that carry it on brackets, a handle on the edge.
        prism(skin, (0., s*.1440, 0.), X, Z, np.array([(.938, 1.130), (.944, 1.275), (.905, 1.318), (.790, 1.318), (.775, 1.120)]), .010, "Slate", .002)
        prism(skin, (.640, s*.175, .640), Y, Z, rect(-.021, .021, -.620, .690, .003), .042, "Graphite", .003)
        for z in (.560, .760, .960):
            x = float(BACK[0][0]-.371/.928*(z-BACK[0][2]))-.022
            prism(skin, (0., s*.175, 0.), X, Z, np.array([(.655, z-.046), (x+.004, z-.030), (x-.008, z+.012), (.655, z+.030)]), .034, "Gun", .003, [(np.array([(.690, z-.026), (x-.040, z-.018), (x-.044, z+.002), (.690, z+.010)]), "Seal")])
        prism(skin, (0., s*.100, 0.), X, Z, np.array([(.655, 1.190), (.822, 1.185), (.820, 1.235), (.655, 1.240)]), .022, "Gun", .003)
        prism(skin, (.640, s*.110, 1.215), Y, Z, rect(-.070, .070, -.022, .022, .003), .030, "Graphite", .003)
        tube(skin, soft_line(np.array([(1.450, s*.2505, .430), (1.450, s*.2690, .458), (1.450, s*.2690, .512), (1.340, s*.2690, .512), (1.340, s*.2690, .458), (1.340, s*.2505, .430)]), .012, .006), .0065, "Gun", 10, .8)
        for k in range(3):
            block(plane((0., s*.2481, 0.), -s*X, Z), skin, (-s*(1.375+.020*k), .474), (.010, .012), "Mark", foot=-.0005, top=.0006, cut=.003, bevel=.0002)
    # Belts of webbing: over the shoulders and round the hips, lying as the last pilot left them.
    lock = plane(*(lambda o, n, x, y: (o[0]+n[0]*.048, x[0], y[0]))(*pan.frame([(-.014, .072)])))
    _release(skin, lock, ((-.8, .8), (.8, .8), (-1., .05), (1., .05)))
    for s in (-1., 1.):
        run = _belt(skin, back, [(s*.070, .232, .010), (s*.072, .180, .042), (s*.088, .060, .034), (s*.100, -.090, .034), (s*.092, -.205, .038), (s*.074, -.290, .056), (s*.058-.014, -.352, .090), (s*.050-.014, -.372, .128)], "Thread", .046, (0., s*5., 0., s*-8., s*-4., s*10., s*4., 0.))
        _slide(skin, _on(run, .40), .046)
        lap = _belt(skin, pan, [(s*.232, .150, .020), (s*.200, .120, .040), (s*.150, .098, .038), (s*.095, .082, .050), (s*.060-.014, .075, .052)], "Thread", .046, (s*35., s*10., 0., s*6., 0.))
        _slide(skin, _on(lap, .50), .046)
        _belt(skin, pan, [(s*.140, .080, .044), (s*.158, .030, .042), (s*.150, -.030, .036), (s*.168, -.090, .036)], "Thread", .034, (0., s*14., s*-10., s*-22.))
        relief(back, skin, rect(s*.070-.034, s*.070+.034, .208, .233, .004), [Ring(0., -.002), Ring(0., .034, rub=.6), Ring(.002, .036, rub=1.), Ring(.006, .036)], "Gun", [(rect(s*.070-.027, s*.070+.027, .215, .225, .001), sunk(.036, .020, .001), "Seal")])
    # Its foot: a box with rails.
    prism(skin, (0., 0., 0.), X, Z, np.array([(1.020, -.02), (1.400, -.02), (1.400, .220), (1.360, .412), (1.060, .408), (1.020, .240)]), .330, "Graphite", .006)
    for s in (-1., 1.):
        prism(skin, (1.180, s*.205, .012), X, Y, rect(-.420, .300, -.024, .024, .004), .040, "Gun", .003)
    return skin


def _folded_wall(site):
    """Behind the head: upright ribs on sheet, leather between them, held by strips."""
    skin = Plating(10)
    chart = plane((.434, 0., 0.), Y, Z)
    b = site.hoop(np.linspace(3., 4.98, 17))
    top = min(site.wall, 9.)
    roof = lambda y: min(float(np.interp(y, b[::-1, 1], b[::-1, 2])), top)-.035
    side = float(b[0, 1])-.050
    for y0, y1 in ((.345, .610), (.640, side)):
        hi = min(roof(y1), roof(y0))
        zs = [z for z in (.560, .705, .850, .995, 1.140) if z < hi-.05]+[min(hi, 1.285)]
        for z0, z1 in zip(zs, zs[1:]):
            relief(chart, skin, rect(y0, y1, z0+.0015, z1-.0015), TIGHT(.020), "Pad" if y0 < .5 else "Slate")
    if top > 1.4:
        _stowed(chart, skin, roof, side)
    for y in (.330, .625):
        bar(chart, skin, [(y, .54), (y, roof(y))], shaped(.028, -.006, .034, .005), "Slate", rub=.8, fine=.3)
        bolts(chart, skin, [(y, z) for z in np.arange(.60, roof(y)-.03, .17)], .034, .0045)
    return skin


# What the hands hold ----------------------------------------------------------------------------------------------------

# The grips are moulded to the hand of the body all people share, so every ship has the same ones, each on a foot of her own. Where the pivot
# of the stick and the carriage of the throttle stand; SpaceFighterSeat.h lays the hands on them with the same numbers.
STICK, STICK_YAW = (1.381, -.440, .575), 20.
LEVER = 1.310, .435, .5594
GRIPS = {"Bronze": "Steel", "Copper": "Gun", "Carbon": "Grip", "Keel": "Carbon", "Cool": "Faint", "Wave": "Slate", "Ceramic": "Mark", "Amber": "Lamp", "Slate": "Slate", "Steel": "Steel", "Seal": "Seal"}


def _held(skin, mesh, place):
    """A part of the moulded grips (millimetres, the other ship's axes) in the paints of this one."""
    for paint, faces in mesh.groups.items():
        p = place(np.array([np.asarray(q, float) for q in faces]))
        n = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
        area = np.linalg.norm(n, axis=1)
        ok = area > 1.e-12
        p, n, area = p[ok], n[ok]/area[ok, None], area[ok]
        n = Mesh.rounded(p, n, area, np.arange(len(p)), np.repeat(n[:, None], 3, 1))
        skin.tris(GRIPS[paint], p, n, np.tile((.25, .1), (len(p), 3, 1)))


def _grips(site, square):
    skin = Plating(13)
    z = CONSOLE[2]
    lid = plane((0., 0., z), X, Y)
    a = np.radians(STICK_YAW)
    turn = np.array([(np.cos(a), np.sin(a), 0.), (-np.sin(a), np.cos(a), 0.), (0., 0., 1.)])
    stick = lambda p: (p-moulded.PIVOT)*.001@turn.T+np.asarray(STICK)
    _held(skin, moulded.column(), stick)
    _held(skin, moulded._button(moulded.HOLD, "Wave", "Cool"), stick)
    o = np.asarray(STICK)*(1., 1., 0.)+Z*z
    if square:
        # A turned foot on a square plate, four screws.
        q = turned(rect(-.052, .052, -.052, .052, .012), -a)+o[:2]
        relief(lid, skin, q, [Ring(0., .0), Ring(0., .0085, rub=.7), Ring(.0015, .0100, rub=1.), Ring(.006, .0100)], "Slate")
        bolts(lid, skin, turned(np.array([(x, y) for x in (-.040, .040) for y in (-.040, .040)]), -a, (0., 0.))+o[:2], .010, .0042)
    lathe(skin, o, Z, ((.060, .002), (.057, .006), (.044, .010), (.036, .016), (.034, .024), (.029, .028), (.029, .034), (.018, .036)) if not square else ((.044, .009), (.044, .018), (.040, .021), (.031, .022), (.031, .034), (.018, .036)), "Hood" if not square else "Gun", 40, rub=.3)
    if not site.flies:
        return skin
    c = np.asarray(LEVER)
    slide = lambda p: (p-np.array((7000., 340., 663.)))*.001+c
    _held(skin, moulded.quadrant(), slide)
    _held(skin, moulded._button(moulded.BURN, "Copper", "Amber"), slide)
    # The rail it slides in: two slots with raised lips, a scale beside them, stops at both ends.
    top = .0165
    shape = rect(c[0]-.125, c[0]+.125, c[1]-.047, c[1]+.052, .008)
    slots = [(rect(c[0]-.104, c[0]+.104, c[1]+k*.024-.0145, c[1]+k*.024+.0145, .003), sunk(top, -.004, .0012), "Seal") for k in (-1., 1.)]
    relief(lid, skin, shape if square else soft(shape, .018), [Ring(0., -.002, dirt=.5), Ring(0., top-.0025, rub=.6), Ring(.0025, top, rub=.8), Ring(.007, top)], "Slate" if square else "Trim", slots)
    for k in range(15):
        block(lid, skin, (c[0]-.098+.014*k, c[1]+.0450), (.0012, .0062 if k % 7 else .0100), "Mark", foot=top-.0004, top=top+.0003, bevel=.0001)
    for x in (-.116, .116):
        flush(lid, skin, [(c[0]+x, c[1]+k) for k in (-.033, .036)], top, .0040)
    return skin


# The well ----------------------------------------------------------------------------------------------------------------

SOLE = (1.700, .046), .26             # where a heel stands and how a boot's sole rises from there, as the game holds the feet
TOES = .096, .256                     # inner and outer edge of a tread


def _well(site, square):
    """Pedals on a frame of their own, a kick plate before them, and a hooded strip of warm light on either side. Port half."""
    skin = Plating(11)
    (x0, z0), k = SOLE
    way = unit(np.array((1., 0., k)))
    inner, outer = TOES
    y = (inner+outer)/2.
    tread = plane((x0, y, z0-.006), way, Y)
    # Two rails along the floor and an axle; each tread rides on an arm and is pushed forward against a damper.
    for r in (.052, .300):
        prism(skin, (0., r, 0.), X, Z, np.array([(1.560, -.018), (2.130, -.018), (2.130, .010), (2.085, .062), (2.010, .062), (1.965, .016), (1.560, .016)]) if not square else np.array([(1.560, -.018), (2.150, -.018), (2.150, .075), (2.010, .075), (1.970, .020), (1.560, .020)]), .020, "Slate", .004 if not square else .002)
    tube(skin, np.array([(2.050, .036, .040), (2.050, .318, .040)]), .013, "Gun", 18, .6)
    for r in (.052, .300):
        lathe(skin, (2.050, r+(.010 if r > .1 else -.010), .040), Y*(1. if r > .1 else -1.), ((.020, 0.), (.022, .003), (.022, .008), (.017, .011), (0., .011)), "Steel", 18, rub=.7)
    prism(skin, (0., y, 0.), X, Z, np.array([(2.066, .024), (2.066, .058), (1.955, .092), (1.760, .044), (1.760, .030), (1.930, .060), (2.030, .024)]), .030, "Gun", .003)
    lathe(skin, (2.050, y-.022, .040), Y, ((.024, 0.), (.026, .002), (.026, .042), (.024, .044), (0., .044)), "Gun", 20, rub=.7)
    # The tread: a tray with a rim round heel and side, ribs across, the leading end turned up as a stop.
    shape = rect(-.075, .262, -.080, .080, .012 if square else .0)
    shape = shape if square else soft(shape, .034)
    relief(tread, skin, shape, [Ring(0., -.012), Ring(0., .0020, rub=.7), Ring(.0015, .0040, rub=1.), Ring(.0060, .0040, rub=.7), Ring(.0072, .0028), Ring(.009, .0)], "Gun")
    flip = plane(np.array((x0, y, z0-.006))-np.cross(way, Y)*.012, way, -Y)
    relief(flip, skin, shape*(1., -1.), [Ring(0., -.001), Ring(0., 0.)], "Slate", shade=False)
    for i in range(9):
        bar(tread, skin, [(-.040+.031*i, -.058), (-.040+.031*i, .058)], [(-.0055, -.001), (.0055, -.001), (.0030, .0046), (-.0030, .0046)], "Steel", rub=1. if 3 < i < 8 else .5, fine=.04)
    stop = plane(tread.frame([(.250, 0.)])[0][0], -Y, np.cross(way, Y))
    relief(stop, skin, (rect if square else lambda *q: soft(rect(*q), .014))(-.066, .066, -.004, .040), [Ring(0., -.008), Ring(0., .0), Ring(.0015, .0018, rub=1.), Ring(.004, .0018, rub=.5)], "Steel")
    back = plane(tread.frame([(.258, 0.)])[0][0], Y, np.cross(way, Y))
    relief(back, skin, (rect if square else lambda *q: soft(rect(*q), .014))(-.066, .066, -.004, .040), [Ring(0., -.002), Ring(0., 0.)], "Slate", shade=False)
    # Damper from the arm to the foot of the kick plate.
    tube(skin, np.array([(2.056, y+.030, .058), (2.160, y+.030, .076)]), .0130, "Graphite", 16, .4)
    tube(skin, np.array([(2.150, y+.030, .074), (2.236, y+.030, .089)]), .0070, "Gun", 12, .3)
    # Kick plate: leaning, pressed into ribs, scuffed low down.
    lean = plane((2.200, 0., -.010), Y, unit(np.array((.36, 0., 1.))))
    lean.side = -abs(lean.side) if lean.frame([(0., 0.)])[1][0][0] > 0. else lean.side
    relief(lean, skin, rect(-.001, .345, .0, .400), [Ring(0., -.012), Ring(0., 0.), Ring(.004, .0)], "Slate")
    for i in range(4):
        a, b = .026+.078*i, .086+.078*i
        relief(lean, skin, rect(a, b, .035, .345, .008) if square else soft(rect(a, b, .035, .345), .028), [Ring(0., -.001, dirt=.6), Ring(.006, .0085, rub=.9, dirt=.2), Ring(.012, .0100, rub=.7), Ring(.020, .0100, rub=.4)], "Trim")
    flush(lean, skin, [(a, .368) for a in (.020, .172, .325)], 0., .0050)
    # Side plate beside the calf, a strip of light under its hood.
    wall = plane((0., .366, 0.), X, Z)
    wall.side = -wall.side if wall.frame([(0., 0.)])[1][0][1] > 0. else wall.side
    q = np.array([(1.640, .040), (2.215, .040), (2.300, .330), (2.300, .420), (1.640, .420)])
    relief(wall, skin, q if square else soft(q, .040), [Ring(0., -.004, dirt=.6), Ring(0., .003, rub=.6), Ring(.0025, .0060, rub=.9), Ring(.010, .0060)], "Trim", [((rect(1.700, 2.180, .110, .270, .02) if square else soft(rect(1.700, 2.180, .110, .270), .050)), sunk(.0060, -.0010, .003), "Carbon")])
    bar(wall, skin, [(1.690, .345), (2.230, .345)], [(-.010, .004), (.016, .004), (.016, .030), (.011, .032), (.007, .026), (.007, .010), (-.010, .008)][::1], "Slate", rub=.6, fine=.3)
    bar(wall, skin, [(1.700, .3395), (2.220, .3395)], [(-.0030, .008), (.0050, .008), (.0050, .0125), (-.0030, .0125)], "Lamp", rub=0., fine=.3)
    flush(wall, skin, [(a, b) for a in (1.662, 1.950) for b in (.062, .398)], .006, .0045)
    return skin


def _stowed(chart, skin, roof, side):
    """What fills the tall wall behind the second seat, over the leather: breakers beside the head, a locker above them, a pouch and air
    further out. Port half."""
    sheet = lambda q, up=.010, paint="Trim", holes=(): relief(chart, skin, q, [Ring(0., -.004, dirt=.6), Ring(0., up-.0025, rub=.6), Ring(.0025, up, rub=1.), Ring(.012, up)], paint, holes)
    # Rails that cross the ribs. (The post in the middle belongs to neither half.)
    for z in (1.300, 1.585):
        bar(chart, skin, [(.012, z), (.604, z)], shaped(.022, -.006, .026, .004), "Slate", rub=.8, fine=.3)
        bolts(chart, skin, [(y, z) for y in (.050, .290, .372, .585)], .026, .0040)
    # Breakers: three rows of eight on a dark panel, a white tick over each.
    q = rect(.026, .309, 1.318, 1.568, .008)
    sheet(q, .012, "Trim", [(rect(.040, .295, 1.334, 1.552, .004), sunk(.012, .004, .0015), "Carbon")])
    flush(chart, skin, [(y, z) for y in (.033, .302) for z in (1.330, 1.443, 1.556)], .012, .0038)
    for row, z in enumerate((1.368, 1.436, 1.504)):
        for i in range(8):
            y = .058+.0312*i
            o, n, _, _ = chart.frame([(y, z)])
            out = .006 if (row, i) == (1, 5) else 0.       # (one is pulled)
            lathe(skin, o[0]+n[0]*.004, n[0], ((.0092, 0.), (.0092, .0030), (.0072, .0036), (.0058, .0040), (.0058, .0130+out), (.0046, .0145+out), (0., .0145+out)), "Gun", 12, rub=.6)
            block(chart, skin, (y, z+.021), (.012, .0022), "Mark", foot=.0040, top=.0047, bevel=.0001)
        bar(chart, skin, [(.050, z+.032), (.285, z+.032)], [(-.0005, .003), (.0005, .003), (.0005, .0046), (-.0005, .0046)], "Mark", rub=0., fine=.3)
    # A locker up to the roof, with two turn latches.
    hi = roof(.309)-.020
    q = np.array([(.026, 1.606), (.309, 1.606), (.309, hi), (.026, min(roof(.03)-.02, hi+.012))])
    sheet(q, .030, "Slate", [(rect(.052, .283, 1.632, 1.690, .008), sunk(.030, .022, .003), "Graphite")])
    for y in (.085, .250):
        o, n, _, _ = chart.frame([(y, 1.661)])
        lathe(skin, o[0]+n[0]*.022, n[0], ((.0165, 0.), (.0165, .0050), (.0150, .0064), (.0060, .0066), (0., .0066)), "Steel", 24, rub=.7)
        block(chart, skin, (y, 1.661), (.026, .0060), "Gun", foot=.0275, top=.0345, turn=.12, bevel=.001)
    # Further out: a leather pouch with two straps, and above it a grid that blows on the head, a lamp beside it.
    q = rect(.350, .602, 1.322, 1.470, .004)
    relief(chart, skin, q, TIGHT(.040), "Pad")
    relief(chart, skin, rect(.346, .606, 1.440, 1.560, .004), TIGHT(.048), "Pad")
    for y in (.410, .542):
        bar(chart, skin, [(y, 1.345), (y, 1.556)], [(-.013, .038), (.013, .038), (.013, .0515), (-.013, .0515)], "Thread", rub=.2, fine=.2)
        block(chart, skin, (y, 1.418), (.036, .024), "Steel", foot=.045, top=.0550, cut=.003, bevel=.001)
    lo, hi = 1.606, min(roof(.350), roof(.602))-.02
    if hi-lo > .10:
        z = (lo+hi)/2.
        sheet(np.array([(.350, lo), (.602, lo), (.602, hi), (.350, hi)]), .010, "Trim")
        for k in range(6):
            block(chart, skin, (.372+.0205*k, z), (.0085, hi-lo-.060), "Seal", foot=.008, top=.0104, bevel=.0004)
        relief(chart, skin, rect(.512, .586, z-.022, z+.022, .006), [Ring(0., .008), Ring(0., .024, rub=.6), Ring(.002, .026, rub=1.), Ring(.008, .026)], "Gun")
        block(chart, skin, (.549, z), (.052, .013), "Lamp", foot=.024, top=.0272, bevel=.0005)


def build(site, square):
    skin = Plating(12)
    for half in ((_folded_side(site), _folded_wall(site)) if square else (_smooth_side(site), _smooth_wall(site))):
        skin.add(half).add(half.mirrored())
    top = min(float(site.hoop(np.array([4.98]))[0][2]), site.wall)
    if square and top > 1.4:
        bar(plane((.434, 0., 0.), Y, Z), skin, [(0., 1.285), (0., top-.035)], shaped(.034, -.006, .034, .005), "Slate", rub=.8, fine=.3)
    if square:
        # Between the two shelves of switches: a plate that hides the lamp of the well, and what lies behind the dash.
        prism(skin, (0., 0., 0.), X, Z, np.array([(1.852, .872), (1.866, .800), (1.900, .735), (2.010, .735), (1.995, .872)]), .112, "Slate", .004)
        flush(plane((1.857, 0., .846), -Y, unit(np.array((-.014, 0., .072)))), skin, [(-.040, 0.), (.040, 0.)], .0, .0042)
    skin.add(_grips(site, square))
    foot = _well(site, square)
    skin.add(foot).add(foot.mirrored())
    return skin.add(_folded_chair() if square else _smooth_chair())
