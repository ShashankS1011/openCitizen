"""Hang washing, rain sails, lanterns, tubes and shade fins over the alleys.

plan() finds pairs of real walls across a public lane, proves each span
against the installed meshes and all walks, and keeps one to three per alley.
install() adds the shared bodies and their poses to the signed street batch.
Nothing here changes a door, a walk, a light or a collision surface on foot.
"""

from __future__ import annotations

from collections import Counter

from ...urban_blocks.verify.sources import Sources
from ..roadside import fittings
from . import bodies, proposals, veto, walls
from .spacing import choose
from .frame import PREFIX, Span, ceiling

__all__ = ["PREFIX", "Span", "ceiling", "install", "plan"]


def offers(assets, data, routes, editions, sections=None, limit=26):
    homes = walls.retained(assets, data, set(routes))
    sections = sections or walls.Sections(assets)
    rows = []
    for bid in sorted(routes):
        if bid in editions and bid in homes:
            rows.extend(proposals.candidates(editions[bid], routes[bid], homes[bid], sections, limit=limit))
    return rows


def survey(assets, data, routes, rows, poses=(), log=None):
    """The prepared scene and {offer number: reason} for all that cannot fit."""
    spans = [q for _, q in rows]
    blocked = veto.headroom(spans, veto.paths(data, routes))
    stage = veto.Stage(assets, data, poses, spans)
    for test in (stage.seated, stage.collisions):
        blocked.update(test([i for i in range(len(spans)) if i not in blocked]))
        if log:
            log(test.__name__, len(blocked))
    return stage, blocked


def select(stage, rows, blocked, editions, log=None):
    """Choose, look from the street, and choose again where nobody would see it.

    A line of sight costs more than a collision test, so only spans that would
    really be hung are looked at. Every round removes at least one offer.
    """
    number = {id(q): i for i, (_, q) in enumerate(rows)}
    seen = set()
    while True:
        spans = choose([row for i, row in enumerate(rows) if i not in blocked], editions)
        fresh = [number[id(q)] for q in spans if number[id(q)] not in seen]
        if not fresh:
            return spans
        hidden = stage.hidden(fresh)
        seen.update(fresh)
        blocked.update(hidden)
        if log:
            log("sight", len(spans), "new", len(fresh), "hidden", len(hidden))


def plan(data, folders, routes, editions, *, poses=(), report=None):
    """Deterministic list of accepted spans, ordered by block and height."""
    assets = Sources(folders)
    rows = offers(assets, data, routes, editions)
    if not rows:
        return []
    stage, blocked = survey(assets, data, routes, rows, poses)
    spans = select(stage, rows, blocked, editions)
    if changed := list(assets.changed()):
        raise ValueError(("City changed while hanging the lines", changed[:3]))
    if report is not None:
        report.update(offers=len(rows), refused=dict(Counter(map(str, blocked.values())).most_common(24)),
                      spans=len(spans), styles=dict(Counter(q.style for q in spans)))
    return spans


def compose(spans):
    """Meshes in use, poses for the signed batch and one report row per span."""
    parts, poses, report = {}, [], []
    for q in spans:
        report.append(dict(bid=q.block, role="overhead", finish=q.style, first=len(poses), length=q.length,
                           height=round(q.z - q.walk[2], 3), hosts=[q.a.address, q.b.address]))
        for key, pose in q.poses():
            parts[key] = q.style
            poses.append([key, pose])
    return parts, poses, report


def install(district, data, spans):
    """Append the spans to the signed street batch before the bridge bearings."""
    if not spans:
        return dict(spans=0)
    parts, poses, report = compose(spans)
    first = fittings.extend(district, data, parts, poses, report, bodies.export)
    keys = data["block_part_ids"]
    for n, (key, pose) in enumerate(poses):
        row = data["instances"][first + n]
        if row[1] or keys[row[0]] != key or row[2:] != pose:
            raise ValueError(("Changed overhead line", first + n, key))
    summary = dict(spans=len(spans), blocks=len({q.block for q in spans}), meshes=len(parts),
                   placements=len(poses), first=first, styles=dict(Counter(q.style for q in spans)))
    print("Overhead lines", summary, flush=True)
    return summary
