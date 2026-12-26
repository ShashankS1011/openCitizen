"""Food, foliage, bottles, nets and loose stock. Every item sits on local Z=0.

All shapes are closed low-poly solids. Rows take a small seed so that no two
neighbours repeat. Nothing here collides: the shelf or tray below it does.
"""
from math import cos, pi, sin, tau
from random import Random


def tilted(m, angle):
    """Roll about local Y. Positive X slopes down for positive angles."""
    return m.moved(yaw=90.).pitched(angle).moved(yaw=-90.)


def turned(m, profile, coat, *, lobes=0, depth=0., n=12, twist=0.):
    """A lathe with soft lobes. The profile gives (height, radius)."""
    rows = []
    for k, (z, r) in enumerate(profile):
        rows.append([(r * (1. + depth * cos(lobes * a)) * cos(a + twist * k),
                      r * (1. + depth * cos(lobes * a)) * sin(a + twist * k), z)
                     for a in (tau * j / n for j in range(n))])
    m.loft(rows, coat)


def ball(m, r, coat, *, h=None, n=7):
    """A resting fruit, bun or float of radius r."""
    h = r if h is None else h
    m.lathe(((0., .44 * r), (.5 * h, .93 * r), (1.22 * h, .96 * r), (1.86 * h, .4 * r)), coat, n)


def horn(m, length, width, bend, coat, *, n=6, steps=5):
    """A tapered curved pod along +X that arches upward by bend."""
    pts = [(length * (t - .5), 0., .5 * width + bend * (1. - (2. * t - 1.) ** 2))
           for t in (i / steps for i in range(steps + 1))]
    m.cable(pts, lambda t: width * (.34 + .66 * sin(pi * min(1., .12 + .8 * t))), coat, n)


def leaf(m, base, tip, width, coat, droop=.25):
    """A folded leaf, four faces, closed."""
    dx, dy, dz = (b - a for a, b in zip(base, tip))
    run = max((dx * dx + dy * dy) ** .5, 1.e-4)
    sx, sy = -dy / run * width * .5, dx / run * width * .5
    if (dx * dx + dy * dy) ** .5 < .05 * abs(dz):
        sx, sy = width * .5, 0.
    mid = [a + .45 * d for a, d in zip(base, (dx, dy, dz))]
    left = (mid[0] + sx, mid[1] + sy, mid[2] - droop * width)
    right = (mid[0] - sx, mid[1] - sy, mid[2] - droop * width)
    for f in ((base, right, tip), (base, tip, left), (base, left, right), (left, tip, right)):
        m.face(f, coat)


def bush(m, rx, ry, rz, coats, leaves, seed, *, size=.2, low=-.75, n=6):
    """A foliage mass: a rough core with leaves rooted inside its skin."""
    rng = Random(seed)
    m.loft([[(.74 * rx * r * (.86 + .24 * rng.random()) * cos(tau * j / n + .3 * k),
              .74 * ry * r * (.86 + .24 * rng.random()) * sin(tau * j / n + .3 * k), .74 * z * rz)
             for j in range(n)] for k, (z, r) in enumerate(((-.82, .3), (-.42, .78), (.12, .9), (.55, .66), (.84, .24)))],
           coats[0])
    for i in range(leaves):
        w = low + (.97 - low) * (i + .5) / leaves
        a = i * 2.39996 + rng.random() * .5
        r = (1. - w * w) ** .5
        s = size * (.8 + .5 * rng.random())
        turn = rng.uniform(-.9, .9)
        x, y, z = r * cos(a), r * sin(a), w
        base = (.44 * rx * x, .44 * ry * y, .46 * rz * z)
        reach = .55 + .45 * rng.random()
        u, v = r * cos(a + turn) + .25 * cos(a), r * sin(a + turn) + .25 * sin(a)
        tip = (reach * rx * x + s * u, reach * ry * y + s * v, .9 * rz * z + s * (.35 * z - .28))
        leaf(m, base, tip, s * (.95 + .4 * rng.random()), coats[1 + i % (len(coats) - 1)], .16)


