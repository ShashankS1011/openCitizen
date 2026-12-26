"""Pick edge treatments from the neighbourhood touching each side of a road."""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
import shapely as s

from ..quarters import survey, wards
from ..street_plating import PlatedStreets, _Course, _Sheet, _edge
from ..street_surface import StreetNetwork
from . import plates


@dataclass(frozen=True)
class Style:
    main: bool
    polished: bool
    repair: bool
    lamp: int
    gate: int
    wear: float
    rain: float


class Frontages:
    def __init__(self, chunks, edges):
        blocks, poly = survey.terraces(dict(chunks=chunks))
        regions = wards.describe(SimpleNamespace(blocks=blocks, poly=poly))
        rows = list(edges.values())
        # The outside of the sidewalk is more specific than the road axis.
        # Keep ties in survey order, independent of tree traversal.
        xy = np.asarray([[(a + b) * 0.5 for a, b in zip(e.start[1][:2], e.end[1][:2])] for e in rows])
        ids = np.full(len(xy), len(blocks), dtype=int)
        ii, jj = s.STRtree(poly).query_nearest(s.points(xy))
        np.minimum.at(ids, ii, jj)
        self.ends = {(e.a, e.b): regions[blocks[j]["block_id"]] for e, j in zip(rows, ids, strict=True)}

    def lookup(self, arm, metals):
        zone = self.ends[arm.a, arm.b]
        key = wards.unit("utility", arm.a, arm.b)
        cool = zone.trade in ("spark", "bourse", "after")
        repair = zone.wear > 0.40 and key < zone.wear * 0.63
        return Style(
            arm.road > 8.0,
            zone.wealth > 0.58,
            repair,
            metals.blue if cool else metals.gold,
            int(31 * key),
            zone.wear,
            zone.rain,
        )


class _Return:
    """Replace only the bare shoulder of a junction fan. Keep every drain and cap."""

    def __init__(self, course, reverse):
        self.course = course
        self.reverse = reverse
        self.mesh = course.mesh

    def face(self, points, slot, collide=False):
        course = self.course
        ink = course.m
        width = course.arm.road
        if len(points) == 4 and slot == (ink.granite if width >= 7.0 else ink.aggregate):

            def emit(corners, kind):
                course.cast.face(corners[::-1] if self.reverse else corners, kind, collide=False)

            corners = points[::-1] if self.reverse else points
            if plates.turn(emit, corners, width, ink, course.style):
                return
        self.mesh.face(points, slot, collide=collide)


class Course(_Course):
    def face(self, pts, slot, collide=True):
        if collide and slot == self.slots["mn_street_road"] and len(pts) == 3:
            mesh = self.mesh
            self.mesh = _Return(self, pts[0] != self.arm.a)
            try:
                super().face(pts, slot, collide)
            finally:
                self.mesh = mesh
            return
        if collide and slot == self.slots["mn_sidewalk_curb"] and self.lane:
            deck = _Sheet(self.cast, self.lane, self.arm.road)
            drop = all(abs(a[2] - b[2] - 0.025) < 0.0001 for a, b in ((pts[0], deck.d), (pts[1], deck.c)))
            if (
                deck.upright
                and deck.length > 0.35
                and self.arm.road >= 6.0
                and (not drop or abs(deck.length - 2.80) < 0.025)
            ):
                self.mesh.face(pts, slot)
                plates.deck(deck, self.m, self.style, drop)
                _edge(_Sheet(self.mesh, pts, self.arm.pavement), self.m, drop)
                self.lane = None
                return
        super().face(pts, slot, collide)


class Network(PlatedStreets):
    def __init__(self, chunks, *, district_bridges=False):
        super().__init__(chunks, district_bridges=district_bridges)
        self.fronts = Frontages(chunks, self.edges)
        self.finish = None

    def _surface(self, mesh, arm, crossings, slots, road):
        target = Course(mesh, slots, arm, road, self.hubs, self.places)
        # The old maritime and service variants carry real inspection covers.
        # They already have a more detailed pavement of their own.
        if road["is_bridge"] or road["is_stair"] or not target.channel or target.service or arm.road < 6.0:
            return super()._surface(mesh, arm, crossings, slots, road)
        target.style = self.fronts.lookup(arm, target.m)
        # Bright machined returns belong to inspection hubs. The uninterrupted
        # runs reuse the dark conduit casing already in the outlying palettes.
        if arm.a not in self.hubs and arm.b not in self.hubs:
            target.m.steel = target.m.housing
        target.cast = self.finish.writer(mesh, arm, target.style) if self.finish else mesh
        StreetNetwork._surface(target, arm, crossings, slots, road)
