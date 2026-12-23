"""Graded ceramic and metal carriageways for the NEXT exterior.

The base network still owns the exact miters, surface diagonals, rainwater
fall, crossings and dipped curbs. Split only its rendered faces into panels.
The original physics triangles are paired at export in publish_plating.
"""

from __future__ import annotations
from collections import defaultdict
import math

from .street_surface import StreetNetwork, lerp


def _diagonal(poly, sign):
    """Clip a convex cell to one of the host triangles in (along, across)."""
    a, b = poly[-1]
    start = (a - b) * sign
    out = []
    for x, y in poly:
        end = (x - y) * sign
        if end * start < 0.0:
            t = a + start / (start - end) * (x - a)
            out.append((t, t))
        if end >= 0.0:
            out.append((x, y))
        a, b, start = x, y, end
    return out


class _Sheet:
    def __init__(self, mesh, corners, depth):
        self.mesh = mesh
        self.a, self.b, self.c, self.d = corners
        self.depth = depth
        self.planar = all(abs(a + c - b - d) < 1.0e-8 for a, b, c, d in zip(*corners))
        # A few source mitres fold back on the outside of steep forks.
        # Preserve the surveyed surface without adding inverted decoration.
        a, b, c, d = corners
        self.upright = (b[0] - a[0]) * (c[1] - a[1]) > (b[1] - a[1]) * (c[0] - a[0]) and (c[0] - a[0]) * (
            d[1] - a[1]
        ) > (c[1] - a[1]) * (d[0] - a[0])
        self.length = math.dist(self.a[:2], self.b[:2])

    def point(self, u, v, relief):
        a, b, c, d = self.a, self.b, self.c, self.d
        if u >= v:
            t, p, q, r = b, 1.0 - u, u - v, v
        else:
            t, p, q, r = d, 1.0 - v, v - u, u
        return (
            a[0] * p + t[0] * q + c[0] * r,
            a[1] * p + t[1] * q + c[1] * r,
            a[2] * p + t[2] * q + c[2] * r + relief,
        )

    def panel(self, u, w, lo, hi, mat, relief=0.0):
        """Along coordinates are fractions, lateral offsets are nominal metres."""
        y, z = lo / self.depth, hi / self.depth
        poly = ((u, y), (w, y), (w, z), (u, z))
        self.cut(poly, mat, relief)

    def cut(self, poly, mat, relief):
        # A sloping or flared road is a pair of triangles, not a plane.
        # Split at its baked diagonal even when a strip crosses at a shallow angle.
        cells = (
            (poly,)
            if self.planar or all(x >= y for x, y in poly) or all(x <= y for x, y in poly)
            else (_diagonal(poly, 1), _diagonal(poly, -1))
        )
        for cell in cells:
            self.mesh.face([self.point(a, b, relief) for a, b in cell], mat, collide=False)

    def plate(self, x, y, w, h, cut, mat, relief):
        a, b = x - 0.5 * w, x + 0.5 * w
        c, d = y - 0.5 * h, y + 0.5 * h
        points = (
            (a + cut, c),
            (b - cut, c),
            (b, c + cut),
            (b, d - cut),
            (b - cut, d),
            (a + cut, d),
            (a, d - cut),
            (a, c + cut),
        )
        self.cut([(u / self.length, v / self.depth) for u, v in points], mat, relief)

    def ribbon(self, lo, hi, mat, relief=0.0):
        self.panel(0.0, 1.0, lo, hi, mat, relief)


class _Metals:
    def __init__(self, slots):
        self.bronze = slots["mer_gold_trim"]
        self.iron = slots["mn_drain_grate"]
        self.grate = slots["mer_grate_steel"]
        self.steel = slots["sub_titanium_frame"]
        self.housing = slots["door_titanium_frame"]
        self.gold = slots["sub_emi_warm"]
        self.blue = slots["sub_emi_cyan"]
        self.pearl = slots["mer_plaza_travertine"]
        self.curb = slots["mn_sidewalk_curb"]
        self.granite = slots["mer_plaza_granite"]
        self.aggregate = slots["mer_industrial_deck"]


