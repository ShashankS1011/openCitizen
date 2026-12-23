"""Connect activity approaches to their own signed venue routes before replay.

Walks remain in job-local order until District.integrate assigns offsets.
A branch ends on an explicit knot of that venue's public route. The cushion,
staff position and hand contact stay off the walking graph.
"""

from __future__ import annotations

from collections import Counter
from itertools import chain

import numpy as np

from ..urban_blocks.verify.layout import Walk
from . import aisle_clearance as ac, walkways
from ._walk_scene import District


def _side(front, delta):
    n = np.array([front[1], -front[0], 0.0])
    return n if n @ delta > 0 else -n


def _lane(slot, points):
    a = np.array(slot["approach"])
    return np.array([a, *points])


def _sweep(slot, lane):
    # The seated body test stops in front of the cushion. In all standing
    # roles also test the complete approach-to-working-position movement.
    if slot["use"] == "seat" or np.array_equal(slot["point"], lane[0]):
        return lane
    return np.vstack((slot["point"], lane))


def _tips(p, r, refs):
    """Retain a public tip's XY. Re-grade only its unshared end."""
    u = p["slots"][0]
    m = np.array(u["approach"])
    if (
        u["use"] not in ("customer", "stand")
        or not np.array_equal(m[:2], r[0, :2])
        or abs(m[2] - r[0, 2]) > 0.04
        or refs[tuple(r[0])] != 1
    ):
        return
    i = 1
    while abs(m[2] - r[i, 2]) > 0.74 * np.linalg.norm(m[:2] - r[i, :2]) + 0.001:
        if i + 1 == len(r) or refs[tuple(r[i])] != 1:
            return
        i += 1
    tip = r[: i + 1].copy()
    tip[:-1, 2] = m[2]
    # Where someone is already in line, bend to the opposite side of the
    # queue, respecting the width and furnishings of this particular room.
    q = next((s for s in p["slots"] if s["use"] == "queue"), None)
    if q is None:
        yield i, tip
        return
    f = np.array(u["facing"])
    n = _side(f, q["point"] - m)
    if p["kind"] == "counter":
        yield i, tip
        while (m - r[i]) @ f < 1.52 and i + 1 < len(r) and refs[tuple(r[i])] == 1:
            i += 1
        for x in (0.41, 0.37):
            bend = np.round([m - 0.59 * f - x * n, m - 1.13 * f - x * n], 5)
            yield i, _lane(u, [*bend, r[i]])
    else:
        # Some stalls have a short last corner inside the waiting position.
        # Start the two lanes further back on the same incoming leg.
        close = any(np.linalg.norm(r[i, :2] - np.asarray(v["point"])[:2]) < 2 * ac.RADIUS for v in (u, q))
        if i + 1 < len(r):
            # A perpendicular arrival can cross the waiting area on its way
            # to a perfectly clear corner, before the final straight step.
            v = r[i+1,:2] - r[i,:2]
            t = np.asarray(q["point"])[:2] - r[i,:2]
            foot = v * np.clip((t @ v) / max(1e-12, v @ v), 0., 1.)
            close |= np.linalg.norm(t - foot) < 2 * ac.RADIUS
        if not close:
            yield i, tip
        anchor = None
        if close and i + 1 < len(r) and refs[tuple(r[i])] == 1:
            step = r[i + 1] - r[i]
            run = np.linalg.norm(step[:2])
            if run > 1.55:
                anchor = np.round(r[i] + 1.5 * step / run, 5)
                for y in (1.09, 1.43):
                    bend = np.round(m - y * f, 5)
                    yield i + 1, _lane(u, [bend, anchor, r[i + 1]])
                    if (anchor - m) @ n > 1.0:
                        yield i + 1, _lane(u, [bend, np.round(bend + 0.96 * n, 5), anchor, r[i + 1]])
                for y in (1.09, 1.43):
                    yield i + 1, _lane(u, [np.round(m-y*f,5), r[i + 1]])
        if close:
            yield i, tip
        for y in (1.09, 1.43):
            bend = np.round(m - y * f, 5)
            yield i, _lane(u, [bend, r[i]])
            if (r[i] - m) @ n > 1.5:
                yield i, _lane(u, [bend, np.round(bend + 1.62 * n, 5), r[i]])

        if anchor is not None:
            # The same leg can end on a graded kerb, metres outside the stall.
            # Splice the approach on that leg while it is still on the deck.
            # The unaltered remainder keeps its original end and receives the
            # normal street capsule and tread checks in verify_walks.
            for y in (1.09, 1.43):
                bend = np.round(m - y * f, 5)
                if (anchor - m) @ n > 1.0:
                    yield i, _lane(u, [bend, np.round(bend + .96*n, 5), anchor])
                yield i, _lane(u, [bend, anchor])


def _branches(p, slot, tip):
    """The seat has a common landing. Divide arriving queues before service."""
    use = slot["use"]
    if use == "seat":
        yield _lane(slot, [tip[0]])
    elif use == "queue":
        for anchor in sorted(tip[1:], key=lambda a: np.linalg.norm(a - slot["approach"])):
            yield _lane(slot, [anchor])
    elif use == "staff":
        f = -np.array(slot["facing"])
        end = np.array(slot["point"])
        n = _side(f, slot["approach"] - end)
        m = np.array(p["slots"][0]["approach"])
        # Enter the well around the inner end of the bar. Neither a crossing
        # through the worktop nor a connection through waiting customers.
        for x in (1.54, 1.65):
            bend = np.round([end + x * n, m + x * n - 1.65 * f, m + 0.8 * n - 1.65 * f], 5)
            yield _lane(slot, [*bend, tip[-1]])


