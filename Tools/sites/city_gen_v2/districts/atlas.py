"""Write a portable city plan from the same site observations used in generation."""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import argparse
import json

import shapely as s

from ..quarters import renewal, reserve, survey
from .fabric import FORMS, compose


DISTRICTS={
    "east_foundry": ("East Foundry", "Ribbed iron, slag glass and hot light around cooler planted basins. Work yards have a public edge."),
    "capitol_civic": ("Capitol", "Long views to the council towers. Wide steps, pale stone, water and long shadows from thin shade fins."),
    "grand_starport": ("Starport", "Clear arrivals, windbreaks and tall freight gantries. Low, sheltered waiting areas face the berths."),
    "hillside_oldtown": ("Old Town", "Contour lanes and stepped courts. Shops spill onto short landings between retaining walls."),
    "maritime_harbor": ("Harbour", "Breaks in the building line reveal the bay. Moorings, repair slips and shaded walks share the water’s edge."),
    "midtown_residential": ("Midtown", "Street corners open into garden courts. Public stoops give way to quieter household galleries."),
    "neon_underworld": ("Afterdark", "Compressed passages open onto crowded pools of light. Small kitchens, roof music and wet stone."),
}


NOTES={
    113: ("Furnace hall", "Follow the hot gallery through the workshop, climb to the crane walk or leave from the low court toward the yard."),
    909: ("Kiln yard", "Keep the tall industrial group. Give the yard a sheltered pedestrian edge and carry its gutter downhill toward the quay."),
    112: ("The narrows", "Open one side to the water. Thread a long overlook between the two street approaches, with seating against the higher bank."),
    111: ("Cooling garden", "Let the horizon open up. Stepped beds, shallow water and a shaded listening place take priority over new construction."),
    701: ("Calyx", "Make the music room a passage between the street and the roof. Let its outer stairs overlook the square."),
    689: ("Late exchange", "Give the three existing doorways a shared night square. Maintain a clear view through the piers to the far stairs."),
    702: ("Dawn garden", "A quieter threshold on the far side of the music street, with a shaded walk and small sheltered places to sit."),
    703: ("Kitchen court", "Face small shops into the court. Leave an opening toward the garden and wrap the service lane around the rear."),
}


def strip(points):
    return [round(float(x),1) for p in points for x in p[:2]]


def footprint(shape):
    def rings(geom):
        if geom.is_empty:
            return
        if geom.geom_type == 'Polygon':
            yield geom.exterior
            yield from geom.interiors
        elif hasattr(geom, 'geoms'):
            for part in geom.geoms:
                yield from rings(part)
    def draw(ring):
        pts = [(round(10*x), round(10*y)) for x,y in ring.coords[:-1]]
        if len(set(pts)) < 3:
            return ''
        return 'M'+' '.join(f'{x},{y}' for x,y in pts)+'Z'
    return ''.join(draw(r) for r in rings(shape.simplify(.145)))


def diagram(axis, shapes):
    """Plan geometry in local decimetres. The survey remains full precision."""
    return dict(at=[axis.x,axis.y,axis.angle],
                layers={k:footprint(shapes[k]) for k in ('terraces','street','buildings',
                         'retained','gardens','water','service','furniture','drainage','shade','upper') if k in shapes})


def render(items, destination, census=None, districts=None):
    plan,views=compose(items)
    measurements={}
    if census:
        report=json.loads(census.read_bytes())
        if report['status']!='complete' or report['totals']['fail']:
            raise ValueError("A passing census is required for the generated plan")
        for row in report['blocks']:
            bid=row['bid']
            if not row['ok'] or bid in measurements or row['form']!=plan[bid]['form']:
                raise ValueError(f"Plan changed for lot {bid}")
            areas=row['areas']
            measurements[bid]=dict(**row['diagram'],cover=areas['buildings']/areas['plot'],
                used=areas['occupied']/areas['plot'],stairs=row['stairs'],wings=row['wings'],
                paths=row['routes'],gates=row['gates'],counters=row['counters'])
    tested=[]
    if districts:
        report=json.loads((districts/'routes.json').read_bytes())
        if not report['ok']:
            raise ValueError("Cannot link to a district that failed its collision audit")
        tested=[r['bid'] for r in report['blocks']]
    catalog=json.loads(renewal.CATALOGUE.read_bytes())
    site=reserve.Site(catalog)
    if measurements:
        from . import facilities, habitat
        from ..quarters.plan import Axis
        selection = {bid: rows for bid, rows in habitat.candidates().items() if rows}
        present = reserve.Site(catalog, renewal=renewal.load().retire(selection))
        occupied = facilities.Context(present, catalog)
        for bid, data in measurements.items():
            layers = occupied.layers(bid, Axis(*data['at']))
            data['layers'].update({key: footprint(shape) for key, shape in layers.items()})
            data['context'] = {key: round(shape.area) for key, shape in layers.items()}
    district={}
    lots=[]
    for b in items:
        k=b['bid']
        zone=b['zone']
        poly=site.poly[site.by_id[k]]
        district.setdefault(zone,[]).append(poly)
        lots.append(dict(id=k,zone=zone,p=[strip(list(g.exterior.coords)[:-1]) for g in s.get_parts(poly)],
                         a=round(b['area']),z=b['z'],trade=b['trade'],
                         doors=b['doors'],base=round(b['base']/b['area'],4),
                         rail=round(b['rail']/b['area'],4),g=b['entries'],
                         n=[j for j,d,w in b['adjacent']],steps=b['steps'],
                         xy=b['centre'],**plan[k]))
    old=[]
    for poly in s.simplify(survey.skyline(site.shells,catalog),.38):
        if poly.is_empty:
            continue
        old.append(strip(list(poly.exterior.coords)[:-1]))
    def lines(f):
        return list(survey.chunks(site.world,f))
    extent={k:[round(float(x),1) for x in s.total_bounds(v)] for k,v in district.items()}
    extent['all']=[round(float(x),1) for x in s.total_bounds(site.poly)]
    obj=dict(forms={k:asdict(v) for k,v in FORMS.items()},lots=lots,zones=DISTRICTS,
             measured=measurements, tested=tested,
             extent=extent,notes=NOTES,old=old,
             routes=[[v.a,v.start,v.b,v.end] for v in views],
             streets=[[*strip((q['p0'],q['p1'])),q['width_m'],int(q['is_bridge'])]
                      for q in lines('streets')],
             quays=[strip((q['p0'],q['p1'])) for q in lines('quay_walls')],
             trains=[strip(q['points']) for q in lines('rail_splines')])
    template=Path(__file__).with_name('atlas.html.in').read_text()
    destination.write_text(template.replace('@@DATA@@',json.dumps(obj,separators=(',',':'),allow_nan=False)))
    print(len(lots),'blocks,',len(views),'pairs,',destination.stat().st_size,'bytes')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('observations',type=Path)
    p.add_argument('html',type=Path)
    p.add_argument('--census',type=Path,help='Completed census with --footprints')
    p.add_argument('--districts',type=Path,help='Verified in-game district plan directory')
    args=p.parse_args()
    render(json.loads(args.observations.read_bytes()),args.html,args.census,args.districts)
