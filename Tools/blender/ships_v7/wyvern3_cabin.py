"""The armoured Wyvern's corridor and cabin with the kit of her hold (wyvern3_hold.py): lockers in the slopes, plates and a cable tray in the
ceiling between two thin lines of light, half arches where the rooms change, padded and coated walls, a frame round the machines.

Machines, berth, desk, doors and deck stay where the game knows them; the walls lie where the second ship's did (wyvern2_cabin.py).
Metres, +X forward, +Y port, +Z up; every face looks into the room.
"""
from __future__ import annotations

import numpy as np

import wyvern2_cabin as cabin
import wyvern2_dash as was
import wyvern3_hold as hold
import wyvern3_stow as stow
from armour_kit import Plating, Ring, X, Y, Z, bar, block, flush, lathe, plane, prism, rect, relief, shaped, soft, sunk, tube, unit
from seat_kit import PAD, word
from shrike_skin import Skin
from wyvern_refit_mesh import Mesh

FRAMES = (.500, 1.385, 3.655)
BAYS = ((-.540, .444), (.556, 1.329), (1.441, 3.599), (3.711, 4.500))
LOCKERS = {1.: ("CABLES", "FUSES", "PUMPS", "SEALS", "GALLEY", "WATER"), -1.: ("CHARTS", "RADIO", "LINEN", "GALLEY", None, None, "SUITS", None)}
BERTH = (-1., 2, 2.24)                        # its casing reaches into the slope
DESK = 1.32


def arches(skin):
    """Only the upper half: below stand the machines, and the passage is narrow."""
    outer, inner = [(1.262, 1.892), (.985, 2.315), (.805, 2.435)], [(1.196, 1.892), (.940, 2.248), (.783, 2.352)]
    cap = [(1.182, 1.898), (.932, 2.232), (.778, 2.336)], [(1.228, 1.898), (.958, 2.275), (.793, 2.378)]
    arch = lambda out, in_: np.array(out+[(-y, z) for y, z in out[::-1]]+[(-y, z) for y, z in in_]+in_[::-1])
    for x in FRAMES:
        prism(skin, (x, 0., 0.), Y, Z, arch(outer, inner), .105, "Mid", .010)
        prism(skin, (x, 0., 0.), Y, Z, arch(cap[1], cap[0]), .062, "Dim", .007)


def beside_the_desk(skin):
    """Starboard before the berth: coated sheets to the height of the desk, pads above it."""
    x0, x1 = -.540, 1.425
    chart, at = hold.wall(-1., DESK)
    for a, b in zip(np.linspace(x0, x1, 3), np.linspace(x0, x1, 3)[1:]):
        relief(chart, skin, hold.box(at, a, b, .115, 1.020, .012), hold.PLATE(), "Mid")
        flush(chart, skin, [at(k, z) for k in (a+.035, b-.035) for z in (.16, .57, .975)], .012, .0048)
    hold.kick(skin, -1., x0, x1, DESK)
    hold.padded(skin, -1., x0+.004, x1-.004, 1.028, 1.888, 3, w=DESK)
    # The side of the berth that one walks towards.
    side = plane((1.4330, 0., 0.), -Y, Z)
    for z0, z1 in ((.115, 1.020), (1.032, 1.890)):
        relief(side, skin, rect(1.010, 1.312, z0, z1, .014), [Ring(0., -.004), Ring(0., .003, rub=.4, dirt=.2), Ring(.0045, .008, rub=.8), Ring(.03, .008)], "Mid")
        flush(side, skin, [(y, z) for y in (1.040, 1.282) for z in (z0+.035, z1-.035)], .008, .0048)
    # The ledge between the pads and the foot of the lockers.
    under = plane((0., 0., 1.900), X, -Y)
    relief(under, skin, np.array([(a, -y) for a, y in ((x0, -1.225), (x1, -1.225), (x1, -1.345), (x0, -1.345))])[::-1], [Ring(0., -.004), Ring(0., .004)], "Deck", shade=False)


