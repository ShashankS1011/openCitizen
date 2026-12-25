"""The second Wyvern's dash: one low shelf from sill to sill that runs out under the front bow, a plain skirt, and two display frames.

The displays, the attitude ball, the switches and the pods beside them are live parts of the game and keep their places
(SpaceWyvernConsole.h, SecondTo and SecondScale: TO and SCALE below). The frames are one of these parts as well (`faceplate`), so they are
drawn at full size; the housings behind them and everything else here belong to the hull. Metres, +X forward, +Y port, +Z up.
"""
from __future__ import annotations

import math

import numpy as np

import wyvern2_hull as hull
from build_wyvern_refit import mfd_frame
from shrike_hull import strip
from shrike_skin import Skin, Surface, pchip, smooth
from wyvern_dash import FROM
from wyvern_helm import SWITCH_CENTRES_M, SWITCH_V_M
from wyvern_ink import engrave
from wyvern_refit_mesh import Mesh, disc, ring

X, Y, Z = np.eye(3)
# A little smaller, higher and further off than in the first ship: both displays and the keys under them stand whole in the view.
SCALE, TO = .74, np.array((7.45, 0., 1.07))
LIP, END = 7.66, 8.944            # the pilot's edge of the shelf, and its far edge: under the front bow
KNEE, FOOT = (.10, .60), (.42, .02)
_S = np.linspace(0., 4.9999, 161)
_CUTS = np.linspace(LIP-.02, END+.01, 34)


def _outline(x):
    """Half-width and height of the hull from the widest point up, seen from inside."""
    c = hull.HULL_AT.section(np.full_like(_S, x), _S)[1]
    k = int(np.argmax(c[:, 0]))
    return c[k:, 0], c[k:, 1]


# How far out the shelf goes, and what the bow leaves above it, on a grid of its own (the hull's section is slow to ask for).
_WALL = np.array([(1.020, .955), (.945, .905), (.900, .860), (.855, .805), (.800, .765)])
_WALL_X = np.array((7.66, 7.90, 8.25, 8.65, 8.95))


def _wall(x):
    return pchip(_WALL_X, _WALL[:, 1], x)


_WIDE = np.array([np.interp(float(_wall(np.array(x))), *_outline(x)[::-1])-.030 for x in _CUTS])
_V = np.linspace(0., 1., 41)
_BOW = np.array([np.interp(_V*w, *(q[::-1] for q in _outline(x))) for x, w in zip(_CUTS[-1:], _WIDE[-1:])])[0]-.040


def _top(x, v):
    """The shelf: level ahead of the pilot, falling to the sills; its far edge takes the curve of the bow."""
    x, v = np.broadcast_arrays(np.asarray(x, float), np.asarray(v, float))
    wide, wall = np.interp(x, _CUTS, _WIDE), _wall(x)
    mid = pchip([7.64, 7.76, 8.10, 8.50, 8.96], [.866, .880, .882, .890, .945], x)
    k = smooth(np.abs(v), .55, .99)
    low = mid*(1.-k)+wall*k
    t = smooth(x, 8.10, END)
    # One soft fold where the cover turns down towards the glass, bowed like the nose outside and running out before the sills.
    fold = .017*np.exp(-((x-8.30+.20*v*v)/.050)**2)*(1.-smooth(np.abs(v), .62, .90))
    return np.stack((x, v*wide, low*(1.-t)+np.maximum(np.interp(np.abs(v), _V, _BOW), wall-.02)*t+fold), -1)


def shelf():
    skin, at = Skin(), Surface(_top, (.08, .10), side=1.)
    xs, vs = np.linspace(LIP+.012, END, 96), np.linspace(-1., 1., 73)
    # One piece of matt cloth over all of it: nothing here may shine into the glass or ask to be looked at.
    at.grid(skin, "Shade", xs, vs, 0.)
    at.lining(skin, np.linspace(LIP+.012, END, 40), np.linspace(-1., 1., 49), .018, "Carbon")
    # Warm air for the glass comes out of one long slot along its foot.
    for s in (-1., 1.):
        strip(at, skin, (8.74, s*.06), (8.70, s*.80), .034, "Slate", .0030)
        strip(at, skin, (8.74, s*.07), (8.70, s*.79), .018, "Seal", .0034)
    # A soft roll along the pilot's edge.
    v = np.linspace(-.995, .995, 57)
    p = _top(np.full_like(v, LIP+.022), v)
    roll = [p+np.array((dx, 0., dz)) for dx, dz in ((.004, .001), (-.010, .004), (-.024, .000), (-.034, -.012), (-.036, -.026), (-.026, -.040), (.030, -.044))]
    for a, b, face in zip(roll[:-1], roll[1:], ((0., 0., 1.), (-.4, 0., 1.), (-1., 0., .8), (-1., 0., 0.), (-1., 0., -.6), (0., 0., -1.))):
        t = np.concatenate([np.stack((a[:-1], a[1:], b[1:]), 1), np.stack((a[:-1], b[1:], b[:-1]), 1)])
        skin.flat("Shade", t, np.tile(np.asarray(face)/np.linalg.norm(face), (len(t), 1)))
    return skin


