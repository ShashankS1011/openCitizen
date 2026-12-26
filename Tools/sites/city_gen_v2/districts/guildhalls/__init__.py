"""The two rooms behind the open front of the harbour guildhouse, in the host's own frame (front is -Y, floor at 0).

East: a boat hall, 13.6 x 16.3 m and 12.6 m high, open to the street through a gate 9 m wide. A wedge of the old building lies in its middle;
every version puts a harbour skiff around it. West: the room behind the windows, 12.5 x 16.3 m. Three trades by three rooms, as separate parts.
"""
from __future__ import annotations

import math
from math import cos, pi, sin, tau
from random import Random

from ...nightlane.metal import AMBER, COOL
from .. import everyday
from ..street_kitchens import stock

HOST = "cdi3_harbor_maritime_guildhouse_28m"
PREFIX = "ub49_guildhall_"
EAST = ("yard", "nets", "rescue")
WEST = ("office", "mess", "suits")
X0, X1, Y0, Y1 = -.25, 13.36, -7.1, 9.2                # inner faces of the boat hall
W0, W1 = -13.34, -.84                                  # of the room beside it
LOFT = 4.1                                             # the gallery at the back


def lamp(q, x, y, z, up, r=.46, coat=None, lm=2400, real=True, cool=False):
    """An enamelled works lamp on its cable."""
    g = q.moved(x, y, z); coat = q.enamel if coat is None else coat
    g.lathe([(0., r), (.05, r*.97), (.17, r*.74), (.27, r*.36), (.4, r*.17), (.47, r*.1)], coat, 18)
    g.drum(0, 0, .035, r*.9, r*.9, .02, q.arc if cool else q.warm, 18); g.ring(0, 0, .012, r, r, .025, .03, q.steel, 18); g.cable([(0, 0, .46), (0, 0, up-z)], .025, q.black, 5)
    if real: q.fixture("lamp", (x, y, z-.12), (0., -.12, -1.), (r*1.4, r*1.4), lm, 9., COOL if cool else AMBER)


def posts(q, xs, y, high, coat):
    """Steel uprights against a wall with their brackets."""
    for x in xs: q.box(x, y, high/2, .2, .26, high, coat); q.box(x, y, .09, .34, .34, .18, q.graphite); q.box(x, y, high-.2, .3, .34, .4, coat)


def shell(q, x0, x1, high, ribs, roof, board, seed, upper):
    """What makes walls of the bare box: uprights, a boarded or tiled lower wall, a picture rail, rafters and purlins."""
    rng = Random(seed); n = 5
    for i in range(n+1):
        y = Y0+.5+(Y1-Y0-1.)*i/n
        for x, s in ((x0, 1), (x1, -1)): q.box(x+s*.12, y, high/2, .24, .2, high-.05, ribs); q.box(x+s*.16, y, .1, .3, .3, .2, q.graphite); q.beam((x+s*.2, y, high-1.6), (x+s*1.7, y, high-.32), .12, ribs)
        q.box((x0+x1)/2, y, high-.24, x1-x0-.1, .16, .34, roof)
    for x in [x0+(x1-x0)*(i+.5)/6 for i in range(6)]: q.box(x, (Y0+Y1)/2, high-.05, .1, Y1-Y0-.2, .1, roof)
    for x, s in ((x0, 1), (x1, -1)):                    # boards between the uprights, no two the same width, some mended
        for i in range(n):
            a, b = Y0+.6+(Y1-Y0-1.)*i/n, Y0+.4+(Y1-Y0-1.)*(i+1)/n; z = .02
            for k in range(7):
                h = (.42, .36, .5, .4, .46, .38, .44)[(k+i) % 7]; c = board[rng.choice((0, 0, 0, 1))]; q.box(x+s*.035, (a+b)/2, z+h/2, .05, b-a, h-.014, c); z += h
            q.box(x+s*.06, (a+b)/2, z+.05, .1, b-a, .09, q.brass if board[0] != q.slate else q.steel)
    k = 13; w = (x1-x0-.5)/k
    for i in range(k):
        x = x0+.25+(i+.5)*w
        for z, h in ((.8, 1.56), (2.36, 1.5)): q.box(x, Y1-.035, z, w-.014, .05, h, board[rng.choice((0, 0, 1))])
    top = high-1.75                                     # above the boards: sheets in upright folds, then a band of glass bricks under the eaves, some of them lit
    for x, s in ((x0, 1), (x1, -1)):
        for i in range(n):
            a, b = Y0+.6+(Y1-Y0-1.)*i/n, Y0+.4+(Y1-Y0-1.)*(i+1)/n; k = 9; w = (b-a)/k; drop = 0. if rng.random() < .8 else .9
            for j in range(k): q.box(x+s*(.03+.02*(j % 2)), a+(j+.5)*w, (3.16+top-1.5-drop)/2, .06, w-.01, top-1.5-drop-3.16, upper[rng.random() < .1])
            q.box(x+s*.05, (a+b)/2, top-1.45, .12, b-a, .1, ribs); q.box(x+s*.05, (a+b)/2, 3.13, .14, b-a, .1, ribs)
            for j in range(6):
                for h in range(3): q.box(x+s*.03, a+(j+.5)*(b-a)/6, top-1.18+.47*h, .06, (b-a)/6-.05, .42, q.lit if rng.random() < .16 else q.pane)
    w = (x1-x0-.4)/22
    for i in range(22):
        q.box(x0+.2+(i+.5)*w, Y1-.03-.012*(i % 2), (3.16+top)/2, w-.01, .06, top-3.16, upper[rng.random() < .1])
    for z in (6.2, 9.):
        if z < high-1: q.box((x0+x1)/2, Y1-.12, z, x1-x0, .16, .14, ribs)
    side = x1 if seed % 2 else x0; s = -1 if seed % 2 else 1
    if seed % 3: q.cable([(side+s*.45, Y0+.7, 7.4), (side+s*.45, 3., 7.4), (side+s*.45, 5.4, 7.4), (side+s*.9, 6.2, 7.6), (side+s*.95, Y1-.2, 7.7)], .5, q.steel, 14); [q.box(side+s*.45, y, 7.4, .56, .07, .56, ribs, cut=.2) for y in (-5., -2., 1., 4.)]; [q.box(side+s*.45, y, 7.08, .3, .5, .14, q.graphite) for y in (-3.6, .4)]
    for i, (z, c) in enumerate(((3.55, q.brass), (3.8, q.steel), (4., q.blue))):   # service pipes over the picture rail, with a drop to the floor
        for x, s in ((x0, 1), (x1, -1)):
            if (i+seed) % 3 == 0 and s > 0: continue
            q.cable([(x+s*(.3+.04*i), Y0+.4, z), (x+s*(.3+.04*i), 6., z)], .07-.012*i, c, 8)


