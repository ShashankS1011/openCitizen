"""Postage starts here. A small rotary press handles the printer's side of
the exchange. At the coast a paper maker lifts handmade sheets out of
the bath and dries the proof impressions on a timber frame.
"""
from __future__ import annotations

import math

from ...sites.city_gen_v2.guesthouse import objects as obj,textiles
from ...sites.city_gen_v2.waterfront_mesh import oval
from . import crest,deck,hall,office,plan as a


EAST=-7.68
SOUTH=-12.62
DOOR_X=-13.04
DOOR_Y=-7.611


def room(p,city):
    # Quarter-height walnut rail with a glazed upper leaf and borrowed light.
    def partition(q,left,right):
        h=3.804
        for x0,x1 in ((left,-1.52),(1.52,right)):
            mid=(x0+x1)*.5
            w=x1-x0
            q.box(mid,.0,.318,w,.276,.636,p.wood,True,cut=.061)
            q.box(mid,.0,.641,w,.381,.094,p.brass)
            q.window(mid,.0,2.018,w,2.784)
            q.box(mid,.0,3.53,w,.262,.549,p.timber if city else p.cobalt,True)
            count=max(2,round(w/.884))
            for j in range(1,count):
                x=x0+j*w/count
                q.box(x,.0,2.003,.049,.144,2.723,p.bronze)
                for s in (-1.,1.):
                    q.beam((x,-.012,2.804),(x+w*.48*s/count,-.012,3.286),.055,p.brass)
            q.box(mid,.0,2.777,w,.14,.084,p.bronze)
            for s in (-1.,1.):
                q.box(mid,.151*s,3.427,w-.278,.094,.067,p.warm)
        for x in (left,-1.477,1.477,right):
            q.box(x,.0,h*.5,.218,.399,h,p.bronze,True,cut=.068)
            q.box(x,-.128,h*.5,.134,.227,h-.464,p.wood)
            for z in (.318,.617,2.854,3.477):
                q.box(x,.0,z,.274,.422,.107,p.brass,cut=.071)
        q.box(.0,.0,3.297,3.037,.297,1.021,p.wood,True)
        q.box((left+right)*.5,.0,h-.068,right-left,.551,.237,p.brass,cut=.114)
        crest.plate(q,.0,-.314,3.275,3.736,.919,
                    "PAPER LOFT" if city else "THE PRESS",p.warm,"FLIGHT COVERS")
        crest.plate(q.moved(yaw=180.),.0,-.219,3.247,3.132,.621,"GATE  03",p.cyan)

    partition(p.moved(DOOR_X,SOUTH),a.WEST-DOOR_X,EAST-DOOR_X)
    partition(p.moved(EAST,DOOR_Y,yaw=90.),SOUTH-DOOR_Y,a.PORCH-DOOR_Y)
    # A lantern canopy over the workbench with an exposed pulley track.
    for i in range(9):
        x=a.WEST+.368+1.407*i
        p.box(x,-7.181,3.798,.259,10.559,.184,p.wood,cut=.059)
        p.box(x,-7.179,3.708,.083,10.437,.051,p.brass)
        for y in (-10.854,-3.709):
            p.beam((x,y,3.889),(x,y,5.773),.043,p.steel,n=8)
        if i in (1,4,7):
            p.box(x,-6.967,3.64,.399,7.22,.177,p.trim,cut=.112)
            p.box(x,-6.969,3.529,.217,7.136,.071,p.warm)
    for yaw,x,y in ((.0,DOOR_X,SOUTH),(90.,EAST,DOOR_Y)):
        q=p.moved(x,y,.0,yaw)
        q.box(.0,.0,.013,3.013,.612,.026,p.wood,cut=.098)
        for s in (-1.,1.):
            q.box(.0,s*.277,.027,2.847,.025,.014,p.brass)
    # From outside the shop, the mail chute feeds a single portable tray.
    q=p.moved(-9.731,-12.74)
    q.taper(.0,.0,.0,1.773,.751,.146,
            [(.0,.0),(.137,.0),(.486,.078),(.871,.096),(1.021,.0)],p.wood,True)
    q.box(.0,.0,1.029,1.877,.862,.109,p.stone,True,cut=.158)
    for s in (-1.,1.):
        q.box(.631*s,.0,1.245,.084,.561,.343,p.cobalt,cut=.041)
    for i in range(4):
        office.envelope(q,-.482+.295*i,-.21,1.094+.012*i,2.5*i,1.121,i%2==1)
    crest.plate(q,.0,-.437,.554,1.317,.487,"OUTBOX",p.white)
    q.box(.0,-.391,.148,1.021,.044,.043,p.orange)
    # Character and customer face each other across the work table. Preserve
    # a side exit to the west and the east entrance out to transfer control.
    obj.archive(p,-9.147,-2.964,.0,2.191,755,5,not city)
    obj.archive(p,-17.886,-2.96,.0,2.388,923,4,city)
    desk(p,city)
    if city:
        loft(p)
    else:
        press(p)
    # Framed proofs straddle the glass wall without intersecting the lamps
    # or blocking the alley between the letterpress and drying shed.
    u=p.moved(-19.467,-3.996,yaw=90.)
    obj.painting(u,.0,-.057,2.084,2.47,1.497,73 if city else 96,lit=True)
    crest.plate(u,.0,-.077,1.039,1.472,.316,"CROWN QUAY",p.warm)
    for x in (-17.811,-9.388):
        u=p.moved(x,-2.528,3.182)
        crest.plate(u,.0,-.187,.0,1.844,.357,"COLLECTION" if city else "ARCHIVE",p.wall)
    u=p.moved(-5.162,-2.538,2.437)
    obj.painting(u,.0,-.021,.0,2.826,1.437,111 if city else 132)
    crest.plate(u,.0,-.071,-.932,2.328,.391,"STARLING POST",p.warm)
    # A simple arched brass graphic identifies the trade from the threshold.
    for i in range(14):
        x=-15.609+i*.469
        u=p.moved(x,-2.471,4.79,yaw=.0)
        u.box(.0,.0,.0,.369,.294,.734,p.wood,cut=.061)
        u.box(.0,-.183,.0,.163,.114,.503,p.brass)
    crest.plate(p,-12.671,-2.77,4.822,5.433,1.067,
                "MERIDIAN" if city else "HIGHPORT",p.white)


