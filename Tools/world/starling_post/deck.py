"""Passengers share a gate instead of standing against the outer hull."""
from __future__ import annotations

import math
import random

from ...sites.city_gen_v2.guesthouse import objects as obj
from . import crest,hall,plan as a,office


def traveller(p,x,y,yaw,seed):
    """A case at rest on its pair of wheels, with the handle extended."""
    q=p.moved(x,y,.0,yaw)
    leather=(p.indigo,p.hide,p.red,p.fabric)[seed%4]
    height=.682+.039*(seed%3)
    for s in (-1.,1.):
        q.section().drum(.09,.063,.19*s,.063,.063,.079,p.tire,12)
        q.box(.21*s,-.107,.062,.027,.047,.124,p.trim,cut=.012)
    q.taper(.0,.0,.057,.528,.313,.072,
            [(.0,.051),(.066,.0),(height-.054,.0),(height,.055)],leather,True,4)
    for s in (-1.,1.):
        q.rim(.0,.0,height*(.51+.353*s),.546,.344,.03,.083,.039,p.wood,3)
        q.box(.151*s,-.163,.462,.038,.029,.484,p.hide)
        q.box(.151*s,-.187,.473,.057,.027,.079,p.brass,cut=.009)
        q.beam((.108*s,.063,height+.034),(.108*s,.063,1.102),.028,p.steel,n=8)
    q.beam((-.117,.063,1.091),(.117,.063,1.091),.044,p.wood,n=9)
    q.box(.0,-.163,.52,.129,.016,.092,p.wood)
    q.box(.0,-.173,.518,.096,.017,.059,p.brass)
    tag=q.moved(y=-.176,z=.497).elevation()
    tag.ring(-.112,.23,.0,.042,.073,.005,.023,p.bronze,13)
    tag.moved(-.112,.138,.0,16.).box(.0,.0,.023,.049,.118,.018,p.linen,cut=.012)


def palm(p,x,y,height,seed):
    """Palm fronds with tapered, rolled sides. One vertex row per petiole."""
    rng=random.Random(seed)
    q=p.moved(x,y)
    r=.421+.081*height
    q.taper(.0,.0,.0,r*1.961,r*1.961,r*.811,
            [(.0,.18),(.081,.126),(.213,.134),(.666,.021),(.781,.0)],p.wood,True,n=6)
    q.ring(.0,.0,.769,r,r,.092,.061,p.brass,24)
    q.drum(.0,.0,.779,r*.883,r*.883,.039,p.tire,22)
    for i in range(24):
        u=q.moved(.0,.0,.78,i*137.51)
        alpha=rng.uniform(.271,1.077)
        length=(height-.483)*rng.uniform(.66,.996)
        z=length*.677*math.cos(alpha)
        d=length*.49*math.sin(alpha)
        u.beam((.0,.0,.0),(d,.0,z),.024,p.sage,n=6)
        taper=rng.uniform(.112,.171)
        pts=[]
        for j in range(7):
            t=j/6.
            b=t*.569*length
            x=d+b*math.sin(alpha)
            y=.044*math.sin(math.pi*t)
            h=z+b*(math.cos(alpha)-t*.793*alpha)
            w=.007+taper*math.sin(t*math.pi)**.67
            pts.append([(x,y-w,h),(x,y,h+w*.334),(x,y+w,h-.017*t)])
        for l,rgt in zip(pts,pts[1:]):
            for j in (0,1):
                face=(l[j],rgt[j],rgt[j+1],l[j+1])
                c=p.leaf if (i+j)%5 else p.sage
                u.face(face,c)
                u.face(face[::-1],p.sage)


def coffee(p,x,y,seed):
    q=p.moved(x,y)
    q.drum(.0,.0,.043,.346,.346,.086,p.graphite,19,True)
    q.drum(.0,.0,.269,.089,.089,.424,p.brass,13)
    q.drum(.0,.0,.481,.521,.521,.108,p.wood,24,True)
    q.ring(.0,.0,.472,.539,.539,.021,.037,p.brass,24)
    if seed:
        obj.stack(q,-.181,.062,.536,seed,3)
        obj.cup(q,.19,-.163,.536,91.,True)
        office.envelope(q,.143,.194,.538,-15.)
    else:
        obj.reading(q,-.111,.0,.534,13.)
        obj.cup(q,.244,.034,.535,-28.)
        office.envelope(q,.041,-.278,.539,8.,face=False)


