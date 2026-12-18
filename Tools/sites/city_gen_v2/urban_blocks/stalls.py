"""Mechanical service entrances and ceiling fixtures in the shared undercroft."""
from __future__ import annotations
from math import ceil
import shapely as s

from ..nightlane.metal import gland, rivet
from .plans import Axis, Let, PITCH, CLEAR, RUN, union, contour, edges, clean
from .fabrication import at, GRATE, CONCRETE, runs


def extractor(p):
    # The iris is canted, with an open annular slit behind the guard.
    q=p.elevation(0.,0.,2.219)
    q.plate(2.061,2.367,.108,q.graphite,cut=.281)
    q.moved(z=.104).plate(1.868,2.16,.06,q.tire,cut=.247)
    q.moved(z=.17).studs(1.66,1.93,.081,q.steel,slit=True)
    q.drum(0,0,.182,.864,.864,.089,q.black,32)
    for i in range(15):
        a=q.moved(yaw=i*24+8)
        b=a.moved(.484,0,.233,11).pitched(25)
        b.box(0,0,0,.489,.204,.028,a.slate,cut=.046)
        a.box(.748,0,.213,.133,.036,.024,q.orange)
    q.drum(0,0,.298,.278,.278,.17,q.graphite,24)
    q.drum(0,0,.377,.249,.249,.087,q.steel,24)
    q.drum(0,0,.429,.183,.183,.044,q.tire,16)
    q.drum(0,0,.45,.105,.105,.05,q.honey,12)
    for r,z,thick,d,mat in ((.85,.257,.078,.169,q.slate),(.833,.359,.027,.081,q.bronze),
                            (.804,.366,.033,.169,q.tire),(.78,.449,.059,.055,q.armour),
                            (.35,.384,.018,.018,q.steel),(.499,.382,.018,.018,q.steel),
                            (.672,.382,.019,.019,q.steel)):
        q.ring(0,0,z,r,r,thick,d,mat,36)
    for i in range(8):
        f=q.moved(yaw=45*i)
        f.box(.533,0,.397,.548,.031,.03,q.graphite)
        f.box(.852,0,.32,.139,.147,.209,q.slate,cut=.032)
        f.drum(.863,0,.432,.036,.036,.056,q.steel,8)
    for sign in (-1,1):
        q.box(.774*sign,0,.14,.358,.115,.203,q.tire)
        q.box(.478*sign,-.974,.205,.617,.082,.071,q.slate)
        q.box(.48*sign,-.974,.244,.428,.048,.042,q.orange)
    p.solid(0.,-.23,2.219,1.91,.47,1.97,cut=.184)


def interchanger(p):
    q=p.elevation(0.,0.,2.206)
    q.plate(1.976,2.312,.122,q.slate,cut=.186)
    q.moved(z=.116).plate(1.808,2.152,.081,q.tire,cut=.122)
    for side in (-1,1):
        q.box(0.,side*.888,.228,1.837,.258,.172,q.armour,cut=.057)
        q.box(0.,side*.888,.307,1.428,.123,.056,q.black)
        q.box(.34,side*.898,.334,.581,.048,.028,q.arc)
        q.moved(z=.323).studs(1.609,1.809,.063)
    for i in range(6):
        m=p.moved((i-2.5)*.264,-.281,2.219)
        m.lathe([(-.817,.086),(-.695,.086),(-.646,.123),(-.58,.123),
                 (.529,.123),(.599,.108),(.663,.074),(.822,.074)],m.graphite,n=14)
        m.drum(0.,0.,-.053,.124,.124,1.031,m.oxide if i%4 else m.bronze,16)
        for h in (-.542,-.43,.362,.482):
            m.drum(0.,0.,h,.134,.134,.048,m.slate,14)
        m.box(0.,-.12,-.038,.124,.039,.512,m.tire,cut=.018)
        m.box(0.,-.138,-.081,.052,.024,.31+(i%3)*.042,m.jade if i%3 else m.amber)
    for h in (-.317,.288):
        q.box(0.,h,.42,1.86,.045,.036,q.steel)
        for x in (-.898,.898):
            q.box(x,h,.321,.101,.136,.268,q.graphite,cut=.032)
    p.solid(0.,-.227,2.206,1.92,.464,2.18,cut=.115)


