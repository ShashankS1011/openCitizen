"""Fit rain gardens and inspection covers between the city and its walks.

The bearing, walking route, stair landing and each shop's occupied edge are
already known. Keep the collector flush along a wall or under a balcony.
Use a raised planting bed only where there is separate pedestrian clearance.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from random import Random

import shapely as s

from ..urban_blocks.fabrication import GRATE, at, bands, inlay, plate
from ..urban_blocks.plans import Axis, clean, contour, edges, union
from . import grounds, planting, verge
from .promenade import parts


@dataclass(frozen=True)
class Margin:
    base: object
    frame: Axis
    seed: int
    garden: bool

    @property
    def level(self):
        return .27 if self.garden else .029


def strips(area, depth, minimum):
    """Follow curved and straight edges. Do not cast isolated slivers."""
    pieces = parts(grounds.shape(area, depth))
    return sorted((p for p in pieces if p.area >= minimum), key=lambda p: (-p.area, p.bounds))


def fit(out):
    g = out.ground
    # Protect the entire approach to a seat or vendor, including the
    # standing position in front. The toe of a slope must drain freely.
    stops = [a.box(-verge.SIZES[k][0]/2, -1.83, verge.SIZES[k][0]/2, verge.SIZES[k][1])
             for k, a, _ in out.seats]
    stops.extend(grounds.canopy_access(p) for p in out.shelters)
    keep = union([*stops, g.block.street.low.buffer(.13), out.network, out.shade, out.bays,
                  out.planters, out.t.keep_clear, g.fronts])
    if out.yards:
        keep = union([keep,out.works])
    room = out.t.space(1.35).intersection(g.estate)
    vacant = clean(room.difference(grounds.offset(keep, .077)))
    sun = clean(vacant.difference(union([g.clear, g.high, g.block.street.low])))
    # A bed deep enough to keep leaf tips inside the kerb, backed by an
    # unimpeded service strip at a wall. Docks retain more gratings.
    green = []
    chance = .98 - .47 * out.t.climate.industry
    for i, face in enumerate(strips(sun, .56, 4.5)):
        if face.distance(out.network) > 2.8:
            continue
        if out.town.seed_at(i, 'verge') > chance:
            continue
        if face.area > 80.:
            # Long setbacks may extend the whole length of a block.
            # Only the side towards the public path takes a rain garden.
            face = clean(face.intersection(grounds.offset(out.network, 2.9)))
        for part in strips(face, .49, 3.85):
            green.append(part)
            yield Margin(part, grounds.axis_interest(g, part),
                         int(out.town.seed_at(len(green), 'drift')*1000000), True)

    # Tie the second, low course to actual walls and hydraulic edges. Do
    # not count unbuilt gaps or the clearance around a fitting as in use.
    sources = union([g.street_wall, g.d.parcel.keep, out.planters, out.network])
    pads = clean(vacant.intersection(grounds.offset(sources, 1.91)).difference(
        grounds.offset(union([*green, g.street_wall]), .085)))
    for i, face in enumerate(strips(pads, .363, 2.78)):
        if face.distance(sources) > .59:
            continue
        yield Margin(face, grounds.axis_interest(g, face),
                     int(out.town.seed_at(i, 'collector')*1000000), False)


def planting_poses(out):
    for b in out.margins:
        if not b.garden:
            continue
        rng = Random(b.seed)
        body = b.base.buffer(-.448, quad_segs=4)
        s.prepare(body)
        # Low clover and flowering herbs, in drifts aligned to the kerb.
        # Radius includes the leaves. No plant is taller than the envelope.
        cohort = ('mat', 'clover', 'mallow') if b.seed % 2 else ('clover', 'mat', 'mat')
        count = 0
        inner = b.base.boundary
        for x, y in planting.candidates(b, .94, rng, .14):
            if not s.contains_xy(body, x, y):
                continue
            leaf = rng.choice(cohort)
            if inner.distance(s.Point(x, y)) < planting.LOW[leaf]+.04:
                leaf = 'mat'
            yield planting.asset(leaf), Axis(x, y, rng.uniform(-180., 180.)), b.level+.013
            count += 1
        if not count:
            for p in parts(body):
                x, y = p.representative_point().coords[0]
                yield planting.asset('mat'), Axis(x, y, 0.), b.level+.013


def beds(m, out, soil):
    for b in out.margins:
        if not b.garden:
            continue
        h = b.level
        plate(m, b.base, -.006, h, m.graphite, m.slate, m.tire, True)
        middle = bands(m, b.base, h+.004, [(.034, m.steel), (.12, m.stone), (.153, m.bronze)])
        inlay(m, middle, h+.007, soil)


def collectors(m, out):
    # Perforated inset, two compression rails and interleaved access keys.
    # The key paths are clipped to each curved cover, including inside bends.
    covers = union(b.base for b in out.margins if not b.garden)
    if covers.is_empty:
        return
    plate(m, covers, .001, .026, m.graphite, m.tire)
    middle = bands(m, covers, .029, [(.026, m.steel), (.067, m.tire), (.092, m.bronze)])
    inlay(m, middle, .031, GRATE)
    face = contour(covers, -.04)
    s.prepare(face)
    for a, span in edges(covers):
        if span < 1.76:
            continue
        count = ceil(span/2.42)
        for i in range(count):
            key = a.subframe(((i+.5)/count-.5)*span, .179)
            if not face.covers(key.box(-.147, -.11, .147, .11)):
                continue
            p = at(m, key)
            p.box(0., 0., .035, .291, .21, .012, p.armour, cut=.027)
            p.box(0., 0., .041, .17, .088, .009, p.tire, cut=.016)
            p.box(0., 0., .046, .099, .029, .008, p.orange)
