"""Compile an open ground-floor walking network from the signed district survey.

All references are zero-based indices in the final layout's walks array.
Use complete XYZ knots in site metres as node keys, joining only consecutive
points of each listed walk, in both directions. For each [walk, segment, spur]
in splits, insert the spur's final knot between points segment and segment+1,
in the supplied order. Do not join nearby nodes or add a closing edge.

Gates start at the pavement and end on the internal street. Doors end on the
public side of a ground-floor booth. Retained routes start inside the original
lobby. None of these indices denotes an employee, a service or a spawn.
"""

from __future__ import annotations

from collections import defaultdict
import math

import numpy as np
import shapely as s

from ..quarters import survey
from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import measure
from ._walk_scene import District
from .crossings_grade import fitted, floor_gaps, smooth_grade, seat
from .formation import LIFT
from .resident_grade import around_wall, refit


def _points(row):
    if len(row) < 8 or (len(row) - 2) % 3:
        raise ValueError("Malformed pedestrian route")
    points = list(zip(row[2::3], row[3::3], row[4::3], strict=True))
    if not all(math.isfinite(v) for p in points for v in p):
        raise ValueError("Non-finite pedestrian position")
    if any(math.dist(p, q) < .001 for p, q in zip(points, points[1:])):
        raise ValueError("Zero length pedestrian step")
    return points


def _flood(paths, start):
    links = defaultdict(set)
    for points in paths.values():
        for a, b in zip(points, points[1:]):
            links[a].add(b)
            links[b].add(a)
    seen, pending = set(), {start}
    while pending:
        node = pending.pop()
        seen.add(node)
        pending.update(links[node] - seen)
    return seen


def _junctions(paths, branches, start, attachments=()):
    """A sill may terminate *between* two knots of a through street.

    Match only its actual contact on a connected segment in the same block.
    Five-decimal XY export and a millimetre of ramp registration are allowed.
    An overpass, perpendicular near miss or wall across an alley is not a join.
    """
    streets = [(i, j, p, q) for i in sorted(branches)
               for j, (p, q) in enumerate(zip(paths[i], paths[i][1:]))]
    splits = []
    if streets:
        a = np.asarray([p for _, _, p, _ in streets])
        d = np.asarray([q for _, _, _, q in streets]) - a
        n = np.maximum(1.e-16, np.sum(d[:, :2]**2, axis=1))
        terminals = {}
        for source in sorted(branches):
            terminals.setdefault(paths[source][-1], source)
        for foot, source in terminals.items():
            t = np.sum((foot - a)[:, :2] * d[:, :2], axis=1) / n
            error = a + t[:, None] * d - foot
            candidates = np.flatnonzero((t > 0.) & (t < 1.) &
                (np.linalg.norm(error[:, :2], axis=1) < .00002) & (abs(error[:, 2]) <= .001))
            for k in candidates:
                target, j, p, q = streets[k]
                if target != source and min(math.dist(foot, p), math.dist(foot, q)) >= .001:
                    splits.append(((target, j, t[k]), [target, j, source]))

    # Ground shop and stair approaches can cross real bench promenades.
    # Admit only the selected, remeasured branch end, never every near miss.
    if attachments:
        from .verge.seat_links import joins
        splits.extend(joins(paths, branches, attachments))

    # Validate the exact topology that the consumer constructs, including
    # branches to retained lobbies and every turn on a gate approach.
    grown = {i: points.copy() for i, points in paths.items()}
    ordered = [row for _, row in sorted(splits)]
    for target, j, source in reversed(ordered):
        grown[target].insert(j+1, paths[source][-1])
    reached = _flood(grown, start)
    missing = [i for i, pts in paths.items() if pts[0] not in reached]
    if missing:
        raise ValueError(f"Unconnected pedestrian routes {missing[:4]}")
    return ordered


