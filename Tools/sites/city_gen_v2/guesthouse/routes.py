"""Metric links and resident errands. Room interiors are private, so the
shared routing graph stops at the corridor side of each suite entrance."""
from __future__ import annotations

from .plan import (
    BATH,CLERK,DESK,DIVIDE,DOWN_X,EAST,ENTRANCE,GUEST,HALF,HALL,HEIGHT,
    KITCHEN,LINEN,PASSAGE,PILLOW,ROOMS,ROOF,STAIR,UP_X,WORKSHOP,shell
)


def landing(floor):
    z=HEIGHT*floor
    if floor==0:
        yield "foyer",[ENTRANCE,(.0,-4.84,.0),DESK]
        yield "lobby",[DESK,(2.846,-1.934,.0),(2.846,HALL,.0)]
        yield "breakfast",[(.0,-4.84,.0),(-3.819,-4.84,.0),(-6.449,-4.404,.0)]
        yield "club",[(.0,-4.84,.0),(4.198,-4.84,.0),(5.812,-4.922,.0)]
        yield "works",[(KITCHEN.x,HALL,.0),KITCHEN.point,(KITCHEN.x,5.06,.0),(-6.781,6.351,.0)]
        yield "wash",[(LINEN.x,HALL,.0),LINEN.point,(LINEN.x,6.091,.0),(.0,6.025,.0)]
        nodes=(KITCHEN.x,LINEN.x,2.846,UP_X)
    elif floor==1:
        nodes=(-PASSAGE,-1.371,PASSAGE,UP_X,DOWN_X)
        yield "library",[(-1.371,HALL,z),(-1.371,4.349,z),(-1.29,6.327,z)]
        yield "tables",[(-1.371,4.349,z),(-5.21,4.349,z),(-5.231,5.197,z),(-6.866,5.197,z)]
    elif floor==2:
        nodes=(-PASSAGE,WORKSHOP.x,PASSAGE,UP_X,DOWN_X)
        yield "photo",[(WORKSHOP.x,HALL,z),WORKSHOP.point,(WORKSHOP.x,5.193,z),(.337,6.247,z)]
    else:
        yield "lido",[(DOWN_X,HALL,z),(DOWN_X,.0,z),(2.314,-.323,z),(-2.537,-1.41,z)]
        yield "sea_view",[(-2.537,-1.41,z),(-4.834,-3.181,z),(-5.144,-4.995,z)]
        yield "shade",[(2.314,-.323,z),(1.633,3.461,z),(-1.956,3.557,z)]
        return
    yield f"hall{floor}",[(x,HALL,z) for x in nodes]
    yield f"flight{floor}",[(UP_X,HALL,z),(UP_X,STAIR,z),(UP_X,HALF,z+HEIGHT*.5),
                       (UP_X,7.943,z+HEIGHT*.5),(DOWN_X,7.943,z+HEIGHT*.5),
                       (DOWN_X,HALF,z+HEIGHT*.5),(DOWN_X,STAIR,z+HEIGHT),(DOWN_X,HALL,z+HEIGHT)]


def public():
    for i in range(4):
        yield from landing(i)


def room(code):
    def at(x,y):
        return shell(code,x,y)
    yield f"checkin_{code}",[at(PASSAGE,HALL),at(PASSAGE,DIVIDE),at(PASSAGE,-.994),
                    at(PASSAGE,-4.538),at(PASSAGE,-6.798)]
    yield f"wash_{code}",[at(PASSAGE,-.994),at(BATH,-.994),at(7.368,-.917),at(7.368,-.204)]
    yield f"shower_{code}",[at(7.368,-.917),at(7.361,-1.797),at(8.774,-1.794)]
    yield f"sleep_{code}",[at(PASSAGE,-4.538),at(PILLOW,-4.538),
                           at(1.789,-4.538),at(1.639,-2.512)]
    yield f"chest_{code}",[at(1.789,-4.538),at(1.823,-6.858)]
    yield f"salon_{code}",[at(PASSAGE,-4.538),at(5.638,-5.637),at(7.776,-5.695),at(8.196,-5.695)]
    if code in (201,302):
        yield f"album_{code}",[at(7.776,-5.695),at(7.776,-6.066)]