def spray(m, points, coat, leaves, size, seed, *, stem=None, width=.014, squash=1., wall=False):
    """A trailing stem with alternating leaves, or a creeper flat on a wall."""
    rng = Random(seed)
    m.cable(points, width, coat if stem is None else stem, 4)
    n = len(points) - 1
    for i in range(leaves):
        t = (i + .6) / leaves * n
        k = min(int(t), n - 1)
        p = tuple(a + (b - a) * (t - k) for a, b in zip(points[k], points[k + 1]))
        a = i * 2.4 + rng.random()
        s = size * (.75 + .5 * rng.random())
        if wall:
            leaf(m.elevation(), (p[0], p[2], -p[1]), (p[0] + s * cos(a), p[2] + s * sin(a) - .3 * s, .1 * s - p[1]), s * .6, coat, .1)
            continue
        leaf(m, p, (p[0] + s * cos(a), p[1] + squash * s * sin(a), p[2] - s * (.25 + .4 * rng.random())),
             s * .55, coat)


def crate(m, w, d, h, coat, post, *, slats=2, fill=None, level=.7, back=True):
    """An open slatted box. Returns the height of its filling."""
    if fill is None:
        m.box(0., 0., .012, w - .01, d - .01, .024, coat)
    for x in (-1., 1.):
        for y in (-1., 1.):
            m.box(x * (w * .5 - .018), y * (d * .5 - .018), h * .5, .034, .034, h, post)
    pitch = (h - .02) / slats
    for i in range(slats):
        z = .012 + (i + .55) * pitch
        for s in (-1., 1.):
            if back or s < 0.:
                m.box(0., s * d * .5, z, w + .012, .014, pitch * .74, coat)
            m.box(s * w * .5, 0., z, .014, d + .004, pitch * .74, coat)
    if fill is not None:
        m.box(0., 0., .5 * (h * level + .012), w - .012, d - .012, h * level + .012, fill)
    return h * level + .012


def heap(m, w, d, r, place, seed, *, crown=True, sink=.35):
    """Pack items in a staggered bed with a few on top. place(frame, index)."""
    rng = Random(seed)
    nx, ny = max(1, int(w / (2.02 * r))), max(1, int(d / (1.86 * r)))
    k = 0
    for j in range(ny):
        for i in range(nx - (j % 2 if nx > 2 else 0)):
            x = (i - .5 * (nx - 1 - (j % 2 if nx > 2 else 0))) * w / nx
            y = (j - .5 * (ny - 1)) * d / ny
            place(m.moved(x + rng.uniform(-.1, .1) * r, y + rng.uniform(-.1, .1) * r,
                          -sink * r + rng.uniform(-.12, .12) * r, rng.uniform(0., 360.)), k)
            k += 1
    if crown:
        for i in range(max(1, nx - 2)):
            place(m.moved((i - .5 * (max(1, nx - 2) - 1)) * w / nx, rng.uniform(-.2, .2) * d,
                          (.95 - sink) * r, rng.uniform(0., 360.)), k)
            k += 1


BOTTLES = (
    ((0., .84), (.06, 1.), (.56, 1.), (.7, .52), (.78, .32), (.97, .3)),
    ((0., 1.), (.05, 1.08), (.32, 1.12), (.5, .62), (.62, .3), (.97, .27)),
    ((0., .7), (.05, .78), (.72, .74), (.8, .34), (.97, .32)),
    ((0., .66), (.1, .98), (.3, 1.18), (.48, .9), (.6, .36), (.97, .3)),
    ((0., .9), (.42, .62), (.66, .84), (.74, .4), (.97, .34)),
)


def bottle(m, h, r, coat, cap, *, kind=0, band=None, n=7):
    form = BOTTLES[kind % len(BOTTLES)]
    m.lathe([(z * h - (.002 if z == 0. else 0.), a * r) for z, a in form], coat, n)
    m.drum(0., 0., .985 * h, .42 * r, .42 * r, .11 * h, cap, 6)
    if band is not None:
        # A paper sleeve or foil collar that follows the glass below it.
        def girth(t):
            for (z0, a), (z1, b) in zip(form, form[1:]):
                if t <= z1:
                    return r * (a + (b - a) * (t - z0) / (z1 - z0)) + .0018
        m.loft([[(a * cos(tau * j / n), a * sin(tau * j / n), t * h) for j in range(n)]
                for t, a in ((t, girth(t)) for t in (.16, .3, .4))], band)


def glass(m, h, r, coat, drink, *, n=9):
    """Stemmed glass with an opaque measure in it."""
    m.lathe(((-.002, .72 * r), (.03 * h, .66 * r), (.07 * h, .12 * r), (.46 * h, .1 * r), (.6 * h, .55 * r),
             (.8 * h, .94 * r), (h, 1.05 * r), (h, .95 * r), (.86 * h, .84 * r)), coat, n)
    m.drum(0., 0., .87 * h, .9 * r, .9 * r, .035 * h, drink, n)