def _apron(t, v):
    """From under the lip (0) to the knee (1) and the deck (2)."""
    t, v = np.broadcast_arrays(np.asarray(t, float), np.asarray(v, float))
    lip = _top(np.full(t.shape, LIP+.03), v)
    a, b = np.clip(t, 0., 1.), np.clip(t-1., 0., 1.)
    x = lip[..., 0]+KNEE[0]*a+(FOOT[0]-KNEE[0])*b
    z = (lip[..., 2]-.030)*(1.-a)+KNEE[1]*a+(FOOT[1]-KNEE[1])*b
    # (Further down the hull is narrower than at the sill.)
    return np.stack((x, lip[..., 1]*(1.-.10*b), z), -1)


def skirt():
    skin = Skin()
    low = Surface(_apron, (.25, .10), side=1.)
    n = low.frame(np.array(((.5, .3),)))[1][0]
    if n[0] > 0.:
        low.side = -1.
    vs = np.linspace(-.995, .995, 41)
    low.grid(skin, "Seal", np.linspace(0., 2., 13), vs, .008)
    for v0, v1 in ((-.99, -.62), (-.62, -.24), (-.24, .24), (.24, .62), (.62, .99)):
        low.panel(skin, [(.10, v0), (.99, v0), (.99, v1), (.10, v1)], "Cover" if abs(v0+v1) > .1 else "Slate", gap=.006, edge=.006)
        low.panel(skin, [(1.01, v0), (1.97, v0), (1.97, v1), (1.01, v1)], "Carbon", gap=.004, edge=.004)
    for v0, v1 in ((-.95, -.40), (.40, .95)):       # (light for the pedals, hidden under the lip)
        strip(low, skin, (.055, v0), (.055, v1), .007, "Lamp", .0020)
    return skin


# The frames: one plate around the glass and the row of switches below it.
WIDE, HIGH, MIDDLE = .392, .366, -.0555
CUT = .013

# The armoured ship has larger glass. (build_wyvern3.py switches this on. SpaceWyvernHelm.h: Glass has the same numbers.) Its inner and its upper
# edge stay beside the ball and under the brow: so its centre lies further out and lower, and the row of switches goes with it. The two pods make room.
LARGE = False
OUT, DOWN, POD = .024, .0275, .060
GLASS, SMALL = (.424, .275), (.340, .220)


def screen(s):
    """mfd_frame of the glass that is fitted."""
    p, r, u, f = mfd_frame(s)
    return (p-r*s*OUT-u*DOWN, r, u, f) if LARGE else (p, r, u, f)


def bounds():
    """The frame round glass and switches, from the centre of the glass: towards the middle, outwards, down, up."""
    return (.220, .232, -.226, .155) if LARGE else (WIDE/2., WIDE/2., MIDDLE-HIGH/2., MIDDLE+HIGH/2.)


def _loop(frame, w, wide, high, v, cut, h=0.):
    p, r, u, f = frame
    return ring(p+h*r+v*u+w*f, r, u, wide, high, cut)


def fitted(m):
    """The same mesh, standing where the console stands."""
    out = Mesh()
    for paint, faces in m.groups.items():
        out.groups[paint] = [tuple((np.asarray(f, dtype=float)-FROM)*SCALE+TO) for f in faces]
    return out


def housing():
    """What stands behind the two frames: a plain case each, and the stand they share."""
    m = Mesh()
    for s in (-1., 1.):
        f = mfd_frame(s)
        m.loft([_loop(f, -.150, .270, .250, MIDDLE+.010, .030), _loop(f, -.060, WIDE-.030, HIGH-.030, MIDDLE, .020), _loop(f, -.030, WIDE-.008, HIGH-.008, MIDDLE, CUT),
                _loop(f, -.0035, WIDE-.008, HIGH-.008, MIDDLE, CUT)], "Carbon")
        # An arm from the case to the stand under the shelf.
        p = f[0]+MIDDLE*f[2]-.12*f[3]
        m.beam(p, (7.72, s*.13, .86), .11, .09, "Carbon", cut=.016)
    m.beam((7.74, 0., .78), (7.84, 0., -.32), .34, .11, "Carbon", X, .024)
    return m


