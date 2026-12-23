"""The outside of the Sovereign: a wide low vault with the bridge grown out of its starboard bow. NumPy only, metres, +X forward, +Y port, +Z up.

Aurelian's yard: warm pearl over dark bronze, one thin line of polished bronze along the rim. The vault is one arch from
stern to bow; the bridge is a second, narrower arch that leaves it without a step and ends in a blunt nose. Under the
overhang a dark keel with the engine room and a long pontoon on either side for the legs. The main bow is one wide bay, open
ahead, out of which two salvage arms fold: that is why the bridge stands aside.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from .halcyon_hull import _band, _leg, _ring, canopy_frame as frame_of, canopy_glass as glass_of, doorway
    from .kestrel_hull import _belly, _radiator
    from .ship_lines import Body, loop, nozzle, plate
    from .shrike_hull import _round, _tube, port, skin_box, strip
    from .shrike_skin import Skin
except ImportError:
    from halcyon_hull import _band, _leg, _ring, canopy_frame as frame_of, canopy_glass as glass_of, doorway
    from kestrel_hull import _belly, _radiator
    from ship_lines import Body, loop, nozzle, plate
    from shrike_hull import _round, _tube, port, skin_box, strip
    from shrike_skin import Skin

X, Y, Z = np.eye(3)
OFF = -5.60                         # the middle line of the bridge
GLASS = (15.70, 22.05)
FRAMES = (15.74, 18.66, 22.01)
MAIN = (-23.45, (11.65, 5.25), 1.68, 1.68)
AUX = (-22.35, (1.65, 4.85), .60, .60)
DORSAL, BOW_GUN = (-5.8, .55, 8.98), (12.40, 5.10, 6.86)      # (the second one further aft than on the first hull, where the shell carries it)
GEAR = ((7.80, 5.80), (-11.20, 6.30))
DOOR_BRIDGE = 10.10                 # x of the bulkhead behind the bridge
LOBBY, SIDE = (10.50, 12.30), 3.00  # between that door and the bridge: x, and how far from the middle of the bridge it begins
STERN, DOOR = -15.62, (2.30, -.02, 2.86)
BAY = (2.20, 2.98), (2.15, .80), 13.40      # middle (y, z), half its width and height, and x of its back wall
ARMS = ((3.25, "claw"), (1.15, "cutter"))
TIP = (21.20, 2.44)                 # x and z of the ends of the salvage arms
GUNS, GUN_Z, MUZZLE = (4.52, -.12), 3.98, 17.84      # y of the two fixed guns, on either side of the bay


def table(rows, top):
    """Rows of x, belly edge, chine and shoulder, with the arch over them: all that a vaulted body needs."""
    at = lambda x: float(np.interp(x, *zip(*top)))
    return [(*r, r[5]*.5, r[6]+(at(r[0])-r[6])*.88, at(r[0])) for r in rows]


def vault(rows, top, **kw):
    return Body(table(rows, top), broken=(0., .20, .018, .0, .46, .50), arch=top, over=((-60., -59.), (59., 60.)), step=(.20, .125), curve=(.84, .92), **kw)


SHELL = vault([
    (-19.60, 7.30, 3.44, 9.80, 4.50, 9.36, 5.02),
    (-17.50, 7.90, 3.20, 10.80, 4.38, 10.36, 4.92),
    (-14.00, 8.10, 3.04, 11.35, 4.26, 10.90, 4.82),
    (-9.00, 8.40, 2.94, 11.62, 4.14, 11.16, 4.72),
    (-3.00, 8.40, 2.88, 11.55, 4.02, 11.08, 4.62),
    (+3.00, 8.10, 2.82, 11.05, 3.90, 10.58, 4.50),
    (+8.00, 7.50, 2.68, 10.10, 3.76, 9.62, 4.34),
    (+12.00, 6.60, 2.36, 8.95, 3.60, 8.46, 4.16),
    (+14.60, 5.80, 2.04, 7.90, 3.48, 7.42, 4.00),
    (+16.20, 5.20, 1.92, 6.95, 3.42, 6.52, 3.90),
    (+17.10, 4.80, 1.92, 6.25, 3.38, 5.86, 3.84),
    (+17.50, 4.60, 1.98, 5.80, 3.36, 5.44, 3.80)],
    ((-19.6, 7.05), (-17.5, 7.70), (-14.0, 8.36), (-9.0, 8.76), (-3.0, 8.86), (3.0, 8.52), (8.0, 7.86), (12.0, 6.90), (14.6, 6.00), (16.2, 5.24), (17.1, 4.68), (17.5, 4.38)))
# The bridge, about its own middle line.
POD = vault([
    (+4.60, 2.50, 2.94, 4.00, 3.84, 3.80, 4.84),
    (+9.00, 3.30, 2.66, 4.86, 3.70, 4.62, 4.70),
    (+12.00, 3.50, 2.44, 5.15, 3.52, 4.82, 4.56),
    (+15.00, 3.45, 2.22, 4.95, 3.34, 4.52, 4.40),
    (+17.50, 3.25, 2.06, 4.55, 3.20, 4.06, 4.26),
    (+19.50, 2.98, 1.94, 4.05, 3.06, 3.58, 4.10),
    (+21.20, 2.66, 1.90, 3.52, 2.94, 3.08, 3.86),
    (+22.30, 2.36, 1.98, 3.06, 2.84, 2.68, 3.58),
    (+23.00, 2.04, 2.16, 2.62, 2.76, 2.30, 3.30),
    (+23.30, 1.80, 2.34, 2.34, 2.72, 2.06, 3.12)],
    ((4.6, 6.10), (9.0, 6.56), (12.0, 6.62), (15.0, 6.44), (17.5, 6.14), (19.5, 5.62), (20.6, 5.12), (21.4, 4.64), (22.1, 4.15), (22.6, 3.76), (23.0, 3.42), (23.3, 3.14)))
KEEL = Body([
    (STERN, 4.30, -.52, 5.20, .10, 5.45, 3.18, 3.20, 3.26, 3.28),
    (-11.00, 4.40, -1.22, 5.50, -.06, 5.75, 3.12, 3.40, 3.22, 3.25),
    (-3.00, 4.40, -1.66, 5.50, -.16, 5.75, 2.90, 3.40, 3.14, 3.18),
    (+3.00, 4.30, -1.58, 5.40, -.10, 5.65, 2.70, 3.40, 3.14, 3.18),
    (+8.00, 3.80, -1.06, 4.90, .20, 5.15, 2.66, 3.20, 3.00, 3.04),
    (+12.00, 2.90, -.10, 3.90, .95, 4.20, 2.44, 2.60, 2.56, 2.60),
    (+14.60, 1.90, .84, 2.80, 1.48, 3.00, 1.98, 1.90, 2.03, 2.05),
    (+16.20, 1.10, 1.42, 1.70, 1.66, 1.80, 1.84, 1.10, 1.90, 1.92)], broken=(0., .20, .05, .10, .10, .22), step=(.20, .125))
PONTOON = Body([
    (-17.40, .30, 2.36, .50, 2.66, .44, 3.10, .24, 3.44, 3.46),
    (-15.80, .70, 1.14, .96, 1.70, .84, 2.56, .46, 3.18, 3.22),
    (-14.00, .94, .10, 1.24, .78, 1.06, 2.02, .60, 2.80, 2.84),
    (-11.20, 1.10, -.34, 1.42, .40, 1.22, 2.02, .70, 2.88, 2.92),
    (-2.00, 1.12, -.52, 1.46, .28, 1.24, 2.02, .70, 2.88, 2.92),
    (+7.80, 1.10, -.34, 1.42, .40, 1.22, 2.02, .70, 2.88, 2.92),
    (+10.40, .92, .14, 1.22, .80, 1.04, 1.98, .58, 2.76, 2.80),
    (+12.20, .62, .96, .86, 1.46, .74, 2.10, .40, 2.62, 2.66),
    (+13.80, .26, 1.86, .42, 2.08, .36, 2.34, .20, 2.60, 2.62)], ((-18., 6.30), (-9.0, 6.30), (5.6, 5.80), (14., 5.40)), broken=(0., .34, .06, .24, .30, .34), step=(.16, .10))
ION = Body([
    (-21.70, 1.12, 3.52, 2.02, 5.05, 1.62, 6.62, .80, 7.06, 7.10),
    (-20.00, 1.22, 3.22, 2.26, 5.05, 1.80, 6.84, .90, 7.38, 7.42),
    (-17.50, 1.26, 3.10, 2.34, 5.00, 1.86, 6.90, .94, 7.46, 7.51),
    (-13.50, 1.20, 3.22, 2.20, 4.92, 1.76, 6.70, .88, 7.24, 7.28),
    (-9.50, 1.00, 3.66, 1.86, 4.84, 1.50, 6.24, .74, 6.70, 6.73),
    (-5.50, .72, 4.14, 1.36, 4.86, 1.08, 5.76, .54, 6.08, 6.10),
    (-1.50, .42, 4.50, .80, 4.90, .64, 5.40, .32, 5.60, 5.62)], ((-30., 11.65), (-15., 11.65), (-9.5, 11.10), (-5.5, 10.62), (-1.5, 9.80)), broken=(0., .34, .22, .30, .30, .34), step=(.18, .125))
# Between the bridge and the bay: it fills the corner, so that the bridge grows out of the shell on that side too. (About a line of its own.)
WEB_OFF = -2.35
WEB_END = 21.66


def _web_form():
    rows = [(+14.00, 2.70, 2.16, 3.60, 3.50, 3.24, 4.00), (+16.00, 2.36, 1.98, 3.10, 3.42, 2.78, 3.88), (+17.30, 1.90, 1.96, 2.52, 3.36, 2.22, 3.78), (+18.40, 1.20, 1.98, 1.88, 3.26, 1.62, 3.68)]
    top = [(14.0, 4.90), (16.0, 4.44), (17.3, 4.14), (18.4, 3.98)]
    # Its front end is the flank of the bridge itself, laid out by less and less: it runs into that surface and has no edge.
    aside = WEB_OFF-OFF
    for x, out in ((19.2, .46), (19.9, .245), (20.5, .11), (21.0, .042), (21.4, .010), (21.7, -.02)):
        belly, chine, shoulder = (np.array([np.interp(x, POD.rows[:, 0], POD.rows[:, k]) for k in (i, i+1)]) for i in (1, 3, 5))
        k = min(.40, (chine[0]-aside-.05)/(chine[0]-shoulder[0]))
        up = chine+(shoulder-chine)*k
        t = (aside+.02-belly[0])/(chine[0]-belly[0])
        rows.append((x, .02, belly[1]+(chine[1]-belly[1])*t-.35*out, chine[0]-aside+out, chine[1], up[0]-aside+.85*out, up[1]))
        top.append((x, up[1]+.20*rows[-1][5]))
    return vault(rows, tuple(top))


WEB = _web_form()
TAIL = Body([
    (-21.60, 1.90, 3.92, 2.90, 4.70, 2.40, 5.66, 1.40, 6.00, 6.04),
    (-20.60, 2.20, 3.70, 3.30, 4.66, 2.74, 5.86, 1.60, 6.24, 6.28),
    (-18.80, 2.40, 3.56, 3.60, 4.60, 3.00, 6.00, 1.80, 6.44, 6.48)], broken=(0., .34, .22, .30, .30, .34), step=(.18, .125))

CAP, POD_CAP = 16.90, 22.86
CUTS = (-19.58, -13.60, -1.20, 9.40, CAP)
OPEN = (-15.60, 12.20, 0., .60)
RIM, CREST = 3.36, 4.72


def _shell(skin):
    b = SHELL
    b.dark(skin, [OPEN])
    b.moulding(skin, CAP, "Ash", 2.)
    b.moulding(skin, CAP, "Graphite", 0., 2.)
    _bay(skin)
    for at in b.halves:
        for a0, a1 in zip(CUTS[:-1], CUTS[1:]):
            aft = a1 < -13.
            plate(at, skin, a0, a1, 1., 2., "Graphite")
            plate(at, skin, a0, a1, 2., 3., "Slate" if aft else "Ash")
            k0, k1 = (3.+(RIM-3.)*min(1., max(.02, (CAP-x)/16.)) for x in (a0, a1))
            at.panel(skin, [(a0, 3.), (a1, 3.), (a1, k1), (a0, k0)], "Slate" if aft else "Haze", gap=.009)
            at.panel(skin, [(a0, k0), (a1, k1), (a1, CREST), (a0, CREST)], "Slate" if aft else "Ash", gap=.009)
        strip(at, skin, (-13.30, 2.20), (16.60, 2.20), .050, "Ember", .003)
    for a0, a1 in zip(CUTS[:-1], CUTS[1:]):
        plate(b.back, skin, a0, a1, CREST, 10.-CREST, "Slate" if a1 < 9.5 else "Ash")
    for k0, k1 in ((-1., -.36), (-.36, .36), (.36, 1.)):
        plate(b.under, skin, -19.56, -15.66, k0, k1, "Graphite")
    for k in (-1., 1.):
        strip(b.under, skin, (-19.1, k*.34), (-16.2, k*.34), .060, "Lamp", .004)
    plate(b.under, skin, 12.22, CAP, -1., 1., "Graphite")
    b.end(skin, b.aft, "Seal")
    for z in np.linspace(3.9, 6.7, 12):
        wide = float(np.interp(z, (3.5, 4.5, 5.02, 5.8, 6.5, 6.9), (6.2, 7.9, 7.4, 6.6, 4.9, 2.9)))
        skin_box(skin, (-19.62, 0., z), (.10, wide*2., .10), "Graphite")
    _plinth(skin, BOW_GUN, 1.36, 1.45)
    for s0, s1 in ((4.75, 4.955), (5.045, 5.25)):
        _radiator(skin, b.back, -17.60, -9.20, s0, s1)


def within(body, x0, x1, deep, off=0.):
    """A test for points: inside this body by more than deep, between x0 and x1. off: how far its middle line lies aside."""
    s = np.linspace(0., 10., 161)[:-1]

    def test(p):
        out = np.zeros(len(p), bool)
        at = np.flatnonzero((p[:, 0] > x0) & (p[:, 0] < x1))
        slot = np.rint(p[at, 0]*20.).astype(int)
        for k in np.unique(slot):
            i = at[slot == k]
            e = body._over(np.full_like(s, np.clip(k/20., body.aft+.001, body.bow-.001)), s)[:, 1:]
            c = (e.min(0)+e.max(0))/2.
            e = c+(e-c)*(1.-deep/((e.max(0)-e.min(0))/2.))+(off, 0.)
            a, b = e, np.roll(e, -1, 0)
            y, z = p[i, 1:2], p[i, 2:3]
            cross = ((a[:, 1] > z) != (b[:, 1] > z)) & (y < (b[:, 0]-a[:, 0])*(z-a[:, 1])/np.where(np.abs(b[:, 1]-a[:, 1]) < 1.e-9, 1.e-9, b[:, 1]-a[:, 1])+a[:, 0])
            out[i] = cross.sum(1) % 2 == 1
        return out
    return test


def without(skin, test, fine=3):
    """The skin less what test finds inside. Facets on the border are divided first, or it would be a saw."""
    out = Skin()
    for paint in skin.p:
        p, n = np.concatenate(skin.p[paint]), np.concatenate(skin.n[paint])
        for _ in range(fine):
            hit = test(p.reshape(-1, 3)).reshape(-1, 3).sum(1)
            part = (hit > 0) & (hit < 3)
            keep = hit == 0
            if keep.any():
                out.p[paint].append(p[keep])
                out.n[paint].append(n[keep])
            p, n = p[part], n[part]
            if not len(p):
                break
            split = lambda t: (lambda a, b, c: np.concatenate([np.stack(q, 1) for q in ((a, (a+b)/2., (a+c)/2.), ((a+b)/2., b, (b+c)/2.), ((a+c)/2., (b+c)/2., c), ((a+b)/2., (b+c)/2., (a+c)/2.))]))(t[:, 0], t[:, 1], t[:, 2])
            p, n = split(p), split(n)
        if len(p):
            keep = ~test(p.mean(1))
            out.p[paint].append(p[keep])
            out.n[paint].append(n[keep])
    return out


def _bay(skin):
    """The main bow: the shell rolls over into one wide opening, dark inside, with its shutter drawn up."""
    (y0, z0), (w, h), back = BAY
    s = np.linspace(0., 10., 361)
    edge = SHELL._over(np.full_like(s, SHELL.bow-.0005), s)
    c = np.array((0., y0, z0))
    way = (edge-c)*(0., 1., 1.)
    far = np.linalg.norm(way, axis=1)[:, None]
    way /= far
    hole = 1./((np.abs(way[:, 1:2])/w)**6+(np.abs(way[:, 2:3])/h)**6)**(1./6.)      # how far the opening reaches that way
    lip = np.minimum(hole*1.09+.03, far-.02)
    at = lambda r, x: np.array((x, y0, z0))+way*r
    a = np.linspace(0., math.pi/2., 10)
    turn = far-np.minimum(.42, (far-lip)*.8)
    front = SHELL.bow+.40
    rows = [at(far+(turn-far)*(1.-math.cos(k)), SHELL.bow-.0005+.40*math.sin(k)) for k in a]
    rows += [at(lip, front+.01), at(lip-.015, front-.05), at(hole+.015, front-.05), at(hole, front-.09)]
    for i, (p, q) in enumerate(zip(rows[:-1], rows[1:])):
        t = np.concatenate([np.stack((p[:-1], p[1:], q[1:]), 1), np.stack((p[:-1], q[1:], q[:-1]), 1)])
        away = (t.mean(1)-c)*(0., 1., 1.)
        if i >= len(a):
            tone = ("Worn", "Graphite", "Seal")[i-len(a)]
            skin.flat(tone, t, X-away*(0. if i == len(a)+1 else 1.))
            continue
        low = t[:, :, 2].mean(1) < 3.36
        skin.flat("Graphite", t[low], away[low]+X*.6)
        skin.flat("Ash", t[~low], away[~low]+X*.6)
    ring = lambda k, x: loop(x, (y0, z0), w*k, h*k, 6., 96)
    _tube(skin, [ring(1., front-.09), ring(1., back)], "Seal", inward=True)
    wall = ring(1., back)
    skin.flat("Graphite", np.stack((np.repeat(wall[:1], 94, 0), wall[1:95], wall[2:96]), 1), np.tile(X, (94, 1)))
    # Frames, a lamp along either side of the ceiling, rails on the floor, and the shutter's last slats over the opening.
    for x in (14.30, 15.50, 16.70):
        _tube(skin, [ring(.995, x), ring(.94, x+.02), ring(.94, x+.12), ring(.995, x+.14)], "Slate", inward=True)
    for k in (-1., 1.):
        skin_box(skin, (15.6, y0+k*1.35, z0+h-.055), (3.6, .09, .03), "Lamp")
        skin_box(skin, (13.44, y0+k*.62, z0+.12), (.08, .70, .74), "Slate")
    for y, _ in ARMS:
        for k in (-.34, .34):
            skin_box(skin, (15.5, y+k, z0-h+.035), (3.9, .07, .07), "Steel")
    for k in range(3):
        skin_box(skin, (front-.16-.035*k, y0, z0+h-.07-.105*k), (.03, w*1.86, .095), "Slate")


def _guns(skin):
    """A fixed gun on either side over the bay: a low hood out of the shell, a dark slot, a short barrel that stays inside it."""
    face = MUZZLE+.03
    for y in GUNS:
        o = lambda x, w, h: loop(x, (y, GUN_Z), w, h, 5., 48)
        _tube(skin, [o(16.70, .26, .13), o(17.30, .31, .17), o(face-.03, .31, .17), o(face, .295, .155)], "Ash")
        _tube(skin, [o(face, .295, .155), o(face, .235, .100)], "Graphite")
        _tube(skin, [o(face, .235, .100), o(17.20, .235, .100)], "Seal", inward=True)
        q = o(17.21, .235, .100)
        skin.flat("Graphite", np.stack((np.repeat(q[:1], 46, 0), q[1:47], q[2:48]), 1), np.tile(X, (46, 1)))
        r = lambda x, k: _round((y, GUN_Z), k, x, 28)
        _tube(skin, [r(17.20, .080), r(17.46, .080), r(17.49, .058), r(17.70, .055), r(17.71, .068), r(MUZZLE-.01, .068), r(MUZZLE, .060), r(MUZZLE, .034)], "Steel")
        _tube(skin, [r(MUZZLE, .034), r(17.60, .034)], "Seal", inward=True)


def _web(skin):
    b = WEB
    for a0, a1 in ((14.02, CAP), (CAP, WEB_END)):
        b.port.grid(skin, "Seal", np.linspace(a0, a1, 40), np.linspace(.02, 4.98, 40), .014)
        for s0, s1, tone in ((0., 1., "Graphite"), (1., 2., "Graphite"), (2., 3., "Ash"), (3., 4.98, "Ash")):
            plate(b.port, skin, a0, a1, s0, s1, tone)


def _blunt(skin, body, out=.62, upper="Ash"):
    """The bow rolls over into itself, without a face: that is the bridge's."""
    s = np.linspace(0., 10., 161)
    edge = body._over(np.full_like(s, body.bow-.0005), s)
    c = (edge.min(0)+edge.max(0))/2.
    a = np.linspace(0., math.pi/2., 12)
    rows = [c+(edge-c)*(1., 1.-.14*(1.-math.cos(k)), math.cos(k))+X*out*math.sin(k) for k in a]
    for p, q in zip(rows[:-1], rows[1:]):
        t = np.concatenate([np.stack((p[:-1], p[1:], q[1:]), 1), np.stack((p[:-1], q[1:], q[:-1]), 1)])
        low = t[:, :, 2].mean(1) < c[2]
        away = (t.mean(1)-c)*(0., 1., 1.)+X*.3
        skin.flat("Graphite", t[low], away[low])
        skin.flat(upper, t[~low], away[~low])


