"""The working street where a main road comes into the city, and the allotments along the rim.
Metres, x along the lane, -y towards it, z = 0 the ground; feet and plinths go below it, because the land is not level."""
from __future__ import annotations

import math
import random

from . import (AERO, AMBER_L, AMBERP, BRONZE, CHALK, CONCRETE, CURTAIN, CYAN_L, GRATE, GREEN, GUNSHIP, IRON, LANTERN, PAINT, RECESS, RIB,
               RUST, SLATE, TEAL, TITAN, WHITE_L, path)
from .courts import bed, lamp

SOIL, CANVAS, WOOD, OLD = 33, 40, 35, 37
FOOT = 1.5                                                  # how far a plinth reaches into the ground


def plinth(m, w, d, y=0., top=.16, mat=CONCRETE):
    m.box(0, y, (top-FOOT)/2, w, d, top+FOOT, mat, solid=True, cut=.05)


def vault(m, x0, x1, y0, y1, z0, rise, mat, k=8, over=.45, t=.12, lean=0., side=.2):
    """A curved sheet roof from eave to eave, with standing seams that carry the pattern."""
    e = side
    def at(u, up): return (x0-e+(x1-x0+2*e)*u, z0+lean*u+rise*math.sin(math.pi*u)**.85+up)
    for i in range(k):                                                                         # strip by strip: a crescent's end cannot be closed as one face
        q = [at(i/k, 0), at((i+1)/k, 0), at((i+1)/k, t), at(i/k, t)]; m.loft([[(p[0], y, p[1]) for p in q[::-1]] for y in (y0-over, y1+over)], mat, solid=True)
    n = max(3, int((y1-y0+2*over)/.62))
    for i in range(n+1): y = y0-over+(y1-y0+2*over)*i/n; path(m, [(p[0], y, p[1]) for p in (at(j/k, t+.02) for j in range(k+1))], .05, SLATE if mat != SLATE else RIB, n=4)


def bench(m, x, y, z, w, r):
    """A work bench with what lies on it; a perforated board of tools behind it."""
    m.box(x, y, z+.88, w, .75, .08, RUST, cut=.02, solid=True)
    for s in (-1, 1): m.box(x+s*(w/2-.2), y, z+.42, .12, .6, .84, SLATE)
    m.box(x, y+.42, z+1.65, w, .05, 1.2, RIB)
    for i in range(int(w/.32)):
        u = x-w/2+.2+i*.32; m.beam((u, y+.37, z+1.3+.3*r.random()), (u+r.uniform(-.06, .06), y+.37, z+1.85+.2*r.random()), r.uniform(.03, .07), r.choice((TITAN, AMBERP, TEAL, IRON)))
    for i in range(int(w/.7)): q = r.uniform(.12, .3); m.box(x-w/2+.45+i*.7, y+r.uniform(-.12, .1), z+.92+q/2, r.uniform(.2, .45), .3, q, r.choice((GUNSHIP, TEAL, RUST, TITAN)), cut=.03)


def door(m, x, y, z, w, h, open_, mat):
    """A tall door that rolls up into a drum over the opening."""
    for s in (-1, 1): m.box(x+s*(w/2+.12), y-.06, z+h/2, .24, .3, h, SLATE, cut=.03)
    m.beam((x-w/2-.2, y-.16, z+h+.2), (x+w/2+.2, y-.16, z+h+.2), .46, RIB, n=12); m.box(x, y-.42, z+h+.02, w*.5, .05, .06, LANTERN)
    k = int(h*(1-open_)/.3)
    for i in range(k): m.box(x, y, z+h-.15-i*.3, w, .07, .27, mat, cut=.02, solid=True)


def pane(m, x, y, z, n, w, h, frame=SLATE, bars=(2, 2), out=.0):
    """A window with frame, sill and bars. n: the way it looks, one of (+-1, 0), (0, +-1)."""
    nx, ny = n; t = (-ny, nx); B = lambda u, up, o, a, b, d, mat: m.box(x+t[0]*u+nx*(o+out), y+t[1]*u+ny*(o+out), z+up, d if nx else a, a if nx else d, b, mat)
    B(0, 0, .03, w-.1, h-.1, .05, CURTAIN)
    for q in (-1, 1): B(q*(w/2-.04), 0, .05, .08, h, .12, frame); B(0, q*(h/2-.04), .05, w, .08, .12, frame)
    for i in range(1, bars[0]): B(-w/2+w*i/bars[0], 0, .07, .04, h-.1, .05, frame)
    for i in range(1, bars[1]): B(0, -h/2+h*i/bars[1], .07, w-.1, .04, .05, frame)
    B(0, -h/2-.05, .1, w+.2, .06, .24, frame)


