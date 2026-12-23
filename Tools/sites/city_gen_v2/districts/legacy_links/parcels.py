"""Rebuild the accessible exterior around retained plots. No asset placement."""

from collections import defaultdict
from . import tower_steps
from functools import lru_cache
import json
from pathlib import Path
import zlib

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import fixture_refits, habitat
from Tools.sites.city_gen_v2.districts._walk_scene import rotation
from Tools.sites.city_gen_v2.quarters import canopies, existing, plan, public_space, renewal, survey
from Tools.sites.city_gen_v2.quarters.envelopes import _offset, _polygon, _union, _R


def _read(work, name, constructor):
    by = defaultdict(list)
    for row in json.loads((Path(work) / name).read_bytes()):
        by[row['block']].append(constructor(**dict(row, axis=plan.Axis(**row['axis']))))
    return by


class _Index:
    def __init__(self, shapes, low, high):
        self.tree = s.STRtree(shapes)
        self.low = np.asarray(low)
        self.high = np.asarray(high)

    def nearby(self, area, low, high):
        ids = self.tree.query(area, predicate='intersects')
        return ids[(self.low[ids] <= high) & (self.high[ids] >= low)]

    def cut(self, parcel, bottom, top):
        region = parcel._window.zone
        ids = self.nearby(region, parcel.z+bottom, parcel.z+top)
        return _polygon(parcel.local(_union(self.tree.geometries[ids]).intersection(region))) if len(ids) else s.Polygon()


class _Kits(_Index):
    def __init__(self, data, folders, atlas):
        files = self.files = survey.files(*folders)
        keys = data['block_part_ids']
        self.rows = [(keys[r[0]], r) for r in data['instances'] if not keys[r[0]].startswith('mp45_')]
        self.rows.extend((k, [0,0,*new]) for _,k,_,new in data.get('span_refits', ()) if new)
        if data.get('fixture_refits'):
            poses = fixture_refits.corrections(survey.instances(atlas.site.city)[0], data['fixture_refits'])
            self.rows.extend((key, row) for key, row in poses.values() if len(row) >= 6)
        boxes = {}
        for key in sorted({k for k, _ in self.rows}):
            paths = [files[k] for k in (key, key+'_c') if k in files]
            if not paths:
                raise FileNotFoundError(key)
            bounds = np.asarray([survey.extent(p) for p in paths])
            boxes[key] = np.r_[bounds[:, :3].min(0), bounds[:, 3:].max(0)]
        super().__init__(*survey.obbs(self.rows, boxes))
        self.wide = np.asarray([k.startswith('ub49_') and area > 350
                                for (k, _), area in zip(self.rows, s.area(self.tree.geometries), strict=True)])
        self._faces = lru_cache(8)(self._bounds)

    def _bounds(self, index):
        key, row = self.rows[index]
        matrix = rotation(row) * (row[8] if len(row) == 9 else 1.)
        meshes = (tri @ matrix + row[2:5] for name in (key, key+'_c') if name in self.files
                  for tri in existing.meshes(self.files[name]))
        faces = np.concatenate(list(meshes))
        return faces.min(1), faces.max(1)

    def cut(self, parcel, bottom, top):
        # A long grouped Works mesh is not a wall. Use the individual faces
        # of any such batch touching this lot, rounded conservatively outward.
        region = parcel._window.zone
        lo, hi = parcel.z + bottom, parcel.z + top
        ids = self.nearby(region, lo, hi)
        shapes = list(self.tree.geometries[ids[~self.wide[ids]]])
        x, y, u, v = region.bounds
        for index in ids[self.wide[ids]]:
            minimum, maximum = self._faces(int(index))
            keep = ((minimum <= [u,v,hi]) & (maximum >= [x,y,lo])).all(axis=1)
            if keep.any():
                extent = np.c_[np.floor(minimum[keep,:2]*2.5), np.ceil(maximum[keep,:2]*2.5)]
                bands = np.unique(extent, axis=0)/2.5
                shapes.extend(s.box(*(bands[:,:2]-.001).T, *(bands[:,2:]+.001).T))
        return _polygon(parcel.local(_union(shapes).intersection(region))) if shapes else s.Polygon()


