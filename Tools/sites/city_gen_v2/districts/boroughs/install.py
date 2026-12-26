"""Prove every borough setting and its visitors, then add them to the city.

The retained streets must be installed first. A setting which touches a live
walk or somebody's place is dropped, together with its own visit. A place loses
only those slots which cannot be reached in both directions.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
import shapely as s

from .. import aisle_clearance as ac, court_gardens, everyday, layers, maisonettes, street_kitchens
from ..legacy_links import geometry, live, verify
from ..podia import joint
from ...quarters import paving
from ...quarters.publish import packed
from . import addresses, deck, modules

OWN = ("ub49_maison_", "ub49_courtgarden_", "ub49_kitchen_", "ub49_square_", "ub49_verge_")
OWN += ("ub49_quay_", "ub49_streetlife_", "ub49_streetgoods_")
SIDE = 3.0  # Clear level ground beside a hauler.


def export(folder, keys):
    for key in keys:
        if key.startswith("ub49_maison_"):
            yield maisonettes.export(folder, key.removeprefix("ub49_maison_"))
        elif key.startswith(court_gardens.PREFIX):
            yield _studio(folder, key, lambda m, k=key: court_gardens.build(m, k.removeprefix(court_gardens.PREFIX)))
        elif key in street_kitchens.WORKTOPS:
            yield street_kitchens.export(folder, street_kitchens.WORKTOPS[key])
        elif key.startswith(everyday.PREFIX):
            yield _studio(folder, key, everyday.builder(key))
        else:
            raise ValueError("No builder for " + key)


def _studio(folder, key, build):
    from ...urban_blocks import kit

    m = kit.studio()
    build(m)
    return kit.export(m, key, folder)


class Existing:
    """Walks and occupied places of the finished city, as plan geometry."""

    def __init__(self, data):
        self.lines, self.level = [], []
        for row in data["walks"]:
            p = np.asarray(row[2:], float).reshape(-1, 3)
            for a, b in zip(p, p[1:]):
                self.lines.append(s.LineString([a[:2], b[:2]]))
                self.level.append((min(a[2], b[2]), max(a[2], b[2])))
        self.walks = s.STRtree(self.lines)
        self.people = [u["point"] for p in data["activity"]["places"] for u in p["slots"]]
        self.people += [u["approach"] for p in data["activity"]["places"] for u in p["slots"]]
        self.spots = s.STRtree([s.Point(p[:2]) for p in self.people])

    def touches(self, item):
        area = item.outline
        z = item.z
        for i in self.walks.query(area, predicate="dwithin", distance=0.40):
            lo, hi = self.level[i]
            if lo < z + 2.6 and hi > z - 1.9:
                return "walk"
        for i in self.spots.query(area, predicate="dwithin", distance=0.34):
            if abs(self.people[i][2] - z) < 2.2:
                return "place"
        return ""


def _haul(scene, item, slot):
    """Somebody lifting boxes needs a level strip of three metres on one side."""
    a = item.axis
    x, y = slot["point"][:2]
    ux, uy = a.rotation
    for sign in (1.0, -1.0):
        line = np.array([[x, y, slot["point"][2]], [x + sign * SIDE * ux, y + sign * SIDE * uy, slot["point"][2]]])
        if joint._both(scene, line):
            return True
    return False


def _chat(lot_items, visits, bid, zone):
    """Two neighbours talk half a step off the path of a busy setting."""
    for v in visits:
        if v.item.role not in ("home", "trade", "kitchen", "gameboard", "notices", "basin", "bench", "bay_bench", "garments"):
            continue
        stem = v.paths[0]
        a, b = stem[-2], stem[-1]
        run = np.linalg.norm(b[:2] - a[:2])
        if run < 3.2:
            continue
        d = (b - a) / run
        side = np.array([-d[1], d[0], 0.0])
        for along in (0.5, 0.35, 0.65):
            for sign in (1.0, -1.0):
                mid = a + d * run * along + side * sign * 1.45
                pair = [mid - d * 0.54, mid + d * 0.54]
                yield v, [np.round(p, 5) for p in pair], along


def _chatting(v, points, number):
    place = dict(v.place)
    place["id"] = f"{place['block']}/neighborhood/{number}/chatting"
    place["kind"] = "chatting"
    place["day"], place["night"] = (round(min(1.0, place[k] * f), 4) for k, f in (("day", 0.9), ("night", 0.75)))
    slots, paths = [], []
    for i, p in enumerate(points):
        aim = (points[1 - i] - p) * (1.0, 1.0, 0.0)       # people stand upright on a slope too: the game takes only a level direction
        aim = aim / np.linalg.norm(aim)
        slots.append(dict(use="stand", point=p.tolist(), approach=p.tolist(), seat_height=0.0,
                          facing=[round(float(k), 6) for k in aim]))
        end = np.asarray(v.item.destination, float)
        paths.append(np.array([p, end]))
    place["slots"] = slots
    return addresses.Visit(v.item, place, paths)


def survey(data, settings, zones, folders, *, progress=None, chats=1):
    """Return the retained settings, their walks and places, and what was held."""
    held, dropped = Counter(), Counter()
    existing = Existing(data)
    kept = {}
    for bid, items in settings.items():
        rows = []
        for q in items:
            why = existing.touches(q)
            if why:
                dropped[why, q.role] += 1
            else:
                rows.append(q)
        kept[bid] = rows
    poses = [[q.key, q.pose] for bid in sorted(kept) for q in kept[bid]]
    world = geometry.Geometry(layers.trial(data, poses), folders)
    nodes = live.quarter_nodes(data)
    visits = {b: addresses.appointments(zones[b], b, kept[b]) for b in sorted(kept)}
    physical = ac.Furnishings(world.district, [dict(placements=poses)], extra=OWN)
    # Prove slots with everyone else present, across block boundaries too.
    people = ac.Occupants([dict(activity=[v.place for rows in visits.values() for v in rows])])
    final = {}
    for n, bid in enumerate(sorted(visits)):
        lot = visits[bid]
        good = []
        lines = [p for v in lot for p in v.paths]
        scene = world.scene(lines) if lines else None
        for v in lot:
            slots, paths = [], []
            for i, (slot, path) in enumerate(zip(v.place["slots"], v.paths, strict=True)):
                why = _route(world, scene, physical, people, nodes, v, i, slot, path)
                if not why and v.place["kind"] == "haul" and v.item.role == "flatcart":
                    why = "" if _haul(world.scene([_strip(v.item, slot)]), v.item, slot) else "no haul strip"
                if why:
                    held[why, v.place["kind"], slot["use"]] += 1
                    continue
                slots.append(slot)
                paths.append(path)
            if slots:
                v.place["slots"], v.paths = slots, paths
                good.append(v)
        number = len(kept[bid])
        count = 0
        for v, pair, _ in _chat(kept[bid], good, bid, zones[bid]):
            if count >= chats:
                break
            c = _chatting(v, pair, number)
            local = world.scene(c.paths)
            mates = ac.Occupants([dict(activity=[x.place for x in good])])
            if any(
                _route(world, local, physical, people, nodes, c, i, slot, path)
                or next(mates.others((c.place["id"], i), path), None)
                for i, (slot, path) in enumerate(zip(c.place["slots"], c.paths))
            ):
                continue
            if any(s.LineString(p[:, :2]).distance(s.Point(q[:2])) < 0.62
                   for x in good for p in x.paths for q in pair):
                continue
            good.append(c)
            number += 1
            count += 1
        final[bid] = good
        if progress:
            progress(n + 1, bid, len(kept[bid]), len(good))
    world.check()
    return kept, final, dict(held=held, dropped=dropped)


def _strip(item, slot):
    x, y, z = slot["point"]
    ux, uy = item.axis.rotation
    return np.array([[x - SIDE * ux, y - SIDE * uy, z], [x + SIDE * ux, y + SIDE * uy, z]])


def _route(world, scene, physical, people, nodes, visit, index, slot, path):
    """First reason why this person cannot come here and leave again."""
    if tuple(path[-1]) not in nodes:
        return "retired address"
    ident = visit.place["id"], index
    point = np.asarray(slot["point"], float)
    lines = [path]
    if np.linalg.norm(point[:2] - path[0][:2]) > 0.01:
        lines.append(np.array([path[0], point]))
    for line in lines:
        if world.occupants.intersects(line):
            return "existing person"
        if next(people.others(ident, line), None) is not None:
            return "neighbour"
    if not geometry.course_ok(path):
        return "grade"
    if not joint._both(scene, path):
        return "obstructed"
    if fixture := physical.obstruction(path):
        return "art " + modules.family(fixture) if modules.family(fixture) else "art"
    return ""


def commit(data, traffic, visits):
    """Append the walks and places. Existing node numbers never move."""
    start = len(data["walks"])
    walks, places = [], []
    for bid in sorted(visits):
        for v in visits[bid]:
            v.place["walk"] = start + len(walks)
            for slot, path in zip(v.place["slots"], v.paths, strict=True):
                if list(path[0]) != list(slot["approach"]):
                    raise ValueError(("Wrong side of a slot", v.place["id"]))
                walks.append([bid, 15, *np.asarray(path, float).ravel().tolist()])
            places.append(v.place)
    if not walks:
        return dict(walks=0, places=0)
    numbers = list(range(start, start + len(walks)))
    anchors = live.quarter_nodes(data)
    if any(tuple(r[-3:]) not in anchors for r in walks):
        raise ValueError("Unconfirmed borough address")
    routes = dict(traffic, paths=traffic["paths"] + numbers, stops=traffic["stops"] + numbers)
    rows = [*data["activity"]["places"], *places]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Repeated borough address")
    result = dict(data, walks=data["walks"] + walks, activity=dict(data["activity"], places=rows))
    graph = verify.graph(result, routes)
    before = data["walkways"]
    if graph["points"][: len(before["points"])] != before["points"] or any(
        graph[k] != before[k] for k in ("portals", "doors", "upper")
    ):
        raise ValueError("A public entrance moved after furnishing")
    graph["approaches"] = before["approaches"]
    result["walkways"] = graph
    nodes = live.quarter_nodes(result)
    if any(tuple(u["approach"]) not in nodes for p in places for u in p["slots"]):
        raise ValueError("Unnumbered borough approach")
    data.update(result)
    traffic.update(routes)
    return dict(walks=len(walks), places=len(places), kinds=dict(Counter(p["kind"] for p in places)))


def pave(district, data, land, editions, routes, kept):
    """Redraw the paving sectors whose blocks now have settings on them."""
    folder = district.work / "meridian_paving"
    if folder.is_symlink():
        raise ValueError("Pave only in a private stage")
    path = folder / "meridian_paving.json"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != data["paving"]:
        raise ValueError("Paving changed before this survey")
    doc = json.loads(raw)

    def relief(plan):
        rows = kept.get(plan.block)
        if rows:
            yield from deck.courses(plan, editions[plan.block], routes[plan.block], rows)
        else:
            yield from paving.courses(plan)

    counts = Counter()
    with TemporaryDirectory(dir=district.work) as scratch:
        out = Path(scratch)
        for part in doc["parts"]:
            if not any(kept.get(b) for b in part["blocks"]):
                continue
            before = part["triangles"]
            item = paving.sector(part["id"], [land[b] for b in part["blocks"]], out, part["position"], relief=relief)
            if item["path"] != part["path"]:
                raise ValueError("Moved paving sector")
            part.update(item)
            counts["sectors"] += 1
            counts["before"] += before
            counts["after"] += item["triangles"]
        for glb in sorted(out.glob("*.glb")):
            glb.replace(folder / glb.name)
        path.write_bytes(packed(doc))
    data["paving"] = hashlib.sha256(packed(doc)).hexdigest()
    return dict(counts)


def install(district, data, traffic, settings, zones, *, progress=None):
    # New models are exported first, since the survey casts against them.
    with TemporaryDirectory(dir=district.work) as scratch:
        stage = Path(scratch)
        wanted = {q.key for rows in settings.values() for q in rows} - set(data["block_part_ids"])
        records = {r["id"]: r for r in export(stage, sorted(wanted))}
        (stage / "inventory.json").write_text(json.dumps(dict(parts=list(records.values()))))
        folders = (*district.folders, stage)
        kept, visits, report = survey(data, settings, zones, folders, progress=progress)
        poses = [[q.key, q.pose] for bid in sorted(kept) for q in kept[bid]]
        sites = [
            dict(bid=b, roles=dict(Counter(q.role for q in kept[b])), places=len(visits[b]))
            for b in sorted(kept)
        ]

        def ready(folder, keys):
            for key in keys:
                for path in stage.glob(key + "*.glb"):
                    if path.stem in (key, key + "_c"):
                        shutil.copy2(path, folder / path.name)
                yield records[key]

        layer = layers.append(district, data, "boroughs", poses, ready, sites)
    people = commit(data, traffic, visits)
    return kept, dict(
        layer=layer,
        people=people,
        **{k: [[*map(str, a), n] for a, n in v.most_common()] for k, v in report.items()},
    )