def tumbler(m, h, r, coat, drink, *, n=8):
    m.lathe(((-.002, .8 * r), (.05 * h, .86 * r), (h, r), (h, .88 * r), (.7 * h, .84 * r)), coat, n)
    m.drum(0., 0., .73 * h, .88 * r, .88 * r, .06 * h, drink, n)


def fish(m, length, coat, belly, *, girth=.17, bend=0., eye=None):
    """Lies on its flank along X with the nose at +X."""
    q = m.section()
    w = girth * length
    rows = []
    for x, a, b in ((-.40, .16, .22), (-.28, .4, .42), (-.05, .84, .92), (.18, 1., 1.), (.36, .78, .84), (.5, .22, .3)):
        y = bend * length * (x * x * 4. - .3)
        rows.append([(y + .5 * w * a * cos(tau * j / 7.), .3 * w + .3 * w * b * sin(tau * j / 7.), x * length)
                     for j in range(7)])
    q.loft(rows, coat)
    y, z = bend * length * .34, .3 * w
    for side in (-1., 1.):
        leaf(m, (-.35 * length, y, z), (-.55 * length, y + side * .52 * w, z + .06 * w), .34 * w, belly, .16)
    leaf(m, (.16 * length, .36 * w - .07 * bend * length, z), (-.1 * length, .74 * w - .07 * bend * length, z + .05 * w), .3 * w, belly, .16)
    leaf(m, (.2 * length, -.05 * w, .56 * w), (.0, -.3 * w, .56 * w), .2 * w, belly, .2)
    m.drum(.335 * length, 0., .53 * w, .19 * w, .3 * w, .07 * w, belly, 7)
    if eye is not None:
        m.drum(.415 * length, .08 * w, .5 * w, .075 * w, .075 * w, .1 * w, eye, 6)


def net(m, surface, across, down, cord, coat):
    """A knotted mesh through surface(u, v). Both runs share every knot."""
    knots = [[surface(i / across, j / down) for j in range(down + 1)] for i in range(across + 1)]
    for i in range(across + 1):
        m.cable(knots[i], cord, coat, 3)
    for j in range(down + 1):
        m.cable([row[j] for row in knots], cord, coat, 3)


def cloth(m, rows, thick, coat, normal=(0., 0., 1.)):
    """A sheet through a grid of points, closed at every hem.

    Columns run right and rows run up when seen from the side ``normal``
    points to.
    """
    top = rows
    low = [[tuple(a - thick * n for a, n in zip(p, normal)) for p in r] for r in rows]
    a, b = len(top), len(top[0])
    for i in range(a - 1):
        for j in range(b - 1):
            m.face((top[i][j], top[i][j + 1], top[i + 1][j + 1], top[i + 1][j]), coat)
            m.face((low[i][j], low[i + 1][j], low[i + 1][j + 1], low[i][j + 1]), coat)
    for i in range(a - 1):
        m.face((top[i][0], top[i + 1][0], low[i + 1][0], low[i][0]), coat)
        m.face((top[i][-1], low[i][-1], low[i + 1][-1], top[i + 1][-1]), coat)
    for j in range(b - 1):
        m.face((top[0][j], low[0][j], low[0][j + 1], top[0][j + 1]), coat)
        m.face((top[-1][j], top[-1][j + 1], low[-1][j + 1], low[-1][j]), coat)


def drape(m, a, b, drop, folds, coat, *, depth=.035, gather=1., hem=0., thick=.012):
    """Hanging pleats between two rail points, seen from the front (-Y)."""
    n = folds * 2
    rows = []
    for f, g in ((1., gather), (.45, .5 * (1. + gather)), (0., 1.)):
        row = []
        for j in range(n + 1):
            t = j / n
            u = .5 + (t - .5) * g
            row.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + (depth if j % 2 else -depth),
                        a[2] + (b[2] - a[2]) * u - drop * f - (hem * sin(j * 1.9) if f == 1. else 0.)))
        rows.append(row)
    cloth(m, rows, thick, coat, (0., -1., 0.))


def hank(m, r, coat, tie, *, turns=3, cord=.02, n=11, seed=1):
    """A hung coil of cable. Local Z is the axis; the hook is at +Y."""
    rng = Random(seed)
    for k in range(turns):
        dx, dy, s = rng.uniform(-.08, .08) * r, rng.uniform(-.09, .03) * r, 1. + rng.uniform(-.07, .07)
        ring = [(dx + s * .84 * r * cos(tau * i / n + k), dy + s * r * sin(tau * i / n + k), .5 * cord + .55 * cord * k)
                for i in range(n)]
        m.cable([*ring, ring[0]], cord, coat, 5)
    m.box(0., .96 * r, .5 * cord * turns, .22 * r, .3 * r, cord * (turns + .7), tie)


