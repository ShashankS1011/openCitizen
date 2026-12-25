"""What people keep and touch in the armoured Wyvern's hold (NumPy only): the lockers beside the door, the walls one passes from the ramp,
bare metal where hands and boots go, and the loose things that lie in the rack while a place of it holds no freight.

The lockers stand before the first ship's plates and what sat on them (they reached to -1.10), the fittings of the lock before her panels.
The loose things are parts of their own: the game shows them only in an empty place (SpaceWyvernCabin.cpp, Sundries). Metres, +X forward,
+Y port, +Z up; the origin of a loose thing is that of the case it makes room for.
"""
from __future__ import annotations

import math

import numpy as np

import wyvern2_dash as was
from armour_kit import Plating, Ring, X, Y, Z, bar, block, flush, latch, lathe, plane, prism, rect, relief, shaped, soft, soft_line, sunk, tube, unit
from seat_kit import key, word
from wyvern_refit_mesh import Mesh

DOOR, LOCK = -1.115, 1.075                    # faces of the lockers beside the door, and of the fittings in the lock
FLOOR = -.213                                 # of a place in the rack, from the origin of its case
INK = "Seal"                                  # (on the light doors the names are dark)

THIN = lambda up, gap=.004: [Ring(gap, -.006, dirt=.9), Ring(gap, up-.004, rub=.5, dirt=.2), Ring(gap+.004, up, rub=.9), Ring(gap+.03, up)]


def slots(chart, skin, a0, a1, b0, b1, high, n=6):
    """Air slots pressed into a door: a dark hole, a lip that leans over it."""
    for b in np.linspace(b0, b1, n):
        relief(chart, skin, soft(rect(a0, a1, b-.0050, b+.0050), .004), [Ring(0., high-.001), Ring(0., high+.0004)], "Seal", shade=False)
        bar(chart, skin, [(a0-.004, b+.0075), (a1+.004, b+.0075)], shaped(.0070, high-.002, high+.0060, .0025), "Dim", rub=.6, fine=.2)


def pull(chart, skin, at, long, high, upright=True):
    """A grip let into a door: a steel cup, a bar across it that hands have polished."""
    a, b = (.026, long/2.) if upright else (long/2., .026)
    relief(chart, skin, soft(rect(at[0]-a, at[0]+a, at[1]-b, at[1]+b), .012), [Ring(0., high-.001), Ring(0., high+.0020, rub=.6), Ring(.0018, .0034+high, rub=1.), Ring(.0060, .0034+high)], "Gun",
           [(soft(rect(at[0]-a+.007, at[0]+a-.007, at[1]-b+.007, at[1]+b-.007), .008), sunk(high+.0034, high-.018, .002), "Seal")], shade=False)
    line = [(at[0], at[1]-b+.006), (at[0], at[1]+b-.006)] if upright else [(at[0]-a+.006, at[1]), (at[0]+a-.006, at[1])]
    p = chart.frame(line)
    tube(skin, np.linspace(p[0][0]+p[1][0]*(high+.003), p[0][1]+p[1][1]*(high+.003), 5), .0062, "Steel", 12, 1., .1)


