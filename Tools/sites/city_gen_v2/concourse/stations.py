"""Continuous gallery ribbons and reader medallions for Meridian NEXT.

Keep destinations, numbering and exact floor transforms from next_tickets.
Geometry occupies the clearance of the old headers and the pods below.
Even the edge trims share the materials on the host street, so fitting out
an entire forecourt needs no new actor, material slot or draw group.
"""
from __future__ import annotations

from collections import defaultdict
import math

from .casting import Foundry, rim, circle


def rows(signs):
    by_heading=defaultdict(list)
    for s in signs:
        if s["mount"] in ("subway","tram"):
            by_heading[s["mount"],s["yaw_deg"]].append(s)
    for (kind,heading),boards in by_heading.items():
        a=math.radians(heading)
        v=(math.cos(a),math.sin(a))
        boards.sort(key=lambda p:p["base"][0]*v[0]+p["base"][1]*v[1])
        pitch=1.8 if kind=="subway" else 1.24
        if len(boards)!=5:
            raise ValueError(f"Resurvey {kind} reader row at {heading}")
        for i,p in enumerate(boards[1:]):
            step=1.8 if i==3 else pitch
            target=[x+step*d for x,d in zip(boards[i]["base"],(*v,0.))]
            if math.dist(target,p["base"])>.002:
                raise ValueError("A reader moved away from its mounting rail")
        yield boards,[0.,pitch,2*pitch,3*pitch,3*pitch+1.8],pitch


def ribbon(p,centre,level,width,height):
    # A swept brass shell, porcelain baffle, recessed dark face and a
    # hairline of reflected light on the lower return. Width includes
    # the rolled end stops. The bevel continues around the full perimeter.
    radius=height*.466
    def edge(inset,depth,metal):
        return (rim(centre,level,width-2*inset,height-2*inset,radius-inset,9),depth,metal)
    p.cast([edge(.022,.239,p.steel),edge(.0,.184,p.nickel),edge(.0,-.008,p.dark),
            edge(.021,-.044,p.brass),edge(.041,-.044,p.brass),edge(.052,-.021,p.nickel),
            edge(.070,-.021,p.slate),edge(.076,-.029,p.brass),edge(.083,-.029,p.brass),
            edge(.091,-.023,p.dark)],p.slate)
    for u in (-1.,1.):
        cx=centre+u*(width*.5-radius)
        p.arc(cx,level,radius-.061,.007, -90 if u>0 else 90,90 if u>0 else 270,-.026,p.orange,20)
    for v in (-1.,1.):
        x=width*.5-radius
        z=level+v*(height*.5-.061)
        p.line((centre-x,z),(centre+x,z),.0035,p.orange,-.026)


def face(p,item,x,z,pitch):
    dim=p.orange if item["express"] else p.blue
    number,route=item["service"].split(None,1)
    height=.138 if pitch>1.5 else .109
    # Leave the middle of the display quiet. The number and route symbol
    # sit below the name on a line of small brass inlay.
    p.text(item["name"],x,z+.062,pitch*.768,height,dim,-.032)
    p.text(route,x+.131*pitch,z-.118,pitch*.414,.057,p.porcelain,-.032)
    u=x-.287*pitch
    p.text(number,u,z-.118,.133,.079,dim,-.032)
    if item["express"]:
        for j in range(2):
            k=u+.106+j*.037
            p.line((k,z-.153),(k+.026,z-.118),.006,p.brass,-.032)
            p.line((k+.026,z-.118),(k,z-.083),.006,p.brass,-.032)
    else:
        p.arc(u+.122,z-.118,.033,.01,0.,360.,-.032,p.brass,16)
        p.line((u+.077,z-.118),(u+.167,z-.118),.005,p.blue,-.033)
    p.line((x-pitch*.27,z-.033),(x+pitch*.27,z-.033),.0028,p.brass,-.031)


