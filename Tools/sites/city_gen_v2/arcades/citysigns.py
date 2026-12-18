"""Paired wayfinding blades at measured turns on both Tern House walks.

Directions are in each incoming pedestrian's view. A post covers the
reverse journey as well. The two different Tern House branches are signed
separately, one served by the ferry and the other by the high line.
"""
from . import public_art,routes

# xyz, bisector yaw, outward route and return route (left / ahead / right)
POSTS={
    "lantern":(
        ((-749.6564,-109.3287,18.672,-76.5),("LIFT",0),("SKY POST",0)),
        ((-744.8534,-105.0637,18.685,-31.5),("LIFT",1),("SKY POST",-1)),
    ),
    "spice":(
        ((-732.8606,-96.0233,2.845,-76.4),("FERRY",0),("LIFT",0)),
        ((-712.6038,-94.8907,2.8455,-76.4),("CROWN",0),("SKY POST",0)),
        ((-685.7038,-84.6656,1.392,-76.3),("CROWN",0),("LIFT",0)),
    ),
    "ferry":(
        ((212.3654,156.1862,1.706,96.3),("TERN HOUSE",0),("FERRY",0)),
        ((188.3639,149.9032,1.706,51.2),("TERN HOUSE",1),("FERRY",-1)),
    ),
    "crown":(
        ((185.5266,175.9897,6.36,50.3),("TERN HOUSE",-1),("FERRY",1)),
        ((174.091,210.219,6.36,5.6),("TERN HOUSE",0),("FERRY",0)),
        ((175.4373,234.0163,6.36,50.9),("TERN HOUSE",-1),("FERRY",1)),
        ((135.6712,231.4062,6.503,48.3),("TERN HOUSE",1),("FERRY",-1)),
    ),
    "metro":(
        ((496.2288,1726.785,34.5161,50.2),("ARCADE",-1),("METRO",1)),
        ((472.7357,1713.613,34.9853,113.9),("ARCADE",0),("METRO",0)),
        ((435.4568,1712.8084,35.7818,135.1),("ARCADE",-1),("METRO",1)),
    ),
    "tern":(
        ((435.4568,1712.8084,35.7818,31.),("TERN HOUSE",-1),("ARCADE",0)),
        ((410.531,1728.675,36.4845,37.9),("TERN HOUSE",1),("ARCADE",-1)),
        ((410.437,1740.781,37.0209,-.3),("TERN HOUSE",0),("ARCADE",0)),
        ((410.614,1767.984,37.6996,-42.7),("TERN HOUSE",1),("ARCADE",-1)),
        ((430.1955,1767.1389,37.16,-39.3),("TERN HOUSE",-1),("ARCADE",1)),
    ),
}


def base(leg):
    points=[s[0] for s in POSTS[leg]]
    return [round(sum(x)/len(points),4) for x in zip(*(p[:3] for p in points))]


def face(q,title,direction):
    hotel=title=="TERN HOUSE"
    beam=q.lit if hotel else q.white
    ink=q.fabric if hotel else (q.cobalt if title in ("ARCADE","METRO") else q.darkport)
    # Copper frame, narrow sighting edge and a rounded tip. On both
    # faces, upright text is separated from the direction of travel.
    t=q.elevation()
    t.box(.0,.0,.057,1.813,.474,.033,ink,cut=.076,segments=4)
    t.rim(.0,.0,.073,1.764,.427,.014,.078,.013,q.brass)
    left=-1 if direction<0 else 1
    t.box(.442*left,.0,.084,.018,.331,.012,q.brass)
    q.text(title,-.201*left,-.09,.0,1.17,.18,beam)
    arrow=t.moved(.635*left,.0,.087,yaw=-90.*direction)
    arrow.box(.0,-.004,.0,.04,.253,.012,beam)
    for d in (-1.,1.):
        arrow.beam((.0,.114,.0),(.109*d,.002,.0),.036,beam,.012)


def sign(p,front,back):
    p.drum(.0,.0,1.213,.053,.053,2.55,p.bronze,10,True)
    p.taper(.0,.0,-.086,.402,.389,.102,((.0,.0),(.175,.0),(.248,.066),(.537,.097)),p.slate,True)
    for z,h in ((.171,.026),(.526,.061),(2.158,.112),(2.244,.026),(2.862,.073)):
        p.drum(.0,.0,z,.127,.126,h,p.brass,12)
    p.drum(.0,.0,2.073,.077,.077,.093,p.lit,12)
    p.box(.0,.0,2.533,1.873,.121,.538,p.bronze,True,.061,4)
    for yaw,tab in ((.0,front),(180.,back)):
        face(p.moved(z=2.533,yaw=yaw),*tab)
    for d in (-1.,1.):
        p.beam((.0,.0,2.043),(.539*d,.0,2.321),.042,p.brass,n=6)
        p.drum(.876*d,0.,2.826,.023,.023,.061,p.lit,8)
    p.drum(.0,.0,2.957,.103,.103,.128,p.lit,12)
    p.drum(.0,.0,3.038,.124,.124,.045,p.bronze,14)
    p.taper(.0,.0,3.06,.197,.197,.064,((.0,.0),(.107,.083)),p.brass)


def build(p,leg):
    x,y,z=base(leg)
    for i,((a,b,c,angle),front,back) in enumerate(POSTS[leg]):
        at=p.moved(a-x,b-y,c-z,yaw=angle)
        if leg=="tern" and not i:
            # A second blade on the same mast points up to the hotel.
            at.drum(.0,.0,3.17,.049,.049,.451,p.brass,12)
            at.box(.0,.0,3.396,1.873,.121,.538,p.bronze,True,.061,4)
            face(at.moved(z=3.396),*front)
            face(at.moved(z=3.396,yaw=180.),*back)
            continue
        sign(at,front,back)
    if leg=="crown":
        a,b,c,angle=routes.KIOSK
        public_art.express(p.moved(a-x,b-y,c-z,yaw=angle))
    if leg=="metro":
        public_art.station(p.moved(492.65-x,1728.127-y,34.58-z))