def door(chart, skin, marks, a0, a1, b0, b1, name, *, hinge=1., vents=True, high=.016, paint="Pale"):
    """One locker door: a plate with a pressed field, hinges on one edge, a grip by the other, its name."""
    relief(chart, skin, rect(a0, a1, b0, b1, .012), THIN(high), paint)
    relief(chart, skin, rect(a0+.030, a1-.030, b0+.030, b1-.030, .014), [Ring(0., high-.002), Ring(0., high+.0015, rub=.2), Ring(.003, high+.0045, rub=.7), Ring(.02, high+.0045)], paint, shade=False)
    top, mid, wide = high+.0045, (a0+a1)/2., a1-a0
    e = a1 if hinge > 0. else a0
    for b in np.linspace(b0+.09, b1-.09, 3 if b1-b0 > .5 else 2):
        p = chart.frame([(e-hinge*.004, b-.026), (e-hinge*.004, b+.026)])
        tube(skin, p[0]+p[1]*high, .0085, "Steel", 12, .8, .3)
    grip = (e-hinge*(wide-.066), b0+(b1-b0)*.46)
    pull(chart, skin, grip, min(.17, (b1-b0)*.34), top)
    latch(chart, skin, (grip[0], b1-.080), top, math.pi/2.)
    if vents:
        slots(chart, skin, mid-.075, mid+.075, b1-.150, b1-.072, top, 5)
    o = chart.frame([(mid+hinge*.022, b1-(.205 if vents else .110))])
    flat = plane(o[0][0]+o[1][0]*top, o[2][0], o[3][0])
    word(marks, flat, name, (0., 0.), .0190, INK)
    bar(flat, skin, [(-.062, -.022), (.062, -.022)], shaped(.0016, -.0004, .0005, .0002), INK, rub=0., fine=.2)
    # A card in its frame, and wear plates at the foot.
    relief(flat, skin, rect(-.046, .046, -.090, -.048, .004), [Ring(0., -.001), Ring(0., .0016, rub=.6), Ring(.0012, .0022, rub=.9), Ring(.0036, .0022)], "Gun",
           [(rect(-.040, .040, -.084, -.054), sunk(.0022, .0008, .0004), "Mark")], shade=False)
    for i, w in enumerate((.050, .034, .058)):
        bar(flat, skin, [(-.034, -.062-i*.0070), (-.034+w, -.062-i*.0070)], shaped(.0018, .0006, .0012, .0002), INK, rub=0., fine=.2)
    flush(chart, skin, [(a, b) for a in (a0+.015, a1-.015) for b in (b0+.015, b1-.015)], high, .0040)


def extinguisher(skin, marks, foot, out, right):
    """Steel bottle on a rubber foot in a strap, valve, lever and hose; a band in the red that means danger."""
    foot = np.asarray(foot, float)
    r, tall = .052, .400
    lathe(skin, foot, Z, [(.040, 0.), (.050, .004), (.056, .012), (.056, .040, "Seal"), (r, .042), (r, .110), (r+.0006, .110, "Mark"), (r+.0006, .116, "Mark"), (r+.0004, .116), (r+.0004, .176, "Guard"),
                          (r, .178), (r, tall-.050), (.046, tall-.020), (.030, tall), (.018, tall+.008), (.018, tall+.030, "Steel"), (0., tall+.030, "Steel")], "Pale", 36, .5, .3)
    top = foot+Z*(tall+.030)
    lathe(skin, top, Z, [(.015, 0.), (.015, .022), (.011, .026), (0., .026)], "Gun", 16, .7, .1)
    prism(skin, top+Z*.030+out*.030, out, Z, np.array([(-.050, -.006), (.052, -.016), (.058, -.010), (-.046, .006)]), .022, "Steel", .002)
    prism(skin, top+Z*.052+out*.028, out, Z, np.array([(-.048, -.004), (.060, .010), (.058, .018), (-.050, .006)]), .022, "Guard", .002)
    lathe(skin, top+right*.014+Z*.008, right, [(.010, 0.), (.010, .010), (.013, .011), (.013, .016), (0., .016)], "Mark", 18, .3, .1)
    q = np.array([top-right*.012+Z*.008, top-right*.055+Z*.010, top-right*.074-Z*.060, foot-right*.070+Z*.200, foot-right*.052+Z*.150+out*.018])
    tube(skin, soft_line(q, .04), .0085, "Seal", 12, .2, .2)
    lathe(skin, q[-1]+Z*.010, -Z, [(.010, 0.), (.013, .010), (.015, .060), (.012, .064), (0., .058)], "Seal", 16, .4, .2)
    # The strap that holds it, with its buckle to the front.
    lathe(skin, foot+Z*.248, Z, [(r+.001, 0.), (r+.0040, .001), (r+.0040, .023), (r+.001, .024)], "Hood", 36, .2, .2)
    c = plane(foot+out*(r+.0035)+Z*.260, right, Z)
    block(c, skin, (0., 0.), (.044, .034), "Steel", top=.0055, cut=.004, bevel=.0015)
    block(c, skin, (.004, 0.), (.018, .022), "Gun", foot=.004, top=.0080, bevel=.0010)
    word(marks, plane(foot+out*(r+.0012)+Z*.143, right, Z), "FIRE", (0., 0.), .0150, "Mark")


