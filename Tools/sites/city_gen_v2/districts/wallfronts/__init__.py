"""Shallow, lasting relief on the blank side walls of Port Meridian.

Draw this pass after the street furniture, public lanes and overhead lines.
Nothing here carries a body, a door, a light or any lettering. Each part stays
inside a volume that was cleared against the walks, the doors and every mesh
already standing in the city.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
import shapely as s

from ...quarters import survey
from ...quarters.plan import Axis
from ...quarters.publish import packed
from ...urban_blocks.verify.sources import Sources
from .. import _walk_scene as scene
from ..rainwalk import clearance, sweeps
from ..roadside import fittings
from . import choose, coats, layout, obstacles, stock
from .layout import PROFILES

# Room left around a fixture that is planned but has no mesh on disk yet.
UNKNOWN = 1.1, 4.5
AIR = .04


def _lines(routes):
    """Accept bare point lists or signed walk rows [block, kind, x, y, z, ...]."""
    out = []
    for route in routes:
        a = np.asarray(route, float)
        out.append((a[2:] if a.ndim == 1 else a).reshape(-1, 3))
    return out


def beside(assets, fits, blocked, extra):
    """Keep clear of placements that are decided but not yet in the layout."""
    if not extra:
        return {}
    scales = scene.calibration(assets)
    spans, rows = {}, []
    for key, pose in extra:
        if key not in spans:
            if key in assets.files or key+"_c" in assets.files:
                spans[key] = clearance.envelope(assets, key, scales)
            else:
                r, h = UNKNOWN
                spans[key] = np.array([-r, -r, -.1, r, r, h])
        rows.append((key, [0, 0, *pose]))
    plans, low, high = survey.obbs(rows, spans)
    tree = s.STRtree(plans)
    hit = {}
    for i, q in enumerate(fits):
        if i in blocked:
            continue
        for shape, z0, z1 in q.volumes():
            near = tree.query(shape, predicate="dwithin", distance=AIR)
            near = near[(low[near] < z1) & (high[near] > z0)]
            if len(near):
                hit[i] = "planned "+rows[near.min()][0]
                break
    return hit


def survey_walls(data, folders, *, routes=(), extra=()):
    """All safe frames, with the reason for each one that is not."""
    assets = Sources(folders)
    lines = _lines(routes)
    fits, counts = layout.propose(assets, data, lines)
    return fits, screen(assets, data, fits, lines, extra), counts


def screen(assets, data, fits, lines, extra, known=()):
    """Reasons to leave a frame empty, from cheap to exact."""
    jobs = [dict(walks=[[0, 15, *p.ravel()] for p in lines], activity=data["activity"]["places"])]
    blocked = dict(known)
    blocked.update(sweeps.protect(assets, data, jobs, fits))
    blocked.update(beside(assets, fits, blocked, list(extra)))
    blocked.update(obstacles.contacts(assets, data, fits, blocked))
    blocked.update(crossed(fits, blocked))
    return blocked


def hidden(assets, data, fits):
    """Frames behind something tall that stands before the wall: shops, kitchens, boards."""
    if not fits:
        return set()
    keys, scales = data["block_part_ids"], scene.calibration(assets)
    spans = {k: clearance.envelope(assets, k, scales) for k in {keys[r[0]] for r in data["instances"]}}
    rows = [(keys[r[0]], r) for r in data["instances"] if spans[keys[r[0]]][5]-max(0., spans[keys[r[0]]][2]) > 1.7]
    if not rows:
        return set()
    plans, low, high = survey.obbs(rows, spans)
    strips = [Axis(q.pose[0], q.pose[1], q.pose[3]).box(-.5*PROFILES[q.style].width, -3.4, .5*PROFILES[q.style].width, -.7)
              for q in fits]
    a, b = s.STRtree(plans).query(strips, predicate="intersects")
    near = {}
    for i, j in zip(a, b):
        if low[j] < fits[i].pose[2]+1.4 and high[j] > fits[i].pose[2]+2.:
            near.setdefault(i, []).append(plans[j])
    out = set()
    for i, shapes in near.items():
        # What matters is the share of the wall behind it, not the depth of the shop.
        axis = Axis(fits[i].pose[0], fits[i].pose[1], fits[i].pose[3])
        half, spots = .5*PROFILES[fits[i].style].width, 0
        for x in np.linspace(-.8*half, .8*half, 5):
            line = s.LineString([axis.xy(x, -.7), axis.xy(x, -3.4)])
            spots += any(line.intersects(q) for q in shapes)
        if spots >= 3:
            out.add(i)
    return out


def crossed(fits, blocked):
    """Neighbouring buildings can offer the same narrow gap from both sides."""
    boxes, owner = [], []
    for i, q in enumerate(fits):
        if i not in blocked:
            for box in q.volumes():
                boxes.append(box)
                owner.append(i)
    if not boxes:
        return {}
    shapes, low, high = map(np.asarray, zip(*boxes))
    a, b = s.STRtree(shapes).query(shapes, predicate="intersects")
    meets = (low[a] < high[b]) & (low[b] < high[a])
    out = {}
    for u, v in zip(a[meets], b[meets]):
        i, j = sorted((owner[u], owner[v]))
        if i != j and i not in out:
            out[j] = "opposite relief"
    return out


def survey_coats(data, folders, *, routes=(), extra=()):
    assets = Sources(folders)
    lines = _lines(routes)
    fits = coats.propose(assets, data, lines)
    blocked = coats.shaded(assets, data, fits, scene.calibration(assets))
    return fits, screen(assets, data, fits, lines, extra, blocked)


def compose(fits, blocked, upper, held, behind=()):
    """Settle every wall. Ground parts and upper coats never share a volume."""
    rows = [(fits[i], fits[i].run.angle, key) for i, key in choose.select(fits, blocked, behind)]
    rows.extend((upper[i], upper[i].angle, stock.PREFIX+name) for i, name in coats.select(upper, held))
    poses = [[key, list(q.pose)] for q, _, key in rows]
    report = [dict(bid=q.bid, zone=q.zone, trade=q.trade, host=q.index, mount=q.mount, wall=angle, part=key, first=n)
              for n, (q, angle, key) in enumerate(rows)]
    return poses, report


def decide(data, folders, *, routes=(), extra=()):
    fits, blocked, counts = survey_walls(data, folders, routes=routes, extra=extra)
    upper, held = survey_coats(data, folders, routes=routes, extra=extra)
    behind = hidden(Sources(folders), data, fits)
    poses, report = compose(fits, blocked, upper, held, behind)
    boxes = {r["host"]: r["mount"] for r in report if r["mount"] in coats.BOXES}
    sides = {(r["host"], r["wall"]): r["mount"] for r in report if r["mount"] in coats.BOXES}
    summary = dict(placements=len(poses), hosts=len({r["host"] for r in report}), blocks=len({r["bid"] for r in report}),
                   zones=dict(sorted(Counter(r["zone"] for r in report).items())),
                   parts=dict(sorted(Counter(k for k, _ in poses).items())),
                   boxes=dict(sorted(Counter(boxes.values()).items())), box_walls=dict(sorted(Counter(sides.values()).items())),
                   offered=len(fits)+len(upper), blocked=len(blocked)+len(held), behind=len(behind), unsuitable=dict(counts))
    return poses, report, summary


def plan(data, folders, *, routes=(), extra=()):
    """List of (part key, [x, y, z, yaw]), the same for the same city."""
    poses, _, _ = decide(data, folders, routes=routes, extra=extra)
    return [(key, pose) for key, pose in poses]


def attach(district, data, poses, report):
    """Extend the signed street batch. Only the parts in use are exported."""
    parts = {key: key for key, _ in poses}
    first = fittings.extend(district, data, parts, poses, report, stock.export)
    keys = data["block_part_ids"]
    for n, (key, pose) in enumerate(poses):
        row = data["instances"][first+n]
        if row[1] or keys[row[0]] != key or list(row[2:]) != list(pose):
            raise ValueError(("Changed wall relief", first+n, key))
    return first


def install(district, data, *, routes=(), extra=()):
    poses, report, summary = decide(data, district.folders, routes=routes, extra=extra)
    result = dict(summary=summary, sites=report)
    if poses:
        result["first"] = attach(district, data, poses, report)
    (district.work/"wallfronts.json").write_bytes(packed(result))
    print("Wall reliefs", {k: summary[k] for k in ("placements", "hosts", "blocks", "zones")}, flush=True)
    return result
