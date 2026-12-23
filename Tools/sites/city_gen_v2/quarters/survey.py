"""Ground truth for the NEXT build, independent of its old parcel and lot reports.

Distances in metres. The gameplay coordinates are right-handed. Hosts on the immutable
base placement tape come first, then additions. Existing plots whose envelope changes
when a layer is turned off are protected in both states. Include *all* swept geometry
in placement clearance, including roofs, elevated lines and facade attachments.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math
import re
import struct

import numpy as np
import shapely as s

ROOT = Path(__file__).resolve().parents[4]
ASSETS = ROOT / 'SourceAssets/generated'
GEOMETRY = ROOT / 'Content/Data/World/meridian_next_geometry.json'
PLACES = ROOT / 'Content/Places'
SOURCE = ROOT / 'Source/SpaceGame/Private'
LAYERS = ('winter_garden', 'arcades', 'tern_house', 'homes', 'shops', 'streets', 'concord',
          'finishes', 'civic', 'archive', 'starling_post', 'saffron', 'capital_quay', 'viaduct',
          'harbour', 'galleries', 'reading')


def source(layer=None):
    return PLACES / ('meridian_next_' + (layer + '_v1' if layer else 'v2') + '.json')


def load(layer=None):
    return json.loads(source(layer).read_bytes())


def _galleries(parts, anchors):
    """Mirror SpaceMeridianGalleries::Apply on existing rows, before aliases."""
    bed = None
    for anchor in anchors:
        i = anchor['host']
        key, row = parts[i]
        if not (key == anchor['part'] or (i == 17 and key == 'th01_pier')) or row[2:] != anchor['before']:
            raise ValueError(f"Changed Galleries host {i} for {key}")
        if target := anchor['after']:
            parts[i] = key, row[:2] + target
            if i == 20633:
                bed = row[2:], target
    if not bed:
        raise ValueError("Missing Galleries west planting bed")
    # The olive trim is appended by Finishes, so there is no fixed host index.
    before, after = bed
    for i, (key, row) in enumerate(parts):
        if key == 'mf01_olive' and row[2:6] == before and row[6:] in ([], [0., 0., 1.]):
            parts[i] = key, row[:2] + after


def instances(city):
    ids = city['block_part_ids']
    base = [(ids[r[0]], r) for r in city['instances']]
    parts = list(base)
    for layer in LAYERS:
        data = load(layer)
        names = data['block_part_ids']
        if layer == 'concord':
            names = ids + names
        hosts = {}
        if layer in ('winter_garden', 'arcades', 'tern_house', 'homes', 'shops'):
            for tab in ('facades', 'hotels', 'arcades', 'homes', 'shops'):
                for j, el in enumerate(data.get(tab, ())):
                    hosts[el.get('entry', j)] = el['host']
            if 'tile' in data:
                hosts[data['tile']['entry']] = data['tile']['host']
        if layer == 'galleries':
            _galleries(parts, data['survey'])
        if layer == 'streets':
            for el in data['streets']:
                i = el['host']
                k, r = parts[i]
                parts[i] = k, r[:2] + el['after']
        for j, r in enumerate(data['instances']):
            if 'scales' in data or 'slopes' in data:
                r = r[:6] + [data['slopes'][j] if 'slopes' in data else 0, 0,
                              data['scales'][j] if 'scales' in data else 1]
            if j in hosts:
                parts[hosts[j]] = names[r[0]], r
            else:
                parts.append((names[r[0]], r))
    aliases = dict(meridian_next_olive_crown='cy01_olive', meridian_next_linden='cy01_linden',
                   mkst_tall_civic_streetlamp_7m='ft01_boulevard_lamp',
                   mkf_street_lamp_arch_4m='ft01_arch_lamp', sl01_lamp='ft01_promenade_lamp',
                   sl01_signal='ft01_signal_lamp')
    for old, new, x, y in re.findall(r'\{TEXT\("(\w+)"\), TEXT\("(\w+)"\), ([-.0-9]+), ([-.0-9]+),',
                                     (SOURCE / 'SpaceMeridianSkyline.h').read_text()):
        # Skyline sockets name the source address. Preserve the fitted row
        # below, including its new offset and scale, when substituting art.
        i = next(i for i, (k, r) in enumerate(base)
                 if old in k and k == parts[i][0] and abs(r[2] - float(x)) + abs(r[3] - float(y)) < .01)
        parts[i] = f'mn35_{new}_tower', parts[i][1]
    scenic = city['high_line']['scenic']
    for key, pos in (('stairs', scenic['departures'][0][0]), ('market', scenic['departures'][1][0]),
                     ('arcade', scenic['origin'])):
        parts.append((scenic[key].split('.SM_')[-1], [0, 0, *pos, 0][:6]))
    for u, k in ((-1, 'rv01_tide'), (1, 'rv01_sky')):
        a = math.pi / 10
        parts.append((k, [0, 0, 32.32 + u*(22 + 39*math.cos(a) + 4.5*math.sin(a)),
                          315.28 + 39*math.sin(a) - 4.5*math.cos(a), 21, u*18]))
    active = [(aliases.get(k, k), r) for k, r in parts]
    alternatives = [b for i, b in enumerate(base) if active[i] != b and i >= city['counts']['procedural_ground_chunks']]
    return active, alternatives


def files(*overrides):
    paths = {}
    for folder in (ASSETS/'loc_kit', ASSETS/'cities/arden_meridian',
                   *sorted(ASSETS.glob('meridian*')), *overrides):
        if not folder.is_dir():
            continue
        for pat in ('*/*.glb', '*.glb'):
            paths.update((p.stem, p) for p in sorted(folder.glob(pat)))
    return paths


@lru_cache(maxsize=None)
def extent(path):
    """Maximum conservative shell box, including foundations and roof mechanicals."""
    with path.open('rb') as fp:
        magic, version, _, length, kind = struct.unpack('<4sIII4s', fp.read(20))
        assert (magic, version, kind) == (b'glTF', 2, b'JSON'), path
        d = json.loads(fp.read(length))
    assert len(d['nodes']) == 1 and set(d['nodes'][0]) <= {'mesh', 'name', 'extras'}, path
    acc = [d['accessors'][p['attributes']['POSITION']] for p in d['meshes'][0]['primitives']]
    lo = np.min([a['min'] for a in acc], 0)
    hi = np.max([a['max'] for a in acc], 0)
    return [lo[0], -hi[2], lo[1], hi[0], -lo[2], hi[1]]


def obbs(rows, extents):
    """Project full 3D envelopes onto each asset's local ground frame, then rotate."""
    lo, hi = np.split(np.asarray([extents[k] for k, _ in rows], dtype=float), 2, axis=1)
    xyz = np.asarray([r[2:5] for _, r in rows])
    yaw = np.radians([r[5] for _, r in rows])
    scl = np.array([r[8] if len(r) > 8 else 1 for _, r in rows], float)
    lo *= scl[:, None]
    hi *= scl[:, None]
    for ax, ay, index in ((1, 2, 7), (2, 0, 6)):
        tilt = np.radians([r[index] if len(r) > index else 0 for _, r in rows])
        if tilt.any():
            c, u = np.cos(tilt), np.sin(tilt)
            for i, j, a, b in ((ax, ay, c, -u), (ay, ax, c, u)):
                m = lo[:, i]*a
                n = hi[:, i]*a
                p = lo[:, j]*b
                q = hi[:, j]*b
                out = np.minimum(m, n) + np.minimum(p, q), np.maximum(m, n) + np.maximum(p, q)
                if i == ax:
                    first = out
                else:
                    lo[:, ay], hi[:, ay] = out
                    lo[:, ax], hi[:, ax] = first
    x = np.column_stack([lo[:, 0], hi[:, 0], hi[:, 0], lo[:, 0]])
    y = np.column_stack([lo[:, 1], lo[:, 1], hi[:, 1], hi[:, 1]])
    c, u = np.cos(yaw[:, None]), np.sin(yaw[:, None])
    rings = np.stack([x*c - y*u + xyz[:, :1], x*u + y*c + xyz[:, 1:2]], axis=2)
    return s.polygons(rings), xyz[:, 2] + lo[:, 2], xyz[:, 2] + hi[:, 2]