def guide(p):
    # The crease in the floor is also visible on the return walk. The line
    # never crosses either room door, the cover plinth or a waiting seat.
    for s in (-1.,1.):
        points=((s*.947,-1.131),(s*.947,-10.482),(a.X+s*.947,-16.17),(a.X+s*.947,-25.571))
        for u,v in zip(points,points[1:]):
            crest.pointer(p,u,v,.073)
        for x,y in points[1:3]:
            p.drum(x,y,.041,.14,.14,.012,p.bronze,14)
            p.drum(x,y,.052,.084,.084,.014,p.amber,14)
    for y,text in ((-3.732,"GATE  3"),(-17.18,"SKYLARK")):
        x=a.X if y< -11. else .0
        q=p.moved(x,y,.034,180.)
        q.box(.0,.0,.0,1.537,.558,.013,p.darkport,cut=.18,segments=3)
        q.label(text,.0,.0,.015,1.276,.214,p.wall)
    # The upper rims give the passenger a consistent line around the clock.
    p.rim(a.X,-22.871,.033,4.716,4.117,.037,.742,.013,p.brass,4)
    for s in (-1.,1.):
        p.box(a.X+s*1.871,-22.981,.033,.173,2.164,.014,p.blue)
        for j in range(4):
            x=a.X+s*1.87
            p.box(x,-23.912+j*.514,.044,.115,.223,.013,p.wall)
    crest.way(p,-2.137,-13.611,3.817,"POST OFFICE","03  SKYLARK",4.132,.772,1.69)


def sconce(p,x,y,z,w=.427):
    q=p.moved(x,y,z)
    q.beam((.0,.0,.513),(.0,.0,a.AIR-z),.037,p.bronze,n=9)
    q.drum(.0,.0,.493,.092,.092,.181,p.brass,12)
    q.taper(.0,.0,.0,w*2.,w*2.,w*.951,
            [(-.176,.141),(-.071,.044),(.179,.0),(.316,.074),(.427,.196)],p.linen,n=4)
    q.ring(.0,.0,.172,w,w,.044,.057,p.brass,26)
    q.drum(.0,.0,-.187,w*.641,w*.641,.045,p.warm,20)
    for i in range(5):
        r=q.moved(yaw=72.*i)
        r.beam((w*.46,.0,-.172),(w*.991,.0,.187),.019,p.bronze)
        r.beam((w*.991,.0,.187),(w*.331,.0,.481),.019,p.bronze)


def dais(p):
    """An inset seating circle with two additional accessible side aisles."""
    q=p.moved(5.094,-19.021)
    q.drum(.0,.0,.026,3.189,3.306,.021,p.indigo,48)
    for r,w,c in ((3.113,.026,p.hide),(3.016,.074,p.brass),(2.91,.026,p.hide),(1.843,.019,p.hide)):
        q.ring(.0,.0,.041,r,r+.104,w,.012,c,44)
    for i in range(18):
        u=q.moved(yaw=20.*i+3.)
        u.beam((2.381,-.08,.042),(2.659,.0,.042),.047,p.hide,.013)
        u.beam((2.381,.08,.042),(2.659,.0,.042),.047,p.hide,.013)
    coffee(q,.0,.0,827)
    for i in range(3):
        sconce(q,(i-1)*.921,.377 if i==1 else -.364,(3.475,3.226,3.716)[i],.436)
    traveller(q,2.626,2.646,-42.,0)
    traveller(q,2.467,2.112,-83.,1)
    q.box(.0,3.699,.711,4.842,.468,1.422,p.wood,True,cut=.133)
    q.box(.0,3.699,1.413,4.873,.531,.073,p.brass,cut=.135)
    for s in (-1.,1.):
        obj.lamp(q,s*1.443,3.711,1.451)
        obj.stack(q,s*.689,3.714,1.451,7+int(s))
    obj.reading(q,.0,3.711,1.454,12.,p.hide)
    # Slim letter satchel under the main table.
    office.packet(q,.2,.21,.043,-18.,81)


