"""Folded workshop bays, freight cabinets and condensers of the working wards."""
from __future__ import annotations

from math import cos, sin, tau

from . import forge as f

DAMAGE = 3              # The fold whose upper sheet has been taken off.


def _fold(p, x, w, y0, y1, z, coat, *, depth=.05):
    """One standing-seam sheet: two rolled valleys around a broad crown."""
    a, b = x-w*.5, x+w*.5
    f.post(p, ((a, f.SEAT), (a, z), (a+.022, z), (a+.052, z+depth), (b-.052, z+depth), (b-.022, z), (b, z), (b, f.SEAT)),
           y0, y1, coat)
    f.post(p, ((x-.026, z+depth-.004), (x-.012, z+depth+.010), (x+.012, z+depth+.010), (x+.026, z+depth-.004)),
           y0+.07, y1-.07, coat)


def bay(p, w, h, finish):
    """A pressed-steel bay between posts. Sheets lap at a girt and wear out singly."""
    coat, trim, line, spare, lamp = {
        "slate": (f.SLATE, f.SPAR, f.AMBER, f.PANEL, f.HONEY),
        "rust": (f.RUST, f.IRON, f.TEAL, f.PAINT, f.HONEY),
    }[finish]
    f.plinth(p, w, trim, line)
    post = .165
    for s in (-1., 1.):
        x = s*(w*.5-.0875)
        f.post(p, ((x-.085, f.SEAT), (x-.085, .098), (x-.055, .125), (x+.055, .125), (x+.085, .098), (x+.085, f.SEAT)),
               f.FOOT-.01, f.STRING+.02, trim)
        for y in (.62, 1.52, 2.42):
            for d in (-.034, .034):
                f.bolt(p, x+d, y, .125, .010, f.ALLOY)
    clear = w-2.*post
    n = 5 if w > 3. else 4
    pitch = clear/n
    lap = 1.56
    for i in range(n):
        x = (i+.5-n*.5)*pitch
        _fold(p, x, pitch, f.FOOT-.02, lap+.02, .012, spare if i == 1 else coat)
        if i != DAMAGE:
            _fold(p, x, pitch, lap-.02, f.STRING+.02, .024, coat)
            continue
        # Missing sheet: battens, insulation quilt and the cut stub of the seam.
        f.back(p, x, .5*(lap+f.STRING), pitch, f.STRING-lap, .004, trim, 0.)
        for y in (1.80, 2.14, 2.48):
            f.course(p, ((y-.026, -.01), (y-.026, .03), (y+.026, .03), (y+.026, -.01)), x-pitch*.5, x+pitch*.5, trim)
        for s in (-.22, .22):
            f.post(p, ((x+s*pitch-.018, 0.), (x+s*pitch-.018, .021), (x+s*pitch+.018, .021), (x+s*pitch+.018, 0.)),
                   lap, f.STRING, f.ALLOY)
        ring = [(x-pitch*.5, lap+.01, .034), (x+pitch*.5, lap+.01, .034), (x+pitch*.5, lap+.055, .036),
                (x+pitch*.16, lap+.15, .058), (x-pitch*.08, lap+.07, .040), (x-pitch*.5, lap+.21, .03)]
        p.face(ring, coat)
    # Girt over the lap, then the service patch with its own fasteners.
    f.course(p, ((lap-.045, 0.), (lap-.045, .088), (lap-.03, .103), (lap+.03, .103), (lap+.045, .088), (lap+.045, 0.)),
             -clear*.5, clear*.5, trim)
    for i in range(2*n):
        f.bolt(p, (i+.5-n)*pitch*.5, lap, .103, .011, f.ALLOY)
    # Two small field repairs lap one another across a seam.
    x = pitch*(n*.5-1.)
    for dx, y, a, b, z, tone in ((0., .86, pitch*.98, .38, .075, coat), (pitch*.20, .685, pitch*.44, .30, .090, f.ALLOY)):
        f.block(p, x+dx, y, a, b, .05, z, tone, cut=.03, edge=.005)
        for i in (-1., 1.):
            for j in (-1., 1.):
                f.bolt(p, x+dx+i*(a*.5-.03), y+j*(b*.5-.03), z, .010, f.ALLOY)
    f.belt(p, w, trim, line)
    if h < 3.6:
        f.course(p, ((h-.05, f.SEAT), (h-.05, .11), (h-.015, .11), (h, .05), (h, f.SEAT)), -.5*w, .5*w, trim)
        f.back(p, 0., .5*(f.STRING+f.BELT+h), w-.02, h-f.STRING-f.BELT, .012, coat, 0.)
        return
    # Clerestory vents below the rain hood line up over the sheets.
    y0, y1 = f.STRING+f.BELT, h-.32
    mid, tall = .5*(y0+y1), y1-y0
    for i in range(n):
        x = (i+.5-n*.5)*(w-.10)/n
        q = (w-.10)/n
        f.frame(p, x, mid, q-.03, tall-.03, .04, f.SEAT, .098, trim, cut=0.)
        f.back(p, x, mid, q-.09, tall-.09, .006, trim)
        f.louvres(p, x, mid, q-.12, tall-.12, 5, coat, z0=.012, z1=.078, bent=(1, .035) if i == 1 else None)
    f.hood(p, w, h-.056, coat, trim, lamp, reach=.47)


