"""Match the restored foundry bases to exactly one upper assembly per address."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
import numpy as np
from ...quarters import renewal, survey
from ...quarters.publish import packed
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from ..conservatories.survey import paths
from ..uppers import clearance
from . import HOST, PREFIX, thermal, exchange, lattice, machinery, sequence

DESIGNS = {
    f.__name__: f
    for f in (
        thermal.hearth,
        thermal.still,
        exchange.radiator,
        exchange.yoke,
        lattice.gantry,
        lattice.derrick,
    )
}


@dataclass(frozen=True)
class Part:
    name: str
    body: object
    t: np.ndarray


def form(style):
    body = kit.studio()
    DESIGNS[style](body.moved(z=machinery.SEAT))
    chunks = body.mesh.triangles()
    if not any(solid for slot, solid in chunks) or any(
        slot < 0 for slot, solid in chunks
    ):
        raise ValueError("Furnace requires a visible supporting skin")
    t = np.concatenate(list(chunks.values()))
    xyz = t.reshape(-1, 3)
    if (
        not np.isfinite(xyz).all()
        or np.linalg.norm(xyz[:, :2], axis=1).max() > 17.68
        or abs(xyz[:, 2].min() - (machinery.SEAT - 0.046)) > 0.001
    ):
        raise ValueError("Furnace has overrun its support " + style)
    return Part(PREFIX + style, body, t)


def addresses(plan):
    """Use the active base rows, never a re-created approximation to the anchor."""
    rows, _ = survey.instances(survey.load())
    retired = {entry[0] for entry in plan["renewal"]["rows"]}
    lookup = renewal.load()
    for i, (key, row) in enumerate(rows):
        if i in retired or key != HOST:
            continue
        if len(row) != 6 or not all(map(math.isfinite, row[2:])):
            raise ValueError("Unmeasured foundry transform")
        yield i, lookup.block(i), tuple(row[2:])


def fit(plan, jobs, proposed, folders):
    stations = list(addresses(plan))
    if not stations:
        return [], 0
    assets = Sources(folders)
    rows = list(clearance.context(assets, plan, jobs, proposed, ()))
    anchors = {tag: tuple(p[2:]) for k, p, tag in rows if k == HOST}
    if anchors != {f"base[{i}]": pose for i, bid, pose in stations}:
        raise ValueError("Unexpected active refinery address")
    kitset = {k: form(k) for k in DESIGNS}
    heights = {k: float(p.t[:, :, 2].max()) for k, p in kitset.items()}
    keys = sequence.schedule(stations, heights)
    sites = [
        clearance.Fit.mount(i, bid, HOST, pose, kitset[keys[i]])
        for i, bid, pose in stations
    ]
    clearance.walks(sites, paths(plan, jobs))
    total = clearance.neighbors(assets, rows, sites)
    clearance.paired(sites)
    failures = [(s.row, s.part.name, s.blocked) for s in sites if s.blocked]
    if failures:
        raise ValueError(("Foundry conflict", failures))
    if list(assets.changed()):
        raise ValueError("City changed during foundry placement")
    return sites, total


def extend(district, data, records, poses):
    fits, total = fit(data, district.jobs, poses, district.folders)
    folder = district.work / "meridian_works"
    if folder.resolve() == kit.DEST.resolve():
        raise ValueError("Build stacks in staging")
    models = {f.part.name: f.part.body for f in fits}
    for key, m in sorted(models.items()):
        records.append(kit.export(m, key, folder))
    poses.extend([f.part.name, list(f.pose)] for f in fits)
    rows = [
        dict(
            row=f.row,
            bid=f.bid,
            part=f.part.name,
            at=f.pose,
            height=round(float(f.part.t[:, :, 2].max()), 2),
        )
        for f in fits
    ]
    (district.work / "foundry_tops.json").write_bytes(
        packed(dict(rows=rows, checks=total))
    )
    print(
        "Fitted refinery structures",
        len(fits),
        "models",
        len(models),
        "checks",
        total,
        flush=True,
    )


def check(plan):
    if HOST not in plan.get("tower_refits", {}).get("parts", ()):
        return 0
    ids = plan["block_part_ids"]
    required = set(plan["required"])
    names = {PREFIX + k for k in DESIGNS}
    for i, k in enumerate(ids):
        if not k.startswith(PREFIX):
            continue
        path = kit.FOLDER + "/SM_" + k
        if (
            k not in names
            or plan["blocks"][i] != path + ".SM_" + k
            or not {path, path + "_c"} <= required
        ):
            raise ValueError("Unknown pressure assembly or missing collision " + k)
    wanted = Counter(pose for _, _, pose in addresses(plan))
    actual = Counter()
    for k, _, *pose in plan["instances"]:
        if ids[k] == HOST:
            raise ValueError("Unregistered industrial core")
        if ids[k] in names:
            actual[tuple(pose)] += 1
    if wanted != actual or any(amount != 1 for amount in actual.values()):
        raise ValueError("Unsealed or duplicate refinery shell")
    return len(actual)
