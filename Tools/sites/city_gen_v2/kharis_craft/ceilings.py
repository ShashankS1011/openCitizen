"""Timber coffers, wall heads and light fittings for existing Medina rooms.

In the local ceiling frame X follows the long axis. The two ordinary
vault beams, wire chase and lantern are part of the host room. Their
actual underside and stem set the clearance for these fitted pieces.
"""
from __future__ import annotations

from functools import partial
from math import cos,sin,pi
from random import Random

from .craft import CHAR,WOOD,IVORY,SLATE,AWNING,plate,rivet,crest,prism

# Long and short dimensions between the surveyed inside faces.
BAYS={
    "alcove": (7.52,3.52),
    "booth": (7.52,4.09),
    "nave": (7.52,4.17),
    "lobby": (7.52,5.57),
    "parlor": (7.52,7.06),
    "hall": (11.52,3.98),
    "courtyard": (15.52,3.98),
}


def crown(p,length,depth,shop):
    """Deep cornice with a routed light return, on all four walls."""
    wood,edge,face=(p.woodgrain,p.tire,p.sage) if shop else (WOOD,CHAR,p.plaster)
    for side in (-1.,1.):
        # Offset the drops from the normal hanging-rod envelope. The
        # existing rod above a door sits within 6 cm of the wall.
        q=p.moved(yaw=90.+side*90.)
        y=depth*.5
        q.box(.0,y-.044,-.034,length-.073,.136,.089,wood)
        q.box(.0,y-.102,-.106,length-.143,.096,.123,face)
        q.box(.0,y-.137,-.069,length-.216,.062,.043,edge)
        q.box(.0,y-.118,-.17,length-.12,.082,.039,edge)
        q.box(.0,y-.162,-.099,length-.219,.037,.014,p.bronze)
        q.box(.0,y-.082,-.202,length-.051,.115,.029,wood)
        # Short block stops break up the deep shadow line.
        count=max(4,round(length/(1.037 if shop else .842)))
        for i in range(count):
            x=(length-.375)*((i+.5)/count-.5)
            q.box(x,y-.156,-.139,.122,.081,.105,wood)
            q.box(x,y-.177,-.165,.052,.076,.042,p.bronze)
            if shop:
                q.box(x+.109,y-.128,-.186,.042,.088,.051,edge)


def cradle(p,x,d,shop):
    """Seat the old twin beams on timber or strapped steel haunches."""
    base=p.tire if shop else CHAR
    core=p.woodgrain if shop else WOOD
    q=p.moved(x)
    q.box(.0,.0,-.18,.211,d-.113,.071,core)
    for side in (-1.,1.):
        q.box(.107*side,.0,-.131,.027,d-.296,.118,base)
        q.box(.085*side,.0,-.217,.028,d-.19,.019,p.bronze)
        u=q.moved(yaw=90.+90.*side)
        y=d*.5
        # Returns descend only inside wall brackets. The first 2.8 m
        # above the entrance and all public floor surfaces remain clear.
        u.box(.0,y-.107,-.249,.233,.173,.162,base)
        u.box(.0,y-.137,-.306,.201,.181,.073,core)
        u.beam((.0,y-.182,-.287),(.0,y-.512,-.181),.091,core,depth=.177)
        u.box(.0,y-.136,-.346,.144,.192,.045,p.bronze)
        u.box(.0,y-.546,-.16,.292,.094,.157,base)
        u.box(.0,y-.542,-.237,.15,.088,.023,p.bronze)
        if shop:
            u.beam((.0,y-.214,-.35),(.0,y-.627,-.203),.035,p.bronze,n=7)
        else:
            u.drum(.0,y-.337,-.248,.043,.043,.07,p.bronze,n=8)
    for y in (-d*.208,.0,d*.208):
        q.box(.0,y,-.161,.251,.133,.141,base)
        q.box(.0,y,-.234,.168,.088,.02,p.bronze)


