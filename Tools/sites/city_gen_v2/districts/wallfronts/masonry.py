"""Glazed inlay for wealthy streets and structural piers that articulate long slabs."""
from __future__ import annotations

from math import hypot, sin, tau
from random import Random

from . import forge as f


def _clip(ring, box):
    x0, y0, x1, y1 = box
    for axis, level, sign in ((0, x0, 1.), (0, x1, -1.), (1, y0, 1.), (1, y1, -1.)):
        out = []
        for a, b in zip(ring, (*ring[1:], ring[0])):
            u, v = sign*(a[axis]-level), sign*(b[axis]-level)
            if u >= 0.:
                out.append(a)
            if (u > 0. > v) or (u < 0. < v):
                t = u/(u-v)
                out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
        ring = out
        if len(ring) < 3:
            return ()
    clean = []
    for q in ring:
        if not clean or hypot(q[0]-clean[-1][0], q[1]-clean[-1][1]) > .004:
            clean.append(q)
    if len(clean) > 2 and hypot(clean[0][0]-clean[-1][0], clean[0][1]-clean[-1][1]) <= .004:
        clean.pop()
    if len(clean) < 3 or abs(f._signed(clean)) < .0006:
        return ()
    return clean


def inlay(p, w, h, finish):
    """Glazed panel in a drawn metal frame, over a stone dado."""
    # Glazes run from the head of the panel down to its foot.
    stone, metal, tones, lamp = {
        "pearl": (f.STONE, f.BRONZE, (f.GLAZE, f.TEAL, f.SLIP), f.HONEY),
        "night": (f.SLIP, f.COPPER, (f.NAVY, f.BLUE, f.GLAZE), f.HONEY),
    }[finish]
    f.plinth(p, w, f.SLIP, metal)
    y0, y1 = 1.04, f.STRING-.05
    n = 3 if w > 3. else 2 if w > 2.4 else 1
    # Dado of cut stone. Open joints line up with the pilasters over them.
    u = (w-.04)/n
    f.back(p, 0., .5*(f.FOOT+y0), w-.05, y0-f.FOOT+.02, .012, tones[0] if finish == "night" else f.SLIP, 0.)
    for i in range(n):
        x = (i+.5-n*.5)*u
        f.block(p, x, .5*(f.FOOT+y0)+.008, u-.016, y0-f.FOOT-.024, .0, .070, stone, edge=.016)
        f.frame(p, x, .5*(f.FOOT+y0)+.008, u-.22, y0-f.FOOT-.22, .014, .064, .080, metal, cut=.01, edge=.003, splay=.0)
    f.course(p, ((y0-.012, 0.), (y0-.012, .105), (y0+.004, .124), (y0+.04, .124), (y0+.062, .09), (y0+.062, 0.)), -.5*w, .5*w, stone)
    for i in range(n+1):
        x = (i-n*.5)*u
        x = min(max(x, -.5*w+.055), .5*w-.055)
        f.post(p, ((x-.055, f.SEAT), (x-.055, .072), (x-.030, .108), (x+.030, .108), (x+.055, .072), (x+.055, f.SEAT)), y0+.05, f.STRING+.02, stone)
        f.post(p, ((x-.012, .10), (x-.012, .120), (x+.012, .120), (x+.012, .10)), y0+.12, y1-.06, metal)
    for i in range(n):
        x = (i+.5-n*.5)*u
        gw, gh = u-.17, y1-y0-.13
        cy = .5*(y0+.062+y1)
        f.frame(p, x, cy, gw+.03, gh+.04, .022, .0, .066, metal, cut=.004, edge=.005, splay=.002)
        f.back(p, x, cy, gw, gh, .012, f.SLIP, 0.)
        swell(p, x, cy, gw-.03, gh-.02, tones, metal, .014, w+.06)
    f.belt(p, w, stone, metal, reach=.24)
    top = f.STRING+f.BELT
    f.course(p, ((f.STRING-.018, .08), (f.STRING-.018, .115), (f.STRING+.004, .115), (f.STRING+.004, .08)), -.42*w, .42*w, lamp)
    if h < 3.6:
        if h > top+.05:
            f.course(p, ((top-.01, f.SEAT), (top-.01, .07), (h-.02, .11), (h, .09), (h, f.SEAT)), -.5*w+.02, .5*w-.02, stone)
        return
    # Tall streets carry a glazed frieze below a broad stone cornice.
    a, b = top+.05, h-.31
    k = 9
    f.back(p, 0., .5*(a+b), w-.06, b-a+.06, .006, f.SLIP, 0.)
    for i in range(k):
        x = (i+.5-k*.5)*(w-.10)/k
        q = (w-.10)/k
        f.post(p, ((x-q*.42, 0.), (x-q*.42, .035), (x-q*.22, .085), (x+q*.22, .085), (x+q*.42, .035), (x+q*.42, 0.)), a, b,
               tones[0] if i % 2 == 0 else tones[2])
    cornice(p, w, h, stone, metal, .33)