def beside_the_door(skin, marks):
    """A locker on either side: port tools and first aid, starboard the bottle in its niche under a door with the lamp of the lock."""
    chart = plane((DOOR, 0., 0.), -Y, Z)
    for s in (1., -1.):
        c = -s*.984
        a0, a1 = c-.184, c+.184
        niche = [(rect(c-.090, c+.090, .400, 1.010, .020), sunk(0., -.092, .005), "Deck")] if s < 0. else ()
        relief(chart, skin, rect(a0, a1, .300, 1.960, .022), [Ring(0., -.118), Ring(0., -.006, rub=.5, dirt=.3), Ring(.006, 0., rub=1.), Ring(.03, 0.)], "Mid", niche)
        out = -s                                    # away from the door
        door(chart, skin, marks, a0+.012, a1-.012, 1.150, 1.948, "TOOLS" if s > 0. else "MASKS", hinge=out)
        if s > 0.:
            door(chart, skin, marks, a0+.012, a1-.012, .400, 1.080, "MEDICAL", hinge=out, vents=False)
            # A cross in a ring instead of another word: it is looked for in a hurry.
            o = chart.frame([(c+.020, .560)])
            lathe(skin, o[0][0]+o[1][0]*.0204, -X, [(.0520, -.001), (.0520, .0006), (.0470, .0006), (.0470, -.001)], INK, 40, 0., 0.)
            for w, h in ((.058, .018), (.018, .058)):
                block(chart, skin, (c+.020, .560), (w, h), INK, foot=.019, top=.0212, bevel=.0002)
        else:
            relief(chart, skin, rect(c-.106, c+.106, .384, 1.026, .026), [Ring(0., -.002), Ring(0., .0060, rub=.6), Ring(.004, .0100, rub=1.), Ring(.012, .0100)], "Pale",
                   [(rect(c-.090, c+.090, .400, 1.010, .020), sunk(.0100, -.010, .004), None)], shade=False)
            extinguisher(skin, marks, (DOOR+.030, -c, .412), -X, -Y)
            flush(chart, skin, [(c+k*.098, z) for k in (-1., 1.) for z in (.44, .70, .97)], .0100, .0036)
            key(chart, skin, (c-.140, .930), "Faint", (.034, .024))
            key(chart, skin, (c-.140, .880), "Mark", (.034, .024))
        # Foot and head of it: scuffed steel, and a row of bolts under the roof.
        relief(chart, skin, rect(a0+.004, a1-.004, .306, .372, .006), [Ring(0., -.001), Ring(0., .0040, rub=1., dirt=.5), Ring(.003, .0065, rub=1., dirt=.3), Ring(.02, .0065, rub=.5)], "Gun")
        flush(chart, skin, [(a, .339) for a in np.linspace(a0+.03, a1-.03, 5)], .0065, .0042)
        flush(chart, skin, [(a, 1.112) for a in (a0+.03, c, a1-.03)], 0., .0046)


