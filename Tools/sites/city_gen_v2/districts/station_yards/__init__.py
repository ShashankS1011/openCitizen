"""Passenger balconies and stairs at the exposed edges of station cuts."""

from __future__ import annotations

import numpy as np

from ...quarters import renewal, survey
from ...quarters.publish import read
from ...urban_blocks import kit
from ...urban_blocks.verify.layout import Walk
from .. import station_links, vendors, walkways
from .._walk_scene import District
from ..crossings_traffic import Traffic
from . import bearings, decks, foundations, passages, quays, viaduct
from . import places as lounges
from .datum import PREFIX, SITES, Landing
from .outer import ROUTES, Access


def _pieces(site):
    return site.pieces if isinstance(site, Access) else (site,)


def _stamps(site):
    return [[piece.part, list(piece.origin)] for piece in _pieces(site)]


def _owners(jobs):
    for site in (*SITES, *ROUTES):
        group = [j for j in jobs if j["bid"] == site.block]
        if group:
            (job,) = group
            passages.joint(site, job)
            yield site, job


def stage(work, jobs):
    sites = list(_owners(jobs))
    if not sites:
        return dict(jobs=jobs, parts=[], placements=[])
    if any(k.startswith(PREFIX) for j in jobs for k, _ in j["placements"]):
        raise ValueError("Station balconies already installed")
    traffic = Traffic(read(survey.GEOMETRY), survey.load("streets")["lanes"])
    parts = []
    stamps = []
    for site, _ in sites:
        for piece in _pieces(site):
            model = kit.studio()
            if isinstance(piece, Landing):
                decks.build(model, piece)
                bearings.envelope(traffic, piece, model)
            else:
                viaduct.build(model, piece)
                foundations.envelope(traffic, piece, model)
            parts.append(kit.export(model, piece.part, work / "meridian_works"))
        stamps.extend(_stamps(site))
    for site, job in sites:
        job["placements"].extend(_stamps(site))
    return dict(jobs=jobs, parts=parts, placements=stamps)


def _scene(data, fixtures, folders, registered):
    removed = {r[0] for r in data["renewal"]["rows"]}
    stops = station_links.entrances(
        survey.load(),
        read(survey.GEOMETRY),
        read(renewal.ENVELOPES)["envelopes"],
        removed,
        registered,
    )
    by_door = list(stops)
    return by_door, District(
        folders,
        fixtures,
        removed,
        data["concourse_floors"],
        True,
        refits=data.get("span_refits", ()),
        fixtures=data.get("fixture_refits", ()),
    )


def connect(data, jobs, *, folders=()):
    """Validate all selected station ends before appending any route rows."""
    sites = list(_owners(jobs))
    if not sites:
        return []
    registered = {label for j in jobs for label in j["labels"]}
    keys = data["block_part_ids"]
    fixtures = [(keys[r[0]], r, f"quarter[{i}]") for i, r in enumerate(data["instances"])]
    expected = sorted(stamp for site, _ in sites for stamp in _stamps(site))
    if sorted([k, r[2:]] for k, r, _ in fixtures if k.startswith(PREFIX)) != expected or any(
        [p for p in j["placements"] if p[0].startswith(PREFIX)] != _stamps(site)
        for site, j in sites
    ):
        raise ValueError("Station balcony pose differs from the assembled kit")
    by_door, district = _scene(data, fixtures, folders, registered)
    pending = []
    for site, job in sites:
        found = [p for key, p in by_door if key == site.label]
        if len(found) != 1:
            raise ValueError(("Missing, duplicate or already served station portal", site.station))
        station = found[0]
        if isinstance(site, Access):
            for span in site.pieces:
                foundations.supports(district, span)
            p = quays.itinerary(district, site, station, data["walks"])
        else:
            bearings.supports(district, site)
            p = passages.itinerary(district, site, station)
        first = len(job["walks"])
        walks = [Walk(first, 15, p, None)]
        labels = [site.label]
        places = []
        for piece in _pieces(site):
            for branches, names, venue in lounges.plan(piece, job, p):
                walks.extend(branches)
                labels.extend(names)
                places.append(venue)
        passages.checked(district, walks)
        if issues := vendors.validate(district, places):
            raise ValueError(("Inaccessible station venue", issues[0]))
        paths = {w.index: [tuple(q) for q in w.points] for w in walks}
        walkways._junctions(paths, set(paths) - {first}, site.join)
        pending.append((job, walks, labels, places))
    for job, walks, labels, places in pending:
        job["labels"].extend(labels)
        job["walks"].extend([job["bid"], 15, *w.points.flatten().tolist()] for w in walks)
        job["activity"] = [*job.get("activity", ()), *places]
    return [site.station for site, _ in sites]


def recheck(data, jobs, offsets, *, folders=()):
    """Rebuild collision after roadside furniture and replay the exact shipped knots.

    Door assets also occur on cut-off lines. Test only public approaches to
    an active transfer, the original berth route and station venue branches.
    """
    keys = data["block_part_ids"]
    fixtures = [(keys[r[0]], r, f"quarter[{i}]") for i, r in enumerate(data["instances"])]
    active, district = _scene(data, fixtures, folders, set())
    labels = {"berth rail", *(name for name, _ in active)}
    served = set()
    branches = 0
    for job in jobs:
        bid = job["bid"]
        for i, (name, row) in enumerate(
            zip(job["labels"], job["walks"], strict=True), offsets[bid]
        ):
            if name in labels:
                if name in served:
                    raise ValueError(("Duplicate active station exit", name))
                served.add(name)
            elif name.startswith(("visit station ", "station ")):
                branches += 1
            else:
                continue
            route = data["walks"][i]
            if route != row or route[:2] != [bid, 18 if name == "berth rail" else 15]:
                raise ValueError(("Changed station survey", bid, i, name))
            walk = Walk(i, route[1], np.asarray(walkways._points(route)), None)
            try:
                passages.checked(district, [walk])
            except ValueError as error:
                raise ValueError(("Furnished station access", bid, name, i, *error.args)) from error
    for site, _ in _owners(jobs):
        if site.label not in served:
            raise ValueError(("Missing active station exit", site.label))
    return dict(exits=len(served), branches=branches)