def desk(p,city):
    q=p.moved(-12.877,-6.276)
    q.box(.0,.0,.926,3.679,.829,.129,p.wood,True,cut=.112)
    q.box(.0,.0,.087,3.553,.698,.173,p.graphite,True,cut=.049)
    q.box(.0,.0,.499,3.114,.326,.787,p.cobalt if not city else p.indigo,True,cut=.062)
    for x in (-1.661,-1.234,1.234,1.661):
        q.drum(x,.0,.483,.112,.112,.936,p.bronze,13,True)
        for z in (.179,.817):
            q.drum(x,.0,z,.129,.129,.057,p.brass,13)
    q.box(.0,-.413,.88,3.316,.054,.041,p.brass)
    crest.plate(q,.0,-.202,.509,1.987,.457,"ARTIST PROOFS" if city else "FIRST EDITION",p.warm)
    if city:
        office.envelope(q,-.381,-.181,.996,10.,1.226,False)
        office.envelope(q,-.667,-.017,1.018,-11.,1.277,True)
        office.stamper(q,.681,-.018,.997)
    else:
        office.stamper(q,-.506,-.067,.997)
        office.packet(q,1.19,-.08,.996,6.,4)
        office.packet(q,1.436,.12,.996,-4.,2)
    obj.reading(q,.265,.0,.994,15.,p.wine if city else p.indigo)
    obj.lamp(q,-1.477,.006,.996)
    obj.cup(q,.901,.176,.994,41.)


def news(p,title,subtitle):
    """Hanging proof sheet, deckle edge and steel clasps."""
    p.elevation().box(.0,.0,.0,1.244,1.831,.026,p.hide,cut=.046)
    p.elevation().box(.0,.0,.014,1.172,1.766,.021,p.linen,cut=.023)
    p.text(title,.0,-.032,.687,1.014,.164,p.wine)
    p.text(subtitle,.0,-.032,.486,1.012,.109,p.cobalt)
    crest.bird(p,.0,-.039,.021,.666,p.indigo,p.red)
    for s in (-1.,1.):
        p.box(s*.39,-.026,.857,.176,.094,.097,p.brass,cut=.022)
        p.beam((s*.391,.0,.857),(s*.437,.0,1.416),.021,p.steel,n=8)
    for j in range(7):
        p.box(.0,-.032,-.416-j*.056,1.043 if j!=6 else .637,.01,.018,p.wood)


