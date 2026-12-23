"""Only bring in earlier city placements whose envelopes touch a measured route."""

from __future__ import annotations

from collections import Counter, defaultdict
import math
import numpy as np
import shapely as s

from ...quarters import survey
from ..plans import PITCH, RUN
from .geometry import Triangles, matrix
from .layout import numbers


def fit_spans(active, changes):
    """Move the surveyed stock in the private replay tape, retaining its row indices."""
    bridges = {"mkvm_open_mezzanine_catwalk_6m", "mkvm_enclosed_glass_skybridge_8m", "mc3_armored_skybridge_16m"}
    if not isinstance(changes,(tuple,list)) or not changes:
        raise ValueError("Empty skybridge changes")
    previous = -1
    for change in changes:
        if not isinstance(change,(tuple,list)) or len(change)!=4:
            raise ValueError("Malformed skybridge change")
        i,key,before,after = change
        if (type(i) is not int or not previous < i < len(active) or not isinstance(key,str) or key not in bridges
                or not numbers(before,4) or len(before)!=4 or not numbers(after,4) or len(after)!=4
                or before[3]!=after[3] or not 0. < math.dist(before,after) <= 14.):
            raise ValueError(f"Invalid skybridge change {change}")
        host, pose = active[i]
        if host!=key or list(pose[2:])!=list(before):
            raise ValueError(f"Stale skybridge at address {i}")
        active[i] = key,[*pose[:2],*after]
        previous = i


def active_city(data, assets=None):
    """Reproduce the highest active Quarters tier without rewriting host IDs."""
    city = assets.city() if assets is not None else survey.load()
    active = list(assets.active()) if assets is not None else survey.instances(city)[0]
    if "renewal" in data:
        from ...quarters import renewal

        plan = renewal.load().read(data["renewal"])
        for i in plan.checked(city, active):
            active[i] = (active[i][0], [])
    if "fixture_refits" in data:
        from ...districts.fixture_refits import corrections
        for i, replacement in corrections(active, data["fixture_refits"]).items():
            active[i] = replacement
    if "span_refits" in data:
        fit_spans(active,data["span_refits"])
    if "concourse_floors" in data:
        changes = data["concourse_floors"]
        if not changes:
            raise ValueError("Empty concourse changes")
        previous = -1
        for change in changes:
            if (
                not numbers(change, 6)
                or len(change) != 6
                or type(change[0]) is not int
                or not previous < change[0] < len(active)
            ):
                raise ValueError(f"Invalid concourse change {change}")
            i = previous = change[0]
            key, pose = active[i]
            if (
                key != "urb_transit_hub_plaza_48m"
                or pose[2:6] != change[1:5]
                or abs(change[5] - pose[4]) > 4.0
            ):
                raise ValueError(f"Stale concourse pose at address {i}")
            active[i] = (key, [*pose[:4], change[5], *pose[5:]])
    # Street edits retain [part ID, palette] for deactivated addresses.
    # Level-three retirements use the empty form instead.
    if any(len(row) not in (0, 2, 6, 9) for _, row in active):
        raise ValueError("Unsupported base placement row")
    count = city.get("counts", {}).get("procedural_ground_chunks", 0)
    return [(key, row) for key, row in active[count:] if len(row) >= 6]


class Neighborhood:
    """One spatial index for the whole run. Ignore only the current project."""

    def __init__(self, assets, instances, owners, data, *, base):
        previous = active_city(data, assets) if base else []
        self.base = len(previous)
        parts = previous + instances.records
        self.notes = []
        extents = {}
        for key in sorted({key for key, _ in parts}):
            bounds = [
                assets.bounds(assets.files[k]) for k in (key, key + "_c") if k in assets.files
            ]
            if not bounds:
                self.notes.append("No bounds for adjacent source " + key)
                continue
            extents[key] = np.r_[np.min(bounds, axis=0)[0], np.max(bounds, axis=0)[1]]
        self.rows = []
        addresses = {}
        for i, (key, row) in enumerate(parts):
            if key in extents:
                addresses[i - self.base] = len(self.rows)
                self.rows.append((key, row))
        self.local = {
            bid: {addresses[i] for i in ids if i in addresses} for bid, ids in owners.items()
        }
        if self.rows:
            shapes, self.bottom, self.top = survey.obbs(self.rows, extents)
            self.tree = s.STRtree(shapes)