def mast(p,level,base,span,light):
    # Forked yokes on the top surfaces of the ticket pods.
    low=base-.034
    high=level-.041
    p.bar((0.,low),(0.,high),.104,.083,.261,p.dark)
    p.bar((0.,low),(0.,high),.067,.057,.093,p.nickel)
    for side in (-1.,1.):
        p.bar((side*.043,low),(side*.043,high),.011,.050,.083,p.brass)
        # A quarter-ellipse springing out of each side of the post.
        for t in (.0,.043):
            pts=[(side*(.037+(.224*span-t)*(1.-math.cos(i*math.pi/18.))),
                  high-.676+(.531-t)*math.sin(i*math.pi/18.)) for i in range(10)]
            for a,b in zip(pts,pts[1:]):
                p.bar(a,b,.025 if not t else .014,.101,.211,p.brass if not t else p.steel)
        p.bar((side*.027,high-.793),(side*.027,high-.403),.006,.043,.065,light)
    for h in (low+.102,high-.682,high-.609):
        p.plate(0.,h,.144,.046,p.brass,.031,.267,r=.013)


def reader(p,item,metro):
    # The number remains readable when the destination is above eye level.
    # No second station name or competing strip of luminous type.
    light=p.orange if item["express"] else p.blue
    level=1.384 if metro else 1.427
    p.coin(0.,level,.0,[(.128,.144,p.nickel),(.153,.076,p.nickel),(.153,-.033,p.dark),
                        (.14,-.052,p.brass),(.133,-.052,p.brass),(.12,-.041,p.nickel),
                        (.112,-.048,light),(.109,-.049,p.dark)],p.slate,32)
    p.text(item["service"][:2],0.,level+.014,.140,.079,light,-.058)
    for i in range(3):
        p.arc(0.,level+.009,.064+.011*i,.005,246.,294.,-.058,p.brass)
    if not metro:
        return
    # The existing green square on the pod is behind a recessed glass lens.
    # The casing returns .04 m onto the titanium nose and is no wider than it.
    p.cast([(rim(0.,.719,.267,.655,.116,8),-.091,p.dark),
            (rim(0.,.719,.267,.655,.116,8),-.161,p.nickel),
            (rim(0.,.719,.239,.617,.109,8),-.189,p.brass),
            (rim(0.,.719,.212,.593,.097,8),-.189,p.dark)],p.dark)
    p.coin(0.,.77,-.173,[(.098,.019,p.steel),(.098,-.034,p.nickel),(.088,-.041,p.brass),
                         (.074,-.041,p.brass),(.069,-.038,p.dark)],p.slate)
    for i in range(3):
        p.arc(0.,.774,.037+i*.012,.006,213.,327.,-.218,light,8)
    p.face(circle(0.,.782,.015,12),light,-.218)
    for i in (-1,0,1):
        p.line((-.047,.552+i*.021),(.047,.552+i*.021),.0035,p.brass,-.195)
    for side in (-1.,1.):
        p.bar((.106*side,.164),(.106*side,.522),.022,-.135,-.084,p.brass)
        p.bar((.135*side,.905),(.135*side,.992),.016,-.116,-.067,p.steel)


def gallery(p,boards,locations,pitch):
    metro=boards[0]["mount"]=="subway"
    level=2.789 if metro else 2.667
    width=locations[-1]+pitch-.082
    centre=locations[-1]*.5
    ribbon(p,centre,level,width,.689 if metro else .622)
    for j,(item,x) in enumerate(zip(boards,locations)):
        # A half-pitch aisle at the right of the tram bank and the two
        # semicircular ends otherwise crowd the first and last legends.
        left=(locations[j-1]+x)*.5 if j else x-pitch*.5+.214
        right=(locations[j+1]+x)*.5 if j+1<len(boards) else x+pitch*.5-.214
        face(p,item,(left+right)*.5,level,pitch)
        if j:
            a=(x+locations[j-1])*.5
            for side in (-1.,1.):
                p.line((a,level+side*.058),(a,level+side*.186),.004,p.brass,-.03)
            p.face([(a-.024,level),(a,level-.034),(a+.024,level),(a,level+.034)],p.brass,-.031)
        q=Foundry(p.mesh,p.slots,item,p.tile)
        mast(q,level,1.032 if metro else 1.075,pitch,q.orange if item["express"] else q.blue)
        reader(q,item,metro)

