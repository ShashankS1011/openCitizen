"""The armoured Wyvern's hold and the lock behind her ramp, in the manner of her dash: dark coated plates with broken edges, padded
walls sewn in pieces, controls let into one field, thin warm lines of light, nothing coloured. Three tones keep the room readable: dark
pads and floor, mid-grey structure ("Mid"), pale lockers and door frames ("Pale").

Frames stand between the machines and carry the light; between them each wall is one quiet field. The machines, the racks, the doors and
the boxes the crew opens stay where the game knows them, and nothing here comes further into the room than the old walls, frames
and the old rails of the deck did (test_wyvern_hold.py). Metres, +X forward, +Y port, +Z up; every face looks into the room.
"""
from __future__ import annotations

import math

import numpy as np

import wyvern2_cabin as cabin
import wyvern2_dash as was
from armour_kit import Plating, Ring, X, Y, Z, bar, block, flush, lathe, latch, plane, prism, rect, relief, shaped, soft, sunk, tube, unit
from seat_kit import PAD, key, knob, toggle, word
from shrike_skin import Skin
from wyvern_refit_mesh import Mesh

HOLD, LOCK = (-4.80, -1.10), (-6.90, -4.80)
W, TALL, EAVE, CEILING = 1.26, 1.90, (.98, 2.30), 2.42
FRAMES = (-4.80, -3.01, -1.50)
BAYS = ((-4.745, -3.065), (-2.955, -1.555), (-1.445, -1.105))
GONE = ("wyv7_cargo_grid_", "wyv7_jbox_cargo", "wyv7_jbox_airlock_")
# Where the game puts the six catches of an open fuse box: middle of the group and the steps between them (SpaceWyvernCabin.cpp, Boxes).
BREAKERS = ((1., -1.26, 1.192), (1., -5.55, 1.264), (-1., -5.55, 1.264))
STEP, FACE = (.112, .102), 1.020
LOCKERS = {1.: ("LINES", "SPARES", None, "TOOLS", "MASKS"), -1.: ("FILTERS", "SEALS", None, "RATIONS", "MEDICAL")}
LINE = .72                                    # the two lines of light in the ceiling
_SLOPE = math.hypot(W-EAVE[0], EAVE[1]-TALL)

PLATE = lambda up=.012, gap=.004: [Ring(gap, -.010, dirt=.8), Ring(gap, up-.005, rub=.4, dirt=.2), Ring(gap+.0045, up, rub=.8), Ring(gap+.03, up)]


def wall(s, w=W):
    """The upright wall of one side (1 port): along the ship, up. `at(x, z)` turns ship places into the chart's."""
    return plane((0., s*w, 0.), X*s, Z), lambda x, z: (s*x, z)


def slope(s):
    return plane((0., s*W, TALL), X*s, (0., -s*(W-EAVE[0])/_SLOPE, (EAVE[1]-TALL)/_SLOPE)), lambda x, v: (s*x, v)


CEIL = plane((0., 0., CEILING), X, -Y)
DECK = plane((0., 0., 0.), X, Y)


def box(at, x0, x1, z0, z1, cut=0.):
    return np.array([at(x, z) for x, z in rect(x0, x1, z0, z1, cut)])


