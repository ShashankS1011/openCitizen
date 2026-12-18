"""Build the shared city index once, then test each project in local coordinates."""

from __future__ import annotations

from dataclasses import dataclass, replace
from types import SimpleNamespace

from ..plans import Axis
from . import layout as tape
from .assembly import Instances
from .cameras import camera_check, exposures
from .context import Neighborhood, install
from .design import design
from .paths import DEFAULT_LANES, DENSE_LANES, entry_points, paths
from .rails import rails
from .replay import measure
from .scene import Frame, Part, Scene
from .sources import Sources


@dataclass(frozen=True)
class Settings:
    radius: float = 0.49
    height: float = 2.0
    spacing: float = 0.073
    dense: bool = False
    clearance: float = 0.15
    envelope: float = 1.75
    journeys: bool = False
    draft_walks: bool = False
    group: int | None = None


def one(scene, settings, *, data, metadata, background, extra, cameras, ingress, ground, ring):
    opts = settings
    lanes = DENSE_LANES if opts.dense else DEFAULT_LANES
    entries = entry_points(scene, ingress)
    checks = list(paths(scene, ingress=entries, lanes=lanes))
    lenses = list(cameras)
    walks = []
    report = {"schema": "urban_verification_v1", "block": scene.block}
    if opts.draft_walks:
        data = tape.draft(scene, entries, checks, ring)
        metadata = {"input": "draft_graph"}
    if data is not None:
        metadata = dict(metadata)
        if "instances" in data:
            metadata["matched_placements"] = len(scene.parts)
        if "architecture" in data:
            metadata["checked_contract"] = tape.coverage(scene, data, checks)
        walks = tape.walks(scene, data, opts.group)
        if "survey" in data or "survey_walks" in data:
            lenses.extend(exposures(scene, data))
        report["layout"] = metadata
    checks.extend(extra)
    routes = tape.journeys(walks) if opts.journeys else []
    if not checks and not lenses and not walks:
        raise ValueError(f"No paths or cameras to verify for block {scene.block}")
    probes = [t.array() for t in checks] + [w.points for w in walks] + [c.array() for c in lenses]
    scene.add_ground(ground, probes)
    failures = []

    def add(phase, result):
        failures.extend(dict(phase=phase, **item) for item in result.pop("failures"))
        report[phase] = result

    dimensions = dict(radius=opts.radius, height=opts.height, spacing=opts.spacing)
    if background is not None:
        add(
            "context",
            install(
                scene,
                background,
                checks + routes,
                walks,
                lenses,
                opts.radius,
                opts.height,
                opts.envelope,
            ),
        )
    if checks:
        add("design", design(scene, checks, **dimensions))
        report["design"]["stair_offsets"] = list(lanes)
    if getattr(scene.town, "stairs", ()):
        add("rails", rails(scene))
    if walks:
        add("replay", measure(scene, walks))
    if routes:
        add("journeys", design(scene, routes, **dimensions))
    if lenses:
        add(
            "cameras", camera_check(scene, lenses, clearance=opts.clearance, envelope=opts.envelope)
        )
    summary = scene.summary()
    incomplete = summary["missing"] or summary["notes"]
    status = "incomplete" if incomplete else "issues" if failures else "ok"
    return dict(
        report, status=status, failures=failures, scene=summary, annotations=scene.annotations
    )


def additional_routes(sources, background, data, options, group, covered):
    """Check remaining routes in an assembly group outside the requested blocks."""
    origins = {}
    for row in data["walks"]:
        if row[1] == group:
            origins.setdefault(row[0], row[2:5])
    if not origins:
        raise ValueError(f"No walks in additional survey group {group}")
    selection = {"walks": data["walks"], "counters": data.get("counters", ())}
    reports = {}
    for bid, (x, y, z) in origins.items():
        if bid in covered:
            continue
        town = SimpleNamespace(bid=bid, basis=Axis(x, y, 0.0), ground=z)
        scene = Scene(town, (), ground=False, sources=sources, route_only=True)
        reports[bid] = one(
            scene,
            replace(options, group=group),
            data=selection,
            metadata={"input": "assembly", "site_origin": [x, y, z]},
            background=background,
            extra=(),
            cameras=(),
            ingress=(),
            ground=True,
            ring=None,
        )
        del scene
    return reports


