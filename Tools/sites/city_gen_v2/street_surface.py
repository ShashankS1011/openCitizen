"""Build one conforming carriageway and curb network across all city tiles.

Each directed road owns its left half. Two outgoing half roads meet at the
same miter (including Z). Streets can therefore curve, climb or change width
at a junction without laying a sidewalk disc across the entire intersection.
The resulting edges are also used to connect building terraces to the road.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import math

if __package__:
    from .chunk_mesh import ChunkMesh, XYZ
else:
    from chunk_mesh import ChunkMesh, XYZ


def lerp(a: XYZ, b: XYZ, f: float, lift: float = 0) -> XYZ:
    return (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]),
            a[2] + f * (b[2] - a[2]) + lift)


def lift(p: XYZ, height: float) -> XYZ:
    return p[0], p[1], p[2] + height


@dataclass
class HalfRoad:
    a: XYZ
    b: XYZ
    road: float
    pavement: float
    # [inner, outer] vertices, each on the left side, looking from a to b.
    start: tuple[XYZ, XYZ] | None = None
    end: tuple[XYZ, XYZ] | None = None
    junction: bool = False

    def __post_init__(self):
        self.length = math.dist(self.a[:2], self.b[:2])
        self.dx = (self.b[0] - self.a[0]) / self.length
        self.dy = (self.b[1] - self.a[1]) / self.length
        self.grade = (self.b[2] - self.a[2]) / self.length
        self.angle = math.atan2(self.dy, self.dx)

    def chainage(self, p: XYZ) -> float:
        return (p[0] - self.a[0]) * self.dx + (p[1] - self.a[1]) * self.dy

    def curb(self, q: float) -> XYZ:
        return lerp(self.start[0], self.end[0], q, 0.16)

    def outside(self, q: float) -> XYZ:
        return lerp(self.start[1], self.end[1], q, 0.16)


def _miter(left: HalfRoad, right: HalfRoad, outer: bool) -> XYZ:
    r = left.road + (left.pavement if outer else 0)
    s = right.road + (right.pavement if outer else 0)
    # Intersect parallel offsets. At an acute fork, bound the miter before
    # the next node. At a nearly straight transition, average both normals.
    theta = (right.angle - left.angle) % math.tau
    sine, cosine = math.sin(theta), math.cos(theta)
    if abs(sine) < 0.12 and cosine < 0:
        x, y = (s * right.dy - r * left.dy) * .5, (r * left.dx - s * right.dx) * .5
    else:
        travel = (s + r * cosine) / (sine if abs(sine) > 1e-6 else 1e-6)
        x, y = travel * left.dx - r * left.dy, travel * left.dy + r * left.dx
        distance = math.hypot(x, y)
        limit = min(max(r, s) * 2.3, max(r, s) + min(left.length, right.length) * .45)
        if distance > limit:
            x, y = x * limit / distance, y * limit / distance
    z = ((x * left.dx + y * left.dy) * left.grade + (x * right.dx + y * right.dy) * right.grade) * .5
    return left.a[0] + x, left.a[1] + y, left.a[2] + z


# Survey endpoints in original city metres. These are the four short streets
# carrying the high east loop between three blocks, across tiles 21, 25 and 26.
REFITTED_STREETS = (
    ((1784.63, 874.34, 33.33), (1780.83, 885.80, 34.15)),
    ((1907.11, 888.11, 34.44), (1904.62, 899.85, 35.29)),
    ((1903.16, 845.26, 32.59), (1918.90, 842.49, 32.49)),
    ((1904.62, 899.85, 35.29), (1902.12, 911.59, 36.18)),
)


class StreetNetwork:
    def __init__(self, chunks, *, district_bridges=False):
        self.edges = {}
        self.bridges = []
        arms = defaultdict(list)
        for chunk in chunks:
            for road in chunk["streets"]:
                if district_bridges and road.get("is_bridge"):
                    self.bridges.append(road)
                a, b = tuple(road["p0"]), tuple(road["p1"])
                for p, q in ((a, b), (b, a)):
                    arm = HalfRoad(p, q, road["width_m"] * .5, road["sidewalk_m"])
                    self.edges[p, q] = arm
                    arms[p].append(arm)
        for ring in arms.values():
            ring.sort(key=lambda e: e.angle)
            for i, outgoing in enumerate(ring):
                incoming = ring[(i + 1) % len(ring)]
                outgoing.junction = len(ring) >= 3
                joint = (_miter(outgoing, incoming, False), _miter(outgoing, incoming, True))
                outgoing.start = self.edges[incoming.b, incoming.a].end = joint

        # A short bridge neck can have two junctions wider than the link.
        # The resulting reversed kerb used to fold the end triangles back
        # over one another, at grades up to 60 cm apart. Replace its two
        # miters with one shared tip, including both adjoining approaches.
        joins = {}
        for bridge in self.bridges:
            for arm in self.halves(bridge):
                if arm.chainage(arm.end[0]) <= arm.chainage(arm.start[0]):
                    tip = tuple(lerp(a, b, .5) for a, b in zip(arm.start, arm.end))
                    joins[arm.start] = joins[arm.end] = tip
        if joins:
            for arm in self.edges.values():
                arm.start = joins.get(arm.start, arm.start)
                arm.end = joins.get(arm.end, arm.end)

        if district_bridges:
            self._join_short_pavements()

    def _join_short_pavements(self):
        """Keep the two outer mitres of a short sidewalk in street order.

        The inner kerb and both elevations are already right. If the two
        back edges cross, the pavement folds into an extra step. Pull the
        back corners in to leave two thirds of the kerb length between
        them. Both adjacent arms share the same new corner. Limit repairs
        to surveyed links with replacement ground and collision in the kit.
        """
        joins = {}
        for a, b in REFITTED_STREETS:
            for pair in ((a, b), (b, a)):
                arm = self.edges.get(pair)
                if arm is None:
                    continue
                first, last = (arm.chainage(end[0]) for end in (arm.start, arm.end))
                gap = last - first
                if gap < .75 or arm.chainage(arm.end[1]) >= arm.chainage(arm.start[1]):
                    continue
                for end, at, side in ((arm.start, first, 1.), (arm.end, last, -1.)):
                    inner, outer = end
                    x, y, z = outer
                    delta = at + side * .17 * gap - arm.chainage(outer)
                    joins[end] = (inner, (x + arm.dx * delta, y + arm.dy * delta, z))
        if joins:
            for arm in self.edges.values():
                arm.start = joins.get(arm.start, arm.start)
                arm.end = joins.get(arm.end, arm.end)

    def halves(self, road):
        a, b = tuple(road["p0"]), tuple(road["p1"])
        return self.edges[a, b], self.edges[b, a]

    def emit(self, mesh: ChunkMesh, road: dict, slots: dict[str, int]) -> None:
        left, right = self.halves(road)
        # Keep the start of each ramp and zebra crossing beyond the junction.
        # Very short, skewed or mountain segments use the next crossing.
        length = left.length
        low = max(left.chainage(left.start[0]), left.chainage(right.end[0]), 0) + .85
        high = min(left.chainage(left.end[0]), left.chainage(right.start[0]), length) - .85
        crossings = []
        if high - low >= 2.8 and not (road["is_bridge"] or road["is_stair"]):
            if left.junction:
                crossings.append(low + 1.4)
            if right.junction and (not crossings or high - low > 8.0):
                crossings.append(high - 1.4)
        for arm, distances in ((left, crossings), (right, [length - v for v in crossings])):
            self._surface(mesh, arm, distances, slots, road)

    @staticmethod
    def _surface(mesh: ChunkMesh, arm: HalfRoad, crossings: list, slots: dict, road: dict) -> None:
        lane = slots["mn_stair_stone"] if road["is_stair"] else slots["mn_street_road"]
        stone, border = slots["mn_sidewalk_curb"], slots["mn_stair_stone"]
        iron, wall = slots["mn_drain_grate"], slots["mn_retaining_wall"]
        paint, tactile = slots["mn_road_marking"], slots["tactile_yellow"]
        start, end = arm.start[0], arm.end[0]
        s0, s1 = arm.chainage(start), arm.chainage(end)
        length = arm.length
        if arm.start is arm.end:
            mesh.face((arm.a, arm.b, start), lane)
            return
        if s1 - s0 < .2:
            # Miter tips can cross at tiny highway islands. Fan inwards to
            # seal just the clipped wedge, never cap the whole junction.
            for a, b in ((arm.a, arm.b), (arm.b, end), (end, start), (start, arm.a)):
                center = lerp(arm.a, arm.b, .5)
                cross = (a[0]-center[0])*(b[1]-center[1]) - (b[0]-center[0])*(a[1]-center[1])
                mesh.face((center, a, b) if cross > 0 else (center, b, a), lane)
            return
        # Split the deck and the sidewalk at identical stations on both
        # sides of a crossing. The dropped curb slopes back up over 80 cm.
        cuts = {0.: .16, 1.: .16}
        for crossing in crossings:
            for side in (-1, 1):
                for dist, rise in ((1.4, .025), (2.2, .16)):
                    cuts[(crossing + side * dist - s0) / (s1 - s0)] = rise
        distances = sorted(cuts)

        def middle(q):
            return lerp(arm.a, arm.b, max(0., min(1., (s0 + (s1 - s0) * q) / length)))

        # Junction approach triangles join at the centerline. The arms of
        # the opposite direction share exactly the same miter at either end.
        if s0 > .001:
            mesh.face((arm.a, middle(0), start), lane)
        if s1 < length - .001:
            mesh.face((middle(1), arm.b, end), lane)
        for f, g in zip(distances, distances[1:]):
            ca, cb = middle(f), middle(g)
            ra, rb = lerp(start, end, f), lerp(start, end, g)
            ia, ib = lift(ra, cuts[f]), lift(rb, cuts[g])
            oa, ob = arm.outside(f), arm.outside(g)
            mesh.face((ca, cb, rb, ra), lane)
            mesh.face((ra, rb, ib, ia), border)
            mesh.face((ia, ib, ob, oa), stone)
            # Retaining wall faces away from the street. The road underside
            # is only visible on bridges.
            ma, mb = lift(oa, -3.5), lift(ob, -3.5)
            mesh.face((oa, ob, mb, ma), wall)
            if road["is_bridge"]:
                mesh.face((ma, mb, lift(cb, -3.34), lift(ca, -3.34)), wall)

            def strip(a, b, c, d, lo, hi, mat, z=.018):
                mesh.face((lerp(a, c, lo, z), lerp(b, d, lo, z), lerp(b, d, hi, z),
                           lerp(a, c, hi, z)), mat, collide=False)

            at_crossing = cuts[f] == cuts[g] == .025
            if at_crossing:
                n = max(4, round(arm.road))
                for k in range(n):
                    strip(ca, cb, ra, rb, (k + .21) / n, (k + .70) / n, paint)
                strip(ia, ib, oa, ob, .035, .16, tactile)
                strip(ia, ib, oa, ob, .20, .228, iron)
            else:
                strip(ia, ib, oa, ob, .06, .081, iron)
                if road["has_center_channel"] and arm.road >= 5:
                    # Recessed utility channel in the median, with a thin
                    # limestone edge. End caps stop before the intersection.
                    strip(ca, cb, ra, rb, 0., .24 / arm.road, iron, .026)
                    strip(ca, cb, ra, rb, .24 / arm.road, .32 / arm.road, paint)
                if arm.road > 8:
                    strip(ca, cb, ra, rb, .928, .942, paint)
            # At the edge near the curb, score paving units and add metal
            # covers. Their collision stays on the unbroken sidewalk.
            count = min(18, int(math.dist(ia, ib) / 4.5))
            if not at_crossing and count > 1:
                half = .016 / math.dist(ia, ib)
                for k in range(1, count):
                    strip(ib, ob, ia, oa, k / count - half, k / count + half, iron, .010)