def frames(skin):
    """An arch at each station: a broad web with a narrower cap on it, bolted, and a line of light upright in either leg."""
    outer = [(1.275, .0), (1.275, TALL), (.985, 2.315), (.805, 2.435)]
    inner = [(1.205, .0), (1.205, 1.872), (.940, 2.248), (.783, 2.352)]
    cap = [(1.190, .06), (1.190, 1.866), (.932, 2.232), (.778, 2.336)], [(1.235, .06), (1.235, 1.884), (.958, 2.275), (.793, 2.378)]
    arch = lambda out, in_: np.array(out+[(-y, z) for y, z in out[::-1]]+[(-y, z) for y, z in in_]+in_[::-1])
    for x in FRAMES:
        prism(skin, (x, 0., 0.), Y, Z, arch(outer, inner), .105, "Mid", .010)
        prism(skin, (x, 0., 0.), Y, Z, arch(cap[1], cap[0]), .062, "Dim", .007)
        for s in (-1., 1.):
            chart, at = wall(s, 1.190)
            # The light sits in a slot of its cap, so one sees the line and not a lamp.
            relief(chart, skin, box(at, x-.0125, x+.0125, 1.02, 1.80, .006), [Ring(0., -.004), Ring(0., .0024, rub=.4), Ring(.0016, .0038, rub=.8), Ring(.004, .0038)], "Gun",
                   [(box(at, x-.0060, x+.0060, 1.035, 1.785), sunk(.0038, -.0010, .001), "Faint")], shade=False)
            flush(chart, skin, [at(x+k*.021, z) for k in (-1., 1.) for z in (.16, .42, .68, .94)], 0., .0050)


def padded(skin, s, x0, x1, z0, z1, n, paint="Night", w=W):
    """A wall of quilted pads in the dash's cover, three rolls to a pad, over a dark bed; buttons hold the pads to the wall."""
    chart, at = wall(s, w)
    relief(chart, skin, box(at, x0, x1, z0, z1), [Ring(0., -.012), Ring(0., -.004)], "Seal", shade=False)
    rows = np.linspace(z0, z1, 4)
    for a, b in zip(np.linspace(x0, x1, n+1), np.linspace(x0, x1, n+1)[1:]):
        for low, high in zip(rows, rows[1:]):
            relief(chart, skin, soft(box(at, a+.002, b-.002, low+.0005, high-.0005), .026), PAD(.022), paint)
        for z in rows[1:-1]:
            # Two threads run along each seam; at its ends the pad is pulled in by a button.
            for k in (-.0125, .0125):
                bar(chart, skin, [at(a+.045, z+k), at(b-.045, z+k)], shaped(.0022, .006, .0165, .0006), "Thread", rub=.1, fine=.1)
            for x in (a+.030, b-.030):
                o, d = (k[0] for k in chart.frame([at(x, z)])[:2])
                lathe(skin, o+d*.008, d, [(.0100, 0.), (.0100, .0040), (.0084, .0056), (0., .0046)], "Gun", 16, .6, .2)


def rail(skin, s, x0, x1, z):
    """A lashing rail: a channel with slots, and rings that can be hung anywhere in it."""
    chart, at = wall(s)
    relief(chart, skin, box(at, x0, x1, z-.042, z+.042, .008), [Ring(0., -.004), Ring(0., .0150, rub=.6), Ring(.0035, .0185, rub=1.), Ring(.012, .0185)], "Gun")
    for x in np.arange(x0+.055, x1-.03, .075):
        relief(chart, skin, soft(box(at, x-.0085, x+.0085, z-.021, z+.021), .008), [Ring(0., .0184), Ring(0., .0188)], "Seal", shade=False)
    for x in np.arange(x0+.28, x1-.15, .62):
        o, n = (k[0] for k in chart.frame([at(x, z+.004)])[:2])
        block(chart, skin, at(x, z+.006), (.034, .024), "Steel", foot=.016, top=.032, bevel=.003)
        a = np.linspace(-.35, math.pi+.35, 15)
        tube(skin, o+n*.036-Z*.004+np.cos(a)[:, None]*X*.026-np.sin(a)[:, None]*(Z*.040-n*.006), .0042, "Steel", 10, .8, .1)


