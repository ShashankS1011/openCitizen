"""Fit covered streets back into the same retained skyline addresses."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from .....unreal import import_meridian_podia as receiver
from ...quarters import renewal, survey as city
from ...quarters.publish import read
from ...urban_blocks import kit
from .. import fixture_refits
from . import aspire, coffers, leases, portico, shells, survey, ziggurat


PREFIX = "ub49_lantern_"
# Only these shells replace their ground-floor layout. The receiver also
# installs split buildings that retain their original streets and tenants.
LOBBY_HOSTS = frozenset((*survey.HOSTS, *portico.FAMILIES, aspire.KEY, ziggurat.shaft.HOST))


def changed(jobs):
    """Only a complete district uses the signed replacement bases."""
    if fixture_refits.records(j["bid"] for j in jobs):
        return LOBBY_HOSTS
    return frozenset()


def hosts(jobs):
    """Find every surviving occurrence, including those outside the detailed wards."""
    keys = changed(jobs)
    if not keys:
        return
    yield from surviving(keys, {i for j in jobs for i in j["removed"]})


def surviving(keys, removed):
    """Match the stock meshes remaining after all earlier, signed city layers."""
    source = city.load()
    plots = {p["block_id"]:p["district"] for p in city.chunks(read(city.GEOMETRY), "terraces")}
    registry = renewal.load()
    active, _ = city.instances(source)
    for i, (key, row) in enumerate(active):
        if key not in keys or i in removed:
            continue
        bid = registry.block(i)
        if bid not in plots:
            raise ValueError(f"Tower {i} has no parcel")
        if key in survey.HOSTS or key in portico.FAMILIES:
            if len(row) != 6 and tuple(row[6:]) != (0., 0., 1.):
                raise ValueError("The standard shop banks require a level, full-scale host")
            builder = portico.Lobby if key in portico.FAMILIES else leases.Lobby
            yield builder(i, bid, key, plots[bid], tuple(row[2:6]))
        elif key in (aspire.KEY, ziggurat.shaft.HOST):
            model = aspire if key == aspire.KEY else ziggurat
            yield model.Lobby(i, bid, plots[bid], tuple(row[2:]))
        else:
            raise ValueError("Missing fit for "+key)


def check_frames(plan, buildings=None):
    """Check both structural registers during assembly and again on install."""
    from ..crowns import frames
    from ..rowhouse import mounts

    if buildings is None:
        # The final Works tape includes the foundry upper structures. The
        # earlier validation pass deliberately precedes this late assembly.
        from ..refinery import fit
        fit.check(plan)
        retired = {row[0] for row in plan["renewal"]["rows"]}
        buildings = surviving(LOBBY_HOSTS, retired)
    return frames.check(plan, buildings), mounts.check(plan)


def _lanterns(work, buildings):
    seen = set()
    for host in buildings:
        if not isinstance(host, leases.Lobby):
            continue
        key, finish = host.light()
        if key in seen:
            continue
        seen.add(key)
        m = kit.studio()
        if isinstance(host, portico.Lobby):
            from .portico import lightwork
            lightwork.build(m, host.section, finish)
        else:
            coffers.lantern(m, host.section, finish)
        yield kit.export(m, key, work/"meridian_works")


def stage(work, jobs):
    """Keep the bank of shops on its host parcel or in the citywide assembly tail."""
    buildings = list(hosts(jobs))
    if not buildings:
        return dict(jobs=jobs, parts=[], shared=[], buildings=[])
    if any(k.startswith(PREFIX) for j in jobs for k, _ in j["placements"]):
        raise ValueError("Tower arcades already assembled")
    shells.generate(work)
    lots = {j["bid"]:list(j["placements"]) for j in jobs}
    shared = []
    for tower in buildings:
        lots.get(tower.bid, shared).extend(tower.placements())
    return dict(jobs=[dict(j, placements=lots[j["bid"]]) for j in jobs],
                parts=list(_lanterns(Path(work), buildings)), shared=shared, buildings=buildings)


def scene(data, folders):
    from .._walk_scene import District
    keys = data["block_part_ids"]
    actors = [(keys[r[0]], r, f"quarter[{i}]") for i, r in enumerate(data["instances"])]
    retired = {r[0] for r in data["renewal"]["rows"]}
    return District(folders, actors, retired, data["concourse_floors"], True,
                    refits=data.get("span_refits", ()), fixtures=data.get("fixture_refits", ()))


def branches(tower):
    if isinstance(tower, portico.Lobby):
        return portico.branches(tower)
    if isinstance(tower, leases.Lobby):
        return leases.branches(tower)
    model = aspire if tower.key == aspire.KEY else ziggurat
    return model.branches(tower.address, tower.bid, tower.district, tower.pose)


def append(job, interior, connections):
    """Preserve every desk, probe and approach index as the city grows."""
    start = len(job["walks"])
    job["walks"].extend(interior["walks"])
    job["labels"].extend(interior["labels"])
    job["counters"].extend([start+i, key] for i, key in interior["counters"])
    job.setdefault("activity", []).extend(
        dict(place, walk=place["walk"]+start) for place in interior.get("activity", ()))
    for label, path in connections:
        job["walks"].append([job["bid"], 15, *map(float, path.flat)])
        job["labels"].append(label)


def _targets(job, z):
    from .. import walkways
    groups = {15,14}
    for row in job["walks"]:
        if row[1] in groups and all(abs(h-z) < .5 for h in row[4::3]):
            yield from walkways._points(row)


def connect(data, jobs, buildings, *, folders):
    """Join to the original public street of each block, before furniture routing."""
    from . import joint
    if not buildings:
        return []
    by_bid = {j["bid"]:j for j in jobs}
    district = scene(data, folders)
    retired = {r[0] for r in data["renewal"]["rows"]}
    report = []
    pending = []
    for host in buildings:
        if host.address in retired:
            raise ValueError(f"Tower {host.address} retired during assembly")
        if host.bid not in by_bid:
            continue
        job = by_bid[host.bid]
        interior = branches(host)
        actual = Counter((p, *v) for p, v in job["placements"])
        expected = Counter((p, *v) for p, v in interior["placements"])
        if expected - actual:
            raise ValueError(f"Missing tenants at {host.address}")
        knots = set(_targets(job, host.pose[2]))
        from .. import solarium_walk
        if host.address == solarium_walk.ADDRESS:
            # This address has a single door through a bent pressure corridor.
            # A ray toward a nearby pavement knot would pass through its lining.
            import numpy as np
            p = np.asarray(solarium_walk.path())
            gate = host.xyz(*host.portals()[solarium_walk.PORTAL])
            if (host.bid != solarium_walk.BLOCK or tuple(p[0]) != gate
                    or tuple(p[-1]) not in knots
                    or not joint._both(district.scene([joint.Walk(0, 15, p, None)]), p)):
                raise ValueError("Solarium gallery no longer reaches its street and tower")
            seams = [(solarium_walk.PORTAL, p)]
        else:
            seams = joint.outlets(district, host, knots, count=3, limit=32.)
        if not seams:
            raise ValueError(f"No ground connection to tower {host.address} in {host.bid}")
        connections = [(f"threshold tower{host.address}.{side}", path) for side,path in seams]
        pending.append((job, interior, connections))
        report.append(dict(address=host.address, block=host.bid, form=host.key,
                           shops=len(interior["counters"]), approaches=[p.tolist() for _,p in seams]))
    for arguments in pending:
        append(*arguments)
    if list(district.assets.changed()):
        raise ValueError("City changed during the podium survey")
    return report

def _digest(rows):
    from hashlib import sha256
    from ...quarters.publish import packed
    return sha256(packed(rows)).hexdigest()


def mark(doc, buildings, shared, *, jobs):
    """Record the tenant suffixes so a replay retains unrelated original shops."""
    if not buildings:
        return
    # Match stage(): retained landmarks are assemblies too, but only a
    # district job receives local leases. Other hosts are in the shared tail.
    blocks = {job["bid"] for job in jobs}
    counts = Counter()
    for host in buildings:
        if host.bid in blocks:
            counts[host.bid] += len(list(host.placements()))
    sections = []
    offset = 0
    for assembly in doc["assemblies"]:
        bid = assembly["block"]
        poses = assembly["placements"]
        end = offset+len(poses)
        if counts[bid]:
            first = end-counts[bid]
            sections.append([first, end, bid, _digest(poses[-counts[bid]:])])
        offset = end
    if shared:
        end = len(doc["placements"])
        sections.append([end-len(shared), end, None, _digest(shared)])
    doc["tower_banks"] = sections


def strip(doc):
    """Subtract the signed tenant rows, including duplicate non-tower kit names."""
    tag = doc.get("tower_banks")
    keys = {r["id"] for r in doc["parts"] if r["id"].startswith(PREFIX)}
    if not tag and not keys:
        return
    if not tag or not keys:
        raise ValueError("Unpaired tower fits")
    lots = {r["block"]: r["placements"] for r in doc["assemblies"]}
    limit = len(doc["placements"])
    changes = []
    for first, end, bid, signature in reversed(tag):
        if not 0 <= first < end <= limit:
            raise ValueError("Misordered tower tenants")
        poses = doc["placements"][first:end]
        if _digest(poses) != signature or poses[0][0] not in keys:
            raise ValueError("Changed tower fit")
        if bid is not None and lots[bid][first-end:] != poses:
            raise ValueError("Tower tenants moved after construction")
        limit = first
        changes.append((first, end, bid))
    for first, end, bid in changes:
        del doc["placements"][first:end]
        if bid is not None:
            del lots[bid][first-end:]
    if any(k in keys for k, _ in doc["placements"]):
        raise ValueError("Unclaimed tower assembly")
    doc["parts"] = [p for p in doc["parts"] if p["id"] not in keys]
    del doc["tower_banks"]