def posts(index):
    # Keep the original Crown Quay clerk's ID (at initial spot 76). Each
    # branch gets a desk, a rotating pair of crew roles and local residents.
    if index:
        yield "Guest book","merchant",CLERK,-90.,"serve_side",[]
    if index%3==0:
        yield "Galley shift","trader",(-7.727,6.209,.0),177.,"stand",[
            ((-7.247,7.139,.0),89.,14.726),((-5.92,6.047,.0),-3.,9.521)]
        yield "Early table","pilot",(-6.436,-3.996,.0),162.,"stand",[
            ((-6.306,-2.266,.0),164.,13.19),((-5.667,-2.114,.0),-18.,10.927)]
    if index%3==1 or not index:
        yield "Clean linen","traveller",(-.932,6.187,.0),165.,"stand",[
            ((.757,6.538,.0),89.,10.062),((2.997,6.732,.0),99.,7.781),
            ((2.614,5.616,.0),-95.,8.96)]
        yield "Tide tables","merchant",(-3.623,5.448,HEIGHT),-137.,"stand",[
            ((-3.539,6.427,HEIGHT),174.,15.7),((-3.641,5.147,HEIGHT),-134.,9.014)]
    if index%3==2 or not index:
        yield "Darkroom","engineer",(-3.177,6.447,HEIGHT*2.),104.,"stand",[
            ((-4.713,6.432,HEIGHT*2.),91.,13.822),((-4.385,5.247,HEIGHT*2.),-98.,9.694)]
        yield "Roof garden","traveller",(1.311,6.314,ROOF),106.,"stand",[
            ((2.934,6.851,ROOF),41.,19.043),((2.731,4.214,ROOF),161.,11.741)]
    if index%4==0:
        yield "League navigator","pilot",(5.773,-3.808,.0),-8.,"social",[]
        yield "Pilot on leave","traveller",(7.483,-3.983,.0),164.,"social",[]
    elif index%4==1:
        yield "Atlas Walk club","traveller",(6.965,-3.195,.0),-83.,"stand",[
            ((5.833,-4.423,.0),-63.,8.92),((7.882,-3.21,.0),-31.,11.331)]


def marks():
    yield "street",(.0,-11.33,.0),90.,"Tern House"
    yield "desk",DESK,90.,"Tern House reception"
    yield "breakfast",(-6.321,-4.823,.0),171.,"Breakfast salon"
    yield "club",(5.789,-4.883,.0),-42.,"Pilots club"
    yield "library",(-1.344,5.192,HEIGHT),133.,"Reading room"
    yield "studio",(.337,6.146,HEIGHT*2.),90.,"Photo lab"
    yield "garden",(-2.537,-1.41,ROOF),131.,"Tern House roof"
    for code in ROOMS:
        yield str(code),shell(code,PASSAGE,HALL),-90.,f"Outside room {code}"


def lights():
    # Local lumens and short attenuation per physical fitting. Spawn only
    # with the building, so distant guest houses carry no lighting tick.
    soft=(1.,.717,.451)
    bright=(.851,.926,1.)
    for xyz,power,r in (
            ((.0,-2.774,2.724),6740,4.982),((.0,-6.683,3.026),4840,4.344),
            ((-6.732,-4.547,2.735),3870,5.275),((6.986,-4.63,2.768),3760,5.75),
            ((-6.341,6.13,2.693),3350,4.661),((.761,6.19,2.643),3890,4.891),
            ((-4.762,3.566,ROOF+2.659),3760,5.787),
            ((7.469,6.031,ROOF+2.983),2250,4.758),
            ((8.087,1.319,ROOF+2.393),1940,4.442)):
        yield xyz,power,r,soft,.33
    for floor in range(3):
        z=floor*HEIGHT
        for x in (-6.219,.0,6.678):
            yield (x,HALL,z+3.128),3270,4.41,soft,.41
        yield (7.54,7.751,z+4.14),2160,4.124,soft,.32
    for x in (-6.273,1.611):
        yield (x,6.181,HEIGHT+2.712),3280,4.723,soft,.41
    yield (.44,6.144,HEIGHT*2.+2.78),3900,4.245,bright,.33
    yield (-5.786,6.28,HEIGHT*2.+2.734),3730,4.819,(1.,.44,.237),.4
    for code in ROOMS:
        for x,y,z,power,r,colour in (
                (7.769,-5.823,2.549,3020,4.212,soft),
                (4.397,-1.117,3.132,1450,3.679,soft),
                (1.623,-4.733,2.72,3850,5.119,soft)):
            yield shell(code,x,y,z),power,r,colour,.32
        # Use the active guest's case and basin fixtures instead of
        # lighting the enclosed bathrooms of both occupied suites.
        if code in GUEST:
            yield shell(code,7.741,-.821,3.144),2760,3.883,bright,.32
            yield shell(code,4.383,-6.771,2.79),2310,3.87,soft,.23

