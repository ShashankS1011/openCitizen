"""Place support on both a visible soffit and a clear walking surface.

The plate is carried primarily by the spines of the commercial wings. Over
wider public areas, discrete steel trees take the cantilever load. Air over a
station box, stair openings and the induction court are kept unobstructed.
"""
from math import ceil, hypot

import numpy as np
import shapely as s

from .plans import Axis, Let, RUN, STAIR, contour, union, clean, PITCH, CLEAR
from .fabrication import CONCRETE, GRATE, tube, at


def upright(m):
    # Centred on the floor. The widened steel shoe and foundation stud land
    # below it so the same bearing can continue through successive balconies.
    m.taper(0,0,0,1.015,1.015,.244,((-.102,0),(.143,0),(.202,.058),(.548,.086),
                                  (.621,.118),(.704,.118)),CONCRETE,n=4)
    m.drum(0,0,.534,.44,.44,.154,m.graphite,16)
    m.drum(0,0,.614,.412,.412,.045,m.orange,16)
    m.taper(0,0,0,.719,.719,.201,((.594,0.),(.771,0.),(.826,.049),(3.332,.049),
                                  (3.522,0.),(3.774,0.)),m.tire)
    for i in range(4):
        q=m.moved(yaw=i*90)
        q.box(0.,-.276,2.12,.382,.256,2.899,m.armour,cut=.072,segments=2)
        q.box(0.,-.409,2.274,.208,.048,2.11,m.graphite,cut=.018)
        q.box(0.,-.439,2.313,.121,.027,1.635,m.tire)
        q.box(0.,-.448,2.594,.064,.022,.741,m.warm if i%2 else m.amber)
        q.box(0.,-.425,1.129,.233,.116,.192,m.bronze,cut=.045)
        q.box(0.,-.482,1.134,.141,.025,.085,m.tire)
        for side in (-1,1):
            q.box(.067*side,-.469,3.19,.047,.101,.122,m.steel,cut=.009)
        p=q.moved(yaw=45.)
        p.drum(.417,0.,2.2,.047,.047,2.888,m.bronze,10)
        for z in (.846,1.002,2.631,3.291):
            p.drum(.417,0.,z,.061,.061,.057,m.graphite,10)
        # The head branches into a paired transverse beam seat.
        for sign in (-1,1):
            q.beam((.17*sign,0,3.013),(.17*sign,-.816,4.226),.113,m.slate,.263)
            q.beam((.17*sign,-.256,3.463),(.17*sign,-.749,3.98),.09,m.steel,.113)
        q.box(0.,-.547,4.186,.58,.932,.27,m.graphite,cut=.102)
        q.box(0.,-.764,4.042,.435,.324,.029,m.bronze)
        q.box(0.,-.764,4.02,.246,.234,.026,m.warm)
    m.taper(0,0,0,.967,.967,.262,((3.398,.082),(3.63,0.),(3.74,.018),(3.962,.138),
                                  (4.072,.083),(4.32,0.)),m.slate)
    m.solid(0.,0.,1.86,.963,.963,3.86,cut=.29)


def clear(town,j,areas):
    floor=town.floor(j)
    above=town.floor(j+1)
    ground=floor.plate if j else areas
    cuts=[contour(above.stairs,.69),contour(floor.solids,1.362)]
    if not floor.stairs.is_empty:
        cuts.append(contour(floor.stairs,1.73))
    for h in town.stairs:
        if j in (h.lower,h.lower+1):
            cuts.append(h.axis.box(-3.,-2.64,RUN+2.88,2.64))
    for level,point,_,_ in town.ports:
        if level==j:cuts.append(s.Point(point).buffer(2.03))
    for level,frame,span,gap,_ in town.entries:
        if level==j:cuts.append(frame.box(-gap*.5-.4,-span*.5-3,gap*.5+.4,span*.5+3))
    for k,a in town.landmarks:
        if k.endswith('corona'):cuts.append(s.Point(a.x,a.y).buffer(10.7))
    for a,length,width,level in town.bridges:
        if level==j+1:cuts.append(a.box(-1,-width*.5-1,length+1,width*.5+1))
    return clean(contour(ground,-.97).intersection(contour(above.plate,-1.071)).difference(union(cuts)))


def choose(town,ground):
    for level in range(max(town.plates)):
        volume=clear(town,level,ground)
        if volume.is_empty:
            continue
        x0,y0,x1,y1=volume.bounds
        ys,xs=np.mgrid[y0:y1:.4375,x0:x1:.4375]
        valid=s.contains_xy(volume,xs,ys)
        x,y=xs[valid],ys[valid]
        if not len(x):continue
        # Concentrate pillars where the floor would otherwise have a long
        # unsupported overhang, especially under an elevated facade.
        nominal=town.floor(level+1).solids
        distance=s.distance(s.points(x,y),town.floor(level).solids)
        weight=np.where(s.contains_xy(nominal,x,y),1.34,1.)
        # Align adjacent steelwork with existing envelope joints.
        corners=s.get_coordinates(town.floor(level).solids)
        for arg,xs in enumerate((x,y)):
            if not len(corners):break
            snap=np.min(np.abs(xs[:,None]-np.unique(corners[:,arg])[None,:]),axis=1)
            weight+=np.maximum(0,.24-snap*.6)
        while len(x):
            i=int(np.argmax(weight*distance))
            if weight[i]*distance[i]<4.41:break
            u,v=round(float(x[i]),3),round(float(y[i]),3)
            near=np.hypot(x-u,y-v)
            town.pillars.append((u,v,.598,level))
            town.attachments.append(Let('ub49_support',Axis(u,v,0.),level,'support','pier'))
            distance=np.minimum(distance,near)
            weight[near<6.06]=0.
            if len(town.pillars)>370:raise ValueError('Excessive load span')