def _section(m, width, maritime):
    """Shared cross-section from the wet spine out to the passenger side.

    Meridian's 24 m street had a 1.38 m conduit with a 1.08 m grate
    and a brass and light strip roughly three metres to either side.
    Keep the same scale even when an avenue has much wider shoulders.
    """
    lamp = m.blue if maritime else m.gold
    shoulder = m.aggregate if width < 7.0 else m.granite
    return (
        (0.54, m.grate),
        (0.69, m.housing),
        (2.86, m.iron),
        (2.98, m.bronze),
        (3.045, m.housing),
        (3.135, lamp),
        (width - 0.52, shoulder),
        (width - 0.32, m.iron),
        (width, m.curb),
    )


def _sill(sheet, m, blue, service):
    """A recessed marker light at either side of the pedestrian strip."""
    w = sheet.depth
    for a, b, material in (
        (0.0, 0.062, m.iron),
        (0.062, 0.094, m.bronze),
        (0.906, 0.938, m.bronze),
        (0.938, 1.0, m.iron),
    ):
        sheet.panel(a, b, 0.0, w, material)
    for start, end in ((0.094, 0.122), (0.878, 0.906)):
        sheet.panel(start, end, 0.0, w - 0.88, m.housing)
        sheet.panel(start, end, w - 0.88, w, m.blue if blue else m.gold)
    sheet.panel(0.122, 0.878, 0.0, w, m.pearl)
    if not service:
        return
    # The covers over the trench can be lifted without closing the road.
    length = sheet.length
    sheet.plate(0.5 * length, 0.383, 1.946, 0.748, 0.092, m.housing, 0.006)
    sheet.plate(0.5 * length, 0.384, 1.839, 0.648, 0.067, m.steel, 0.011)
    for u in (0.241, 0.665):
        sheet.panel(u, u + 0.094, 0.177, 0.247, m.iron, 0.017)
        sheet.panel(u, u + 0.073, 0.247, 0.274, m.bronze, 0.019)
    # Quiet joints between adjacent stone keys, with small locking tabs.
    n = round((w - 0.847) / 1.85)
    for i in range(n):
        v = 0.847 + (w - 0.847) * i / n
        sheet.panel(0.122, 0.878, v - 0.013, v + 0.013, m.aggregate, 0.007)
        u = 0.145 if i % 2 else 0.732
        sheet.panel(u, u + 0.123, v - 0.035, v + 0.035, m.housing, 0.012)
        sheet.panel(u + 0.019, u + 0.076, v - 0.019, v + 0.019, m.bronze, 0.018)


def _service(sheet, m):
    """Civic service loop. Recessed slab latch and ribbed cable trays."""
    length, width = sheet.length, sheet.depth
    # The high-traffic section has a narrower rib pitch and wide clamps
    # at the splice positions in mf01_*. Leave those existing clamps free.
    rounds = max(1, round(length / 5.88))
    n = max(2, round(length / 1.27))
    for i in range(n):
        u = (i + 0.5) / n
        if abs((u * rounds) % 1.0 - 0.5) * length / rounds > 0.17:
            sheet.panel(u - 0.042 / length, u + 0.042 / length, 0.0, 0.538, m.steel, 0.009)
    if length < 3.5 or width < 7.0:
        return
    sheet.ribbon(width - 1.687, width - 1.652, m.housing, 0.007)
    # Hatches at alternate ends of utility slabs. This stays within one
    # shoulder even where its outer edge flares on an uphill section.
    key = round(sheet.a[0]) + 3 * round(sheet.a[1])
    x = length * (0.261 if key % 2 else 0.743)
    y = width - 1.061
    sheet.plate(x, y, 1.541, 0.742, 0.108, m.iron, 0.008)
    sheet.plate(x, y, 1.446, 0.673, 0.084, m.steel, 0.013)
    for i in range(7):
        t = (x - 0.495 + 0.127 * i) / length
        sheet.panel(t, t + 0.073 / length, y - 0.254, y + 0.254, m.housing, 0.018)
    sheet.plate(x + 0.492, y, 0.237, 0.563, 0.046, m.housing, 0.018)
    for i in (-1, 1):
        a = (x + 0.492 + i * 0.067) / length
        sheet.panel(a - 0.015 / length, a + 0.015 / length, y - 0.214, y + 0.214, m.bronze, 0.022)
    # Fixed lift key set on the channel side of the expansion joint.
    sheet.plate(x, 3.337, 0.527, 0.261, 0.069, m.housing, 0.008)
    sheet.plate(x, 3.337, 0.422, 0.188, 0.046, m.bronze, 0.014)
    sheet.panel((x - 0.128) / length, (x + 0.128) / length, 3.302, 3.372, m.iron, 0.021)