def _plinth(skin, at, r, down):
    """A turret's ring on a foot that grows out of the shell."""
    x, y, z = at
    ring = lambda k, h: np.column_stack((x+k*np.cos(np.arange(72)*math.tau/72), y+k*np.sin(np.arange(72)*math.tau/72), np.full(72, z+h)))
    a = np.linspace(0., 1., 12)
    _tube(skin, [ring(r+.20+.42*k**2, -.10-down*k) for k in a], "Ash")


def _pod(skin):
    """The bridge, in its own axes."""
    b = POD
    b.dark(skin, [(GLASS[0], GLASS[1], 3., 5.)])
    for at in b.halves:
        at.lining(skin, np.linspace(12.2, 22.4, 60), np.linspace(.66, 2.97, 20))
    b.moulding(skin, POD_CAP, "Ash", 2.)
    b.moulding(skin, POD_CAP, "Graphite", 0., 2.)
    _band(skin, b, ((-.60, .12), (-.10, .24), (.44, .15), (.72, .06)))
    cuts = (4.62, GLASS[0]-.04, 19.60, POD_CAP)
    for at in b.halves:
        for a0, a1 in zip(cuts[:-1], cuts[1:]):
            plate(at, skin, a0, a1, 1., 2., "Graphite")
            plate(at, skin, a0, a1, 2., 3., "Ash")
            plate(b.under, skin, a0, a1, -1., 1., "Graphite")
        plate(at, skin, cuts[0], cuts[1], 3., 3.30, "Haze")
        plate(at, skin, cuts[0], cuts[1], 3.30, CREST, "Ash")
        plate(at, skin, GLASS[1]+.06, POD_CAP, 3., 3.62, "Ash")
        strip(at, skin, (13.4, 2.20), (22.5, 2.20), .050, "Ember", .003)
        port(at, skin, (22.1, 2.55), .44, .22)
    plate(b.back, skin, cuts[0], cuts[1], CREST, 10.-CREST, "Ash")
    plate(b.back, skin, GLASS[1]+.06, POD_CAP, 3.62, 6.38, "Slate")