def chunks(world, key):
    for chunk in world['chunks']:
        yield from chunk.get(key, ())


def terraces(world):
    blocks = sorted(chunks(world, 'terraces'), key=lambda b: b['block_id'])
    assert len(set(b['block_id'] for b in blocks)) == len(blocks)
    poly = np.asarray([s.Polygon(b['poly']) for b in blocks])
    if not s.is_valid(poly).all():
        poly = s.buffer(poly, 0)
    return blocks, poly


def occupancy(plots, buildings):
    """Union of oriented building envelopes intersecting each plot. Excludes street props."""
    tree = s.STRtree(buildings)
    occupied = np.zeros(len(plots))
    for i, block in enumerate(plots):
        candidates = tree.query(block, predicate='intersects')
        if candidates.size:
            occupied[i] = block.intersection(s.union_all(buildings[candidates])).area
    return occupied


def report(blocks, poly, used):
    districts = np.array([b['district'] for b in blocks])
    area = s.area(poly)
    result = {}
    for name in ['All', *sorted(set(districts))]:
        mask = districts == name if name != 'All' else area > 0
        a = area[mask]
        b = used[mask]
        result[str(name)] = dict(blocks=int(len(b)), total_m2=round(float(a.sum())),
                                 envelope_m2=round(float(b.sum())), coverage=round(float(b.sum()/a.sum()), 4),
                                 median=round(float(np.median(b/a)), 4), under20=int((b/a < .2).sum()),
                                 under30=int((b/a < .3).sum()), empty=int((b < .1).sum()))
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jobs():
    city = load()
    parts, fallback = instances(city)
    start = city['counts']['procedural_ground_chunks']
    shells = {k for k, _ in parts[start:start + city['stage3_buildings_alleys_report']['total_buildings']]}
    keys = {k for k, _ in parts + fallback if not k.startswith('meridian_next_chunk_')}
    reg = files()
    return {k: dict(path=str(reg[k].relative_to(ROOT)), shell=k in shells) for k in sorted(keys)}


