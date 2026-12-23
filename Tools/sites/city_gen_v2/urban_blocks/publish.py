"""Add surveyed four-storey buildings to a signed, paved Meridian layout.

Build the terrace with quarters.publish --section 113, then quarters.audit,
quarters.finish, urban_blocks.kit and urban_blocks.publish <work> [--publish].
The source lot plan is never modified.
"""
from __future__ import annotations

from pathlib import Path
import argparse
import hashlib
import json
import math
import os
import shutil

from ..quarters import paving
from ..quarters.publish import City, MASTER, KIT, LAYOUT, STAMP, source, read, packed, header
from . import kit, surveys, night_market, concourse
from ..quarters import renewal


def stock(lib):
    for family in ('corners', 'foundry', 'merchants', 'tenants', 'trades', 'works'):
        folder = 'meridian_'+family
        lib.stock(folder, folder+'.json')


def attach(data, lib, placements):
    """Resolve each part once. Keep structures and their occupants in the same tier."""
    keys = data['block_part_ids']
    indices = {k: i for i, k in enumerate(keys)}
    required = set(data['required'])
    fresh = {}
    rows = []
    for key, pose in placements:
        path = lib.lookup(key)
        package = path.split('.')[0]
        if key not in indices:
            indices[key] = fresh[key] = len(keys)
            keys.append(key)
            data['blocks'].append(path)
            required.add(package)
            if key in lib.paired:
                required.add(package+'_c')
        i = indices[key]
        if data['blocks'][i] != path or len(pose) != 4 or not all(map(math.isfinite, pose)):
            raise ValueError('Invalid building instance '+key)
        rows.append([i, 0, *pose])

    data['luminaires'].extend(lib.panels(fresh))
    for row in data['luminaires']:
        kit.validate_fixture(keys[row[0]],row[2:5],row[5:8],row[8:11])
    data['instances'].extend(rows)
    data['cuts'][-1] += len(rows)
    data['required'] = sorted(required)
    data['package_count'] = len(required)
    if (len(set(map(tuple, data['instances']))) != len(data['instances'])
            or data['cuts'][-1] != len(data['instances']) or len(keys) != len(indices)):
        raise ValueError('Doubled-up or uncounted instances')


def build(work, district=None):
    from ....unreal import import_meridian_paving, import_meridian_works
    root = work/'finished'
    original = (root/LAYOUT.name).read_bytes()
    parent = source().read_bytes()
    if (root/STAMP.name).read_text() != header(parent, original):
        raise ValueError('Stale base assembly')
    data = json.loads(original)
    towns=kit.projects()
    for town in towns:
        if problems:=town.validate():
            raise ValueError(('Unresolved building constraints',town.bid,problems[:5]))
    addresses = [t.bid for t in towns]
    if district is not None:
        addresses.extend(job['bid'] for job in district.jobs)
    if data.get('sections') != sorted(addresses) or 'works' in data:
        raise ValueError('Building site was not reserved before subdivisions')
    library = work/'meridian_works' if district is not None else kit.DEST
    import_meridian_works.validate(library)
    works = (library/kit.MANIFEST).read_bytes()
    doc=json.loads(works)
    placements=doc['placements']
    catalog=read(MASTER)
    city=City(catalog, [library.parent, KIT], stairs=True)
    floors,entries,walks=concourse.set_out(city.site,catalog,sections=addresses)
    jobs=[dict(block=t.bid,placements=[[k,v] for k,v in kit.layers(t)]) for t in towns]
    expected = list(jobs)
    if district is not None:
        expected.extend(dict(block=j['bid'],placements=j['placements']) for j in district.jobs)
        expected.sort(key=lambda j:j['block'])
    # Towers outside the street contracts follow the permanent station
    # entries. The collision-bearing bridge modules are always last.
    common = (*district.shared, *district.supports) if district is not None else ()
    if (expected!=doc.get('assemblies') or
            placements!=[*(q for a in expected for q in a['placements']),*entries,*common]):
        raise ValueError('Building inputs changed. Rebuild urban_blocks.kit')
    data['concourse_floors']=floors
    data['walks'].extend(walks)
    changes={701:night_market.RETIRE}
    if district is not None:
        changes.update(district.omitted)
    data['renewal']=renewal.load().retire(changes).document()
    stock(city.lib)
    attach(data, city.lib, placements)
    data['works'] = hashlib.sha256(works).hexdigest()
    data['architecture']=[dict(block=t.bid,instances=len(job['placements']),
                               **surveys.apply(data,t)) for t,job in zip(towns,jobs,strict=True)]
    if district is not None:
        district.integrate(data)
    final = work/'architecture'
    final.mkdir(exist_ok=True)
    raw = packed(data)
    (final/LAYOUT.name).write_bytes(raw)
    (final/STAMP.name).write_text(header(parent, raw))
    import_meridian_works.validate(library, layout=final/LAYOUT.name)
    import_meridian_paving.validate(work/'meridian_paving', final/LAYOUT.name)
    if data.get("fixture_refits"):
        from ....unreal import import_meridian_ground
        import_meridian_ground.validate(work/"meridian_quarter_ground", final/LAYOUT.name)
    if data.get("tower_refits"):
        from ....unreal import import_meridian_podia
        import_meridian_podia.validate(work/"meridian_podia", final/LAYOUT.name)
    return data


