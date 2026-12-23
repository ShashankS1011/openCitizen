"""The surroundings of a block, measured before deciding what to build.

Group real terrace faces using the original streets, the waterfront, legacy
buildings, public stairs and the drainage field. A neighbour is *not* a
confirmed pedestrian link. A street must also have a traversable crossing.
"""
from __future__ import annotations

import json
from pathlib import Path

import shapely as s

from ..quarters import envelopes, renewal, reserve, survey, wards

# Sites with complete designs. The active nightlife block retains its
# aerostat tower, the foundry is organised around the existing station.
FIXED = {113: (), 701: (177,)}


def measured_catalogue(folders=(), *, files=None):
    """Resolve staged exports in collision replay order and keep the surveyed digests."""
    catalogue = json.loads(renewal.CATALOGUE.read_bytes())
    roots = tuple(Path(p).resolve() for p in folders)
    for root in roots:
        if not root.is_dir():
            raise FileNotFoundError(root)
    if roots:
        if files is None:
            files = survey.files(*roots)
        for key, path in files.items():
            if key in catalogue and any(path.is_relative_to(root) for root in roots):
                # Assets._profile still requires checked(meta). A changed
                # render source can never shrink its surveyed envelope.
                catalogue[key]["path"] = str(path)
    return catalogue


def city_data(selection=None, *, precise=True, folders=(), **kw):
    # Match Sources(folders) in collision replay, including the installed
    # Quarters overlay and the last explicit export of each host.
    roots = tuple(Path(p).resolve() for p in folders)
    files = survey.files(*roots)
    catalogue = measured_catalogue(roots, files=files)
    registry = renewal.load()
    active = {k: v for k, v in (selection or {}).items() if v}
    plan = registry.retire(active) if active else None
    site = reserve.Site(catalogue, renewal=plan, ground_files=files)
    return envelopes.Atlas(site, catalogue=catalogue, precise=precise, **kw)


def candidates():
    """An upper bound on the space available. Does not retire a single row."""
    registry = renewal.load()
    return {k: FIXED.get(k,registry.offers(k)) for k in registry.blocks}


def _top(lines):
    return s.STRtree([s.LineString([v['p0'][:2],v['p1'][:2]]) for v in lines])


def _circle(poly):
    """Diameter of a possible open gathering space, ignoring irregular tails."""
    if poly.is_empty:
        return 0.
    # GEOS 3.13 on the builder. Use one significant digit below a metre.
    return 2 * s.maximum_inscribed_circle(poly,tolerance=.32).length


def _near(tree, geom, distance):
    return sorted(map(int,tree.query(geom,predicate='dwithin',distance=distance)))


def _union(polygons):
    return s.union_all(list(polygons),grid_size=.002)


def envelope(site):
    """Projected ground-level building shapes. They do not include upper bridges."""
    catalog = json.loads(renewal.CATALOGUE.read_bytes())
    return s.STRtree(survey.skyline(site.shells,catalog))


def occupied(tree, plot):
    return _union(tree.geometries[tree.query(plot,predicate='intersects')]).intersection(plot)


def _d(x):
    return round(float(x),3)


def _xy(v):
    return [_d(x) for x in v[:2]]


class Survey:
    """Dimensioned site observations used by the plan and the spatial index."""
    def __init__(self, atlas):
        self.atlas=atlas
        site=self.site=atlas.site
        self.wards=wards.describe(site)
        self.lots=s.STRtree(site.poly)
        self.old=envelope(site)
        self.quays=_top(list(survey.chunks(site.world,'quay_walls')))
        self.roads=list(survey.chunks(site.world,'streets'))
        self.ways=_top(self.roads)
        self.hubs=s.STRtree([s.Point(*h['xy']) for h in site.city['hubs']])
        self.lanes=list(survey.chunks(site.world,'crosswalks'))
        self.zebra=s.STRtree([s.Point(*q['center'][:2]) for q in self.lanes])

    def observation(self,bid,baseline=None):
        site=self.site
        t=self.atlas.block(bid,envelopes.SITE)
        plot=t.plot
        b=int(bid)
        area=plot.area
        z=t.z
        faces=occupied(self.old,plot)
        base_area=occupied(baseline,plot).area if baseline is not None else faces.area
        # Measure the length of shared frontage. A diagonal neighbour can be
        # close at a corner but have very little effect on this street.
        adj=[]
        for j in _near(self.lots,plot,47.):
            other=int(site.blocks[j]['block_id'])
            if b==other:
                continue
            f=site.poly[j]
            width=plot.distance(f)
            frontage=plot.boundary.intersection(f.buffer(width+2.,quad_segs=3)).length
            if frontage>=12.:
                adj.append([other,_d(width),_d(frontage)])
        bays=plot.boundary.intersection(
            _union(self.quays.geometries[j].buffer(54.,quad_segs=3)
                   for j in _near(self.quays,plot,54.)))
        sea_id=int(self.quays.nearest(plot))
        quay=self.quays.geometries[sea_id]
        coast=quay.distance(plot)
        at=s.shortest_line(plot,quay)
        avenue=0.
        for j in _near(self.ways,plot,26.):
            road=self.roads[j]
            if not road.get('is_bridge') and min(abs(road[f][2]-z)for f in ('p0','p1'))<7.5:
                avenue=max(avenue,road['width_m'])
        raw=t.free(.08,4.3,inset=.65,clear=.15)
        tall=t.free(.08,30.,inset=.86,clear=.20)
        walk=t.reachable()
        hubdist=plot.distance(self.hubs.geometries[int(self.hubs.nearest(plot))])
        parts=sorted(s.get_parts(walk),key=lambda g:-g.area)
        main=parts[0] if parts else s.Polygon()
        entries=[]
        for p in t.entries:
            if p.seed is None:
                continue
            crossing=s.Point(p.toe).distance(self.zebra.geometries[self.zebra.nearest(s.Point(p.toe))])
            entries.append([p.index,*_xy(p.toe),_d(z-p.rise),_d(p.u),_d(p.v),
                            _d(crossing),int(main.covers(s.Point(p.seed)))])
        return dict(bid=b,zone=t.district,trade=self.wards[bid].trade,
                    area=_d(area),z=_d(z),centre=_xy(plot.centroid.coords[0]),
                    axis=_d(t.axes[0].angle),base=_d(base_area),fixed=_d(faces.area),
                    low=_d(raw.area),high=_d(tall.area),reach=_d(main.area),
                    diameter=_d(_circle(main)),steps=len(t.landings),doors=len(t.doors),
                    entries=entries,adjacent=sorted(adj),avenue=_d(avenue),hub=_d(hubdist),
                    shore=_d(coast),quay=_xy(at.coords[-1]),coast=_d(bays.length),
                    rail=_d(plot.intersection(_union(site.protected['rail'].overlap(plot))).area))


def study(output, ids=None):
    atlas=city_data(candidates())
    context=Survey(atlas)
    actual=envelope(city_data().site)
    items=sorted(atlas.site.by_id if ids is None else ids)
    out=[]
    for i,bid in enumerate(items):
        out.append(context.observation(bid,actual))
        if i%200==199:
            print('surveyed',i+1,flush=True)
    output.write_text(json.dumps(out,separators=(',',':'))+'\n')
    return out


if __name__=='__main__':
    import sys
    study(Path(sys.argv[1]),list(map(int,sys.argv[2:]))or None)

