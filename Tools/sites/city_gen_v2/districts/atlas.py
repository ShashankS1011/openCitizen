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


def render(items, destination):
    plan,views=compose(items)
    catalog=json.loads(renewal.CATALOGUE.read_bytes())
    site=reserve.Site(catalog)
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
    args=p.parse_args()
    render(json.loads(args.observations.read_bytes()),args.html)