def port(skin):
    """Behind the racks smooth coated sheets, over them the lashing rail and one row of pads."""
    chart, at = wall(1.)
    for x0, x1 in BAYS:
        n = max(1, round((x1-x0)/.80))
        for a, b in zip(np.linspace(x0, x1, n+1), np.linspace(x0, x1, n+1)[1:]):
            relief(chart, skin, box(at, a, b, .115, 1.255, .012), PLATE(), "Mid")
            flush(chart, skin, [at(k, z) for k in (a+.035, b-.035) for z in (.16, .68, 1.21)], .012, .0048)
        kick(skin, 1., x0, x1)
        if x1-x0 > .6:
            rail(skin, 1., x0+.004, x1-.004, 1.325)
            # A thin lamp under the lockers lights the wall, the net and the cases (SpaceWyvernDeckLight.h, RackAft and RackFwd).
            under = plane((0., 1.2150, 1.8790), X, -Y)
            bar(under, skin, [(x0+.05, 0.), (x1-.05, 0.)], [(-.028, -.012), (.028, -.012), (.028, .010), (.022, .016), (-.022, .016), (-.028, .010)], "Gun", rub=.5, fine=.4)
            bar(under, skin, [(x0+.08, 0.), (x1-.08, 0.)], shaped(.0180, .012, .0185, .002), "Faint", rub=0., fine=.4)
            padded(skin, 1., x0+.004, x1-.004, 1.392, 1.882, max(1, round((x1-x0)/.56)))
        else:
            relief(chart, skin, box(at, x0, x1, 1.262, 1.885, .010), PLATE(), "Mid")


def kick(skin, s, x0, x1, w=W):
    """Bare metal along the deck, where boots and boxes go."""
    chart, at = wall(s, w)
    relief(chart, skin, box(at, x0, x1, .0, .108), [Ring(.002, -.010, dirt=1.), Ring(.002, .0140, rub=1., dirt=.5), Ring(.0060, .0180, rub=1., dirt=.4), Ring(.025, .0180, dirt=.3)], "Gun")
    flush(chart, skin, [at(x, .054) for x in np.arange(x0+.06, x1-.04, .24)], .018, .0044)


def niches(skin):
    """The machines on the starboard side stand in the wall: a lined recess with a thick frame round its mouth, lit from the lintel."""
    mine = [n for n in cabin.NICHES if n[2] < HOLD[1]]
    chart, at = wall(-1., 1.245)
    for s, x0, x1, high, deep in mine:
        old = Skin()
        cabin._niche(old, s, x0, x1, high, deep)
        plain = Plating().add(old)
        for d in (plain.p, plain.n, plain.c):
            d.setdefault("Dim", []).extend(d.pop("Liner", ()))
        skin.add(plain)
        a, b = x0-.012, x1+.012
        relief(chart, skin, box(at, a, b, .0, 1.888, .010), [Ring(0., -.050), Ring(0., .0100, rub=.5), Ring(.0060, .0160, rub=1.), Ring(.018, .0160)], "Mid",
               [(box(at, x0+.034, x1-.034, .020, 1.835, .045), sunk(.0160, -.110, .006), None)])
        flush(chart, skin, [at(k, z) for k in (a+.026, b-.026) for z in (.12, .52, .92, 1.32, 1.72)], .0160, .0046)
        # A line under the lintel shines down into it.
        lintel = plane((0., -1.300, 1.826), X, -Y)
        bar(lintel, skin, [((x0+.12), 1.300*0.), ((x1-.12), 0.)], shaped(.012, -.006, .004, .0015), "Faint", rub=0., fine=.2)
        # Ribs on the back wall: the recess has a wall of its own.
        back = plane((0., -(deep-.004), 0.), -X, Z)
        for z in (.50, 1.05, 1.60):
            bar(back, skin, [(-(x0+.02), z), (-(x1-.02), z)], shaped(.050, -.004, .016, .008), "Deck", rub=.3)
    # What is left of the wall between them, and forward to the bulkhead.
    taken = [(n[1]-.012, n[2]+.012) for n in mine]
    edge = [HOLD[0], *(k for t in sorted(taken) for k in t), HOLD[1]]
    chart, at = wall(-1.)
    for a, b in zip(edge[::2], edge[1::2]):
        if b-a < .04:
            continue
        relief(chart, skin, box(at, a, b, .115, 1.255, .006), PLATE(), "Mid")
        relief(chart, skin, box(at, a, b, 1.262, 1.885, .006), PLATE(), "Mid")
        kick(skin, -1., a, b)


