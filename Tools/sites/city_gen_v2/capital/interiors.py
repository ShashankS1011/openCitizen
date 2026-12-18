"""Passenger information, ticket desks, lighting and the Lantern Room."""
from __future__ import annotations

from .motifs import arrow, light, sign
from .plan import BASE, COUNTER, DECK, FLOORS, LOFT, NAMES, UPPER, reader


def reception(p):
    """Timber deck with a brass plinth, punched fluting and glazed maps."""
    p.taper(.0,.0,.0,4.239,.901,.267,[(.0,.041),(.11,.0),(.198,.033),(.259,.097)],p.bronze,True,4)
    p.box(.0,.0,.621,3.972,.688,.802,p.wood,True,cut=.186,segments=3)
    p.box(.0,.0,.97,4.093,.791,.098,p.brass,cut=.162,segments=3)
    p.taper(.0,.0,.996,4.397,.979,.236,[(.0,.027),(.033,.0),(.094,.0),(.101,.006)],p.stone,True,4)
    for i in range(-14,15):
        p.box(i*.122,-.35,.616,.061,.094,.571,p.timber,cut=.021)
    p.box(.0,-.398,.909,3.667,.061,.035,p.warm)
    sign(p.moved(y=-.441,z=.622),"PORT  OFFICE",2.343,.403)
    for side in (-1.,1.):
        q=p.moved(side*1.13,-.031,1.096,side*14.)
        q.box(.0,.0,.023,.429,.424,.042,p.slate,cut=.071)
        q.drum(.0,.0,.153,.046,.046,.261,p.bronze,12)
        t=q.elevation(.0,.0,.338)
        t.box(.0,.0,.0,.527,.349,.071,p.graphite,cut=.046,segments=3)
        t.box(.0,.0,.043,.461,.311,.037,p.cobalt,cut=.033)
        for j in range(6):
            t.box(-.03,.094-j*.037,.064,.218+.083*(j%3),.014,.009,p.cyan if j<2 else p.steel)
        t.box(.0,.0,-.037,.46,.302,.022,p.slate,cut=.033)
        t.box(.0,.0,-.051,.131,.029,.016,p.brass)
    for j in range(5):
        q=p.moved(.619,-.066,1.099+.018*j,j*6.)
        q.box(.0,.0,.009,.274,.228,.017,p.wine if j%2 else p.blue,cut=.015)
        q.box(.0,-.119,.009,.235,.013,.011,p.linen)
    q=p.moved(-.238,-.167,1.099)
    q.box(.0,.0,.026,.316,.226,.059,p.tire,cut=.043)
    q.label("CQ",.0,.0,.059,.186,.112,p.warm)
    q.box(.0,.097,.061,.252,.017,.019,p.cyan)
    for side in (-1.,1.):
        q=p.moved(2.32*side,.026,.0)
        q.drum(.0,.0,.158,.234,.234,.316,p.steel,16,True)
        q.drum(.0,.0,1.946,.079,.079,3.716,p.bronze,16,True)
        q.drum(.0,.0,3.486,.147,.147,.371,p.timber,16)
    p.box(.0,.0,3.873,5.047,.497,.381,p.wood,cut=.094)
    sign(p.moved(y=-.189,z=3.237),"HARBOUR  OFFICE",4.738,.969)
    for side in (-1.,1.):
        p.box(2.44*side,-.123,3.102,.227,.237,.91,p.steel,cut=.048)
        p.box(2.44*side,-.243,3.104,.119,.064,.839,p.warm)
    light(p,.0,-.334,2.706,4.168)
    # The back wall has pressure drawers, empty bays and an active chart.
    rear=p.moved(y=4.723)
    rear.box(.0,.0,1.446,7.731,.697,2.892,p.timber,True,cut=.146)
    rear.box(.0,-.038,2.911,7.84,.799,.111,p.brass,cut=.081)
    for side in (-1.,1.):
        x=side*2.866
        for j in range(6):
            z=.319+.426*j
            rear.box(x,-.357,z,1.718,.151,.383,p.wood,cut=.038)
            rear.box(x,-.467,z+.067,.673,.068,.041,p.brass)
            rear.box(x,-.438,z-.046,.341,.039,.09,p.linen)
            rear.box(x,-.469,z-.046,.23,.029,.031,p.graphite)
    sign(rear.moved(y=-.381,z=2.534),"PILOT  REGISTRY",3.431,.482)
    rear.box(.0,-.381,1.342,3.504,.187,1.816,p.cobalt,cut=.021)
    for j,name in enumerate(NAMES):
        y=1.946-j*.268
        rear.text(f"{j+1:02}   "+name.upper(),-.823,-.49,y,1.558,.128,p.white)
        for i in range(7):
            rear.box(.194+i*.192,-.487,y,.142,.034,.051,p.cyan if i<(j*3+5)%7 else p.slate)
    rear.box(.0,-.646,.263,3.743,.746,.49,p.wood,True,cut=.066)
    rear.box(.0,-.872,.534,3.864,.337,.069,p.steel,cut=.037)