def drape(skin, x, s, z1, z0, wide):
    """A cargo net folded over a bar: knotted meshes in three layers, each hanging a little differently, held by a strap with a buckle."""
    y = s*(LOCK-.030)
    tube(skin, np.array([(x-wide/2.-.03, y, z1+.012), (x+wide/2.+.03, y, z1+.012)]), .0095, "Steel", 14, .9, .1)
    for e in (-1., 1.):
        prism(skin, (x+e*(wide/2.+.022), s*(LOCK-.010), z1+.012), Y, Z, np.array([(-.034, -.020), (.034, -.026), (.034, .026), (-.034, .020)]), .014, "Gun", .003)
    mid = z1-(z1-z0)*.46
    for layer, (deep, drop, shift) in enumerate(((.022, .06, .012), (.040, .0, -.006), (.057, .03, .004))):
        low, cell = z0+drop, .046
        rows = int((z1-low)/cell)
        # (The strap draws the bundle in; below it the meshes hang open again.)
        spot = lambda a, z: (x+shift+a*(1.-.20*math.exp(-((z-mid)/.09)**2))+.004*math.sin(z*37.+layer), s*(LOCK-deep-.006*math.sin(z*23.+a*31.+layer*2.)), z)
        n = 6
        at = lambda i, k: spot((i/n-.5)*wide+(k%2)*wide/n/2., z1+.020-k*cell)
        for lean in (0, 1):
            for i in range(-rows, n+rows):
                line = [(i+(k+1-lean)//2 if not lean else i-(k+1)//2, k) for k in range(rows+1)]
                run = []
                for a, k in line+[(-99, 0)]:
                    if 0 <= a <= n-(k%2):
                        run.append(at(a, k))
                    else:
                        if len(run) > 1:
                            tube(skin, np.array(run), .0032, "Cord", 7, .1, .3)
                        run = []
        for k in range(1, rows+1):
            for i in range(n+1-(k%2)):
                o = np.array(at(i, k))
                lathe(skin, o-Z*.0065, Z, [(.0030, 0.), (.0062, .0035), (.0062, .0095), (.0030, .0130)], "Cord", 7, .2, .3)
        edge = np.array([spot(a, low+.004*math.sin(a*60.)) for a in np.linspace(-wide/2., wide/2., 15)])
        tube(skin, edge, .0060, "Cord", 9, .1, .3)
    c = plane((x, s*(LOCK-.066), mid), X*s, Z)
    bar(c, skin, [(-wide/2.+.010, 0.), (wide/2.-.010, 0.)], shaped(.040, -.012, .004, .002), "Night", rub=.2, fine=.03)
    block(c, skin, (.020, 0.), (.050, .052), "Steel", foot=.002, top=.010, cut=.005, bevel=.002)


def coil(skin, o, axis, r, turns, thick, paint="Seal"):
    """Hose in turns that do not lie quite on each other."""
    axis = unit(axis)
    u = unit(np.cross(axis, Z if abs(axis[2]) < .8 else X))
    v = np.cross(axis, u)
    a = np.linspace(0., turns*math.tau, int(turns*30))
    n = np.floor(a/math.tau+1.e-9)
    big = r+.010*np.sin(a*.37)+.006*np.sin(a*.83+1.)
    p = np.asarray(o)+np.cos(a)[:, None]*u*big[:, None]+np.sin(a)[:, None]*v*big[:, None]+axis*(a/math.tau*thick*1.92)[:, None]
    tube(skin, p, thick, paint, 12, .2, .3)
    for e, w in ((0, p[0]-p[1]), (-1, p[-1]-p[-2])):
        lathe(skin, p[e]-unit(w)*.010, w, [(thick*1.02, 0.), (thick*1.25, .003), (thick*1.25, .030), (thick*.9, .034), (thick*.9, .052), (0., .052)], "Steel", 18, .8, .1)
    return p


def lock(skin, marks):
    """Past the ramp: port two suit lockers and a folded net, starboard a bottle, lines and an air hose; bare guards where loads scrape."""
    for s in (1., -1.):
        chart = plane((0., s*LOCK, 0.), X*s, Z)
        at = lambda x, z: (s*x, z)
        span = lambda x0, x1: sorted((s*x0, s*x1))
        a0, a1 = span(-6.610, -5.915)
        relief(chart, skin, rect(a0, a1, .150, 1.880, .020), [Ring(0., -.050), Ring(0., -.006, rub=.6, dirt=.3), Ring(.006, 0., rub=1.), Ring(.03, 0.)], "Mid")
        m = (a0+a1)/2.
        if s > 0.:
            for i, (p, q) in enumerate(((a0+.012, m-.003), (m+.003, a1-.012))):
                door(chart, skin, marks, p, q, .640, 1.868, f"SUIT {i+1}", hinge=(-1., 1.)[i], high=.018)
            for p, q in ((a0+.012, m-.003), (m+.003, a1-.012)):
                relief(chart, skin, rect(p, q, .260, .628, .010), THIN(.018), "Pale")
                pull(chart, skin, ((p+q)/2., .560), .150, .018, False)
                slots(chart, skin, (p+q)/2.-.10, (p+q)/2.+.10, .320, .440, .018, 6)
        else:
            door(chart, skin, marks, m+.003, a1-.012, .640, 1.868, "LINES", hinge=1., high=.018)
            relief(chart, skin, rect(a0+.012, a1-.012, .260, .628, .010), THIN(.018), "Pale")
            for k in (-.17, .17):
                pull(chart, skin, (m+k, .560), .150, .018, False)
            word(marks, plane((0., s*(LOCK-.0180), 0.), X*s, Z), "CLAMPS", (m, .440), .0190, INK)
            c = (a0+.012+m-.003)/2.
            relief(chart, skin, rect(a0+.012, m-.003, .640, 1.868, .010), THIN(.010), "Deck")
            extinguisher(skin, marks, (s*c, s*(LOCK-.074), .700), -Y*s, X*s)
            block(chart, skin, (c, .690), (.150, .018), "Gun", foot=.005, top=.135, cut=.004, bevel=.003)
            relief(chart, skin, rect(c-.110, c+.110, 1.300, 1.780, .016), [Ring(0., .008), Ring(0., .0130, rub=.4), Ring(.003, .0160, rub=.8), Ring(.02, .0160)], "Mid", shade=False)
            # How the bottle is used, in three small pictures.
            for i, z in enumerate((1.690, 1.545, 1.400)):
                relief(chart, skin, soft(rect(c-.050, c+.050, z-.050, z+.050), .010), [Ring(0., .015), Ring(0., .0166), Ring(.001, .0168), Ring(.01, .0168)], "Mark", shade=False)
                if i == 0:
                    lathe(skin, chart.frame([(c, z)])[0][0]-Y*s*.0170, -Y*s, [(.026, 0.), (.026, .0006), (.020, .0006), (.020, 0.)], "Guard", 24, 0., 0.)
                elif i == 1:
                    block(chart, skin, (c-.010, z), (.022, .060), INK, foot=.016, top=.0175, bevel=.0002)
                    block(chart, skin, (c+.016, z+.020), (.034, .008), "Guard", foot=.016, top=.0175, bevel=.0002)
                else:
                    for k in range(3):
                        bar(chart, skin, [(c-.030, z-.004*k), (c+.030, z+.024-.024*k)], shaped(.0050, .0164, .0176, .0002), INK, rub=0., fine=.1)
        relief(chart, skin, rect(a0+.004, a1-.004, .156, .248, .006), [Ring(0., -.001), Ring(0., .0120, rub=1., dirt=.5), Ring(.004, .0160, rub=1., dirt=.3), Ring(.02, .0160, rub=.5)], "Gun")
        flush(chart, skin, [(a, .202) for a in np.linspace(a0+.04, a1-.04, 7)], .0160, .0046)
        # The strip before the hold.
        b0, b1 = span(-5.185, -4.865)
        relief(chart, skin, rect(b0, b1, .150, .930, .012), THIN(.012), "Mid")
        slots(chart, skin, b0+.055, b1-.055, .230, .390, .012, 7)
        flush(chart, skin, [(a, z) for a in (b0+.020, b1-.020) for z in (.175, .55, .905)], .012, .0046)
        relief(chart, skin, rect(b0, b1, .950, 1.880, .012), THIN(.008), "Deck")
        x = -5.025
        if s > 0.:
            drape(skin, x, s, 1.760, 1.030, .230)
        else:
            lathe(skin, (x, s*(LOCK-.006), 1.560), -Y*s, [(.060, 0.), (.060, .010), (.030, .014), (.026, .100), (.046, .106), (.046, .116), (0., .116)], "Steel", 28, .7, .2)
            coil(skin, np.array((x, s*(LOCK-.030), 1.440)), -Y*s, .118, 4.4, .0100)
            word(marks, plane((0., s*(LOCK-.0080), 0.), X*s, Z), "AIR", at(x, 1.800), .0220)
            lathe(skin, (x, s*(LOCK-.006), 1.130), -Y*s, [(.044, 0.), (.044, .008), (.028, .012), (.028, .050), (.022, .056), (0., .056)], "Steel", 24, .8, .2)
        # Edges where every load passes.
        for a in (a0, b1) if s > 0. else (a1, b0):
            bar(chart, skin, [(a, .16), (a, 1.87)], shaped(.020, -.030, .0060, .003), "Steel", rub=1., dirt=.3, fine=.3)


def worn(skin):
    """Bare metal where hands and boots go: the front edge of the rack, the edges of the door, the sill one steps on."""
    front = plane((0., .6300, 1.2440), X, Z)
    bar(front, skin, [(-4.700, 0.), (-2.060, 0.)], shaped(.0190, -.003, .0030, .0014), "Steel", rub=1., dirt=.2, fine=.2)
    low = plane((0., .6300, .7000), X, Z)
    bar(low, skin, [(-4.700, 0.), (-2.060, 0.)], shaped(.0160, -.003, .0026, .0012), "Steel", rub=1., dirt=.4, fine=.2)
    jamb = plane((-1.0010, 0., 0.), -Y, Z)
    for s in (-1., 1.):
        bar(jamb, skin, [(s*.708, .10), (s*.708, 1.70)], shaped(.0170, -.004, .0036, .0016), "Steel", rub=1., dirt=.2, fine=.2)
    sill = plane((0., 0., .0400), X, Y)
    relief(sill, skin, rect(-1.004, -.524, -.480, .480, .012), [Ring(0., -.004), Ring(0., .0010, rub=1., dirt=.4), Ring(.0025, .0030, rub=1., dirt=.2), Ring(.03, .0030, rub=.6)], "Gun")
    for x in np.arange(-.960, -.560, .030):
        bar(sill, skin, [(x, -.430), (x, .430)], shaped(.0090, .0020, .0052, .0018), "Steel", rub=1., dirt=.4, fine=.3)


def drive(skin, marks):
    """Before the jump drive, within the depth of its own frame: a guard rail, a pipe with two valves and a lit gauge, and the state of it on
    a small screen that one sees on the way in."""
    y = -1.020
    out = plane((0., y, 0.), -X, Z)
    a, b = -2.640, -1.860
    rail_ = soft_line(np.array([(a, y-.075, .560), (a, y+.004, .560), (b, y+.004, .560), (b, y-.075, .560)]), .035)
    tube(skin, rail_, .0130, "Steel", 16, .9, .2)
    tube(skin, np.array([(a+.10, y+.004, .560), (b-.10, y+.004, .560)]), .0170, "Night", 16, .3, .2)
    for x in (a+.10, b-.10):
        lathe(skin, (x-.008, y+.004, .560), X, [(.0180, 0.), (.0195, .003), (.0195, .013), (.0180, .016)], "Gun", 18, .8, .1)
    for x in (a, b):
        lathe(skin, (x, y-.080, .560), Y, [(.034, 0.), (.034, .008), (.020, .014), (.016, .018)], "Gun", 20, .8, .2)
    low = .350
    tube(skin, np.array([(a-.02, y-.060, low), (b+.02, y-.060, low)]), .0220, "Mid", 18, .4, .3)
    for x in (a+.02, -2.25, b-.02):
        prism(skin, (x, y-.075, low), Y, Z, rect(-.042, .030, -.034, .034, .010), .026, "Gun", .004)
    for x, name in ((-2.445, "FEED"), (-2.055, "VENT")):
        lathe(skin, (x, y-.060, low), Y, [(.030, 0.), (.030, .030), (.020, .034), (.012, .038), (.012, .060), (.018, .062), (.018, .072), (0., .074)], "Steel", 20, .7, .2)
        t = np.linspace(0., math.tau, 37)
        tube(skin, np.stack((x+.044*np.cos(t), np.full_like(t, y+.004), low+.044*np.sin(t)), 1), .0070, "Pale", 12, 1., .2, False)
        for k in range(3):
            q = k*math.tau/3.+.5
            tube(skin, np.array([(x, y+.004, low), (x+.043*math.cos(q), y+.004, low+.043*math.sin(q))]), .0050, "Pale", 10, .5, .2, False)
        tag = plane((x, y-.034, low-.082), -X, Z)
        prism(skin, (x, y-.038, low-.082), -X, Z, rect(-.052, .052, -.019, .019, .006), .006, "Pale", .0015)
        word(marks, tag, name, (0., 0.), .0190, INK)
    # The gauge: a dark face in a steel ring, a lit scale, the needle.
    o = np.array((-2.250, y-.058, low))
    lathe(skin, o, Y, [(.020, 0.), (.020, .022), (.050, .026), (.056, .032), (.056, .050), (.052, .055), (.046, .055), (.046, .050, "Seal"), (0., .050, "Seal")], "Steel", 36, .8, .1)
    face = plane(o+Y*.050, -X, Z)
    for k in range(9):
        q = math.radians(225.-k*33.75)
        d = np.array((math.cos(q), math.sin(q)))
        bar(face, skin, [d*.031, d*(.041 if k % 4 else .0435)], shaped(.0030, .0002, .0012, .0002), "Faint", rub=0., fine=.1)
    q = math.radians(70.)
    bar(face, skin, [(-.010*math.cos(q), -.010*math.sin(q)), (.034*math.cos(q), .034*math.sin(q))], shaped(.0032, .0014, .0026, .0002), "Mark", rub=0., fine=.1)
    # On the side one comes from: a screen in a thick frame, hung on the head of the machine.
    side = plane((-2.752, 0., 0.), -Y, Z)
    m, h = 1.190, 1.510
    relief(side, skin, soft(rect(m-.112, m+.112, h-.076, h+.076), .012), [Ring(0., -.002), Ring(0., .012, rub=.5), Ring(.004, .016, rub=1.), Ring(.012, .016)], "Gun", [(soft(rect(m-.096, m+.096, h-.060, h+.060), .006), sunk(.016, .010, .002), "Seal")])
    glass = plane((-2.752-.0102, 0., 0.), -Y, Z)
    line = lambda u0, u1, v, t=.0030, paint="Cool": bar(glass, skin, [(m+u0, h+v), (m+u1, h+v)], shaped(t, .0, .0006, .0001), paint, rub=0., fine=.2)
    line(-.086, .086, .036, .0014)
    for i, w in enumerate((.074, .058, .066, .030)):
        line(-.086, -.086+w, .018-i*.018, .0050)
    t = np.linspace(0., math.tau, 33)
    for r, part in ((.034, 33), (.024, 22)):
        bar(glass, skin, [(m+.046+r*math.sin(q), h-.012+r*math.cos(q)) for q in t[:part]], shaped(.0034, .0, .0006, .0001), "Cool", rub=0., fine=.05)
    word(marks, glass, "DRIVE", (m-.058, h+.047), .0130)


def build():
    skin, marks = Plating(29), Mesh()
    beside_the_door(skin, marks)
    lock(skin, marks)
    worn(skin)
    drive(skin, marks)
    return skin.add(was._faced(marks))


# Loose things in the rack ---------------------------------------------------------------------------------------------

def _case(skin, x, y, long, deep, high, paint):
    """A tool case: two shells with a dark seam, ribs, latches to the front, a grip on top."""
    z = FLOOR+high/2.
    prism(skin, (x, y, z), X, Z, rect(-long/2., long/2., -high/2., high/2., .022), deep, paint, .010)
    for k in (-1., 1.):
        prism(skin, (x+k*long*.32, y, z), Y, Z, rect(-deep/2.-.005, deep/2.+.005, -high/2.-.001, high/2.+.005, .018), .030, "Dim", .005)
    c = plane((x, y-deep/2., z), X, Z)
    bar(c, skin, [(-long/2.+.004, high*.16), (long/2.-.004, high*.16)], shaped(.0060, -.003, .0012, .0004), "Seal", rub=0., fine=.1)
    for k in (-1., 1.):
        latch(c, skin, (k*long*.17, high*.14), .002, math.pi/2.)
    top = np.array((x, y, z+high/2.))
    tube(skin, soft_line(np.array([top-X*.070, top-X*.066+Z*.032, top+X*.066+Z*.032, top+X*.070]), .018), .0080, "Hood", 12, .4, .2)
    for k in (-1., 1.):
        lathe(skin, top+X*k*.070-Z*.002, Z, [(.015, 0.), (.015, .006), (.011, .010), (0., .010)], "Steel", 16, .8, .2)


def _roll(skin, x0, x1, y, r, straps):
    """A tarpaulin, rolled and tied: the cloth's edge shows as a spiral at the ends and as a lip along it."""
    z = FLOOR+r
    x = np.linspace(x0, x1, 41)
    a = np.linspace(0., math.tau, 41)[:-1]
    pinch = 1.-sum(.10*np.exp(-((x-k)/.022)**2) for k in straps)
    ripple = lambda u, v: 1.+.022*np.sin(5.*v+u*23.)+.014*np.sin(11.*v-u*41.)
    grid = np.array([[(u, y+r*p*ripple(u, v)*math.cos(v)*1.06, z+r*p*ripple(u, v)*math.sin(v)*(.94 if math.sin(v) < 0. else 1.)) for v in a] for u, p in zip(x, pinch)])
    nx = np.roll(grid, -1, 1)
    q = np.concatenate([np.stack((grid[:-1], nx[:-1], nx[1:]), 2).reshape(-1, 3, 3), np.stack((grid[:-1], nx[1:], grid[1:]), 2).reshape(-1, 3, 3)])
    n = unit(np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]))
    mid = np.stack((q.mean(1)[:, 0], np.full(len(q), y), np.full(len(q), z)), 1)
    way = np.sign(np.sum(n*(q.mean(1)-mid), 1))
    q = np.where(way[:, None, None] < 0., q[:, ::-1], q)
    round_ = unit((q-np.stack((q[:, :, 0], np.full(q.shape[:2], y), np.full(q.shape[:2], z)), 2)).reshape(-1, 3)).reshape(q.shape)
    skin.tris("Cloth", q, unit((round_*.7+(n*way[:, None])[:, None]*.3).reshape(-1, 3)).reshape(q.shape), np.tile((.2, .3), (len(q), 3, 1)))
    for u, d in ((x0, -X), (x1, X)):
        o = np.array((u, y, z))
        c = plane(o-d*.004, np.cross(Z, d), Z)
        relief(c, skin, soft(rect(-r*.94, r*.94, -r*.92, r*.94), r*.93), [Ring(0., -.002), Ring(0., 0.), Ring(.004, .002), Ring(.012, .002)], "Cloth", shade=False)
        t = np.linspace(0., 3.6*math.tau, 110)
        rr = r*(.12+.78*t/t[-1])
        tube(skin, o+np.cos(t)[:, None]*Y*rr[:, None]+np.sin(t)[:, None]*Z*rr[:, None]-d*.001, .0042, "Seal", 6, .1, .4)
    for k in straps:
        lathe(skin, (k-.015, y, z), X, [(r*.905, 0.), (r*.945, .001), (r*.945, .029), (r*.905, .030)], "Thread", 40, .1, .2)
        c = plane((k, y-r*.94, z+.01), X, Z)
        block(c, skin, (0., 0.), (.040, .034), "Steel", top=.0060, cut=.004, bevel=.0015)