def validate_many(
    towns,
    placed,
    *,
    folders=(),
    layout=None,
    group=None,
    extra=None,
    cameras=None,
    ingress=None,
    ground=True,
    context=None,
    radius=0.49,
    height=2.0,
    spacing=0.073,
    dense=False,
    clearance=0.15,
    envelope=1.75,
    journeys=False,
    draft_walks=False,
    assembly=(),
    overlay=None,
    rings=None,
    linked_group=None,
):
    """Test multiple projects and any standalone additions against one another.

    placed(town) is evaluated once per project. Keys of extra, cameras,
    ingress, rings and custom ground mappings are block IDs. The optional
    assembly is a kit.layers iterable in site metres. Overlay may contain
    renewal and concourse_floors for a draft. A full replay defines its own
    surroundings. It cannot be modified by draft data.
    """
    if draft_walks and layout is not None:
        raise ValueError("Choose a published layout or draft graph")
    if (group is not None or journeys) and layout is None and not draft_walks:
        raise ValueError("Journey validation and group filters require walks")
    if context is None:
        context = ground is True
    if overlay and not context:
        raise ValueError("Draft city changes require the base city")
    options = Settings(
        radius, height, spacing, dense, clearance, envelope, journeys, draft_walks, group
    )

    sources = Sources(folders)
    projects = {}
    sites = {}
    for town in towns:
        bid = int(town.bid)
        if bid in projects:
            raise ValueError(f"Duplicate block {bid}")
        parts = tuple(Part.read(p) for p in placed(town))
        projects[bid] = town, parts
        frame = Frame(town)
        sites[bid] = [frame.row(p) for p in parts]
    if not projects:
        raise ValueError("No projects")
    inputs = (extra, cameras, ingress, rings)
    for mapping in inputs:
        if mapping and not projects.keys() >= mapping.keys():
            raise ValueError(f"Unknown block inputs: {mapping.keys() - projects.keys()}")
    sources.preload(p.key for _, parts in projects.values() for p in parts)
    data, metadata = tape.read(layout, sources=sources) if layout is not None else (None, {})
    full = data is not None and ("instances" in data or "block_part_ids" in data)
    if linked_group is not None and (not full or not context or ground is not True):
        raise ValueError("Additional groups require a complete layout and active city")
    if full:
        if overlay or tuple(assembly):
            raise ValueError("Cannot overlay a full published assembly")
        instances = Instances.published(data)
        metadata["assemblies"] = tape.verify_assemblies(sources, data, instances, set(projects))
        if not context:
            for rows in sites.values():
                instances.claim(rows)
            instances = Instances.drafts(sites, sources.assemblies.values(), [])
    else:
        instances = Instances.drafts(sites, sources.assemblies.values(), assembly)
    owners = {bid: instances.claim(rows) for bid, rows in sites.items()}
    background = None
    if context or len(projects) > 1 or len(instances.records) > sum(map(len, sites.values())):
        background = Neighborhood(
            sources, instances, owners, (data if full else overlay) or {}, base=context
        )

    blocks = {}
    for bid, (town, parts) in projects.items():
        scene = Scene(town, parts, ground=False, sources=sources)
        blocks[bid] = one(
            scene,
            options,
            data=data,
            metadata=metadata,
            background=background,
            extra=(extra or {}).get(bid, ()),
            cameras=(cameras or {}).get(bid, ()),
            ingress=(ingress or {}).get(bid),
            ring=(rings or {}).get(bid),
            ground=ground if isinstance(ground, bool) else ground[bid],
        )
        del scene

    links = {}
    if linked_group is not None:
        covered = set(projects) if group in (None, 0, linked_group) else set()
        links = additional_routes(sources, background, data, options, linked_group, covered)
    statuses = {report["status"] for report in (*blocks.values(), *links.values())}
    changed = list(sources.changed())
    status = (
        "incomplete"
        if "incomplete" in statuses or changed
        else "issues"
        if "issues" in statuses
        else "ok"
    )
    return dict(
        schema="urban_verification_batch_v1",
        status=status,
        blocks=blocks,
        links=links,
        shared=dict(
            base_rows=background.base if background else 0,
            assembly_rows=len(instances.records),
            signatures_checked=len(sources.signatures),
            changed=changed,
        ),
    )


def validate(
    town, placements, *, extra=(), cameras=(), ingress=None, ground=True, ring=None, **options
):
    """Run all contracts on one project. Placements may be a one-shot iterable.

    Extra foot traces and camera paths are local. Replayed walks use site
    metres. Invalid input raises ValueError. Missing assets and geometric
    issues are returned in the report.
    """
    bid = int(town.bid)
    answer = validate_many(
        [town],
        lambda _: placements,
        extra={bid: extra},
        cameras={bid: cameras},
        ingress={bid: ingress},
        rings={bid: ring},
        ground=ground if isinstance(ground, bool) else {bid: ground},
        **options,
    )
    result = answer["blocks"][bid]
    result["status"] = answer["status"]
    if answer["links"]:
        result["links"] = answer["links"]
    if answer["shared"]["changed"]:
        result["changed"] = answer["shared"]["changed"]
    return result
