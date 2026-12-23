"""Choose terminal fabrications without impairing any retained structure or use."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.quarters.renewal_space import Corridors

from . import bridge_clearance as clearance
from .bridge_bearings import candidates
from .bridge_fabric import fitting, reach, tray, termination
from .bridge_testing import headroom, pairs, reservations
from .bridge_wings import alternatives


@dataclass
class Part:
    end: object
    slot: int
    seat: object
    groups: dict
    tri: np.ndarray
    volume: tuple
    closure: str

    @property
    def address(self):
        return self.end.number, self.slot

    @property
    def key(self):
        return "grating" if self.slot == 2 else self.seat.mode

    @property
    def length(self):
        return self.end.length if self.slot == 2 else reach(self.end, self.seat)


def part(end, slot, seat=None, traces=()):
    closure = termination(reach(end, seat), traces) if slot != 2 else "tray"
    model = fitting(end, seat, closure) if slot != 2 else tray(end)
    if model is None:
        return None
    groups = model.mesh.triangles()
    # Use exactly the exported source groups, including the collision proxy.
    faces = np.concatenate(list(groups.values()))
    tri = end.put(faces)
    return Part(end, slot, seat, groups, tri, clearance.envelope(tri), closure)


def nearby(a, b):
    p, lo, hi = a.volume
    q, bottom, top = b.volume
    return lo <= top and hi >= bottom and p.intersects(q)


def physical(part, corridors):
    hits = sorted(reservations(corridors, part.tri))
    if hits:
        return "sweep " + ",".join(hits)
    e = part.end
    if e.section.family != "service" and headroom(e, (part.tri - e.origin) @ e.turn.T):
        return "original headroom"


def proposal(assets, city, active, bridges, profiles):
    chosen = {}
    issues = {}
    seats = {}
    for sp in bridges:
        for e in sp.ends:
            k = sp.number, e.side
            opts = candidates(e, profiles[k])
            if not opts:
                opts = alternatives(
                    assets, city, active, e, min(35.0, *(float(q.wall.min()) for q in profiles[k]))
                )
            if not opts:
                issues[k] = "no common bearing"
                continue
            seats[k] = opts[0]
            p = part(e, e.side, opts[0], profiles[k])
            if p:
                chosen[k] = p
        if sp.ends[0].section.family == "walk":
            chosen[sp.number, 2] = part(sp.ends[0], 2)
    return chosen, issues, seats


def blocked(assets, layout, active, bridges, proposals):
    """Single scan of every overlapping source for the entire set of alternatives."""
    conflicts = {}
    if not proposals:
        return conflicts
    volumes = {}
    for which, parts in proposals.items():
        if which != parts[0].address:
            raise ValueError("Invalid terminal key")
        if len(parts) == 1:
            volumes[which] = parts[0].volume
        else:
            geometries, lo, hi = zip(*(p.volume for p in parts))
            volumes[which] = s.GeometryCollection(geometries).convex_hull, min(lo), max(hi)
    nearby = clearance.others(assets, layout, active, bridges, volumes)
    for which, key, tag, other in clearance.subset(assets, nearby, volumes):
        for i, p in enumerate(proposals[which]):
            if (which, i) in conflicts:
                continue
            if next(pairs(p.tri, other), None):
                conflicts[which, i] = f"{tag} {key}"
    return conflicts


def peer_collisions(chosen):
    if not chosen:
        return
    areas, lo, hi = map(np.asarray, zip(*(p.volume for p in chosen.values())))
    tree = s.STRtree(areas)
    labels = list(chosen)
    for i, j in zip(*tree.query(areas, predicate="intersects")):
        a, b = labels[i], labels[j]
        if i >= j or a[0] == b[0] or lo[i] > hi[j] or lo[j] > hi[i]:
            continue
        if next(pairs(chosen[a].tri, chosen[b].tri), None):
            yield a, b


def fallback(assets, city, active, end, traces, original):
    # Alternate shoes may fit an oblique corner without occupying a wider bay.
    opts = candidates(end, traces)
    extra = alternatives(assets, city, active, end, original.limit)
    # Try exposed upper tiers last. Keep an open walk full width and back
    # its end guard off the projecting skin so the ties can climb over it.
    high = candidates(end, traces, high_ties=True) if end.section.family == "walk" else []
    all_seats = opts + extra
    for ratio, span, pool in (
        (0.77, None, all_seats),
        (1.0, None, opts[1:] + extra),
        (0.70, 0.55, all_seats),
        (0.68, 0.0, all_seats),
        (1.0, None, high),
        (1.0, 0.77, high),
        (1.0, 0.55, high),
        (1.0, 0.30, high),
    ):
        h = max(0.92, end.section.half * ratio)
        e = replace(end, section=replace(end.section, half=h))
        for q in pool:
            if q.mode == "nested":
                continue
            if span is not None:
                q = replace(q, limit=min(q.limit, span * reach(end, q) + 0.12))
            if float(q.points[:, 0].max()) > max(11.0, float(original.points[:, 0].max()) + 2.6):
                continue
            # Do not trim a full-width housing down to implausibly long bare arms.
            if max(q.points[:, 0]) - reach(e, q) > 8.0:
                continue
            yield part(e, end.side, q, traces)


def solve(assets, layout, active, bridges, profiles, *, verify_stock=False):
    city = assets.city()
    chosen, issues, seats = proposal(assets, city, active, bridges, profiles)
    corridors = Corridors(clearance.protected(city, active, layout))
    if verify_stock:
        from .bridge_stock import check

        check(assets, layout, active, bridges, corridors)
    blocked_by = blocked(assets, layout, active, bridges, {k: [p] for k, p in chosen.items()})
    retry = {}
    for k, p in chosen.items():
        why = blocked_by.get((k, 0)) or physical(p, corridors)
        if why:
            retry[k] = why
    for a, b in peer_collisions(chosen):
        if a not in retry and b not in retry:
            retry[b] = "peer " + str(a)
    hold = {}
    replacements = {}
    for which, why in sorted(retry.items()):
        p = chosen.pop(which)
        if p.slot == 2:
            hold[which] = why
        else:
            choices = list(fallback(assets, city, active, p.end, profiles[which], p.seat))
            if choices:
                replacements[which] = choices
            else:
                issues[which] = why
    blocked_by = blocked(assets, layout, active, bridges, replacements)
    for which, opts in sorted(replacements.items()):
        for i, p in enumerate(opts):
            if (which, i) in blocked_by or physical(p, corridors):
                continue
            if any(
                which[0] != k[0] and nearby(p, q) and next(pairs(p.tri, q.tri), None)
                for k, q in chosen.items()
            ):
                continue
            chosen[which] = p
            seats[which] = p.seat
            break
        else:
            issues[which] = retry[which]
    if list(peer_collisions(chosen)):
        raise ValueError("Terminal fittings intersect")
    return chosen, seats, issues, hold, retry, len(corridors.data)
