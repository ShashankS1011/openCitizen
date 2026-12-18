"""Window louvres, curved timber knees, tensioned shade and glazed grilles.

The existing corrugated steel hood reaches 0.824 m from this wall. The
new projecting awning wraps it with a lower valance and two side knees.
The two screens sit between that hood and the recessed warm backing.
"""
from __future__ import annotations

from math import pi
import numpy as np

from .clay import Kiln, path, point, unit


def cloth(p, q, material, thickness=.009):
    """Closed two-sided cloth with a rolled thickness at each cut edge."""
    edge = np.gradient(q, axis=1)
    run = np.gradient(q, axis=0)
    n = unit(np.cross(edge, run))
    a = q+n*(thickness*.5)
    b = q-n*(thickness*.5)
    p.skin(a, material)
    p.skin(b, material, flip=True)
    for x, y in ((a[0], b[0]), (a[-1, ::-1], b[-1, ::-1]),
                 (a[::-1, 0], b[::-1, 0]), (a[:, -1], b[:, -1])):
        p.skin([y, x], material)


def _sail(u, v):
    # Outer straps pull a little beyond the rail. The middle hangs low
    # where six panels share the weight of the corded selvedge.
    dip = 1.-u*u
    belly = np.sin(v*pi)
    ripple = .012*np.cos(6.*pi*u+.61*v)+.004*np.sin(18.*pi*u-.82*v)
    return point((1.306+.195*v)*u,
                 .299+v*(.86+.095*dip)+.041*belly*u,
                 3.171-.701*v+.058*u*u-.074*v*dip-.104*belly*dip+ripple*belly)


def _rack(u, v):
    return point(u*(1.266+.101*v),
                 .293+.781*v+.057*v*(1.-u*u),
                 3.184-.872*v+.143*np.sin(pi*v)+.05*u*u-.003*v*(1.-u*u))


def _knee(p: Kiln, ride, key):
    """Pair of sabre-shaped braces with pins, recesses and return stays."""
    for side in (-1., 1.):
        u = .81*side
        foot = ride(u, 0.)
        edge = ride(u, .938)
        x = float(foot[0])
        b = p.front(x, .223, 2.979)
        b.tile((0., 0., 0.), (.213, .839, .109), "timber", .045, .008, 3)
        b.tile((0., .019, .049), (.147, .753, .041), key, .042, .007, 3)
        for shift in (-.325, .335):
            b.disc((0., shift, .073), .051, .021, "bronze")
            b.disc((0., shift, .092), .023, .031, "brass", 6)
        start = np.array([x, .279, 2.637])
        tip = edge-[0., .046, .041]
        curve = path(start, [x, .535, 2.603], tip-[0., .166, .067], tip, n=13)
        # A concave forged knee between the wall cleat and the load rail.
        p.tube(curve, np.linspace(.064, .039, len(curve)), "timber", 10)
        p.tube(curve+[0., 0., .043], .012, "brass", 8)
        p.tube(path(start+[0., 0., .238], curve[5]+[0., 0., .179],
                    curve[8], n=8), .023, "bronze")
        # Copper shoes sit directly on a timber rail underneath a seam.
        v = np.linspace(0., .963, 14)
        arm = ride(u, v)-[0., 0., .038]
        p.tube(arm, .042, "timber", 10)
        for i in (2, 9, 12):
            p.rod(arm[i], arm[i]+.039*unit(arm[i+1]-arm[i]), .048, "bronze")
        p.tube(path([x, .284, 3.339],
                    [.98*edge[0], .753, .5*(3.339+edge[2])-.055], edge,
                    n=7), .013, "bronze")
        p.rod(edge-[0., .032, .012], edge+[0., .032, .018], .031, "brass")
    for v, r in ((0., .048), (.956, .038)):
        arm = ride(np.linspace(-1., 1., 33), v)-[0., .004, .033]
        p.tube(arm, r, "timber", 10)
        for i, j in ((0, 1), (-1, -2)):
            p.rod(arm[i], arm[i]+.057*unit(arm[j]-arm[i]), r+.009, "brass")