def _occupied(lines, width):
    shapes, low, high = [], [], []
    for p in lines:
        pts = np.asarray(p)
        shape = s.LineString(pts[:, :2]) if len(pts)>1 else s.Point(pts[0,:2])
        shapes.append(shape.buffer(width, quad_segs=4))
        low.append(pts[:,2].min()-.23)
        high.append(pts[:,2].max()+2.45)
    return _Index(shapes, low, high)


def _packed(region):
    return zlib.compress(region.wkb, level=1)


def unpack(item):
    q = dict(item)
    for key in ('reach', 'above', 'bases', 'bare'):
        if key in q:
            q[key] = s.from_wkb(zlib.decompress(q[key]))
    return q


def packets(work, data, folders, bids=None, *, hints=True, towers=(), stairs=()):
    """Reduce the design atlas to small per-terrace packets before opening collision meshes."""
    reserved = set(data['sections'])
    candidates = {r[0] for r in data['wards']} - reserved
    wanted = candidates if bids is None else set(bids)
    if not wanted <= candidates:
        raise ValueError(('Only retained terraces may receive new ground walks', sorted(wanted-candidates)))
    active = {b: tuple(ids) for b,*ids in data['renewal']['groups']}
    atlas = habitat.city_data(active, folders=folders)
    plots = _read(work, 'plots.json', plan.Parcel)
    props = _read(work, 'fixtures.json', canopies.Fixture)
    paving = public_space.TerracePlan(atlas.site, json.loads(renewal.CATALOGUE.read_bytes()), plots, props)
    works = _Kits(data, folders, atlas)
    towers = tuple(h for h in towers if h.bid in wanted)
    fits = tower_steps.Fits(atlas, works.files, towers)
    halls = defaultdict(list)
    for host in towers:
        halls[host.bid].append(host)
    flights = tower_steps.supplied(stairs)
    slots = (slot for p in data.get('activity', {}).get('places', ()) for slot in p['slots'])
    staff = _occupied(([s['point'], s.get('approach', s['point'])] for s in slots), .86)
    if hints:
        sweeps = _occupied((np.asarray(r[2:]).reshape(-1,3) for r in data['walks']), 1.08)
    result = []
    for bid in sorted(wanted):
        t = atlas.block(bid)
        item = dict(bid=bid, z=t.z, axis=t.axis, gates=[], doors=[])
        result.append(item)
        arriving = flights.get(bid,{})
        if not t.landings and not arriving:
            continue
        public = paving.concrete(t.index)
        gardens = t.local(_union([p for k,p in public.sections.items()
                                  if k in ('calendar','neighbourhood','gardens','squares','platforms','plantings')]))
        plots_here = t.local(_union([p.shape for p in plots[bid]]))
        people = staff.cut(t, .06, 4.4)
        solid = _union([works.cut(t, .17, 2.32), plots_here, gardens, people])
        walls = _offset(solid, _R)
        room, fixed = fits.floor(t)
        walk = _polygon(room.difference(walls))
        entries = fits.entries(t,walk,fixed.union(walls),arriving)
        if not entries and not arriving:
            continue
        tips = [t.local(s.Point(p[-1,:2])).coords[0] for p in arriving.values()]
        seeds = s.points([p.seed for p in entries] + tips)
        floor = _polygon(_union([p for p in s.get_parts(walk) if s.contains(p, seeds).any()]))
        item.update(reach=_packed(floor), gates=entries, doors=t.doors)
        if bid in halls:
            item['outlets'] = list(tower_steps.aprons(halls[bid]))
        if arriving:
            item['flights'] = arriving
        if not hints:
            continue
        stairs = _union([p.approach.buffer(.5*p.width+.22) for p in t.landings])
        aisles = t.local(_union([p.path for p in plots[bid]]))
        busy = _union([works.cut(t,.06,4.4), sweeps.cut(t,.06,4.4), people, gardens, stairs, aisles, plots_here])
        free = _polygon(t.free(.06,4.4,inset=.45,clear=.12).difference(_offset(busy,.12)))
        bare = _polygon(free.intersection(t.local(public.unplaced)).intersection(floor))
        bases = _polygon(free.difference(t.local(public.circuit).buffer(.12,quad_segs=2)))
        overhead = _union([works.cut(t,3.31,4.4), sweeps.cut(t,3.31,4.4), gardens, people])
        above = _polygon(t.free(3.31,4.4,inset=.32,clear=.15).difference(_offset(overhead,.15)))
        item.update(bare=_packed(bare), bases=_packed(bases), above=_packed(above))
    works._faces.cache_clear()
    return result