def timber(p,length,depth,seed):
    rng=Random(seed)
    for sign in (-1.,1.):
        x=sign*length*.322
        # Cross rails form a sunken center field from original timber.
        y=depth*.259
        p.box(.0,sign*y,-.114,abs(x)*2.-.146,.095,.137,WOOD)
        p.box(.0,sign*y,-.181,abs(x)*2.-.151,.133,.022,CHAR)
        p.box(.0,sign*y,-.197,abs(x)*2.-.161,.07,.014,p.bronze)
        span=length*.18-.279
        if span>.16:
            count=max(3,round(span/.178))
            for i in range(count):
                pos=sign*(x*sign+.126+span*((i+.5)/count))
                p.box(pos,.0,-.044,span/count-.019,depth-.32,.096,
                      WOOD if rng.random()>.166 else p.woodgrain)
            # Battered copper straps at the ends of the old reed infill.
            for q in (-1.,1.):
                p.box(x+sign*(span*.5+.122),q*(depth*.5-.391),-.095,span+.065,.056,.044,p.bronze)
    limit=.32*length-.158
    span=depth*.5-.246-depth*.259
    count=max(3,round(2.*limit/.702))
    for s in (-1.,1.):
        y=s*(.259*depth+span*.5+.041)
        for i in range(count):
            x=limit*(2.*(i+.5)/count-1.)
            pitch=2.*limit/count
            p.box(x,y,-.034,pitch-.026,span-.006,.087,p.plaster)
            p.box(x-pitch*.5,y,-.095,.062,span+.144,.131,WOOD)
            # Use the underside of the coffer as the drawing plane.
            if i%2:
                p.box(x,y,-.083,.23,.23,.052,CHAR,cut=.062)
                p.drum(x,y,-.126,.069,.069,.046,p.bronze,n=10)
            else:
                p.box(x,y,-.079,.176,.104,.033,p.woodgrain,cut=.031)
    # Leave an unbroken thin stripe of plaster between the timber and
    # painted interior field. The central lantern has a separate canopy.
    n=max(2,round(limit/1.663))
    for s in (-1.,1.):
        for i in range(n):
            u=limit*(i+.5)/n
            dx=limit/n
            for side in (-1.,1.):
                x=u*s
                y=depth*.223*side
                p.box(x,y,-.033,dx-.036,.078,.078,CHAR)
                p.box(x,y,-.071,dx-.029,.027,.018,p.bronze)
            if i>0:
                p.box(s*(u-dx*.5),.0,-.053,.085,depth*.434,.116,WOOD)
                for j in (-1,1):
                    p.box(s*(u-dx*.5),j*depth*.204,-.115,.36,.113,.028,CHAR)