def _return(p, ride, trim):
    """An upturned timber return binds the rear hood to the screen.
    Its lower edge is flush with the original folded lip at 0.824 m.
    The slats sit proud of a recessed backing as a single valved inlet.
    """
    def apron(u, v):
        seat = point(.965*u, .8-.014*u*u, 1.984)
        front = ride(u, .947)-[0., 0., .052]
        web = seat+(front-seat)*np.asarray(v)[..., None]
        web[..., 1] = seat[..., 1]+(front[..., 1]-seat[..., 1])*v**6
        return web

    u, v = np.meshgrid(np.linspace(-1., 1., 17), np.linspace(0., 1., 11))
    web = apron(u, v)
    cloth(p, web, "iron", .019)
    p.tube(web[0], .021, "bronze", 8)
    for t in (.133, .316, .493, .664):
        u, v = np.meshgrid(np.linspace(-1., 1., 17), np.linspace(t-.052, t+.052, 4))
        slat = apron(u, v)+point(0., .016-((v-t)*.22), 0.)
        cloth(p, slat, "timber", .018)
    for edge in (-1., -.68, -.306, 0., .306, .68, 1.):
        bar = apron(edge, np.linspace(.0, 1., 12))+[0., .023, 0.]
        p.tube(bar, .021, trim if abs(edge)==1. else "bronze", 8)
        for i in (1, 5):
            p.front(*bar[i]).disc((0., 0., .019), .014, .013, "brass", 8)


def sail(p: Kiln, dark=False):
    """Woven double curve with independent stitched tapes and scallops."""
    dye, key = ("indigo", "lagoon") if dark else ("madder", "clay")
    _knee(p, _sail, key)
    _return(p, _sail, key)
    bays = 6
    for k in range(bays):
        left, right = -1.+2.*k/bays, -1.+2.*(k+1)/bays
        u = np.linspace(left, right, 13)
        # Alternate broad cloth strips and narrow binding in the warp.
        v = np.array([0., .105, .206, .301, .398, .497, .6, .708, .811, .897, .925, .945, .958, 1.])
        x, y = np.meshgrid(u, v)
        sheet = _sail(x, y)
        cloth(p, sheet, "canvas" if k in (1, 4) else dye)
        for row, width, material in ((10, .008, "linen"), (12, .005, "linen")):
            p.tube(sheet[row]+[0., 0., .004], width, material, 6)
        # Stagger hand-cut lengths. Set rings into the hem, above headroom.
        rim = sheet[-1]
        a = np.linspace(0., 1., len(u))
        edge = rim+point(.008*np.cos(pi*a), .016-.046*np.sin(pi*a),
                         -.124-.041*np.sin(pi*a)**.8-.009*np.cos(k*1.4+a*2.1))
        middle = (rim+edge)*.5+[0., .016, 0.]
        cloth(p, np.array([rim, middle, edge]), dye, .011)
        p.tube(edge, .011, "linen", 7)
        p.tube((middle+edge)*.5+[0., .006, 0.], .006, "canvas", 6)
        for j in (2, 10):
            p.front(*middle[j]).disc((0., 0., .008), .012, .012, "brass", 7, b=0.)
    for edge in np.linspace(-1., 1., bays+1):
        cord = _sail(edge, np.linspace(0., 1., 18))
        p.tube(cord, .017 if abs(edge)==1. else .011, "linen", 8)
        p.tube(cord[-1]+[[0., -.027, -.039], [0., .004, -.061],
                          [0., .018, .006], [0., -.054, .018]], .009, "bronze", 7)


