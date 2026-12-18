"""Common assembly and circulation for the paired freight terminals."""
from __future__ import annotations

from . import desks, dimensions as a, exchange
from ..parts import package


def exchange_hall(p):
    exchange.stage(p)
    desks.fit(p)


def extend(m):
    ex=m.end_x
    X=ex+a.X
    Y=a.Y
    m.floor("od01_tea",a.WEST_CANTEEN,68.,room="rim_tea")
    m.floor("od01_post",ex+a.EAST_OFFSET,68.,room="post_office")
    m.floor("od01_gatewest",-79.376,71.25)
    m.floor("od01_gateeast",ex-5.284,71.25)
    for x,pid in ((-65.461,"od01_mapwest"),(ex-11.452,"od01_mapeast")):
        m.floor(pid,x,73.954)
        m.floor(m.source(58),x,73.121)
    m.floor("od01_exchange",X,Y,room="dispatch")
    for i,x in enumerate(a.BAYS):
        m.floor("od01_cradle",X+x,Y+a.DEPTH,room=f"tender_{i+1:02}")
    m.site["dispatch"]=dict(
        origin_m=[X,Y],clock_m=list(a.CLOCK),bays_x_m=list(a.BAYS),
        panel_y_m=a.READER_Y,standby_y_m=a.DOCK_Y,tender=package("od01_tender"))


def dress(m):
    X=m.end_x+a.X
    def furnishing(index,x,y,yaw=.0):
        return m.floor(m.source(index),X+x,a.Y+y,yaw)
    # Incoming crates are screened in the far corner. A dolly is loaded
    # in the second aisle, away from the visitors' station and bay readers.
    furnishing(104,-30.17,5.615,90.)
    furnishing(119,-27.418,1.991,-7.)
    furnishing(119,-24.566,2.074,9.)
    furnishing(116,-28.073,5.741,177.)
    furnishing(119,-23.263,5.424,88.)
    furnishing(118,-20.191,1.312,180.)
    furnishing(103,-19.681,5.411,-5.)
    furnishing(117,-25.041,8.36,12.)
    furnishing(121,-28.742,9.539,4.)
    # Shaded passenger lounge overlooking the platform.
    furnishing(58,-11.715,6.84)
    furnishing(83,-15.406,4.713,62.)
    furnishing(83,-7.825,4.415,-61.)
    furnishing(90,-15.501,7.32,37.)
    furnishing(90,-7.655,7.387,-29.)
    furnishing(91,-5.371,1.769,.0)
    furnishing(58,5.804,15.223,-90.)
    furnishing(90,5.764,18.957,28.)


def lights(m,lamp,white,ivory,sea,honey):
    for x,c in ((a.WEST_CANTEEN,ivory),(m.end_x+a.EAST_OFFSET,white)):
        lamp("stall",x+.759,68.663,2.331,1927,3.983,c,.38)
        lamp("shelf",x-1.727,65.935,3.48,2512,5.37,c)
    for x,c in ((-79.376,ivory),(m.end_x-5.284,sea)):
        lamp("eaves",x,71.25,3.642,2797,7.221,c)
    for x in (-65.461,m.end_x-11.452):
        lamp("rail_map",x,72.739,3.498,2637,5.19,ivory)
    X,Y=m.end_x+a.X,a.Y
    lamp("dispatch",X+1.933,Y+6.123,2.42,1866,4.577,ivory,.391)
    lamp("door",X+.07,Y-1.741,3.127,2691,6.49,honey)
    for i,x in enumerate((*a.BAYS,4.233)):
        lamp("sort",X+x,Y+4.622,5.243,7493,10.23,white if i==0 else ivory)
        lamp("load",X+x,Y+14.127,5.262,7827,10.89,ivory if i==2 else white)
        if i<3:
            lamp("dock_light",X+x,Y+23.734,3.8,5733,10.939,sea)


def contacts(m,entry,stand,fronts):
    ex=m.end_x
    X,Y=ex+a.X,a.Y
    tea=a.WEST_CANTEEN
    post=ex+a.EAST_OFFSET
    entry("rim_tea",tea,69.352,.0,-1.)
    entry("post_office",post,69.343,.0,-1.)
    entry("dispatch",X+a.CLOCK[0],Y+a.CLOCK[1]-a.WAIT,.0,1.)
    entry("freight_desk",X+a.MANAGER[0],Y+5.89,.0,1.)
    for i,x in enumerate(a.BAYS):
        entry(f"release_{i+1:02}",X+x,Y+a.READER_Y-a.WAIT,.0,1.)
    # Appended after the original 32. Queue anchors all face the counter.
    stand("tea_keeper","barkeep",tea,67.04,.0,1.)
    stand("postmistress","trader",post,67.019,.0,1.)
    stand("parcel_intake","merchant",X+a.MANAGER[0],Y+a.MANAGER[1],.0,-1.)
    stand("freight_handler","worker",X-23.238,Y+7.256,.31,-1.)
    stand("traveller","pilot",X-10.168,Y+2.427,.318,-1.)
    stand("mail_courier","pilot",post-2.454,69.427,.31,-1.)
    stand("tea_guest","worker",tea-2.419,69.336,.38,-1.)
    fronts.update({
        "tea_keeper":[(tea+1.343,69.359),(tea-1.099,69.326)],
        "postmistress":[(post-1.119,69.47),(post+1.161,69.369)],
        "parcel_intake":[(X+1.939,Y+5.882),(X+3.559,Y+5.793)]})


def aisles(m,route):
    ex=m.end_x
    X,Y=ex+a.X,a.Y
    route("tea_counter",(-77.318,70.741),(-74.343,70.08),(-71.824,70.108),(-70.34,72.191))
    route("parcel_counter",(ex-25.33,71.868),(ex-19.154,71.004),(ex-13.669,69.683),
          (ex-10.978,69.989),(ex-2.433,71.552))
    route("dispatch_threshold",(ex+3.298,71.341),(X-1.334,74.617),
          (X-.712,78.211),(X+.031,81.873),(X,84.771),(X-.337,87.258))
    route("incoming_goods",(X-.337,87.258),(X-2.916,Y+5.148),(X-3.329,Y+8.933),
          (X-3.431,Y+12.183),(X-9.211,Y+12.302),(X-14.,Y+12.183),
          (X-20.201,Y+12.112),(X-25.,Y+12.183),(X-25.,Y+15.23))
    route("intake",(X-.337,87.258),(X+2.251,Y+4.323),(X+2.761,Y+5.66))
    route("parts",(X-14.,Y+12.183),(X-14.,Y+13.946),(X-14.,Y+15.23))
    route("supplies",(X-3.431,Y+12.183),(X-3.136,Y+13.713),(X-3.,Y+15.23))
    route("bag_check",(X-20.201,Y+12.112),(X-19.949,Y+8.981),(X-19.123,Y+7.141))
    route("waiting_area",(X-9.211,Y+12.302),(X-5.178,Y+8.252),(X-5.597,Y+4.314),
          (X-8.553,Y+2.227),(X-12.145,Y+2.361),(X-11.922,Y+4.669))
