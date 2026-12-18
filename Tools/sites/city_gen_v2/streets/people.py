"""The Folio run, Third Bell and the Letter Room.

All positions in metres, at the feet. Each circuit starts and ends at its
ordinary standing post. Seconds=0 means turn there without stopping.
"""
from __future__ import annotations

from . import routes as r
from ..guesthouse.layout import spot,heading


def posts():
    origin=(.0,.0,.0,.0)
    def post(name,role,at,yaw,pose="stand",visits=()):
        return spot(name,role,at,yaw,pose,visits,origin)

    # Roster numbers 11000 through 11002. Keep the order for saved
    # introductions, the scientist's coat and independent local stories.
    yield post("Folio archivist","scientist",r.LIBRARIAN,270.,"serve_side")
    yield post("Third Bell buyer","merchant",r.TEA_BUYER,270.,"serve_side")
    yield post("Mail dispatcher","trader",r.POSTAL,180.,"serve_side")

    # Different starting corners and offsets on the painted strips. No
    # two circuits cut across the signal base or through the Folio van.
    # Leave a third line on the zebra for a 68 cm-wide visitor moving
    # between the inner and outer lines while both are in use.
    for name,role,start,sign,offset,wait in (
            ("Day reader","traveller",0,1,1.,6.),("Office runner","worker",1,-1,-.51,4.),
            ("Arts student","meridian_citizen_a",2,1,1.,4.),("Late edition","traveller",3,-1,-.51,8.),
            ("Museum visitor","traveller",4,-1,1.,5.),("Court usher","worker",6,1,-.51,6.)):
        second=start>=4
        path=r.SECOND if second else r.PAINT
        poses=[]
        for j in range(4):
            k=(start+j*sign)%4
            x,y,z=path[k]
            point=(round(x+(offset if k in (1,2) else -offset),3),
                   round(y+(offset if k>1 else -offset),3),z)
            yaw=(k*90.+(90. if sign<0 else .0))%360.
            poses.append((point,yaw,wait+j if j!=2 else 2.7))
        yield post(name,role,*poses[0][:2],visits=poses[1:])

    yield post("Paper vendor","trader",(376.296,892.335,11.637),324.)
    yield post("Headline reader","traveller",(379.514,891.956,11.645),114.,
               visits=[((382.13,891.946,11.655),174.,3.5),((384.198,891.947,11.649),56.,7.43)])

    # The lower shelves, west alcove and press floor are separate
    # destinations. No ordinary seat occupies a service position.
    yield post("Bookbinder","meridian_citizen_a",(421.47,919.066,13.73),76.,"social")
    yield post("Folio donor","traveller",(423.118,918.926,13.73),144.,"social")
    yield post("Reader","traveller",(418.344,908.366,13.73),180.,visits=[
        ((418.445,911.117,13.73),182.,8.),((418.463,912.771,13.73),188.,4.)
    ])
    yield post("News collector","pilot",(426.632,911.116,13.73),183.,visits=[
        ((425.966,911.178,13.73),158.,6.),((426.023,913.299,13.73),197.,5.),
        ((426.637,913.158,13.73),242.,.0)
    ])
    yield post("Chart restorer","traveller",(437.584,918.913,17.71),83.,visits=[
        ((439.471,918.948,17.71),91.,3.),((440.795,918.84,17.71),98.,8.)
    ])
    yield post("Gallery reader","meridian_citizen_a",(420.134,918.886,17.71),80.)

    # Patio regulars leave the trunk path open between the market, the
    # viaduct stair and the tasting table. The waiter takes the side door.
    yield post("Tea porter","worker",(-337.948,814.557,23.64),127.,visits=[
        ((-340.436,815.785,23.64),194.,.0),((-343.532,815.679,23.706),140.,.0),
        ((-345.517,815.661,23.706),103.,5.),((-343.757,815.609,23.706),.0,.0),
        ((-340.16,815.639,23.64),.0,.0)
    ])
    yield post("Infusion specialist","traveller",(-355.913,817.591,23.706),111.,visits=[
        ((-353.593,817.796,23.706),144.,4.),((-354.988,818.213,23.706),151.,4.)
    ])
    yield post("Tea regular","pilot",(-348.587,803.696,23.64),98.,"social")
    yield post("Tea seller","merchant",(-347.531,805.239,23.64),260.,"social")
    yield post("Gatherer","traveller",(-354.439,805.745,23.64),79.,visits=[
        ((-353.032,805.602,23.64),271.,3.),((-351.377,805.693,23.64),88.,4.)
    ])

    yield post("Letter carrier","worker",(-55.914,354.973,3.706),12.,visits=[
        ((-56.974,355.069,3.706),14.,4.),((-57.892,353.691,3.706),17.,6.)
    ])
    yield post("Postal customer","traveller",(-60.125,341.701,3.706),4.,visits=[
        ((-60.083,343.715,3.706),17.,6.),((-60.122,345.258,3.706),336.,4.)
    ])
    yield post("Parcel pilot","pilot",(-63.503,359.746,3.64),334.,"social")
    yield post("Port runner","traveller",(-61.814,358.911,3.64),131.,"social")
    yield post("Parcel bay","traveller",(-69.54,351.22,3.94),63.,visits=[
        ((-69.384,353.285,3.94),4.,5.),((-69.414,354.814,3.943),114.,8.)
    ])


def marks():
    for key,at,angle,name in (
        ("archive",r.SOUTHWEST,38.,"Archive Crossing"),
        ("library",r.CENTRAL,90.,"Arden Library"),
        ("reading",r.WEST_WING[-2],74.,"Public reading room"),
        ("gallery",r.GALLERY[-3],155.,"Folio press gallery"),
        ("dispatch",r.LETTER[0],13.,"The Letter Room"),
        ("mail",r.DIAL[1],333.,"Highport mail tube"),
        ("porch",r.TEA[0],171.,"Third Bell Tea"),
        ("tasting",r.TASTING[1],238.,"The tasting tins")):
        yield "street_"+key,dict(point=at,facing=heading(angle),note=name)