def _reel(p, x, y, r, metal, hose, hub):
    """Wall reel. The hose lies in three flat turns and leaves by a swivel."""
    f.disc(p, x, y, r+.055, f.SEAT, .034, metal, 20, 0.)
    f.hoop(p, x, y, r+.055, .030, .03, .125, metal, 20, 0.)
    for i in range(3):
        f.hoop(p, x, y, r-.004-.05*i, .046, .034, .098-.006*i, hose, 16, 0.)
    f.disc(p, x, y, r-.155, .03, .112, hub, 16, .012)
    for i in range(3):
        a = tau*i/3.+.52
        c, s = cos(a), sin(a)
        n = (-s*.018, c*.018)
        a0, a1 = .05, r+.04
        ring = [(x+c*a0-n[0], y+s*a0-n[1]), (x+c*a1-n[0], y+s*a1-n[1]), (x+c*a1+n[0], y+s*a1+n[1]), (x+c*a0+n[0], y+s*a0+n[1])]
        low, high = [(u, v, .10) for u, v in ring], [(u, v, .130) for u, v in ring]
        p.band(low, high, metal)
        p.face(high, metal)
    f.disc(p, x, y, .062, .10, .133, metal, 12)


def _locker(p, x, y, w, h, coat, trim, *, vent=True, dent=False):
    f.frame(p, x, y, w, h, .036, f.SEAT, .102, trim, cut=0.)
    f.block(p, x, y, w-.092, h-.092, .0, .086, coat, edge=.012)
    f.block(p, x, y+(.10*h if vent else 0.), w-.22, h*(.44 if vent else .62), .08, .099, coat, edge=.008)
    if vent:
        for j in range(2):
            v = y-h*.5+.12+.055*j
            f.course(p, ((v, .08), (v-.006, .101), (v+.012, .101), (v+.02, .08)), x-w*.24, x+w*.24, trim)
    # Quarter-turn latch, with a recess for a gloved hand.
    u = x+w*.5-.118
    f.block(p, u, y-.02, .058, .135, .08, .109, f.IRON, edge=.006)
    f.course(p, ((y-.048, .10), (y-.044, .126), (y+.034, .126), (y+.038, .10)), u-.012, u+.012, f.ALLOY)