def swell(p, x, y, w, h, tones, metal, z, period):
    """Folded lozenges. The glazes thin out along a wave that runs on past each bay."""
    n = max(5, round(w/.148))
    a = w/n
    m = 2*max(3, round(h/(a*1.55)/2.))
    b = h/m
    box = (x-.5*w, y-.5*h, x+.5*w, y+.5*h)
    r = Random(f"{n} {m} {x:.3f}")
    for j in range(m+1):
        for i in range(n+1):
            u = box[0]+(i+.5*(j % 2))*a
            v = box[1]+j*b
            g = .0045
            spread = r.random()
            ring = _clip([(u-.5*a+g, v), (u, v-b+g*1.6), (u+.5*a-g, v), (u, v+b-g*1.6)], box)
            if not ring:
                continue
            crest = y+.05*h+.13*h*sin(tau*u/period+.6)+.045*h*sin(tau*2.*u/period)
            rise = (v-crest)/b
            depth = (crest-v)/h+(spread-.5)*.22
            coat = metal if abs(rise) < .5 else tones[0] if rise > 0. else tones[1] if depth < .30 else tones[2]
            if rise > 1.5 and spread > .93:
                coat = tones[1]
            # The fold leans over near the wave, so that the light turns there.
            lean = .24*sin(tau*u/period+j*.33)
            c = (sum(q[0] for q in ring)/len(ring)+lean*a, sum(q[1] for q in ring)/len(ring)+.12*b, z+.030)
            for s, t in zip(ring, (*ring[1:], ring[0])):
                p.face(((*s, z+.003), (*t, z+.003), c), coat)


def cornice(p, w, h, coat, line, reach):
    a, b = -.5*w, .5*w
    y = h-.30
    f.course(p, ((y, f.SEAT), (y, .11), (y+.05, .125), (y+.05, f.SEAT)), a, b, coat)
    f.course(p, ((y+.05, f.SEAT), (y+.05, .15), (y+.13, reach-.05), (y+.13, f.SEAT)), a, b, coat)
    f.course(p, ((y+.13, f.SEAT), (y+.13, reach), (y+.235, reach), (h, .10), (h, f.SEAT)), a, b, coat)
    f.course(p, ((y+.158, reach-.01), (y+.158, reach+.011), (y+.183, reach+.011), (y+.183, reach-.01)), a+.03, b-.03, line)


def piers(p, w, h, finish):
    """Coupled buttresses. Mostly quiet wall between them, under a deep cornice."""
    coat, trim, field, lamp = {
        "stone": (f.STONE, f.BRONZE, f.CONCRETE, f.HONEY),
        "steel": (f.SLATE, f.AMBER, f.SPAR, f.ICE),
    }[finish]
    f.plinth(p, w, field, trim)
    top = f.STRING+f.BELT
    for s in (-1., 1.):
        q = p.moved(x=s*(w*.5-.24), side=s)
        # Foot, shaft with a sunk centre, neck. The outer cheek is steeper.
        f.post(q, ((-.24, f.SEAT), (-.24, .10), (-.20, HE), (.20, HE), (.24, .10), (.24, f.SEAT)), f.FOOT-.01, .56, coat)
        f.post(q, ((-.19, f.SEAT), (-.19, .076), (-.145, .118), (.145, .118), (.19, .076), (.19, f.SEAT)), .55, f.STRING+.02, coat)
        for d in (-.074, .074):
            f.post(q, ((d-.040, .11), (d-.024, HE), (d+.024, HE), (d+.040, .11)), .70, f.STRING-.14, coat)
        f.post(q, ((-.008, .114), (-.008, .122), (.008, .122), (.008, .114)), .70, f.STRING-.14, trim)
        # Corbel above the string: the load is visibly taken back to the wall.
        f.course(q, ((top-.01, f.SEAT), (top-.01, .15), (top+.20, .17), (top+.55, .31), (h-.17, .36), (h-.17, f.SEAT)), -.15, .15, coat)
        f.course(q, ((top+.10, .15), (top+.10, .183), (top+.22, .195), (top+.55, .33), (h-.24, .37), (h-.24, .33), (top+.55, .29), (top+.22, .15))[:5] + ((h-.24, .30), (top+.22, .13)),
                 -.045, .045, trim)
    f.belt(p, w, coat, trim, reach=.20)
    f.frame(p, 0., .5*(f.FOOT+f.STRING)+.01, w-1.10, f.STRING-f.FOOT-.18, .07, f.SEAT, .046, coat, cut=.10, edge=.012, splay=.018)
    a, b = top+.05, h-.33
    inner = w-1.02
    k = 13
    f.back(p, 0., .5*(a+b), inner, b-a+.06, .005, f.INK, 0.)
    for i in range(k):
        if i == 9:
            continue
        x = (i+.5-k*.5)*inner/k
        f.post(p, ((x-.050, 0.), (x-.030, .115), (x+.018, .115), (x+.012, 0.)), a, b, field)
    f.course(p, ((a+.40, .10), (a+.40, .128), (a+.445, .128), (a+.445, .10)), -inner*.5, inner*.5, trim)
    cornice(p, w, h, coat, trim, .44)
    f.course(p, ((h-.262, .12), (h-.262, .20), (h-.238, .215), (h-.238, .12)), -inner*.5+.1, inner*.5-.1, lamp)


HE = f.HEEL-.002