def laths(p: Kiln):
    """A sprung shade. Sun passes through the open ends of the ceramic ribs."""
    _knee(p, _rack, "lagoon")
    _return(p, _rack, "lagoon")
    widths = np.linspace(-1., 1., 18)
    for i, (a, b) in enumerate(zip(widths, widths[1:])):
        tongue = .02*np.cos(i*1.7)
        centre = .5*(a+b)
        # Half-round laths with a glazed bead on rain-facing ends.
        s = np.linspace(-1., 1., 7)[None, :]
        t = np.linspace(0., 1., 16)[:, None]
        u = centre+.428*(b-a)*s
        v = t*(1.+tongue+.022*(1.-s*s))
        q = _rack(u, v)+point(0., 0., .021*(1.-s*s))
        tone = "clay" if i in (1, 2, 8, 14, 15) else "slip" if i%3 else "sand"
        cloth(p, q, tone, .027)
        p.tube(q[-1], .016, "lagoon" if i%2 else "bronze", 8)
        for k in (1, 13):
            n = unit(np.cross(q[k, 4]-q[k, 2], q[k+1, 3]-q[k-1, 3]))
            p.rod(q[k, 3], q[k, 3]+n*.021, .013, "bronze", 8)
    for t in (.064, .861):
        p.tube(_rack(np.linspace(-1., 1., 19), t)-[0., 0., .026], .029, "bronze", 10)
    # Visible through the slat spacing from the pavement.
    for i, v in enumerate((.925, .941)):
        p.tube(_rack(np.linspace(-1., 1., 21), v)-[0., 0., .066+.031*i], .018, "lagoon", 9)


def _frame(p, key):
    # The lit pane ends at +0.015. The iron mullions end at +0.060.
    # Narrow stiles seat over them. The supports meet the existing sill.
    for x in (-.765, 0., .765):
        p.tile((x, 1.748, .078), (.056, 1.202, .075), "bronze", .011)
        p.tile((x, 1.754, .118), (.034, 1.154, .016), key, .009)
        for y in (1.203, 2.289):
            p.disc((x, y, .127), .022, .018, "brass", 8)
    for y in (1.168, 2.308):
        p.tile((0., y, .083), (1.552, .059, .071), "timber", .012)
        p.tile((0., y, .118), (1.517, .017, .018), "brass", .006)


def grille(p: Kiln, fan=False):
    """Pierced sunrise fan or a set of nested lenticular openings."""
    f = p.front()
    _frame(f, "clay" if fan else "lagoon")
    for centre in (-.3825, .3825):
        pane = f.place((centre, 1.748, 0.))
        if fan:
            # Upright lower slats and an upper half-wheel.
            for j in range(-2, 3):
                x = j*.119
                pane.brace((x, -.557, .095), (x, -.047, .095), .023, .029, "timber")
                pane.polygon([(x-.039, -.216), (x, -.403), (x+.039, -.216), (x, -.10)],
                             .103, .124, "clay" if j%2 else "slip", chamfer=.075)
            pane.tile((0., -.043, .098), (.736, .049, .036), "bronze")
            angles = np.linspace(0., pi, 29)
            for scale, radius, coat in ((1., .024, "clay"), (.78, .014, "brass"), (.33, .025, "slip")):
                q = point(.338*scale*np.cos(angles), -.023+.548*scale*np.sin(angles), .097)
                pane.tube(q, radius, coat)
            for a in np.linspace(.14, pi-.14, 11):
                x, y = .338*np.cos(a), .548*np.sin(a)
                pane.rod((x*.07, -.026+y*.07, .092), (x, -.026+y, .092), .011, "timber", 7)
            pane.disc((0., -.023, .117), .075, .042, "bronze", 18)
            pane.disc((0., -.023, .141), .048, .021, "lagoon", 18)
        else:
            for s in (-1., 1.):
                q = pane.place(mirror=s<0.)
                a = path((0., -.559, .091), (.352, -.191, .091),
                         (.352, .193, .091), (0., .558, .091), n=22)
                q.tube(a, .026, "lagoon", 9)
                q.tube(a*[.793, 1., 1.]+[0., 0., .009], .012, "brass", 7)
                for h in (-1., 1.):
                    c = path((.103, 0., .09), (.217, .257*h, .09), (.362, .316*h, .09))
                    q.tube(c, .022, "timber")
                    q.rod((.219, .224*h, .09), (.235, .555*h, .09), .012, "brass", 7)
                    q.polygon([(.179, .362*h), (.252, .299*h), (.308, .37*h), (.222, .473*h)],
                              .089, .128, "slip", chamfer=.09)
            for h in (-1., 1.):
                pane.brace((-.361, h*.081, .09), (.361, h*.081, .09), .021, .024, "bronze")
            pane.disc((0., 0., .094), .106, .043, "bronze", 24)
            pane.disc((0., 0., .125), .076, .026, "slip", 24)
            pane.disc((0., 0., .143), .045, .021, "lagoon", 14)