def cargo(p, w, h, finish):
    """Stowage lockers and a hose reel, with lashed stock on the rack above."""
    coat, trim, bright, lamp = {
        "slate": (f.SLATE, f.SPAR, f.AMBER, f.HONEY),
        "amber": (f.AMBER, f.SPAR, f.SLATE, f.HONEY),
    }[finish]
    f.plinth(p, w, f.IRON, bright)
    split = -w*.5+.98 if w < 3. else -w*.5+1.12
    # Continuous back tray, so that the parts read as one built-in unit.
    f.block(p, 0., .5*(f.FOOT+f.STRING), w-.03, f.STRING-f.FOOT+.03, f.SEAT, .022, trim, edge=.004)
    cx = .5*(-w*.5+split)
    r = .34
    _reel(p, cx, 1.62, r, coat, f.IRON, f.ALLOY)
    f.pipe(p, [(cx+r-.05, 1.60, .075), (cx+r-.05, .98, .075), (cx+r-.20, .74, .075), (cx+.02, .74, .075), (cx+.02, 1.02, .075)],
           .042, f.IRON, r=.16, n=8, k=3)
    f.block(p, cx+.02, 1.06, .062, .16, .02, .112, f.ALLOY, cut=.014)
    f.pipe(p, [(cx-.33, f.FOOT-.02, .066), (cx-.33, 1.12, .066), (cx-.18, 1.24, .066), (cx-.18, 1.36, .066)], .056, bright, r=.12, n=8, k=3)
    f.saddle(p, cx-.33, .58, .085, f.ALLOY, .101)
    f.hoop(p, cx-.33, .86, .082, .022, .092, .118, bright, 14, 0.)
    # Pressure board: two dials over a drilled manifold.
    f.block(p, cx, 2.36, split+w*.5-.15, .40, .015, .070, coat, cut=.05, edge=.012)
    for i, q in ((-.17, .105), (.13, .078)):
        f.disc(p, cx+i, 2.40, q, .06, .105, f.IRON, 12, .008)
        f.disc(p, cx+i, 2.40, q*.72, .10, .110, f.ALLOY, 12, 0.)
        f.block(p, cx+i+.012, 2.40+q*.22, .012, q*.7, .108, .114, bright, edge=.001)
    for i in range(4):
        f.disc(p, cx-.21+.13*i, 2.225, .020, .06, .096, f.ALLOY, 5, 0.)
    # Lockers: one tall column and a stack, whose joints follow one datum.
    room = w*.5-split-.04
    k = 2 if w < 3. else 3
    u = room/k
    for i in range(k):
        x = split+.02+(i+.5)*u
        if i == 0:
            _locker(p, x, 1.21, u-.02, 1.76, coat, trim)
        else:
            _locker(p, x, .75, u-.02, .84, bright if i == 1 else coat, trim)
            _locker(p, x, 1.64, u-.02, .90, coat, trim)
        _locker(p, x, 2.42, u-.02, .60, coat, trim, vent=False)
    f.belt(p, w, trim, bright)
    # Open rack above headroom.
    top = f.STRING+f.BELT
    f.course(p, ((top-.012, 0.), (top-.012, .43), (top+.03, .43), (top+.03, 0.)), -w*.5+.04, w*.5-.04, trim)
    if h < 3.6:
        f.course(p, ((h-.036, .40), (h-.036, .435), (h, .435), (h, .40)), -w*.5+.04, w*.5-.04, bright)
        n = 3
        for i in range(n+1):
            x = -w*.5+.06+(w-.12)*i/n
            f.course(p, ((top, .0), (top, .43), (h, .43), (h, .40), (top+.05, .0)), x-.012, x+.012, trim)
        load(p, w, top+.03, h-top-.03, coat, bright)
        return
    f.back(p, 0., .5*(top+h)-.03, w-.14, h-top-.14, .012, trim, 0.)
    load(p, w, top+.03, .60, coat, bright)
    f.hood(p, w, h-.056, coat, trim, lamp, reach=.50)
    for s in (-1., 1.):
        x = s*(w*.5-.09)
        f.post(p, ((x-.03, .39), (x-.03, .43), (x+.03, .43), (x+.03, .39)), top, h-.23, trim)


def load(p, w, y, room, coat, bright):
    """Three gas flasks and two soft-cornered crates under straps."""
    d = min(.31, room-.03)
    n = 3
    for i in range(n):
        x = -w*.5+.22+i*(d+.035)+d*.5
        rings = []
        for z, r in ((.035, .30), (.06, .47), (.34, .47), (.385, .19), (.425, .17)):
            rings.append([(x+2.*r*d*.5*cos(tau*j/9), y+d*.5+2.*r*d*.5*sin(tau*j/9), z) for j in range(9)])
        for a, b in zip(rings, rings[1:]):
            p.band(a, b, bright if i != 1 else f.ALLOY)
        p.face(rings[-1], f.IRON)
    x0 = -w*.5+.22+n*(d+.035)+.05
    left = w*.5-.18-x0
    for i in range(2):
        u = left*.5
        x = x0+(i+.5)*u
        t = min(room-.02, d*(1.28 if i == 0 else .92))
        f.block(p, x, y+t*.5, u-.05, t, .02, .39, coat, cut=.02, edge=.018)
        f.block(p, x, y+t*.5, u*.40, .09, .38, .398, f.IRON, edge=.004)
        for s in (-.34, .34):
            f.course(p, ((y, .386), (y, .398), (y+t+.008, .398), (y+t+.008, .05), (y+t, .05), (y+t, .386))[:4],
                     x+s*u-.016, x+s*u+.016, f.ALLOY)
