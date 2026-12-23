"""Building, movement and light constraints for public ground in Meridian."""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import shapely as s

from ..quarters import apron_overlays, wards
from ..quarters.plan import Axis
from .habitat import city_data


@dataclass(frozen=True)
class Site:
    bid:int
    axis:Axis
    district:str
    z:float
    plot:object
    surface:object
    ground:object
    walk:object
    flat_walk:object
    entries:tuple
    doors:tuple
    landings:tuple
    masks:dict
    free:object
    blocked:dict
    climate:wards.Quarter
    raised:object=None
    public_exits:tuple|None=None
    station_links:tuple=()

    def space(self, height):
        """Safe, load-bearing shape after reservations for a given height."""
        return self.blocked[next(h for h in sorted(self.blocked) if h>=height)]

    def xyz(self,x,y,h):
        return (*self.axis.xy(x,y),self.z+h)

    def point(self,position):
        return self.axis.local_geometry(s.Point(position[:2])).coords[0]

    @cached_property
    def main(self):
        candidates=[(-p.area,i,p) for i,p in enumerate(s.get_parts(self.walk))
                    if any(p.covers(s.Point(e.seed)) for e in self.entries)]
        return min(candidates)[-1] if candidates else s.Polygon()

    @cached_property
    def entries_used(self):
        return {e.index:e for e in self.entries if self.main.covers(s.Point(e.seed))}

    @cached_property
    def keep_clear(self):
        return s.union_all([*(
            self.masks[k] for k in ('stair','door_route','door_step','interaction','hall_gate')
            if k in self.masks),*(p.approach.buffer(.5*p.width+.19) for p in self.landings)])


def measure(t,climate):
    from .formation import LIFT
    from .station_exits import register
    site={k:getattr(t,k) for k in (
        'surface','plot','axis','landings','entries','doors','z','walk','flat_walk',
        'ground','bid','district')}
    heights={h:t.free(.055,h,inset=.35,clear=.09) for h in (1.35,3.95,7.,11.4,17.,35.)}
    result=Site(**site,climate=climate,blocked=heights,
                masks=t.masks(.07,3.8,clear=.12),
                raised=t.paving_at(LIFT-.012),
                free=t.free(.08,4.2,inset=.45,clear=.12))
    return register(t,result)


def observe(renewed,ids,*,added=None):
    """Apply only these exact regrades, to be cast with the design."""
    atlas=city_data(renewed)
    repairs=apron_overlays.survey(atlas,list(ids))
    atlas=atlas.with_regraded(apron_overlays.schedule(repairs))
    if added:
        atlas=added(atlas)
    style=wards.describe(atlas.site)
    return {k:measure(atlas.block(k),style[k]) for k in ids},repairs
