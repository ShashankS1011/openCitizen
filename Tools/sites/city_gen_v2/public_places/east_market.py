"""East Market extension. Built as a new removable set of public steps,
a raised promenade and an octagonal lookout at the outer end of the bazaar.
"""
from __future__ import annotations

from .landing import flight, gatehouse, rail, strut, walk
from .loop import EAST, FREEBOARD, MALL_Y, height_over_market


def clock(p):
    """A double-faced tide gauge above the shelter, readable from the launch."""
    p.drum(0.,0.,1.432,.633,.633,2.94,p.slate,20)
    for yaw in (0.,90.,180.,270.):
        q=p.moved(yaw=yaw)
        b=q.elevation(0.,-.588,1.587)
        b.drum(0.,0.,.0,1.125,1.125,.544,p.blue,40)
        b.drum(0.,0.,.269,1.026,1.026,.081,p.darkport,40)
        b.ring(0.,0.,.311,1.121,1.121,.082,.059,p.brass,40)
        b.ring(0.,0.,.317,.751,.751,.011,.026,p.cyan,40)
        for k in range(24):
            r=b.moved(yaw=k*15.)
            big=k%3==0
            r.box(0.,.879,.329,.044 if big else .028,.193 if big else .107,.027,p.lit if big else p.steel)
        for x,y in ((-.296,.368),(.677,.113)):
            b.beam((0.,0.,.363),(x,y,.363),.075,p.hull,.042)
        b.drum(0.,0.,.38,.126,.126,.091,p.amber)
    p.drum(0.,0.,2.924,.93,.93,.206,p.graphite,20)
    p.drum(0.,0.,3.128,.793,.793,.278,p.brass,20)
    p.drum(.0,.0,4.273,.098,.098,2.198,p.steel,12)
    p.drum(.0,.0,5.426,.174,.174,.37,p.beacon,12)