def deck(p):
    # Low-cost thin datum strips. Segment at both sides of the glass well,
    # preserving a clean view down from the station.
    for n in range(11):
        x=a.WEST+1.317+n*2.643
        clear=x<hall.WELL[0]-hall.R or x>hall.WELL[0]+hall.R
        for y0,y1 in ((a.FRONT,a.PORCH),) if clear else ((a.FRONT,hall.WELL[1]-hall.R),(hall.WELL[1]+hall.R,a.PORCH)):
            p.box(x,(y0+y1)*.5,.004,.042,y1-y0,.013,p.steel)
            p.box(x+.071,(y0+y1)*.5,.003,.016,y1-y0,.009,p.brass)
    for j in range(9):
        y=-3.37-j*2.642
        clear=y<hall.WELL[1]-hall.R or y>hall.WELL[1]+hall.R
        xh=a.EAST if clear else hall.WELL[0]-hall.R
        p.box((a.WEST+xh)*.5,y,.007,xh-a.WEST,.024,.01,p.graphite)
        if not clear:
            x0=hall.WELL[0]+hall.R
            p.box((a.EAST+x0)*.5,y,.007,a.EAST-x0,.024,.01,p.graphite)
    guide(p)
    dais(p)
    palm(p,7.819,-23.826,2.473,11)
    palm(p,1.956,-16.441,2.188,25)
    palm(p,-18.297,-21.876,2.691,461)
    palm(p,-2.016,-16.231,1.722,9)
    palm(p,-5.872,-9.768,2.168,23)
    palm(p,7.699,-5.287,1.948,9)
    palm(p,-6.143,-3.061,1.956,4)
    coffee(p,-14.317,-23.014,0)
    traveller(p,-12.455,-24.636,18.,1)
    traveller(p,-12.058,-24.222,11.,2)
    traveller(p,5.071,-3.844,-18.,3)
    coffee(p,4.33,-5.683,201)
    for x,y,z in ((-15.618,-23.824,3.631),(-13.414,-23.271,3.224),
                  (4.684,-4.694,3.55),(-3.256,-5.883,3.149)):
        sconce(p,x,y,z)
    # Overnight counter beside the main hold.
    q=p.moved(.633,-24.587)
    q.taper(.0,.0,.0,1.442,.913,.227,
            [(.0,.021),(.153,.0),(.235,.141),(.927,.179),(1.046,.071)],p.slate,True,3)
    q.box(.0,.0,1.144,1.537,.912,.209,p.wood,True,cut=.133)
    q.box(.0,.0,1.241,1.541,.937,.056,p.brass,True,cut=.173)
    q.box(.0,-.353,1.556,1.308,.216,.698,p.graphite,True,cut=.076)
    crest.plate(q.moved(yaw=180.),.0,.203,1.586,1.264,.567,"SKYLARK",p.warm,"FREE FLIGHTS")
    for i,c in enumerate((p.orange,p.white,p.cyan)):
        q.box((i-1)*.217,.204,1.331,.144,.119,.119,c,cut=.033)
    obj.stack(q,-.46,-.008,1.273,88,2)
    # Luggage wranglers' carts and a stack of sealed pouches.
    for n,(x,y,yaw) in enumerate(((-1.692,-18.856,21.),(7.842,-12.995,32.))):
        cart=p.moved(x,y,yaw=yaw)
        cart.box(.0,.0,.265,.794,1.57,.179,p.steel,True,cut=.091)
        for s in (-1.,1.):
            cart.box(.337*s,.0,.443,.079,1.377,.381,p.timber)
            cart.beam((.312*s,.711,.294),(.312*s,.826,1.096),.047,p.steel,n=8)
            for t in (-1.,1.):
                cart.section().drum(t*.517,.129,.367*s,.137,.137,.111,p.tire,14)
        cart.box(.0,.826,1.096,.654,.073,.071,p.hide,cut=.021)
        cart.box(.0,.0,.648,.687,1.279,.562,-1,True)
        for i in range(5):
            for j in range(2):
                office.packet(cart,(j-.5)*.312,(i%3-1)*.428,.366+(i//3)*.317,4.*math.sin(i+j),i+3*j+n)

