"""Boundary of a project, in local coordinates of its structural grid."""
from __future__ import annotations

import json
from pathlib import Path
import shapely as s

from ..quarters.network import Access, links
from .plans import clean, contour


def field(site,bid,origin):
    i=site.by_id[bid]
    base=Access(site,i,links(site.world)[bid])
    skin=base.surface.intersection(site.poly[i])
    masks=site.overhead.shapes(site,i,2.31,min_z=.15)
    # The 2D outlines miss the coping of a raised lane and all the rail
    # sections which are part of the same static mesh as the terrace.
    edge=base.grade.obstacles.buffer(.003,quad_segs=3)
    return clean(origin.local_geometry(skin.difference(s.union_all(masks)).difference(edge)))


def save(project,shape):
    source=Path(__file__).with_name('terrace%d.json'%project.bid)
    doc=dict(block=project.bid,frame=[project.basis.x,project.basis.y,project.basis.angle],
             top=project.ground,surface=s.geometry.mapping(clean(shape)))
    source.write_text(json.dumps(doc,separators=(',',':'))+'\n')


def measured(project):
    path=Path(__file__).with_name('terrace%d.json'%project.bid)
    data=json.loads(path.read_text())
    if data['block']!=project.bid or data['frame']!=[project.basis.x,project.basis.y,project.basis.angle] or data['top']!=project.ground:
        raise ValueError('Block datum changed. Survey again.')
    return clean(s.geometry.shape(data['surface']))