def _deck(sheet, m, profile, dipped, maritime, channel, service):
    w = sheet.depth
    x = sheet.length
    if dipped:
        _sill(sheet, m, maritime, service)
        return
    if not channel:
        # The unchannelled bridge decks have no central drain. The
        # outer light channel runs beside their retaining wall instead.
        apron = w - 0.48
        if w >= 8.0:
            apron = w - 0.73
            sheet.ribbon(apron, w - 0.59, m.bronze)
            sheet.ribbon(w - 0.59, w - 0.48, m.blue)
        sheet.ribbon(0.0, apron, m.aggregate)
        sheet.ribbon(w - 0.48, w - 0.32, m.iron)
        sheet.ribbon(w - 0.32, w, m.curb)
        return
    if x < 1.0:
        # The short dropped curb ramp ends in a cast threshold.
        sheet.ribbon(0.0, 0.69, m.iron)
        sheet.ribbon(0.69, w, m.aggregate)
        return
    v = 0.0
    for end, mat in profile:
        if mat in (m.blue, m.gold):
            # Luminaires are recessed into the joint. The unlit sections
            # share their edges with the powered sections in the same face.
            n = min(5, max(1, round(x / 13.0)))
            lead = 0.0
            for k in range(n):
                u, t = (k + 0.115) / n, (k + 0.567) / n
                sheet.panel(lead, u, v, end, m.iron)
                sheet.panel(u, t, v, end, mat)
                lead = t
            sheet.panel(lead, 1.0, v, end, m.iron)
        elif mat in (m.granite, m.aggregate) and x > 5.5:
            # Slab expansion joints terminate in the storm gutter.
            n = min(14, max(2, round(x / 6.12)))
            lead = 0.0
            for k in range(1, n):
                u, t = k / n - 0.017 / x, k / n + 0.017 / x
                sheet.panel(lead, u, v, end, mat)
                sheet.panel(u, t, v, end, m.housing)
                lead = t
            sheet.panel(lead, 1.0, v, end, mat)
        else:
            sheet.ribbon(v, end, mat)
        v = end
    if service:
        _service(sheet, m)


def _edge(sheet, m, dipped):
    """Rain slot and bronze cane strip. The curb keeps its physical rise."""
    w = sheet.depth
    if not sheet.upright:
        return
    if dipped:
        sheet.ribbon(0.036 * w, 0.164 * w, m.bronze, 0.017)
        sheet.ribbon(0.203 * w, 0.228 * w, m.iron, 0.014)
    else:
        sheet.ribbon(0.068 * w, 0.091 * w, m.iron, 0.013)
        n = min(22, round(sheet.length / 4.67))
        if n > 1:
            for k in range(1, n):
                gap = 0.015 / sheet.length
                sheet.panel(k / n - gap, k / n + gap, 0.093 * w, w, m.iron, 0.009)