def frames():
    """The live part: the frame, its sockets, and the small legends on them."""
    m = Mesh()
    for s in (-1., 1.):
        frame = p, r, u, f = screen(s)
        near, far, low, up_ = bounds()
        WIDE, HIGH, MIDDLE, h = near+far, up_-low, (up_+low)/2., -s*(far-near)/2.
        glass = np.array(GLASS if LARGE else SMALL)
        basis = np.array((r, u, f))
        at = lambda h, v, d: p+s*h*r+v*u+d*f
        box = lambda c, size, paint, cut=.002, edge=.0008: m.box(c, size, paint, cut, edge, basis)
        m.sleeve([_loop(frame, -.028, WIDE, HIGH, MIDDLE, CUT, h), _loop(frame, .0015, WIDE, HIGH, MIDDLE, CUT, h), _loop(frame, .0065, WIDE-.009, HIGH-.009, MIDDLE, CUT-.002, h)],
                 [_loop(frame, -.028, *(glass+.002), 0., .0020), _loop(frame, .0010, *(glass+.002), 0., .0020), _loop(frame, .0065, *(glass+(.008 if LARGE else .010)), 0., .0030)], "Slate", "Seal")      # (a tone above the cover, or the frames sink into it)
        v = SWITCH_V_M
        if not LARGE:
            box(at(0., -.128, .0066), (.330, .0014, .0004), "Seal", .0001, .0001)
        for index, label, lamp in ((0, "START" if s > 0 else "GEAR", "Drive" if s > 0 else "Stbd"), (2, "ASSIST" if s > 0 else "RAMP", "Lock" if s > 0 else "Amber")):
            h = SWITCH_CENTRES_M[index]
            box(at(h, v, .0060), (.0750, .0380, .0040), "Seal", .0080, .0010)
            engrave(m, label, at(h, v+.0275, .0068), r, u, .0062, "Stone", 13., .24)
            box(at(h, v-.0270, .0068), (.0220, .0030, .0010), lamp, .0008, .0003)
            if index == 0 and s > 0:        # (the starter alone has a guard)
                for side in (-1., 1.):
                    box(at(h+side*.0405, v, .0105), (.0034, .0380, .0100), "Ember", .0012, .0012)
        h = SWITCH_CENTRES_M[1]
        circle = lambda d, radius: disc(at(h, v, d), f, radius, 48)
        m.loft([circle(.0040, .0285), circle(.0078, .0285), circle(.0084, .0278)], "Seal")
        count = 10 if s > 0 else 3
        for i, angle in enumerate(np.linspace(-120., 120., count)):
            way = u*math.cos(math.radians(angle))+r*math.sin(math.radians(angle))
            c = at(h, v, .0067)
            m.beam(c+.0315*way, c+(.0365 if i in (0, count-1) or s < 0 else .0345)*way, .0014, .0006, "Ember" if s > 0 and i == count-1 else "Stone", f)
        engrave(m, "LIMIT" if s > 0 else "CABIN", at(h, v-.0400, .0068), r, u, .0050, "Stone", 13., .24)
    return _faced(m)


def _faced(mesh):
    skin = Skin()
    for paint, faces in mesh.groups.items():
        t = np.array([np.asarray(q, float) for q in faces])
        n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
        long = np.linalg.norm(n, axis=1)
        ok = long > 1.e-12
        skin.flat(paint, t[ok], n[ok]/long[ok, None])
    return skin


def kerbs():
    """A low kerb on each side of the deck, where a housing of the outer skin comes up through it, open to the pilot's eye."""
    m = Mesh()
    for s in (-1., 1.):
        m.box((7.83, s*1.31, .032), (.56, .20, .084), "Carbon", .010, .004)
    return m


def build():
    """Everything of the dash that belongs to the hull."""
    return shelf().add(skirt()).add(_faced(fitted(housing()))).add(_faced(kerbs()))


# The other live parts of the console. What moves on them, or is lit by the game, stays where it was; the first ship's vent boxes,
# map tray, coiled lead and builder's plate do not come along.