def press(p):
    """Horizontal drum, stepped take-up reels, feed tray and side flywheel."""
    q=p.moved(-13.781,-3.621)
    q.box(.0,.0,.211,4.736,1.236,.422,p.slate,True,cut=.179)
    q.box(.0,.0,.508,4.512,1.129,.273,p.graphite,True)
    for s in (-1.,1.):
        q.box(s*1.807,.0,1.136,.402,.931,1.483,p.cobalt,True,cut=.117)
        q.section(x=s*2.119).ring(.0,1.171,.0,.511,.511,.107,.121,p.brass,28)
        for i in range(4):
            u=q.section(x=s*2.12).moved(y=1.174,yaw=i*45.)
            u.box(.0,.0,.0,.037,.941,.047,p.bronze)
        q.section().drum(.0,1.177,s*2.179,.136,.136,.176,p.steel,16)
    q.section().drum(.0,.906,.0,.252,.252,3.271,p.bronze,26,True)
    q.section().drum(.0,1.448,.0,.281,.281,3.268,p.linen,28,True)
    for i in range(14):
        q.section().ring(.0,1.448,(i-6.5)*.216,.289,.289,.018,.039,p.indigo,18)
    q.beam((.0,-.251,1.521),(.0,-.847,.878),2.414,p.linen,.031)
    for j in range(7):
        q.beam(((j-3)*.294,-.281,1.529),((j-3)*.294,-.843,.916),.077,p.red,.012)
    for i in range(3):
        news(q.moved((i-1)*1.376,.241,2.553),("DAWN","JOURNAL","NIGHT")[i],
             ("MERIDIAN","HIGHPORT","ORBIT")[i])
    q=p.moved(-16.281,-5.566,yaw=-71.)
    for j in range(8):
        x=(j%3-1)*.376
        y=(j//3)*.349
        q.drum(x,y,.511,.147,.147,1.018-.043*(j%4),p.linen,13,True)
        q.drum(x,y,.561,.152,.152,.096,p.bronze,13)
        q.drum(x,y,.994-.022*(j%4),.057,.057,.084,p.wood,11)
    q=p.moved(-9.964,-9.847,0.,-22.)
    q.box(.0,.0,.676,1.686,.728,1.371,p.wood,True,cut=.087)
    q.box(.0,.0,1.357,1.826,.811,.116,p.timber,True,cut=.091)
    for i in range(8):
        for j in range(4):
            q.box((i-3.5)*.214,(j-1.5)*.161,1.427,.178,.13,.032,p.brass,cut=.018)
            q.box((i-3.5)*.214,(j-1.5)*.161,1.449,.141,.096,.033,p.wood)
    crest.plate(q,.0,-.417,.966,1.477,.446,"TYPE",p.warm)


def loft(p):
    """The washing trays are full. Towels hang by their top edge only."""
    q=p.moved(-13.811,-3.068)
    q.box(.0,.0,.435,4.982,1.284,.876,p.wood,True,cut=.253)
    q.box(.0,.0,.946,5.026,1.371,.211,p.stone,True,cut=.257)
    for x in (-1.634,.0,1.634):
        q.rim(x,.0,1.077,1.442,1.206,.113,.204,.077,p.bronze,4)
        q.box(x,.0,1.118,1.323,1.078,.042,p.blue,cut=.241,segments=3)
        for i in range(5):
            q.box(x,.0,1.154+i*.016,.874-.048*i,.69,.021,
                  p.linen if i%2==0 else p.stone,cut=.011)
        q.beam((x,.518,1.027),(x,.518,1.537),.064,p.brass,n=9)
        q.beam((x,.518,1.537),(x,.238,1.539),.066,p.brass,n=9)
    for j in range(6):
        q=p.moved(-16.437+j*1.025,-3.037,z=1.836)
        textiles.drop(q,-.439,.0,.861,.0,1.288,p.linen if j%2 else p.sand,.0,j)
        for s in (-1.,1.):
            q.box(.334*s,.0,1.287,.062,.114,.124,p.wood)
    p.beam((-17.117,-3.037,3.111),(-10.799,-3.037,3.111),.062,p.brass,n=9)
    q=p.moved(-9.396,-10.769)
    q.box(.0,.0,.478,1.744,.928,.956,p.timber,True,cut=.147)
    for j in range(6):
        q.box(.0,-.451,.137+j*.124,1.619,.056,.103,p.wood,cut=.022)
        for s in (-1.,1.):
            q.box(s*.453,-.491,.137+j*.124,.153,.066,.041,p.brass)
        q.box(.0,.0,.978+j*.029,1.007,.751,.032,p.linen if j%2==0 else p.stone)
    deck.palm(p,-17.874,-5.336,1.843,325)
    q=p.moved(-18.49,-9.649,2.136,71.)
    news(q,"TIDE","CROWN PIER")
    q.beam((-.64,.0,1.416),(.64,.0,1.416),.054,p.brass,n=8)
    q.beam((.0,.0,1.416),(.0,.0,3.692),.036,p.bronze,n=8)


def planet(p):
    """Globe and inlaid flight path along the edge of the glass overlook."""
    # Two brass meridians support the hanging relief. The southern view
    # remains open over the whole well, including the entrance aisle.
    q=p.moved(-14.584,-18.009,4.249)
    obj.globe(q,.739,p.blue)
    for a0 in (11.,84.):
        q.moved(yaw=a0).elevation().ring(.0,.0,.0,.883,.883,.039,.071,p.brass,42)
    q.beam((.0,.0,.749),(.0,.0,1.557),.059,p.brass,n=9)
    q.ring(.0,.0,.023,1.117,1.117,.061,.062,p.steel,36)
    for j in range(17):
        a0=j*360/17
        u=q.moved(yaw=a0)
        u.drum(1.114,.0,.074,.042,.042,.046,p.warm if j%6 else p.white,9)
    for x,y,angle in ((-18.242,-13.181,11.),(-11.235,-14.472,-18.)):
        q=p.moved(x,y,.0,angle)
        q.box(.0,.0,.547,.897,.472,1.094,p.wood,True,cut=.093)
        crest.plate(q,.0,-.264,.838,.812,.353,"ARDEN",p.white)
    q=p.moved(-17.009,-10.672)
    # Short film rack with an adjacent seated rest.
    obj.archive(q,.0,.0,.0,2.811,382,3,False)
    crest.plate(q,.0,-.264,1.992,2.555,.487,"FLIGHT LOGS",p.warm)


def mural(p):
    """Inlaid tidal compass and suspended parcel boats above the harbour."""
    q=p.moved(*hall.WELL)
    q.drum(.0,.0,.021,3.231,3.231,.024,p.cobalt,52)
    for r in (.492,1.341,2.117,2.792,3.156):
        q.ring(.0,.0,.038,r,r,.037,.016,p.brass,48)
    for i in range(16):
        v=q.moved(yaw=22.5*i)
        for s in (-1,1):
            pts=((.093,.0,.052),(.811,.212*s,.052),(2.071 if i%2 else 2.612,.0,.052))
            v.face(pts[::-s],p.hull if s==1 else p.timber)
        for r in (2.989,2.941):
            v.box(r,.0,.037,.061,.027,.023,p.brass)
    for index,word in enumerate(("N","W","S","E")):
        q.moved(yaw=90.*index).label(word,.0,2.564,.059,.441,.477,p.hull)
    # Suspended mail packet boats under a common rail.
    for i in range(6):
        x=-18.772+1.753*i
        y=-18.631+1.261*math.cos(i)
        z=3.217+.469*math.sin(i)
        u=p.moved(x,y,z,21.*math.sin(i))
        u.taper(.0,.0,.0,1.185,.437,.182,
                [(.0,.124),(.091,.047),(.192,.0)],p.wine if i%2 else p.cobalt,n=4)
        u.box(.0,.0,.21,.933,.359,.046,p.timber,cut=.103)
        u.beam((.0,.0,.193),(.0,.0,1.152),.033,p.brass,n=9)
        for s in (-1.,1.):
            cloth=[(s*.039,.0,.337),(s*.472,.0,.314),(s*.036,.0,1.062-.207*(s<0.))]
            u.face(cloth,p.linen if s<0. else p.orange)
            u.face(cloth[::-1],p.linen if s<0. else p.orange)
        u.beam((.0,.0,1.151),(.0,.0,a.AIR-z-.347),.014,p.brass,n=7)
    obj.archive(p,-16.658,-11.552,.0,2.604,290,3,True)

