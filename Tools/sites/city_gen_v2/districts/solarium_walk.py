"""The Solarium passage, an east exit through a previously sealed service wing.

The west threshold meets the tower's granite paving with a short cast ramp.
On the east, the diagonal return ends at the public side of retained door 32.
All exposed pressure panels except the two mouths retain their own indices,
and both halves of the long western run retain their mounted machines.
"""
from __future__ import annotations

from copy import copy
from math import atan2, cos, degrees, dist, sqrt

import shapely as s

from ..urban_blocks.fabrication import at, clean, edges, plate
from ..urban_blocks.plans import union
from .return_shutters import HALF
from .winter_gardens import _arch, _lining

ADDRESS = 60
BLOCK = 730
PORTAL = 3


def path():
    """Both ends are existing full XYZ knots, registered in site metres."""
    return (
        (-15.74, 836.17, 11.157),
        (-15.06, 836.99, 11.157),
        (-14.04, 837.93, 11.34),
        (-12.82, 838.02, 11.332),
        (0., 838.02, 11.332),
        (3.9, 838.46, 11.332),
        (13.7, 843.86, 11.332),
        (16.72, 844.4, 11.332),
        (26.08, 844.4, 11.332),
        (29.25, 843.875, 11.332),
        (32., 842.5, 11.332),
        (34.22098, 841.41998, 11.33252),
    )


def _wall(town, midpoint, length):
    walls = [(k, a) for k, (a, n) in enumerate(town.exposed[0])
             if abs(n - length) < .002 and dist(town.basis.xy(a.x, a.y), midpoint) < .002]
    if len(walls) != 1:
        raise ValueError(f"Missing original Solarium pressure return at {midpoint}")
    return walls[0]


def _unmounted(town, portal, width):
    shoulder = portal.box(-width / 2., -.39, width / 2., .07)
    for p in town.attachments:
        if p.level == 0 and p.role == "machine":
            if shoulder.distance(s.Point(p.axis.x, p.axis.y)) < HALF:
                raise ValueError("Solarium opening would sever a service connection")


def open_room(town):
    """Subtract only unleased material. Preserve wall seeds, shops and attachments."""
    if town.bid != BLOCK:
        return town, None
    if abs(town.basis.angle) > .0001:
        raise ValueError("Solarium plan requires the surveyed street axes")
    west, wall = _wall(town, (-13.5, 836.5), 38.)
    east, gate = _wall(town, (32., 842.5), sqrt(5.))
    portal = wall.subframe(-1.52, 0.)
    mouths = ((portal, 4.18, 3.26), (gate, sqrt(5.), 1.56))
    for a, width, gap in mouths:
        _unmounted(town, a, width)
    hall = clean(town.basis.local_geometry(s.Polygon((
        (-11.6, 836.39), (-9., 836.39), (-7.21, 834.6), (-1.4, 834.6),
        (.4, 836.1), (4.55, 836.1), (14.55, 841.65), (17.1, 842.42),
        (25.4, 842.42), (28.9, 842.51), (30.9, 843.5), (29., 845.74),
        (26.4, 846.3), (15.8, 846.3), (12.9, 845.79), (3.22, 840.45),
        (1.4, 840.45), (-.85, 842.7), (-6.55, 842.7), (-9.6, 839.65),
        (-11.6, 839.65),
    ))))
    void = union([hall, *(a.box(-gap/2., -.245, gap/2., 3.25)
                           for a, _, gap in mouths)])
    frontage = union(a.box(-gap/2. - .004, -.26, gap/2. + .004, .004)
                     for a, _, gap in mouths)
    spine = town.footings[0]
    if (void.geom_type != "Polygon" or len(void.interiors) or
            not spine.covers(void.difference(frontage))):
        raise ValueError("Solarium passage would intersect a lease")
    result = copy(town)
    result.footings = town.footings.copy()
    result.footings[0] = clean(spine.difference(void))
    result.exposed = dict(town.exposed)
    lines = result.exposed[0] = list(town.exposed[0])
    lines[east] = (gate, 0.)
    lines[west] = (portal, 0.)
    for start, stop in ((-19., -1.52 - 2.09), (-1.52 + 2.09, 19.)):
        lines.append((wall.subframe((start + stop) / 2., 0.), stop - start))
    return result, (void, mouths)


def _ramp(m):
    # 175 mm of rise over the gap between the two actual finished slabs.
    # Keep the top edge a few millimetres proud of the concrete nosing.
    m.loft([
        [(-15.06, 835.98, a), (-14.04, 835.98, b),
         (-14.04, 840.06, b), (-15.06, 840.06, a)]
        for a, b in ((-.23, -.23), (-.175, .008))], m.slate, True)
    for sign in (-1., 1.):
        for offset, size, mat in ((1.953, .126, m.bronze), (1.762, .049, m.warm)):
            y = 838.02 + sign * offset
            m.beam((-15.06, y, -.17), (-14.04, y, .013), size, mat, .013)
    for j in range(6):
        x = (j + .5) / 6.
        m.box(-15.06 + 1.02 * x, 838.02, -.173 + .183 * x,
              .052, 3.285, .017, m.graphite, cut=.014)