def flank(m, s, W, D, H, body, trim, seed):
    """The side of a workshop: piers, a corrugated skin, windows; one side has a lean-to with stock under it, the other its pipes, ladder and climber."""
    r = random.Random(seed*7+s); hw = W/2; z = .16; X = lambda o: s*(hw+o); k = max(3, round(D/3.1)); ys = [-D/2+.3+(D-.6)*i/k for i in range(k+1)]
    for y in ys: m.box(X(.07), y, z+H/2, .16, .3, H, trim, cut=.03)
    m.box(X(.06), 0, z+H-.16, .16, D, .26, trim, cut=.03); m.box(X(.05), 0, z+.95, .14, D, .09, trim)
    for i in range(k):
        a, b = ys[i]+.15, ys[i+1]-.15; n = int((b-a)/.2)
        for j in range(n): m.box(X(.025), a+(j+.5)*(b-a)/n, z+.45, .06, .06, .9, SLATE)
        if i % 2 == seed % 2 or k < 4: pane(m, s*hw, (a+b)/2, z+H*.63, (s, 0), min(2.1, b-a-.2), 1.25, trim, (4, 2))
        else:
            m.box(X(.05), (a+b)/2, z+H*.63, .1, b-a-.5, 1.1, RECESS)
            for j in range(7): m.box(X(.1), (a+b)/2, z+H*.63-.48+j*.16, .1, b-a-.5, .05, RIB)
    if (s > 0) == (seed % 2 == 0):                                                                # the lean-to
        y0, y1 = ys[0]+.2, ys[-2]; n = 6
        m.loft([[(X(.05), y, 2.75), (X(1.75), y, 2.3), (X(1.75), y, 2.36), (X(.05), y, 2.82)][::s] for y in (y0-.15, y1+.15)], SLATE, solid=True)
        for i in range(int((y1-y0)/.3)+1): y = y0+i*.3; m.beam((X(.05), y, 2.84), (X(1.75), y, 2.38), .05, RIB)
        for y in (y0, (y0+y1)/2, y1): m.box(X(1.62), y, 1.1, .11, .11, 2.5, trim, solid=True); m.beam((X(1.62), y, 1.75), (X(1.05), y, 2.42), .07, trim)
        m.box(X(.85), (y0+y1)/2, -.35, 1.75, y1-y0+.3, 1., CONCRETE, solid=True, cut=.04); c = y0+.75
        while c < y1-.6:                                                                          # what is kept here
            what = r.randrange(4)
            if what == 0:
                for a in range(3):
                    for b in range(3-a): m.beam((X(.3+.3*b+.15*a), c-.6, .3+.26*a), (X(.3+.3*b+.15*a), c+.6, .3+.26*a), .26, (RUST, TITAN, SLATE)[(a+b) % 3], n=9)
                c += 1.5
            elif what == 1:
                for a in range(2+r.randrange(2)): m.box(X(.65), c+r.uniform(-.06, .06), .43+a*.52, .8, .95, .5, r.choice((WOOD, TEAL, AMBERP, OLD)), cut=.03, solid=a == 0); m.box(X(1.06), c, .43+a*.52, .02, .5, .1, SLATE)
                c += 1.25
            elif what == 2:
                for a in (-.36, .36): m.drum(X(.55), c+a, .6, .3, .3, .85, r.choice((TEAL, RUST, AMBERP)), 12, True); m.drum(X(.55), c+a, 1.04, .31, .31, .03, SLATE, 12); m.drum(X(.55), c+a, .62, .315, .315, .04, SLATE, 12)
                c += 1.45
            else:
                m.box(X(.6), c, .62, .55, 1.3, .07, WOOD, cut=.01, solid=True); m.box(X(.3), c, 1.02, .06, 1.3, .34, WOOD)
                for a in (-.5, .5): m.box(X(.6), c+a, .38, .5, .08, .46, SLATE)
                m.drum(X(.62), c+.3, .71, .05, .05, .1, TEAL, 8); c += 1.7
        m.box(X(.9), (y0+y1)/2, 2.44, .07, 1.1, .05, LANTERN)
    else:                                                                                         # pipes, a ladder, a climber on wires
        y = ys[1]+.4
        for i, w in enumerate((.16, .11, .2)): path(m, [(X(.24), y+i*.32, .1), (X(.24), y+i*.32, z+H-.5-.25*i), (X(-.1), y+i*.32, z+H-.3-.25*i)], w, (RIB, BRONZE, SLATE)[i], n=8)
        m.box(X(.3), y+.32, 1.15, .4, 1.1, .75, RIB, cut=.05, solid=True); m.box(X(.52), y+.32, 1.25, .04, .7, .35, SLATE)
        y = ys[-1]-.75
        for a in (-.22, .22): m.beam((X(.3), y+a, .2), (X(.3), y+a, z+H+.6), .05, AMBERP)
        for i in range(int((H+.2)/.32)): m.beam((X(.3), y-.22, .45+i*.32), (X(.3), y+.22, .45+i*.32), .035, AMBERP)
        y0 = ys[-2]-1.1
        for a in range(4): m.beam((X(.16), y0+a*.45, .5), (X(.16), y0+a*.45, z+H-.4), .015, TITAN)
        m.box(X(.45), y0+.68, .22, .6, 1.8, .5, RUST, cut=.04, solid=True); m.box(X(.45), y0+.68, .46, .5, 1.7, .04, SOIL)
        for i in range(150):
            h = .45+(H-.5)*r.random()**1.35; q = y0+.68+r.uniform(-.85, .85)*(1-.45*h/H); a = r.uniform(.07, .15); o = X(.18+r.random()*.16); t = r.uniform(-.7, .7)
            m.face([(o, q-a*math.cos(t), h-a*math.sin(t)), (o+s*.05, q+a*.3*math.sin(t), h-a*.8*math.cos(t)), (o, q+a*math.cos(t), h+a*math.sin(t)), (o+s*.05, q-a*.3*math.sin(t), h+a*.8*math.cos(t))][::s], GREEN)
    m.box(X(.2), -D/2+.9, 2.55, .3, .16, .2, LANTERN); m.box(X(.17), -D/2+.9, 2.68, .4, .24, .05, SLATE)