def loft(q, x0, x1, y, stair, coat, deck, seed):
    """The gallery along the back wall on slim posts, its rail, and a stair up one side. stair: -1 on the left wall, 1 on the right."""
    n = 5; q.box((x0+x1)/2, (y+Y1)/2, LOFT-.05, x1-x0-.3, Y1-y, .1, deck, True); q.box((x0+x1)/2, y+.05, LOFT-.18, x1-x0-.3, .12, .3, coat)
    for i in range(1, n): x = x0+(x1-x0)*i/n; q.box(x, y+.12, LOFT/2-.1, .13, .13, LOFT-.2, coat, True); q.beam((x, y+.12, LOFT-.95), (x, y+1., LOFT-.12), .08, coat); q.box(x, (y+Y1)/2, LOFT-.18, .1, Y1-y-.2, .2, coat)
    s = stair; xs = x0+.95 if s < 0 else x1-.95; run = 5.6; foot = y-run; steps = 21
    for i in range(steps):
        z = LOFT*(i+1)/steps; v = foot+run*(i+.5)/steps; q.box(xs, v, z-.025, 1.05, run/steps+.03, .05, deck); q.box(xs, v-run/steps/2+.02, z-.02, 1.05, .035, .055, q.brass)
    m = q
    for d in (-.55, .55):
        m.loft([[(xs+d-.03, foot, 0.), (xs+d+.03, foot, 0.), (xs+d+.03, foot+.32, 0.), (xs+d-.03, foot+.32, 0.)], [(xs+d-.03, y-.1, LOFT-.3), (xs+d+.03, y-.1, LOFT-.3), (xs+d+.03, y+.1, LOFT), (xs+d-.03, y+.1, LOFT)]], coat)
    q.face([(xs-.55, foot, 0), (xs+.55, foot, 0), (xs+.55, y, LOFT), (xs-.55, y, LOFT)], -1, True); inner = xs+.55 if s < 0 else xs-.55
    for i in range(0, steps+1, 3): v = foot+run*i/steps; q.box(inner, v, LOFT*i/steps+.5, .035, .035, 1., coat)
    q.beam((inner, foot, 1.02), (inner, y, LOFT+1.02), .06, q.timber, n=8); q.beam((inner, foot, .55), (inner, y, LOFT+.55), .025, coat)
    a, b = (xs+.6, x1-.2) if s < 0 else (x0+.2, xs-.6); k = int((b-a)/1.15)
    for i in range(k+1): q.box(a+(b-a)*i/k, y+.1, LOFT+.53, .045, .045, 1.06, coat)
    q.box((a+b)/2, y+.1, LOFT+1.08, b-a+.1, .09, .055, q.timber); q.solid((a+b)/2, y+.1, LOFT+.55, b-a, .08, 1.1)
    for z in (.3, .56, .82): q.box((a+b)/2, y+.1, LOFT+z, b-a, .022, .022, q.steel)
    return a, b


def rack(q, w, h, d, seed, coat, shelf, goods, levels=4):
    """Shelves full of stores; its back is at +Y. goods: which kinds, in turn."""
    rng = Random(seed); q = q.moved(0, 0, 0)
    for x in (-w/2, w/2):
        for y in (-d/2, d/2): q.box(x, y, h/2, .06, .06, h, coat)
        q.beam((x, -d/2, .1), (x, d/2, h*.5), .025, coat)
    q.solid(0, 0, h/2, w, d, h)
    for k in range(levels):
        z = .14+(h-.3)*k/levels; room = (h-.3)/levels-.08; q.box(0, 0, z, w, d, .035, shelf); x = -w/2+.1
        while x < w/2-.18:
            kind = goods[rng.randrange(len(goods))]; g = lambda u, r=0.: q.moved(x+u, rng.uniform(-.03, .03), z+.018, r)
            if kind == "bin":
                s = min(rng.uniform(.3, .46), w/2-x-.05); c = (q.blue, q.graphite, q.orange, q.slate, q.sage)[rng.randrange(5)]; t = min(room, rng.uniform(.2, .34)); p = g(s/2); p.taper(0, 0, 0, s-.03, d-.1, .03, [(0, .03), (t, 0.)], c, n=1); p.box(0, -d/2+.03, t*.62, s*.4, .015, .06, q.enamel)
            elif kind == "roll":
                s = .22; t = min(room, rng.uniform(.3, .6)); p = g(s/2); p.drum(0, 0, t/2, .1, .1, t, (q.wine, q.indigo, q.linen, q.sand, q.oxide)[rng.randrange(5)], 9); p.ring(0, 0, t*.6, .102, .102, .008, .03, q.brass, 9)
            elif kind == "box":
                s = min(rng.uniform(.26, .5), w/2-x-.05); t = min(room, rng.uniform(.14, .32)); p = g(s/2, rng.uniform(-4, 4)); p.box(0, 0, t/2, s-.04, d*.72, t, (q.timber, q.sand, q.weathered)[rng.randrange(3)], cut=.01); p.box(0, 0, t/2, .04, d*.73, t+.006, q.linen)
                if rng.random() < .4 and t*2 < room: p.box(.02, 0, t*1.4, s*.7, d*.6, t*.8, q.timber)
            elif kind == "can":
                s = .2; t = min(room, .27); p = g(.1); p.drum(0, 0, t/2, .085, .085, t, (q.red, q.enamel, q.blue, q.orange)[rng.randrange(4)], 10); p.ring(0, 0, t-.015, .087, .087, .01, .02, q.steel, 10)
            elif kind == "bottle":
                s = .13; p = g(.06); stock.bottle(p, min(room, rng.uniform(.24, .33)), .042, (q.jade, q.oxide, q.enamel, q.honey)[rng.randrange(4)], q.brass, kind=rng.randrange(5), band=q.linen if rng.random() < .5 else None)
            elif kind == "book":
                s = .055; t = min(room, rng.uniform(.26, .36)); g(.025).box(0, .05, t/2, .046, d*.62, t, (q.wine, q.indigo, q.graphite, q.hide, q.sage)[rng.randrange(5)]); g(.025).box(0, .05-d*.31, t*.7, .048, .006, .03, q.brass)
            else:
                s = .4; p = q.moved(x+.2, -.02, z+.12); stock.hank(p.section(), .15, (q.orange, q.linen, q.black)[rng.randrange(3)], q.brass, turns=4, cord=.026, seed=rng.randrange(99))
            x += s+.02+(rng.random() < .12)*.25


def chart(q, w, h, seed, sea, lands, real=True):
    """A relief chart of the coast: layers of board, brass routes with their pins, a row of small lamps above. Its back is at +Y."""
    rng = Random(seed); q.box(0, 0, 0, w, .05, h, sea)
    for a, b, c, d in ((0, h/2+.05, w+.22, .1), (0, -h/2-.05, w+.22, .1)): q.box(a, -.03, b, c, .12, d, q.timber)
    for s in (-1, 1): q.box(s*(w/2+.05), -.03, 0, .1, .12, h, q.timber)
    for k in range(4):
        cx, cz = rng.uniform(-.42, .42)*w, rng.uniform(-.38, .38)*h; r = rng.uniform(.17, .33)*h; ph = [rng.uniform(0, tau) for _ in range(4)]; am = [rng.uniform(.1, .28), rng.uniform(.06, .16), rng.uniform(.03, .08), .03]
        for j, c in enumerate(lands):
            f = 1-.24*j; P = []
            for i in range(40):
                a = tau*i/40; rr = r*f*(1+sum(am[m]*sin((m+2)*a+ph[m]) for m in range(4))); P.append((min(max(cx+1.5*rr*cos(a), -w/2+.02), w/2-.02), min(max(cz+rr*sin(a), -h/2+.02), h/2-.02)))
            y = -.025-.016*(j+1); q.loft([[(u, y+.016, v) for u, v in P[::-1]], [(u, y, v) for u, v in P[::-1]]][::1], c, caps=False); q.face([(u, y, v) for u, v in P], c)
    pins = [(rng.uniform(-.44, .44)*w, rng.uniform(-.4, .4)*h) for _ in range(9)]
    for (a, b), (c, d) in zip(pins, pins[1:]):
        mid = ((a+c)/2+(d-b)*.16, (b+d)/2-(c-a)*.16); q.cable([(a, -.1, b), (.25*a+.5*mid[0]+.25*c, -.1, .25*b+.5*mid[1]+.25*d), (c, -.1, d)], .012, q.brass, 4)
    for i, (a, b) in enumerate(pins): g = q.moved(a, -.1, b); g.box(0, 0, 0, .05, .03, .05, q.amber if i % 3 else q.cyan, cut=.012); q.beam((a, -.02, b), (a, -.1, b), .012, q.steel)
    for i in range(3): x = (i-1)*w*.33; q.beam((x, -.03, h/2+.1), (x, -.42, h/2+.26), .025, q.brass, n=6); q.box(x, -.44, h/2+.24, .5, .09, .07, q.brass, cut=.02); q.box(x, -.44, h/2+.2, .44, .06, .012, q.warm)


