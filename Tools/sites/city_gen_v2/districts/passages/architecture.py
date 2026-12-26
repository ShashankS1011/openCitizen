"""The covered street section from pressure collar to vaulted centre aisle.

Use only existing opaque finishes and lamp materials. There are no extra
packages, actors or real lights. The solid structural floor already exists
below the passage. The raised material inlays have no collision seams.
"""
from __future__ import annotations

from itertools import pairwise
from math import ceil, cos, pi, sin
from typing import NamedTuple

import shapely as s

from ...urban_blocks.fabrication import at, clean, edges, plate
from .shell import COLLAR, KNEE, THROAT
from .walls import flank, niche


class Section(NamedTuple):
    form: str
    field: int
    rim: int
    spine: int
    lamp: int
    trace: int
    pitch: float


def finish(m, district):
    return {
        "capitol_civic": Section("shell", m.enamel, m.brass, m.bronze, m.warm, m.jade, 3.26),
        "hillside_oldtown": Section("flute", m.weathered, m.bronze, m.brass, m.honey, m.rose, 2.67),
        "midtown_residential": Section("wave", m.armour, m.bronze, m.steel, m.white, m.warm, 3.04),
        "maritime_harbor": Section("keel", m.steel, m.brass, m.slate, m.arc, m.white, 2.83),
        "east_foundry": Section("truss", m.weathered, m.orange, m.graphite, m.honey, m.white, 3.46),
    }[district]


def _camber(style):
    """Horizontal fraction, drop from the crown. The same section turns at the door."""
    if style.form == "truss":
        return ((0., 0.), (.49, 0.), (.81, .46), (.87, .79), (1., .79))
    if style.form == "keel":
        return ((0., 0.), (.52, .44), (.73, .44), (.95, .64), (1., .94))
    if style.form == "wave":
        return ((0., 0.), (.48, .04), (.77, .16), (.93, .39), (1., .88))
    if style.form == "flute":
        return ((0., 0.), (.3, .25), (.58, .315), (.81, .45), (.955, .67), (1., 1.05))
    return tuple((sin(i * pi / 14.), 1. - cos(i * pi / 14.)) for i in range(8))


def _portal(f, section):
    width = COLLAR - THROAT
    f.box(0., -.052, 4.026, 2. * COLLAR, .293, .588, section.spine, True)
    f.box(0., -.208, 4.096, 2. * COLLAR - .059, .084, .188, f.graphite)
    f.box(0., -.257, 4.091, 2. * COLLAR - .202, .037, .045, section.trace)
    for side in (-1., 1.):
        column = f.moved(side * (THROAT + width / 2.), side=side)
        column.box(0., -.022, 1.884, width, .343, 3.768, f.slate, True)
        column.box(0., -.166, 1.848, width - .063, .138, 3.612, section.rim, cut=.039)
        column.box(-.061, -.233, 1.838, .062, .085, 3.495, section.lamp)
        for level, height in ((.23, .44), (.549, .18), (3.559, .281)):
            column.box(0., -.102, level, width - .008, .397, height, section.spine, cut=.067)
            column.box(0., -.298, level, width - .124, .023, height * .5, f.armour)
        profile = [(side * THROAT * x, 3.578 - y) for x, y in _camber(section)]
        # The two haunches have opposite handedness.
        if side < 0.:
            profile.reverse()
        for (x, z), (u, h) in pairwise(profile):
            f.loft([[(x, a, z), (x, a, 3.745), (u, a, 3.745), (u, a, h)]
                    for a in (-.198, .258)], f.graphite, True)
        for y, d, material in ((-.221, .093, section.rim), (-.055, .045, section.lamp),
                                (.187, .058, section.trace)):
            f.cable([(x, y, z) for x, z in profile], d, material, n=6)