def breakers(skin, marks, s, x, z):
    """One plate over a shallow case: six wells for the game's catches in the middle, the lamps of the circuits on one side, the
    switches that set them on the other, and air slots under it all."""
    w, low, high = .335, -.325, .300
    body = plane((x, s*W, z), X*s, Z)
    q = rect(-w, w, low, high, .030)
    deep = W-FACE
    relief(body, skin, q, [Ring(0., -.01), Ring(0., .040, dirt=.5), Ring(.004, .044, rub=.5), Ring(.012, .044), Ring(.012, deep-.030, rub=.2), Ring(.017, deep-.022, rub=.7), Ring(.020, deep-.022)], "Deck")
    on = plane((x, s*FACE, z), X*s, Z)
    wells = [(rect(s*k*STEP[0]-.040, s*k*STEP[0]+.040, h*STEP[1]-.0230, h*STEP[1]+.0230, .006), sunk(0., -.016, .002), "Seal") for k in (-1., 1.) for h in (-1., 0., 1.)]
    relief(on, skin, rect(-w+.018, w-.018, low+.018, high-.018, .022), [Ring(0., -.024), Ring(0., -.0045, rub=.5), Ring(.0040, 0., rub=.9), Ring(.016, 0.)], "Dim", wells)
    flush(on, skin, [(a, b) for a in (-w+.040, w-.040) for b in (low+.040, -.010, high-.040)], 0., .0050)
    # A thin raised line holds the six together.
    ring = soft(rect(-.176, .176, -.166, .176, .0), .016)
    bar(on, skin, [*ring, ring[0]], shaped(.0030, -.001, .0016, .0006), "Gun", rub=.6, fine=.02)
    for i, h in enumerate((1., 0., -1.)):
        for j, k in enumerate((-1., 1.)):
            word(marks, on, f"{'AB'[j]}{i+1}", (k*STEP[0], h*STEP[1]+.0325), .0105)
    word(marks, on, "BUS A", (-STEP[0], .196), .0125)
    word(marks, on, "BUS B", (STEP[0], .196), .0125)
    word(marks, on, "POWER", (-.262, .246), .0150)
    for i in range(6):
        b = .152-i*.052
        key(on, skin, (-.246, b), "Faint" if i in (1, 4) else "Mark", (.056, .032))
    for i, (name, cage) in enumerate((("MAIN", True), ("TIE", False), ("LIGHT", False))):
        b = .140-i*.096
        toggle(on, skin, (.246, b), guard=cage, up=i != 1)
        word(marks, on, name, (.246, b+.0320), .0115)
    knob(on, skin, (.246, -.150), .017, .7)
    # Slots let into the lower edge, with blades one can see between.
    hole = rect(-.176, .176, -.266, -.205, .008)
    relief(on, skin, soft(hole, .012), [Ring(0., -.002), Ring(0., .0010, rub=.4), Ring(.0016, .0022, rub=.8), Ring(.005, .0022)], "Gun", [(soft(rect(-.166, .166, -.257, -.214), .008), sunk(.0022, -.018, .002), "Seal")], shade=False)
    for a in np.linspace(-.156, .156, 17):
        block(on, skin, (a, -.2355), (.0060, .042), "Deck", foot=-.017, top=.0010, bevel=.0012)
    # Its lead goes up into the wall behind the lockers.
    if s*x < 0. or x < HOLD[0]:
        for k in (-.045, .0, .045):
            tube(skin, np.array([(x+k, s*(W-.040), z+high-.02), (x+k, s*(W-.034), z+high+.16), (x+k*.7, s*(W-.020), z+high+.30)]), .0125, "Seal", 12, .3, .3)
        bar(body, skin, [(-.075, high+.10), (.075, high+.10)], shaped(.020, .0, .058, .004), "Gun", rub=.7, fine=.02)


