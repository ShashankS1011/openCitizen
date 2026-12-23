"""Bridges: desks for the crew, and the room between the bulkhead and the helm. NumPy only, metres, +X forward, +Y port, +Z up.

The pilot's own place is that of the Shrike (shrike_cockpit.py), moved to the seat. What stands around it is made here, from
the hull of each ship: walls that follow the skin, a sill to lay an arm on, a lined roof up to the first frame of the glass.
"""
from __future__ import annotations

import numpy as np

import shrike_cockpit as cockpit
from shrike_skin import Skin, Surface, pchip
from wyvern_refit_mesh import Mesh, norm

X, Y, Z = np.eye(3)


def station(seat, labels, scan):
    """A desk for one of the two behind the pilot: one display in a hood, keys, a hand rest with a ball."""
    skin, m = Skin(), Mesh()
    way = norm((.96, -.28*np.sign(seat[1]), 0.))
    B = np.array([way, np.cross(Z, way), Z])
    o = np.array(seat)
    P = lambda *p: o+np.array(p)@B
    turned = lambda b: np.array(b)@B
    box = lambda p, size, tone, cut=0., edge=0., basis=np.eye(3): m.box(P(*p), size, tone, cut, edge, turned(basis))
    # The foot, with open room for the knees, and the two cheeks that carry the desk.
    box((1.04, 0., .36), (.24, .80, .72), "Dark", 0., .004)
    for v in (-.415, .415):
        box((.86, v, .40), (.50, .030, .80), "Trim", .05, .006)
        box((.86, v*1.045, .42), (.34, .008, .46), "Graphite", .04, .003)
        box((.86, v, .012), (.54, .046, .024), "Carbon", .01, .003)
    box((.918, 0., .30), (.010, .60, .30), "Graphite", .02, .003)
    for k in range(5):
        box((.911, 0., .22+.040*k), (.008, .44, .012), "Seal")
    box((.905, 0., .055), (.008, .60, .012), "Lamp")
    # The desk leans towards the hands.
    lean = np.array([norm((.94, 0., .34)), Y, norm((-.34, 0., .94))])
    c = np.array((.755, 0., .790))
    on = lambda a, b, h: c+lean[0]*a+lean[1]*b+lean[2]*h
    box(c-lean[2]*.020, (.330, .830, .036), "Trim", .012, .006, lean)
    box(on(-.172, 0., -.018), (.034, .830, .044), "Pad", .008, .012, lean)
    box(on(.010, 0., .0005), (.280, .770, .004), "Carbon", .010, .0015, lean)
    for i in range(4):
        for j in range(11):
            box(on(-.075+.030*i, .035+.031*(j-5), .005), (.022, .024, .008), "Key" if (i, j) not in ((0, 0), (3, 10)) else "Wine", .003, .002, lean)
    right, up, out = (turned(k) for k in (-Y, lean[0], lean[2]))
    for i, label in enumerate(labels[:4]):
        cockpit.toggle(m, P(*on(.092, .060-.045*i, .0025)), right, up, out, label, False, i != 2)
    for i, label in enumerate(labels[4:]):
        cockpit.knob(m, P(*on(.055-.090*i, .275, .0025)), right, up, out, label, .5-1.1*i, .014)
    # The ball, for the hand that is nearer to the wall.
    side = -np.sign(seat[1])
    box(on(-.040, -.275, .008), (.150, .120, .014), "Pad", .020, .006, lean)
    m.lathe(P(*on(.000, -.275, .012)), out, ((0., .034), (.004, .034), (.006, .030)), "Graphite", 28)
    m.lathe(P(*on(.000, -.275, .012)), out, ((.004, .026), (.014, .0225), (.022, .013), (.0255, 0.)), "Steel", 28)
    # The display, square to the eye, set into a hood.
    c = np.array((.985, 0., 1.085))
    out = norm(np.array((.02, 0., 1.32))-c)
    right = norm(np.cross(Z, out))
    up = np.cross(out, right)
    b = np.array([right, up, out])
    w, h = .50, .27
    to = lambda x, y, z: c+right*x+up*y+out*z
    box(to(0., 0., -.045), (w+.090, h+.085, .070), "Trim", .022, .008, b)
    box(to(0., 0., -.010), (w+.034, h+.034, .016), "Graphite", .010, .003, b)
    for y, size in ((h/2.+.0085, (w+.034, .016)), (-h/2.-.0100, (w+.034, .019))):
        box(to(0., y, .001), (*size, .014), "Carbon", .003, .003, b)
    for x in (-1., 1.):
        box(to(x*(w/2.+.0085), 0., .001), (.016, h+.004, .014), "Carbon", .003, .003, b)
    for k in range(9):
        box(to((k-4)*.046, -h/2.-.0100, .0090), (.026, .0085, .005), "Key", .0015, .0012, b)
    box(to(0., h/2.+.055, .035), (w+.110, .024, .175), "Pad", .010, .008, b)
    for x in (-1., 1.):
        box(to(x*(w/2.+.047), .030, .010), (.014, h-.010, .110), "Pad", .010, .005, b)

    def quad(x, y, wide, high, lift, tone):
        q = [P(*to(x+i*wide/2., y+j*high/2., lift)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        skin.flat(tone, [(q[0], q[1], q[2]), (q[0], q[2], q[3])], np.tile(turned(out), (2, 1)))
    quad(0., 0., w, h, -.0015, "Screen")
    quad(0., .112, w-.030, .0016, -.0011, "Line")
    if scan:
        # What the aerials hear: a fan of bearings, and a fall of traces beside it.
        for r in (.045, .080, .115):
            t = np.linspace(.12, np.pi-.12, 41)
            a, d = ([P(*to(-.095+np.cos(q)*k, -.095+np.sin(q)*k*1.35, -.0011)) for q in t] for k in (r, r+.0014))
            a, d = np.array(a), np.array(d)
            skin.flat("Line", np.concatenate([np.stack((a[:-1], a[1:], d[1:]), 1), np.stack((a[:-1], d[1:], d[:-1]), 1)]), np.tile(turned(out), (80, 1)))
        for k in range(14):
            quad(.135, .088-.0135*k, .060+.040*(k*5 % 7)/6., .0020, -.0011, "Line")
    else:
        # The turret's field, and two columns of its loads.
        for x in (-.170, -.020):
            quad(x, -.005, .0016, .180, -.0011, "Line")
        for y in (-.095, .085):
            quad(-.095, y, .150, .0016, -.0011, "Line")
        quad(-.095, -.005, .030, .0016, -.0011, "Line")
        quad(-.095, -.005, .0016, .030, -.0011, "Line")
        for k in range(6):
            quad(.075+.028*k, -.095+.010*(1+k*3 % 5)*1.5, .016, .030*(1+k*3 % 5), -.0011, "Line")
    return skin, m


def mirrored(m, bits):
    """Puts bits, and their mirror image, into m."""
    for paint, tris in bits.groups.items():
        first = len(m.groups[paint])
        m.groups[paint] += tris+[tuple(np.asarray(t)*(1., -1., 1.))[::-1] for t in tris]
        for k in bits.round.get(paint, ()):
            m.round[paint] |= {first+k, first+len(tris)+k}


def room(body, wall, floor, door, foot, *, glass, joints, side=("Trim", "Pad", "Trim", "Graphite"), roof=("Pad", "Trim"), console=.585, inner=.36, lamps=((3.72, .10),), corner=0.):
    """(skin, hardware) of the walls, bulkhead, floor and roof of a bridge, both sides of it.

    body: the hull (its shoulder is the sill). wall: x of the bulkhead, and of the flank of the helm. door: half its width,
    height over the floor; None if one comes in from the side. foot: the most the floor may reach out. glass: x of the first frame. joints: cuts of the wall panels. corner: how much of the frame in the door is cut off above. console: height of the pilot's consoles over the floor.
    """
    half, bits = Skin(), Mesh()
    knee = lambda x: pchip(body.rows[:, 0], body.rows[:, 5:7], np.asarray(x, float))
    ground = lambda x: np.minimum(knee(x)[..., 0]-.16, foot)
    x0, x1 = wall

    def side_wall(x, t):
        x, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(t, float))
        k = knee(x)
        return np.stack((x, (k[..., 0]-.060)*(1.-t)+ground(x)*t+pchip([0., .30, .72, 1.], [0., .03, .01, 0.], t), (k[..., 1]-.02)*(1.-t)+floor*t), -1)
    at = Surface(side_wall, (.20, .10), side=1.)
    _, n, _, _ = at.frame([((x0+x1)/2., .5)])
    at.side = -1. if n[0][1] > 0. else 1.
    at.grid(half, "Seal", np.linspace(x0, x1, 34), np.linspace(0., 1., 12), .010)
    for a, b in zip(joints[:-1], joints[1:]):
        for (t0, t1), tone in zip(((.03, .16), (.16, .66), (.66, .90), (.90, .995)), side):
            q = at.panel(half, [(a, t0), (b, t0), (b, t1), (a, t1)], tone, gap=.004, edge=.014 if tone == "Pad" else .005, lift=.014 if tone == "Pad" else 0.)
            if tone == "Trim":
                at.screws(half, q, pitch=.40, off=.028, radius=.005)
    x = np.linspace(x0+.05, x1-.05, 30)
    for a, b in zip(x[:-1], x[1:]):
        p, q = (np.array((k, float(ground(np.array(k)))-.014, floor+.035)) for k in (a, b))
        half.flat("Lamp", [(p, q, q+Z*.014), (p, q+Z*.014, p+Z*.014)], np.tile(-Y, (2, 1)))
    # A rolled sill, on from the one beside the pilot.
    x = np.linspace(x0, x1, 40)
    e = np.column_stack((x, knee(x)))
    for (y0, z0), (y1, z1) in (((-.010, -.004), (-.030, .012)), ((-.030, .012), (-.056, .008)), ((-.056, .008), (-.072, -.030))):
        a, b = e+(0., y0, z0), e+(0., y1, z1)
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        half.flat("Trim", t, np.tile((0., -.5, 1.), (len(t), 1)))
    # Floor: plates on a dark ground, a walkway of grip down the middle.
    for a, b in zip(joints[:-1], joints[1:]):
        ya, yb = float(ground(np.array(a))), float(ground(np.array(b)))
        half.flat("Seal", [((a, 0., floor-.004), (b, 0., floor-.004), (b, yb, floor-.004)), ((a, 0., floor-.004), (b, yb, floor-.004), (a, ya, floor-.004))], np.tile(Z, (2, 1)))
        bits.box(((a+b)/2., .29, floor+.001), (b-a-.012, .56, .010), "Dark", .02, .003)
        for k in np.arange(a+.10, b-.06, .12):
            bits.box((k, .29, floor+.008), (.030, .44, .005), "Trim", .006, .0015)
        w = min(ya, yb)-.62
        if w > .15:
            bits.box(((a+b)/2., .59+w/2., floor+.001), (b-a-.012, w-.012, .010), "Graphite", .03, .003)
    # The flank of the helm, from its console to the wall.
    k = knee(np.array(x1))
    out = float(ground(np.array(x1)))
    p = np.array([(x1-.02, y, z) for y, z in ((inner, floor), (out, floor), (k[0]-.05, k[1]-.02), (.70, floor+console), (inner, floor+console))])
    half.flat("Trim", [(p[0], p[i], p[i+1]) for i in range(1, 4)], np.tile(-X, (3, 1)))
    half.flat("Dark", [(p[0]+X*.012, p[i]+X*.012, p[i+1]+X*.012) for i in range(1, 4)], np.tile(X, (3, 1)))
    mid, high = (.70+out)/2., floor+console/2.
    bits.box((x1-.028, mid, high), (.016, (out-.70)*.72, .36), "Graphite", .03, .004)
    for i in range(6):
        bits.box((x1-.040, mid, high-.10+.040*i), (.012, (out-.70)*.52, .014), "Seal")
    # The bulkhead with the door in it.
    s = np.linspace(5., 3., 31)
    arch = lambda x, off: (lambda b, n: b-n*off)(*body.port.frame(np.stack((np.full_like(s, x), np.minimum(s, 4.9995)), 1))[:2])
    b = arch(x0, .060)
    b[0, 1] = 0.
    b[:, 0] = x0
    w, high = door or (.5, 1.)
    g = float(ground(np.array(x0)))
    b[:, 2] = np.maximum(b[:, 2], floor)
    rim = np.concatenate((b, [(x0, g, floor), (x0, g, floor-.18)]))
    q = rim-(0., 0., floor)
    top = min(high, float(q[np.argmin(np.abs(b[:, 1]-w)), 2])-.03)
    hole = np.array([(x0, *((min(w, top*v[1]/max(v[2], 1.e-6)), top) if v[1]*top < w*v[2] else (w, max(0., v[2]*w/v[1])))) for v in q])+(0., 0., floor)
    hole[-1] = (x0, w, floor-.18)
    if door is None:
        hole = rim*(1., 0., 1.)
        for y, z, wide, tall, tone in ((1.36, 1.36, 2.50, 1.36, "Pad"), (1.36, .38, 2.50, .52, "Graphite")):
            bits.box((x0+.014, y, floor+z), (.022, wide, tall), tone, .05, .009)
    t = np.concatenate([np.stack((rim[:-1], rim[1:], hole[1:]), 1), np.stack((rim[:-1], hole[1:], hole[:-1]), 1)])
    half.flat("Trim", t, np.tile(X, (len(t), 1)))
    if corner:
        q = .16      # (it reaches in behind the wall)
        half.flat("Trim", [((x0-.004, w+q, floor+top+q), (x0-.004, w-corner-q, floor+top+q), (x0-.004, w+q, floor+top-corner-q))], [X])
    # The roof from there to the first frame: a dark ground, soft plates, a lamp along each side.
    def over(x, s):
        x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
        p, n, _, _ = body.back.frame(np.stack((x, s), -1).reshape(-1, 2))
        return (p-n*.075).reshape(*x.shape, 3)
    whole = Skin()
    up = Surface(over, (.20, .10), side=1.)
    _, n, _, _ = up.frame([((x0+glass)/2., 4.9)])
    up.side = -1. if n[0][2] > 0. else 1.
    up.grid(whole, "Seal", np.linspace(x0, glass, 24), np.linspace(3.02, 6.98, 61), .008)
    cut = np.linspace(x0+.01, glass-.03, max(2, int(round((glass-x0)/1.0))+1))
    for a, b in zip(cut[:-1], cut[1:]):
        for s0, s1, tone in ((3.04, 3.64, roof[1]), (3.80, 4.52, roof[0]), (4.52, 5.48, roof[1]), (5.48, 6.20, roof[0]), (6.36, 6.96, roof[1])):
            up.panel(whole, [(a, s0), (b, s0), (b, s1), (a, s1)], tone, gap=.005, edge=.012, lift=.012 if tone == "Pad" else .004)
        for s0, wide in lamps:
            for c in (s0, 10.-s0):
                up.panel(whole, [(a+.05, c-wide/2.), (b-.05, c-wide/2.), (b-.05, c+wide/2.), (a+.05, c+wide/2.)], "Lamp", gap=0., edge=.002, deep=.003, lift=.002)
    m = Mesh()
    mirrored(m, bits)
    return whole.add(half).add(half.mirrored()), m


def desks(places):
    """(skin, hardware) of several desks. places: (seat, labels, scan)."""
    skin, m = Skin(), Mesh()
    for place in places:
        s, bits = station(*place)
        skin.add(s)
        for paint, tris in bits.groups.items():
            first = len(m.groups[paint])
            m.groups[paint] += tris
            m.round[paint] |= {first+k for k in bits.round.get(paint, ())}
    return skin, m