def brow():
    """A flush strip of four warnings and the scale of the canopy's filter above each display."""
    m = Mesh()
    for s in (-1., 1.):
        p, r, u, f = mfd_frame(s)
        basis = np.array((r, u, f))
        at = lambda h, v, d: p+s*h*r+v*u+d*f
        box = lambda h, d, size, paint, cut=.0003, edge=.0001: m.box(at(h, .1196, d), size, paint, cut, edge, basis)
        box(-.024 if LARGE else 0., .0060, (.384 if LARGE else .336, .0105, .0022), "Seal", .0030, .0004)
        for i, (word, paint) in enumerate((("HOLD", "Lock"), ("TERR", "Port")) if s > 0 else (("GEAR", "Stbd"), ("HEAT", "Amber"))):
            if LARGE:      # (the word is always there to read, the bar beneath it is what lights)
                engrave(m, word, at(.046+i*.079, .1206, .0072), r, u, .0054, "Stone", 14., .26)
                m.box(at(.046+i*.079, .1158, .0073), (.0240, .0016, .0006), paint, .0004, .0002, basis)
                continue
            engrave(m, word, at(.046+i*.079, .1196, .0072), r, u, .0056, paint, 14., .26)
        for i in range(0, 21, 2):
            box(-.015-i*.00695, .0073, (.0007, .0044 if i % 10 == 0 else .0022, .0004), "Stone", .0001, .0001)
    return _faced(m)


def bridge():
    """The two pointers over the attitude ball run along one dark strip."""
    from wyvern_bridge import CENTRE, HOME, NORMAL, RIGHT, SCALE, TOP, TRAVEL
    m = Mesh()
    at = lambda x, z, d: CENTRE+RIGHT*x+TOP*z+NORMAL*d
    outline = [(-.106, -.008), (-.090, .013), (.090, .013), (.106, -.008), (.096, -.013), (-.096, -.013)]
    for d, k, deep, paint, edge in ((.0180, 1.05, .055, "Graphite", .0030), (.0222, 1., .004, "Seal", .0006)):
        m.plate([at(u*k, v*k, d) for u, v in outline], NORMAL, deep, paint, edge)
    for s in (-1., 1.):
        for i in range(0, 11, 5):
            m.box(at(s*(HOME+i*TRAVEL*.1), .0080, .0226), (.0010, .0050, .0006), "Cool", .0001, .0001, SCALE)
        m.box(at(s*.0830, 0., .0226), (.0030, .0110, .0006), "Lock" if s < 0 else "Amber", .0006, .0001, SCALE)
        # The arms that carry it, down behind the displays.
        m.beam(at(.080*s, -.004, -.004), np.array((7.760, -s*.205, 1.060)), .030, .030, "Graphite", X, .006)
    return _faced(m)


def eyebrow():
    """The two pods beside the displays: the canopy's filter and its heater."""
    from build_wyvern_shade import DASH_DEPTH, DASH_UP, DASH_WIDTH, _sun
    m = Mesh()
    for s in (-1., 1.):
        p, r, u, f = mfd_frame(s)
        axis = np.array((r, u, f))
        c = p-r*s*(DASH_WIDTH+(POD if LARGE else 0.))+u*DASH_UP+f*DASH_DEPTH
        at = lambda x, y, d: c+r*x*s+u*y+f*d
        pad = lambda x, y, d, w, h, b, paint, cut=.004, edge=.001: m.box(at(x, y, d), (w, h, b), paint, cut, edge, axis)
        pad(.030, .000, -.040, .085, .050, .030, "Carbon", .010, .003)
        pad(.000, -.007, -.015, .074, .092, .030, "Slate", .012, .0025)
        if s > 0:
            m.loft([disc(at(0., 0., d), f, k, 40) for d, k in ((-.002, .0240), (.0010, .0240), (.0016, .0232))], "Seal")
            engrave(m, "A", at(0., .0300, .0006), r, u, .0056, "Lamp", 14.)
            _sun(m, at(.0305, .001, .0006), r, u, f, .0042, "Lamp")
            m.sleeve([disc(at(-.0305, .001, d), f, .0032, 14) for d in (.0002, .0010)], [disc(at(-.0305, .001, d), f, .0022, 14) for d in (.0002, .0010)], "Lamp")
        else:
            pad(0., 0., .0004, .060, .048, .0040, "Seal", .009, .0008)
        engrave(m, "TINT" if s > 0 else "HEAT", at(0., -.0390, .0006), r, u, .0062, "Lamp", 13., .26)
    return _faced(m)


LIVE = {"faceplate": frames, "brow": brow, "bridge": bridge, "eyebrow": eyebrow}