def grips(skin):
    """A padded rail to hold on to under the lockers, on brackets."""
    for s in (-1., 1.):
        for x0, x1 in BAYS[:2]:
            p = np.array([(x, s*1.180, 1.868) for x in np.linspace(x0+.06, x1-.06, 9)])
            tube(skin, p, .0110, "Steel", 14, .7, .2)
            tube(skin, p[1:-1], .0150, "Night", 16, .3, .2)
            for q in (p[1], p[-2]):
                lathe(skin, q-X*.008, X, [(.0166, 0.), (.0172, .003), (.0172, .013), (.0166, .016)], "Gun", 18, .8, .1)
            for x in (x0+.075, (x0+x1)/2., x1-.075):
                prism(skin, (x, s*1.218, 1.872), Y, Z, np.array([(-.052, -.014), (.044, -.026), (.044, .034), (-.030, .016), (-.052, .006)])*(s, 1.), .016, "Gun", .003)


def overhead(skin, marks, bays=BAYS, lockers=LOCKERS, shut=()):
    """Lockers in the slope of either side, two plates and a cable tray in the ceiling, and a thin line of light between them.

    shut: (side, bay, height) where something tall stands below, so there is only a plain strip above it."""
    for s in (-1., 1.):
        chart, at = slope(s)
        for i, (x0, x1) in enumerate(bays):
            tall = next((h for side, k, h in shut if side == s and k == i), None)
            if tall:
                relief(chart, skin, box(at, x0, x1, _SLOPE*(tall-TALL)/(EAVE[1]-TALL), _SLOPE), PLATE(.008, .002), "Mid")
                continue
            relief(chart, skin, box(at, x0, x1, .0, _SLOPE), [Ring(0., -.02), Ring(0., -.003)], "Seal", shade=False)
            doors = 1 if x1-x0 < .6 else max(2, round((x1-x0)/.95))
            for k, (a, b) in enumerate(zip(np.linspace(x0, x1, doors+1), np.linspace(x0, x1, doors+1)[1:])):
                grille = i == 1 and k == 0
                hole = [(box(at, a+.09, b-.09, .13, .36, .018), sunk(.020, -.016, .004), "Seal")] if grille else ()
                relief(chart, skin, box(at, a, b, .012, _SLOPE-.012, .016), PLATE(.020, .005), "Pale", hole)
                if grille:
                    for v in np.arange(.146, .350, .0195):
                        bar(chart, skin, [at(a+.088, v), at(b-.088, v)], [(-.003, -.014), (.001, -.014), (.007, .013), (.003, .015)] if s > 0 else [(-.007, .013), (-.001, -.014), (.003, -.014), (-.003, .015)], "Deck", rub=.5, fine=.2)
                elif b-a > .42:
                    # A shallow step round the door, a grip let into its lower edge, two latches.
                    relief(chart, skin, box(at, a+.045, b-.045, .110, _SLOPE-.050, .014), [Ring(0., .018), Ring(0., .0225, rub=.3), Ring(.0025, .0250, rub=.6), Ring(.02, .0250)], "Pale")
                    m = (a+b)/2.
                    relief(chart, skin, soft(box(at, m-.085, m+.085, .040, .088), .012), [Ring(0., .0190), Ring(0., .0215, rub=.6), Ring(.0020, .0230, rub=1.), Ring(.0050, .0230)], "Gun",
                           [(soft(box(at, m-.076, m+.076, .049, .079), .009), sunk(.0230, .0120, .002), "Seal")], shade=False)
                    for x in (a+.16, b-.16) if b-a > .55 else ():
                        latch(chart, skin, at(x, .064), .020)
                    name = lockers[s][min(2*i+k, len(lockers[s])-1)]
                    if name:
                        word(marks, plane(chart.frame([at(m, .0)])[0][0]+chart.frame([at(m, .0)])[1][0]*.0250, X*s, chart.frame([at(m, .0)])[3][0]), name, (0., .148), .0170, "Seal")
                flush(chart, skin, [at(x, v) for x in (a+.028, b-.028) for v in (.040, _SLOPE-.040)], .020, .0044)
    # From the lockers to the lines of light, then the plates; the tray runs down the middle.
    for x0, x1 in bays:
        relief(CEIL, skin, rect(x0, x1, -.98, .98), [Ring(0., -.06), Ring(0., -.034)], "Seal", shade=False)
        for s in (-1., 1.):
            p, q = np.array((0., s*EAVE[0], EAVE[1])), np.array((0., s*.785, CEILING))
            way = unit(q-p)
            tilt = plane(p, X*s, way)
            relief(tilt, skin, np.array([(s*x, v) for x, v in rect(x0, x1, .0, float(np.linalg.norm(q-p)))]), PLATE(.008, .003), "Deck")
            for y0, y1 in ((LINE+.018, .788), (.205, LINE-.018)):
                if y1-y0 > .1:
                    n = max(1, round((x1-x0)/.90))
                    for a, b in zip(np.linspace(x0, x1, n+1), np.linspace(x0, x1, n+1)[1:]):
                        q4 = np.array([(x, s*y) for x, y in rect(a, b, y0, y1, .012)])
                        relief(CEIL, skin, q4, PLATE(.012), "Mid")
                        flush(CEIL, skin, [(x, s*y) for x in (a+.035, b-.035) for y in (y0+.035, y1-.035)], .012, .0046)
                else:
                    relief(CEIL, skin, np.array([(x, s*y) for x, y in rect(x0, x1, y0, y1)]), PLATE(.008, .002), "Deck")
            bar(CEIL, skin, [(x0+.03, s*LINE), (x1-.03, s*LINE)], shaped(.0200, -.020, -.006, .003), "Lamp", rub=0., fine=.4)
        # The tray: three lines in clips, half of it under a cover.
        for y in (-.187, .187):
            bar(CEIL, skin, [(x0+.004, y), (x1-.004, y)], shaped(.026, -.030, .018, .005), "Dim", rub=.5, fine=.4)
        for y, r, paint in ((-.095, .021, "Gun"), (-.035, .012, "Steel"), (.010, .012, "Seal"), (.085, .030, "Seal")):
            tube(skin, np.array([(x, -y, CEILING+.004) for x in (x0, (x0+x1)/2., x1)]), r, paint, 14, .3, .3)
        for x in np.arange(x0+.12, x1-.05, .42):
            bar(CEIL, skin, [(x, -.172), (x, .172)], shaped(.026, -.030, .0290, .004), "Gun", rub=.6, fine=.4)
        if x1-x0 > .6:
            m = x0+(x1-x0)*.5
            relief(CEIL, skin, rect(m, x1-.02, -.172, .172, .014), PLATE(.034, .003), "Dim")
            flush(CEIL, skin, [(x, y) for x in (m+.04, (m+x1)/2., x1-.06) for y in (-.145, .145)], .034, .0046)


