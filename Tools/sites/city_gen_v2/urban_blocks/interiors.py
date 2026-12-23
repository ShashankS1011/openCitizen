"""Passage and door contracts supplied by the actual building kits."""
from __future__ import annotations

import shapely as s

from ..nightlane.catalogue import UNITS
from .plans import clean, union
from .sections import catalogue
from ..trades import FITTED as TENANTS


def rooms(town,level):
    """Local routes in metres, measured to the end of clear counter space."""
    for item in town.homes:
        if item.level!=level:
            continue
        a=item.axis
        if item.role=='court':
            for route in catalogue()[item.key]['routes']:
                pts=[a.xy(x,y) for x,y,_ in route['points']]
                yield item,route['role'],route['width_m'],pts
        elif item.role=='booth':
            units=TENANTS if item.key.startswith('tn50_') else UNITS
            _,_,x,width,depth=units[item.key[5:]]
            if x is not None:
                yield item,'booth',width,[a.xy(x,-.18),a.xy(x,depth)]


def carving(town,level):
    # The corridor width belongs to its own building. Don't use a buffer
    # around a gate to authorise a shortcut into a neighbouring solid wall.
    windows=[]
    for item,role,width,path in rooms(town,level):
        # On an oblique frontage, rounding both the wall and door to the
        # millimetre grid independently can leave a paper-thin triangle
        # across the entrance. Extend the mouth through that plane only.
        if role=='booth':
            path=[item.axis.subframe(0.,-.003).xy(
                item.axis.local_geometry(s.Point(path[0])).x,-.18),*path[1:]]
        passage=s.LineString(path)
        windows.append(passage.buffer(width*.5,cap_style='flat',join_style='mitre'))
    return union(windows)


def arcade_posts(town, level):
    """Keep the four bearings of a public passage clear of door approaches."""
    for j,frame,span,gap,_ in town.entries:
        if j==level:
            for side in (-1,1):
                for end in (-1,1):
                    post=frame.subframe(side*(gap*.5-.146),end*(span*.5-.643))
                    yield post.box(-.242,-.286,.242,.286)


def trim(town,level):
    """Extra wall thickness for door jambs and the posts under arcades."""
    from .stalls import faces

    for j,shape in town.ties:
        if j==level:yield shape
    if level in town.footings:
        for _,a,w in faces(town,level):
            if w>.4:
                yield a.box(-.5*w,-.23,.5*w,.025)
        for q in town.attachments:
            if q.role=='machine' and q.level==level:
                yield q.axis.box(-1.,-.48,1.,0)
    yield from arcade_posts(town,level)
    for face in town.walls:
        if face.level==level and face.purpose=='arcade':
            for side in (-1,1):
                a=face.axis.subframe(side*(face.length*.5-.046),-.138)
                yield a.box(-.09,-.235,.09,.235)

