#!/usr/bin/env python3
"""Build a second, optional Wyvern V7 hull with the original walkable collision and moving parts.

    python3 Tools/blender/ships_v7/build_wyvern_refit.py
    python3 Tools/unreal/import_wyvern_refit.py --dry-run

No Blender process or network access required. The originals remain unmodified. This
builder uses the split hull and, if needed, the unsplit model for material recovery.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from . import wyvern_chair as chair
    from . import wyvern_helm as helm
    from . import wyvern_navigator as navigator
    from . import wyvern_panelwork as pw
    from . import wyvern_dash as dash
    from . import wyvern_pods as pods
    from . import wyvern_prow as prow
    from . import wyvern_service as service
    from .wyvern_refit_mesh import Glb, Mesh, disc, expose_baked_wear, norm, restore_airframe, ring, split_pilot_controls
else:
    import wyvern_chair as chair
    import wyvern_helm as helm
    import wyvern_navigator as navigator
    import wyvern_panelwork as pw
    import wyvern_dash as dash
    import wyvern_pods as pods
    import wyvern_prow as prow
    import wyvern_service as service
    from wyvern_refit_mesh import Glb, Mesh, disc, expose_baked_wear, norm, restore_airframe, ring, split_pilot_controls


ROOT = Path(__file__).resolve().parents[3]
YARD = ROOT / "SourceAssets/generated/ships_v7"
BLUEPRINT = YARD / "wyvern_v7"
OUTPUT = YARD / "wyvern_refit"
COLLISION = BLUEPRINT / "wyvern_v7_c.glb"
X, Y, Z = np.eye(3)
# Hex colours for glTF preview, roughness and metallic. The importer calibrates
# albedo against the existing 4K panel scans and imports no new textures.
PALETTE = {
    "Keel": ("253541", .43, .43),
    "Slate": ("607481", .46, .38),
    "Wave": ("135667", .38, .24),
    "Ceramic": ("d9d7c9", .44, .12),
    "Copper": ("cd612e", .39, .24),
    "Seal": ("131c26", .61, .11),
    "Carbon": ("112028", .48, .19),
    "Steel": ("8c999f", .29, .76),
    "Bronze": ("ab8357", .34, .68),
    "Drive": ("44d9ff", .26, .18),
    "Lamp": ("ffeac1", .37, .14),
    "Cool": ("8be2f1", .32, .15),
    "Port": ("fb4020", .26, .18),
    "Stbd": ("34edbc", .26, .18),
    "Amber": ("ff9951", .35, .18),
    "Lock": ("70eab4", .34, .18),
}


# The yard's compact chamfered stencil. Coordinates are (right, up) on a 4 x 6
# grid. A space between strokes leaves the unpainted bridges of the stencil.
GLYPHS = {
    "A": "000516364540 0242", "B": "00063645443303 3342413010",
    "C": "4536160501103041", "D": "00062644422000", "E": "46060040 0333",
    "F": "000646 0333", "G": "45361605011030414323", "H": "0006 4046 0343",
    "I": "0646 2620 0040", "J": "064641301001", "K": "0006 4602 1340",
    "L": "060040", "M": "0006234640", "N": "00064046", "O": "160501103041453616",
    "P": "00063645433202", "Q": "0116364541301001 2240", "R": "00063645443303 2340",
    "S": "453616050413334241301001", "T": "0646 2620", "U": "060110304146",
    "V": "0602204246", "W": "0600234046", "X": "0640 0046", "Y": "062346 2320",
    "Z": "06460040", "0": "160501103041453616 0145", "1": "05162620 0040",
    "2": "0516364544010040", "3": "063645443323 3342413000", "4": "360242 3136",
    "5": "4606033342413000", "6": "36160501103041423303", "7": "06464410",
    "8": "16050413233344453616 1302011030414233", "9": "104145361605041343",
    "-": "0343", "/": "0046", ".": "2021",
}


def mark(m, label, center, right, up, height, paint, thickness=.108, spacing=.28):
    """Place raised markings in a surface's tangent frame, readable from its exterior."""
    center, right, up = np.asarray(center), np.asarray(right), np.asarray(up)
    horizontal = 2./3. + spacing
    start = -0.5 * ((len(label)-1) * horizontal + 2./3.)
    normal = np.cross(right, up)
    for i, ch in enumerate(label):
        if ch == " ":
            continue
        for stroke in GLYPHS[ch].split():
            points = np.array([int(a) for a in stroke], dtype=float).reshape(-1, 2) / 6.
            points += (start + i*horizontal, -.5)
            for a, b in zip(points, points[1:]):
                direction = norm(b - a)
                across = np.array([-direction[1], direction[0]]) * (thickness * .5)
                head, tail = a - direction*thickness*.28, b + direction*thickness*.28
                uv = np.array([head+across, tail+across, tail-across, head-across])
                m.face(center + (np.outer(uv[:, 0], right) + np.outer(uv[:, 1], up)) * height, paint, normal)


def crest(m, center, right, up, span, paint, core):
    """Split wing and keystone, the Tessel Yards maker's mark."""
    for s in (-1, 1):
        for uv in (((.03, .09), (.5, .24), (.37, .073), (.03, -.036)),
                   ((.03, -.09), (.30, -.005), (.17, -.18), (.03, -.225))):
            m.face([center + span * (right * (s*u) + up*v) for u, v in uv], paint, np.cross(right, up))
    m.face([center + span * (right*u + up*v) for u, v in [(-.066, .18), (0., .26), (.066, .18), (0., .10)]],
           core, np.cross(right, up))


def _wing(y):
    """Chord, camber and skin depth at a given half-span of the original airframe."""
    inner = (1.95, -5.45, 1.56, .62)
    elbow = (-.45, -6.15, 1.22, .42)
    tip = (-3.25, -6.95, .80, .22)
    a, b, t = (inner, elbow, (y-4.75)/2.7) if y <= 7.45 else (elbow, tip, (y-7.45)/2.9)
    return np.array(a) * (1.-t) + np.array(b) * t


def _patch(m, point, loop, paint, normal=Z):
    m.face([point(u, v) for u, v in loop], paint, normal)


def _latch(m, site, tangent, normal, paint="Steel", size=1.):
    """A sunken pull with two captive bolts and an exposed safety tongue."""
    up = norm(normal)
    across = norm(np.cross(up, tangent))
    along = np.cross(across, up)
    basis = np.array((along, across, up))

    def box(dx, dz, l, w, h, finish):
        m.box(site+size*(dx*along+dz*up), np.array([l,w,h])*size, finish,
              .023*size, .006*size, basis)

    box(.0, .002, .302, .142, .031, "Keel")
    box(.0, .018, .268, .115, .016, "Seal")
    box(.021, .026, .120, .071, .033, paint)
    box(-.043, .027, .037, .083, .041, "Copper")
    for i in (-1., 1.):
        m.keeper(site+size*(.106*i*along+.026*up), up, .013*size)


def _wing_skin(m, s):
    """Sweep the livery over the stepped skin, following each individual plate."""
    def top(y, f, raise_by=.0):
        front, back, mid, thick = _wing(y)
        x = front + (back-front) * f
        return np.array((x, s*y, mid + thick*.49 + (.044 if y < 7.3 else .038) - .0077*(f-.16) + raise_by))

    # Wrap the inboard ivory fairing around a swept petrol panel. A small bare
    # reveal between the two paint masks follows the nose all the way out.
    _patch(m, lambda y, f: top(y, f, .008), [(4.96, .185), (7.18, .185), (7.18, .267), (4.96, .342)], "Wave")
    _patch(m, lambda y, f: top(y, f, .008), [(4.96, .359), (7.18, .285), (7.18, .305), (4.96, .379)], "Keel")
    _patch(m, lambda y, f: top(y, f, .008), [(5.08, .60), (7.18, .67), (7.18, .715), (5.08, .715)], "Slate")
    _patch(m, lambda y, f: top(y, f, .009), [(7.51, .22), (9.23, .20), (9.23, .688), (7.51, .688)], "Wave")
    # One long tank panel on the outer wing, with the drain and the sampling port on the line of the spar behind it.
    right = norm((0., -1., .177*s))
    pw.hatch(m, top(8.37, .372, .013), right, X, 1.12, .66, "Wave", cut=.085, screw=.014, pitch=.21, latches=2)
    pw.port(m, top(7.80, .582, .012), right, X, .066, "Slate")
    pw.port(m, top(8.94, .592, .012), right, X, .046, "Slate")
    # Inboard access fuel bay, ring gasket, dowels, safety flap and sign.
    center = top(5.64, .488, .026)
    basis = np.array([X, norm((0., 1., -.162*s)), norm((0., .162*s, 1.))])
    upwards = basis[2]
    m.box(center, (.83, .76, .06), "Keel", .134, .009, basis)
    m.box(center + upwards*.03, (.746, .68, .036), "Slate", .11, .006, basis)
    m.pipe(center+upwards*.04, center+upwards*.055, .239, "Seal", 24)
    m.pipe(center+upwards*.051, center+upwards*.072, .181, "Steel", 24)
    m.pipe(center+upwards*.065, center+upwards*.078, .135, "Keel", 20)
    m.box(center + upwards*.08, (.048, .23, .025), "Copper", .009, .004, basis)
    for u in (-.275, .275):
        for v in (-.25, .25):
            p = center + X*u + basis[1]*v
            m.pipe(p+upwards*.04, p+upwards*.052, .024, "Steel", 8)
    pw.sign(m, "drop", top(6.23, .488, .017), -s*X, s*basis[1]*-1., .13, "Keel")
    # Staggered machined ribs between the armour and the moving airbrakes.
    for y in (5.21, 6.57, 7.06, 7.72, 8.89, 9.58):
        a, b = top(y, .69, .0), top(y, .786, -.063)
        m.beam(a, b, .095, .041, "Steel", cut=.012)
        m.beam(a + Z*.017, b + Z*.017, .057, .024, "Seal", cut=.007)
    # Brushed lip, contrasting thermal shields and luminous wingtip position marker.
    for y0, y1 in ((4.82, 7.42), (7.48, 9.32), (9.36, 10.28)):
        def lip(y, shift=0.):
            front, _, mid, _ = _wing(y)
            return np.array([front-.015+shift, s*y, mid+.042])
        m.beam(lip(y0), lip(y1), .136, .113, "Keel", cut=.032)
        m.beam(lip(y0+.08, .048), lip(y1-.08, .048), .043, .086, "Steel", cut=.016)
    # Multi-part removable leading edge. Keep a slot behind the scarfed
    # titanium strip and a black line visible underneath each shield.
    for y0, y1 in ((5.07, 6.24), (6.28, 7.23), (7.56, 8.32), (8.36, 9.12)):
        up = norm((0., s*(.17 if y0 < 7.4 else .18), 1.))
        plate = [top(y, f, -.007) for y, f in (
            (y0, .069), (y0+.094, .048), (y1-.072, .048), (y1, .061),
            (y1, .116), (y1-.064, .131), (y0+.091, .131), (y0, .103))]
        m.plate(plate, up, .103, "Carbon", .014)
        m.plate([top(y, f, .0005) for y, f in (
            (y0+.036, .073), (y0+.118, .053), (y1-.096, .053), (y1-.039, .063),
            (y1-.039, .11), (y1-.086, .121), (y0+.104, .121), (y0+.036, .101))],
            up, .017, "Slate" if y0 < 7.4 else "Keel", .007)
        for y in (y0+.123, y1-.135):
            m.keeper(top(y, .094, .001), up, .021, "Steel")
        m.beam(top(y0+.125, .053, -.004), top(y1-.103, .053, -.004), .04, .031, "Steel", up, .009)
    # Paired flush tie-downs and the outer reaction pod. Angle the pod
    # with the wing plane and expose the black lining around the nozzles.
    for y in (5.135, 6.978, 7.651, 9.111):
        up = norm((0., s*(.17 if y < 7.4 else .18), 1.))
        for f in (.196 if y < 7.4 else .241, .673):
            m.keeper(top(y, f, .011), up, .023 if y < 7.4 else .018, "Bronze")
    up = norm((0., s*.179, 1.))
    span = np.cross(up, X)
    axis = np.array([X, span, up])
    hub = top(9.73, .399, .027)
    m.box(hub-.026*up, (1.05,.446,.084), "Keel", .079,.016,axis)
    m.box(hub+.017*up,(.951,.374,.047), "Slate",.071,.009,axis)
    for i in (-1.,1.):
        c = hub+i*.212*X
        m.pipe(c+.032*up, c+.077*up, .137, "Seal", 20)
        m.sleeve([disc(c+.046*up, up, .157, 20), disc(c+.093*up, up, .132, 20)],
                 [disc(c+.046*up, up, .081, 20), disc(c+.093*up, up, .106, 20)], "Steel", "Carbon")
        m.pipe(c+.076*up, c+.079*up,.067,"Bronze",16)
        m.pipe(c+.075*up, c+.081*up,.047,"Seal",16)
        for j in (-1.,1.):
            m.keeper(hub+i*.396*X+j*.123*span+.041*up, up, .019)
    # Divider and lock tabs at the end of the weathered outer panel.
    m.beam(top(9.432,.583,.007),top(10.046,.583,.007),.039,.032,"Keel",up,.009)
    for y in (9.56,9.815):
        c = top(y,.635,.021)
        m.box(c,(.131,.074,.039),"Seal",.018,.009,axis)
        m.box(c+.022*up,(.076,.046,.034),"Bronze",.009,.005,axis)
    # The swept outer fairing extends the tip around the position lens and
    # returns into the leading edge of the existing upturned winglet.
    def tip(x, y, z, w, h):
        return ring((x, s*y, z), Y, Z, w, h, min(w, h)*.28)
    m.loft([tip(-3.32, 10.34, .81, .14, .11), tip(-3.78, 10.56, .97, .38, .36),
            tip(-5.10, 10.67, 1.06, .395, .34), tip(-6.75, 10.73, 1.13, .28, .27),
            tip(-7.78, 10.79, 1.20, .11, .095)], "Keel")
    m.loft([tip(-3.44, 10.42, .88, .12, .11), tip(-3.84, 10.60, 1.045, .35, .27),
            tip(-4.46, 10.66, 1.091, .31, .27)], "Slate")
    m.loft([tip(-4.48, 10.66, 1.095, .31, .269), tip(-4.7, 10.668, 1.11, .31, .255)], "Copper")
    m.beam((-4.84, s*10.87, 1.07), (-6.45, s*10.89, 1.135), .06, .133, "Seal", cut=.02)
    lens = "Port" if s > 0 else "Stbd"
    m.beam((-4.98, s*10.899, 1.07), (-6.30, s*10.918, 1.132), .034, .064, lens, cut=.012)
    m.beam((-7.12, s*10.77, 1.19), (-7.64, s*10.80, 1.215), .114, .075, lens, cut=.027)
    m.beam((-4.50, s*10.952, 1.624), (-7.48, s*10.952, 1.624), .047, .07, "Keel", cut=.01)