def deck(skin):
    """Coated plates with a rubber mat let into each, lashing points sunk where four of them meet, and a low rail on either side."""
    x0, x1 = -4.80, -.80
    relief(DECK, skin, rect(x0, x1, -1.29, 1.29), [Ring(0., -.04), Ring(0., -.022)], "Seal", shade=False)
    xs, ys = np.linspace(x0+.004, x1-.004, 5), (-.940, .0, .940)
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            relief(DECK, skin, rect(a, b, c, d, .016), [Ring(.003, -.022, dirt=1.), Ring(.003, -.006, rub=.6, dirt=.5), Ring(.0065, -.0025, rub=1., dirt=.3), Ring(.03, -.0025, dirt=.2)], "Deck",
                   [(rect(a+.115, b-.115, c+.115, d-.115, .030), sunk(-.0025, -.0085, .002), "Seal")])
            for k in np.arange(c+.140, d-.130, .0300):
                bar(DECK, skin, [(a+.135, k), (b-.135, k)], shaped(.0150, -.0095, -.0030, .0030), "Deck", rub=.3, dirt=.3, fine=.4)
            flush(DECK, skin, [(x, y) for x in (a+.045, (a+b)/2., b-.045) for y in (c+.045, d-.045)], -.0025, .0058)
    for x in xs[1:-1]:
        for y in (-.470, .470):
            lathe(skin, (x, y, -.0030), Z, [(.0640, -.002), (.0640, .0010), (.0610, .0026), (.0520, .0026), (.0490, -.0040), (.0460, -.0170, "Seal"), (0., -.0170, "Seal")], "Steel", 28, .9, .3)
            a = np.linspace(0., math.tau, 21)
            tube(skin, np.stack((x+.031*np.cos(a), y+.031*np.sin(a), np.full_like(a, -.0060)), 1), .0045, "Steel", 10, .9, .2, False)
            block(DECK, skin, (x, y+.031), (.020, .016), "Gun", foot=-.016, top=-.0015, bevel=.002)
    for s in (-1., 1.):
        y = lambda a, b: rect(x0+.004, -1.105, *sorted((s*a, s*b)))
        relief(DECK, skin, y(1.012, 1.258), [Ring(.002, -.02, dirt=1.), Ring(.002, -.006, rub=.4, dirt=.6), Ring(.005, -.003, rub=.6, dirt=.4), Ring(.03, -.003, dirt=.3)], "Deck")
        bar(DECK, skin, [(x0+.02, s*.978), (-1.13, s*.978)], shaped(.050, -.012, .034, .012), "Gun", rub=1., dirt=.2, fine=.4)
        bar(DECK, skin, [(x0+.05, s*.948), (-1.16, s*.948)], shaped(.0060, -.010, .0030, .0010), "Faint", rub=0., fine=.4)
        for x in np.arange(x0+.30, -1.2, .50):
            block(DECK, skin, (x, s*.978), (.060, .056), "Steel", foot=0., top=.0365, cut=.008, bevel=.004)