def mouth(skin, s, x0, x1):
    """A thick frame round the place of the machines, lit from its lintel; it hides the edge of the recess behind."""
    chart, at = hold.wall(s, 1.245)
    a, b = x0-.012, x1+.012
    relief(chart, skin, hold.box(at, a, b, .0, 1.888, .010), [Ring(0., -.050), Ring(0., .0100, rub=.5), Ring(.0060, .0160, rub=1.), Ring(.018, .0160)], "Mid",
           [(hold.box(at, x0+.034, x1-.034, .020, 1.846, .045), sunk(.0160, -.110, .006), None)])
    flush(chart, skin, [at(k, z) for k in (a+.026, b-.026) for z in (.12, .52, .92, 1.32, 1.72)], .0160, .0046)
    lintel = plane((0., s*1.300, 1.838), X, -Y)
    bar(lintel, skin, [(x0+.12, 0.), (x1-.12, 0.)], hold.shaped(.012, -.006, .004, .0015), "Faint", rub=0., fine=.2)


# The machines that stand here: side, middle, width of their lintel, name.
MACHINES = ((1., .180, "POWER"), (1., 1.380, "SHIELD"), (1., 2.580, "COOLING"), (1., 3.780, "AVIONICS"), (-1., 3.960, "AIR"))


def named(skin, marks):
    """Over each machine its name, and under its lintel the lamp that lights it (SpaceWyvernDeckLight.h)."""
    for s, x, name in MACHINES:
        big = .94/.98 if s < 0. else 1.
        face = 1.5-.340*.98 if s > 0. else 1.5-.340*.94
        word(marks, plane((0., s*(face-.0015), 0.), X*s, Z), name, (s*x-.235*big, 1.8050*big), .0260, "Mark")
        under = plane((0., s*1.268, 1.6575*big), X, -Y)
        bar(under, skin, [(x-.40, 0.), (x+.40, 0.)], shaped(.013, -.004, .006, .002), "Carbon", rub=.2)
        bar(under, skin, [(x-.385, 0.), (x+.385, 0.)], shaped(.007, .002, .0085, .001), "Faint", rub=0., fine=.2)


def lived_in(skin):
    """What the pilot left in the berth: a mug in its ring beside the flask, a tablet against the turned-over blanket."""
    o = np.array((3.126, -1.500, .9600))
    lathe(skin, o, Z, ((.0300, .0005), (.0350, .010), (.0350, .090), (.0322, .092), (.0310, .090), (.0300, .012), (0., .010)), "Pale", 28, rub=.4)
    t = np.linspace(-1.35, 1.35, 9)
    tube(skin, [o+np.array((-.0320-.023*np.cos(k), 0., .052+.028*np.sin(k))) for k in t], .0042, "Pale", 8, caps=False)
    lathe(skin, o+Z*.030, Z, ((.0365, 0.), (.0395, .002), (.0395, .010), (.0365, .012)), "Steel", 28, rub=.6)
    tube(skin, [o+np.array((0., -.038, .036)), o+np.array((0., -.120, .036)), o+np.array((0., -.200, .036))], .0045, "Steel", 8)
    flat = plane((2.556, -1.335, .6530), (.985, 0., .110), Y)
    block(flat, skin, (0., 0.), (.172, .240), "Carbon", foot=-.006, top=.0055, r=.012, bevel=.0025)
    block(flat, skin, (0., 0.), (.150, .212), "Seal", foot=.004, top=.0062, r=.005, bevel=.0005)