def tray(m, w, d, rim, coat, base=None, *, cut=.03, sheet=False):
    """A lipped tray, or a plain baking sheet with two raised ends."""
    if sheet:
        m.box(0., 0., .005, w, d, .014, coat if base is None else base)
        for s in (-1., 1.):
            m.box(s * .5 * w, 0., .5 * rim, .01, d + .004, rim, coat)
        return .012
    m.box(0., 0., .005, w, d, .014, coat if base is None else base, cut=cut)
    m.rim(0., 0., 0., w + .012, d + .012, .014, cut, rim, coat, 1)
    return .012


def stain(m, r, coat, seed, *, stretch=1., n=9, thick=.0022):
    """A dried spill or worn patch, thin enough to walk over."""
    rng = Random(seed)
    k = [rng.uniform(.72, 1.12) for _ in range(n)]
    m.loft([[(stretch * r * f * q * cos(tau * i / n), r * f * q * sin(tau * i / n), z) for i, q in enumerate(k)]
            for z, f in ((-.004, 1.), (thick, .97))], coat)


def litter(m, spots, coats, size, seed, *, z=0.):
    """Small fallen leaves, crumbs or petals lying flat."""
    rng = Random(seed)
    for i, (x, y) in enumerate(spots):
        a, s = rng.uniform(0., tau), size * rng.uniform(.7, 1.2)
        leaf(m, (x, y, z - .0015), (x + s * cos(a), y + s * sin(a), z + .005), .55 * s, coats[i % len(coats)], .1)


def patch(m, w, h, coat, fix, seed, *, thick=.006):
    """A torn-edged repair sheet in the local XY plane with real fixings."""
    rng = Random(seed)
    pts = [(-.5, -.5), (.02, -.53), (.5, -.46), (.53, .04), (.46, .5), (-.06, .47), (-.52, .52), (-.48, 0.)]
    ring = [(w * (x + rng.uniform(-.03, .03)), h * (y + rng.uniform(-.03, .03))) for x, y in pts]
    m.loft([[(x, y, z) for x, y in ring] for z in (-.02, thick)], coat)
    for x, y in ((-.42, -.4), (.41, -.38), (.4, .4), (-.43, .42)):
        m.drum(x * w, y * h, thick, .009, .009, .01, fix, 5)


def towel(m, w, drop, coat, stripe, *, back=.6, seed=1):
    """Folded over a rail at the local origin. X runs along the rail."""
    rng = Random(seed)
    m.box(0., 0., .022, w, .068, .016, coat)
    for side, length in ((-1., drop), (1., back * drop)):
        for i in range(3):
            end = length + rng.uniform(-.014, .014)
            m.box((i - 1.) * w / 3., side * (.03 + .006 * (i % 2)), .026 - .5 * end, w / 3. + .004, .014, end, coat)
    for t in (.74, .85):
        m.box(0., -.034, .02 - drop * t, w * 1.004, .018, .021, stripe)


def mug(m, r, h, coat, drink=None, *, n=8, handle=True):
    m.lathe(((-.002, .7 * r), (.12 * h, .86 * r), (h, r), (h, .87 * r), (.7 * h, .82 * r)), coat, n)
    if drink is not None:
        m.drum(0., 0., .74 * h, .86 * r, .86 * r, .05 * h, drink, n)
    if handle:
        m.cable(((.8 * r, 0., .25 * h), (1.5 * r, 0., .3 * h), (1.55 * r, 0., .72 * h), (.88 * r, 0., .8 * h)),
                .2 * r, coat, 4)


def teapot(m, r, coat, trim, *, n=9):
    m.lathe(((-.002, .6 * r), (.1 * r, .72 * r), (.55 * r, r), (1.05 * r, .88 * r), (1.3 * r, .5 * r)), coat, n)
    m.lathe(((1.27 * r, .52 * r), (1.48 * r, .2 * r), (1.54 * r, .1 * r), (1.7 * r, .12 * r)), trim, 7)
    m.cable(((-.8 * r, 0., .5 * r), (-1.25 * r, 0., .7 * r), (-1.45 * r, 0., 1.2 * r), (-1.72 * r, 0., 1.3 * r)),
            lambda t: r * (.34 - .16 * t), coat, 5)
    m.cable(((.72 * r, 0., 1.12 * r), (1.3 * r, 0., 1.3 * r), (1.55 * r, 0., .85 * r), (1.3 * r, 0., .42 * r),
             (.86 * r, 0., .36 * r)), .15 * r, trim, 4)