# Port/starboard use the same hinge line mirrored at the keel. ASpaceShip::TickWyvern
# applies a pivoted rigid transform to each of these visual-only meshes.
BRAKE_PIVOT = np.array([-4.726, 5.35, 1.675])
BRAKE_AXIS = np.array([-.268, 1., -.147])


def _aileron(s):
    m = Mesh()
    axis = BRAKE_AXIS * (1., s, 1.)
    normal = norm(np.cross(axis, np.array([-1., 0., -.12])) * s)
    origin = BRAKE_PIVOT * (1., s, 1.)

    def point(y, depth):
        return origin + axis * (y - BRAKE_PIVOT[1]) + np.array([-depth, 0., -.12*depth])

    # Three spans leave slots for the two existing canoe fairings.
    for i, (y0, y1) in enumerate(((5.20, 5.84), (6.37, 8.10), (8.60, 9.86))):
        plate = [point(y0, .05), point(y1, .05), point(y1, .76), point(y1-.14, .95), point(y0+.10, .95), point(y0, .82)]
        m.plate(plate, normal, .056, "Slate", edge=.012)
        m.beam(point(y0, 0.), point(y1, 0.), .125, .115, "Keel", cut=.029)
        for y in (y0+.075, y1-.075):
            m.pipe(point(y-.055, 0.), point(y+.055, 0.), .067, "Steel")
        for u0, u1, color in ((.115, .196, "Keel"), (.235, .676, "Wave"), (.709, .776, "Ceramic")):
            _patch(m, lambda y, d: point(y, d) + normal*.009,
                   [(y0+.04, u0), (y1-.04, u0), (y1-.07, u1), (y0+.07, u1)], color, normal)
        for k in range(4 if i else 2):
            y = y0 + (y1-y0)*(k+.5)/(4 if i else 2)
            m.beam(point(y, .16)-normal*.07, point(y, .78)-normal*.07, .075, .071, "Keel", cut=.015)
        m.beam(point(y0+.125, .915), point(y1-.16, .915), .051, .067, "Keel", cut=.012)
    return m


def _ion_vanes(m, s):
    """A shallow, vaned iris inside the dark clamshell.

    The spaces between these foils expose the original blue drive core. The
    stepped rings and spun metal hub stay visible when the ship powers down.
    """
    center = np.array([-9.363, 4.05*s, 1.513])

    def at(theta, radius, aft):
        return center + s*.624*radius*math.cos(theta)*Y + .453*radius*math.sin(theta)*Z - aft*X

    def ellipse(radius, aft):
        return [at(t*math.tau/36., radius, aft) for t in range(36)]

    for outer, inner, back, front, paint in ((1., .832, -.201, -.028, "Keel"),
                                            (.954, .874, -.057, .054, "Steel"),
                                            (.847, .802, -.179, .019, "Drive"),
                                            (.776, .694, -.17, -.026, "Bronze")):
        m.sleeve([ellipse(outer, back), ellipse(outer-.02, front)],
                 [ellipse(inner, back), ellipse(inner, front)], paint, "Seal")
    for i in range(18):
        t, step = i*math.tau/18., math.tau/18.
        a, b = t+.003, t+step-.029
        # Dark gaps between foils let the angular silhouette show at night.
        foil = np.array([at(a, .70, -.095), at(b, .70, -.08),
                         at(b+.461, .284, .071), at(a+.435, .294, .055)])
        m.plate(foil,
                -X, .027, "Slate" if i % 3 else "Steel", .005)
        m.beam(at(a, .685, -.087), at(a+.454, .293, .058), .021, .026, "Keel", -X)
        if i % 3 != 1:
            light = foil*.77 + np.mean(foil, axis=0)*.23 - X*.008
            m.plate(light, -X, .009, "Drive", .003)
        if i % 2 == 0:
            m.keeper(at(t, .909, .055), -X, .013, "Bronze")
    m.loft([disc(center+a*X, X, r, 24) for a, r in ((.131,.203), (-.064,.183),(-.19,.138))], "Keel")
    for a, b, r, paint in ((.052,.088,.192,"Drive"),(.158,.219,.155,"Steel"),(.186,.242,.117,"Bronze"),
                            (.213,.249,.086,"Carbon"),(.24,.255,.059,"Drive")):
        m.pipe(center-a*X, center-b*X,r,paint,24)


def _vector_jet(m, a):
    """Turned bell of an auxiliary jet: bolted flange, heat shroud, ribbed throat and a swirl plug.

    Cold it is dark metal all the way in. Only a thin ring deep in the throat belongs to the drive light.
    Its lip stands 6 cm out of the collar of the pod (build_wyvern_induction.py, bore .263, .466 aft): keep the rest inside.
    The airframe keeps a stub of tube here (bore .155, outside .24, .328 long): the bell covers it on every side.
    """
    def turned(profile, paint, n=48):
        m.lathe(a, -X, profile, paint, n)

    def at(theta, radius, aft):
        return a + radius*(math.cos(theta)*Y+math.sin(theta)*Z) - aft*X

    turned([(0., .343), (.082, .343), (.092, .333), (.092, .286)], "Keel")
    turned([(.088, .288), (.112, .288), (.120, .280), (.120, .270)], "Steel")
    turned([(.116, .272), (.262, .264), (.274, .256), (.274, .240)], "Slate")
    # Burnt outer skin: four overlapping bands towards the lip.
    for k in range(4):
        h, r = .270+.058*k, .260-.0045*k
        turned([(h, r-.012), (h+.004, r), (h+.054, r-.003), (h+.060, r-.010)], "Bronze" if k == 3 else "Steel" if k % 2 else "Slate")
    turned([(.500, .240), (.520, .238), (.527, .230), (.520, .221), (.500, .216)], "Bronze")
    bell = [(.506, .218), (.450, .197), (.392, .172), (.336, .1505), (.265, .1385), (.190, .1265), (.130, .1155), (.100, .111)]
    turned(bell, "Seal")
    for (h0, r0), (h1, r1) in zip(bell[:-2], bell[1:-1]):
        h, r = (h0+h1)*.5, (r0+r1)*.5
        turned([(h+.007, r+.004), (h+.004, r-.0035), (h-.004, r-.0062), (h-.007, r+.001)], "Steel")
    # In front of the flat blue disc that closes the old tube (.138 aft).
    turned([(.196, .1262), (.180, .1222)], "Drive")
    turned([(.182, .1235), (.150, .1205), (.150, 0.)], "Carbon")
    # Swirl vanes round a turned plug.
    for i in range(14):
        t = math.tau*i/14.
        m.plate([at(t, .040, .206), at(t+.30, .116, .170), at(t+.52, .116, .190), at(t+.24, .040, .228)], -X, .006, "Steel", .001)
    turned([(.150, .046), (.208, .046), (.253, .040), (.293, .027), (.316, .012), (.320, 0.)], "Steel", 40)
    turned([(.216, .0455), (.218, .0475), (.226, .0465), (.228, .0440)], "Bronze", 40)
    for i in range(12):
        t = math.tau*(i+.5)/12.
        m.keeper(at(t, .314, .092), -X, .0135)
    for i in range(24):
        # Stiffeners on the shroud.
        t = math.tau*i/24.
        out = math.cos(t)*Y+math.sin(t)*Z
        if i % 6:
            m.beam(at(t, .2705, .124), at(t, .2625, .258), .010, .012, "Keel", out)
    for i in range(4):
        # Four actuators steer the lip: cylinder, polished rod and a fork at both ends.
        t = math.tau*i/4.
        out = math.cos(t)*Y+math.sin(t)*Z
        root, lip = at(t, .300, .098), at(t, .264, .392)
        way = norm(lip-root)
        m.box(root+out*.002, (.044, .034, .022), "Keel", .006, .003, np.array([np.cross(X, out), out, X]))
        m.lathe(root+way*.018, way, [(0., 0.), (0., .0125), (.004, .0150), (.150, .0150), (.156, .0120), (.156, 0.)], "Slate", 24)
        for h in (.022, .140):
            m.lathe(root+way*(.018+h), way, [(0., .0150), (.001, .0168), (.007, .0168), (.008, .0150)], "Copper", 24)
        m.tube([root+way*.17, lip], .0072, "Steel", .001, 16)
        m.box(lip-out*.004, (.036, .026, .030), "Bronze", .006, .003, np.array([np.cross(X, out), out, X]))


