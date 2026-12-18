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
    def __init__(self,ids,renewed,*,stairs=True):
        self.ids=tuple(sorted(ids))
        self.omitted={i:tuple(renewed[i]) for i in self.ids if renewed.get(i)}
        orig=city_data()
        self.loaded=city_data(self.omitted) if self.omitted else orig
        self.repairs=defaultdict(list)
        if stairs:
            corrections=apron_overlays.survey(self.loaded,self.ids)
            self.loaded=self.loaded.with_regraded(apron_overlays.schedule(corrections))
            for r in corrections:
                self.repairs[r.bid].append(r)
        self.styles=wards.describe(self.loaded.site)
        catalog=json.loads(renewal.CATALOGUE.read_bytes())
        self.actual=s.STRtree(survey.skyline(orig.site.shells,catalog))
        self.retain=s.STRtree(survey.skyline(self.loaded.site.shells,catalog))

    def parcel(self,bid):
        t=self.loaded.block(bid)
        def shadow(tree):
            g=t.site_plot
            group=tree.query(g,predicate='intersects')
            return t.local(s.union_all(tree.geometries[group],grid_size=.002).intersection(g))
        return Parcel(measure(t,self.styles[bid]),
                      t.free(4.31,6.82,inset=.27,clear=.13),
                      t.free(4.31,13.1,inset=.28,clear=.13),
                      t.free(.064,5.4,inset=.26,clear=.08),
                      shadow(self.actual),shadow(self.retain),
                      self.omitted.get(bid,()),tuple(self.repairs[bid]))