def counter(q, w, d, body, top, seed, screens=2, h=1.08):
    """A long counter, its customers at -Y: slatted front, foot rail, worn top, and the day's work lying on it."""
    rng = Random(seed); q.box(0, .06, h/2-.02, w-.1, d-.2, h-.1, body); q.box(0, .03, .07, w-.2, d-.2, .14, q.graphite); q.box(0, 0, h-.03, w+.08, d, .06, top, cut=.03); q.solid(0, 0, h/2, w, d, h)
    n = int(w/.13)
    for i in range(n): q.box(-w/2+.1+(w-.2)*(i+.5)/n, -d/2+.12, h*.52, .07, .05, h*.68, q.timber if i % 9 else q.brass)
    q.beam((-w/2+.1, -d/2-.03, .2), (w/2-.1, -d/2-.03, .2), .045, q.brass, n=8)
    for i in range(int(w/1.2)): q.beam((-w/2+.3+i*1.2, -d/2-.03, .2), (-w/2+.3+i*1.2, -d/2+.14, .2), .03, q.brass)
    for i in range(screens):
        g = q.moved(-w/2+w*(i+.5)/screens, .12, h, rng.uniform(-14, 14)); g.drum(0, 0, .015, .13, .1, .03, q.graphite, 14); g.beam((0, .02, .02), (0, .06, .3), .035, q.steel, n=6); p = g.moved(0, .05, .33).pitched(14); p.box(0, 0, 0, .52, .025, .32, q.graphite, cut=.02); p.box(0, .015, 0, .47, .006, .27, q.cyan if i % 2 else q.amber)
    for i in range(int(w*1.6)):
        g = q.moved(rng.uniform(-.46, .46)*w, rng.uniform(-.3, -.05)*d, h, rng.uniform(-25, 25)); k = rng.randrange(5)
        if k == 0:
            for j in range(3): g.box(rng.uniform(-.02, .02), 0, .004+.006*j, .21, .29, .005, q.linen)
        elif k == 1: stock.mug(g, .04, .095, (q.enamel, q.blue, q.wine)[rng.randrange(3)], q.oxide)
        elif k == 2: g.box(0, 0, .03, .24, .3, .05, (q.wine, q.indigo, q.hide)[rng.randrange(3)]); g.box(.004, 0, .03, .235, .292, .036, q.linen)
        elif k == 3: stock.tray(g, .34, .24, .05, q.timber); g.box(0, 0, .02, .2, .14, .03, q.linen)
        else: g.lathe([(0, .05), (.02, .055), (.03, .02), (.1, .018), (.115, .03)], q.brass, 10)


def bench(q, w, coat, wood):
    for i in range(4): q.box(0, -.18+.12*i, .45, w, .1, .04, wood)
    for i in range(3): q.box(0, .27, .6+.13*i, w, .035, .1, wood)
    for x in (-w/2+.2, w/2-.2): q.box(x, 0, .21, .06, .44, .42, coat); q.beam((x, .22, .4), (x, .3, .98), .05, coat)
    q.solid(0, 0, .235, w, .5, .47)