def _vault(m, street, section):
    """Faceted pressure shell with open runners and individual lamp trays."""
    q = at(m, street.centre)
    r = street.radius
    span = street.span - (.32 if r == THROAT else .56 + 2. * min(2., street.span * .26))
    n = max(1, round(span / section.pitch))
    pitch = span / n
    width = .311
    profile = [(width + (r - width) * x, 3.972 - .933 * z)
               for x, z in _camber(section)]
    q.box(0., 0., 4.026, span, .789, .273, m.graphite)
    for side in (0., 180.):
        frame = q.moved(yaw=side)
        # Each facet carries a separate lining. Cut a quarter-round shoulder
        # or a folded truss according to the surrounding street.
        for k, ((y, z), (v, h)) in enumerate(pairwise(profile)):
            frame.loft([[(a, y, z), (a, v, h), (a, v, h + .073), (a, y, z + .073)]
                        for a in (-span / 2., span / 2.)],
                       section.field if k % 3 else section.spine)
        frame.box(0., width + .056, 3.878, span, .046, .136, section.rim)
        frame.box(0., r - .115, 3.052, span, .264, .27, m.slate, cut=.04)
        frame.box(0., r - .202, 2.938, span - .101, .062, .098, section.trace)
        for i in range(n + 1):
            rib = frame.moved((i - n / 2.) * pitch)
            rib.cable([(0., y, z - .042) for y, z in profile], .132, section.rim, n=6)
            rib.box(0., r - .151, 3.03, .223, .367, .423, section.spine, cut=.063)
            rib.box(0., r - .263, 2.833, .141, .202, .066, m.steel)
    for i in range(n):
        f = q.moved((i + .5 - n / 2.) * pitch)
        if (section.form == "flute" and not i % 2) or (
                section.form in ("shell", "wave") and i % 4 == 2):
            if i % 5 != 2:
                _canopy(f, section, r, street.phase + i)
        f.box(0., 0., 3.854, pitch - .154, .624, .134, section.spine, cut=.094)
        shadow = street.recess is not None and i % 5 in (1, 2, 3)
        f.box(0., 0., 3.782, pitch - .4, .45, .085, m.black if shadow else section.lamp,
              cut=.119, segments=3)
        if shadow:
            for side in (-1, 1):
                f.box(0., .217 * side, 3.726, pitch - .641, .038, .066, section.rim)
            if i % 5 == 2:
                _collar(f, section, r)
        for x in (-.5, .5):
            f.box(x * (pitch - .431), 0., 3.783, .104, .62, .142, m.slate, cut=.036)
        if section.form in ("truss", "keel", "flute"):
            for j in range(5):
                f.box((j - 2) * (pitch - .63) / 5., 0., 3.741, .046, .548, .087, m.tire)


def _collar(m, style, r):
    """Counterweighted structural shoulders under the darker stretches."""
    for a in (0., 180.):
        f = m.moved(yaw=a, x=.045 if a else -.045)
        path = [(0., 0., 3.672), (0., r * .43, 3.466), (0., r - .463, 2.832),
                (0., r - .36, 2.548)]
        f.cable(path, .324, style.spine, n=7)
        f.cable([(x, y, z - .161) for x, y, z in path], .073, style.trace, n=6)
        f.box(0., r - .311, 2.792, .462, .394, .566, style.rim, cut=.092)
        f.box(0., r - .484, 2.621, .379, .241, .207, m.graphite, cut=.084)
        f.box(0., r - .578, 2.605, .272, .092, .082, style.lamp)


def _canopy(m, style, radius, phase):
    if style.form == "flute":
        # Swung brass shades sit at different drops on a slung conduit.
        k = radius - .098
        def point(y):
            return (.14 * y, y, 2.991 + .174 * (y / k) ** 2)
        m.cable([point(k * i / 5.) for i in range(-5, 6)], .044, m.bronze, n=6)
        for i in range(3):
            stem = m.moved(*point((i - 1) * k * .617))
            drop = .129 + .05 * ((phase + i) % 4)
            stem.drum(0., 0., -drop * .5, .018, .018, drop + .068, m.slate, 8)
            g = stem.moved(z=-drop)
            g.lathe(((-.167, .183), (-.072, .159), (.035, .092)),
                    m.bronze, 12)
            g.lathe(((-.314, .076), (-.228, .142), (-.128, .115)),
                    style.lamp if i != 1 else style.trace, 12)
            g.ring(0., 0., -.153, .183, .183, .029, .044, m.brass, 12)
    else:
        # A cast reflector hangs from the runners at the change of bays.
        for side in (-1., 1.):
            m.beam((0., .269 * side, 3.928), (0., .687 * side, 3.316),
                   .071, style.spine, .104)
        m.ring(0., 0., 3.303, .829, .829, .217, .122, style.spine, 24)
        m.ring(0., 0., 3.229, .801, .801, .095, .042, style.lamp, 24)
        m.ring(0., 0., 3.267, .608, .608, .048, .109, style.rim, 24)