def _candidates(p, r, refs):
    tips = list(_tips(p, r, refs))
    result = {}
    for i, slot in enumerate(p["slots"]):
        if i == 0 and slot["use"] in ("customer", "stand"):
            result[i] = tips
            continue
        result[i] = [
            (k, path)
            for k, (_, tip) in enumerate([*tips, (0, r[:2])])
            for path in _branches(p, slot, tip)
        ]
    return result, len(tips)


def _choose(scene, fixtures, occupants, p, i, choices):
    slot = p["slots"][i]
    reasons = set()
    for k, (cut, path) in choices:
        reason = ac.assess(scene, fixtures, occupants, (p["id"], i), _sweep(slot, path))
        if not reason:
            return k, cut, path, []
        reasons.add(reason)
    return None, None, None, sorted(reasons) or ["no unshared landing"]


def _block(district, fixtures, occupants, job, refs, report):
    work, queries = [], []
    for p in job.get("activity", ()):
        row = job["walks"][p["walk"]]
        r = np.array(walkways._points(row))
        if row[1] == 14:
            r = r[::-1]
        elif row[1] != 15:
            raise ValueError(f"Invalid meeting route {p['id']}")
        if all(refs[tuple(u["approach"])] for u in p["slots"]):
            continue
        options, initial = _candidates(p, r, refs)
        work.append((p, row, r, options, initial))
        for i, choices in options.items():
            slot = p["slots"][i]
            if refs[tuple(slot["approach"])]:
                continue
            queries.extend(Walk(0, 15, _sweep(slot, path), None) for _, path in choices)
    scene = district.scene(queries) if queries else None
    for p, row, r, options, tip_index in work:
        for i, slot in enumerate(p["slots"]):
            if refs[tuple(slot["approach"])]:
                continue
            replace = i == 0 and slot["use"] in ("stand", "customer")
            if replace:
                choices = enumerate(options[0])
            else:
                choices = ((k, opt) for k, opt in enumerate(options[i]) if opt[0] == tip_index)
            k, cut, path, reasons = _choose(scene, fixtures, occupants, p, i, choices)
            if reasons:
                report["withheld"].append([p["id"], i, slot["use"], reasons])
                continue
            if replace:
                tip_index = k
                changed = np.vstack((path, r[cut + 1 :]))
                if row[1] == 14:
                    changed = changed[::-1]
                job["walks"][p["walk"]] = row[:2] + changed.ravel().tolist()
                report["aligned"] += 1
                report["bends"] += int(
                    len(path) != 1 + cut or not np.array_equal(path[:, :2], r[: cut + 1, :2])
                )
            else:
                job["walks"].append([job["bid"], 15, *path.ravel().tolist()])
                job["labels"].append(f"aisle {p['id']} {i}")
                report["branches"] += 1


def connect(data, jobs, *, folders=()):
    """Plan before job offsets/normal triangle verification and graph assembly."""
    report = dict(aligned=0, bends=0, branches=0, withheld=[])
    if not any(j.get("activity") for j in jobs):
        return report
    refs = Counter(
        point
        for row in chain(data["walks"], *(j["walks"] for j in jobs))
        if row[1] in (14, 15, 16, 18)
        for point in walkways._points(row)
    )
    keys = data["block_part_ids"]
    actors = [(keys[r[0]], r, f"quarter[{i}]") for i, r in enumerate(data["instances"])]
    retired = {r[0] for r in data["renewal"]["rows"]}
    district = District(
        folders,
        actors,
        retired,
        data["concourse_floors"],
        True,
        fixtures=data.get("fixture_refits", ()),
        refits=data.get("span_refits", ()),
    )
    fixtures = ac.Furnishings(district, jobs)
    occupants = ac.Occupants(jobs)
    for job in jobs:
        _block(district, fixtures, occupants, job, refs, report)
    if list(district.assets.changed()):
        raise ValueError("Activity approach meshes changed during routing")
    return report


def audit(data, report):
    """Use exact node keys just like FSpaceQuarterActivity.Read."""
    nodes = {
        tuple(data["walks"][i][2 + 3 * j : 5 + 3 * j])
        for i, *ks in data["walkways"]["points"]
        for j in ks
    }
    missed = {(name, i) for name, i, *_ in report["withheld"]}
    counts = Counter()
    for p in data["activity"]["places"]:
        row = data["walks"][p["walk"]]
        if tuple(row[-3:] if row[1] == 14 else row[2:5]) not in nodes:
            raise ValueError(f"Lost public meeting for {p['id']}")
        for i, slot in enumerate(p["slots"]):
            connected = tuple(slot["approach"]) in nodes
            if connected == ((p["id"], i) in missed):
                raise ValueError(f"Unsigned activity approach {p['id']} slot {i}")
            if connected:
                counts[slot["use"]] += 1
    return dict(report, indexed=dict(counts))