def table(q, w, d, wood, coat, seed, stools=True, laid=True):
    rng = Random(seed); q.box(0, 0, .74, w, d, .06, wood, cut=.05); q.solid(0, 0, .38, w, d, .76)
    for x in (-w/2+.35, w/2-.35): q.box(x, 0, .36, .1, d*.62, .7, coat, cut=.03); q.box(x, 0, .03, .14, d*.86, .06, coat)
    q.box(0, 0, .3, w-.7, .06, .1, coat); n = int(w/.62)
    for i in range(n):
        for s in (-1, 1):
            x = -w/2+w*(i+.5)/n
            if stools and rng.random() < .93: g = q.moved(x+rng.uniform(-.05, .05), s*(d/2+.24+rng.uniform(0, .16)), 0, rng.uniform(0, 90)); g.lathe([(0, .15), (.03, .16), (.06, .05), (.4, .045), (.42, .15), (.455, .17), (.47, .15)], (q.timber, coat)[rng.random() < .3], 12)
            if laid and rng.random() < .62:
                g = q.moved(x, s*d*.27, .77, rng.uniform(-20, 20)); g.lathe([(0, .07), (.012, .115), (.022, .12), (.02, .1)], q.enamel, 14); g.drum(0, 0, .024, .085, .085, .02, (q.oxide, q.honey, q.sage)[rng.randrange(3)], 10); stock.mug(q.moved(x+.19, s*d*.2, .77), .037, .09, (q.enamel, q.blue)[rng.randrange(2)], q.oxide)
    if laid:
        for i in range(max(1, n//2)): stock.bottle(q.moved(-w/2+w*(i+.7)/(n//2+.4), rng.uniform(-.06, .06), .77), .27, .042, (q.jade, q.honey)[i % 2], q.brass, kind=i)


def suit(q, coat, trim, seed):
    """Oilskins on a hook: sleeves down, trousers folded over the braces, boots below. Hook at z 0, wall at +Y."""
    rng = Random(seed); w = 1.+rng.choice((-.28, -.04, 0., .05, .2))
    ring = lambda z, a, b, x=0., y=-.12: [(x+a*cos(tau*i/12), y+b*sin(tau*i/12), z) for i in range(12)]
    q.beam((0, .02, .03), (0, -.14, .06), .03, q.brass); q.loft([ring(-1.02*w, .27, .12), ring(-.7, .25, .11), ring(-.3, .26, .11), ring(-.12, .2, .09), ring(-.03, .08, .06)], coat)
    for s in (-1, 1): q.loft([ring(-.86-.05*s*rng.random(), .062, .06, s*.36, -.14), ring(-.5, .075, .065, s*.34), ring(-.16, .08, .07, s*.21)], coat); q.loft([ring(-.84, .068, .066, s*.36, -.14), ring(-.8, .07, .068, s*.357, -.14)], trim)
    q.loft([ring(-.62, .262, .122), ring(-.56, .264, .124)], trim); q.box(0, -.235, -.55, .025, .02, .9, q.steel)
    for s in (-1, 1): g = q.moved(s*.12, -.16, -1.78+.02*rng.random(), rng.uniform(-14, 14)); g.loft([[(x*.055, y*.13-.03, 0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(x*.055, y*.12-.03, .1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(x*.055, y*.06+.02, .15) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(x*.06, y*.065+.02, .38) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], q.graphite if coat != q.graphite else q.orange)


def helmet(q, coat, visor):
    q.lathe([(0, .1), (.02, .145), (.12, .165), (.22, .14), (.29, .08), (.31, .02)], coat, 14); q.ring(0, 0, .015, .13, .13, .03, .03, q.steel, 14)
    q.loft([[(.13*cos(a)*k, .17*sin(a)*k-.01, z) for a in [pi+pi*(.12+.76*i/8) for i in range(9)]] + [(.1*cos(a)*k, .13*sin(a)*k, z) for a in [pi+pi*(.12+.76*i/8) for i in range(8, -1, -1)]] for z, k in ((.08, 1.), (.14, 1.03), (.2, .93))], visor)


def model(q, size, coat, trim, up, kind):
    """A builder's model of a ship, hung on two wires."""
    n = 12; P = ((-1., .03, .03), (-.8, .11, .08), (-.45, .17, .12), (.1, .19, .14), (.55, .16, .12), (.85, .1, .1), (1., .07, .07)); s = size/2
    ring = lambda t, a, b: [(t*s, a*s*cos(tau*i/n), b*s*sin(tau*i/n)*(1.15 if sin(tau*i/n) > 0 else .8)) for i in range(n)]
    q.loft([ring(*p) for p in P], coat)
    for side in (-1, 1):
        if kind == 0: q.loft([[(-.05*s, side*.12*s, 0), (.6*s, side*.12*s, 0), (.6*s, side*.12*s, .03*s), (-.05*s, side*.12*s, .03*s)][::side], [(.45*s, side*.62*s, -.05*s), (.75*s, side*.62*s, -.05*s), (.75*s, side*.62*s, -.03*s), (.45*s, side*.62*s, -.03*s)][::side]], trim)
        elif kind == 1: q.moved(.35*s, side*.3*s, 0).loft([[(t*s, .07*s*cos(tau*i/8), .07*s*sin(tau*i/8)) for i in range(8)] for t in (-.4, .4)], trim); q.box(.35*s, side*.2*s, 0, .2*s, .2*s, .04*s, trim)
        else: q.box(0, side*.2*s, .02*s, 1.1*s, .05*s, .1*s, trim)
    q.box(-.2*s, 0, .16*s, .5*s, .1*s, .1*s, trim, cut=.02*s); q.box(-.42*s, 0, .17*s, .08*s, .11*s, .05*s, q.cyan)
    for x in (-.6*s, .6*s): q.cable([(x, 0, .05*s), (x*.7, 0, up)], .008, q.steel, 3)


# ---- the skiff: stations y, half beam, keel, chine, deck
HULL = ((-6.75, .04, 2.3, 2.42, 2.64), (-6.4, .5, 1.86, 2.1, 2.7), (-5.9, .95, 1.5, 1.86, 2.77), (-5.2, 1.4, 1.17, 1.6, 2.82), (-4.6, 1.72, .98, 1.42, 2.84), (-4., 1.98, .88, 1.3, 2.84), (-3., 2.17, .85, 1.26, 2.82), (-1.5, 2.26, .84, 1.24, 2.79), (.6, 2.28, .84, 1.24, 2.76), (2.8, 2.26, .84, 1.26, 2.74), (4.6, 2.2, .86, 1.3, 2.73), (5.7, 2.08, .95, 1.38, 2.72), (6.3, 1.9, 1.22, 1.58, 2.68))
BOAT = 6.7


def across(b, k, c, d, v):
    """Half width of the hull at a height v between chine and deck: a soft belly, drawn in at the rail."""
    t = (v-c)/(d-c); return b*(1.+.11*sin(pi*min(t*1.12, 1.))-.05*max(t-.6, 0.)/.4)


def skiff(q, hull, belly, stripe, cabin=True, pods=2, upper=None):
    """A harbour skiff on its cradle: sharp bow, flat keel, soft sides; a low trunk cabin (over the old one) with the wheelhouse on it."""
    upper = hull if upper is None else upper; T = (0., .18, .38, .52, .62, .82, 1.)
    def section(y, b, k, c, d): r = [(across(b, k, c, d, c+t*(d-c)), y, c+t*(d-c)) for t in T]; return [(-.88*b, y, k), (.88*b, y, k), *r, *[(-x, v, z) for x, v, z in r[::-1]]]
    S = [section(*s) for s in HULL]; n = len(S[0]); side = (belly, hull, hull, stripe, hull, hull); coat = (belly, belly, *side, q.deck, *side[::-1], belly); g = q.moved(BOAT)
    for a, b in zip(S, S[1:]):
        for i in range(n): j = (i+1) % n; g.face([a[i], a[j], b[j], b[i]][::-1], coat[i], False)
    g.face(S[0], hull); g.face(S[-1][::-1], hull); g.solid(0, .2, 1.8, 4.3, 11.6, 1.9); at = lambda s, y, z, o=0.: (s*(across(*next((b+(B-b)*(y-u)/(v-u), 0, c+(C-c)*(y-u)/(v-u), d+(D-d)*(y-u)/(v-u)) for (u, b, k, c, d), (v, B, K, C, D) in zip(HULL, HULL[1:]) if u <= y <= v), z)+o), y, z)
    for s in (-1, 1):                                   # rubbing strake, hand rail, cleats, round ports, fenders
        g.cable([(s*(across(b, k, c, d, c+.8*(d-c))+.02), y, c+.8*(d-c)) for y, b, k, c, d in HULL], .12, q.black, 8); R = [(s*.9*b, y, d+.55) for y, b, k, c, d in HULL[1:-1]]; g.cable(R, .035, q.steel, 6); g.cable([(x, y, z-.26) for x, y, z in R], .02, q.steel, 5)
        for y, b, k, c, d in HULL[2:-1]: g.beam((s*.92*b, y, d-.02), (s*.9*b, y, d+.55), .03, q.steel, n=6)
        for y in (-3.8, .4, 4.9): g.box(s*2., y, 2.83, .1, .34, .07, q.brass)
        for y in (-3.5, -2.75, -2.): x, _, z = at(s, y, 2.16); p = g.moved(x, y, z, 90*s).section(); p.ring(0, 0, .01, .15, .15, .045, .05, q.brass, 14); p.drum(0, 0, .012, .12, .12, .03, q.pane, 14)
        for y in (-.6, 1.5, 4.6) if s > 0 else (-1.2, 2.2): x, _, z = at(s, y, 2.); p = g.moved(x+s*.1, y, z-.12); p.lathe([(-.34, .05), (-.28, .11), (.2, .11), (.27, .05), (.33, .025)], q.enamel, 10); p.cable([(0, 0, .3), (-s*.1, 0, .85)], .018, q.linen, 4)
        for y in (3.3,) if pods == 2 or s < 0 else (): engine(g.moved(s*2.86, y, 1.85), upper, stripe); g.box(s*2.45, y, 1.95, .5, .7, .16, q.graphite)
        if pods != 2 and s > 0: g.box(2.42, 3.3, 1.95, .34, .7, .2, q.graphite); [g.cable([(2.5, 3.1+.14*i, 1.95), (2.75, 3.1+.14*i, 1.8), (2.8+.05*i, 3.1+.2*i, 1.35-.1*i)], .035, (q.red, q.brass, q.black, q.cyan)[i], 6) for i in range(4)]
    if cabin:
        g.taper(0, 1.55, 0, 2.94, 6.5, .5, [(2.7, 0.), (3.2, .03)], upper, n=3); g.taper(0, 1.55, 0, 2.8, 6.36, .5, [(3.2, .0), (3.62, .1)], q.pane, n=3); g.taper(0, 1.55, 0, 2.94, 6.5, .5, [(3.6, .12), (3.68, .03), (3.8, .05), (3.86, .2)], upper, n=3)
        for i in range(6):
            for s in (-1, 1): g.box(s*1.38, -.9+1.05*i, 3.41, .1, .12, .44, upper)
        g.taper(0, -.2, 0, 2.3, 2.5, .4, [(3.8, 0.), (4.12, .02)], upper, n=2); g.taper(0, -.2, 0, 2.22, 2.42, .4, [(4.1, .02), (4.86, .14)], q.pane, n=2); g.taper(0, -.28, 0, 2.6, 3., .4, [(4.84, .3), (4.9, .02), (4.98, 0.), (5.06, .2)], stripe, n=2)
        for x in (-1.02, 1.02):
            for y in (-1.3, .92): g.beam((x, y, 4.05), (x*.9, y*.92-.02, 4.9), .1, upper)
        g.box(0, -1.32, 4.5, .07, .07, .8, upper); g.beam((0, .5, 5.), (0, .75, 6.1), .07, q.steel, n=6); g.box(0, .68, 5.75, 1.5, .05, .05, q.steel); g.drum(.6, .68, 5.88, .14, .14, .16, q.enamel, 12); g.drum(-.5, .68, 5.85, .07, .07, .12, q.amber, 10); g.moved(-.7, -1.3, 5.1).pitched(-90).lathe([(0, .09), (.12, .15), (.2, .15)], q.steel, 12); g.moved(-.7, -1.5, 5.1).pitched(-90).drum(0, 0, 0, .13, .13, .02, q.white, 12)
        g.box(.4, 2.6, 3.93, 1., .9, .16, q.graphite, cut=.05); [g.box(.4, 2.25+.12*i, 4.02, .86, .05, .03, q.steel) for i in range(7)]; stock.hank(g.moved(-.7, 3.4, 3.87), .3, q.linen, q.brass, turns=5, cord=.04)
    stock.hank(g.moved(.1, -4.4, 2.85), .32, q.linen, q.brass, turns=5, cord=.045); g.drum(0, -5.4, 2.95, .14, .14, .26, q.steel, 12); g.box(0, 5.3, 2.95, 1.6, .5, .4, upper, cut=.05)
    return g


def engine(q, coat, trim):
    """A lift engine pod, along Y."""
    n = 16; R = ((-1.05, .2), (-1., .36), (-.7, .43), (.3, .43), (.8, .33), (1.05, .25)); q.loft([[(r*cos(tau*i/n), y, r*sin(tau*i/n)) for i in range(n)][::-1] for y, r in R], coat)
    for y, r in ((-.62, .445), (.28, .445)): q.loft([[(r*cos(tau*i/n), v, r*sin(tau*i/n)) for i in range(n)][::-1] for v in (y-.05, y+.05)], trim)
    q.loft([[(.3*cos(tau*i/n), y, .3*sin(tau*i/n)) for i in range(n)][::-1] for y in (-1.06, -1.02)], q.black)
    for i in range(9): a = tau*i/9; q.beam((.05*cos(a), -1.07, .05*sin(a)), (.29*cos(a+.3), -1.07, .29*sin(a+.3)), .05, q.steel, .015)


def cradle(q, coat):
    g = q.moved(BOAT)
    for y in (-3.6, -.4, 2.8, 5.2):
        g.box(0, y, .12, 4.6, .24, .24, coat); g.box(0, y, .76, 3.4, .2, .16, q.tire)
        for s in (-1, 1): g.beam((s*2.1, y, .2), (s*1.7, y, .8), .15, coat); g.beam((s*2.25, y, .2), (s*2.3, y, 1.5), .13, coat); g.box(s*2.27, y, 1.42, .1, .5, .34, q.tire); g.drum(s*1.2, y+.2, .12, .12, .05, .12, q.steel, 8)
    for s in (-1, 1): g.box(s*2.02, .8, .1, .18, 10.4, .2, coat)


def gantry(q, y, coat, load=None):
    """A travelling crane on two rails under the roof."""
    for x in (X0+.62, X1-.62): q.box(x, (Y0+6.)/2, 9.05, .22, 6.-Y0, .34, q.graphite); q.box(x, (Y0+6.)/2, 9.25, .1, 6.-Y0, .08, q.steel)
    for d in (-.3, .3): q.box((X0+X1)/2, y+d, 9.5, X1-X0-1., .16, .42, coat)
    for x in (X0+.62, X1-.62): q.box(x, y, 9.42, .3, 1.3, .24, coat)
    x = BOAT+1.4; q.box(x, y, 9.36, .8, .9, .3, q.graphite); q.drum(x, y, 9.15, .2, .2, .3, q.steel, 12); z = 6.4 if load else 7.2
    for d in (-.09, .09): q.cable([(x+d, y, 9.1), (x+d, y, z+.5)], .022, q.steel, 5)
    q.box(x, y, z+.4, .3, .2, .34, coat, cut=.03); q.cable([(x, y, z+.24), (x+.09, y, z+.12), (x+.03, y, z), (x-.07, y, z+.05)], .045, q.steel, 6)
    if load: load(q.moved(x, y, z-.9)); [q.cable([(x, y, z+.02), (x+.38*s, y+e*.5, z-.62)], .02, q.linen, 4) for s in (-1, 1) for e in (-1, 1)]


def workbench(q, w, seed, coat):
    """A mechanic's bench with its board of tools; its back is at +Y."""
    rng = Random(seed); q.box(0, 0, .88, w, .72, .07, q.timber, cut=.01); q.solid(0, 0, .46, w, .72, .92); q.box(0, .28, .5, w-.1, .05, .7, coat)
    for x in (-w/2+.08, w/2-.08): q.box(x, 0, .43, .08, .66, .85, coat)
    for i in range(3): q.box(-w/2+.5, -.02, .2+.24*i, .72, .62, .21, (coat, q.red, coat)[i], cut=.01); q.box(-w/2+.5, -.345, .23+.24*i, .3, .02, .025, q.steel)
    q.box(0, .34, 1.62, w, .04, 1.15, q.slate)
    for i in range(int(w/.17)):
        x = -w/2+.14+i*.17; h = rng.uniform(.18, .42); c = (q.steel, q.brass, q.red, q.timber)[rng.randrange(4)]; q.box(x, .3, 1.95-h/2, .03, .025, h, c); q.box(x, .3, 1.95-h, .07, .03, .07, q.steel, cut=.015)
    for i in range(int(w*1.5)):
        g = q.moved(rng.uniform(-.44, .44)*w, rng.uniform(-.2, .15), .915, rng.uniform(0, 180)); k = rng.randrange(4)
        if k == 0: g.lathe([(0, .09), (.03, .1), (.09, .06), (.14, .06), (.16, .03)], q.steel, 12)
        elif k == 1: g.box(0, 0, .02, .3, .06, .03, q.steel); g.box(.17, 0, .02, .09, .09, .035, q.steel)
        elif k == 2: g.box(0, 0, .06, .26, .18, .12, q.orange, cut=.02); g.box(0, 0, .14, .14, .03, .05, q.black)
        else: g.drum(0, 0, .1, .08, .08, .2, q.blue, 10); g.beam((0, 0, .2), (.1, 0, .26), .02, q.steel)
    q.beam((w/2-.3, .3, 2.2), (w/2-.6, -.1, 1.75), .02, q.steel, n=5)
    q.box(0, .1, 2.32, w*.6, .16, .07, coat); q.box(0, .1, 2.28, w*.56, .1, .015, q.arc)


def ladder(q, high, w=.42):
    for s in (-1, 1): q.beam((s*w/2, 0, 0), (s*w/2, high*.24, high), .05, q.brass)
    for i in range(int(high/.29)): t = (i+1)*.29/high; q.beam((-w/2, high*.24*t, high*t), (w/2, high*.24*t, high*t), .032, q.steel)


FLOOR = .04


def floor(q, x0, x1, seed, line, coat, kind):
    """Painted ways on the floor, drains, old stains."""
    rng = Random(seed); a, b, z = Y0+.62, Y1-.02, FLOOR
    if kind == "plank":
        k = int((x1-x0)/.24)
        for i in range(k):
            x = x0+(x1-x0)*(i+.5)/k; y = a; first = rng.uniform(1.2, 3.6)
            while y < b-.01: l = min(first if y == a else 3.4, b-y); q.box(x, y+l/2, z/2, (x1-x0)/k-.008, l-.008, z-.002*rng.random(), coat[rng.random() < .12]); y += l
    else:
        nx, ny = (4, 5) if kind == "slab" else (int((x1-x0)/.8), int((b-a)/.8)); dx, dy = (x1-x0)/nx, (b-a)/ny
        for i in range(nx):
            for j in range(ny): q.box(x0+(i+.5)*dx, a+(j+.5)*dy, z/2, dx-.014, dy-.014, z-.002*rng.random(), coat[(i+j) % 2 if kind == "check" else rng.random() < .1])
        q.box((x0+x1)/2, (a+b)/2, .01, x1-x0-.02, b-a-.02, .012, q.graphite)
    if line is not None:
        for x in (x0+1.7, x1-1.9):
            for i in range(9): q.box(x, -5.+1.3*i, z+.002, .1, 1.18, .005, line)
    q.box((x0+x1)/2, Y0+.35, .02, x1-x0-1.2, .42, .02, q.graphite); [q.box(x0+.7+i*.12, Y0+.35, .034, .05, .38, .012, q.steel) for i in range(int((x1-x0-1.4)/.12))]
    if kind == "slab":
        for i in range(12): stock.stain(q.moved(rng.uniform(x0+1, x1-1), rng.uniform(Y0+1, 5.5), z+.0006*i), rng.uniform(.12, .34), q.tire if i % 4 else q.oxide, seed+i, stretch=rng.uniform(1., 2.4))


def yard(q):
    """A boatyard: the skiff with one engine out, its pod in the crane, benches, spares."""
    shell(q, X0, X1, 12.55, q.graphite, q.timber, (q.weathered, q.timber), 3, (q.weathered, q.oxide)); floor(q, X0, X1, 5, q.orange, (51, q.graphite), "slab"); a, b = loft(q, X0, X1, 6.4, -1, q.graphite, q.wood, 1); cradle(q, q.orange); g = skiff(q, q.cobalt, q.graphite, q.enamel, pods=1, upper=q.enamel)
    gantry(q, 3.6, q.orange, lambda p: engine(p, q.cobalt, q.enamel)); f = q.moved(X1-.42, -2.2, 0, -90); workbench(f, 4.2, 11, q.slate); rack(q.moved(X1-.4, 2.6, 0, -90), 3.2, 3.2, .6, 21, q.graphite, q.wood, ("bin", "can", "box", "coil"))
    s = g.moved(3.05, 1.2)                              # staging along the open side
    for y in (-2.2, 0, 2.2):
        for x in (-.35, .35): s.beam((x, y, 0), (x, y, 2.9), .05, q.steel, n=6)
        s.beam((-.35, y, 1.72), (.35, y, 1.72), .045, q.steel)
    for x in (-.2, .05, .3): s.box(x-.05, 0, 1.77, .23, 4.8, .045, q.timber)
    s.beam((.35, -2.2, 2.75), (.35, 2.2, 2.75), .04, q.steel, n=6); s.beam((.35, -2.2, .3), (.35, 2.2, 1.7), .035, q.steel, n=6); s.solid(0, 0, .9, .8, 4.8, 1.8)
    ladder(q.moved(BOAT-2.9, 2.2, 0, -90), 3.1); everyday.BUILDERS["wheels"](q.moved(X0+.35, -2.6, 0, 90)); everyday.BUILDERS["crates"](q.moved(X0+.4, -5.2, 0, 90))
    for i, (x, c) in enumerate(((1.6, q.orange), (3.3, q.linen), (4.8, q.black), (9.6, q.orange))): stock.hank(q.moved(x, Y1-.1, 2.5+.2*(i % 2)).section(), .34, c, q.brass, turns=5, cord=.045, seed=i)
    for i, x in enumerate((3.4, 6.6, 9.8)): rack(q.moved(x, Y1-.5, LOFT), 2.6, 2.1, .7, 31+i, q.graphite, q.wood, ("bin", "roll", "box"), 3)
    rack(q.moved(5., Y1-.45, 0), 3.4, 2.9, .7, 41, q.graphite, q.wood, ("box", "bin", "can")); rack(q.moved(9.4, Y1-.45, 0), 3.4, 2.9, .7, 42, q.graphite, q.wood, ("coil", "roll", "bin"))
    for x, y, r in ((3.3, -.8, True), (10.2, -3., True), (6.7, 7.4, False)): lamp(q, x, y, 7.1 if y < 6 else 7., 12.2, coat=q.sage, real=r)


def nets(q):
    """A fishers' hall: nets drying over the boat under its cover, scales and ice, buoys."""
    shell(q, X0, X1, 12.55, q.brass, q.weathered, (q.enamel, q.slip), 7, (q.linen, q.sand)); floor(q, X0, X1, 9, None, (q.slip, q.enamel), "tile"); loft(q, X0, X1, 6.4, 1, q.sage, q.timber, 2); cradle(q, q.sage); g = skiff(q, q.enamel, q.wine, q.wine, cabin=False)
    rows = []                                           # a cover drawn over hoops, tied down at the strake
    for y, s in ((-5., .3), (-4.2, .62), (-2.8, .98), (-1.2, 1.1), (.6, 1.), (2.4, 1.08), (4.2, 1.), (5.5, .7), (6.1, .3)): rows.append([((2.34 if y > -4. else 1.95 if y > -4.6 else 1.62)*sin(t)*(1. if abs(t) < 1.5 else 1.02), y+.05*sin(5*t), 2.62+1.62*s*cos(t)+.03*cos(9*t)) for t in [-1.62+3.24*i/14 for i in range(15)]])
    stock.cloth(g, [r[::-1] for r in rows], .02, q.sand); [g.cable([p for p in r], .02, q.linen, 4) for r in rows[1::2]]
    for x, y, k in ((3., -3., 1), (10.6, .5, 2), (4.6, 4.4, 3)):   # nets let down from the roof in long bights
        p = q.moved(x, y); w, d, z0 = 2.6, 1.3, 7.2+k*.3; f = lambda u, v, w=w, d=d, z0=z0, k=k: ((u-.5)*w*(1-.25*sin(pi*v)), .35*sin(3*pi*u+k)*(v)+(.0 if v < .5 else .12), z0+3.2-3.4*v-.8*sin(pi*u)*v+.1*sin(7*u+k)); stock.net(p, f, 18, 16, .012, (q.jade, q.oxide, q.linen)[k-1]); p.beam((-w/2, 0, z0+3.2), (w/2, 0, z0+3.2), .06, q.timber, n=6); [p.cable([(e, 0, z0+3.2), (e, 0, 12.2)], .02, q.steel, 4) for e in (-w/2+.1, w/2-.1)]
        for i in range(9): u = i/8; a = f(u, 1.); stock.ball(p.moved(*a), .09, (q.orange, q.red, q.linen)[i % 3])
    c = q.moved(X1-.62, -2.6, 0, -90); c.box(0, 0, .46, 5.2, .95, .84, q.enamel, cut=.03); c.solid(0, 0, .46, 5.2, .95, .92); c.box(0, 0, .91, 5.3, 1.02, .06, q.steel); c.box(0, 0, .945, 5., .8, .02, q.white); rng = Random(4)
    for i in range(70): stock.ball(c.moved(rng.uniform(-2.4, 2.4), rng.uniform(-.36, .36), .955), rng.uniform(.03, .05), q.white, n=5)
    for i in range(24): p = c.moved(-2.2+4.4*(i % 12)/11, -.18+.32*(i//12), .985, 80+rng.uniform(-14, 14)); stock.fish(p, rng.uniform(.34, .5), (q.steel, q.cobalt, q.rose)[i % 3], q.white)
    c.box(0, .42, 1.75, 5.2, .06, .05, q.brass); [c.beam((x, .42, .9), (x, .42, 1.75), .04, q.brass, n=6) for x in (-2.5, 0, 2.5)]; [stock.hank(c.moved(-2+i, .4, 1.55).section(), .14, q.linen, q.brass, seed=i) for i in range(5)]
    for i in range(3): p = q.moved(X1-.7, 1.2+i*.9, 0, 90+5*i); [stock.crate(p.moved(0, 0, .34*k, 3*k), .8, .55, .32, q.blue if (i+k) % 2 else q.weathered, q.graphite, fill=q.graphite) for k in range(3-i % 2)]
    rack(q.moved(X0+.4, 1.6, 0, 90), 3.4, 3., .6, 51, q.brass, q.timber, ("coil", "bin", "roll")); everyday.BUILDERS["sacks"](q.moved(X0+.35, -1.8, 0, 90)); everyday.BUILDERS["cistern"](q.moved(X0+.35, -4.6, 0, 90))
    for i in range(12): p = q.moved(X0+2.2+.8*i, 6.62, LOFT+1.02); stock.ball(p.moved(0, -.12, -.35-.12*(i % 3)), .15, (q.orange, q.enamel, q.red)[i % 3], n=9); p.cable([(0, -.03, 0), (0, -.12, -.2-.12*(i % 3))], .015, q.linen, 4)
    for i, x in enumerate((2.2, 5.6, 8.8)): rack(q.moved(x, Y1-.5, LOFT), 2.6, 2.1, .7, 61+i, q.sage, q.timber, ("roll", "coil", "box"), 3)
    rack(q.moved(3.6, Y1-.45, 0), 3.6, 2.9, .7, 71, q.sage, q.timber, ("box", "can", "roll")); rack(q.moved(7.8, Y1-.45, 0), 3.4, 2.9, .7, 72, q.sage, q.timber, ("coil", "bin", "box"))
    for x, y, r in ((3.3, -4.4, True), (10.4, -3.4, True), (6.7, 7.4, False)): lamp(q, x, y, 6.6, 12.2, r=.4, coat=q.enamel, real=r)


def rescue(q):
    """A lifeboat station: the boat ready to go, suits in their bays, hose and lines in order."""
    shell(q, X0, X1, 12.55, q.steel, q.graphite, (q.slate, q.slip), 13, (q.enamel, q.steel)); floor(q, X0, X1, 15, q.red, (q.deck, q.slate), "slab"); loft(q, X0, X1, 6.4, -1, q.steel, q.deck, 3); cradle(q, q.steel); g = skiff(q, q.orange, q.graphite, q.enamel, upper=q.enamel); gantry(q, 4.4, q.enamel)
    b = q.moved(X1-.05, -1.9, 0, -90)                   # suit bays
    for i in range(8):
        p = b.moved(-3.1+.88*i); p.box(-.44, -.32, 1.25, .05, .62, 2.5, q.steel); p.box(0, -.32, 2.5, .88, .62, .05, q.steel); p.box(0, -.3, .4, .84, .5, .05, q.timber); suit(p.moved(0, -.1, 2.02), q.orange if i % 4 else q.enamel, q.white, i); helmet(p.moved(0, -.32, 2.54, 10*(i % 3)), q.enamel if i % 3 else q.orange, q.pane)
    b.box(-3.1+.88*7+.44, -.32, 1.25, .05, .62, 2.5, q.steel); b.solid(0, -.32, 1.3, 7.1, .64, 2.6)
    h = q.moved(X0+.08, -2.6, 0, 90)                    # hose reels and the call board
    for i in range(3): p = h.moved(-1.6+1.6*i, -.22, 1.35).section(); [p.ring(0, 0, z, .46-.05*k, .46-.05*k, .07, .07, q.red if i != 1 else q.sand, 24) for k in range(5) for z in (0., .09)]; p.drum(0, 0, .05, .16, .16, .24, q.brass, 14); p.ring(0, 0, .16, .54, .54, .03, .03, q.steel, 24)
    p = h.moved(0, -.08, 3.2); p.box(0, 0, 0, 4.6, .08, 1.3, q.graphite); [p.box(-2.+.8*i, -.05, .32-.32*j, .62, .03, .2, (q.jade, q.honey, q.slate, q.slate)[(i*3+j*5) % 4]) for i in range(6) for j in range(3)]; p.box(0, -.06, .78, 4.8, .14, .1, q.steel)
    t = q.moved(X0+.9, 1.2, 0, 90); table(t, 2.4, .8, q.steel, q.graphite, 5, stools=True, laid=False); [helmet(t.moved(-.8+.8*i, 0, .77, 40*i), q.orange, q.pane) for i in range(3)]
    rack(q.moved(X1-.4, 3.9, 0, -90), 3.2, 3., .6, 81, q.steel, q.slate, ("can", "box", "bin")); rack(q.moved(5., Y1-.45, 0), 3.6, 2.9, .7, 82, q.steel, q.slate, ("bin", "coil", "can")); rack(q.moved(9.4, Y1-.45, 0), 3.4, 2.9, .7, 83, q.steel, q.slate, ("coil", "roll", "can"))
    for i in range(4): p = q.moved(4.+1.9*i, 7.6, LOFT, 90); p.box(0, 0, .42, 1.9, .82, .12, q.steel); p.box(0, 0, .55, 1.82, .76, .16, q.linen, cut=.06); p.box(-.68, 0, .68, .34, .5, .1, q.white, cut=.04); p.box(.3, 0, .645, 1.1, .8, .05, q.red if i % 2 else q.indigo, cut=.05); [p.box(x, 0, .2, .05, .74, .4, q.steel) for x in (-.9, .9)]
    for x in (3.4, 10.): p = q.moved(x, -6.6, 6.9); p.lathe([(0, .1), (.05, .16), (.1, .16)], q.steel, 12); p.lathe([(-.18, .05), (-.1, .13), (0, .14)], q.beacon, 12)
    for x, y, r in ((3.3, -1.4, True), (10.2, -3.6, True), (6.7, 7.4, False)): lamp(q, x, y, 7.3, 12.2, coat=q.graphite, real=r, cool=True)


def office(q):
    """The harbour office: counters, the great chart, ship models, people waiting."""
    shell(q, W0, W1, 11.1, q.timber, q.timber, (q.wood, q.timber), 23, (q.linen, q.sand)); floor(q, W0, W1, 25, None, (q.wood, q.timber), "plank"); loft(q, W0, W1, 6.5, 1, q.brass, q.wood, 4); c = (W0+W1)/2; q.box(c-.8, -1.2, .044, 8.6, 6.4, .02, q.carpet); q.box(c-.8, -1.2, .04, 9., 6.8, .02, q.indigo)
    counter(q.moved(c-1., 3.1), 8., 1., q.wood, q.stone, 3, 4); chart(q.moved(c-1.1, Y1-.12, 7.2), 9., 3.6, 5, q.indigo, (q.sand, q.jade, q.sage, q.linen))
    for i in range(4): p = q.moved(c-4.+2.*i, 4.6, 0, 180+7*(i % 3-1)); p.lathe([(0, .26), (.04, .27), (.06, .05), (.44, .045), (.46, .2), (.52, .22), (.54, .2)], q.hide, 14); p.box(0, .2, .86, .4, .05, .5, q.hide, cut=.06)
    for i in range(5): rack(q.moved(W0+1.5+2.02*i, Y1-.35, 0), 1.92, 2.7, .5, 101+i, q.wood, q.wood, ("book", "book", "book", "roll", "box"), 6)
    for i in range(4): rack(q.moved(W0+1.4+2.02*i, Y1-.3, LOFT), 1.9, .95, .4, 111+i, q.wood, q.wood, ("book",), 2)
    for x, y in ((c-3.6, -3.7), (c-3.6, -1.6), (c+1., -3.7)): bench(q.moved(x, y, 0, 180), 2.6, q.brass, q.timber)
    for i, (x, y, s) in enumerate(((c-3.4, -3.2, 3.2), (c+.4, -.6, 4.2), (c+3., -4.4, 2.4))): model(q.moved(x, y, 6.4-.5*i, (20, -12, 38)[i]), s, (q.enamel, q.cobalt, q.wine)[i], (q.brass, q.steel, q.brass)[i], 4.3+.5*i, i)
    chart(q.moved(W0+.1, .6, 2.2, 90), 4.4, 2.2, 9, q.slate, (q.sand, q.linen, q.honey)); everyday.BUILDERS["notices"](q.moved(W0+.4, -4.4, 0, 90))
    for i in range(5): p = q.moved(c-3.6+1.5*i, 1.6); p.lathe([(0, .16), (.03, .16), (.05, .03), (.92, .025), (.96, .05), (1., .03)], q.brass, 10)
    q.cable([(c-3.6+1.5*i*.25, 1.6, .93-.12*sin(pi*(i % 4)/4)) for i in range(17)], .035, q.wine, 6)
    everyday.builder(everyday.name("pots", "reeds"))(q.moved(c+2.3, -6.2, FLOOR, 180)); everyday.BUILDERS["pots"](q.moved(c-4.6, -6.3, FLOOR, 180)); table(q.moved(c+4., -1.2, FLOOR, 90), 2.2, .8, q.wood, q.brass, 12, laid=False)
    for x, y, r in ((c-2.6, 1.8, True), (c+1.8, 1.8, False), (c-.6, -3., True)): lamp(q, x, y, 3.6 if y > 0 else 4.2, 10.9, r=.36, coat=q.brass, real=r)


def mess(q):
    """The hands' mess: two long tables, a galley hatch with its kettles, trophies on the walls."""
    shell(q, W0, W1, 11.1, q.graphite, q.timber, (q.enamel, q.sage), 33, (q.weathered, q.enamel)); floor(q, W0, W1, 35, None, (q.slip, q.enamel), "check"); loft(q, W0, W1, 6.5, -1, q.graphite, q.timber, 5); c = (W0+W1)/2
    for x, k in ((c-2.6, 3), (c+1., 4)): table(q.moved(x, -1.6, 0, 90), 5.6, 1., q.timber, q.graphite, k)
    table(q.moved(c+4.3, -4.4, 0, 90), 2.4, .9, q.timber, q.graphite, 7); counter(q.moved(c+1.2, 3.7), 7.4, .9, q.slip, q.steel, 8, 0); b = q.moved(c+1.2, 6.1)
    b.box(0, 0, .45, 7., .8, .9, q.steel, cut=.02); b.solid(0, 0, .45, 7., .8, .9)
    for i in range(6):
        p = b.moved(-3.+1.15*i, 0, .9); r = .2+.04*(i % 3); h = .34+.1*(i % 2); p.lathe([(0, r), (h, r*1.02), (h+.03, r*.9), (h+.09, .05), (h+.13, .05)], (q.steel, q.brass, q.red)[i % 3], 16); p.cable([(r, 0, h*.8), (r+.08, 0, h*.8), (r+.08, 0, h*.5), (r, 0, h*.5)], .025, q.black, 5)
    b.taper(0, .1, 0, 6.6, 1.3, .1, [(2.3, 0.), (2.45, 0.), (3.1, .4)], q.brass, n=1); b.box(0, .1, 3.5, 1., .5, .9, q.brass); rack(q.moved(c+1.2, Y1-.35, 0), 7., 2.5, .5, 121, q.graphite, q.timber, ("bottle", "can", "bottle", "box"), 5)
    for i in range(4): g = q.moved(W0+.1, -4.6+2.3*i, 2.5, 90); g.box(0, -.03, 0, 1.3, .05, .7, q.timber, cut=.08); stock.fish(g.moved(-.45, -.1, 0).section(), .95, (q.cobalt, q.steel, q.rose, q.sage)[i], q.white, bend=.15)
    for i in range(5): p = q.moved(W1-.1, -5.+1.9*i, 2.7, -90); p.beam((0, -.02, 0), (0, -.5, .1), .03, q.brass, n=6); stock.hank(p.moved(0, -.1, -.3).section(), .2, q.linen, q.brass, seed=i, turns=4)
    everyday.BUILDERS["gameboard"](q.moved(W0+1.2, 1.5, 0, 90)); everyday.BUILDERS["pots"](q.moved(W0+.6, -6.4, 0, 180)); net = q.moved(c-1., 0.); stock.net(net, lambda u, v: ((u-.5)*8., (v-.5)*7., 8.2-1.1*sin(pi*u)*sin(pi*v)-.25*sin(3*pi*u)), 26, 22, .014, q.oxide)
    for i in range(9): stock.ball(net.moved(-3.+.75*i, (-1.8, .4, 1.9)[i % 3], 7.25+.2*(i % 2)), .16, (q.jade, q.honey, q.cobalt)[i % 3], n=9)
    for x, y, r in ((c-2.6, -3.1, True), (c-2.6, -.2, False), (c+1., -3.1, False), (c+1., -.2, True), (c+3.2, 3.6, False)): lamp(q, x, y, 2.75, 8. if y < 3 else 10.9, r=.3, coat=q.enamel, real=r, lm=1500)


def suits(q):
    """The suit loft: oilskins and pressure suits made and mended, cloth by the roll."""
    shell(q, W0, W1, 11.1, q.sage, q.weathered, (q.sand, q.timber), 43, (q.linen, q.weathered)); floor(q, W0, W1, 45, None, (q.timber, q.weathered), "plank"); loft(q, W0, W1, 6.5, 1, q.sage, q.timber, 6); c = (W0+W1)/2
    t = q.moved(c-1.2, -1.2); t.box(0, 0, .84, 6., 1.7, .08, q.timber, cut=.03); t.solid(0, 0, .44, 6., 1.7, .88); [t.box(x, y, .4, .14, .14, .8, q.sage) for x in (-2.8, 2.8, 0) for y in (-.7, .7)]; t.box(0, 0, .25, 5.6, 1.4, .05, q.timber)
    rng = Random(7)
    for i in range(8): p = t.moved(-2.5+.7*i, rng.uniform(-.2, .2), .37, 90); p.elevation().drum(0, 0, 0, .11, .11, 1.2, (q.wine, q.orange, q.indigo, q.linen)[i % 4], 10)
    stock.cloth(t, [[(-2.8+3.6*i/10, -.75+1.5*j/6, .9+.012*sin(i*2.1+j)) for j in range(7)] for i in range(11)], .008, q.orange); t.moved(1.6, .1, .885, 12).box(0, 0, .02, 1.2, .5, .02, q.linen); p = t.moved(2.3, -.3, .885, -20); p.box(0, 0, .09, .5, .22, .16, q.graphite, cut=.03); p.box(.12, 0, .3, .16, .18, .3, q.graphite, cut=.03); p.box(-.1, 0, .4, .5, .16, .1, q.graphite, cut=.03); p.drum(-.3, 0, .26, .02, .02, .24, q.steel, 8)
    for i, y in enumerate((-4.9, 2.6)):                 # two long rails of finished suits
        p = q.moved(c-1., y); p.beam((-3.8, 0, 2.1), (3.8, 0, 2.1), .05, q.brass, n=8); [p.beam((x, 0, 0), (x, 0, 2.1), .05, q.sage) for x in (-3.8, 0, 3.8)]; [p.box(x, 0, .04, .1, .9, .08, q.sage) for x in (-3.8, 3.8)]; p.solid(0, 0, 1.05, 7.6, .5, 2.1)
        for k in range(13): suit(p.moved(-3.45+.57*k+rng.uniform(-.09, .09), 0, 2.02, (0, 180)[(k+i) % 5 == 0]+rng.uniform(-24, 24)), (q.orange, q.honey, q.indigo, q.enamel, q.sage, q.wine)[(k*2+i) % 6], (q.white, q.graphite)[k % 2], k+20*i) if k not in ((4, 9), (2, 6, 7))[i] else None
    for i in range(4): rack(q.moved(W0+1.9+2.5*i, Y1-.4, 0), 2.4, 2.8, .6, 131+i, q.sage, q.timber, ("roll", "roll", "box"), 4)
    for i in range(3): rack(q.moved(W0+1.8+2.6*i, Y1-.4, LOFT), 2.4, 2., .6, 141+i, q.sage, q.timber, ("roll", "bin"), 3)
    for i in range(5): p = q.moved(W0+.35, -5.6+1.5*i, 0, 90); p.lathe([(0, .2), (.04, .2), (.06, .03), (1.1, .03)], q.brass, 12); suit(p.moved(0, .12, 1.95), (q.enamel, q.orange, q.steel, q.cobalt, q.enamel)[i], q.red, 60+i); helmet(p.moved(0, 0, 1.9), (q.enamel, q.orange, q.enamel, q.cobalt, q.steel)[i], q.pane)
    model(q.moved(c-.6, .8, 6.6, 15), 3.4, q.honey, q.brass, 4.2, 1); stock.drape(q.moved(c, 0), (-4., 5.6, 4.), (4.2, 5.6, 4.), 1.1, 22, q.wine, depth=.07)
    for x, y, r in ((c-3.2, -1.2, True), (c+.8, -1.2, True), (c-1., 3.6, False)): lamp(q, x, y, 3.3, 10.9, r=.38, coat=q.graphite, real=r)


ROOMS = dict(yard=yard, nets=nets, rescue=rescue, office=office, mess=mess, suits=suits)


def build(m, key): ROOMS[key](m)