def _checked(data, jobs, plans, report):
    """The verifier uses local indices. The publisher appends whole jobs in order."""
    if not report.get('ok') or not report.get('base') or report.get('failed_doors') or report.get('unreachable'):
        raise ValueError("Require a passing whole-city collision survey before publishing walkways")
    checks = {b['bid']: b for b in report['blocks']}
    offset = len(data['walks']) - sum(len(j['walks']) for j in jobs)
    if offset < 0 or len(jobs) != len(checks):
        raise ValueError("Missing surveyed blocks")
    for job, plan in zip(jobs, plans, strict=True):
        bid = job['bid']
        check = checks.pop(bid, None)
        count = len(job['walks'])
        if (bid != plan['bid'] or check is None or not check['ok'] or
                job['walks'] != data['walks'][offset:offset+count] or
                check['labels'] != job['labels'] or check['usable_walks'] != list(range(count))):
            raise ValueError(f"Geometry or survey changed for {bid}")
        yield job, plan, check, offset
        offset += count


def build(data, jobs, plans, result, *, folders=()):
    """Call from District.integrate after verify_walks.verify has accepted the batch."""
    paths, gates, doors, retained, crossings = {}, {}, [], [], set()
    market, galleries, upper, stops = [], [], [], []
    splits = []
    for job, plan, check, offset in _checked(data, jobs, plans, result):
        bid, z = job['bid'], plan['z']
        local, streets, entries = {}, set(), {}
        for i, (row, label) in enumerate(zip(job['walks'], job['labels'], strict=True), offset):
            if row[0] != bid:
                raise ValueError(f"Wrong block for walk {i}")
            group = row[1]
            if group == 18:
                paths[i] = _points(row)
                if label.startswith('berth '):
                    local[i] = paths[i]
                else:
                    crossings.add(i)
                continue
            # The hand-reach probe (4) ends against the worktop. Its separate
            # street-to-booth path (14) has a checked public stopping point.
            if group != 15 and not (group == 14 and all(abs(h-z) < .5 for h in row[4::3])):
                continue
            local[i] = paths[i] = _points(row)
            if group == 14 and label.startswith(('square ', 'refill ', 'sampler ')):
                market.append(i)
            if group == 15:
                if label.startswith('entrance '):
                    gate = int(label.split()[1])
                    if gate in entries:
                        raise ValueError(f"Duplicate entrance on {bid}")
                    entries[gate] = gates[bid, gate] = i
                elif label.startswith('existing '):
                    retained.append(i)
                else:
                    streets.add(i)
                    if label.startswith('visit '):
                        stops.append(i)
        if not entries or len(entries) != len(plan['gates']):
            raise ValueError(f"Missing entrance on {bid}")
        start = local[min(entries.values())][0]
        # Prove the ground floor on its own first. A disconnected pavement
        # cannot be excused by a detour through someone's upstairs shop.
        attached = [(offset+a, j, offset+b) for a, j, b in job.get("seat_links", ())]
        if any(t not in local or p not in local or data["walks"][t][1] != 14 or p not in stops
               for t, _, p in attached):
            raise ValueError("Invalid promenade contact")
        from .passages import contacts
        attached.extend((offset+a, j, offset+b) for a, j, b in contacts(job))
        splits.extend(_junctions(local, streets, start, attached))
        gallery = {i for i,row in enumerate(job['walks']) if row[1]==14 and offset+i not in local}
        for door in check['doors']:
            if not door['address'].startswith(f'block[{bid}].'):
                continue
            if abs(door['point'][2]-z) >= .5:
                route,knot = upstairs(door,job,gallery)
                gallery.add(route)
                upper.append([offset+route,knot])
                continue
            access = [offset+i for i in door['clear_walks']
                      if offset+i in local and job['walks'][i][1] == 14 and job['labels'][i].endswith(' booth')]
            if door['status'] != 'usable' or not access:
                raise ValueError(f"Unconnected ground door {door['address']}")
            doors.append(min(access))
        galleries.extend(offset+i for i in sorted(gallery))

    for a, first, b, last, walk in data['street_links']:
        if walk not in crossings or a == b or data['walks'][walk][0] != a:
            raise ValueError(f"Incorrect street link {walk}")
        crossings.remove(walk)
        if (a, first) not in gates or (b, last) not in gates:
            raise ValueError(f"Missing gate for street link {walk}")
        left = paths[gates[a, first]]
        right = paths[gates[b, last]]
        if paths[walk][:len(left)] != left[::-1] or paths[walk][-len(right):] != right:
            raise ValueError(f"Street link {walk} misses its registered entrances")
    if crossings:
        raise ValueError(f"Unsigned street links {sorted(crossings)}")
    return dict(version=1, paths=sorted(paths), gates=sorted(gates.values()), doors=sorted(set(doors)),
                galleries=galleries, upper=upper,
                retained=sorted(retained), splits=splits, market=market, stops=stops)