def _drive(m, s):
    """The two-stage drive exits around the authored clamshell, clear in the centre."""
    y, z = s*4.05, 1.513

    def section(x, w, h, cut):
        return ring((x, y, z), Y, Z, w, h, cut)

    # The old nozzle tube remains visible inside a stepped heat shield. Each
    # strip is separate, with the dark backing visible between expansion joints.
    m.sleeve([section(-8.94, 1.798, 1.414, .254), section(-9.26, 1.82, 1.48, .25),
              section(-9.89, 1.58, 1.285, .255)],
             [section(-8.94, 1.583, 1.235, .235), section(-9.26, 1.575, 1.25, .23),
              section(-9.89, 1.49, 1.19, .245)], "Keel", "Seal")
    m.sleeve([section(-9.855, 1.588, 1.306, .26), section(-9.935, 1.57, 1.28, .26)],
             [section(-9.855, 1.496, 1.19, .233), section(-9.935, 1.485, 1.175, .223)], "Bronze", "Keel")
    m.sleeve([section(-9.01, 1.46, 1.04, .18), section(-9.67, 1.477, 1.17, .245)],
             [section(-9.01, 1.27, .873, .143), section(-9.67, 1.39, 1.08, .20)], "Seal")
    # A restrained luminous throat and a secondary ring set back from the lip.
    # Only these and the original drive cores change intensity with thrust.
    for x, w, h in ((-9.525, 1.402, 1.105), (-9.27, 1.361, 1.025), (-9.115, 1.329, .974)):
        m.sleeve([section(x, w, h, .225), section(x-.055, w+.02, h+.02, .225)],
                 [section(x, w-.065, h-.065, .193), section(x-.055, w-.045, h-.045, .193)], "Drive")
    _ion_vanes(m, s)
    for edge in (1., -1.):
        for i in range(5):
            v = (i-2) * .211
            def tile(x, width, h, dy, dz):
                return ring((x, y+dy, z+edge*dz), Y, Z, width, h, min(width, h)*.21)
            # Tapered ceramic thermal tiles in fifths above and below the jet.
            m.loft([tile(-9.12, .235, .068, v*1.16, .732), tile(-9.32, .228, .083, v*1.125, .774),
                    tile(-9.925+.043*abs(i-2), .192, .061, v, .670)],
                   "Steel" if i in (0, 4) else "Slate")
            m.beam((-9.35, y+v*1.12, z+edge*.815), (-9.76, y+v*1.031, z+edge*.74), .043, .018, "Keel")
            m.keeper(np.array([-9.308, y+v*1.123, z+edge*.815]),
                     norm((-.061, .0, edge)), .027, "Bronze")
        # Curved gimbal housing, articulated thrust vane brackets and hub.
        xside, sign = -8.77, edge*s
        m.plate([(x, y+sign*.944, z+dz) for x, dz in ((-8.46, -.31), (-8.325, -.13),
                 (-8.43, .335), (-8.715, .528), (-9.19, .483), (-9.53, .231), (-9.53, -.229), (-9.117, -.378))],
                Y*sign, .13, "Keel", .027)
        for dx, radius, paint in ((.933, .203, "Seal"), (.995, .168, "Steel"), (1.044, .116, "Keel"), (1.077, .056, "Bronze")):
            m.pipe((xside, y+sign*dx, z), (xside, y+sign*(dx+.054), z), radius, paint, 16)
        for theta in np.arange(6)*(math.tau/6.):
            p = np.array([xside, y+sign*1.049, z]) + .14*(math.cos(theta)*X+math.sin(theta)*Z)
            m.keeper(p, sign*Y, .016)
        for dz in (-.294, .29):
            m.beam((-8.733, y+sign*.96, z+dz), (-9.356, y+sign*.937, z+dz*.62), .069, .065, "Bronze", cut=.018)
        m.beam((-8.55, y+sign*.924, z+.392), (-9.12, y+sign*.945, z+.392), .067, .1, "Copper", cut=.02)
        for i in range(3):
            m.beam((-9.36, y+sign*.921, z+(i-1)*.156), (-9.897, y+sign*.8, z+(i-1)*.14), .059, .123, "Slate", cut=.025)
    # Auxiliary vector jets flanking the hatch.
    _vector_jet(m, np.array((-7.522, s*2.66, 1.92)))
    # The stepped aft pylon doubles as a dorsal heat sink.
    m.plate([(-7.535, s*y0, z0) for y0, z0 in ((2.06, 1.51), (3.19, 1.44), (3.19, 2.24), (2.03, 2.39))],
            -X, .154, "Slate", .018)
    m.beam((-7.571, s*2.055, 1.489), (-7.571, s*3.139, 1.43), .09, .096, "Keel", cut=.02)
    m.beam((-7.58, s*2.133, 2.396), (-7.58, s*3.145, 2.275), .086, .082, "Slate", cut=.026)
    for i in range(5):
        x = -6.966 + i*.356
        def top(y):
            return 2.482+.025*(x+7.5)-.155*(y-1.95)
        for y0, y1 in ((2.10, 2.52), (2.617, 3.145)):
            p, q = np.array((x, s*y0, top(y0))), np.array((x, s*y1, top(y1)))
            m.beam(p, q, .283, .076, "Keel", cut=.018)
            m.beam(p + Z*.022 - X*.08, q + Z*.022 - X*.08, .128, .072, "Steel" if i == 0 else "Slate", cut=.017)


def _fin(m, s):
    """Scarfed edge pieces, a painted inner vane, and a new swept fin tip."""
    def fin(u, chord, d=0.):
        front, back = -5.35-3.45*u, -8.55-1.80*u
        return np.array((front + (back-front)*chord, s*(4.72+1.24*u+d), 2.26+2.22*u))

    for side in (-1., 1.):
        out = norm((0., s*side, -side*.56))
        up = norm((0., s*.56, 1.))
        def plate(u, f, offset=0.):
            return fin(u, f, side*((.146-.1*u)*(1.-.37*(f-.26))+.012+offset))
        # Recessed centre spar and a lighter inset on the opposite side.
        _patch(m, plate, [(.268,.267), (.732,.276), (.732,.715), (.298,.76)], "Wave", out)
        _patch(m, lambda u, f: plate(u, f, .006),
               [(.357,.275), (.405,.275), (.447,.74), (.397,.74)], "Ceramic", out)
        emblem = plate(.568, .508, .026)
        crest(m, emblem, -s*side*X, up, .765, "Ceramic", "Copper")
        # Route a slim seam line to the formation light.
        p, q = fin(.302, .974, side*.029), fin(.945, .976, side*.022)
        m.beam(p, q, .056, .068, "Keel", cut=.011)
        p, q = fin(.786, .978, side*.055), fin(.934, .979, side*.049)
        m.beam(p, q, .047, .039, "Lamp", cut=.008)
    m.beam(fin(.18, 0.), fin(.982, 0.), .125, .133, "Keel", cut=.036)
    m.beam(fin(.38, -.013), fin(.96, -.019), .068, .102, "Steel", cut=.024)
    # A tapered fairing continues the rudder a little aft of the existing profile.
    m.loft([ring(fin(u, 1.03), X, Y, w, h, .033) for u,w,h in
            ((.025,.52,.137),(.28,.82,.171),(.724,.733,.13),(.995,.674,.068))], "Keel")
    m.beam(fin(.992, .03), fin(.992, 1.215), .121, .082, "Copper", cut=.022)
    m.beam(fin(.993, .724), fin(.993,1.19), .141, .086, "Keel", cut=.021)