def cooling(m,light):
    # One load bay between the two service channels. All hardware attaches
    # to a steel backing plate seated against the underside of the slab.
    p=m.moved(z=CLEAR).pitched(180)
    p.plate(3.623,2.337,.068,p.graphite,cut=.17)
    p.moved(z=.062).plate(3.426,2.106,.048,p.tire,cut=.114)
    for sign in (-1,1):
        p.box(0,sign*1.057,.115,3.342,.109,.12,p.slate,cut=.044)
        p.box(sign*1.611,0,.142,.175,2.108,.151,p.armour,cut=.037)
        for i in range(2):
            y=sign*(.752+i*.159)
            p.beam((-1.702,y,.203),(1.702,y,.203),(.087,.132)[i],(p.steel,p.bronze)[i],n=9)
        for i in range(4):
            t=p.moved((i-1.5)*.93,sign*.827,.208)
            t.box(0,0,0,.079,.406,.209,t.slate,cut=.02)
            t.box(0,0,.111,.136,.272,.038,t.tire)
        p.box(0.,sign*.527,.14,2.984,.113,.094,p.slate)
    if light:
        p.moved(z=.093).plate(2.804,.943,.156,p.armour,cut=.284)
        p.moved(z=.243).plate(2.488,.774,.062,p.tire,cut=.304)
        p.moved(z=.298).plate(2.342,.662,.059,p.warm,cut=.289)
        for i in range(-5,6):
            p.box(i*.189,0.,.354,.037,.821,.036,p.graphite)
        m.fixture('plenum',(0.,0.,CLEAR-.41),(0.,0.,-1.),(2.16,.526),1129,5.7,(1.,.673,.432))
    else:
        p.box(0,0,.136,2.943,.887,.067,p.black)
        for i in range(21):
            q=p.moved((i-10)*.128,0,.185,90).pitched(29)
            q.box(0,0,0,.816,.137,.045,p.slate)
        for i in range(5):
            p.box((i-2)*.51,-.566,.194,.423,.034,.034,p.honey if i==2 else p.bronze)


def mounts(town):
    for j in range(max(town.plates)):
        roof=town.floor(j+1)
        floor=town.floor(j)
        voids=[contour(floor.solids,.38),contour(floor.stairs,.39)]
        for x,y,r,k in town.pillars:
            if k==j:voids.append(s.Point(x,y).buffer(1.059))
        for a,length,width,k in town.bridges:
            if k==j+1:
                for sign in (-1,1):
                    line=a.line(0,sign*(width*.5-.448),length,sign*(width*.5-.448))
                    voids.append(line.buffer(.244))
        for k,a,span,gap,_ in town.entries:
            if k==j:voids.append(a.box(-gap*.5,-span*.5,gap*.5,span*.5))
        area=clean(contour(roof.plate,-.237).difference(union(voids)))
        s.prepare(area)
        used=[]
        x0,y0,x1,y1=area.bounds
        if area.is_empty:continue
        for yaw in (0,90):
            # Mechanical runs are aligned with corridors, carrying on across
            # building lot boundaries when the load bays share a ceiling.
            sheet=s.union_all(used)
            s.prepare(sheet)
            sx,sy=(3.86,2.73) if yaw==0 else (2.73,3.86)
            for x in range(ceil(x0/sx),ceil(x1/sx)):
                for y in range(ceil(y0/sy),ceil(y1/sy)):
                    a=Axis(x*sx,y*sy,yaw)
                    shape=a.box(-1.852,-1.193,1.852,1.193)
                    if area.covers(shape) and not sheet.intersects(shape):
                        used.append(shape)
                        lamp=town.seed_at(x,y,j,yaw,'bay')<.47
                        key='ub49_diffuser' if lamp else 'ub49_intake'
                        town.attachments.append(Let(key,a,j,'ceiling','market'))


def faces(town,level):
    """End walls belong to both booths and service cores.

    Trim against the actual storefronts, then dress the entire exposed run,
    even when it crosses five small rooms at staggered depths.
    """
    if level in town.exposed:
        for index,(frame,length) in enumerate(town.exposed[level]):
            yield index,frame,length
        return
    passages=[]
    for f in town.walls:
        if f.level==level and f.purpose=='arcade':
            passages.append(f.axis.box(-f.length*.5+.012,-.11,f.length*.5-.012,.163))
    wings=union(a.box(-w*.5-.04,-d*.5-.04,w*.5+.04,d*.5+.04)
                for a,w,d,j,_ in town.wings if level==j)
    field=clean(wings.difference(union(passages)))
    outside=town.floor(level).solids
    for i,(axis,width) in enumerate(edges(outside)):
        if width<.18:continue
        ray=axis.line(-width*.5,0,width*.5,0)
        for a,length in runs(ray.intersection(field)):
            if length>.167:
                yield i,a,length


def panels(town):
    for j in sorted(town.footings):
        for i,a,length in faces(town,j):
            n=ceil(length/3.95)
            step=length/n
            if step<2.46:continue
            for k in range(n):
                style=(k+i*2)%5
                if style not in (0,2):continue
                point=a.subframe((k-(n-1)*.5)*step,-.167)
                key='ub49_extractor' if style==0 else 'ub49_interchanger'
                # A wall directly beside a flight is also its stairwell.
                # Reserve the full width of both handrails and the turn.
                body=point.box(-1.09,-.56,1.09,.08)
                if any(f.lower==j and f.axis.box(-1.4,-1.65,RUN+1.4,1.65).intersects(body)
                       for f in town.stairs):
                    continue
                town.attachments.append(Let(key,point,j,'machine','return'))

