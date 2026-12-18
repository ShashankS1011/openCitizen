"""The published survey uses site coordinates and global, zero-based walk indices."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

from ...quarters import survey
from .assembly import Instances, numbers
from .paths import Service, Trace


def draft(scene, entries, checks, ring=None):
    """Compile draft graph routes in site metres, including export rounding."""
    from ..circulation import Streets, corona_plate
    from ..routes import Ways

    town = scene.town
    if ring is None and scene.block == 113 and town.style == "works":
        from ..east_foundry import CENTRE

        ring = corona_plate(*CENTRE)
    streets = Streets(town, town.site, entries, ring=ring)
    graph = Ways(streets)
    rows = []
    counters = []

    def add(group, points):
        xyz = scene.frame.site(points)
        rows.append([scene.block, group, *(round(float(v), 5) for v in xyz.flat)])

    for _, points in graph.survey():
        add(10, points)
    for check in checks:
        if check.service:
            counters.append([len(rows), check.service.key])
            add(4, [check.service.start, check.service.limit])
    return {"walks": rows, "counters": counters}


def read(source, *, sources=None):
    if isinstance(source, dict):
        return source, {"input": "mapping"}
    path = Path(source)
    if sources is not None:
        sources.watch(path)
    raw = path.read_bytes()
    digest = hashlib.sha1(raw).hexdigest()
    stamp = path.with_name("SpaceQuarterStamp.h")
    installed = path.resolve() == survey.source("quarters").resolve()
    if installed:
        stamp = survey.SOURCE / "SpaceQuarterStamp.h"
    pinned = installed or stamp.is_file() and path.name == survey.source("quarters").name
    info = {"input": path.name, "sha1": digest, "stamp_checked": pinned}
    data = json.loads(raw)
    if pinned:
        if sources is not None:
            sources.watch(stamp)
            sources.watch(survey.source())
        contents = stamp.read_text()
        parent = hashlib.sha1(survey.source().read_bytes()).hexdigest()
        if (
            f'Layout = TEXT("{digest}")' not in contents
            or f'Parent = TEXT("{parent}")' not in contents
        ):
            raise ValueError(f"Layout or base city differs from {stamp}")
        if data.get("schema") != "meridian_quarters_v1" or data.get("site") != "meridian_next_v2":
            raise ValueError("Invalid Meridian Quarters schema or site")
        info["parent_sha1"] = parent
    return data, info


def verify_assemblies(sources, data, instances, blocks):
    """A signed kit contributes all its parts, including standalone extensions."""
    summary = []
    for path, manifest in sources.assemblies.items():
        if not blocks.intersection(manifest.blocks):
            continue
        if (
            manifest.schema.startswith("meridian_works")
            and "works" in data
            and hashlib.sha256(path.read_bytes()).hexdigest() != data["works"]
        ):
            raise ValueError("Works manifest differs from survey layout")
        instances.claim(manifest.flat)
        summary.append(
            dict(
                manifest=path.name,
                blocks=sorted(manifest.blocks),
                additional=len(manifest.additions),
                matched=len(manifest.flat),
            )
        )
    return summary


def other_placements(scene, data):
    """Match each queried instance by complete pose. No fixed suffix or host index."""
    instances = Instances.published(data)
    own = instances.claim(scene.site_rows)
    verify_assemblies(scene.sources, data, instances, {scene.block})
    if "architecture" in data:
        blocks = [x for x in data["architecture"] if x["block"] == scene.block]
        if len(blocks) != 1 or blocks[0]["instances"] != len(scene.parts):
            raise ValueError(f"Invalid placement count for block {scene.block}")
    return [row for i, row in enumerate(instances.records) if i not in own]


@dataclass(frozen=True)
class Walk:
    index: int
    group: int
    points: object
    service: Service | None


def walks(scene, data, group=None):
    rows = data["walks"]
    counters = {}
    for pair in data.get("counters", ()):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("Expected [walk index, counter mesh name]")
        index, name = pair
        if (
            type(index) is not int
            or index in counters
            or not 0 <= index < len(rows)
            or not isinstance(name, str)
            or not name.startswith(("nl41_", "tn50_"))
        ):
            raise ValueError(f"Invalid SpaceQuarterSurvey counter {pair}")
        counters[index] = name
    selected = []
    for i, row in enumerate(rows):
        if (
            not numbers(row, 8)
            or (len(row) - 2) % 3
            or type(row[0]) is not int
            or type(row[1]) is not int
        ):
            raise ValueError(f"Invalid walk row {i}")
        if row[0] != scene.block or group and row[1] != group:
            continue
        points = scene.frame.local(list(zip(row[2::3], row[3::3], row[4::3])))
        stop = None
        if i in counters:
            if row[1] not in (4, 5):
                raise ValueError(f"Unexpected service group on walk {i}")
            stop = Service(counters[i], tuple(points[-2]), tuple(points[-1]))
        selected.append(Walk(i, row[1], points, stop))
    if not selected:
        raise ValueError(f"No routes for block {scene.block}, group {group}")
    return selected


def journeys(walks):
    """Keep complete polylines so the supporting sphere crosses each grade break."""
    checks = []
    for walk in walks:
        name = f"group {walk.group}, walk {walk.index}"
        if walk.service:
            checks.append(Trace.counter(name, walk.points, walk.service.key))
        else:
            checks.append(Trace("journey", name, walk.points))
    return checks


def coverage(scene, data, checks):
    """Catch dropped door, route and service records even during filtered replay."""
    records = [row for row in data["architecture"] if row["block"] == scene.block]
    if len(records) != 1:
        raise ValueError(f"Missing or duplicate architecture entry for block {scene.block}")
    published = records[0]
    loaded = walks(scene, data)
    counts = Counter(trace.kind for trace in checks)
    seen = dict(
        instances=len(scene.parts),
        routes=sum(w.group == 10 for w in loaded),
        entries=counts["ingress"],
        destinations=counts["counter"],
        stairs=len(getattr(scene.town, "stairs", ())),
    )
    if hasattr(scene.town, "plates"):
        seen["floors"] = len(scene.town.plates)
    for field, count in seen.items():
        if field in published and published[field] != count:
            raise ValueError(
                f"Architecture {field} differs from the project: {published[field]} vs {count}"
            )

    stops = [w.service for w in loaded if w.service]
    count = len(stops)
    for route in checks:
        job = route.service
        if job is None:
            continue
        for i, service in enumerate(stops):
            if service.key == job.key and math.dist(service.limit, job.limit) < 0.001:
                stops.pop(i)
                break
        else:
            raise ValueError(f"Missing survey counter for {route.name}")
    if stops:
        raise ValueError(f"Survey counter not declared by the project: {stops[0]}")
    return dict(seen, services=count)