def _can(skin, x, y, paint):
    """A flat can with pressed ribs, a cap and a bar to carry it by."""
    w, d, h = .150, .270, .330
    z = FLOOR+h/2.
    prism(skin, (x, y, z), Y, Z, [(-d/2., -h/2.+.02), (-d/2.+.02, -h/2.), (d/2.-.02, -h/2.), (d/2., -h/2.+.02), (d/2., h/2.-.055), (d/2.-.055, h/2.), (-d/2.+.02, h/2.), (-d/2., h/2.-.02)], w, paint, .014)
    front = plane((x, y-d/2., z), X, Z)
    relief(front, skin, soft(rect(-.050, .050, -.120, .070), .020), [Ring(0., -.002), Ring(0., .003, rub=.3), Ring(.006, .007, rub=.8), Ring(.02, .007)], paint, shade=False)
    relief(front, skin, rect(-.034, .034, -.030, .030, .004), [Ring(0., .006), Ring(0., .0078), Ring(.001, .0080), Ring(.01, .0080)], "Mark", shade=False)
    for i, u in enumerate((.044, .028, .050)):
        bar(front, skin, [(-.024, .014-i*.013), (-.024+u, .014-i*.013)], shaped(.0044, .0074, .0085, .0002), INK, rub=0., fine=.1)
    top = np.array((x, y, z+h/2.))
    for k in (-1., 0., 1.):
        tube(skin, soft_line(np.array([(x+k*.040, y-.070, top[2]-.004), (x+k*.040, y-.060, top[2]+.028), (x+k*.040, y+.040, top[2]+.028), (x+k*.040, y+.050, top[2]-.004)]), .016), .0062, "Steel", 10, .9, .2)
    lathe(skin, (x, y+d/2.-.034, z+h/2.-.026), unit(Y+Z), [(.026, 0.), (.026, .010), (.022, .012), (.022, .026), (.018, .030), (0., .030)], "Gun", 20, .7, .2)