def _nacelle(m, s):
    # Swept cheek intake extension, wrapped over the upper edge of the existing
    # recessed baffle. The opening remains dark and the deep intake remains visible.
    def collar(x, y, z, w, h, c):
        return ring((x, s*y, z), Y, Z, w, h, c)
    m.loft([collar(.86, 4.06, 1.848, 1.466, 1.046, .18),
            collar(2.36, 3.967, 1.717, 1.462, .963, .18),
            collar(3.26, 3.69, 1.843, 1.19, .345, .11),
            collar(3.80, 3.479, 1.71, 1.052, .183, .057)], "Wave")
    m.loft([collar(1.57, 4.008, 2.365, 1.031, .142, .056),
            collar(2.92, 3.77, 2.103, 1.108, .13, .05),
            collar(3.82, 3.476, 1.799, 1.045, .071, .029)], "Slate")
    m.beam((3.804,s*2.976,1.809), (3.804,s*3.957,1.809), .104, .069, "Steel", cut=.023)
    m.beam((2.554, s*4.634, 1.782), (3.75,s*3.985,1.712), .112, .144, "Copper", cut=.022)
    m.beam((2.51,s*4.618,1.606), (3.58,s*3.998,1.565), .102, .128, "Keel", cut=.021)
    m.beam((2.98,s*4.47,1.646), (3.44,s*4.189,1.633), .071, .051, "Lamp", cut=.017)
    # The split nacelle brow has removable service skins over the induction
    # channel. Keep their outline registered to both straight lofts above.
    def prow(x, v, h=.0):
        q = min(1., (x-1.57)/1.35)
        r = max(.0, (x-2.92)/.9)
        return np.array([x, s*(4.008-.238*q-.294*r+v), 2.436-.268*q-.334*r+h])
    for lo, hi, up, tone in ((1.619,2.881,norm((.199, .0, 1.)), "Keel"), (2.957,3.747,norm((.371, .0, 1.)), "Slate")):
        seam = [prow(x, v, .008) for x, v in (
            (lo,.21), (lo,-.166), (lo+.098,-.262), (hi-.115,-.262),
            (hi,-.149), (hi,.27), (hi-.098,.37), (lo+.171,.37))]
        m.plate(seam, up, .029, "Carbon",.006)
        inset = np.asarray(seam)*.937 + np.mean(seam, axis=0)*.063 + up*.017
        m.plate(inset, up, .02, tone, .008)
        for x in (lo+.148, hi-.146):
            for v in (-.166, .274):
                m.keeper(prow(x, v, .026), up, .021, "Steel")
        m.beam(prow(lo+.046, -.373, .002), prow(hi-.046, -.373, .002), .081,.032,"Wave",up,.011)
        if hi < 3.:
            for i in range(4):
                x = lo+.306+i*.201
                p, q = prow(x,-.125,.026), prow(x+.071,.241,.026)
                m.beam(p,q, .122,.021,"Seal",up,.006)
                m.beam(p-X*.027+up*.013,q-X*.027+up*.013,.039,.032,"Steel",up,.007)
        else:
            _latch(m, prow((hi+lo)*.5, .06, .026), Y, up, "Bronze")
    # Layered side pod housings. The seals and the vents use distinct depths.
    for x0, x1, tone in ((-.485, .94, "Wave"), (-2.925, -.625, "Slate"), (-5.88,-3.04,"Wave")):
        outer = [(x0,1.435), (x0+.24,1.163), (x1-.227,1.163), (x1,1.356),
                 (x1,1.797), (x1-.291,1.951), (x0+.347,1.951), (x0,1.824)]
        m.plate([(x, s*5.017, z) for x,z in outer], s*Y, .132, tone, .028)
        m.beam((x0+.21,s*5.011,1.991), (x1-.306,s*5.011,1.991), .064, .079, "Keel", cut=.015)
        for x in (x0+.193, x1-.193):
            m.keeper(np.array((x, s*5.017, 1.816)), s*Y, .024)
    # Reflective seams on the otherwise dark vertical facets above the wings.
    for x0, x1 in ((-5.66,-4.737),(-4.68,-2.89),(-2.83,-1.37),(-1.31,.412),(.466,1.15)):
        up = norm((.0,s*.818,.576))
        def shoulder(x, v, h=0.):
            return np.array([x,s*(4.913-.214*v),2.166+.267*v])+h*up
        seam = [(x0,.31),(x0+.085,.125),(x1-.123,.125),(x1,.42),(x1,.711),
                (x1-.096,.877),(x0+.1,.877),(x0,.636)]
        m.plate([shoulder(x,h,.015) for x,h in seam], up,.089,"Keel",.017)
        m.beam(shoulder(x0+.193,.166,.017), shoulder(x1-.184,.166,.017),
               .036,.024,"Steel",up,.005)
        for x in (x0+.15,x1-.15):
            m.keeper(shoulder(x,.52,.017), up, .024, "Bronze")
    for y in (3.407, 4.693):
        m.beam((-6.031, s*y, 2.473), (-1.09,s*y,2.473), .067, .071, "Wave", cut=.02)
        m.beam((-5.904, s*y, 2.513), (-4.53,s*y,2.513), .031, .026, "Steel")
        for x in (-5.68,-4.24,-2.82,-1.38):
            m.box((x, s*y, 2.474), (.173,.151,.066), "Steel", .028,.012)
    # Cooling gills run along the two channels of the original ventilation deck.
    for i in range(11):
        x = -5.022 + i*.29
        for h in (-1.,1.):
            p, q = (x, s*(4.05+h*.09), 2.443), (x+.125, s*(4.05+h*.424), 2.443)
            m.beam(p, q, .132,.074,"Keel",cut=.013)
            m.beam(np.array(p)+Z*.037-X*.04, np.array(q)+Z*.037-X*.04, .049,.024,"Steel",cut=.006)
    for x in (-5.295,-1.724):
        m.box((x,s*4.05,2.451),(.19,1.02,.081),"Slate",.038,.016)
        for v in (.379,-.379):
            m.keeper(np.array((x,s*(4.05+v),2.492)),Z,.033)
        m.box((x,s*4.05,2.497),(.056,.492,.031),"Bronze",.011,.006)
    m.box((.45, s*4.05, 2.468), (1.973, 1.185, .044), "Wave", .13, .011)
    pw.hatch(m, (-.03, s*4.05, 2.490), -Y, X, .86, .56, "Wave", cut=.07, screw=.015, pitch=.24, latches=2)
    m.beam((.964,s*3.517,2.501), (.964,s*4.581,2.501), .132, .046, "Steel", cut=.011)
    for sy in (3.621, 4.472):
        for sx in (-.368, .624, 1.201):
            m.pipe((sx,s*sy,2.48),(sx,s*sy,2.51),.032, "Steel", 8)

    # The ID rail is built outboard of the original dark stencil backing plate.
    m.box((-6.75, s*5.026, 1.566), (1.12,.073,.507), "Keel", .026, .013)
    m.beam((-7.216,s*5.068,1.758),(-6.236,s*5.068,1.758),.035,.046,"Copper")
    pw.sign(m, "heat", (-6.75, s*5.066, 1.585), -s*X, Z, .112, "Ceramic")
    pw.hazard(m, (-6.75, s*5.066, 1.408), -s*X, Z, .86, .036, "Copper")
    for sx in (-7.154,-6.348):
        m.pipe((sx,s*5.061,1.552),(sx,s*5.077,1.552),.032, "Bronze", 8)


def _spine(m, s):
    # Run an uninterrupted stripe down each of the three dorsal shoulder plates,
    # repeating their camber. Leave the central maintenance pocket open.
    stations = [
        (-6.62,-4.27,.885,2.884,2.916,.018), (-3.96,.915,.89,2.946,2.956,.012),
        (1.25,3.54,1.12,2.913,2.897,.013), (3.59,4.67,1.083,2.895,2.786,.017)]
    for i, (x0, x1, y, z0, z1, rise) in enumerate(stations):
        first = np.array([x0, s*y, z0+rise])
        last = np.array([x1, s*y, z1+rise])
        m.beam(first, last, .236, .05, "Wave", cut=.011)
        m.beam(first+Y*s*.17, last+Y*s*.17, .051, .04, "Steel", cut=.009)
        if i < 2:
            m.beam(first+Y*s*.277, last+Y*s*.277, .086, .04, "Keel", cut=.011)
    # At the stern an inset running light passes between the radiators.
    m.beam((-6.322,s*.114,3.015),(-4.20,s*.114,3.015),.029,.024,"Steel")
    m.beam((-6.201,s*.052,3.02),(-5.239,s*.052,3.02),.036,.032,"Cool")
    for x in (-3.27,-2.93,-2.59,-2.25):
        p = np.array([x, s*1.45, 2.907])
        q = np.array([x-.117, s*1.965, 2.545])
        m.beam(p,q,.211,.058,"Seal",cut=.017)
        m.beam(p-X*.067+Z*.026,q-X*.067+Z*.026,.048,.057,"Steel",cut=.012)
    p = np.array((-.759,s*1.461,2.913))
    q = np.array((-.84,s*2.09,2.48))
    m.beam(p,q,.291,.054,"Keel",cut=.022)
    m.beam(p+X*.226,q+X*.226,.079,.042,"Wave",cut=.013)
    # Fair the leading shoulders down toward the nacelles.
    m.loft([ring((x, s*y, z), Y, Z, w, h, c)
            for x,y,z,w,h,c in ((-1.14,2.686,2.42,.826,.14,.049),(.39,2.69,2.423,.98,.157,.052),
                                (1.61,2.665,2.356,1.177,.132,.041),(2.327,2.585,2.195,.759,.108,.042))], "Wave")
    for i in range(4):
        m.beam((-1.+i*.235,s*2.425,2.491),(-.89+i*.235,s*2.947,2.491),.135,.059,"Keel",cut=.018)
    m.beam((1.45,s*2.127,2.454),(1.68,s*3.136,2.437),.111,.046,"Ceramic",cut=.015)
    # A removable backbone cover and the two fairing runs beside it. The
    # offsets are taken at the same stations as the original hull loft.
    def flank(x,y,h=.0):
        z = np.interp(x,(-6.73,-6.26,-5.11,-4.24,-3.97,-1.69,1.,1.29,2.77,3.33,4.,4.69),
                      (2.809,2.831,2.874,2.896,2.917,2.931,2.917,2.886,2.865,2.809,2.717,2.622))
        return np.array((x,s*y,z-(y-1.39)*(.704 if x<3.5 else .77)+.013+h))
    for i,(x0,x1,cap,paint) in enumerate((
            (-6.32,-4.363,1.816,"Slate"),(-2.013,-1.024,1.984,"Ceramic"),
            (-.256,.898,1.971,"Ceramic"),(1.298,2.808,1.966,"Slate"),(2.886,4.55,1.835,"Keel"))):
        up = norm((.143 if i==4 else .0,.70*s,1.))
        shell = np.array([flank(x,y) for x,y in (
            (x0,1.55),(x0+.114,1.441),(x1-.133,1.441),(x1,1.582),
            (x1,cap-.134),(x1-.141,cap),(x0+.193,cap),(x0,cap-.163))])
        m.plate(shell,up,.071,"Carbon",.009)
        m.plate(shell*.966 +shell.mean(axis=0)*.034+up*.014,up,.022,paint,.009)
        for x in (x0+.166,x1-.168):
            for y in (1.52,cap-.071):
                m.keeper(flank(x,y,.02),up,.021)
        cx = (x0+x1)*.5
        if i in (0,1,3):
            _latch(m,flank(cx,(cap+1.44)*.5,.021),X,up,"Slate" if i==1 else "Bronze")
        elif i==2:
            # Ground supply: power on the port shoulder, air on the other.
            tangent = -s*X
            over = np.cross(up,tangent)
            for u in (-.17,.17) if s>0 else (0.,):
                pw.port(m,flank(cx,1.70,.020)+u*tangent,tangent,over,.070 if s>0 else .104)
            pw.sign(m,"power" if s>0 else "air",flank(cx,1.70,.024)+.385*tangent*s,tangent,over,.085,"Keel")
        else:
            for j in range(6):
                x = x0+.37+j*.157
                a,b = flank(x,1.52,.027),flank(x-.064,1.769,.027)
                m.beam(a,b,.095,.034,"Seal",up,.011)
                m.beam(a+up*.021+X*.032,b+up*.021+X*.032,.038,.028,"Steel",up,.004)
    # Paired charge plugs on the aft pylon, with a raised rim and a
    # heat-shielded feed running down the centre to the radiator.
    for y in (2.267,2.868):
        up = norm((-.019,s*.155,1.))
        p = np.array([-7.267,s*y,2.504-.155*(y-1.95)])
        for r,d0,d1,finish in ((.139,-.066,.015,"Carbon"),(.104,.014,.059,"Steel"),
                                 (.086,.038,.067,"Seal"),(.064,.057,.073,"Bronze")):
            m.pipe(p+up*d0,p+up*d1,r,finish,16)
        m.keeper(p+.073*up,up,.037,"Steel")
    a,b = np.array((-7.303,s*2.56,2.424)),np.array((-5.38,s*2.56,2.478))
    m.beam(a,b,.085,.076,"Keel",Z,.022)
    m.pipe(a+Z*.041,b+Z*.041,.024,"Bronze")
    for u in (.016,.421,.94):
        m.box((1.-u)*a+u*b+Z*.037,(.073,.114,.088),"Steel",.013,.007)