def workshop(m, W, D, H, bays, roof, body, trim, seed):
    """Bays under curved roofs side by side. One or two doors stand open and one sees the work inside."""
    r = random.Random(seed); plinth(m, W+.5, D+.5); z = .16; b = W/bays; hw, hd = W/2, D/2; m.box(0, 0, z+.01, W-.5, D-.5, .05, CONCRETE)
    m.box(0, hd-.14, z+H/2, W, .28, H, body, solid=True)
    for s in (-1, 1):
        m.box(s*(hw-.14), 0, z+H/2, .28, D, H, body, solid=True); m.box(s*(hw+.02), 0, z+.55, .1, D-.4, 1.1, SLATE, cut=.03)
        flank(m, s, W, D, H, body, trim, seed)
    for i in range(bays):
        x = -hw+(i+.5)*b; rise = 1.5 if i % 2 == 0 else 1.2; vault(m, x-b/2, x+b/2, -hd, hd, z+H, rise, roof, over=.5, side=-.04)
        for s in (-1, 1): m.box(x+s*(b/2-.16), -hd+.16, z+H/2, .34, .34, H, trim, cut=.05, solid=True)
        m.box(x, -hd+.1, z+H-.25, b-.3, .22, .5, trim, cut=.03, solid=True)
        for y, s in ((-hd+.02, -1), (hd-.02, 1)):                                              # the round gable: glass behind a sun-ray of bars
            q = [(x+(b/2-.06)*math.cos(math.pi*j/12), y, z+H+rise*math.sin(math.pi*j/12)**.85) for j in range(13)]; m.face(q if s > 0 else q[::-1], CURTAIN)
            path(m, q, .12, trim, n=4)
            for j in (3, 6, 9): m.beam((x, y+s*.03, z+H), q[j], .06, trim)
        open_ = (.86, 0., .55, .9)[(i+seed) % 4]; dw = min(4.2, b-1.2); door(m, x, -hd+.16, z, dw, H-1.05, open_, trim if (i+seed) % 2 else PAINT)
        if b-dw > 1.3: m.box(x+dw/2+.36, -hd+.02, z+1.5, .22, .1, .5, GUNSHIP, cut=.02); m.box(x+dw/2+.36, -hd-.04, z+1.62, .12, .03, .06, AMBER_L)
        if open_ > .3:
            bench(m, x, hd-.85, z, b-1.6, r); m.box(x, 0, z+H-.35, b-.6, .3, .1, WHITE_L); m.beam((x, -hd+.6, z+H-.55), (x, hd-.6, z+H-.55), .16, AMBERP); m.box(x, -.6, z+H-.85, .35, .5, .42, GUNSHIP, cut=.04)
            m.cable([(x, -.6, z+H-1.), (x+.05, -.6, z+H-1.7), (x, -.6, z+2.35)], .035, IRON, n=5)
            k = (i+seed) % 3                                                                    # what is being mended: a rotor, a hull shell, a pump
            if k == 0:
                m.drum(x, -.6, z+.35, .5, .5, .7, SLATE, 12, True); m.ring(x, -.6, z+.95, 1.05, 1.05, .12, .3, TITAN, segments=24)
                for j in range(6): t = j*math.tau/6; m.beam((x, -.6, z+.95), (x+1.*math.cos(t), -.6+1.*math.sin(t), z+1.02), .14, BRONZE)
            elif k == 1:
                m.loft([[(x+u, -.6+w_*math.cos(t), z+.75+h_*math.sin(t)) for t in (j*math.tau/12 for j in range(12))] for u, w_, h_ in ((-1.6, .15, .1), (-1.1, .6, .38), (.3, .8, .5), (1.5, .5, .4))], CHALK, solid=True)
                for s in (-1, 1): m.beam((x+s*.8, -1.1, z), (x+s*.8, -.1, z+.5), .1, AMBERP); m.beam((x+s*.8, -.1, z), (x+s*.8, -1.1, z+.5), .1, AMBERP)
            else:
                m.box(x, -.6, z+.2, 2., 1.1, .4, SLATE, cut=.05, solid=True); m.beam((x-.9, -.6, z+.85), (x+.5, -.6, z+.85), .75, TEAL, n=14); m.beam((x+.5, -.6, z+.85), (x+1., -.6, z+.85), .45, TITAN, n=12); m.beam((x-.3, -.6, z+1.2), (x-.3, -.6, z+1.6), .22, RIB, n=8)
    x = hw-.7; path(m, [(x, hd+.25, .3), (x, hd+.25, z+H+1.2), (x-.35, hd-.2, z+H+2.)], .34, RIB, n=10); m.drum(x-.35, hd-.25, z+H+2.2, .32, .32, .5, SLATE, 12)     # the flue
    x = -hw-.5; m.drum(x-.35, hd-1.3, .95, .62, .62, 2.1, trim, 16, True); m.drum(x-.35, hd-1.3, 2.05, .66, .66, .1, SLATE, 16); m.beam((x-.35, hd-1.3, 2.1), (x+.5, hd-1.3, 2.5), .1, RIB, n=8)