def upstairs(door, job, gallery):
    """Find a tested stopping point inside a specific upper doorway.

    A through shop has two sills on the same walk. Use the interior knot
    nearest that particular sill, never a destination outside the far door.
    """
    walks,labels = job['walks'],job['labels']
    candidates = []
    for i in door['clear_walks']:
        row = walks[i]
        if not ((row[1] == 14 and i in gallery) or row[1] == 16):
            continue
        points = _points(row)
        corner = labels[i].endswith(' corner')
        if corner and len(points)<3:
            continue
        knot = (min(range(1,len(points)-1), key=lambda j: math.dist(points[j],door['point']))
                if corner else len(points)-1)
        if abs(points[knot][2]-door['point'][2]) <= .5:
            candidates.append((row[1],corner,i,knot))
    if not candidates or door['status']!='usable':
        raise ValueError(f"Unconnected upper door {door['address']}")
    return min(candidates)[-2:]


def _drape(scene, points, closed):
    """Resample grade only. Preserve every old XY corner in its original order."""
    pieces = []
    for a, b in zip(points, points[1:]):
        # Start the support search on the new terrace where a lower original
        # slab can still be found directly beneath it.
        lift = np.array([0., 0., LIFT])
        segment = fitted(scene, a+lift, b+lift)
        if segment is None:
            return None
        if pieces:
            segment[0, 2] = pieces[-1][-1, 2] = max(segment[0, 2], pieces[-1][-1, 2])
        pieces.append(segment)
    if closed:
        pieces[0][0, 2] = pieces[-1][-1, 2] = max(pieces[0][0, 2], pieces[-1][-1, 2])
    path = np.vstack([*(p[:-1] for p in pieces), pieces[-1][-1]])
    smooth_grade(path)
    if closed:
        path[0, 2] = path[-1, 2] = max(path[0, 2], path[-1, 2])
        smooth_grade(path)
    old = points[:, 2]
    shift = path[np.cumsum([0, *(len(p)-1 for p in pieces)]), 2] - old
    if shift.min() < -.04 or shift.max() > .34:
        return None
    path = path.round(5)
    step = np.diff(path, axis=0)
    if (abs(step[:, 2]) > .74*np.linalg.norm(step[:, :2], axis=1)+.001).any():
        return None
    failures = measure(scene, [Walk(0, 15, path, None)])['failures']
    if failures:
        # At a low lip the fitted foot can hover a few millimetres too high.
        # Recover only measured excess within the shoe allowance. Keep every
        # grade unchanged and repeat the complete sweep and support checks.
        if any(f['kind'] != 'unsupported' or f['gap_m'] is None for f in failures):
            return None
        excess = max(-f['gap_m'] for f in failures) - .14
        if not 0. < excess < .024:
            return None
        path[:, 2] = (path[:, 2] - excess - .001).round(5)
        if measure(scene, [Walk(0, 15, path, None)])['failures']:
            return None
    return path