def _ramp():
    """Both faces are authored in the existing deployed ramp's model space."""
    m = Mesh()
    hinge = np.array((-6.78,0.,0.))
    down = norm((-4.34,0.,-1.45))
    up = norm((-1.45,0.,4.34))

    def at(run, y, z):
        return hinge + down*run + Y*y + up*z

    def panel(loop, z, depth, paint, edge=.004):
        m.plate([at(run,y,z) for run,y in loop], up if z >= 0. else -up, depth, paint, edge)

    # The ground side becomes the rear pressure door. Its XZ scale telescopes
    # to 52% in the stowed pose, so labels are stretched along the run here.
    panel([(.17,-.735), (3.36,-.735), (3.8,-.481), (3.8,.481), (3.36,.735), (.17,.735)], -.174,.083,"Seal",.014)
    panel([(.361,-.58),(3.457,-.58),(3.67,-.321),(3.67,.321),(3.457,.58),(.361,.58)],-.201,.061,"Wave",.017)
    panel([(1.593,-.53),(3.18,-.53),(3.456,-.321),(3.456,.321),(3.18,.53),(1.593,.53)],-.216,.027,"Keel")
    panel([(1.70,-.44),(2.37,-.44),(2.37,.44),(1.70,.44)],-.224,.012,"Slate")
    panel([(2.43,-.44),(3.11,-.44),(3.32,-.27),(3.32,.27),(3.11,.44),(2.43,.44)],-.224,.012,"Slate")
    for s in (-1.,1.):
        # Continuous hinge reinforcement and recessed latches, visible from aft.
        m.beam(at(.31,s*.71,-.16),at(3.124,s*.71,-.16),.135,.122,"Steel",up=up,cut=.025)
        m.beam(at(.53,s*.707,-.225),at(2.975,s*.707,-.225),.061,.04,"Keel",up=up,cut=.01)
        for run in (.626,2.82):
            panel([(run-.186,s*.533),(run+.186,s*.533),(run+.186,s*.823),(run-.186,s*.823)],
                  -.257,.116,"Slate",.022)
            m.beam(at(run,s*.576,-.265),at(run,s*.754,-.265),.059,.048,"Bronze",up=up,cut=.013)
        # Walking surface. Reuse the original grating and paint its raised edge.
        for i in range(9):
            run = .275 + .502*i
            m.beam(at(run-.135,s*.911,.017),at(run+.135,s*.911,.017),.053,.013,"Copper",up=up,cut=.005)
            m.beam(at(run-.014,s*.365,.021),at(run-.014,s*.79,.021),.03,.01,"Seal",up=up)
        # Egress arrows rise no more than 25 mm above the existing walkable leaf.
        for run in (1.28, 2.28, 3.29):
            _patch(m,lambda u,v:at(u,v,.027),
                   [(run+.099,0.),(run-.064,s*.239),(run+.006,s*.239),(run+.169,0.)],"Ceramic",up)
    for i in range(4):
        run = .673+i*.185
        m.beam(at(run,-.48,-.222),at(run,.48,-.222),.091,.079,"Keel",up=up,cut=.017)
        m.beam(at(run+.025,-.432,-.262),at(run+.025,.432,-.262),.036,.015,"Slate",up=up)
    return m


