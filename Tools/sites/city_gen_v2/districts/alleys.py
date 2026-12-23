"""Make a second way through a deep street corner before the shops are let.

Split a buildable foundation only when both outside mouths are already
walkable from the square. The little corner building and its parent need
room for merchants on their new inside faces. Neither mouth can end on
a land boundary, on a stair, or in a neighbour's service court.
"""
from __future__ import annotations

from dataclasses import dataclass,replace
from math import dist

import shapely as s

from .islands import Island
from .promenade import Lane,containing,parts
from .shop_streets import SHARES
from ..quarters.wards import unit
from ..urban_blocks.plans import clean,edges,union,contour


@dataclass(frozen=True)
class Turn:
    path:tuple
    width:float
    score:float

    @property
    def line(self):
        return s.LineString(self.path)

    def cut(self):
        return self.line.buffer(self.width*.5,cap_style='flat',join_style='mitre')


def corners(body):
    planes=[(a,n) for a,n in edges(body) if n>=14.8]
    for a,n in planes:
        end=a.subframe(n*.5,0.)
        for b,m in planes:
            if abs((b.angle-a.angle)%360.-90.)>.001:
                continue
            if dist(b.xy(-m*.5,0.),(end.x,end.y))<.001:
                yield end,n,m


def options(d,wing,public):
    # Keep both interior wall runs deep enough for usable rooms.
    body=wing.shape
    if body.area<380.:
        return
    width=3.47+.74*unit('corner width',d.site.bid,*body.bounds)
    r=width*.5
    street=d.lanes.walk
    for axis,n,m in corners(body):
        for x in (9.7,14.,18.7):
            if x+r+3.75>=n:
                continue
            for y in (9.7,14.,18.7):
                if y+r+3.75>=m or (x+y+r)*width>body.area*.22:
                    continue
                # The complete new party walls and the building at the
                # inside of the bend stand on solid ground.
                if not body.covers(axis.box(-x-r-3.66,.01,-.01,y+r+3.66)):
                    continue
                a,b=axis.xy(-x,-1.41),axis.xy(1.41,y)
                ends=s.points((a,b))
                if not s.covers(public,ends).all():
                    continue
                elbow=axis.xy(-x,y)
                line=s.LineString((a,elbow,b))
                if not d.site.main.covers(line.buffer(.27)):
                    continue
                gap=s.distance(ends,street)
                if min(gap)>9.5:
                    continue
                # A longer return is useful if the second mouth lands
                # beside a different piece of existing circulation.
                score=x+y+.6*abs(x-y)+12./(1.+.27*max(gap))-min(gap)
                yield Turn((a,elbow,b),width,score)


def parallel(d,wing,public):
    """Walk behind a row of small rooms and return to another doorway.

    The backs of deep buildings often touch a pier or a rail reservation.
    Bring both ends back to the active side rather than drilling into that
    structure. Move the bend along its host to meet the usable thresholds.
    """
    body=wing.shape
    if body.area<490.:
        return
    seed=unit('return width',d.site.bid,*body.bounds)
    width=3.52+.69*seed
    r=width*.5
    for edge,length in edges(body):
        if length<22. or edge.line(-length*.5,0.,length*.5,0.).distance(d.lanes.walk)>7.7:
            continue
        pivot=unit('alley turn',d.site.bid,*edge.xy(0.,0.))
        for span in (10.62,14.24,18.7):
            reach=length*.5-span*.5-r-3.84
            if reach<0.:
                continue
            for center in [(pivot-.5)*1.7*reach, -reach, reach]:
                a=edge.subframe(center,0.)
                h=span*.5
                start,end=a.xy(-h,-1.41),a.xy(h,-1.41)
                mouths=s.points((start,end))
                if not s.covers(public,mouths).all():
                    continue
                near=s.distance(mouths,d.lanes.walk)
                if max(near)>11.:
                    continue
                for depth in (9.94,13.83,18.38):
                    if (2*depth+span)*width>body.area*.22:
                        continue
                    if not body.covers(a.box(-h-r-3.67,.015,h+r+3.67,depth+r+3.67)):
                        continue
                    path=(start,a.xy(-h,depth),a.xy(h,depth),end)
                    line=s.LineString(path)
                    if not d.site.main.covers(line.buffer(.27)):
                        continue
                    benefit=depth*.92+span*.65+6.*seed-min(near)-max(near)*.33
                    yield Turn(path,width,benefit)


class Alley(Lane):
    """Both mouths need their own return to the public street network."""


def split(d,wing,public):
    candidates=[*options(d,wing,public),*parallel(d,wing,public)]
    for turn in sorted(candidates,key=lambda h:-h.score):
        cut=turn.cut()
        bodies=parts(clean(wing.shape.difference(cut)))
        if len(bodies)!=2:
            continue
        big,small=sorted(bodies,key=lambda v:-v.area)
        if small.area<55. or big.area<157. or big.distance(small)<turn.width-.005:
            continue
        # An eave can extend a little way over the new alley. Preserve
        # the shaft of daylight between the two independently built roofs.
        def house(g,distance):
            shade=contour(g,distance).intersection(wing.shade)
            return Island(g,shade,wing.rank)
        return turn,house(big,1.15),house(small,.76)
    return None


def open_corners(d,wings):
    if d.key not in SHARES or not any(q.area>380. for q in wings):
        return d,wings
    mask=union(q.shape for q in wings)
    public=containing(d.site.main.difference(mask.buffer(.98,quad_segs=4)),
                      d.heart.coords[0])
    s.prepare(public)
    result=[]
    lanes=[]
    for wing in wings:
        option=split(d,wing,public)
        if option is None:
            result.append(wing)
            continue
        turn,big,small=option
        k='bend'+str(len(lanes))
        lanes.append(Alley(k+'a',k+'b',tuple(turn.line.coords),turn.width,'lane'))
        result.extend((big,small))
    if not lanes:
        return d,wings
    street=replace(d.lanes,links=[*d.lanes.links,*lanes])
    street.verify([q.shape for q in result])
    return replace(d,lanes=street),result