def skyline(rows, catalogue, height='1.75'):
    out = []
    for k, r in rows:
        points = catalogue[k].get(height)
        if not points:
            out.append(s.Polygon())
            continue
        a = math.radians(r[5])
        c, u = math.cos(a), math.sin(a)
        scale = r[8] if len(r) > 8 else 1.
        out.append(s.Polygon(np.array(points) @ np.array([[c, u], [-u, c]]) * scale + r[2:4]))
    return np.array(out)


def build_site(catalogue, *, include_ground=False, renewal=None):
    city = load()
    ground = json.loads(GEOMETRY.read_bytes())
    parts, fallback = instances(city)
    start = city['counts']['procedural_ground_chunks']
    end = start + city['stage3_buildings_alleys_report']['total_buildings']
    # Validate on the full placement before filtering any street edits.
    # Empty slots never contribute to the active shell or fixture indices.
    if renewal is not None:
        for i in renewal.checked(city, parts):
            parts[i] = parts[i][0], []
    # The old library is withdrawn with the through-road. The numbered host still
    # occupies a slot. Keep it reserved in case a previous dressing is enabled.
    shells = [p for p in parts[start:end] if len(p[1]) >= 6]
    other = [p for p in parts[end:] + fallback if len(p[1]) >= 6]
    assert all(not k.startswith('meridian_next_chunk_') for k, _ in shells + other)
    layout = city, ground, shells, other
    return (*layout, parts[:start]) if include_ground else layout

