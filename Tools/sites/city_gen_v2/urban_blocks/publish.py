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
    for family in ('corners', 'foundry', 'merchants', 'tenants', 'works'):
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
        _, _, x, y, z, a, b, c, u, v, w, *_ = row
        if ((b*w-c*v)**2+(c*u-a*w)**2+(a*v-b*u)**2 < .2 or x*x+y*y+z*z > 20000):
            raise ValueError('Local fixture outside the engine envelope '+keys[row[0]])
    data['instances'].extend(rows)
    data['cuts'][-1] += len(rows)
    data['required'] = sorted(required)
    data['package_count'] = len(required)
    if (len(set(map(tuple, data['instances']))) != len(data['instances'])
            or data['cuts'][-1] != len(data['instances']) or len(keys) != len(indices)):
        raise ValueError('Doubled-up or uncounted instances')


def build(work):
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
    if data.get('sections') != [t.bid for t in towns] or 'works' in data:
        raise ValueError('Building site was not reserved before subdivisions')
    import_meridian_works.validate()
    works = (kit.DEST/kit.MANIFEST).read_bytes()
    doc=json.loads(works)
    placements=doc['placements']
    catalog=read(MASTER)
    city=City(catalog,stairs=True)
    floors,entries,walks=concourse.set_out(city.site,catalog)
    jobs=[dict(block=t.bid,placements=[[k,v] for k,v in kit.layers(t)]) for t in towns]
    if (jobs!=doc.get('assemblies') or
            placements!=[*(q for a in jobs for q in a['placements']),*entries]):
        raise ValueError('Building inputs changed. Rebuild urban_blocks.kit')
    data['concourse_floors']=floors
    data['walks'].extend(walks)
    data['renewal']=renewal.load().retire({701:night_market.RETIRE}).document()
    stock(city.lib)
    attach(data, city.lib, placements)
    data['works'] = hashlib.sha256(works).hexdigest()
    data['architecture']=[dict(block=t.bid,instances=len(job['placements']),
                               **surveys.apply(data,t)) for t,job in zip(towns,jobs,strict=True)]
    final = work/'architecture'
    final.mkdir(exist_ok=True)
    raw = packed(data)
    (final/LAYOUT.name).write_bytes(raw)
    (final/STAMP.name).write_text(header(parent, raw))
    import_meridian_works.validate(layout=final/LAYOUT.name)
    import_meridian_paving.validate(work/'meridian_paving', final/LAYOUT.name)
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
    for file, dest in [*((f, paving.DEST/f.name) for f in sorted((work/'meridian_paving').iterdir())
                         if f.suffix in {'.glb', '.json'}), (path, LAYOUT), (stamp, STAMP)]:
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
