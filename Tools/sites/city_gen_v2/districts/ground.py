"""Evidence for a buildable street frontage in the existing city.

World XYZ in metres. Keep the street entrance, building access and loading
volumes in the block's dominant local frame. Include a second plan through
the first storey, so a gallery can cross a public footpath without giving
permission to put a column on it.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from collections import defaultdict
from pathlib import Path
import json

import shapely as s

from ..quarters import apron_overlays, renewal, survey, wards
from .sites import Site,measure
from .habitat import city_data


@dataclass(frozen=True)
class Parcel:
    site:Site
    overhead:object
    upper:object
    loose:object
    base:object
    keep:object
    removed:tuple
    repairs:tuple
    door_steps:tuple=()
    sources:tuple=()
    quays:tuple=()
    concourse:tuple=()

    @property
    def block(self):
        return self.site.bid

    @cached_property
    def footprint(self):
        return self.keep.area/self.site.plot.area

    @cached_property
    def old(self):
        return self.base.area/self.site.plot.area

    @property
    def restored(self):
        return [r for r in self.repairs if r.flight]


class Lots:
    sources=()

    def __init__(self,ids,renewed,*,stairs=True,folders=()):
        self.sources=tuple(Path(p).resolve() for p in folders)
        self.ids=tuple(sorted(ids))
        self.omitted={i:tuple(renewed[i]) for i in self.ids if renewed.get(i)}
        orig=city_data(folders=folders)
        self.loaded=city_data(self.omitted,folders=folders) if self.omitted else orig
        self.repairs=defaultdict(list)
        if stairs:
            corrections=apron_overlays.survey(self.loaded,self.ids)
            self.loaded=self.loaded.with_regraded(apron_overlays.schedule(corrections))
            for r in corrections:
                self.repairs[r.bid].append(r)
        self.styles=wards.describe(self.loaded.site)
        catalog=json.loads(renewal.CATALOGUE.read_bytes())
        # Project the same surveyed hall portals used by the shared group
        # 13 walks. Those do not belong to an individual shop or gate.
        from ..urban_blocks import concourse
        self.halls = {}
        if set(self.ids).intersection(concourse.HALLS):
            for hall, _, axis, _, _ in concourse.survey(orig.site,catalog):
                self.halls[hall.block] = (axis, hall.steps)
        self.actual=s.STRtree(survey.skyline(orig.site.shells,catalog))
        self.retain=s.STRtree(survey.skyline(self.loaded.site.shells,catalog))

    def parcel(self,bid):
        t=self.loaded.block(bid)
        def shadow(tree):
            # The builders snap to a 2 mm grid in the block's own frame.
            # A world-space snap shifts the wall used to seat a whole row.
            group=sorted(tree.query(t.site_plot,predicate='intersects'))
            local=[t.local(tree.geometries[j]) for j in group]
            return s.union_all(local,grid_size=.002).intersection(t.plot)
        from .door_steps import propose
        from .quaysides import assess
        site=measure(t,self.styles[bid])
        return Parcel(site,
                      t.free(4.31,6.82,inset=.27,clear=.13),
                      t.free(4.31,13.1,inset=.28,clear=.13),
                      t.free(.064,5.4,inset=.26,clear=.08),
                      shadow(self.actual),shadow(self.retain),
                      self.omitted.get(bid,()),tuple(self.repairs[bid]),propose(t,site),self.sources,
                      tuple(assess(t)),self.halls.get(bid,()))
