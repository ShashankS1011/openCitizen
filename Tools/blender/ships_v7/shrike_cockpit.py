"""The cockpit of the Shrike: one seat under one piece of glass. NumPy only, metres, +X forward, +Y port, +Z up.

The two displays are the live ones of the game: 34 x 22 cm, drawn at SCALE around TO (SpaceShrike.h has the same numbers).
Everything here keeps below them or beside them, so that the pilot looks out over a low shelf from sill to sill.

Varda's other ships have the same helm: a Site says how wide the hull is there and what the panels are for.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable

import numpy as np

try:
    from .shrike_hull import BODY, BODY_AT, GLASS, _tube, louvres, skin_box
    from .shrike_skin import Skin, Surface, pchip, smooth
except ImportError:
    from shrike_hull import BODY, BODY_AT, GLASS, _tube, louvres, skin_box
    from shrike_skin import Skin, Surface, pchip, smooth
from wyvern_ink import engrave
from wyvern_refit_mesh import Mesh, disc, norm, ring

X, Y, Z = np.eye(3)
EYE = np.array((1.09, 0., 1.32))
SCALE = .78
FROM, TO = EYE+(.66, 0., -.25), EYE+(.79, 0., -.325)
FLOOR, SILL = -.02, .05


def _hoop(s):
    """The arch behind the seat, 3 cm inside the skin: points for s from the shoulder (3) to the top (5)."""
    b, n, _, _ = BODY_AT.frame(np.stack((np.full_like(s, GLASS[0]-.03), np.minimum(s, 4.9995)), 1))
    return b-n*.03


@dataclass
class Site:
    """The surroundings of one seat, in the axes of the Shrike (the pilot's eye at EYE)."""
    sill: Callable = lambda x: pchip(BODY[:, 0], BODY[:, 5:7], x)      # half-width and height of the edge the glass comes down on
    end: float = 4.06                   # how far the shelf runs
    demist: bool = True
    hoop: Callable = _hoop
    wall: float = 9.                    # height of the bulkhead behind the seat
    wings: tuple = (("GEAR", "LAND LT", "NAV LT"), ("MASTER ARM", "GUNS", "MISSILE")), (("CANOPY", "DEFOG", "FLOOD"), ("SHIELD", "COOL", "IFF"))
    knobs: tuple = ("TRIM", "GAIN"), ("TEMP", "HUD")
    consoles: tuple = (((.62, "OXYGEN", ("FLOW", "MASK")), (.80, "POWER", ("BUS A", "BUS B", "AUX")), (1.74, "FUEL", ("L", "R", "X FEED"))),
                       ((.62, "CABIN", ("AIR", "HEAT")), (.80, "RADIO", ("COM 1", "COM 2", "MIC")), (1.74, "SYSTEMS", ("TEST", "RESET", "VENT"))))
    flies: bool = True                  # a throttle; otherwise a second stick
    alone: bool = True                  # a bulkhead of its own behind the seat; not on a flight deck with others


SHRIKE = SITE = Site()
# The armoured ships lay a dash of their own round displays and switches (fighter3_dash.build). Shelf and brackets are then left out.
DRESS = None
# With walls, consoles and chair of their own (fighter3_nest.py) as well, what those cover is left out here.
NEST = False


def sill(x):
    return SITE.sill(np.asarray(x, float))


def screen(side):
    """Centre, right, up and facing of a display as it stands. side: 1 port."""
    c = EYE+np.array((.66, side*.23, -.25))
    out = norm(EYE-c)
    right = norm(np.cross(Z, out))
    up = np.cross(out, right)
    return (c-FROM)*SCALE+TO, right, up, out


# With the new insides (NEST) the glass is a fifth larger: wide, high, how far it moved outward and down (m, as it stands).
# SpaceShrike.h carries the same numbers.
GLASS = (.3220, .2084, .0285, .0124)


def pane(side):
    """The glass itself: centre, wide, high."""
    c, right, up, _ = screen(side)
    if not NEST:
        return c, .34*SCALE, .22*SCALE
    wide, high, out, down = GLASS
    return c-right*side*out-up*down, wide, high


def _shelf(x, v):
    x, v = np.broadcast_arrays(np.asarray(x, float), np.asarray(v, float))
    edge = sill(x)
    mid = pchip([1.86, 1.98, 2.50, 3.10, 3.70, 4.10], [1.112, 1.112, .985, .815, .690, .640], x)
    k = smooth(np.abs(v), .34, .98)
    return np.stack((x, v*(edge[..., 0]-SILL), mid*(1.-k)+(edge[..., 1]-.035)*k), -1)


def shelf(skin):
    """Anti-glare shelf in soft plates, with the demist slots along the foot of the glass."""
    at = Surface(_shelf, (.10, .10), side=1.)
    end = SITE.end
    at.grid(skin, "Seal", np.linspace(1.935, end, 40), np.linspace(-1., 1., 41), .012)
    at.lining(skin, np.linspace(1.935, end, 40), np.linspace(-1., 1., 41), .020)
    for x0, x1 in ((1.955, 2.44), (2.44, 3.06), (3.06, 3.62 if SITE.demist else end)):
        for v0, v1 in ((-.98, -.56), (-.56, .56), (.56, .98)):
            q = at.panel(skin, [(x0, v0), (x1, v0), (x1, v1), (x0, v1)], "Dash", gap=.003, edge=.004)
            if x0 > 2.:
                at.screws(skin, q, pitch=.30, off=.024, radius=.0045)
    v = np.linspace(-.98, .98, 45)
    p = _shelf(np.full_like(v, 1.955), v)
    roll = [p+np.array((dx, 0., dz)) for dx, dz in ((.004, .002), (-.012, .001), (-.022, -.006), (-.024, -.017), (-.014, -.026), (.030, -.030))]
    for a, b, face in zip(roll[:-1], roll[1:], ((0., 0., 1.), (-.5, 0., 1.), (-1., 0., .2), (-.6, 0., -1.), (0., 0., -1.))):
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat("Pad", t, np.tile(face, (len(t), 1)))
    if not SITE.demist:
        return
    for v0, v1 in ((-.92, -.10), (.10, .92)):
        louvres(skin, at, (3.66, 3.98), (v0, v1), 6, "Trim", height=.018)
    at.panel(skin, [(3.62, -.09), (4.02, -.09), (4.02, .09), (3.62, .09)], "Dash", gap=.003)


def _liner(x, t):
    """The wall inside the sill: t 0 at the sill, 1 on the console."""
    edge = sill(x)
    a = np.stack((x, edge[..., 0]-.045, edge[..., 1]-.02), -1)
    b = np.stack((x, np.minimum(edge[..., 0]-.105, .70), np.full_like(x, .585)), -1)
    t = t[..., None]
    return a+(b-a)*t-np.array((0., 1., 0.))*(.020*np.sin(np.pi*t))


def _flank(m, c0, c1, inner, top):
    m.box(((c0+c1)/2., inner-.004, top-.012), (c1-c0-.02, .012, .020), "Graphite", .004, .003)
    m.box(((c0+c1)/2., inner-.002, top-.070), (c1-c0-.10, .006, .0022 if DRESS else .006), "Faint" if DRESS else "Lamp")
    for x0 in np.linspace(c0+.10, c1-.12, 5):
        m.box((x0, inner-.003, .27), (.20, .012, .34), "Trim", .014, .004)
        for dz in (-.13, .13):
            for dx in (-.075, .075):
                m.keeper(np.array((x0+dx, inner-.0095, .27+dz)), -Y, .006)


def tub(skin, m):
    """Walls, consoles, floor, and the bulkhead behind the seat. Port side; the other mirrors it."""
    wall = Surface(lambda x, t: _liner(*np.broadcast_arrays(np.asarray(x, float), np.asarray(t, float))), (.12, .25), side=1.)
    p, n, _, _ = wall.frame([(1.2, .5)])
    wall.side = -1. if n[0][1] > 0. else 1.
    wall.grid(skin, "Seal", np.linspace(.48, 2.6, 24), np.linspace(0., 1., 5), .008)
    for x0, x1, tone in ((1.985, 2.58, "Trim"),) if NEST else ((.52, .98, "Trim"), (.98, 1.62, "Pad"), (1.62, 2.10, "Trim"), (2.10, 2.58, "Trim")):
        q = wall.panel(skin, [(x0, .06), (x1, .06), (x1, .97), (x0, .97)], tone, gap=.003, edge=.005 if tone == "Trim" else .009, lift=.0 if tone == "Trim" else .010)
        if tone == "Trim":
            wall.screws(skin, q, pitch=.16, off=.018, radius=.004)
    # Sill: a rolled edge to lay an arm on, with the catch of the canopy.
    x = np.linspace(.47, SITE.end-.04, 44)
    e = sill(x)
    for (y0, z0), (y1, z1), tone in (((-.010, -.004), (-.030, .012), "Trim"), ((-.030, .012), (-.056, .008), "Trim"), ((-.056, .008), (-.062, -.030), "Trim")):
        a, b = np.column_stack((x, e[:, 0]+y0, e[:, 1]+z0)), np.column_stack((x, e[:, 0]+y1, e[:, 1]+z1))
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat(tone, t, np.tile((0., -.5, 1.), (len(t), 1)))
    for at in () if NEST == "folded" else (1.02,) if DRESS else (1.02, 2.35):       # (the fore one would come up through the cover)
        q = sill(np.array(at))
        m.box((at, q[0]-.050, q[1]-.004), (.11, .026, .034), "Steel", .006, .003)
        m.box((at+.012, q[0]-.066, q[1]-.012), (.040, .014, .020), "Wine", .004, .002)
    # Side console, its lid of quarter-turn panels, and its flank down to the floor.
    c0, c1, inner, outer, top = .50, 1.98, .372, .705, .585
    if NEST == "moulded":        # (its shell has a round edge there: the core keeps behind it)
        m.box(((c0+c1)/2., (inner+outer)/2.+.02, top-.065), (c1-c0, outer-inner-.05, .100), "Dark")
    else:
        m.box(((c0+c1)/2., (inner+outer)/2., top-.045), (c1-c0, outer-inner, .090), "Trim", .0, .006)
    m.box(((c0+c1)/2., inner+.020, (top+FLOOR)/2.-.04), (c1-c0, .040, top-FLOOR-.08), "Dark", .0, .0)
    if not NEST:
        _flank(m, c0, c1, inner, top)
    # Floor with a runner of grip plate, heel plates before the pedals.
    m.box((1.55, .33, FLOOR-.02), (2.10, .66, .04), "Dark")
    for x0 in np.linspace(.66, 2.42, 12):
        m.box((x0, .19, FLOOR+.002), (.10, .30, .006), "Trim", .010, .002)
    if not NEST:
        # Pedal: arm, plate with grip bars, toe strap.
        ped = np.array((2.30, .150, .175))
        lean = np.array([norm((.42, 0., .90)), Y, norm((-.90, 0., .42))])
        m.box(ped, (.215, .105, .016), "Graphite", .016, .005, lean)
        for k in np.linspace(-.08, .08, 6):
            m.box(ped+lean[0]*k+lean[2]*.011, (.012, .088, .008), "Steel", .0, .002, lean)
        m.beam(ped-lean[2]*.01+lean[0]*.06, ped+np.array((.16, 0., .14)), .030, .022, "Steel")
    m.box((2.52, .33, .24), (.03, .66, .60), "Dark")
    # The foot well is closed: past the ends of the panel over the knees, and between the displays, one saw into the nose.
    x = np.linspace(1.90, 2.62, 10)
    foot = _liner(x, np.ones_like(x))
    a, b = foot+Z*.03, np.column_stack((x, foot[:, 1], np.full_like(x, FLOOR-.01)))
    t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
    skin.flat("Dark", t, np.tile(-Y, (len(t), 1)))
    top = _shelf(np.array(2.50), np.linspace(0., .74, 9))-Z*.024
    low = top*(1., 1., 0.)+Z*(FLOOR-.01)
    t = np.concatenate([np.stack((top[:-1], top[1:], low[1:]), 1), np.stack((top[:-1], low[1:], low[:-1]), 1)])
    skin.flat("Dark", t, np.tile(-X, (len(t), 1)))


def rear(skin, m):
    """Behind the head: a padded bulkhead under the hoop, belts' reel, air hose, two lamps. Both halves."""
    s = np.linspace(3., 5., 15)
    b = SITE.hoop(s)
    b[-1, 1] = 0.
    b[:, 2] = np.minimum(b[:, 2], SITE.wall)
    low = b.copy()
    low[:, 2] = .50
    x = np.array((.0, 0., 0.))
    for side in (1., -1.):
        a, c = b*(1., side, 1.), low*(1., side, 1.)
        t = np.concatenate([np.stack((a[:-1], a[1:], c[1:]), 1), np.stack((a[:-1], c[1:], c[:-1]), 1)])
        skin.flat("Trim", t+x, np.tile(X, (len(t), 1)))
        if not NEST:
            m.box((.445, side*.52, .82), (.030, .34, .42), "Pad", .05, .012)
            m.box((.455, side*.52, 1.13), (.020, .20, .09), "Trim", .012, .004)
            for k in range(5):
                m.box((.468, side*(.46+.03*k), 1.13), (.006, .010, .064), "Seal")
            m.box((.452, side*.33, 1.34), (.024, .080, .030), "Lamp", .006, .003)
            m.beam((.47, side*.300, .10), (.47, side*.300, 1.40), .034, .046, "Graphite", (1., 0., 0.), .008)
    m.box((.43, 0., .28), (.04, 1.40, .62), "Dark")
    m.tube([(.50, -.60, .60), (.60, -.60, .90), (.60, -.46, 1.06), (.52, -.36, 1.12)], .020, "Seal", .07, 12)
    for k in range(14):
        t = k/13.
        m.lathe((.60, -.60, .66+.17*t), Z, ((0., .0235), (.005, .0235)), "Carbon", 12)


def _large(m, c, basis, w, h, side):
    """The larger display: a narrow frame, and below it one row with the seven keys between its two knobs."""
    right, up, out = basis
    m.box(c-out*.026, (w+.014, h+.014, .040), "Graphite", .008, .004, basis)
    m.box(c-out*.0045, (w+.002, h+.002, .003), "Seal", 0., 0., basis)
    for b in (-1., 1.):
        m.box(c+up*b*(h/2.+.0040), (w+.016, .0080, .014), "Carbon", .002, .002, basis)
        m.box(c+right*b*(w/2.+.0040), (.0080, h+.002, .014), "Carbon", .002, .002, basis)
    low = c-up*(h/2.+.0205)
    m.box(low-out*.006, (w+.012, .0235, .012), "Trim", .005, .002, basis)
    for k in range(7):
        m.box(low+right*(k-3)*.0285+out*.0022, (.0205, .0115, .005), "Key", .002, .0012, basis)
        m.box(low+right*(k-3)*.0285+out*.0048, (.0085, .0012, .0006), "Ink", 0., 0., basis)
    for a, label in ((-side, "BRT"), (side, "PAGE")):
        p = low+right*a*(w/2.-.0100)
        m.lathe(p, out, ((0., .0100), (.003, .0100), (.0045, .0088), (.0135, .0080), (.0150, .0066), (.0150, 0.)), "Carbon", 24)
        m.box(p+out*.0152+up*.0040, (.0013, .0060, .001), "Ink", 0., 0., basis)
        engrave(m, label, p-right*a*.0215-up*.0022+out*.0004, right, up, .0046, "Ink")


def displays(m):
    """One housing for both screens: a thin frame round each glass, keys under it, the engine panel between them."""
    for side in (1., -1.):
        _, right, up, out = screen(side)
        basis = np.array([right, up, out])
        c, w, h = pane(side)
        if NEST:
            _large(m, c, basis, w, h, side)
            continue
        # Back of the display and its frame. The live picture stands 1 mm in front of the back.
        m.box(c-out*.026, (w+.030, h+.034, .040), "Graphite", .012, .004, basis)
        m.box(c-out*.0045, (w+.002, h+.002, .003), "Seal", 0., 0., basis)
        for a, b, size in ((0., h/2.+.0075, (w+.026, .013)), (0., -h/2.-.0085, (w+.026, .015))):
            m.box(c+right*a+up*b, (*size, .014), "Carbon", .003, .003, basis)
        for a in (-1., 1.):
            m.box(c+right*a*(w/2.+.0070), (.012, h+.004, .014), "Carbon", .003, .003, basis)
            for b in (-1., 1.):
                m.keeper(c+right*a*(w/2.+.007)+up*b*(h/2.+.0075)+out*.0075, out, .0032)
        for k in range(7):
            p = c+right*(k-3)*.034-up*(h/2.+.0085)+out*.0085
            m.box(p, (.019, .0075, .005), "Key", .0015, .0012, basis)
        # Knobs on the outer edge: brightness, page.
        edge = -side
        for b, label in ((.045, "BRT"), (-.040, "PAGE")):
            p = c+right*edge*(w/2.+.033)+up*b-out*.004
            m.box(p-out*.010, (.040, .074, .016), "Trim", .006, .003, basis)
            m.lathe(p-out*.002, out, ((0., .0135), (.004, .0135), (.006, .0115), (.016, .0105), (.018, .0085), (.018, 0.)), "Carbon", 24)
            m.box(p+out*.0165+up*.005, (.0015, .008, .001), "Ink", 0., 0., basis)
            engrave(m, label, p-up*.026-out*.0012, right, up, .0052, "Ink")
    # Between them, square to the pilot: fire handle, two guarded switches, engine start.
    c = np.array((TO[0]+.012, 0., TO[2]-.004))
    out = norm(EYE-c)
    right = -Y
    up = np.cross(out, right)
    basis = np.array([right, up, out])
    m.box(c-out*.020, (.076, .232, .040), "Trim", .010, .004, basis)
    m.box(c+out*.0008, (.062, .214, .003), "Carbon", .006, .001, basis)
    m.box(c+up*.082+out*.010, (.044, .030, .018), "Wine", .005, .004, basis)
    for k in range(4):
        m.box(c+up*(.072+.0066*k)+out*.0195, (.034, .0022, .0014), "Ink" if k % 2 else "Seal", 0., 0., basis)
    engrave(m, "FIRE", c+up*.058+out*.0025, right, up, .0056, "Ink")
    for y0, label in ((-.017, "ENG 1"), (.017, "ENG 2")):
        toggle(m, c+right*y0+up*.026+out*.0024, right, up, out, label, True)
        toggle(m, c+right*y0-up*.026+out*.0024, right, up, out, "PUMP" if y0 < 0 else "FEED", False)
    p = c-up*.076+out*.002
    m.lathe(p, out, ((0., .017), (.004, .017), (.006, .015)), "Steel", 28)
    if NEST:        # (a thin lit ring round a dark key)
        m.lathe(p, out, ((.003, .0128), (.0080, .0124), (.0084, .0108)), "Lamp", 28)
        m.lathe(p, out, ((.003, .0106), (.0092, .0104), (.0100, .0092), (.0088, .0060), (.0084, 0.)), "Key", 28)
    else:
        m.lathe(p, out, ((.003, .0128), (.0085, .0122), (.0095, .0100), (.0095, 0.)), "Amber", 28)
    engrave(m, "START", c-up*.099+out*.0025, right, up, .0056, "Ink")


def knees(m):
    """Under the screens: a panel that falls away from the knees, a duct, a loom in clips, lamps for the feet."""
    n = norm((-.90, 0., -.34))
    up = np.cross(n, -Y)
    basis = np.array([-Y, up, n])
    c = np.array((2.035, 0., .765))
    m.box(c-n*.014, (1.10, .300, .020), "Dark", .02, .003, basis)
    for y, wide, tone in ((-.395, .27, "Trim"), (-.120, .25, "Graphite"), (.150, .25, "Graphite"), (.415, .25, "Trim")):
        q = c-basis[0]*y
        m.box(q, (wide, .250, .012), tone, .016, .004, basis)
        for a in (-1., 1.):
            for b in (-1., 1.):
                m.keeper(q+basis[0]*a*(wide/2.-.018)+up*b*.107+n*.0068, n, .0045)
    for side in (1., -1.):
        q = c+Y*side*.135
        for k in range(6):
            m.box(q+up*(.055-.020*k)+n*.008, (.150, .007, .010), "Seal", 0., .0015, basis)
        q = c+Y*side*.405
        m.box(q+up*.045+n*.008, (.130, .060, .006), "Carbon", .006, .0015, basis)
        for k in range(4):
            m.box(q+basis[0]*(-.045+.030*k)+up*.045+n*.0125, (.013, .030, .004), "Key", .002, .001, basis)
            m.box(q+basis[0]*(-.045+.030*k)+up*.020+n*.0118, (.008, .0014, .0008), "Ink", 0., 0., basis)
        m.tube([(2.02, side*.30, .625), (2.10, side*.30, .575), (2.24, side*.32, .52), (2.50, side*.32, .50)], .016, "Carbon", .06, 12)
        m.tube([(2.02, side*.345, .625), (2.12, side*.345, .580), (2.26, side*.36, .50), (2.50, side*.37, .44)], .009, "Wine", .06, 10)
        m.box((2.04, side*.16, .606), (.028, .150, .012), "Graphite", .004, .002)
        m.box((2.04, side*.16, .5985), (.016, .130, .003), "Lamp")
        # Footwell lamps, low on both flanks, shining on the pedals and not at the eye.
        if not NEST:
            m.box((2.20, side*.358, .300), (.200, .010, .020), "Graphite", .003, .002)
            m.box((2.20, side*.3515, .297), (.180, .004, .010), "Lamp")


def toggle(m, p, right, up, out, label, guard, on=True):
    """A small metal lever on its collar, with its name beneath, and a hinged guard where a slip would be costly."""
    m.lathe(p, out, ((0., .0058), (.002, .0058), (.0032, .0044)), "Steel", 12)
    way = norm(out+up*(.42 if on else -.42))
    m.lathe(p+out*.002, way, ((0., .0019), (.013, .0025), (.0165, .0027), (.0180, .0016), (.0180, 0.)), "Steel", 10)
    if guard:
        basis = np.array([right, up, out])
        for a in (-1., 1.):
            m.box(p+right*a*.0088+out*.007, (.0016, .025, .014), "Wine", 0., .0005, basis)
        m.box(p+up*.0135+out*.0125, (.0190, .0060, .0030), "Wine", 0., .0006, basis)
    engrave(m, label, p-up*.0175+out*.0002, right, up, .0048, "Ink")


def knob(m, p, right, up, out, label, turn=.4, r=.013):
    m.lathe(p, out, ((0., r*1.28), (.0025, r*1.28), (.004, r*1.1)), "Carbon", 24)
    m.lathe(p, out, ((.003, r), (.015, r*.88), (.017, r*.74), (.017, 0.)), "Graphite", 20)
    way = up*math.cos(turn)+right*math.sin(turn)
    side = np.cross(out, way)
    m.box(p+out*.0176+way*r*.36, (.0018, r*.66, .0012), "Ink", 0., 0., np.array([side, way, out]))
    for k in np.linspace(-2.3, 2.3, 7):
        q = up*math.cos(k)+right*math.sin(k)
        m.box(p+q*r*1.55+out*.0004, (.0010, .0032, .0006), "Ink", 0., 0., np.array([np.cross(out, q), q, out]))
    engrave(m, label, p-up*(r*1.28+.011)+out*.0002, right, up, .0050, "Ink")


def wing(side):
    """Centre, right, up and facing of the small panel outboard of a screen."""
    c = screen(side)[0]
    out = norm(EYE-(c+np.array((-.03, side*.245, -.012))))
    right = norm(np.cross(Z, out))
    return c+np.array((-.060, side*(.290 if NEST else .272), -.014)), right, np.cross(out, right), out


def wings(m):
    """Two small panels that turn towards the pilot outboard of the screens."""
    for side, rows, turned in zip((1., -1.), SITE.wings, SITE.knobs):
        c, right, up, out = wing(side)
        basis = np.array([right, up, out])
        m.box(c-out*.018, (.150, .165, .036), "Trim", .016, .005, basis)
        m.box(c+out*.0005, (.136, .150, .003), "Carbon", .012, .001, basis)
        for a in (-1., 1.):
            for b in (-1., 1.):
                m.keeper(c+right*a*.062+up*b*.069+out*.0022, out, .0032)
        for j, row in enumerate(rows):
            for i, label in enumerate(row):
                toggle(m, c+right*(i-1)*.042+up*(.048-.050*j)+out*.0022, right, up, out, label, label in ("MASTER ARM", "MISSILE", "CANOPY"), (i+j) % 3 != 2)
        for i, label in enumerate(turned):
            knob(m, c+right*(i-.5)*.058-up*.046+out*.0022, right, up, out, label, -.6+1.1*i, .0115)
        if DRESS:
            continue
        # The bracket down to the wall.
        m.beam(c-out*.03-up*.05, c-out*.09-up*.22+Y*side*.02, .06, .03, "Graphite", (1., 0., 0.), .006)


def consoles(m):
    """What lies on the side consoles behind stick and throttle: panels held by quarter-turn screws."""
    top = .5855
    for side, plates in zip((1., -1.), SITE.consoles):
        for x0, name, items in plates:
            c = np.array((x0, side*.535, top))
            right, up, out = -Y, X, Z
            basis = np.array([right, up, out])
            m.box(c+out*.002, (.250, .150, .008), "Carbon", .008, .002, basis)
            for a in (-1., 1.):
                for b in (-1., 1.):
                    m.keeper(c+right*a*.116+up*b*.066+out*.0065, out, .0038)
            engrave(m, name, c+up*.056+out*.0063, right, up, .0068, "Ink")
            n = len(items)
            for i, label in enumerate(items):
                p = c+right*(i-(n-1)/2.)*.070-up*.004+out*.006
                if n == 2:
                    knob(m, p, right, up, out, label, .9*i-.4, .017)
                else:
                    toggle(m, p, right, up, out, label, False, i != 1)


def _loop(centre, axis, wide, deep, n=16, power=2.6):
    x = norm(np.cross(Y if abs(axis[1]) < .9 else Z, axis))
    y = np.cross(axis, x)
    a = np.arange(n)*2.*math.pi/n
    c, s = np.cos(a), np.sin(a)
    return centre+np.outer(np.sign(c)*np.abs(c)**(2./power)*deep/2., x)+np.outer(np.sign(s)*np.abs(s)**(2./power)*wide/2., y)


def controls(skin, m):
    """Side stick to starboard, throttle to port, each on a short armrest."""
    if NEST:
        return      # (moulded ones, where the hands are)
    for side in (1., -1.):
        m.box((1.06, side*.535, .640), (.36, .105, .040), "Pad", .020, .012)
        m.box((1.06, side*.535, .605), (.32, .080, .036), "Graphite", .010, .004)
    # Stick: gaiter, column, grip shaped for the hand, hat switch, trigger.
    b = np.array((1.405, -.520, .590))
    way = norm((.10, .03, 1.))
    m.lathe(b, Z, ((0., .056), (.006, .056), (.010, .050), (.018, .043), (.022, .046), (.030, .036), (.034, .038), (.044, .026)), "Pad", 28)
    rows = [_loop(b+way*h+X*o, way, w, d) for h, o, w, d in ((.040, 0., .030, .030), (.062, 0., .036, .040), (.066, 0., .046, .054), (.088, .001, .040, .046), (.118, .002, .043, .050), (.150, .002, .041, .046), (.170, .004, .050, .052), (.196, .006, .054, .056), (.204, .006, .044, .046))]
    _tube(skin, rows, "Grip", cap=(-1,))
    head = b+way*.204+X*.006
    m.lathe(head+Y*.012, way, ((0., .009), (.004, .009), (.006, .0055), (.012, .0075), (.0145, .006), (.0145, 0.)), "Steel", 16)
    m.lathe(head-Y*.014-X*.006, way, ((0., .0065), (.005, .006), (.006, .004), (.006, 0.)), "Wine", 16)
    m.box(b+way*.150+X*.033, (.018, .012, .034), "Steel", .004, .003)
    if not SITE.flies:
        return
    # Throttle: a slotted quadrant, one broad lever with two halves.
    q = np.array((1.36, .520, .588))
    m.box(q+Z*.010, (.260, .120, .020), "Graphite", .012, .004)
    for y in (-.022, .022):
        m.box(q+Y*y+Z*.0205, (.210, .009, .002), "Seal")
    for k in range(9):
        m.box(q+X*(-.10+.025*k)+Y*.050+Z*.0206, (.0014, .010 if k % 4 else .017, .001), "Ink")
    engrave(m, "MAX", q+X*.112+Y*.030+Z*.0208, -Y, X, .0058, "Ink")
    engrave(m, "IDLE", q-X*.114+Y*.030+Z*.0208, -Y, X, .0058, "Ink")
    lean = norm((-.16, 0., 1.))
    for y in (-.022, .022):
        m.beam(q+Y*y+Z*.012, q+Y*y+lean*.095, .020, .009, "Steel", Y, .002)
        rows = [_loop(q+Y*(y+o)+lean*.108, Y, w, d) for o, w, d in ((-.021, .030, .040), (-.018, .040, .052), (.018, .040, .052), (.021, .030, .040))]
        _tube(skin, rows, "Grip", cap=(0, -1))
    m.box(q+lean*.108+X*.024-Y*.044, (.014, .010, .012), "Wine", .003, .002)


def build(site=SHRIKE):
    """(panelled skin, hardware)"""
    global SITE
    SITE = site
    skin, m = Skin(), Mesh()
    if not DRESS:
        shelf(skin)
    half, bits = Skin(), Mesh()
    tub(half, bits)
    skin.add(half).add(half.mirrored())
    for paint, tris in bits.groups.items():
        first = len(m.groups[paint])
        m.groups[paint] += tris+[tuple(np.asarray(t)*(1., -1., 1.))[::-1] for t in tris]
        for k in bits.round.get(paint, ()):
            m.round[paint] |= {first+k, first+len(tris)+k}
    if site.alone:
        rear(skin, m)
    displays(m)
    knees(m)
    wings(m)
    consoles(m)
    controls(skin, m)
    SITE = SHRIKE
    return skin, m