def _lock(mesh, center, tip, corner, reverse, m, sections, cap, service):
    """Return the luminous strips and grate through one graded junction wedge.

    Each strip ends *on* the original mitre ray. The endpoint on a shared
    ray is independent of either approach's width, even for unequal roads.
    Raised details are separate from the physical and visible grade.
    """
    width = sections[-1][0]
    length = math.dist(center[:2], tip[:2])
    ray = math.dist(center[:2], corner[:2])
    if ray < 0.75 or length < 1.4:
        mesh.face([tip, center, corner] if reverse else [center, tip, corner], m.iron, collide=False)
        return

    def face(points, slot):
        mesh.face(points[::-1] if reverse else points, slot, collide=False)

    def axis(distance):
        return lerp(center, tip, distance / length)

    scale = min(math.sqrt(2.0) / ray, 0.186)

    def diag(distance):
        return lerp(center, corner, distance * scale)

    def enter(y):
        # A 1.68 m square forged cover around a 1.34 m grating.
        if cap and y < 0.84:
            return lerp(axis(0.84), diag(0.84), y / 0.84)
        if y > width - 1.0:
            return lerp(corner, center, (width - y) * scale)
        return diag(y)

    if cap:
        face((center, axis(0.67), diag(0.67)), m.grate)
        face((axis(0.67), axis(0.785), diag(0.785), diag(0.67)), m.housing)
        face((axis(0.785), axis(0.84), diag(0.84), diag(0.785)), m.bronze)

    # Split at the cover corner so no slivers, holes or radial streaks
    # appear between the casing and the continuous street channel.
    start = enter(0.0)
    outer = tip
    for i, (y, slot) in enumerate(sections):
        if cap and i == 2:
            head = enter(0.84)
            toe = lerp(tip, corner, 0.84 / width)
            face((start, outer, toe, head), slot)
            start, outer = head, toe
        end = enter(y)
        finish = lerp(tip, corner, y / width)
        face((start, outer, finish, end) if end != finish else (start, outer, finish), slot)
        start, outer = end, finish

    if cap:
        # Flush retaining ribs, perpendicular to the service trench. Each
        # spans one half of the grate. Keep clear of the cast centre frame.
        count = max(1, round((length - 0.84) / 1.24))
        head, toe = enter(0.54), lerp(tip, corner, 0.54 / width)
        for i in range(count):
            a, b = (i + 0.5) / count - 0.045 / (length - 0.84), (i + 0.5) / count + 0.045 / (length - 0.84)
            face(
                (
                    lerp(axis(0.84), tip, a, 0.011),
                    lerp(axis(0.84), tip, b, 0.011),
                    lerp(head, toe, b, 0.011),
                    lerp(head, toe, a, 0.011),
                ),
                m.steel,
            )

    if not service or not cap or min(length, width) < 7.0:
        return

    # Half of a diagonal expansion joint, a stepped brass knuckle over
    # the turn, and a rain collector parallel to its return channel.
    def panel(slot, height, *points):
        poly = [lerp(enter(y), lerp(tip, corner, y / width), (x - y) / (width - y), height) for x, y in points]
        face(poly, slot)

    r = width - 0.61
    panel(m.housing, 0.007, (3.5, 3.5), (3.555, 3.5), (r + 0.055, r), (r, r))
    panel(m.bronze, 0.011, (3.73, 3.73), (3.766, 3.73), (4.28, 4.241), (4.241, 4.241))
    panel(m.housing, 0.005, (3.141, 3.141), (4.67, 3.141), (3.608, 3.608))
    panel(m.steel, 0.012, (3.164, 3.164), (4.313, 3.164), (3.52, 3.52))
    panel(m.bronze, 0.017, (3.223, 3.223), (3.826, 3.223), (3.399, 3.399))
    t = (r + 3.72) * 0.5
    panel(
        m.housing,
        0.006,
        (t + 0.077, t - 0.019),
        (width - 0.51, t - 0.019),
        (width - 0.51, t + 0.019),
        (t + 0.119, t + 0.019),
    )
    for side in (-1.0, 1.0):
        y = t + side * 0.126
        panel(
            m.iron,
            0.013,
            (t + 0.316, y - 0.049),
            (t + 0.759, y - 0.049),
            (t + 0.759, y + 0.049),
            (t + 0.316, y + 0.049),
        )
        panel(
            m.bronze,
            0.019,
            (t + 0.477, y - 0.034),
            (t + 0.594, y - 0.034),
            (t + 0.594, y + 0.034),
            (t + 0.477, y + 0.034),
        )
    c = (3.17 + t) * 0.5
    x = width - 0.974
    panel(
        m.iron, 0.006, (x - 0.28, c - 0.585), (x + 0.28, c - 0.585), (x + 0.28, c + 0.585), (x - 0.28, c + 0.585)
    )
    panel(
        m.housing,
        0.011,
        (x - 0.207, c - 0.528),
        (x + 0.207, c - 0.528),
        (x + 0.207, c + 0.528),
        (x - 0.207, c + 0.528),
    )
    for i in range(-3, 4):
        y = c + 0.142 * i
        panel(
            m.steel,
            0.018,
            (x - 0.243, y - 0.031),
            (x + 0.244, y - 0.031),
            (x + 0.244, y + 0.031),
            (x - 0.243, y + 0.031),
        )


