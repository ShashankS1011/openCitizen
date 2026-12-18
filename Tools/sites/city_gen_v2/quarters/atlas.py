"""Portable block plan for reviewing the generator. No engine data or scripts loaded by the browser."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import shapely as s

from .survey import chunks, skyline
from .canopies import Fixture
from .publish import Library
from .reserve import Site
from .plan import Axis, Parcel


def metres(coordinates):
    return [round(float(x), 2) for p in coordinates for x in p[:2]]


def ring(poly):
    return metres(list(poly.exterior.coords)[:-1])


def mask(poly):
    # Repair leaves five slivers, each below 1.6 square metres. Keep the principal ring for picking.
    return ring(max(s.get_parts(poly), key=lambda g: g.area).simplify(.2)) if not poly.is_empty else []


def entrances(parcels, art, details):
    """Draw the actual shops of a passage, and both levels of its route.

    The envelope that kept its neighbours at a distance is not a building.
    Heights include equipment stacked above the footprint of each door.
    """
    paths, pieces = [], []
    heights = defaultdict(float)
    frontage = defaultdict(list)

    def base(q):
        return tuple(round(x, 2) for x in q.origin()[:2])

    for f in details:
        if f.kind in ('workshop', 'service', 'wing', 'climb'):
            frontage[f.address].append(f)
        if f.key in art:
            heights[base(f)] = max(heights[base(f)], f.z + art[f.key]['bounds_max'][2])

    def passage(block, points, typ):
        if len(points) > 1:
            paths.append([block, metres(points), typ])

    def part(p, block, kind):
        x, y, z, angle = p.origin()
        item = art.get(p.key)
        pose = Axis(x,y,angle)
        if kind == 'anchor' or not item:
            pieces.append([ring(p.shape),round(p.height, 1),2,[]])
            return
        west, south = item['bounds_min'][:2]
        east, north = item['bounds_max'][:2]
        height = max(item['bounds_max'][2], heights.get(base(p), 0.) - z)
        typ = 5 if kind in ('garden','hall') else 1
        if kind == 'climb':
            for sign in (-1,1):
                poly = pose.box(west, 1.9*sign, east, north*sign)
                pieces.append([ring(poly),round(height,1),1,[]])
        else:
            poly = pose.box(west,south,east,north)
            r = metres([pose.xy(v*.93,south+.46) for v in (west,east)]) if item.get('doors') else []
            pieces.append([ring(poly),round(height,1),typ,r])
        for route in item.get('routes', []):
            role = route['role']
            pts = [pose.xy(*v[:2]) for v in route['points']]
            if role == 'stairs':
                passage(block,pts,2)
            elif role == 'passage' or (role == 'arcade' and typ == 5):
                passage(block,pts,0)
            elif role not in ('alley','arcade'):
                passage(block,pts,3)

    for block, units in parcels.items():
        for p in units:
            if not p.route:
                part(p,block,p.kind)
                continue
            passage(block,[p.axis.xy(*xy) for xy in p.route],1)
            if not frontage[p.address]:
                raise ValueError(('Missing flanks',block,p.address))
            for f in frontage[p.address]:
                part(f,block,f.kind)
    return pieces,paths



def plan(city, catalogue, stock, fixtures):
    base = skyline(city.shells, catalogue)
    blocks = []
    added = defaultdict(list)
    hulls = []
    for row in stock:
        p = Parcel(**{**row, 'axis': Axis(**row['axis'])})
        added[p.block].append(p)
    for i, row in enumerate(city.blocks):
        block = row['block_id']
        parcels = added[block]
        poly = city.poly[i]
        inside = [int(n) for n in city.primary.query(poly) if poly.covers(city.primary.shapes[n].centroid)]
        blocks.append([block, row['district'], mask(poly), len(inside), len(parcels),
                       sum(p.through for p in parcels), round(sum(p.width*p.depth for p in parcels)),
                       round(poly.area)])
    for i, (k, r) in enumerate(city.shells):
        if base[i].is_empty:
            continue
        h = max(2., city.hi[i] - r[4])
        hulls.append([mask(base[i]), round(h, 1), 0])
    # Ground survey blocks are counted separately from station and waterfront addenda.
    for j, (k, r) in enumerate(city.other):
        if k.startswith(('sub_entrance', 'sub_vertical', 'cdi2_interior_underground', 'cdi3_elevated',
                         'urb_transit_hub', 'sm01_loft', 'wg01_arcade', 'th01_house', 'pp01_east_market')):
            idx = j + len(city.shells)
            hulls.append([ring(city.assets.shapes[idx]), round(max(1, city.hi[idx]-r[4]), 1), 4])
    detail = [Fixture(**{**row, 'axis': Axis(**row['axis'])}) for row in fixtures]
    lib = Library(city.city, stairs=any(p.kind == 'climb' for p in detail))
    new, trails = entrances(added, lib.arts, detail)
    hulls.extend(new)
    rail = [[metres(q['points']), q['deck_width_m'], 1] for q in chunks(city.world, 'rail_splines')]
    streets = [[metres([q['p0'], q['p1']]), q['width_m'], 0] for q in chunks(city.world, 'alleys')]
    parks = [metres(q['poly']) for key in ('parks', 'courtyards') for q in chunks(city.world, key)]
    return dict(blocks=blocks, hulls=hulls, trails=trails, paths=rail + streets, parks=parks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalogue', type=Path)
    parser.add_argument('layout', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--edition', default='01')
    args = parser.parse_args()
    source = Path(__file__).with_name('atlas.html')
    cat = json.loads(args.catalogue.read_bytes())
    data = plan(Site(cat), cat, json.loads(args.layout.read_bytes()),
                json.loads(args.layout.with_name('fixtures.json').read_bytes()))
    args.output.write_text(source.read_text().replace('@@EDITION@@', args.edition)
                           .replace('@@DATA@@', json.dumps(data, separators=(',', ':'))))
    print(args.output, len(data['blocks']), 'blocks,', len(data['hulls']), 'building hulls')


if __name__ == '__main__':
    main()