def sundries(kind):
    """What lies in one place of the rack: a tool case and a hose, a rolled tarpaulin with a thin one before it, or two cans and lashing straps."""
    skin = Plating(41+kind)
    if kind == 0:
        _case(skin, -.165, .010, .380, .270, .190, "Mid")
        coil(skin, np.array((.205, .005, FLOOR+.018)), Z, .118, 5.3, .0165)
    elif kind == 1:
        _roll(skin, -.345, .330, .070, .095, (-.215, .010, .215))
        _roll(skin, -.250, .345, -.105, .046, (-.120, .190))
    else:
        _can(skin, -.250, .020, "Pale")
        _can(skin, -.085, .035, "Mid")
        for i, (y, r) in enumerate(((-.060, .052), (.075, .060))):
            lathe(skin, (.150+.05*i, y, FLOOR), Z, [(r-.030, .0), (r, .001), (r, .046), (r-.004, .047), (r-.010, .044), (r-.014, .047), (r-.022, .044), (r-.030, .046), (r-.034, .030, "Seal"), (0., .030, "Seal")], "Thread", 36, .1, .3)
            block(plane((.150+.05*i, y-r, FLOOR+.024), X, Z), skin, (0., 0.), (.046, .040), "Steel", top=.012, cut=.004, bevel=.002)
    return skin