def lamp_strip(m, a, b, wide, out, cells, side=None):
    """A diode lamp from a to b: raised dark bezel, a clip at both ends and separate lit cells sunk between them."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    along = norm(b-a)
    out = np.asarray(out, float)
    side = np.cross(along, out) if side is None else np.asarray(side, float)
    long = float(np.linalg.norm(b-a))
    middle = (a+b)*.5
    axes = np.array([side, along, out])
    m.box(middle, (wide+.020, long+.030, .010), "Seal", .004, .002, axes)
    for k in (-1., 1.):
        m.box(middle+side*k*(wide*.5+.006)+out*.009, (.008, long+.026, .016), "Keel", .003, .002, axes)
        m.box(middle+along*k*(long*.5+.007)+out*.010, (wide+.022, .018, .019), "Steel", .004, .002, axes)
    pitch = long/cells
    for i in range(cells):
        m.box(a+along*(i+.5)*pitch+out*.0085, (wide, pitch-.007, .007), "Lamp", .003, .002, axes)


def _entry_half(m, s):
    # Cockle shells flank the ramp arc. The hydraulic piston and toe stay clear
    # through their full travel. The inboard face starts outside the 2.38 m leaf.
    def p(y,z,x=-7.191):
        return (x,s*y,z)
    loop = [p(1.215,.239),p(1.215,2.156),p(1.419,2.42),p(1.724,2.31),
            p(2.016,1.825),p(2.132,.631),p(1.865,.142),p(1.464,.118)]
    m.plate(loop, -X,.253,"Slate",.046)
    m.plate([p(y,z,-7.222) for y,z in ((1.298,.441),(1.298,2.05),(1.471,2.267),(1.759,2.093),
                                (1.951,1.728),(2.027,.693),(1.777,.285),(1.48,.251))],-X,.111,"Keel",.033)
    m.plate([p(y,z,-7.261) for y,z in ((1.352,.665),(1.405,1.777),(1.611,1.943),(1.851,1.705),
                                       (1.885,.712),(1.656,.54))],-X,.082,"Wave",.022)
    m.beam(p(1.475,.412,-7.259),p(1.823,.635,-7.259),.091,.093,"Copper",cut=.02)
    m.beam(p(1.438,.651,-7.292),p(1.438,1.75,-7.292),.065,.083,"Seal",up=Y,cut=.012)
    lamp_strip(m, p(1.438,.700,-7.336), p(1.438,1.700,-7.336), .034, -X, 14)
    for k in range(5):
        m.beam(p(1.569,.783+k*.083,-7.28),p(1.804,.838+k*.083,-7.28),.059,.042,"Seal",cut=.011)
    for z in (.295,1.892):
        m.pipe(p(1.393,z,-7.217),p(1.393,z,-7.263),.047,"Steel",10)
    # Boarding control recessed at a standing person's eye level. Status follows
    # the real interlock rather than pulsing while the ship is parked.
    m.box(p(1.682,1.497,-7.29),(.107,.29,.379),"Seal",.028,.017)
    m.box(p(1.682,1.497,-7.35),(.036,.247,.33),"Slate",.012,.006)
    m.box(p(1.682,1.575,-7.371),(.024,.212,.12),"Seal",.009,.003)
    pw.sign(m,"ramp",p(1.682,1.575,-7.386),-Y,Z,.078,"Cool")
    m.box(p(1.682,1.453,-7.376),(.028,.163,.047),"Lock",.008,.003)
    m.box(p(1.682,1.389,-7.376),(.028,.163,.047),"Amber",.008,.003)
    m.beam(p(1.22,2.096,-7.277),p(.968,2.544,-7.277),.209,.14,"Keel",cut=.041)
    m.beam(p(1.219,2.122,-7.397),p(.983,2.505,-7.397),.04,.06,"Copper",cut=.012)


def _entry(m):
    # Raised tail spine and the recessed loading light over the pressure door.
    m.box((-5.21,0.,2.922),(2.91,.425,.137),"Keel",.086,.019)
    m.box((-5.234,0.,2.996),(2.508,.302,.038),"Seal",.061,.009)
    m.loft([ring((x,0.,z),Y,Z,w,h,c) for x,z,w,h,c in
            ((-6.356,2.809,2.054,.164,.061),(-6.91,2.852,2.22,.217,.068),
             (-7.565,2.789,2.23,.34,.086),(-7.836,2.739,2.12,.228,.062))],"Wave")
    m.box((-7.82,0.,2.747),(.116,1.864,.177),"Keel",.045,.022)
    for s in (-1.,1.):
        lamp_strip(m, (-7.880,s*.631-.250,2.746), (-7.880,s*.631+.250,2.746), .052, -X, 9)
        m.box((-7.859,s*.982,2.752),(.054,.145,.167),"Copper",.013,.012)
        for i in range(4):
            m.box((-7.247,s*(.43+i*.143),2.951),(.644,.085,.049),"Keel",.024,.009)
    crest(m,np.array((-7.888,0.,2.748)),-Y,Z,.234,"Ceramic","Copper")
    # Read through the real opening, even on the deployed ramp.
    m.box((-7.03,0.,2.189),(.128,.780,.128),"Seal",.026,.012)
    m.box((-7.096,0.,2.189),(.010,.748,.100),"Keel",.016,.003)
    crest(m,np.array((-7.102,0.,2.189)),-Y,Z,.090,"Ceramic","Copper")
    for s in (-1.,1.):
        lamp_strip(m,(-7.100,s*.200-.105,2.189),(-7.100,s*.200+.105,2.189),.018,-X,6)
        m.keeper(np.array((-7.101,s*.366,2.189)),-X,.007,"Steel",6)


def _interior(m):
    # Keep the centre clear for crew, bulkhead doors, and the cargo grid.
    for x,z,label in ((-1.055,2.371,"turbine"),(4.41,2.239,"compass")):
        m.box((x,0.,z),(.097,.560,.112),"Seal",.022,.009)
        pw.sign(m,label,(x-.053,0.,z),-Y,Z,.074,"Lamp",.075)
        for s in (-1.,1.):
            m.box((x-.04,s*.244,z),(.030,.022,.066),"Copper",.006,.004)
    for s in (-1.,1.):
        # Door jamb grab handles and dark mounting shoes on the cargo side.
        for x,z in ((-1.049,1.01),(4.357,1.01)):
            a = np.array([x,s*.744,z])
            for k in (-1.,1.):
                b = a + Z*k*.334
                m.box(b+X*.028,(.167,.112,.16),"Slate",.029,.012)
                m.pipe(b+X*.005,b-X*.111,.029,"Steel",10)
            m.pipe(a-Z*.337-X*.111,a+Z*.337-X*.111,.028,"Copper",12)
            m.pipe(a-Z*.171-X*.111,a+Z*.171-X*.111,.033,"Keel",12)
        # Gussets over the ramp: the frame is chamfered, the hold is not, and the sky stood in both corners.
        m.loft([np.array([(x,s*y,z) for y,z in ((.93,2.335),(1.19,2.335),(1.19,2.045))]) for x in (-6.70,-6.66)],"Keel")
        # A continuous floor edge in the airlock and low warm aisle indicators.
        m.beam((-6.54,s*.82,.009),(-4.99,s*.82,.009),.037,.022,"Bronze",cut=.006)
        for x in (-6.35,-5.87,-5.39):
            m.beam((x,s*.82,.022),(x+.203,s*.82,.022),.027,.014,"Lamp",cut=.005)
        m.box((-5.839,s*1.087,1.545),(.360,.052,.104),"Keel",.012,.005)
        pw.sign(m,"crate",(-5.839,s*1.058,1.545),s*X,Z,.070,"Ceramic",.075)



def _rail(m, points, width, height, paint, up=Z, cut=.0):
    for start, end in zip(points, points[1:]):
        m.beam(start, end, width, height, paint, up, cut)


def _nose(m, s):
    # Paired sensor housings flare from the lower chine. Light wells have a
    # rim, individual lenses and a black interior visible in side profile.
    def bar(x, y, z, w, h):
        return ring((x, s*y, z), Y, Z, w, h, .19*h)
    m.loft([bar(9.28, 1.51, .242, .14, .265), bar(10.58, 1.524, .263, .34, .358),
            bar(11.85, 1.255, .264, .39, .289), bar(12.32, 1.122, .264, .34, .241),
            bar(12.49, 1.074, .264, .256, .19)], "Keel")
    m.loft([bar(9.29, 1.54, .445, .18, .173), bar(10.56, 1.531, .418, .361, .128),
            bar(11.91, 1.226, .376, .377, .1), bar(12.42, 1.093, .348, .248, .063)], "Slate")
    m.beam((10.62, s*1.681, .456), (12.3, s*1.265, .382), .063, .045, "Slate", cut=.008)
    m.sleeve([bar(12.422, 1.083, .262, .316, .212), bar(12.54, 1.083, .262, .288, .194)],
             [bar(12.422, 1.083, .262, .236, .153), bar(12.54, 1.083, .262, .22, .132)], "Steel", "Seal")
    m.box((12.49, s*1.083, .262), (.028, .256, .151), "Seal")
    for y in (1.034, 1.127):
        p = np.array((12.502, s*y, .27))
        m.pipe(p, p + .016*X, .043, "Keel", 16)
        m.pipe(p + .015*X, p + .02*X, .032, "Lamp", 16)
    # Aft-pointing position pip and sweep of radiator fins on the cheek.
    right = -s*norm((1., -s*.224, 0.))
    normal = np.cross(right, Z)
    basis = np.array([right, Z, normal])
    p = np.array((11.278, s*1.591, .256))
    m.box(p, (1.206, .172, .116), "Seal", .049, .014, basis)
    for t in np.linspace(-.456, .456, 14):
        v = p+t*right+normal*.057
        m.beam(v-.06*Z-.012*right, v+.06*Z+.012*right, .037, .022, "Slate", normal, .006)
    m.beam((9.79, s*1.64, .293), (10.57, s*1.693, .293), .05, .114, "Seal", cut=.019)
    m.beam((9.87, s*1.672, .293), (10.39, s*1.698, .293), .02, .054, "Port" if s > 0 else "Stbd")
    # Split a single tooth of petrol paint around a ceramic hairline. These
    # coordinates follow the outer and inner facets of the original glacis.
    def hood(x, t, lift=0.):
        xs = [9.28, 10.75, 12.25, 13.45]
        y = np.interp(x, xs, [1.117, .98, .74, .48])
        z = np.interp(x, xs, [.7176, .60, .48, .38])
        return np.array([x, s*y*(.74+.30*t), z+.057+lift])
    _patch(m, hood, [(9.46, .028), (9.46, .90), (10.54, .90), (10.82, .03)], "Wave")
    _patch(m, hood, [(10.58, .90), (10.86, .03), (10.945, .03), (10.665, .90)], "Keel")
    for x0, x1 in ((9.45, 10.70), (10.77, 12.213), (12.28, 12.60)):
        m.beam(hood(x0, .035), hood(x1, .035), .041, .027, "Keel", cut=.006)
    # Three keyed latches trace the exterior edge of the service bay.
    for x in (9.78, 9.98, 10.18):
        a = hood(x, .36, .011)
        b = hood(x-.06, .74, .011)
        m.beam(a, b, .066, .037, "Seal", cut=.01)
        m.beam(a+.017*Z, b+.017*Z, .039, .021, "Steel", cut=.005)
    m.loft([bar(9.26, .68, .734, .155, .098), bar(10.7, .573, .647, .147, .067),
            bar(12.38, .421, .498, .112, .057), bar(12.60, .395, .479, .104, .056)], "Keel")
    # wyvern_prow.face closes the end of the nose.
    # The removable ceramic cheeks wrap onto the *outer* facets, angled
    # down toward the lamps. A gap between spans follows each change in
    # section of the original prow. Leave the inner livery visible above.
    def chine(x, v, h=.0):
        xs = [9.28,10.75,12.25,13.45]
        y0 = np.interp(x,xs,(1.162,1.019,.770,.5))
        y1 = np.interp(x,xs,(1.661,1.48,1.15,.737))
        z0 = np.interp(x,xs,(.757,.64,.52,.42))
        z1 = np.interp(x,xs,(.585,.49,.403,.346))
        return np.array((x,s*(y0+v*(y1-y0)),z0+v*(z1-z0)+h))
    for i,(x0,x1) in enumerate(((9.398,10.731),(10.776,12.224))):
        up = norm((.127 if i==0 else .149, s*(.342-.015*i),1.))
        end = .847 if i<2 else .729
        surface = np.asarray([chine(x,v,.015) for x,v in (
            (x0,.204),(x0+.063,.067),(x1-.117,.067),(x1,.20),(x1,end-.142),
            (x1-.091,end),(x0+.077,end),(x0,end-.097))])
        m.plate(surface,up,.041,"Keel",.007)
        m.plate(.967*surface+.033*surface.mean(axis=0)+.009*up,up,.016,"Ceramic",.007)
        for x in (x0+.135, x1-.135):
            m.keeper(chine(x,.405,.026), up, .021 if i<2 else .016)
        if i==0:
            _latch(m, chine(x0+.52,.44,.026), X, up, "Steel",.87)
            for j in range(3):
                edge = x0+.91+j*.065
                m.beam(chine(edge,.189,.026), chine(edge-.051,.66,.026),.024,.011,"Copper",up,.003)
        if i==1:
            a,b = chine(11.1,.468,.024), chine(11.891,.468,.024)
            m.beam(a,b,.055,.019,"Slate",up,.006)
            m.beam(a+up*.01+.185*(b-a),b+up*.01,.032,.013,"Keel",up,.004)
    # Use the dark central spine for the two antenna windows and ceramic
    # registration ticks. Their paired bezels follow the broad tapered hood.
    for x, y, z, radius in ((10.244,.407,.784,.089),(11.058,.263,.684,.054)):
        up = norm((.112,.0,1.))
        center = np.array([x,s*y,z])
        for base, height, r, paint in ((-.049,.017,1.22,"Seal"),(.016,.035,1.,"Steel"),
                                        (.031,.038,.83,"Keel"),(.037,.042,.61,"Wave")):
            m.pipe(center+up*base, center+up*height, radius*r, paint,20)
        m.pipe(center+up*.042,center+up*.044,radius*.27,"Cool",16)


def _side(m, s):
    # The factory stencil cards become an equipment door with its louvres, and the canopy release.
    p = np.array([3.62, s*2.296, 1.94])
    right, out = -s*X, s*Y
    basis = np.array([right, Z, out])
    m.box(p-.096*out, (1.39, .373, .244), "Keel", .071, .019, basis)
    pw.hatch(m, p-.215*right+.032*out, right, Z, .80, .276, "Slate", cut=.034, screw=.0095, pitch=.19, latches=2)
    pw.slats(m, p+.425*right+.032*out, right, Z, .36, .276, 8, "Slate", lean=.22)
    for u in (-.65, .65):
        m.pipe(p+.022*out+u*right, p+.031*out+u*right, .022, "Steel", 8)
    # Canopy rescue release and angled sweep of paint.
    p = np.array([7.25, s*1.922, .46])
    right = -s*norm((1., -s*.17, 0.))
    out = np.cross(right, Z)
    basis = np.array([right, Z, out])
    m.box(p-.034*out, (.752, .239, .123), "Seal", .042, .014, basis)
    m.box(p+.031*out, (.677, .17, .024), "Keel", .021, .004, basis)
    pw.arrows(m, p+.047*out-.105*right, right, Z, .066, 5, "Ceramic")
    m.box(p+.224*right+.051*out, (.177, .117, .049), "Copper", .019, .005, basis)
    m.box(p+.224*right+.076*out, (.119, .052, .018), "Seal", .009, .003, basis)
    def cheek(x, t, lift=.0):
        # Linear panels loft aftwards from the windshield sill.
        xs = [4.88, 6.45, 7.95, 9.22]
        y0 = np.interp(x, xs, [2.273, 1.889, 1.647, 1.518])
        y1 = np.interp(x, xs, [2.446, 2.045, 1.804, 1.677])
        z0 = np.interp(x, xs, [.255, .215, .183, .148])
        z1 = np.interp(x, xs, [.853, .784, .688, .578])
        return np.array([x, s*(y0+t*(y1-y0)+.01+lift), z0+t*(z1-z0)])
    for x0, t0, x1, t1 in [(4.947, .084, 6.45, .084), (6.45, .084, 6.545, .084)]:
        _patch(m, cheek, [(x0, t0), (x0, .78), (x1, .78), (x1, t1)], "Wave", s*Y)
    _patch(m, cheek, [(6.545, .084), (6.545, .78), (6.555, .78), (6.85, .084)], "Wave", s*Y)
    _patch(m, cheek, [(6.599, .78), (6.896, .084), (6.981, .084), (6.68, .78)], "Slate", s*Y)
    right = -s*norm((1., -.25*s, -.035))
    up = norm(Z-right[2]*right+.28*s*Y)
    crest(m, cheek(5.64, .433, .012), right, up, .587, "Ceramic", "Copper")
    # Tripartite canopy plates. Keel masks wrap the base of the clear panels,
    # plus a narrow titanium inlay. No diagonal rails cross the windshield.
    sill = np.array([(9.25, s*1.54, .56), (8.15, s*1.68, .66), (6.65, s*1.88, .76),
                     (5.55, s*2.14, .82), (4.85, s*2.36, .84)])
    mid = np.array([(9.20, s*1.08, .74), (8.10, s*1.26, 1.18), (6.60, s*1.46, 1.66),
                    (5.55, s*1.70, 1.94), (4.85, s*1.88, 2.04)])
    top = np.array([(6.52, s*.92, 2.26), (5.50, s*1.04, 2.54), (4.85, s*1.10, 2.68)])
    _rail(m, mid+s*Y*.037, .068, .074, "Keel", cut=.018)
    _rail(m, mid+s*Y*.063+.018*Z, .032, .042, "Steel", cut=.008)
    _rail(m, sill*.76+mid*.24+s*Y*.055, .058, .062, "Keel", cut=.011)
    _rail(m, top+.024*Z, .109, .091, "Keel", cut=.023)
    _rail(m, top+.059*Z, .04, .044, "Keel", cut=.008)
    for i in (2, 3, 4):
        _rail(m, [sill[i]+s*Y*.067, mid[i]+s*Y*.067, top[i-2]+s*Y*.064],
              .156 if i == 4 else .103, .081, "Keel", X, .024)
    # Intakes and deflectors on the organic transition from canopy to spine.
    def inset(x, t, up=.0):
        i = 2 if x>=6.60 else 3 if x>=5.55 else 4
        f = (x-mid[i,0])/(mid[i-1,0]-mid[i,0])
        a = sill[i]*(1.-f)+sill[i-1]*f
        b = mid[i]*(1.-f)+mid[i-1]*f
        return a*(1.-t)+b*t+Y*s*((.118,.096,.062)[i-2]+up)
    patch = [inset(5.677, .345), inset(5.677, .88), inset(6.448, .88),
             inset(6.448, .559), inset(6.24, .345)]
    m.plate(patch, s*Y, .098, "Seal", .017)
    for x in np.arange(5.76, 6.39, .097):
        p,q = inset(x, .425 if x < 6.246 else .607, .014), inset(x+.036, .801, .014)
        m.beam(p,q,.063, .046, "Keel", X, .009)
        m.beam(p+Y*s*.034,q+Y*s*.034,.029, .027, "Steel", X, .006)
    _patch(m, lambda x, t: inset(x, t, .028), [(5.76,.361), (6.157,.361),
                                              (6.191,.398), (5.766,.398)], "Copper", s*Y)
    # The avionics run underneath the pilot's side glass. A shallow cover
    # follows the window sill. The aft cover is a separate, locked skin.
    for i, (x0,x1) in enumerate(((6.758,7.914),(5.009,5.43))):
        up = norm((.196,.883*s,.467))
        skin = np.array([inset(x,h) for x,h in (
            (x0,.41),(x0+.077,.351),(x1-.121,.351),(x1,.46),
            (x1,.753),(x1-.106,.886),(x0+.087,.886),(x0,.799))])
        m.plate(skin,up,.087,"Carbon",.009)
        m.plate(skin*.931+skin.mean(axis=0)*.069+up*.017,up,.024,"Slate",.011)
        for x in (x0+.104,x1-.11):
            for h in (.46,.775):
                m.keeper(inset(x,h,.022),up,.021 if i==0 else .015)
        if i==0:
            _latch(m, inset(x0+.353,.592,.026), X, up, "Bronze", .804)
            for k in range(4):
                x = x0+.741+k*.053
                m.beam(inset(x,.469,.027),inset(x-.084,.749,.027),.022,.015,
                       "Wave" if k<3 else "Copper",up,.004)
        else:
            m.beam(inset(x0+.118,.61,.022),inset(x1-.123,.61,.022),.051,.042,"Lamp",up,.012)
    # Pressed ribs across the roof just behind the canopy. The broad
    # facets angle down towards the sides so the skin can drain freely.
    up = norm((.303,.117*s,1.))
    def crown(x,y,h=.0):
        z = np.interp(x,(4.85,5.12,5.55,5.94,6.18,6.44,6.51),
                      (2.803,2.782,2.684,2.562,2.487,2.405,2.383))
        return np.array([x,s*y,z-.121*y+.014+h])
    for y in (.159,.789):
        for x0,x1 in ((4.895,5.508),(5.599,6.43)):
            m.beam(crown(x0,y),crown(x1,y),.049,.043,"Keel",up,.011)
            m.beam(crown(x0+.087,y,.015),crown(x1-.129,y,.015),.025,.024,"Steel",up,.007)
    for x in (5.14,5.298,5.456):
        m.beam(crown(x,.229),crown(x-.024,.722),.119,.067,"Keel",up,.017)
        m.beam(crown(x+.015,.251,.038),crown(x-.009,.690,.038),.049,.025,"Slate",up,.009)
    # Rim around the ejectable escape panel ends where it meets the glass.
    seal = [crown(x,y) for x,y in ((5.654,.252),(6.302,.252),(6.396,.326),
                                  (6.396,.614),(6.28,.701),(5.654,.701))]
    m.plate(seal,up,.054,"Seal",.007)
    m.plate(.923*np.array(seal)+.077*np.mean(seal,axis=0)+up*.022,up,.025,"Slate",.011)
    for x in (5.776,6.226):
        for y in (.341,.621):
            m.keeper(crown(x,y,.022),up,.023)
    _latch(m,crown(5.992,.471,.024),X,up,"Copper")



def mfd_frame(s):
    """Match BuildCockpitMfds in SpaceShip.cpp. s=+1 on the port/left screen."""
    eye = np.array([6.66, 0., 1.32])
    center = eye + (.66, s*.23, -.25)
    front = norm(eye - center)
    right = norm(np.cross(Z, front))
    up = np.cross(front, right)
    return center, right, up, front


def _cockpit_side(m, s):
    # A deep matte shroud folds around the live 34 x 22 cm glass, with a
    # narrow reveal at the screen and an arched top sunshade. The lower
    # instrument housing extends all the way back into the original console.
    p, right, up, front = mfd_frame(s)
    def at(u, v, w):
        return p + u*right + v*up + w*front
    def loop(w, width, height, cut):
        return ring(at(0., 0., w), right, up, width, height, cut)
    m.loft([loop(-.166, .263, .17, .026), loop(-.083, .355, .222, .029),
            loop(-.051, .376, .255, .016), loop(-.022, .376, .255, .016)], "Keel")
    m.sleeve([loop(-.023, .379, .257, .016), loop(.002, .38, .257, .016),
              loop(.007, .372, .25, .014)],
             [loop(-.023, .344, .224, .002), loop(.002, .344, .224, .002),
              loop(.007, .35, .229, .004)], "Carbon")
    m.sleeve([loop(-.029, .38, .258, .016), loop(-.021, .382, .26, .016)],
             [loop(-.029, .35, .223, .006), loop(-.021, .35, .223, .006)], "Bronze")
    # Quarter-turn fasteners and copper tab on the outboard side.
    for u in (-.179, .179):
        for v in (-.114, .114):
            m.pipe(at(u, v, .005), at(u, v, .0085), .0038, "Steel", 8)
            m.beam(at(u-.0021, v-.001, .0085), at(u+.0021, v+.001, .0085),
                   .0012, .0011, "Seal", front)
    m.beam(at(-s*.182, -.081, .005), at(-s*.182, -.033, .005), .008, .009, "Copper", front, .002)
    # The thin instrument lip carries a flush annunciator in the brow mesh.
    m.beam(at(-.021, -.074, -.05), (7.623, s*.305, .82), .163, .096, "Slate", cut=.026)
    m.beam(at(.086, -.092, -.067), (7.608, s*.277, .826), .059, .053, "Keel", cut=.013)
    # Join the live display plinth to the outboard carriage with two distinct
    # layers of formed metal and an anti-glare brow. Keep below the windscreen.
    def section(x, y, z, w, h):
        return ring((x, s*y, z), Y, Z, w, h, .02)
    m.loft([section(7.37, .511, .859, .113, .095), section(7.63, .471, .876, .494, .292),
            section(7.894, .589, .855, .747, .259), section(8.171, .718, .798, .574, .235)], "Keel")
    m.loft([section(7.532, .474, .967, .4, .08), section(7.81, .566, 1.02, .694, .078),
            section(8.094, .725, .945, .551, .074)], "Seal")
    # Continuous pressure glass. Retention stays below the sill.
    p = np.array((7.562, s*.573, .88))
    front = norm((-1., -s*.68, .49))
    right = norm(np.cross(Z, front))
    up = np.cross(front, right)
    basis = np.array([right, up, front])
    m.box(p, (.24, .136, .049), "Slate", .027, .008, basis)
    m.box(p+.027*front, (.222, .121, .017), "Seal", .023, .003, basis)
    for i in (-1., 0., 1.):
        c = p+i*.067*right+front*.035
        m.pipe(c, c+.016*front, .027, "Keel", 20)
        m.pipe(c+.013*front, c+.018*front, .025, "Bronze" if i == 0. else "Steel", 20)
        m.pipe(c+.018*front, c+.027*front, .022, "Seal", 18)
        m.beam(c+.027*front+.006*up, c+.027*front+.019*up, .003, .003, "Lamp", front)
        m.box(c-.043*up, (.038, .007, .006), "Cool" if i == 0. else "Wave", .001, .001, basis)


def _jambs(m, s):
    # A crash bar on the bridge side of each canopy jamb. Kept outboard of
    # the occupied consoles and anchored into the original frame.
    m.beam((5.08, s*1.388, 1.981), (5.145, s*1.636, 1.443), .054, .048, "Slate", X, .014)
    for y, z in ((1.388, 1.981), (1.636, 1.443)):
        m.beam((5.053, s*y, z), (5.053, s*(y+.395), z), .076, .078, "Keel", cut=.015)
    m.beam((5.098, s*1.439, 1.871), (5.135, s*1.581, 1.561), .061, .057, "Copper", X, .012)


def _cockpit(m):
    # Central dark optical cradle behind the original projected ring. The
    # centre crease stops below the roadstead, clear of the live HUD ladder.
    m.loft([ring((7.738, 0., .983), Y, Z, .317, .267, .033),
            ring((7.769, 0., .985), Y, Z, .336, .28, .036),
            ring((7.925, 0., .924), Y, Z, .637, .224, .055),
            ring((8.279, 0., .785), Y, Z, 1.248, .157, .041)], "Seal")
    m.beam((7.728, -.116, 1.118), (7.728, .116, 1.118), .048, .026, "Keel", cut=.008)
    for s in (-1., 1.):
        m.beam((7.732, s*.151, 1.072), (7.83, s*.415, 1.008), .096, .074, "Keel", cut=.018)
        m.beam((7.824, s*.433, .993), (8.126, s*1.118, 1.023), .144, .091, "Keel", cut=.019)
        m.beam((7.825, s*.427, 1.023), (8.127, s*1.113, 1.053), .087, .055, "Seal", cut=.014)
        for i in range(3):
            p = np.array([7.935+.028*i, s*(.701+.062*i), 1.074+.002*i])
            m.beam(p, p+X*.066-Y*s*.028, .021, .015, "Slate", cut=.004)
        m.beam((8.094, s*.927, 1.009), (8.42, s*1.128, .972), .158, .095, "Seal", cut=.016)
        m.beam((7.971, s*.837, 1.002), (8.036, s*.985, 1.012), .015, .028, "Cool", cut=.004)


# The M7 service drawer sits immediately outboard of the adjoining avionics and
# cooling bays. Components face port. Translation keeps the cover clear of both
# the head of a mechanic standing close and the inlet directly overhead.
SERVICE_CENTER = np.array((3.25, 2.76, .15))
SERVICE_BASIS = np.array([-X, Z, Y])
SERVICE_TRAVEL = np.array([0., .024, -.743])


def _service_point(u, v, depth):
    return SERVICE_CENTER + np.array([-u, depth, v])


def _service_face():
    m = Mesh()
    p = _service_point

    def rim(depth, width, height, cut, rake=0.):
        return ring(p(0., 0., depth), -X, Z+rake*Y, width, height, cut)

    def slab(u, v, out, width, height, depth, finish, bevel, edge=.003):
        m.box(p(u, v, out-depth/2.), (width, height, depth), finish, bevel, edge, SERVICE_BASIS)

    # Flared enclosure meets the ship at the chine. The inner gasket curls in
    # to the sealed mounting tray. Neither reaches into the pressure cabin.
    m.loft([rim(-.92, 2.228, 1.142, .246, .62), rim(-.17, 2.041, 1.064, .192),
            rim(-.069, 1.945, .991, .148)], "Keel")
    m.sleeve([rim(-.081, 1.948, .995, .148), rim(.033, 1.877, .95, .123), rim(.073, 1.812, .895, .096)],
             [rim(-.081, 1.494, .706, .064), rim(.033, 1.528, .728, .071), rim(.073, 1.551, .755, .073)],
             "Slate", "Seal")
    slab(0., 0., -.063, 1.537, .786, .02, "Seal", .06)
    for s in (-1., 1.):
        slab(.818*s, 0., .086, .059, .768, .067, "Seal", .017)
        slab(.806*s, 0., .089, .021, .743, .022, "Steel", .008)
        slab(.53*s, .402, .083, .361, .022, .021, "Bronze", .007)
        for v in (-.401, .401):
            for u in (.103, .738):
                a = p(s*u, v, .071)
                m.pipe(a, a+.009*Y, .015, "Seal", 10)
                m.pipe(a+.009*Y, a+.012*Y, .009, "Steel", 6)
    # Fixed receiver under the cover. The cover remains in the top of these
    # tracks even at full extension, with a latch on each lower runner.
    for s in (-1., 1.):
        slab(s*.791, -.389, .105, .081, .091, .082, "Keel", .01)
        slab(s*.807, -.389, .118, .041, .071, .031, "Bronze", .006)

    service.fill(m, p, mark)
    slab(0., .408, .082, .437, .059, .033, "Keel", .016)
    slab(0., .405, .086, .334, .019, .011, "Lamp", .006)
    return m


def _service_cover():
    m = Mesh()
    p = _service_point

    def slab(u, v, out, width, height, depth, finish, bevel, edge=.004):
        m.box(p(u, v, out-depth/2.), (width, height, depth), finish, bevel, edge, SERVICE_BASIS)

    # Telescoping runners and the back perimeter seal.
    slab(0., 0., .112, 1.556, .785, .021, "Seal", .078)
    for s in (-1., 1.):
        slab(.779*s, .117, .139, .037, .552, .062, "Steel", .013)
        slab(.778*s, .348, .141, .053, .091, .058, "Bronze", .009)
    slab(0., 0., .145, 1.531, .758, .042, "Keel", .074, .012)
    slab(0., 0., .169, 1.45, .704, .029, "Wave", .063, .008)
    slab(-.227, .044, .174, .897, .494, .015, "Keel", .055)
    slab(-.227, .044, .179, .838, .427, .017, "Slate", .038)
    # Pressed stiffeners, and what waits behind the door in two small signs.
    for v in (.158, .102, .046, -.010):
        slab(-.227, v, .1835, .700, .020, .008, "Slate", .009, .0035)
    pw.signs(m, ("avionics", "cooling"), p(-.227, -.098, .1802), -X, Z, .058, "Ceramic", 2.1)
    # Sealed handle in a recessed pocket, with an illuminated down-chevron.
    u = .466
    slab(u, .044, .181, .352, .494, .026, "Keel", .052)
    slab(u, .044, .184, .29, .436, .009, "Seal", .04)
    for off in (-.087, .087):
        slab(u+off, .094, .223, .061, .119, .054, "Steel", .014)
    slab(u, .094, .237, .224, .077, .038, "Copper", .016, .011)
    for sign in (-1., 1.):
        m.beam(p(u-.003*sign, -.073, .189), p(u+.073*sign, -.025, .189), .021, .012, "Cool", Y)
    for side in (-1., 1.):
        for v in (-.281, .283):
            a = p(side*.651, v, .167)
            m.pipe(a, a+.008*Y, .013, "Seal", 10)
            m.pipe(a+.008*Y, a+.013*Y, .008, "Steel", 6)
    for i in range(10):
        u = -.486 + i*.107
        m.face([p(u+a, v, .171) for a, v in ((0., -.296), (.047, -.296), (.091, -.245), (.044, -.245))],
               "Copper", Y)
    return m



def hull_trim():
    m = Mesh()
    for side in (1., -1.):
        for half in (_wing_skin, _drive, _fin, _nacelle, _spine, _side, _jambs, _entry_half):
            half(m, side)
    _entry(m)
    # The fixed half of the instrument console is drawn at full size, then put where it stands.
    console = Mesh()
    for side in (1., -1.):
        _cockpit_side(console, side)
    _cockpit(console)
    helm.dress(console, mark, mfd_frame)
    for paint, faces in dash.fitted(console).groups.items():
        m.groups[paint].extend(faces)
    dash.shelf(m)
    dash.captions(m)
    _interior(m)
    chair.runners(m)
    chair.cockpit_sides(m, mark)
    pods.dress(m, mark)
    return m


def build(blueprint=BLUEPRINT, output=OUTPUT):
    source = blueprint / "wyvern_v7_hull_static.glb"
    hull = Glb(source)
    original_tris = hull.triangles()
    restoration = restore_airframe(hull, blueprint / "wyvern_v7.glb")
    if hull.triangles() != original_tris:
        raise ValueError("Source airframe topology changed during material repair")
    wear_count = expose_baked_wear(hull)
    stick, throttle = split_pilot_controls(hull)
    seat = chair.separate(hull)
    station = navigator.install(hull, seat)
    pedestal = dash.seat_wrap(hull)
    if (hull.triangles() + stick.triangles() + throttle.triangles() + seat.triangles()
            + station["reused_triangles"] != original_tris):
        raise ValueError("Control or seat separation lost or duplicated original triangles")
    # The first hull carried its lettering on thin plates in front of the walls. Without the words they are bare grey
    # patches over doors and along the wings.
    blank = hull.triangles()
    for mesh in hull.doc["meshes"]:
        mesh["primitives"] = [p for p in mesh["primitives"] if "decal_stencil" not in hull.doc["materials"][p["material"]]["name"]]
    if not all(mesh["primitives"] for mesh in hull.doc["meshes"]):
        raise ValueError("A part of the hull was nothing but lettering")
    blank -= hull.triangles()
    report = {"source_triangles": original_tris, "blank_plates": blank, "wear_vertices": wear_count, "airframe": restoration,
              "chair": {"manned_m": [chair.CENTRE, 0., 0.], "approach_m": chair.track(1.).tolist(),
                        "turn_deg": chair.YAW},
              "console": {"scale": dash.SCALE, "at_m": dash.TO.tolist(), "pedestal_m": pedestal},
              "navigator": station, "palette": PALETTE, "meshes": {}}
    for suffix, filename, doc, mesh in (
        ("hull_static", "wyvern_refit.glb", hull, hull_trim()),
        ("chair", "wyvern_chair.glb", seat, chair.dress(mark, crest)),
        ("nav_mount", "wyvern_nav_mount.glb", Glb(), navigator.base(mark)),
        ("nav_screen", "wyvern_nav_screen.glb", Glb(), navigator.screen(mark, crest)),
        ("stick", "wyvern_stick.glb", stick, None),
        ("throttle", "wyvern_throttle.glb", throttle, None),
        ("bank", "wyvern_bank.glb", Glb(), helm.bank_rotor()),
        ("knob", "wyvern_knob.glb", Glb(), helm.knob()),
        ("key", "wyvern_key.glb", Glb(), helm.keycap()),
        ("ramp", "wyvern_ramp.glb", Glb(), _ramp()),
        ("spoiler_port", "wyvern_spoiler_port.glb", Glb(), _aileron(1.)),
        ("spoiler_stbd", "wyvern_spoiler_stbd.glb", Glb(), _aileron(-1.)),
        ("service_face", "wyvern_service_face.glb", Glb(), _service_face()),
        ("service_cover", "wyvern_service_cover.glb", Glb(), _service_cover()),
    ):
        if mesh:
            stats = mesh.add_to(doc, "wyvern_refit_" + suffix, PALETTE)
            if suffix == "hull_static":
                # Everything above is drawn on the old airframe. Its nose comes
                # off at the foot of the glass and the new one goes on there.
                trimmed = prow.cut(doc)
                nose = prow.face(Mesh()).add_to(doc, "wyvern_refit_prow", PALETTE)
                report["prow"] = {"tip_m": prow.TIP, "muzzle_m": list(prow.MUZZLE), "added": nose,
                                  "trimmed_triangles": trimmed}
        if not mesh or suffix == "chair":
            p = np.vstack([doc.read(t["attributes"]["POSITION"]) for t in doc.doc["meshes"][0]["primitives"]])
            bl = (p[:, (0, 2, 1)] * (1., -1., 1.))
            if not mesh:
                stats = {"materials": {}, "added_triangles": 0, "min_bl": bl.min(axis=0).tolist(),
                         "max_bl": bl.max(axis=0).tolist()}
            else:
                stats["min_bl"] = np.minimum(stats["min_bl"], bl.min(axis=0)).round(4).tolist()
                stats["max_bl"] = np.maximum(stats["max_bl"], bl.max(axis=0)).round(4).tolist()
        if any("glass" in name.lower() for name in doc.slots) or len(doc.slots) > 64:
            raise ValueError(f"{filename} exceeds the opaque Nanite material budget")
        if np.any(np.asarray(stats["min_bl"]) < (-11.408, -10.98, -1.568)) or \
                np.any(np.asarray(stats["max_bl"]) > (14.042, 10.98, 4.512)):
            raise ValueError(f"{filename} exceeds the Wyvern hull envelope")
        doc.write(output / filename)
        stats.update(filename=filename, triangles=doc.triangles(), slots=len(doc.slots))
        report["meshes"][suffix] = stats
        print(f"{filename}  {stats['triangles']:,} triangles  {len(doc.slots)} slots")
    # Two sensor lenses of the old nose were kept with the canopy glass.
    glass = Glb(blueprint / "wyvern_v7_glass.glb")
    report["glass"] = {"filename": "wyvern_glass.glb", "trimmed_triangles": prow.cut(glass), "triangles": glass.triangles()}
    glass.write(output / "wyvern_glass.glb")
    # Boots, rays and landing gear meet the same shape that is drawn.
    solid = Glb(COLLISION)
    report["collision"] = {"filename": "wyvern_refit_c.glb", "trimmed_triangles": prow.cut(solid)}
    report["collision"]["nose"] = prow.solid(Mesh()).add_to(solid, "wyvern_refit_nose", PALETTE)
    solid.write(output / "wyvern_refit_c.glb")
    (output/"manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blueprint", type=Path, default=BLUEPRINT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.blueprint, args.output)