def behind_the_seats(skin, marks):
    """The wall one sees on turning round: a trim about the bulkhead, a locker on either side of the door, a name plate over it."""
    chart = plane((5.0, 0., 0.), Y, Z)
    trim = [(1.150, .06), (1.150, 2.010), (.880, 2.360), (-.880, 2.360), (-1.150, 2.010), (-1.150, .06)]
    bar(chart, skin, trim, shaped(.056, -.010, .022, .008), "Mid", rub=.5, fine=.3)
    front = plane((5.046, 0., 0.), Y, Z)
    for s, name in ((1., "RESCUE"), (-1., "OXYGEN")):
        a, b = sorted((s*1.215, s*1.640))
        relief(front, skin, rect(a, b, 1.085, 1.905, .020), [Ring(0., -.050), Ring(0., -.006, rub=.5, dirt=.3), Ring(.006, 0., rub=1.), Ring(.03, 0.)], "Mid")
        stow.door(front, skin, marks, a+.012, b-.012, 1.097, 1.893, name, hinge=s, high=.014)
        under = plane((5.034, 0., 1.0835), X, -Y)
        bar(under, skin, [(0., -a-.02), (0., -b+.02)][::int(s)], shaped(.0060, -.004, .0040, .001), "Faint", rub=0., fine=.2)
    # Over the door: slots for the air, the name of the room, screws.
    head = plane((4.9922, 0., 0.), Y, Z)
    flush(head, skin, [(y, z) for y in (-.46, .46) for z in (2.145, 2.315)], 0., .0050)
    for s in (-1., 1.):
        stow.slots(head, skin, *sorted((s*.40, s*.20)), 2.185, 2.275, 0., 5)
    word(marks, head, "CABIN", (0., 2.230), .0300, stow.INK)


def beside_the_seats(skin):
    """Rolls of padding on the walls beside the seats, on the lines of the second ship's (wyvern2_cabin.sides)."""
    x = np.array((5.00, 5.82, 6.674, 7.431))
    y, h = (np.interp(x, cabin.SILL[:, 0], cabin.SILL[:, k]) for k in (1, 2))
    for s in (1., -1.):
        for i in range(3):
            p = lambda k, d, z: np.array((x[k], s*(y[k]+d), z))
            low, far = p(i, .030, h[i]*.46), p(i+1, .030, h[i+1]*.46)
            up, over = p(i, .015, h[i]-.150), p(i+1, .015, h[i+1]-.150)
            a = unit(far-low)*s
            n = unit(np.cross(a, up-low))
            chart = plane(low, a, np.cross(n, a))
            flat = lambda q: ((q-low)@a, (q-low)@np.cross(n, a))
            c = np.array([flat(q) for q in (low, far, over, up)])
            relief(chart, skin, c if s > 0. else c[::-1], [Ring(0., -.010), Ring(0., -.002)], "Seal", shade=False)
            for k in range(3):
                e0, e1 = k/3.+.004, (k+1)/3.-.004
                q = np.array([c[0]+(c[3]-c[0])*e0, c[1]+(c[2]-c[1])*e0, c[1]+(c[2]-c[1])*e1, c[0]+(c[3]-c[0])*e1])
                mid = q.mean(0)
                q = mid+(q-mid)*(1.-.006/np.ptp(q[:, 0])*2., 1.)
                relief(chart, skin, soft(q if s > 0. else q[::-1], .026), PAD(.024), "Night")


def build():
    skin, marks, old = Plating(37), Mesh(), Skin()
    arches(skin)
    hold.overhead(skin, marks, BAYS, LOCKERS, (BERTH,))
    beside_the_desk(skin)
    behind_the_seats(skin, marks)
    named(skin, marks)
    lived_in(skin)
    beside_the_seats(skin)
    for niche in cabin.NICHES:
        if niche[1] > hold.HOLD[1]:
            cabin._niche(old, *niche)
            if niche[3] < 2.:
                mouth(skin, *niche[:3])
    lining = Plating().add(old)
    for d in (lining.p, lining.n, lining.c):
        for paint in ("Liner", "Carbon"):
            d.setdefault("Deck", []).extend(d.pop(paint, ()))
    skin.add(lining)
    return skin.add(was._faced(marks))