def install(scene, neighborhood, checks, walks, cameras, radius, height, envelope):
    """Install touched structures, street dressing and viaduct skins.

    A neighboring solid needs a collision source. A purely optical host
    needs its visual GLB. Unsupported poses make the report incomplete.
    """
    scene.notes.extend(neighborhood.notes)
    rows = neighborhood.rows
    own = neighborhood.local.get(scene.block, set()) if scene.parts else set()
    if len(rows) == len(own):
        return dict(screened=0, candidates={}, failures=[])
    tree = neighborhood.tree
    bottom, top = neighborhood.bottom, neighborhood.top
    selected = set()

    def touch(xyz, width, low, high):
        pts = scene.frame.site(xyz)
        path = s.LineString(pts[:, :2]) if len(pts) > 1 else s.Point(pts[0, :2])
        candidates = tree.query(path, predicate="dwithin", distance=width)
        mask = (bottom[candidates] <= pts[:, 2].max() + high) & (
            top[candidates] >= pts[:, 2].min() + low
        )
        selected.update(map(int, candidates[mask]))

    reach = height + 0.1 + radius * (1.0 / 0.72 - 1.0)
    for t in checks:
        touch(t.array(), radius + 0.01, -0.15, reach)
        if t.service:
            touch([t.service.start, t.service.limit], 0.45, -0.15, reach)
    for stair in getattr(scene.town, "stairs", ()):
        a = stair.axis
        span = [
            (*a.xy(x, 0), level * PITCH)
            for x, level in ((0.0, stair.lower), (RUN, stair.lower + 1))
        ]
        touch(span, stair.width / 2 + 0.01, 0.0, 1.2)
    for w in walks:
        touch(w.points, 0.45, -0.61, 2.1)
    physical = selected.copy()
    for cam in cameras:
        touch(cam.array(), envelope, -envelope, envelope)

    selected.difference_update(own)
    nearby = []
    backdrop = []
    for i in sorted(selected):
        key, row = rows[i]
        try:
            part = scene.frame.placed(key, row, "neighbor")
            if i in physical:
                nearby.append(part)
            else:
                scene.add_background(part)
                backdrop.append(key)
        except ValueError as error:
            scene.notes.append(str(error))
    scene.add_neighbors(nearby)
    views, issues = previous_views(scene, cameras, rows, tree, bottom, top, own)
    return dict(
        screened=len(rows) - len(own),
        candidates=dict(Counter(rows[i][0] for i in sorted(selected))),
        camera_only=backdrop,
        sightlines=views,
        failures=issues,
    )


def sight_rays(frame, lens):
    """Centre and a sparse 16:9 frustum around each nominal still pose."""
    p = lens.array()
    origin = frame.site(p[1] if len(p) == 3 else p[0])
    d = frame.site(lens.target) - origin
    length = np.linalg.norm(d)
    if length < 0.001:
        raise ValueError("Coincident eye and target for " + lens.name)
    aim = d / length
    right = np.cross(aim, [0.0, 0.0, 1.0])
    if np.linalg.norm(right) < 1.0e-7:
        right = np.array([1.0, 0.0, 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, aim)
    half = length * math.tan(math.radians(lens.fov * 0.5))
    yield origin, d
    for u in (-0.68, -0.36, 0.0, 0.36, 0.68):
        for v in (-0.62, 0.0, 0.62):
            if u or v:
                yield origin, d + half * (right * u + up * v * (9.0 / 16.0))


def previous_views(scene, cameras, rows, tree, bottom, top, exclude=frozenset()):
    """Find inherited buildings enclosing an otherwise clear camera.

    A camera deep inside a solid can be metres away from the nearest wall.
    Require the same outside host to close all six principal directions and
    all 15 forward rays before flagging this as a probable enclosure.
    """
    jobs = defaultdict(list)
    views = {}
    for lens in cameras:
        if lens.target is None:
            continue
        rays = list(sight_rays(scene.frame, lens))
        views[lens.name] = dict(rays=len(rays), early_hits=0, first_m=None)
        for j, (eye, vector) in enumerate(rays):
            end = eye + vector
            line = (
                s.LineString((eye[:2], end[:2]))
                if np.linalg.norm(vector[:2]) > 1.0e-8
                else s.Point(eye[:2])
            )
            for i in tree.query(line, predicate="intersects"):
                if i in exclude:
                    continue
                if min(eye[2], end[2]) > top[i] or max(eye[2], end[2]) < bottom[i]:
                    continue
                jobs[i].append((lens.name, j, eye, vector))
    early = set()
    issues = []
    previous = None
    for i in sorted(jobs, key=lambda j: rows[j][0]):
        key, row = rows[i]
        source = scene.sources.files.get(key)
        if not source:
            continue
        if any(row[6:8]):
            for name in {item[0] for item in jobs[i]}:
                views[name].setdefault("unsupported_tilt", []).append(key)
            continue
        if source != previous:
            mesh = Triangles()
            mesh.index_faces(scene.sources.triangles(source))
            previous = source
        turn = matrix(-row[5])
        scale = float(row[8]) if len(row) > 8 else 1.0
        hits = Counter()
        centre = {}
        for name, j, eye, vector in jobs[i]:
            local = (eye - row[2:5]) @ turn / scale
            distance = math.dist(eye, eye + vector) / scale
            hit, face = mesh.ray(local, vector @ turn, distance)
            if face is None:
                continue
            if j == 0:
                centre[name] = (local, hit * scale)
                v = views[name]
                if v["first_m"] is None or hit * scale < v["first_m"]:
                    v.update(first_m=hit * scale, owner=key)
            if hit < 0.8 * distance:
                hits[name] += 1
                early.add((name, j))
        for name, n in hits.items():
            if n != views[name]["rays"]:
                continue
            local, distance = centre[name]
            lo, hi = scene.sources.bounds(source)
            if (local < lo).any() or (local > hi).any():
                continue
            span = np.linalg.norm(hi - lo) + 0.01
            if all(
                mesh.ray(local, axis * sign, span)[1] is not None
                for axis in np.eye(3)
                for sign in (-1, 1)
            ):
                issues.append(
                    dict(
                        kind="camera_enclosed",
                        label=name,
                        owner=key,
                        pose=row[2:6],
                        first_m=distance,
                    )
                )
    for name, _ in early:
        views[name]["early_hits"] += 1
    return views, issues