def _pavement(m, street, style):
    a, b = street.ends
    line = s.LineString([a.xy(0., -.19), a.xy(0., KNEE), b.xy(0., KNEE), b.xy(0., -.19)])
    clad = clean(street.volume.buffer(-.221, join_style="bevel"))
    plate(m, clad, -.021, .011, m.slate)
    for r, high, name in ((.944, .016, style.rim), (.891, .02, m.graphite), (.796, .024, style.field)):
        lane = clean(clad.intersection(line.buffer(r, quad_segs=5)))
        plate(m, lane, .004, high, name)
    run = at(m, street.centre)
    n = ceil(street.span / 1.833)
    for j in range(n):
        x = (j + .5 - n / 2.) * street.span / n
        slab = run.moved(x)
        if street.recess is not None:
            if abs(x - street.recess[0]) < 2.27 or abs(x) > street.span * .5 - 2.51:
                continue
            if j % 6 in (0, 1, 2):
                wide = street.radius - .566
                step = street.span / n
                slab.box(0., 0., .025, step - .05, 2. * wide, .009, m.graphite, cut=.161)
                slab.box(0., 0., .029, step - .165, 2. * wide - .099, .009,
                         m.bronze if style.form == "flute" else m.enamel, cut=.145)
                for h in (-1., 1.):
                    slab.box(h * step * .228, h * .561, .032, step * .39, .174, .009,
                             style.spine, cut=.056)
                continue
        slab.box(0., 0., .025, .032, 1.583, .007, m.tire)
        for side in (-1., 1.):
            slab.box(0., side * .739, .027, .176, .112, .011, style.spine, cut=.022)
            if j % 3 == 1:
                slab.box(0., side * .739, .032, .111, .045, .01, style.trace)
    if street.recess is not None:
        node = run.moved(street.recess[0])
        node.drum(0., 0., .025, 1.261, 1.261, .008, m.graphite, 26)
        for r, mat in ((1.148, style.rim), (.776, m.graphite), (.631, style.spine)):
            node.ring(0., 0., .027, r, r, .052, .013, mat, 26)
        for k in range(8):
            station = node.moved(yaw=k * 45. + 24.)
            station.box(.863, 0., .032, .258, .062, .011, style.spine, cut=.017)
    for end in (a, b):
        gate = at(m, end)
        for j in range(4):
            gate.box(0., .22 + .139 * j, .025, 1.569, .045, .009, m.graphite if j else style.rim)


def gallery(m, street, zone):
    style = finish(m, zone)
    for door in street.ends:
        _portal(at(m, door), style)
    plate(m, clean(street.volume.buffer(-.012)), 4.107, 4.235, m.tire, solid=True)
    inset = None
    if street.recess is not None:
        shift, side = street.recess
        inset = s.Point(*street.centre.xy(shift, side * (street.radius + 1.34)))
    for i, (wall, length) in enumerate(edges(street.volume)):
        line = wall.line(-length / 2., 0., length / 2., 0.)
        if any(p.box(-THROAT - .004, -.25, THROAT + .004, -.05).covers(line) for p in street.ends):
            continue
        if inset is not None and line.distance(inset) < .001:
            shelf = at(m, wall)
            shelf.box(0., .019, 2.06, length - .019, .073, 4.13, m.tire)
            shelf.box(0., .086, 3.934, length - .047, .185, .526, style.spine)
            continue
        phase = i + street.phase
        if inset is not None and length >= 4.41:
            # The opposing gallery reads in reverse. Alternate the long
            # groups to keep a dark return opposite an illuminated panel.
            point = street.centre.local_geometry(s.Point(wall.x, wall.y))
            if point.y > 0.:
                phase = street.phase + 1 - round(length / 5.96)
            else:
                phase = street.phase + (1 if point.x > 0. else 2)
            if style.form == "wave":
                phase += 2
        flank(at(m, wall), length, style, phase, inset is not None)
    _vault(m, street, style)
    _pavement(m, street, style)
    if street.recess is not None:
        offset, hand = street.recess
        face = at(m, street.centre).moved(offset, hand * (street.radius + 1.34), yaw=0. if hand == 1 else 180.)
        niche(face, style)
