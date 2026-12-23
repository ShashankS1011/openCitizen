"""Locate the ends of Meridian's walking surfaces on the actual plated street.

A centreline buffer is a poor guide to a street corner. The left and right
pavements have different mitres, ramp stations and usually different grades.
Read the same oriented pairs that the base compiler sends to street_plating.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
import math

import numpy as np
import shapely as s

from ...conservation.streets import PickFaces, TILES
from ...street_plating import PlatedStreets
from ...street_surface import StreetNetwork
from .. import survey

_SLOTS = {
    k: k
    for k in (
        "mn_stair_stone",
        "mn_street_road",
        "mn_sidewalk_curb",
        "mn_drain_grate",
        "mn_retaining_wall",
        "mn_road_marking",
        "tactile_yellow",
    )
}


@dataclass(frozen=True)
class Span:
    walk: tuple
    road: tuple
    depth: float
    shoulder: float
    landing: bool
    service: bool
    blocked: tuple = ()


class _Streets(PlatedStreets):
    def __init__(self, chunks):
        super().__init__(chunks, district_bridges=True)
        self.beds = []

    def _surface(self, out, arm, crossings, slots, road):
        faces = PickFaces()
        StreetNetwork._surface(faces, arm, crossings, _SLOTS, road)
        quay = road["kind"] in ("waterfront", "riverfront")
        service = quay or arm.a in self.places or arm.b in self.places
        for lane, kerb in faces.pairs:
            self.beds.extend([lane, kerb])
            rise = [round(kerb[i][2] - lane[3 - i][2], 5) for i in (0, 1)]
            if rise[0] != rise[1] or math.dist(kerb[0][:2], kerb[1][:2]) < 2.46:
                continue  # never decorate the ramp wings or the tiny mitre tails
            out.append(Span(tuple(kerb), tuple(lane), arm.pavement, arm.road, rise[0] == 0.025, service))


def traffic(lanes):
    """Conservative occupied area, including both ends swinging out in a turn.

    The signed lanes use a 2.64 x 1.31 m half-envelope. Include larger bodywork
    and join adjacent poses with a convex sweep. No dependence on ride height.
    """
    sections = []
    for line in lanes:
        row = np.asarray(line["samples"])
        front = row[:, 3:5]
        right = front[:, ::-1] * (1.0, -1.0)
        box = np.stack(
            [row[:, :2] + a * 3.10 * front + b * 1.57 * right for a in (-1.0, 1.0) for b in (-1.0, 1.0)],
            axis=1,
        )
        sections.extend(s.convex_hull(s.linestrings(np.concatenate((box[:-1], box[1:]), axis=1))))
    return s.STRtree(sections)


def hosts(world, lanes, blocks, outlines):
    """Yield a span and the actual block behind its outer edge, in site metres."""
    chunks = world["chunks"]
    streets = _Streets(chunks)
    parts = []
    for road in survey.chunks(world, "streets"):
        if road["is_bridge"] or road["is_stair"] or not road["has_center_channel"]:
            continue
        # The four axes with hand-laid covers and kerb returns own their street.
        mid = tuple((x + y) * 0.5 for x, y in zip(road["p0"], road["p1"]))
        if any(math.dist(mid, a[:3]) < 63.0 and (mid[0] == a[0] or mid[1] == a[1]) for a in TILES.values()):
            continue
        streets.emit(parts, road, None)
    if not parts:
        return

    # The station builder cuts holes right through the road and the pavement.
    # Protect the entire span even where only a single corner has been cut.
    holes = s.STRtree([s.Polygon(cut["ring"]) for cut in survey.chunks(world, "station_cuts")])
    protected = traffic(lanes)
    xyz = np.array([item.walk for item in parts])
    walks = xyz[:, :, :2]
    roads = np.array([item.road for item in parts])[:, :, :2]
    # Only the outer service band is used. The central half is a moving lane.
    laneside = roads.copy()
    laneside[:, :2] = 0.64 * roads[:, 3:1:-1] + 0.36 * roads[:, :2]
    # A walking strip crosses the carriageway at a dropped kerb. Do not
    # place a service cover anywhere on a crossing used by a service vehicle.
    dipped = np.array([r.landing for r in parts])
    laneside[dipped] = roads[dipped]
    strip = s.convex_hull(s.linestrings(np.concatenate((laneside, walks), axis=1)))
    omit = ~s.is_valid(strip)
    # If a mitre folds back over the next station, another arm, or a
    # neighbour's dipped kerb, the strip no longer has just two parents.
    axes = np.array(streets.beds)[:, :, :2]
    surfaces = s.polygons(axes)
    bad = ~s.is_valid(surfaces)
    surfaces[bad] = s.convex_hull(surfaces[bad])
    inside = s.buffer(s.polygons(np.concatenate((walks, roads))), -0.042, join_style="bevel", quad_segs=1)
    indices, _ = s.STRtree(surfaces).query(inside, predicate="intersects")
    overlap = np.bincount(indices, minlength=len(parts) * 2).reshape(2, -1)
    omit |= (overlap != 1).any(0)
    for index in (holes, protected):
        omit[index.query(strip, predicate="dwithin", distance=0.12)[0]] = True

    obstructions = bearings(world, strip, xyz)
    # Tied terrace distances are possible on clipped corner lots. Keep the
    # smaller stable block id regardless of the order GEOS visits its tree.
    owners = np.full(len(parts), len(blocks), dtype=int)
    points = s.points(walks[:, 2:].mean(1))
    indices, nearest = s.STRtree(outlines).query_nearest(points)
    np.minimum.at(owners, indices, nearest)
    for i in np.flatnonzero(~omit):
        yield replace(parts[i], blocked=tuple(obstructions.get(i, ()))), blocks[owners[i]]


class _Subgrade(StreetNetwork):
    @staticmethod
    def emit(*args):
        # The carriageway and its own sidewalk remain available for inlays.
        pass


def bearings(world, strips, walks):
    """Existing steps, alley mouths, plinths and parcel copings own their footprint.

    Replay the actual deck cuts. Authoring polygons can omit a riser and a few
    quays have terrace triangles beyond their survey outline. Test one terrain
    chunk at a time; there is no dependence on a cooked mesh or a local cache.
    """
    from ...build_meridian_next_chunks import build_chunk

    obstacles = defaultdict(list)
    network = _Subgrade(world["chunks"], district_bridges=True)
    tree = s.STRtree(strips)
    low, high = walks[:, :, 2].min(1) - 0.8, walks[:, :, 2].max(1) + 0.8
    for chunk in world["chunks"]:
        # The elevated rail and separate quay decks are outside the road bed.
        other = dict(chunk, rail_splines=[], berths=[])
        solid = build_chunk(other, network)
        arrays = list(solid.triangles().values())
        if not arrays:
            continue
        triangles = np.concatenate(arrays) + np.asarray(chunk["origin"])
        ab, ac = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
        plane = triangles[np.abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) > 0.00001]
        faces = s.polygons(plane[:, :, :2])
        jj, ii = tree.query(faces, predicate="intersects")
        take = (plane[jj, :, 2].max(1) >= low[ii]) & (plane[jj, :, 2].min(1) <= high[ii])
        for i, j in zip(ii[take], jj[take]):
            obstacles[i].append(faces[j])
    return obstacles