def lock(skin):
    """Behind the fittings of the lock: walls and ceiling in two quiet fields, a light line at the eaves."""
    x0, x1, w, top = -6.90, -4.86, 1.37, 2.60
    for s in (-1., 1.):
        chart, at = wall(s, w)
        for a, b in zip(np.linspace(x0, x1, 3), np.linspace(x0, x1, 3)[1:]):
            relief(chart, skin, box(at, a, b, -.10, 1.05, .014), PLATE(), "Dim")
            relief(chart, skin, box(at, a, b, 1.06, top, .014), PLATE(), "Mid")
        relief(chart, skin, box(at, x0, x1, -.18, top), [Ring(0., -.02), Ring(0., -.002)], "Seal", shade=False)
        # Round the opening into the hold.
        front = plane((LOCK[1]-.02, 0., 0.), -Y, Z)
        relief(front, skin, np.array([(-s*y, z) for y, z in rect(1.205, w, -.18, top)]), PLATE(.006, .0), "Pale")
    front = plane((LOCK[1]-.02, 0., 0.), -Y, Z)
    relief(front, skin, rect(-1.205, 1.205, 2.345, top), PLATE(.006, .0), "Pale")
    roof = plane((0., 0., top), X, -Y)
    relief(roof, skin, rect(x0, x1, -w, w), [Ring(0., -.02), Ring(0., -.002)], "Deck", shade=False)
    under = plane((0., 0., -.17), X, Y)
    relief(under, skin, rect(-6.90, -.56, -1.36, 1.36), [Ring(0., -.02), Ring(0., -.002)], "Seal", shade=False)


def build():
    skin, marks = Plating(23), Mesh()
    frames(skin)
    port(skin)
    niches(skin)
    overhead(skin, marks)
    grips(skin)
    deck(skin)
    lock(skin)
    for place in BREAKERS:
        breakers(skin, marks, *place)
    return skin.add(was._faced(marks))


def clear(doc):
    """The old pallets of the deck go, the new plates lie at the same height; so do the fuse boxes this file builds anew."""
    gone = [n for n in doc.doc["nodes"] if "mesh" in n and n.get("name", "").startswith(GONE)]
    if len(gone) != 5:
        raise ValueError(f"{len(gone)} of the 5 old pieces found")
    for n in gone:
        n.pop("mesh")