def install(work):
    final = work/'architecture'
    path = final/LAYOUT.name
    stamp = final/STAMP.name
    if stamp.read_text() != header(source().read_bytes(), path.read_bytes()):
        raise ValueError('Stale assembly')
    paving.DEST.mkdir(exist_ok=True)
    # Write new files before replacing any previous version, even when there
    # are hard links to previous asset snapshots.
    assets = [(f, paving.DEST/f.name) for f in sorted((work/'meridian_paving').iterdir())
              if f.suffix in {'.glb', '.json'}]
    library=work/'meridian_works'
    if library.is_dir():
        from ....unreal import import_meridian_works
        parts=import_meridian_works.validate(library, layout=path)
        for part in parts:
            for ext in ('.glb','_c.glb') if part['collision_triangles'] else ('.glb',):
                name=part['id']+ext
                assets.append((library/name,kit.DEST/name))
        assets.append((library/kit.MANIFEST, kit.DEST/kit.MANIFEST))
    from ....unreal import import_meridian_ground
    ground = work / "meridian_quarter_ground"
    if import_meridian_ground.validate(ground, path):
        # This paired kit lives outside loc_kit. Unfitted districts still
        # survey their original floors. Install only the pinned inventory.
        receipt = import_meridian_ground.receipt
        spec = receipt.read_receipt(ground / receipt.RECEIPT)
        relative = [Path(receipt.RECEIPT)]
        for folder, info in spec["manifests"].items():
            relative.append(Path(folder)/info["name"])
        for part in spec["parts"]:
            relative.extend(Path(part["kit"])/(part["id"]+suffix) for suffix in (".glb","_c.glb"))
        for name in relative:
            target = import_meridian_ground.SOURCE / name
            target.parent.mkdir(parents=True, exist_ok=True)
            assets.append((ground/name, target))
    plan = read(path)
    if plan.get("tower_refits"):
        from ....unreal import import_meridian_podia as podium
        from ..districts import podia
        from ..districts.crowns import frames
        removed = {row[0] for row in plan["renewal"]["rows"]}
        frames.check(plan, podia.surviving(podium.SOURCES, removed))
        towers = work / podium.SOURCE.name
        parts = podium.validate(towers, path)
        podium.SOURCE.mkdir(parents=True, exist_ok=True)
        assets.extend((towers/(p["id"]+suffix), podium.SOURCE/(p["id"]+suffix))
                      for p in parts for suffix in (".glb","_c.glb"))
        assets.append((towers/podium.MANIFEST, podium.SOURCE/podium.MANIFEST))
    for file, dest in [*assets, (path, LAYOUT), (stamp, STAMP)]:
        if dest.is_file() and dest.read_bytes() == file.read_bytes():
            continue
        temp = dest.with_suffix(dest.suffix+'.part')
        shutil.copyfile(file, temp)
        os.replace(temp, dest)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('work', type=Path)
    ap.add_argument('--publish', action='store_true')
    args = ap.parse_args()
    report = build(args.work)
    if args.publish:
        install(args.work)
    print(report['architecture'], report['cuts'], len(report['walks']), report['package_count'])