def _keel(skin):
    b = KEEL
    b.dark(skin, [(b.aft, b.bow, 3.02, 5.)])
    cuts = (STERN+.02, -6.80, 3.20, 11.00, 16.18)
    _belly(skin, b, cuts, "Graphite")
    for at in b.halves:
        for a0, a1 in zip(cuts[:-1], cuts[1:]):
            plate(at, skin, a0, a1, 2., 3., "Slate")
    _blunt(skin, b, .40, "Graphite")
    doorway(skin, b, STERN, DOOR)


def _pontoon(skin):
    b = PONTOON
    b.dark(skin)
    b.end(skin, b.aft, "Seal")
    b.end(skin, b.bow, "Graphite")
    cuts = (-17.38, -6.80, 3.20, 13.78)
    _belly(skin, b, cuts)
    for a0, a1 in zip(cuts[:-1], cuts[1:]):
        for at in b.halves:
            plate(at, skin, a0, a1, 2., 3., "Slate")
        plate(b.port, skin, a0, a1, 3., 4., "Slate")
    for x, y in GEAR:
        _leg(skin, b, x, y, .86, 3.0)
    strip(b.port, skin, (-12.8, 2.12), (9.6, 2.12), .040, "Stone", .003)


def _limb(skin, a, b, wide, high, thin=.8, paint="Slate"):
    """A box beam with rounded corners from a to b, a little slimmer towards b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    way = (b-a)/np.linalg.norm(b-a)
    side = np.cross(Z, way)
    side /= np.linalg.norm(side)
    up = np.cross(way, side)
    q = loop(0., (0., 0.), 1., 1., 6., 32)[:, 1:]
    at = lambda t, k: a+(b-a)*t+side*(q[:, :1]*wide*k)+up*(q[:, 1:]*high*k)
    _tube(skin, [at(.0, .80), at(.02, 1.), at(.98, thin), at(1., thin*.8)], paint, cap=(0, -1))
    n = np.linalg.norm(b-a)
    _tube(skin, [at(.10, 1.03), at(.10+.10/n, 1.05), at(.10+.34/n, 1.05-.05*.3), at(.10+.44/n, 1.0)], "Graphite")


def _knuckle(skin, at, r, wide):
    """The joint between two limbs, its axle across the ship."""
    x, y, z = at
    ring = lambda d, k: np.column_stack((x+k*np.cos(np.arange(40)*math.tau/40), np.full(40, y+d), z+k*np.sin(np.arange(40)*math.tau/40)))
    _tube(skin, [ring(-wide, r-.03), ring(-wide+.03, r), ring(wide-.03, r), ring(wide, r-.03)], "Graphite", cap=(0, -1))
    _tube(skin, [ring(-wide-.03, r*.55), ring(wide+.03, r*.55)], "Straw", cap=(0, -1))


def _arm(skin, y, tool):
    """A salvage arm on its slide in the bay, half unfolded; one ends in a claw, the other in the cutter."""
    side = 1. if y > BAY[0][0] else -1.
    root, elbow, wrist = np.array((14.90, y, 2.62)), np.array((17.55, y+side*.24, 3.18)), np.array((19.68, y+side*.06, TIP[1]))
    floor = BAY[0][1]-BAY[1][1]
    skin_box(skin, (root[0], y, floor+.11), (1.10, .94, .10), "Slate")
    cup = lambda z, r: np.column_stack((root[0]+r*np.cos(np.arange(40)*math.tau/40), y+r*np.sin(np.arange(40)*math.tau/40), np.full(40, z)))
    _tube(skin, [cup(floor+.16, .40), cup(floor+.24, .38), cup(floor+.30, .30), cup(root[2]-.10, .27)], "Graphite", cap=(-1,))
    _knuckle(skin, root, .27, .25)
    _limb(skin, root+Z*.02, elbow, .20, .23)
    _limb(skin, elbow, wrist, .16, .19)
    _knuckle(skin, elbow, .28, .27)
    x0 = wrist[0]
    o = lambda x, r: _round((wrist[1], wrist[2]), r, x0+x, 36)
    _tube(skin, [o(-.15, .17), o(-.10, .24), o(.26, .24), o(.30, .20)], "Graphite", cap=(0, -1))
    tip = TIP[0]-x0
    if tool == "cutter":
        _tube(skin, [o(.30, .17), o(.86, .14), o(.90, .11), o(tip, .095), o(tip, .055)], "Slate")
        _tube(skin, [o(tip, .055), o(1.1, .045)], "Seal", inward=True)
        for x in (.44, .58, .72):
            _tube(skin, [o(x, .16), o(x+.02, .20), o(x+.06, .20), o(x+.08, .16)], "Straw")
        return
    for a in (90., 210., 330.):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        p = lambda x, r: np.array((x0+x, wrist[1]+c*r, wrist[2]+d*r))
        _limb(skin, p(.24, .16), p(.84, .36), .06, .07, .9)
        _limb(skin, p(.82, .36), p(tip, .12), .05, .06, .5, "Worn")


def _engines(skin):
    for b, (x, centre, wide, high), hot in ((ION, MAIN, -20.20), (None, AUX, 0.)):
        if b is not None:
            b.dark(skin)
            for at in b.halves:
                for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
                    plate(at, skin, b.aft+.02, hot, s0, s1, "Scorched")
                    plate(at, skin, hot, b.bow-.02, s0, s1, "Graphite" if s0 < 2. else "Ash")
            strip(b.port, skin, (-18.6, 2.12), (-8.4, 2.12), .045, "Ember", .003)
            b.end(skin, b.bow, "Graphite")
        nozzle(skin, x, centre, wide, high, 2.3, long=2.8 if b is not None else 1.3, petals=24 if b is not None else 16, reach=(b or TAIL).aft-x+.06)


def _tail(skin):
    b = TAIL
    b.dark(skin)
    b.end(skin, b.aft, "Seal")
    for at in b.halves:
        for s0, s1 in ((0., 1.), (1., 2.), (2., 3.), (3., 4.), (4., 5.)):
            plate(at, skin, b.aft+.02, b.bow-.02, s0, s1, "Graphite" if s0 < 2. else "Slate")
    for z in np.linspace(4.05, 5.75, 8):
        skin_box(skin, (b.aft-.02, 0., z), (.06, 1.45, .10), "Graphite")


def bridge_skin():
    """Bridge, frames of its glass included, where it stands on the ship."""
    skin = Skin()
    _pod(skin)
    skin = skin.add(frame_of(POD, FRAMES, GLASS)).moved(lambda q: q+Y*OFF)
    skin = without(skin, within(SHELL, 0., DOOR_BRIDGE, .10))
    # Under the shell its flank is open towards the lobby.
    under = within(SHELL, DOOR_BRIDGE-.05, LOBBY[1]+.06, .10)
    return without(skin, lambda p: under(p) & (p[:, 1] > OFF+SIDE-.06) & (p[:, 2] > 3.2))


def glass():
    return glass_of(POD, FRAMES).moved(lambda q: q+Y*OFF)


def outside():
    skin, half = Skin(), Skin()
    _shell(skin)
    web = Skin()
    _web(web)
    skin.add(web.moved(lambda q: q+Y*WEB_OFF))
    # The bridge is a room of its own: nothing of the shell runs through it, nor through the seats of the turrets.
    skin = without(skin, within(POD, DOOR_BRIDGE+.12, POD_CAP, .05, OFF))
    for (x, y, z), r in ((DORSAL, 1.75), (BOW_GUN, 1.36)):
        skin = without(skin, lambda p: (np.hypot(p[:, 0]-x, p[:, 1]-y) < r+.17) & (p[:, 2] > z-.33))
        _ring(skin, (x, y, z), r)
    _keel(skin)
    _tail(skin)
    for part in (_pontoon, _engines):
        part(half)
    t = np.linspace(-2.4, -1.4, 7)
    p = SHELL.port.at(t, np.full_like(t, 2.0))+Y*.014
    for a, c in zip(p[:-1], p[1:]):
        half.flat("Port", [(a+Z*.034, c+Z*.034, c-Z*.034), (a+Z*.034, c-Z*.034, a-Z*.034)], np.tile(Y, (2, 1)))
    other = half.mirrored()
    for k in (other.p, other.n):
        k["Stbd"] = k.pop("Port")
    for y, tool in ARMS:
        _arm(skin, y, tool)
    _guns(skin)
    return skin.add(half).add(other).add(bridge_skin())


def gear_door(x, y, side, hinge):
    """The door of a leg, hanging open from its hinge as the game's part does: a thin plate that is the pontoon's own belly when shut."""
    skin = Skin()
    wide, long = 1.92, 3.06
    # As it lies when shut: a from the hinge inwards, x along. The outer face follows the belly, with its rounded edge.
    q = loop(0., (0., 0.), long/2., wide/2., 7., 64)[:, 1:]
    face = lambda k, z: np.column_stack((x+q[:, 0]*k, -(q[:, 1]*k+wide/2.+.05), np.full(64, z)))
    rows = [face(.965, .030), face(.985, .024), face(1., .008), face(1., -.006), face(.985, -.022), face(.965, -.028)]
    _tube(skin, rows, "Graphite")
    fan = lambda r, up: skin.flat("Slate" if up > 0. else "Graphite", np.stack((np.repeat(r[:1], 62, 0), r[1:63], r[2:64]), 1), np.tile(Z*up, (62, 1)))
    fan(rows[0], 1.)
    fan(rows[-1], -1.)
    for k in (-1.05, -.35, .35, 1.05):      # ribs inside
        skin_box(skin, (x+k, -wide/2.-.05, .050), (.07, wide*.84, .05), "Slate")
    for k in (-1.15, 1.15):
        skin_box(skin, (x+k, -.08, .045), (.22, .18, .07), "Steel")
    a = math.radians(88.)
    turn = np.array(((1., 0., 0.), (0., math.cos(a), -math.sin(a)), (0., math.sin(a), math.cos(a))))
    skin = skin.moved(lambda p: p@turn.T+np.array((0., hinge[0], hinge[1])))
    return skin if side > 0. else skin.mirrored()
