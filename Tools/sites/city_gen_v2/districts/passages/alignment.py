"""Attach surveyed covered streets without moving a single existing waypoint.

Each half starts at the shared centre of the passage. Its terminal is
either an existing knot or a certified projection onto an existing ground
segment. The normal split rules handle street contacts. A separate explicit
witness is necessary where a public walk through a tenant arcade is touched.
"""
from __future__ import annotations

from math import dist

from ...urban_blocks.plans import Axis
from ..formation import LIFT
from .shell import KNEE
from .stations import BEARINGS

LABELS = ("through passage A", "through passage B")


def _contact(job, xy, z, begin):
    best = None
    # Ignore later additions. A new terrace approach sharing the same
    # terminal cannot change which original public lane was measured.
    for i in range(begin):
        walk, label = job["walks"][i], job["labels"][i]
        group = walk[1]
        if group not in (14, 15) or label in LABELS or label.startswith(("entrance ", "existing ")):
            continue
        if group == 14 and any(abs(h - (z - LIFT)) >= .5 for h in walk[4::3]):
            continue
        points = list(zip(walk[2::3], walk[3::3], walk[4::3], strict=True))
        for j, (a, b) in enumerate(zip(points, points[1:])):
            dx, dy = b[0] - a[0], b[1] - a[1]
            size = dx * dx + dy * dy
            if size < 1.e-8:
                continue
            t = min(1., max(0., ((xy[0] - a[0]) * dx + (xy[1] - a[1]) * dy) / size))
            point = tuple(round(u + t * (v - u), 5) for u, v in zip(a, b))
            if dist(point[:2], xy) > .000017 or abs(point[2] - z) > .12:
                continue
            split = min(dist(point, a), dist(point, b)) >= .001
            if not split and point not in (a, b):
                continue
            row = (split, group == 14, i, j, point)
            best = row if best is None else min(best, row)
    if best is None:
        raise ValueError(f"Missing public contact on {job['bid']} at {xy}")
    split, public, i, j, point = best
    return point, (i, j) if split and public else None


def _branches(job, begin):
    bid = job["bid"]
    z, = [pose[2] for key, pose in job["placements"] if key == f"ub49_lot{bid}_body"]
    records = BEARINGS[bid]
    axes = [Axis(*r[:3]) for r in records]
    first, last = (axis.xy(0., KNEE) for axis in axes)
    centre = tuple((x + y) / 2. for x, y in zip(first, last))
    for axis, row in zip(axes, records):
        point, split = _contact(job, row[3:], z, begin)
        turns = [centre, axis.xy(0., KNEE), axis.xy(0., .32)]
        # The walk comes straight through each throat before turning onto
        # the street. Almost collinear contacts need no artificial dogleg.
        c, s = axis.rotation
        along = c * (point[0] - axis.x) + s * (point[1] - axis.y)
        if abs(along) > .42:
            turns.append(axis.xy(0., -1.61))
        xyz = [(*a, z) for a in turns] + [point]
        yield [bid, 15, *(round(value, 5) for p in xyz for value in p)], split


def _rows(job, begin):
    walks, links = [], []
    for line, link in _branches(job, begin):
        if link is not None:
            links.append([*link, begin + len(walks)])
        walks.append(line)
    return walks, links


def contacts(job):
    """Validate the signed segment references whenever the graph is rebuilt."""
    slots = [i for i, label in enumerate(job["labels"]) if label in LABELS]
    if not slots and "passage_links" not in job:
        return ()
    if len(slots) != 2 or slots[1] != slots[0] + 1 or job["bid"] not in BEARINGS:
        raise ValueError("Missing a half of the through passage")
    first, last = slots
    walks, links = _rows(job, first)
    if (tuple(job["labels"][first:last + 1]) != LABELS or job.get("passage_links") != links or
            job["walks"][first:last + 1] != walks):
        raise ValueError(f"Passage changed after fitting on {job['bid']}")
    return links


def attach(job):
    """Append the two exits once. Existing approaches retain their indices."""
    if job["bid"] not in BEARINGS:
        return job
    if "passage_links" in job or any(label in LABELS for label in job["labels"]):
        contacts(job)
        return job
    walks, links = _rows(job, len(job["walks"]))
    job["walks"].extend(walks)
    job["labels"].extend(LABELS)
    job["passage_links"] = links
    return job
