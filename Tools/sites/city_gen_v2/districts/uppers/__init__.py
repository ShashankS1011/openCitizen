"""Place surveyed upper Windward bays and their exposed machinery on retained cores."""

from __future__ import annotations

from pathlib import Path

from ...urban_blocks.verify.sources import Sources
from ...urban_blocks import kit
from ..footings.clearance import legs
from .profiles import PREFIXES
from .. import crowns
from . import clearance


def _placements(jobs, accepted):
    """Keep fitted owners in their local assembly. Other retained towers are shared."""
    local = {job["bid"]: list(job["placements"]) for job in jobs}
    shared = []
    for fit in accepted:
        local.get(fit.bid, shared).append([fit.part.name, list(fit.pose)])
    return [dict(job, placements=local[job["bid"]]) for job in jobs], shared


def stage(work, plan, jobs, *, folders=(), supports=(), refits=()):
    """After footings.stage, before appending the shared bridge bearing tail."""
    if any(key.startswith(PREFIXES) for j in jobs for key, _ in j["placements"]):
        raise ValueError("An existing upper skin cannot be fitted twice")
    if any(
        plan["block_part_ids"][row[0]].startswith(PREFIXES) for row in plan["instances"]
    ):
        raise ValueError("Run the upper survey against the unmodified bridge preview")
    folder = Path(work) / "meridian_works"
    if folder.resolve() == kit.DEST.resolve():
        raise ValueError("Generate upper fittings in a staging area")
    assets = Sources(folders)
    rows = list(clearance.context(assets, plan, jobs, supports, refits))
    from .. import podia
    from ..rowhouse import mounts

    hosts = list(podia.hosts(jobs))
    fits = list(clearance.candidates(assets, rows))
    pairs = 0
    if fits or hosts:
        paths = list(legs(plan, jobs))
        if fits:
            pairs = clearance.fit(assets, rows, paths, fits)
        skyline, count = crowns.select(assets, rows, paths, fits, hosts=hosts)
        fits.extend(skyline)
        pairs += count
        if hosts:
            # See the complete standing buildings, footings and bridge sockets
            # before splitting their base meshes in podia.stage.
            midrises, count = mounts.select(assets, rows, paths, fits)
            fits.extend(midrises)
            pairs += count
    if list(assets.changed()):
        raise ValueError("City changed during upper survey")
    accepted = [f for f in fits if not f.blocked]
    selected = {fit.part.name: fit.part for fit in accepted}
    updated, shared = _placements(jobs, accepted)
    folder.mkdir(parents=True, exist_ok=True)
    parts = [selected[key].export(folder) for key in sorted(selected)]
    summary = dict(
        hosts=len({f.row for f in accepted}),
        blocks=len({f.bid for f in accepted}),
        approved=len(accepted),
        crowns=sum(
            f.part.name.startswith(crowns.PREFIX)
            and not f.part.name.startswith(mounts.PREFIX)
            and not f.part.name.endswith("_stock")
            for f in accepted
        ),
        shafts=sum(crowns.is_top(f.part.name) for f in accepted),
        midrises=sum(f.part.name.startswith(mounts.PREFIX) for f in accepted),
        midrises_rebuilt=sum(
            f.part.name.startswith(mounts.PREFIX) and not f.part.name.endswith("_kept")
            for f in accepted
        ),
        shared=len(shared),
        held=len(fits) - len(accepted),
        checks=pairs,
        assets=len(parts),
        triangles=sum(p["triangles"] for p in parts),
        bays=sum(len(f.part.bays) for f in accepted),
    )
    return dict(
        parts=parts,
        jobs=updated,
        shared=shared,
        summary=summary,
        report=[f.report() for f in fits],
    )