def observatory(p):
    """A compass court and open chime tower with four sightlines to water."""
    ring=[(-11.,-7.),(-7.,-11.),(7.,-11.),(11.,-7.),(11.,7.),(7.,11.),(-7.,11.),(-11.,7.)]
    def shape(z,scale=1.):
        return [(x*scale,y*scale,z) for x,y in ring]
    p.loft([shape(-1.64,.916),shape(-.86,1.),shape(.0)],p.hull,True)
    p.band(shape(-.77,1.001),shape(-.632,1.001),p.blue)
    p.band(shape(-.526,1.001),shape(-.432,1.001),p.cyan)
    for i,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
        edges=[]
        if i==1:
            edges=[(a,(-3.49,-11.)),((3.49,-11.),b)]
        elif i==7:
            edges=[(a,(-11.,3.486)),((-11.,-3.486),b)]
        else:
            edges=[(a,b)]
        for c,d in edges:
            rail(p,(*c,.0),(*d,.0))
        x,y=a[0]*.873,a[1]*.873
        strut(p,x,y,-.147,1.263)
        p.beam((x,y,-4.146),(a[0],a[1],-.723),.572,p.slate)
    p.ring(0.,0.,.008,9.579,9.579,.322,.018,p.steel,72)
    p.ring(0.,0.,.008,8.996,8.996,.055,.018,p.brass,72)
    p.ring(0.,0.,.013,3.773,3.773,.084,.016,p.brass,48)
    p.drum(0.,0.,.008,3.664,3.664,.019,p.blue,48)
    for k in range(16):
        q=p.moved(yaw=k*22.5)
        t=3.504 if k%2==0 else 2.651
        q.face([(-.347,1.15,.021),(.0,.785,.021),(.0,t,.021)],p.timber)
        q.face([(.0,.785,.021),(.347,1.15,.021),(.0,t,.021)],p.brass)
        q.box(0.,8.3,.013,.049,.919,.014,p.brass)
        if k%4==0:
            q.label("NESW"[k//4],.0,4.312,.019,.643,.686,p.slate)
        if k%2:
            x,y=8.734,0.
            q.drum(x,y,.275,.522,.522,.553,p.stone,12,True)
            q.drum(x,y,.57,.557,.557,.077,p.brass,12)
            q.drum(x,y,2.816,.227,.227,4.562,p.graphite,12,True)
            for h in (.717,3.756,4.172):
                q.drum(x,y,h,.291,.291,.146,p.steel,12)
            q.box(x-.236,0.,2.57,.063,.111,2.132,p.lit)
            for s in (-1.,1.):
                q.beam((x,0.,3.733),(x+.419,s*1.824,5.275),.144,p.brass,.216)
            q.beam((x,.0,4.769),(5.151,.0,6.385),.176,p.steel,.253)
        # Radial ribs bow upward to an oculus and the clock above it.
        profile=((9.916,5.1),(8.652,5.413),(6.741,5.76),(4.699,6.702),(2.32,7.57),(1.058,8.053))
        for (x,h),(u,z) in zip(profile,profile[1:]):
            q.beam((x,0.,h),(u,0.,z),.187,p.brass,.28)
            r=q.moved(yaw=11.25)
            r.beam((x,0.,h),(u,0.,z),.095,p.hull,.13)
            if x<5.:
                q.beam((x,0.,h-.121),(u,0.,z-.121),.086,p.lit)
    for radius,z,t,h,mat in ((9.818,5.029,.344,.279,p.slate),(9.683,4.856,.126,.083,p.lit),
            (8.792,5.366,.226,.168,p.blue),(6.875,5.736,.189,.133,p.steel),
            (4.391,6.844,.324,.19,p.steel),(2.437,7.515,.215,.17,p.blue)):
        p.ring(0.,0.,z,radius,radius,t,h,mat,64)
    # Leave sky between the ribs on the outside. Staggered copper shingles
    # lap under the lantern where a dry patch is needed.
    p.ring(0.,0.,5.153,9.821,9.821,.827,.126,p.blue,64)
    for r,h in ((1.237,7.927),(.964,8.156),(.839,8.401)):
        p.drum(0.,0.,h,r,r,.267,p.graphite if r>.97 else p.brass,24)
    clock(p.moved(z=8.41))
    p.drum(.0,.0,6.874,.072,.072,2.246,p.steel,12)
    p.drum(.0,.0,5.871,.663,.663,.137,p.brass,16)
    p.drum(.0,.0,5.383,.413,.413,.881,p.lit,16)
    for k in range(8):
        p.moved(yaw=45.*k).box(.42,0.,5.385,.049,.053,1.002,p.brass)
    p.drum(.0,.0,4.919,.531,.531,.124,p.brass,16)


def canopy(p,length):
    """A marine colonnade along the exposed approach."""
    for s in (-1.,1.):
        rail(p,(s*3.503,.0,.0),(s*3.503,length,.0))
        p.box(s*3.47,length*.5,-.439,.24,length,.589,p.slate)
        p.box(s*3.582,length*.5,-.337,.062,length,.108,p.cyan)
        p.box(s*2.656,length*.5,.016,.081,length,.014,p.brass)
    count=max(1,round((length-3.86)/6.15))
    for i in range(count+1):
        y=1.93+i*(length-3.86)/count
        for s in (-1.,1.):
            x=3.317*s
            strut(p,x,y,.0,1.14)
            p.box(x,y,2.214,.289,.36,4.427,p.blue,True,.054)
            p.box(x-.126*s,y,2.279,.107,.114,2.245,p.lit)
            p.box(x,y,.377,.406,.477,.778,p.slate,True,.041)
            p.box(x,y,3.968,.491,.62,.146,p.brass,cut=.046)
            p.beam((x,y,3.417),(s*2.134,y,4.519),.223,p.steel)
            p.beam((x,y,4.17),(.0,y,4.919),.279,p.slate)
            if i<count:
                p.beam((s*3.2,y,-2.46),(s*3.2,y+(length-3.86)/count,-.482),.227,p.slate)
            if i%2==0:
                p.beam((x-.164*s,y,4.131),(.0,y,4.808),3.663,p.hull,.103)
                p.beam((x-.164*s,y,4.082),(.0,y,4.758),.96,p.timber,.117)
        p.box(0.,y,4.433,2.993,.407,.162,p.darkport,cut=.051)
        p.box(0.,y,4.331,2.656,.216,.061,p.white)
    for x in (-.635,.635):
        p.box(x,length*.5,4.812,.213,length,.262,p.graphite)


def pavilion(p,dock):
    p=p.moved(z=FREEBOARD)
    dz=height_over_market(dock)
    mid=MALL_Y-EAST[1]
    gatehouse(p,True)
    p.box(0.,11.104,-.496,19.17,6.652,.992,p.hull,True)
    for s in (-1.,1.):
        for y in (8.48,13.71):
            strut(p,s*8.48,y,.0)
            strut(p,s*2.866,y,.0)
        rail(p,(s*2.208,7.789,.0),(s*9.464,7.789,.0))
        rail(p,(s*9.464,7.789,.0),(s*9.464,14.348,.0))
        rail(p,(s*9.464,14.348,.0),(s*2.71,14.348,.0))
        p.box(s*2.185,11.093,.009,.124,6.502,.018,p.timber)
        p.box(s*4.753,11.093,.009,.074,6.474,.018,p.brass)
        p.box(s*8.662,10.99,.504,.72,2.27,.989,p.slate,True,.118)
        p.box(s*8.662,10.99,1.011,.737,2.305,.104,p.timber,cut=.135)
        p.box(s*8.662,10.99,3.115,.273,.415,4.201,p.steel,True,.066)
        p.box(s*8.662,10.99,5.082,.437,.606,.744,p.cyan,cut=.084)
        p.box(s*8.662,10.99,5.482,.48,.692,.119,p.orange,cut=.084)
    p.label("EAST  MARKET",.0,10.674,.017,3.857,.477,p.darkport)
    # Two full landings on the stair, room to stop and look back.
    y,z=14.39,0.
    width=5.416
    for j in range(3):
        y,z=flight(p,0.,y,z,1.,width,12,.381,dz/3.)
        if j!=2:
            walk(p,0.,y+1.407,z,width,2.826)
            for s in (-1.,1.):
                x=s*width*.5
                strut(p,x,y+1.408,z)
                rail(p,(x,y,z+.109),(x,y+2.814,z+.109))
            y+=2.814
    for side in (-1.,1.):
        rail(p,(side*width*.5,y,z+.104),(side*3.503,y,z))
    walk(p,0.,(mid-11.+y)*.5,dz,7.014,mid-11.-y+.02)
    canopy(p.moved(0.,y,dz),mid-11.-y)
    observatory(p.moved(.0,mid,dz))
    # Turn left through an open canopy above the water to reach the
    # market wall. Eight shallow steps give the old deck a clean join.
    q=p.moved(-11.,mid,dz,yaw=90.)
    walk(q,0.,13.62,.0,7.014,27.261)
    canopy(q,27.24)
    for s in (-1.,1.):
        rail(q,(s*3.503,27.235,.0),(s*2.216,27.235,.109))
    flight(q,0.,27.24,0.,1.,4.426,8,.347,-1.21)
    for side in (-1.,1.):
        q.box(side*2.855,25.456,1.84,.218,.284,3.716,p.slate,True,.046)
    q.box(.0,25.456,3.524,6.167,.406,.93,p.darkport,True,cut=.048)
    q.box(.0,25.456,4.03,6.468,.578,.11,p.brass,cut=.061)
    q.text("EAST  MARKET   METRO",0.,25.233,3.681,5.623,.284,p.lit)
    q.text("DINER    CLINIC    REPAIR",0.,25.232,3.312,5.377,.161,p.cyan)
    q=q.moved(0.,25.675,0.,180.)
    q.text("TIDE  LINE",0.,-.021,3.691,4.579,.277,p.white)
    q.text("FERRY  TO  CROWN  QUAY",0.,-.021,3.306,5.146,.194,p.amber)