def sun(p):
    # Cantilevered canopy above a central observation bar. Keep the same
    # three chairs, coasters, work top and drink service as Sundial.
    for x in (-2.392,2.392):
        p.box(x,1.469,2.043,.228,.463,4.086,p.timber,True,cut=.048)
        p.box(x,1.248,1.87,.057,.076,3.711,p.brass)
        p.box(x,.819,3.781,.23,2.621,.346,p.wood,cut=.061)
        p.beam((x,1.277,2.394),(x,-.311,3.732),.072,p.bronze,n=12)
        p.drum(x,-.251,5.539,.049,.049,3.399,p.steel,12)
    for j in range(11):
        x=(j-5)*.436
        p.box(x,.619,4.041,.361,2.941,.269,p.wood,cut=.055)
    p.box(.0,-.486,3.992,6.172,.422,.49,p.bronze,cut=.051)
    sign(p.moved(y=-.671,z=3.471),"THE   LANTERN   ROOM",6.256,1.029,back=p.indigo,lit=p.warm)
    light(p,.0,-.746,2.899,5.611)
    sign(p.moved(y=.807,z=2.717),"SPICE  PIER",3.782,.397,back=p.indigo,lit=p.white)
    # Angled brass rings and planets orbit a stationary lantern.
    globe=p.moved(y=-8.17,z=4.219)
    for i in range(5):
        a=18.+i*32.
        q=globe.moved(yaw=a).elevation()
        q.ring(.0,.0,.0,2.744-.217*i,1.537-.144*i,.074,.082,p.brass if i!=1 else p.white,64)
        s=(-1)**i
        q.drum((2.714-.214*i)*s,.0,.0,.141,.141,.158,p.warm,20)
    globe.drum(.0,.0,1.776,.052,.052,2.831,p.steel,10)
    globe.drum(.0,.0,.0,.483,.483,.789,p.warm,24)
    for i in range(6):
        globe.ring(.0,.0,-.339+i*.133,.658,.658,.201,.045,p.bronze,24)


def wayfinding(p):
    # Twin faces, floor-weighted route boards. Labels describe the three
    # real stops in sequence so a return via the top floor is predictable.
    for h in FLOORS:
        q=p.moved(-61.811,-3.153,h,41.)
        q.box(.0,.0,.121,2.281,.749,.242,p.slate,True,cut=.163,segments=3)
        q.box(.0,.0,1.517,1.867,.186,2.807,p.timber,True,cut=.074)
        q.box(.0,-.079,1.557,1.771,.114,2.467,p.indigo)
        sign(q.moved(y=-.126,z=2.611),"LIFT",1.958,.593)
        for i,name in enumerate(("PIER","BERTHS","LOUNGE")):
            z=.848+.521*i
            tint=p.warm if h==FLOORS[i] else p.white
            q.text(f"0{i+1}",-.587,-.154,z,.341,.182,tint)
            q.text(name,.208,-.154,z,.952,.156,tint)
            q.box(.0,-.143,z-.233,1.489,.026,.012,p.brass)
    # The raised ticket readers are around the turn from the lift.
    for i,name in enumerate(NAMES):
        x,y,z=reader(i)
        q=p.moved(x-.675,y,z,90.)
        q.box(.0,.0,1.821,2.886,.291,3.741,p.cobalt,True,cut=.105)
        q.box(.0,.147,3.367,2.933,.261,.498,p.slate)
        sign(q.moved(y=-.234,z=2.792),f"{i+1:02}  "+name.upper(),2.936,.741)
        light(q,.0,-.619,2.348,2.567)
        q.box(.0,-.521,2.376,2.901,.971,.116,p.brass,cut=.059)
        q.box(.0,-.22,3.371,1.717,.051,.067,p.cyan)
    q=p.moved(-62.791,-13.533,DECK+4.268,90.)
    sign(q,"EXPRESS   TO   BERTHS",7.84,1.136)
    for x in (-3.448,3.448):
        q.box(x,.0,1.783,.082,.082,2.467,p.steel)
    q=p.moved(-58.171,-22.924,DECK+1.768,180.)
    sign(q,"TO  APRON",2.468,.709)
    # Identification seen on stepping out of the car.
    for i,name in enumerate(("SPICE  PIER","DEPARTURES","LANTERN  ROOM")):
        q=p.moved(-54.014,1.353,FLOORS[i]+4.293,-90.)
        sign(q,name,4.437,.847)
        back=q.moved(y=.146,yaw=180.)
        sign(back,"LANTERN  LIFT",4.276,.784)
        for side in (-1.,1.):
            q.box(side*1.683,.053,1.521,.066,.089,2.394,p.brass)
    sign(p.moved(-48.672,-22.917,DECK+2.636,180.),"FERRIES",2.514,.486)
    arrow(p,-48.616,-22.848,DECK+2.166,False)


def furniture(p):
    reception(p.moved(*COUNTER,BASE))
    sun(p.moved(*UPPER,LOFT))
    wayfinding(p)