def ironwork(p,length,depth,seed):
    """Retrofitted cooling ducts and local repairs for working spaces."""
    rng=Random(seed+201)
    for s in (-1.,1.):
        x=length*.413*s
        d=depth-.936
        span=length*.167-.328
        # A broad cover panel with a grille and rolled leading edge.
        p.box(x,.0,-.06,span,d,.148,p.tire,cut=.101)
        p.box(x,.0,-.139,span-.114,d-.137,.063,p.woodgrain,cut=.081)
        p.box(x,s*.344,-.176,span*.626,d*.422,.032,p.tire)
        for k in range(13):
            y=s*.344+d*.0301*(k-6)
            p.box(x,y,-.205,span*.547,.027,.038,p.bronze)
        for dx in (-1.,1.):
            p.box(x+dx*span*.419,.0,-.171,.047,d-.196,.06,p.bronze)
        for j in range(6):
            y=-s*(.51+d*.18)+(.0 if j%2 else .172)
            u=x+(j//2-1)*.132
            p.drum(u,y,-.18,.04,.04,.023,p.tire,n=10)
        # Small changes in the service fittings break up paired ends.
        for i in range(4):
            p.box(x+(i-1.5)*.076,s*(d*.5-.214),-.181,.048,.145,.033,p.lit if (i+seed)%3==0 else p.sage)
        width=length*.614
        y=s*.29*depth
        pieces=max(3,round(width*.73))
        for j in range(pieces):
            u=((j+.5)/pieces-.5)*width
            p.box(u,y,-.039,width/pieces-.018,.75,.096,
                  p.sage if (j+seed)%3==0 else p.woodgrain,cut=.07)
            p.box(u,y,-.117,.064,.782,.097,p.tire)
            for side in (-1.,1.):
                p.box(u,y+side*.295,-.175,.044,.044,.072,p.bronze)
        for k,r in enumerate((.047,.031,.021)):
            offset=y+(k-1)*.12
            p.beam((width*.5,offset,-.119),(-width*.5,offset,-.119),r*2,
                   p.bronze if k==0 else p.tire,n=7)
        distance=length*.243
        p.box(s*distance,.0,-.053,.356,depth*.531-.614,.126,p.tire,cut=.055)
        p.box(s*distance,.0,-.115,.22,depth*.531-.738,.052,p.sage)
        marks=max(2,round(depth*.576))
        for k in range(marks):
            pos=(k-(marks-1)*.5)*.161
            p.box(s*distance,pos,-.151,.144,.054,.026,p.lit if rng.random()<.274 else p.woodgrain)


def lantern(p,shop):
    """Open grille outside the existing luminous brass cage.

    The sculpted lantern's dome radius is 15.5 cm. Its narrow stem rises
    to 15 cm below the soffit. The host centre and nominal drop stay put.
    """
    a,b=(p.tire,p.sage) if shop else (CHAR,WOOD)
    p.drum(.0,.0,-.036,.484,.484,.089,a,n=24)
    p.ring(.0,.0,-.087,.444,.444,.049,.043,p.bronze,24)
    p.ring(.0,.0,-.098,.323,.323,.051,.051,b,16)
    p.drum(.0,.0,-.095,.194,.194,.129,b,n=16)
    p.drum(.0,.0,-.157,.114,.114,.052,p.bronze,n=12)
    n=8 if shop else 12
    for i in range(n):
        q=p.moved(yaw=i*360./n)
        q.box(.0,.347,-.101,.045,.103,.041,p.bronze)
        q.beam((.0,.091,-.129),(.0,.259,-.417),.017,p.bronze,n=5)
        q.beam((.0,.259,-.417),(.0,.177,-.602),.016,b,n=4)
        if not shop and i%2==0:
            # Open scallops cast a small bevel around the warm core.
            prism(q.elevation(.0,.256,-.434),[(-.069,.03),(.069,.03),(.051,-.02),(.0,-.061),(-.051,-.02)],
                  .0,.015,p.bronze)
        if shop:
            q.box(.0,.243,-.411,.07,.028,.092,a)
    p.ring(.0,.0,-.414,.269,.269,.036,.024,a,n*2)
    p.ring(.0,.0,-.604,.183,.183,.021,.018,p.bronze,n*2)


def room(p,kind,shop):
    length,depth=BAYS[kind]
    crown(p,length,depth,shop)
    crown(p.moved(yaw=90.),depth,length,shop)
    for s in (-1.,1.):
        cradle(p,s*round(length*.32,3),depth,shop)
    seed=round(length*288+depth*44)
    (ironwork if shop else timber)(p,length,depth,seed)
    lantern(p,shop)


def pieces():
    for kind in BAYS:
        for shop,series in ((True,"rail"),(False,"cedar")):
            yield series+"_"+kind,partial(room,kind=kind,shop=shop)


def clear_above(house):
    # Some full-height condensers and kiosk shades were individually
    # fitted under the plain shell. The lowest haunch returns 369 mm
    # below the slab. Keep a further 52 mm for carpet or mesh contact.
    a,b,z,c,d,top=house["rooms"][0]["local_aabb"]
    for p in house["props"]:
        x,y,base,u,v,height=p["local_aabb"]
        if u>a and v>b and x<c and y<d and height>top-.421:
            return False
    return True


def ceiling(house):
    if house["parent_part_id"]!="fs_wall_arch_door_4m" or house.get("floor_count")!=1:
        return
    room=house["rooms"][0]
    a,b,z,c,d,top=room["local_aabb"]
    u,v=c-a,d-b
    if abs(top-3.26)>.002 or top-z<2.79:
        return
    size=round(max(u,v),3),round(min(u,v),3)
    kind=next((key for key,sides in BAYS.items() if sides==size),None)
    if kind is None:
        return
    role=room["role"]
    service=role in {"repair_workshop","clinic","signal_shop","salvage_shop","water_trade"}
    n=int(house["unit_id"].split("_")[-1])
    if role in ("dispatch","dry_goods_market","courier_office"):
        service=(n%4)!=0
    series="rail" if service else "cedar"
    return series+"_"+kind,(round((a+c)*.5,4),round((b+d)*.5,4),top,.0 if u>v else 90.)
