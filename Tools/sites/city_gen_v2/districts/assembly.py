"""Build adjoining multilevel streets with one survey and one shared kit.

Run in a staging directory, then use districts.publish to check the entire
street against the existing city and issue a matching runtime layout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil

import shapely as s

from . import construction, journeys, measure
from .survey import Source
from .streetgoods import supply
from ..quarters.publish import LAYOUT, packed, read
from ..urban_blocks import kit


def remove_crossings(data):
    """Drop repairs of the previous block set, including shared span tails.

    A previously published kit can be the starting point either for fresh
    generation or for replay. Keep only permanent station exits after the
    per-block rows. Bearings, kerbs and bonded relief are fitted to the new geometry.
    """
    from .fittings.install import restore as old_units
    from .roadside import fittings
    from . import podia
    from .lookouts import layout
    old_units(data)
    fittings.strip(data)
    layout.strip(data)
    # A shared tower on the edge of the batch can have dozens of original
    # tenant kits in the tail. Refit them from the same address as its lamp.
    podia.strip(data)
    from .rowhouse import plant
    plant.restore(data)
    curbs = {p['id'] for p in data['parts']
             if (p['id'].startswith('ub49_lot') and p['id'].endswith('_curb')) or
                p['id'].startswith(('ub49_span_', 'ub49_foot_', 'ub49_upper_', 'ub49_office_', 'ub49_rotunda_', 'ub49_riser_', 'ub49_crown_',
                                    'ub49_apron_', 'ub49_causeway_', 'ub49_station_',
                                    'ub49_stoop_', 'ub49_gradebank_'))}
    if curbs:
        data['parts'] = [p for p in data['parts'] if p['id'] not in curbs]
        for batch in [data, *data['assemblies']]:
            batch['placements'] = [p for p in batch['placements'] if p[0] not in curbs]


def drawing(g):
    """Measure the union, counting an arcade only once on the ground plane."""
    t, outside = g.d.site, g.block.outside
    areas = measure.area_shapes(g)
    counts = measure.metrics(g, areas)
    # Only drawings are simplified. Collision, measurement and publication
    # all consume the original full precision site and building polygons.
    layers = {k: s.geometry.mapping(t.axis.global_geometry(shape.simplify(.05)))
              for k, shape in areas.items() if k != "occupied"}
    return dict(bid=t.bid, zone=t.district, form=g.d.key, z=t.z, areas=counts.pop("areas"), layers=layers,
                gates=[t.xyz(*e.seed, 0.) for e in t.entries_used.values()],
                centre=t.xyz(g.d.address.x, g.d.address.y, 0.),
                routes=[list(t.axis.global_geometry(line).coords) for line in outside.routes],
                spans=[list(t.axis.global_geometry(link.line).coords) for link in outside.spans],
                stalls=[(q.key, *t.axis.xy(q.axis.x, q.axis.y)) for q in outside.stands],
                **counts)


def generate(work, source):
    """Keep at most one active block. Share one GLB per distinct fixture."""
    folder = work / "meridian_works"
    if folder.resolve() == kit.DEST.resolve():
        raise ValueError("Use a staging directory outside the installed library")
    folder.mkdir(parents=True, exist_ok=True)
    sections = read(work / LAYOUT.name)["sections"]
    landmarks = {town.bid for town in kit.projects()}
    if (set(sections) != set(source.buildable) | landmarks or
            set(source.buildable) != set(source.ids)):
        raise ValueError("Reserve exactly the landmark and ordinary addresses before generating")
    # Repeated publication always starts from the two existing special
    # buildings. Rebuild the ordinary assemblies and prune their old parts.
    current = read(kit.DEST / kit.MANIFEST)
    remove_crossings(current)
    if current.get("study") is not False:
        raise ValueError("Landmark kit requires production surfaces")
    jobs = []
    plans = []
    seen = set()
    parts = []
    for bid in source.ids:
        g = construction.full(source.plan(bid))
        b = g.block
        job = journeys.document(g)
        if not job["walks"]:
            raise ValueError(f"No public routes on {bid}")
        plan = drawing(g)
        plans.append(plan)
        jobs.append(job)
        parts.extend(construction.export_parts(b, folder))
        for key, build in construction.shared([b]):
            if key not in seen and key not in supply.DEFAULTS:
                seen.add(key)
                mesh = kit.studio()
                build(mesh)
                parts.append(kit.export(mesh, key, folder))
        print(bid, g.d.key, "walks", len(job["walks"]), "placements", len(job["placements"]),
              "parts so far", len(parts), flush=True)
    for key, build in supply.supply(jobs, source.rows).items():
        mesh = kit.studio()
        build(mesh)
        parts.append(kit.export(mesh, key, folder))
    assemblies = {a["block"]: a for a in current["assemblies"] if a["block"] in landmarks}
    assemblies.update({j["bid"]: dict(block=j["bid"], placements=j["placements"]) for j in jobs})
    rows = [assemblies[bid] for bid in sections]
    entries = current["placements"][sum(len(a["placements"]) for a in current["assemblies"]):]
    placements = [*(p for row in rows for p in row["placements"]), *entries]
    required = {k for k, _ in placements if k.startswith("ub49_")}
    # This transfer shares two parcels. A previous, larger district can
    # supply the wrong stair just as easily as a smaller one.
    from ..urban_blocks import concourse
    if "ub49_entry761" in required:
        m = kit.studio()
        concourse.section(m, concourse.fitted(concourse.HALLS[761], sections))
        parts.append(kit.export(m, "ub49_entry761", folder))
    new = {part["id"] for part in parts}
    for part in current["parts"]:
        key = part["id"]
        if key not in required or key in new:
            continue
        for ext in (".glb", "_c.glb") if part["collision_triangles"] else (".glb",):
            shutil.copyfile(kit.DEST / (key+ext), folder / (key+ext))
        parts.append(part)
    if {p["id"] for p in parts} != required or len(required) != len(parts):
        raise ValueError(("Missing or duplicate kit parts", required - {p["id"] for p in parts}))
    doc = dict(schema=kit.SCHEMA, folder=kit.FOLDER, study=False,
               parts=sorted(parts, key=lambda p: p["id"]), assemblies=rows, placements=placements)
    raw = packed(doc)
    (folder / kit.MANIFEST).write_bytes(raw)
    info = dict(jobs=jobs, omitted=source.omitted, plans=plans, rows=list(source.rows.values()),
                works=hashlib.sha256(raw).hexdigest())
    (work / "districts.json").write_bytes(packed(info))
    from ....unreal import import_meridian_works
    import_meridian_works.validate(folder)
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--folder", type=Path, action="append", default=[])
    parser.add_argument("--observations", type=Path)
    args = parser.parse_args()
    reserved = set(read(args.work / LAYOUT.name)["sections"])
    ids = reserved - {town.bid for town in kit.projects()}
    result = generate(args.work, Source(sorted(ids), args.observations, folders=args.folder))
    print("Generated", len(result["jobs"]), "blocks", result["works"])