def charge_stop(m):
    """Where haulers fill up: a wing on two blades, four posts with hanging leads, a battery house and a counter."""
    plinth(m, 19, 8.5); z = .16
    for x in (-5.4, 5.4):
        m.loft([[(x+a*w/2, 2.4+q+b*d/2, h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, d, q, h in ((1.5, .7, 0, z), (1., .5, -.5, 2.6), (1.6, .45, -1.5, 4.55))], CHALK, solid=True)
    n = 14; sec = []
    for i in range(n+1):
        u = -1+2*i/n; x = 9.6*u; d = 4.*(1-.35*abs(u)**2.4); h = 4.7+.55*abs(u)**2; sec.append([(x, .5+d*math.cos(t), h+(.30 if math.sin(t) > 0 else .14)*math.sin(t)) for t in (j*math.tau/16 for j in range(16))])
    m.loft(sec, CHALK, solid=True)
    path(m, [(9.45*(-1+2*i/n), .5-4.*(1-.35*abs(-1+2*i/n)**2.4)-.01, 4.7+.55*abs(-1+2*i/n)**2) for i in range(n+1)], .1, TEAL, n=6)
    for x in (-6., -2., 2., 6.): m.box(x, .4, 4.62+.55*(x/9.6)**2-.06, 2.4, .22, .05, WHITE_L)
    for x in (-6.6, -2.2, 2.2, 6.6):
        m.box(x, -.9, z+.12, 1., .9, .24, SLATE, cut=.05, solid=True); m.loft([[(x+a*w/2, -.9+b*d/2, h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, d, h in ((.62, .5, z+.2), (.5, .42, 1.7), (.34, .3, 2.25))], TEAL if abs(x) < 3 else AMBERP, solid=True)
        m.box(x, -1.12, 1.45, .3, .05, .36, CURTAIN); m.box(x, -1.15, 1.7, .28, .03, .04, CYAN_L); m.cable([(x+.24, -.95, 2.), (x+.62, -1.15, 1.45), (x+.5, -1.25, .8), (x+.27, -1.13, 1.05)], .07, IRON, n=7); m.box(x+.27, -1.17, 1.12, .12, .14, .3, GUNSHIP, cut=.02)
    m.box(-7., 3., z+1.1, 3.4, 1.7, 2.2, RIB, cut=.08, solid=True)
    for i in range(7): m.box(-8.3+i*.43, 2.13, z+1.15, .26, .05, 1.6, SLATE)
    m.box(-7., 3., z+2.26, 3.6, 1.9, .12, SLATE, cut=.04)
    m.box(6.4, 3., z+1.25, 4.6, 1.9, 2.5, AERO, cut=.08, solid=True); m.box(6.4, 2.03, z+1.6, 3.4, .06, 1.1, CURTAIN); m.box(6.4, 1.8, z+1.02, 3.6, .55, .07, RUST, cut=.02, solid=True); m.box(6.4, 1.5, z+2.35, 3.9, 1.2, .08, TEAL, cut=.02)
    for x in (4.9, 6.4, 7.9): m.drum(x, 1.05, z+.38, .19, .19, .76, SLATE, 10); m.drum(x, 1.05, z+.78, .23, .23, .07, RUST, 12)
    m.box(6.4, 2.06, z+2.2, 3.2, .04, .07, LANTERN)
    for x in (-1.2, 1.2): m.box(x, 3.2, z+.46, 1.9, .5, .08, RUST, cut=.02, solid=True); m.box(x, 3.2, z+.21, 1.2, .3, .42, CONCRETE, solid=True)


def growers_hall(m):
    """An open hall for what the fields bring in: ribs like a boat, cloth between them, tables with the day's crop."""
    r = random.Random(7); W, D = 27., 11.; plinth(m, W+1, D+1); z = .16; n = 6
    P = lambda t, s=1.: (-(D/2-.1)*math.cos(t)*s, z+5.6*math.sin(t)**.8*s)
    for i in range(n+1):
        x = -W/2+W*i/n; path(m, [(x, *P(math.pi*k/14)) for k in range(15)], .26, BRONZE if i not in (0, n) else CHALK, n=6)
        for s in (-1, 1): m.box(x, s*(D/2-.1), z+.3, .7, .6, .6, CONCRETE, cut=.06, solid=True)
    for k in (3, 7, 11): m.beam((-W/2, *P(math.pi*k/14)), (W/2, *P(math.pi*k/14)), .1, BRONZE, n=6)
    for i in range(n):
        a, b = -W/2+W*i/n, -W/2+W*(i+1)/n; mat = (CHALK, CHALK, AMBERP, CHALK, TEAL, CHALK)[i]; k0, k1 = (3, 11) if i % 2 else (4, 12); rows = []
        for k in range(k0, k1+1):
            y, h = P(math.pi*k/14, 1.015); rows.append([(a+(b-a)*u, y, h-.32*math.sin(math.pi*u)) for u in (0, .2, .4, .6, .8, 1.)])
        for p, q in zip(rows, rows[1:]):
            for j in range(5): f = [p[j], p[j+1], q[j+1], q[j]]; m.face(f, mat); m.face(f[::-1], mat)
    for i in range(n):
        x = -W/2+W*(i+.5)/n
        for y in (-2.9, 2.9):
            if i == 2 and y < 0: continue                                                       # the way through
            s = 1 if y > 0 else -1; m.box(x, y, z+.72, 3.3, 1.35, .07, WOOD, cut=.02, solid=True)
            for q in (-1.3, 1.3): m.box(x+q, y, z+.35, .1, 1.1, .7, SLATE)
            for j in range(4):                                                                  # crates that lean towards the buyer, heaped with fruit and leaves
                u = x-1.2+j*.8; c = r.choice((GREEN, 39, 41, AMBERP, GREEN)); m.box(u, y, z+.86, .7, 1.05, .2, TITAN if j % 2 else RIB, cut=.01)
                for v in range(5): q = r.uniform(.1, .17); m.drum(u+r.uniform(-.2, .2), y-.4+v*.2, z+.98+q*.3, q, q, q*1.5, c, 6)
            m.box(x, y+s*1.5, z+.25, 1.6, .6, .5, r.choice((RIB, TEAL, RUST)), cut=.03, solid=True); m.box(x-.3, y+s*1.5, z+.68, .7, .5, .36, r.choice((AMBERP, TITAN)), cut=.03)
        m.cable([(x, 0, z+5.5), (x, 0, z+4.1)], .03, IRON, n=4); m.drum(x, 0, z+3.95, .34, .34, .12, SLATE, 14); m.drum(x, 0, z+3.86, .26, .26, .06, LANTERN, 14)
    m.box(W/2-2.2, 0, z+.5, 1.3, 1.1, 1., GUNSHIP, cut=.06, solid=True); m.box(W/2-2.2, 0, z+1.06, 1., .8, .06, TITAN, cut=.02); m.beam((W/2-2.2, .45, z+1.), (W/2-2.2, .45, z+1.65), .05, TITAN); m.box(W/2-2.2, .42, z+1.7, .36, .06, .2, CYAN_L)     # the scales


def hauler(m, load, paint):
    """A field hauler at rest: a flat hull on four folding feet, lift rings under it, a round cabin in front."""
    z = .62; L = 9.6; prof = ((-L/2, .75, .28), (-L/2+.5, 1.2, .42), (-2., 1.38, .5), (2.6, 1.38, .5), (4.2, 1.1, .42), (L/2, .6, .25))
    m.loft([[(x, w*c, z+h*s) for c, s in ((-1, -.35), (-.72, -1), (.72, -1), (1, -.35), (1, .5), (.86, 1), (-.86, 1), (-1, .5))] for x, w, h in prof], paint, solid=True)
    m.box(-1.2, 0, z+.53, 6.2, 2.55, .1, GRATE, solid=True); m.beam((-L/2+.6, 1.32, z+.12), (3.4, 1.38, z+.12), .1, SLATE); m.beam((-L/2+.6, -1.32, z+.12), (3.4, -1.38, z+.12), .1, SLATE)
    for x in (-3.2, 0., 2.9): m.ring(x, 0, z-.52, .85, .85, .14, .16, RIB, segments=20); m.drum(x, 0, z-.48, .62, .62, .08, RECESS, 16)
    for x in (-3.9, 3.4):
        for s in (-1, 1): m.beam((x, s*.95, z-.3), (x-.12, s*1.42, .1), .16, TITAN); m.box(x-.12, s*1.5, -.12, .55, .42, .36, SLATE, cut=.05, solid=True)
    cab = [(1.75, .95, .55), (2.3, 1.16, 1.25), (3.2, 1.14, 1.42), (4., .9, .95), (4.45, .5, .3)]
    m.loft([[(x, w*math.cos(t), z+.42+h*max(0., math.sin(t))**.75) for t in (math.pi*j/12 for j in range(13))] for x, w, h in cab], paint, solid=True)
    m.loft([[(x, w*math.cos(t), z+.44+h*max(0., math.sin(t))**.75) for t in (math.pi*(.12+.76*j/10) for j in range(11))] for x, w, h in ((2.75, 1.19, 1.43), (3.25, 1.165, 1.45), (4.02, .915, .97), (4.3, .68, .56))], CURTAIN, caps=False)
    for s in (-1, 1): m.box(4.35, s*.62, z+.22, .2, .34, .09, WHITE_L); m.box(-L/2+.1, s*.55, z+.12, .1, .3, .08, AMBER_L)
    if load == 'tank':
        for x in (-3., -.5): m.beam((x-1.05, 0, z+1.5), (x+1.05, 0, z+1.5), 1.9, CHALK, n=20, solid=True); m.beam((x-.6, 0, z+1.5), (x-.5, 0, z+1.5), 1.96, TEAL, n=20); m.beam((x+.5, 0, z+1.5), (x+.6, 0, z+1.5), 1.96, TEAL, n=20)
    else:
        r = random.Random(3)
        for i, x in enumerate((-3.5, -2.1, -.7, .7)):
            for y in (-.62, .62):
                h = r.choice((.6, .95, .95, 1.4))
                if (i, y) == (3, .62): continue
                m.box(x, y, z+.6+h/2, 1.28, 1.12, h, r.choice((RIB, TEAL, AMBERP, RUST, TITAN)), cut=.05, solid=True); m.box(x, y, z+.6+h*.5, 1.32, 1.16, .08, SLATE)
        for x in (-2.8, .1): path(m, [(x, -1.24, z+.6), (x, -1.2, z+2.02), (x, 1.2, z+2.02), (x, 1.24, z+.6)], .05, CANVAS, n=4)


def wall(m, L=6.):
    """A yard wall in one length: stone foot, posts, and a mesh of slats one sees through."""
    m.box(0, 0, -.3, L, .3, 1.6, CONCRETE, solid=True, cut=.03); m.box(0, 0, .53, L, .4, .07, SLATE, cut=.02); k = max(1, round(L/3)); n = int((L-.3)/.267)
    for i in range(k+1): m.box(-L/2+.06+i*(L-.12)/k, 0, 1.3, .12, .16, 1.55, SLATE, solid=True)
    for i in range(n): x = -L/2+.15+i*(L-.42)/max(1, n-1); m.beam((x, 0, .6), (x+.12, 0, 1.98), .045, RIB if i % 7 else TEAL)
    m.box(0, 0, 2.02, L, .14, .08, SLATE); m.solid(0, 0, 1.3, L, .1, 1.5)


def shed(m, seed):
    """An allotment hut that somebody built from what was there."""
    r = random.Random(seed); w, d = ((3.2, 2.3), (2.6, 2.6), (3.8, 2.4))[seed % 3]; body = (TEAL, RUST, CHALK)[seed % 3]; m.box(0, 0, -.5, w+.2, d+.2, 1.3, CONCRETE, solid=True, cut=.04); z = .15
    m.box(0, 0, z+1.02, w, d, 2.05, body, solid=True, cut=.03)
    for i in range(int(w/.24)): m.box(-w/2+.12+i*.24, -d/2-.02, z+1.02, .03, .05, 2., SLATE)
    if seed % 3 != 1:                                                                          # the door stands open: shelves, a coat, tools and a lamp inside
        q = -w*.18; m.box(q, -d/2-.035, z+.95, .86, .05, 1.86, RECESS)
        for h, n in ((.55, 3), (1.0, 4), (1.42, 3)):
            m.box(q, -d/2-.07, z+h, .78, .05, .03, WOOD)
            for j in range(n): t = r.uniform(.09, .2); m.box(q-.3+.6*j/max(1, n-1), -d/2-.075, z+h+.015+t/2, r.uniform(.09, .16), .05, t, r.choice((AMBERP, TEAL, CHALK, RUST, TITAN)))
        for x in (-.2, .05): m.beam((q+x, -d/2-.09, z+.05), (q+x+.08, -d/2-.07, z+1.75), .03, BRONZE)
        m.box(q, -d/2-.08, z+1.78, .5, .04, .05, LANTERN); a_ = math.radians(112); c_, s_ = math.cos(a_), math.sin(a_); hx = q-.43
        m.loft([[(hx, -d/2-.06, z+h), (hx+.85*c_, -d/2-.06-.85*s_, z+h), (hx+.85*c_-.05*s_, -d/2-.06-.85*s_-.05*c_, z+h), (hx-.05*s_, -d/2-.06-.05*c_, z+h)] for h in (.03, 1.87)], SLATE, solid=True)
    else: m.box(-w*.18, -d/2-.05, z+.95, .85, .07, 1.85, SLATE, cut=.03); pane(m, -w*.18, -d/2-.08, z+1.35, (0, -1), .54, .64, RIB, (2, 2))
    pane(m, w*.28, -d/2-.02, z+1.3, (0, -1), .86, .74, CHALK if body != CHALK else SLATE, (2, 2))
    m.box(w*.28, -d/2-.17, z+.86, .8, .2, .16, WOOD, cut=.01)
    for i in range(9): a = w*.28-.33+i*.083; t = r.uniform(.1, .2); m.face([(a-.05, -d/2-.17, z+.94), (a, -d/2-.2, z+.94), (a+.02, -d/2-.24, z+.94+t), (a-.05, -d/2-.21, z+.94+t*.8)], GREEN)
    rise = .7 if seed % 2 else .42; vault(m, -w/2, w/2, -d/2, d/2, z+2.03, rise, (RIB, TITAN, SLATE)[seed % 3], k=8, over=.35, t=.06, lean=.22, side=.25)
    top = lambda u: z+2.+.22*u+rise*math.sin(math.pi*(.06+.88*u))**.85
    for y in (-d/2+.03, d/2-.03):
        for j in range(8): u, v = j/8, (j+1)/8; q = [(-w/2+w*u, z+1.98), (-w/2+w*v, z+1.98), (-w/2+w*v, top(v)), (-w/2+w*u, top(u))]; m.loft([[(a, yy, h) for a, h in q[::-1]] for yy in (y-.03, y+.03)], body)
    x = w/2+.45; m.drum(x, .3, .5, .36, .36, 1.15, TEAL if body != TEAL else RUST, 20, True); [m.drum(x, .3, h, .372, .372, .035, SLATE, 20) for h in (.15, .52, .9)]; m.drum(x, .3, 1.09, .38, .38, .04, WOOD, 20); path(m, [(w/2-.1, d/2, z+2.2), (x, .5, 1.6), (x, .3, 1.1)], .07, RIB, n=6)
    m.box(-w/2-.7, -d/2+.3, .42, 1., .4, .07, RUST, cut=.02, solid=True)
    for s in (-1, 1): m.box(-w/2-.7+s*.38, -d/2+.3, .1, .08, .32, .6, SLATE)
    m.box(-w*.18, -d/2-.22, z+2.02, .16, .16, .2, LANTERN)


def blade(m, p, turn, reach, rise, w, mat, droop=.35):
    """One leaf: folded along its middle, bent over at the tip; seen from both sides."""
    c, s = math.cos(turn), math.sin(turn); at = lambda a, b, h: (p[0]+a*c-b*s, p[1]+a*s+b*c, p[2]+h)
    a0, l, r_, t0 = at(0, 0, 0), at(reach*.6, w/2, rise*.9), at(reach*.6, -w/2, rise*.9), at(reach, 0, rise*(1-droop)); mid = at(reach*.55, 0, rise*.78)
    for f in ((a0, r_, mid), (a0, mid, l), (mid, r_, t0), (mid, t0, l)): m.face(list(f), mat); m.face(list(f[::-1]), mat)


def head(m, x, y, z, q, r, mat=GREEN):
    """a rosette: outer leaves lying, inner ones upright"""
    o = r.uniform(0, 6)
    for n, reach, rise in ((7, q, q*.45), (5, q*.6, q*.85)):
        for j in range(n): blade(m, (x, y, z), o+j*math.tau/n+r.uniform(-.2, .2), reach*r.uniform(.85, 1.15), rise*r.uniform(.8, 1.2), q*.62, mat); 
        o += .4


def stalk(m, x, y, z, h, r, bloom=None):
    """a tall plant with leaves up the stem"""
    n = int(h/.17); m.beam((x, y, z), (x+r.uniform(-.06, .06), y, z+h), .025, GREEN, n=3)
    for j in range(n): blade(m, (x, y, z+.1+j*.17), j*2.4+r.uniform(-.3, .3), r.uniform(.22, .34)*(1.15-.6*j/n), .12, .13, GREEN, .8)
    if bloom is not None: m.drum(x, y, z+h+.03, .08, .08, .09, bloom, 6)


def plot(m, seed):
    """9 x 7 m of vegetables: beds of earth with a trodden path between them, bean frames, a little cloche."""
    r = random.Random(40+seed)
    for i, x in enumerate((-3.3, -1.1, 1.1, 3.3)):
        m.loft([[(x+w, y, h) for w, h in ((-.85, -.4), (-.8, .10), (-.5, .22+.03*math.sin(y*3+i)), (.5, .24+.03*math.sin(y*2.3)), (.8, .10), (.85, -.4))] for y in [-3.2+.8*k for k in range(9)]], SOIL)
        kind = (i+seed) % 4
        if kind == 0:                                                                           # beans on canes
            for k in range(6):
                y = -2.8+k*1.1
                for s in (-1, 1): m.beam((x+s*.55, y, .1), (x-s*.05, y, 2.05), .035, BRONZE)
                for j in range(26): h = .15+1.8*j/26; t = j*2.4; q = .16+.12*math.sin(j*1.7); blade(m, (x+q*.6*math.cos(t), y+q*.6*math.sin(t), h), t+r.uniform(-.4, .4), .22, .1, .19, GREEN, .9)
            m.beam((x, -3., 2.03), (x, 2.9, 2.03), .035, BRONZE)
        elif kind == 1:                                                                         # heads of leaves in two rows
            for k in range(9):
                for s in (-.38, .38): head(m, x+s+r.uniform(-.05, .05), -3.+k*.75+r.uniform(-.06, .06), .2, r.uniform(.24, .34), r)
        elif kind == 2:                                                                         # a low tunnel of glass
            for k in range(7): path(m, [(x-.62*math.cos(math.pi*j/6), -3.+k, .18+.6*math.sin(math.pi*j/6)) for j in range(7)], .04, TITAN, n=4)
            for k in range(8): head(m, x+r.uniform(-.25, .25), -2.7+k*.75, .2, .25, r)
        else:                                                                                   # tall uneven growth, some of it turned
            for k in range(24): stalk(m, x+(-.42, 0, .42)[k % 3]+r.uniform(-.08, .08), -3.1+k*.265, .2, r.uniform(.7, 1.35), r, (AMBERP, 39, None)[k % 3])


def pitch(m, W=30., T=17.):
    """A ball court with a net on curved posts and room to sit along one side."""
    m.box(0, 0, -.66, W, T, 1.7, CONCRETE, solid=True, cut=.05); m.box(0, 0, .195, W-1.4, T-2.6, .03, TEAL); m.box(0, 0, .215, W-5, T-5.6, .02, RUST)
    for s in (-1, 1):
        m.box(0, s*(T/2-2.9), .235, W-5, .09, .02, CHALK); m.box(s*(W/2-2.55), 0, .235, .09, T-5.7, .02, CHALK)
        m.ring(s*(W/2-6.), 0, .235, 1.8, 1.8, .09, .02, CHALK, segments=28)
        for y in (-1.25, 1.25): path(m, [(s*(W/2-2.2), y, .2), (s*(W/2-2.2), y, 1.7), (s*(W/2-2.7), y*.8, 2.4)], .1, AMBERP, n=6)
        m.ring(s*(W/2-3.), 0, 2.55, .62, .62, .07, .1, AMBERP, segments=20); m.beam((s*(W/2-2.7), -1., 2.4), (s*(W/2-2.7), 1., 2.4), .09, AMBERP, n=6)
        for i in range(7):                                                                      # the net at the ends
            y = -T/2+.8+i*(T-1.6)/6; path(m, [(s*(W/2-.3), y, .1), (s*(W/2-.2), y, 3.), (s*(W/2-.9), y, 4.3)], .09, SLATE, n=6)
        for h in (.9, 1.7, 2.5, 3.3): m.beam((s*(W/2-.25), -T/2+.8, h), (s*(W/2-.25), T/2-.8, h), .02, TITAN)
        for i in range(24): y = -T/2+.8+i*(T-1.6)/23; m.beam((s*(W/2-.25), y, .3), (s*(W/2-.25), y, 3.4), .02, TITAN)
    m.box(0, 0, .235, .09, T-5.7, .02, CHALK); m.ring(0, 0, .235, 2.2, 2.2, .09, .02, CHALK, segments=32)
    for k in (0, 1): m.box(0, T/2-.45-.0*k-.5*(1-k), .38+.36*k, W-6, .5, .36+.0*k, CONCRETE, solid=True, cut=.03); m.box(0, T/2-.45-.5*(1-k), .59+.36*k, W-6.2, .46, .05, RUST, cut=.01)
    for x in (-W/2+1.2, W/2-1.2): m.beam((x, T/2-.4, .2), (x, T/2-.4, 6.2), .14, SLATE, n=8, solid=True); m.box(x, T/2-.9, 6.2, .5, 1.1, .12, RIB, cut=.03); m.box(x, T/2-1., 6.12, .36, .8, .04, WHITE_L)


WALLS = (4.2, 11.2, 11.6, 12., 13., 15., 16., 22.8, 26.8, 27., 29.2)   # what the yards of the plan need
PARTS = {
    'workshop_18': lambda m: workshop(m, 18., 12., 4.6, 3, RIB, AERO, TEAL, 0), 'workshop_12': lambda m: workshop(m, 12., 11., 4.3, 2, SLATE, RUST, AMBERP, 1), 'workshop_07': lambda m: workshop(m, 7.2, 10., 5., 1, TITAN, CHALK, SLATE, 3),
    'charge_stop': charge_stop, 'growers_hall': growers_hall, 'hauler_crates': lambda m: hauler(m, 'crates', AERO), 'hauler_tank': lambda m: hauler(m, 'tank', AMBERP), **{f'wall_{round(L*10):03d}': (lambda m, L=L: wall(m, L)) for L in WALLS},
    'shed_a': lambda m: shed(m, 0), 'shed_b': lambda m: shed(m, 1), 'shed_c': lambda m: shed(m, 2), 'plot_a': lambda m: plot(m, 0), 'plot_b': lambda m: plot(m, 1), 'plot_c': lambda m: plot(m, 2), 'pitch': pitch}