def _hubs(net, chunks):
    """Use forged covers only at junctions with a full, unobstructed fan."""
    entries = defaultdict(list)
    for chunk in chunks:
        for road in chunk["streets"]:
            left, right = net.halves(road)
            if not (left.junction or right.junction):
                continue
            for u, v in ((left, right), (right, left)):
                width = min(u.chainage(u.start[0]), u.chainage(v.end[0]))
                endcut = min(u.chainage(u.end[0]), u.chainage(v.start[0]))
                usable = (
                    not road["is_stair"]
                    and road["has_center_channel"]
                    and width >= 3.0
                    and endcut > max(u.chainage(u.start[0]), u.chainage(v.end[0])) + 0.3
                )
                entries[u.a].append(min(width, u.road) if usable else 0.0)
    return {key for key, lengths in entries.items() if len(lengths) >= 3 and min(lengths) > 0.0}


class _Course:
    """Read the signed fan and paired lane / curb faces in StreetNetwork order."""

    def __init__(self, mesh, slots, arm, road, hubs, places):
        self.mesh, self.slots, self.arm = mesh, slots, arm
        self.maritime = road["kind"] in ("waterfront", "riverfront")
        self.channel = road["has_center_channel"]
        self.m = _Metals(slots)
        self.hubs = hubs
        self.places = places
        self.service = self.maritime or arm.a in places or arm.b in places
        self.sections = _section(self.m, arm.road, self.maritime)
        self.lane = None

    def face(self, pts, slot, collide=True):
        if not collide:
            # The former painted bars, shoulder lines and surface strips.
            return
        arm, m = self.arm, self.m
        if slot == self.slots["mn_street_road"]:
            if len(pts) == 4:
                self.lane = pts
            elif pts[0] == arm.a or pts[1] == arm.b:
                reverse = pts[0] != arm.a
                center, tip = (arm.b, pts[0]) if reverse else (arm.a, pts[1])
                if math.dist(center[:2], tip[:2]) < 0.72 or not self.channel:
                    self.mesh.face(pts, m.aggregate, collide=False)
                else:
                    _lock(
                        self.mesh,
                        center,
                        tip,
                        pts[2],
                        reverse,
                        m,
                        self.sections,
                        center in self.hubs,
                        center in self.places,
                    )
            else:
                self.mesh.face(pts, m.aggregate, collide=False)
        else:
            self.mesh.face(pts, slot)
            if slot == self.slots["mn_sidewalk_curb"] and self.lane:
                dipped = all(
                    abs(u[2] - v[2] - 0.025) < 0.0001 for u, v in ((pts[0], self.lane[3]), (pts[1], self.lane[2]))
                )
                deck = _Sheet(self.mesh, self.lane, arm.road)
                if deck.length < 0.12 or not deck.upright:
                    self.mesh.face(self.lane, m.iron, collide=False)
                else:
                    _deck(deck, m, self.sections, dipped, self.maritime, self.channel, self.service)
                _edge(_Sheet(self.mesh, pts, arm.pavement), m, dipped)
                self.lane = None


class PlatedStreets(StreetNetwork):
    def __init__(self, chunks, *, district_bridges=False):
        super().__init__(chunks, district_bridges=district_bridges)
        self.hubs = _hubs(self, chunks)
        from .conservation.streets import TILES

        # Higher specification joints on quays and within one block of
        # a public station, market or civic square. Match across tile seams.
        anchors = [v[:3] for v in TILES.values()]
        anchors += [
            r["origin"] for c in chunks for k in ("station_aprons", "markets", "berths") for r in c.get(k, [])
        ]
        self.places = {
            a for a in {p for p, _ in self.edges} if any(math.dist(a, anchor) < 82.0 for anchor in anchors)
        }

    def _surface(self, mesh, arm, crossings, slots, road):
        target = _Course(mesh, slots, arm, road, self.hubs, self.places)
        StreetNetwork._surface(target, arm, crossings, slots, road)