def dress(m, town, gallery):
    void, mouths = gallery
    for door, width, gap in mouths:
        _arch(at(m, door), width, gap)
    for index, (wall, length) in enumerate(edges(void)):
        span = wall.line(-length / 2., 0., length / 2., 0.)
        if any(a.box(-gap/2. - .003, -.255, gap/2. + .003, -.02).covers(span)
               for a, _, gap in mouths):
            continue
        # Back the two occupied recesses without the utility strips used
        # elsewhere. The instrument housing and seat supply their own light.
        x, y = town.basis.xy(wall.x, wall.y)
        if (dist((x, y), (-4.305, 834.6)) < .002 or
                dist((x, y), (-3.7, 842.7)) < .002):
            wall_panel = at(m, wall)
            wall_panel.box(0., .016, 2.16, length - .021, .105, 4.318, m.graphite)
            for h in (.19, 4.11):
                wall_panel.box(0., .072, h, length - .036, .163, .374, m.bronze)
            for side in (-1., 1.):
                wall_panel.box(side * (length / 2. - .085), .086, 2.16,
                               .146, .125, 3.883, m.brass)
        else:
            _lining(m, wall, length, index)
    _ramp(m.moved(-town.basis.x, -town.basis.y))
    g = m.moved(-town.basis.x, -town.basis.y)
    _paving(m, town, void)
    _orrery(g.moved(-3.7, 842.7))
    _settle(g.moved(-4.33, 834.6, yaw=180.))
    _lantern(g.moved(-4., 838.64))
    for p, q, count, spread in (
        ((-12.75, 838.02), (-9.6, 838.02), 1, 1.59),
        ((.15, 838.23), (3.4, 838.23), 1, 2.03),
        ((4.7, 839.18), (13.4, 843.99), 4, 1.76),
        ((17.04, 844.4), (26.29, 844.4), 3, 1.82),
    ):
        _vault(g, p, q, count, spread)


def _paving(m, town, void):
    """Slate boots and two brass coves trace the turn through lighter stone."""
    deck = clean(void.buffer(-.289, join_style="bevel"))
    run = s.LineString([pt[:2] for pt in path()])
    line = town.basis.local_geometry(run)
    plate(m, deck, -.011, .011, m.slip)
    for radius, lower, upper, material in (
        (1.04, .009, .015, m.brass),
        (.982, .014, .018, m.tire),
        (.901, .017, .021, m.enamel),
    ):
        lane = clean(deck.intersection(line.buffer(radius, quad_segs=5)))
        plate(m, lane, lower, upper, material)
    # Separate stone panels follow the laying direction. The narrower sills
    # stay free of ornaments where the walking surface meets the old ramps.
    pitch = 2.37
    for j in range(3, 19):
        start, finish = line.interpolate(j * pitch - .05), line.interpolate(j * pitch + .05)
        angle = degrees(atan2(finish.y - start.y, finish.x - start.x))
        step = line.interpolate(j * pitch)
        p = m.moved(step.x, step.y, yaw=angle)
        p.box(0., 0., .022, .027, 1.797, .006, m.graphite)
        for sign in (-1., 1.):
            q = p.moved(y=sign * .774)
            q.box(0., 0., .023, .147, .145, .009, m.bronze, cut=.042)
            q.box(0., 0., .027, .087, .079, .007, m.brass, cut=.021)
    for hand, r in ((-1., 1.186), (1., .915)):
        field = m.moved(-4.2 - town.basis.x, 838.02 - town.basis.y)
        field.ring(0., 0., .026, r, r, .047, .009, m.brass, 40)
        for k in range(8):
            q = field.moved(yaw=k * 45. + hand * 10.)
            q.box(r, 0., .031, .102, .095, .009, m.bronze, cut=.023)