def landing_grade(scene, points, closed):
    """Replay a flight against the actual surface including its two returns.

    Smoothing the stride can bridge a narrow strip on the low side of a lip.
    Keep the address and both route ends fixed. Limit correction to measured
    treads, then check every interval and repeat the full body sweep.
    """
    path = _drape(scene, points, closed)
    if path is None or next(floor_gaps(scene, path), None) is None:
        return path
    try:
        corrected = seat(scene, path, path[:1], path[-1:])
    except ValueError:
        return None
    if measure(scene, [Walk(0, 15, corrected, None)])["failures"]:
        return None
    return corrected


def _corridor(district, points):
    """Include all overhead collision in the permitted fit envelope."""
    walk = Walk(0, 15, points, None)
    return walk, district.scene([walk, Walk(1, 15, points+[0., 0., .4], None)])


def _stair_points(points, approaches):
    """Keep both original ends, including the closing leg on a return trip."""
    result, used = [points[0]], set()
    for a, b in zip(points, points[1:]):
        pair = tuple(a), tuple(b)
        if pair in approaches:
            result.extend(approaches[pair])
            used.add(pair)
        elif pair[::-1] in approaches:
            result.extend(approaches[pair[::-1]][::-1])
            used.add(pair[::-1])
        result.append(b)
    return np.asarray(result), used


def legacy_grades(data, plans, *, folders=(), approaches=None):
    """Refit existing walks without editing the original resident path tape.

    Replacements match by source, name, closed flag AND original coordinates.
    A failed fit is reported by name only. It must never be used to remove
    an old route, stitch endpoints directly, or move a resident's address.
    """
    keys = data['block_part_ids']
    fixtures = [(keys[r[0]], r, f'quarter[{i}]') for i, r in enumerate(data['instances'])]
    retired = {r[0] for r in data['renewal']['rows']}
    district = District(folders, fixtures, retired, data['concourse_floors'], True,
                        fixtures=data.get('fixture_refits', ()))
    plots = s.STRtree([s.geometry.shape(p['layers']['plot']) for p in plans])
    decks = {f"/ub49_lot{p['bid']}_base " for p in plans}
    repairs, unresolved = [], []
    required = set(approaches or ())
    for layer in (None, *survey.LAYERS):
        for route in survey.load(layer).get('walk_paths', []):
            raw = route['points']
            if not len(plots.query(s.LineString(raw), predicate='dwithin', distance=1.)):
                continue
            closed = route.get('closed', True)
            points = np.array(raw + (raw[:1] if closed else []), dtype=float)
            walk, scene = _corridor(district, points)
            issues = measure(scene, [walk])['failures']
            if not any(deck in f.get('owner', '') for f in issues for deck in decks):
                continue
            name = route['name']
            source = survey.source(layer).stem
            used = set()
            if approaches:
                points, used = _stair_points(points, approaches)
                if used:
                    # A lateral shift can bring a new wall into capsule range.
                    _, scene = _corridor(district, points)
                    required.difference_update(used)
            replacement = (landing_grade if used else _drape)(scene, points, closed)
            # A smoothed step can clear the capsule and still lift a foot
            # beyond probe range between two stations. Request the finer
            # grade fit before publishing a resident walk over that gap.
            if not used and replacement is not None and next(floor_gaps(scene, replacement), None) is not None:
                replacement = None
            if replacement is None and not used:
                replacement = refit(scene, points, closed)
            if replacement is None and not used:
                replacement = around_wall(district, scene, points)
            if replacement is None:
                if used:
                    raise ValueError(("Staged landing fails resident replay", source, name))
                unresolved.append([source, name])
            else:
                repairs.append(dict(source=source, name=name, closed=closed, original=raw,
                                    points=(replacement[:-1] if closed else replacement).tolist()))
    if required:
        raise ValueError(("Missing original walk for a staged landing", sorted(required)))
    if list(district.assets.changed()):
        raise ValueError("Collision sources changed while checking resident paths")
    return dict(repairs=repairs, unresolved=unresolved)