def cake(m, r, h, sponge, cream, topping, berry, *, cut=0., tiers=2, n=14, berries=7):
    """Layer cake; ``cut`` degrees are already sold. The wedge opens at -Y."""
    def pie(z0, z1, a, coat):
        if cut:
            arc = [(a * cos(t), a * sin(t)) for t in
                   ((-90. + .5 * cut + (360. - cut) * i / n) * pi / 180. for i in range(n + 1))]
            pts = [(0., 0.), *arc]
        else:
            pts = [(a * cos(tau * i / n), a * sin(tau * i / n)) for i in range(n)]
        m.loft([[(x, y, z) for x, y in pts] for z in (z0, z1)], coat)
    step = h / tiers
    for i in range(tiers):
        pie(i * step - .001, (i + .72) * step, r, sponge)
        pie((i + .72) * step - .001, (i + 1.) * step, .975 * r, cream)
    pie(h - .001, h + .09 * h + .006, 1.035 * r, topping)
    for i in range(berries):
        a = (-90. + .5 * cut + (360. - cut) * (i + .5) / berries) * pi / 180.
        m.drum(.74 * r * cos(a), .74 * r * sin(a), 1.12 * h, .1 * r + .004, .1 * r + .004, .16 * r, berry, 6)


def stand(m, r, h, coat, trim, *, n=14):
    """Footed cake plate. The plate top is at h."""
    m.lathe(((-.002, .5 * r), (.01, .5 * r), (.03, .13 * r), (h - .03, .11 * r), (h - .01, r),
             (h + .012, 1.04 * r), (h, .94 * r)), coat, n)
    m.drum(0., 0., .45 * h, .16 * r + .006, .16 * r + .006, .018, trim, 7)
    return h


def shell(m, radius, count, coats, bead, *, spread=(6., 174.), thick=.07, hub=None):
    """A raised scallop in the local XY plane, opening toward +Y, facing +Z."""
    step = (spread[1] - spread[0]) / count
    for i in range(count):
        a = (spread[0] + (i + .5) * step) * pi / 180.
        long = radius * (.8 + .2 * sin(a) ** 2)
        half = step * .5 * pi / 180. * 1.05
        rows = []
        for r, f, b in ((.1, .9, .5), (.55, 1., .96), (.88, .96, 1.), (1., .42, .5)):
            r *= long
            w = r * sin(half) * f
            up = thick * b
            rows.append([(r * cos(a) - t * sin(a), r * sin(a) + t * cos(a), z)
                         for t, z in ((-w, -.3 * thick), (w, -.3 * thick), (.46 * w, up), (-.46 * w, up))])
        m.loft(rows, coats[i % len(coats)])
        if bead is not None:
            m.drum(.985 * long * cos(a), .985 * long * sin(a), .2 * thick, .03 * radius + .006, .03 * radius + .006,
                   .55 * thick, bead, 5)
    if hub is not None:
        m.drum(0., 0., .3 * thick, .19 * radius, .19 * radius, 1.3 * thick, hub, 12)
        m.drum(0., 0., 1.05 * thick, .11 * radius, .11 * radius, .4 * thick, coats[0], 10)


def flower(m, r, coat, centre, *, petals=5, cup=.3):
    """Open bloom facing +Z, five folded petals and a button."""
    for i in range(petals):
        a = tau * i / petals
        leaf(m, (.12 * r * cos(a), .12 * r * sin(a), 0.), (r * cos(a), r * sin(a), cup * r), .8 * r, coat, .12)
    m.drum(0., 0., .06 * r, .26 * r, .26 * r, .22 * r, centre, 5)


def bucket(m, r, h, coat, hoop, *, n=10):
    m.lathe(((-.002, .78 * r), (h, r), (h, .9 * r), (.84 * h, .87 * r)), coat, n)
    m.drum(0., 0., .28 * h, .87 * r, .87 * r, .05 * h, hoop, n)
    m.drum(0., 0., .97 * h, 1.04 * r, 1.04 * r, .035 * h, hoop, n)
    m.drum(0., 0., .83 * h, .9 * r, .9 * r, .06 * h, hoop, n)