def _orrery(g):
    """A hand-driven day dial, built into a copper recess in the north wall."""
    g.box(0., -.183, .32, 4.57, .69, .646, g.graphite, True, cut=.155)
    g.box(0., -.393, .527, 4.28, .342, .084, g.brass, cut=.144)
    g.box(0., -.363, .584, 4.12, .347, .053, g.warm)
    g.solid(0., -.194, 2.039, 3.42, .813, 3.547)
    for side in (-1., 1.):
        g.solid(2.1 * side, -.09, 2.114, .88, .296, 2.77)
    dial = g.elevation(0., -.088, 2.19)
    dial.drum(0., 0., .031, 1.622, 1.622, .105, g.graphite, 48)
    for r, w, z, h, mat in (
        (1.627, .188, .156, .236, g.bronze),
        (1.574, .062, .276, .037, g.brass),
        (1.494, .034, .276, .023, g.warm),
        (1.42, .086, .163, .127, g.slate),
        (1.192, .052, .132, .107, g.brass),
        (.655, .046, .143, .076, g.jade),
    ):
        dial.ring(0., 0., z, r, r, w, h, mat, 48)
    for j in range(36):
        q = dial.moved(yaw=j * 10.)
        q.box(1.302, 0., .186, .145 if j % 3 == 0 else .074, .026, .058,
              g.warm if j % 3 == 0 else g.bronze)
    for i, (angle, span, radius) in enumerate(((31., 1.19, .147), (173., .78, .198), (292., .942, .083))):
        q = dial.moved(yaw=angle)
        z = .216 + i * .086
        q.box(span / 2., 0., z, span, .092, .054, g.brass)
        q.drum(span, 0., z + .041, radius, radius, .127, g.slate, 18)
        q.ring(span, 0., z + .108, radius, radius, .036, .024, g.warm, 18)
        q.drum(span, 0., z + .11, radius * .71, radius * .71, .03, g.jade if i else g.honey, 18)
    dial.drum(0., 0., .214, .304, .304, .475, g.brass, 26)
    dial.drum(0., 0., .462, .25, .25, .064, g.warm, 26)
    for side in (-1., 1.):
        for k in range(4):
            x = side * (1.815 + k * .214)
            h = 2.59 - .36 * k
            g.box(x, -.143, 2.16, .156, .187, h, g.bronze, cut=.043)
            g.box(x, -.237, 2.16, .043, .034, h - .17, g.warm)


def _settle(g):
    """Stepped stone seat in the opposite alcove, under a deep acoustic baffle."""
    g.box(0., -.321, .214, 4.57, .77, .43, g.slate, True, cut=.211, segments=3)
    g.box(0., -.49, .256, 4.403, .491, .058, g.brass, cut=.2)
    g.box(0., -.472, .443, 4.713, .76, .107, g.enamel, True, cut=.194, segments=3)
    g.box(0., -.156, .793, 4.38, .182, .616, g.graphite, True, cut=.049)
    g.box(0., -.228, 1.115, 4.257, .134, .037, g.warm)
    g.solid(0., -.067, 2.471, 4.61, .328, 2.703)
    for k in range(21):
        x = (k - 10) * .222
        top = 3.81 - .421 * (1. - cos(.62 * k))
        g.box(x, -.133, (top + 1.267) / 2., .129, .194, top - 1.267, g.bronze, cut=.043)
        g.box(x, -.231, top - .22, .123, .024, .34, g.brass if k % 4 else g.jade)


def _lantern(g):
    for r, z, width, depth, coat in (
        (2.29, 4.206, .403, .238, g.bronze),
        (2.147, 4.062, .167, .076, g.warm),
        (1.788, 4.016, .112, .139, g.brass),
        (.996, 3.659, .111, .179, g.brass),
        (.967, 3.567, .068, .062, g.jade),
    ):
        g.ring(0., 0., z, r, r, width, depth, coat, 44)
    for k in range(16):
        q = g.moved(yaw=k * 22.5)
        q.beam((2., 0., 4.111), (1.69, .165, 3.981), .115, g.slate)
        q.beam((1.69, .165, 3.981), (.925, .208, 3.687), .102, g.enamel if k % 2 else g.brass)
    g.drum(0., 0., 3.98, .315, .315, .71, g.bronze, 20)
    g.drum(0., 0., 3.632, .579, .579, .199, g.warm, 28)


def _vault(g, p, q, count, spread):
    """Transverse chamfered ribs with maintenance runners on each shoulder."""
    length = dist(p, q)
    yaw = degrees(atan2(q[1] - p[1], q[0] - p[0]))
    aisle = g.moved((p[0] + q[0]) / 2., (p[1] + q[1]) / 2., yaw=yaw)
    aisle.box(0., 0., 4.187, length, 1.08, .308, g.graphite, cut=.157)
    for sign in (-1., 1.):
        aisle.box(0., sign * .428, 4.027, length - .136, .077, .047, g.jade)
        aisle.box(0., sign * 1.036, 4.11, length, .086, .427, g.bronze)
    for j in range(count):
        section = aisle.moved((j + .5 - count / 2.) * length / count)
        for sign in (-1., 1.):
            beam = section.moved(yaw=90., side=sign)
            beam.beam((spread, 0., 2.991), (.867, 0., 3.862), .236, g.bronze, .217)
            beam.beam((spread, 0., 2.883), (.863, 0., 3.731), .157, g.brass, .062)
            beam.box(spread - .06, 0., 3.531, .171, .269, 1.549, g.slate, cut=.042)
            for z, width, height, mat in ((2.884, .247, .153, g.bronze),
                                          (2.792, .207, .043, g.brass),
                                          (2.737, .166, .083, g.graphite)):
                beam.box(spread - .06, 0., z, width, width + .124, height, mat, cut=.047)
        section.box(0., 0., 3.86, .283, 1.94, .194, g.enamel)
        section.box(0., 0., 3.766, .174, 1.81, .084, g.warm)
