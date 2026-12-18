"""Passenger services and loading areas on the five existing capital berths."""
from __future__ import annotations

import math

from ..capital.plan import BASE, BERTHS, DECK, FRAME, LOFT, MAIN_Y, PIER_Y, RIBS, X, world
from .craft import panel

# These are only installed on an existing Capital Quay.
PARTS=("parcels","porter","apron","mast","luggage","fronds")
OFFICES=((-66.459,-29.925,.0),(-163.139,-29.918,.0),(-307.214,-29.957,.0),(-403.717,-29.983,.0))


def case(p,colour,length=.81,deep=.454,height=.543):
    p.box(.0,.0,height*.5,length,deep,height,colour,True,cut=.056,segments=2)
    p.box(.0,.0,height*.623,length+.013,deep+.013,.031,p.brass,cut=.059,segments=2)
    for x in (-.351*length,.351*length):
        p.box(x,.0,height*.5,.062,deep+.025,height+.007,p.tire)
        p.box(x,-deep*.5-.023,height*.573,.08,.033,.117,p.steel)
        p.box(x,-deep*.5-.046,height*.588,.032,.018,.056,p.bronze)
    p.box(.0,.0,height+.036,.184,.041,.049,p.tire)
    for x in (-.082,.082):
        p.box(x,.0,height+.017,.027,.036,.034,p.steel)
    p.box(.063,-deep*.5-.022,height*.338,.174,.014,.117,p.wall)
    for j in range(4):
        p.box(.081+.013*j,-deep*.5-.034,height*.332,.006,.009,.086,p.black)


def luggage(p):
    """A small two-tier hotel trolley with a worn brass frame."""
    for x in (-.646,.646):
        for y in (-.304,.304):
            w=p.elevation(x,y,.138)
            w.drum(.0,.0,.0,.136,.136,.095,p.tire,14)
            w.drum(.0,.0,.0,.092,.092,.104,p.brass,12)
            p.box(x,y,.236,.053,.121,.22,p.steel)
        p.drum(x,.0,1.019,.037,.037,1.44,p.brass,10)
        p.beam((x,.0,1.734),(x*.821,.0,1.866),.077,p.brass,n=8)
    p.beam((-.535,.0,1.866),(.535,.0,1.866),.077,p.brass,n=8)
    p.box(.0,.0,.345,1.551,.831,.128,p.graphite,True,cut=.123)
    p.box(.0,.0,.412,1.519,.796,.048,p.wine,cut=.096)
    case(p.moved(-.174,.109,.438,-4.),p.woodgrain,.977,.49,.444)
    case(p.moved(-.086,.061,.891,7.),p.indigo,.866,.382,.382)
    case(p.moved(.496,-.088,.431,-3.),p.red,.278,.523,.418)


def parcels(p):
    """Working parcel and left-luggage counter. Front faces −Y."""
    p.box(.0,-.974,.491,3.337,.762,.982,p.timber,True,cut=.119)
    p.box(.0,-.975,1.008,3.396,.86,.103,p.stone,True,cut=.102)
    p.box(.0,-1.363,.491,3.244,.043,.824,p.cobalt)
    for k in range(18):
        p.box((k-8.5)*.175,-1.388,.465,.067,.046,.738,p.bronze)
    panel(p.moved(.0,-1.416,.494),2.066,.417,"LEFT  LUGGAGE",p.white,p.cobalt)
    case(p.moved(-1.1,-.958,1.06,8.),p.wine,.759,.437,.367)
    p.box(1.043,-.966,1.137,.633,.463,.149,p.trim,cut=.047)
    p.box(.992,-.833,1.262,.441,.114,.249,p.graphite)
    p.box(.978,-.899,1.273,.377,.029,.127,p.cyan)
    for i in range(4):
        x=.859+i*.125
        p.box(x,-1.097,1.218,.093,.073,.027,p.white if i==3 else p.bronze)
    p.box(.0,.904,1.389,3.859,.587,2.778,p.trim,True,cut=.111)
    for j in range(5):
        x=(j-2)*.744
        for k in range(5):
            z=.322+.538*k
            q=p.moved(x,.579,z)
            q.box(.0,.0,.0,.692,.086,.492,p.slate if (j+2*k)%3 else p.darkport,True,cut=.032)
            q.box(.081,-.072,.0,.399,.11,.039,p.brass)
            q.box(-.231,-.054,.114,.067,.031,.032,p.amber if (k+j)%3 else p.cyan)
            q.text(str(10+5*j+k),.098,-.053,.127,.158,.082,p.wall)
    for x in (-1.78,1.78):
        p.box(x,-1.16,1.561,.103,.13,3.121,p.bronze,True)
        p.box(x,-1.247,1.97,.044,.048,1.589,p.warm)
        p.beam((x,-1.16,2.432),(x,-.661,2.956),.082,p.brass)
    p.box(.0,-.231,3.07,4.293,2.922,.216,p.cobalt,True,cut=.24)
    p.box(.0,-.261,3.193,4.39,2.911,.057,p.brass,cut=.242)
    p.box(.0,-.404,2.956,2.986,.287,.072,p.warm,cut=.05)
    for x in (-2.018,2.018):
        q=p.moved(x,-.515,2.713,90. if x>0. else -90.)
        panel(q,2.14,.641,"POST",p.warm,p.cobalt)
        for dx in (-.762,.762):
            q.box(dx,.013,.217,.037,.037,.407,p.steel)
    panel(p.moved(.0,-1.611,2.844),3.926,.666,"PARCEL OFFICE",p.warm,p.cobalt)
    for y in (-1.776,-2.095):
        p.box(.0,y,.034,2.436,.061,.013,p.brass)


def porter(p):
    """Short electric load tractor carrying boxed flight supplies."""
    p.box(.0,.0,.602,4.611,1.992,.456,p.graphite,True,cut=.293)
    p.box(.0,.0,.814,4.717,1.958,.243,p.orange,True,cut=.239)
    for sign in (-1.,1.):
        for x in (-1.567,1.44):
            w=p.elevation(x,sign*.982,.411)
            w.drum(.0,.0,.0,.403,.403,.347,p.tire,20,True)
            w.drum(.0,.0,.0,.268,.268,.371,p.steel,18)
            w.drum(.0,.0,.0,.181,.181,.384,p.graphite,16)
            for j in range(6):
                a=math.pi*j/3.
                w.drum(.113*math.sin(a),.113*math.cos(a),-.192*sign,.027,.027,.026,p.brass,8)
            p.box(x,sign*.905,.844,1.103,.587,.11,p.slate,cut=.088)
        p.box(-.033,sign*.992,.546,1.227,.112,.169,p.steel)
        p.box(-.039,sign*1.064,.557,1.009,.061,.042,p.amber)
        for i in range(4):
            p.box(-2.319,sign*(.229+.14*i),.682,.082,.053,.174,p.red if i<3 else p.beacon)
    for i in range(10):
        p.box(-1.937+i*.225,.0,.968,.201,1.833,.061,p.timber)
    for i in range(2):
        for j in (-1.,1.):
            case(p.moved(-1.563+.997*i,.384*j,.994,3.*j),p.orange if i==0 else p.slate,.922,.675,.713)
    p.box(1.247,.0,1.158,1.806,1.771,.452,p.orange,True,cut=.232)
    p.box(1.873,.0,1.482,.762,1.691,.348,p.slate,True,cut=.182)
    p.box(1.914,.0,1.683,.727,1.698,.101,p.hull,cut=.119)
    for y in (-.741,.741):
        p.box(2.286,y,1.222,.122,.218,.198,p.white)
        p.box(.426,y,1.867,.103,.099,1.385,p.graphite,True)
        p.beam((1.924,y,1.511),(1.634,y,2.571),.094,p.steel)
        p.beam((.441,y,2.24),(.835,y,2.571),.081,p.trim)
    p.box(.979,.0,2.603,1.921,1.892,.132,p.orange,True,cut=.173)
    p.drum(.334,.0,2.746,.142,.142,.198,p.amber,12)
    p.box(.883,.0,1.419,.667,.811,.158,p.tire,True,cut=.085)
    p.box(.579,.0,1.691,.16,.824,.662,p.tire,True,cut=.046)
    p.box(1.536,.0,1.672,.309,.722,.203,p.black)
    p.box(1.364,.0,1.709,.061,.497,.117,p.cyan)


def mast(p):
    """Apron flood standard, fixed outside the entire landing corridor."""
    p.box(.0,.0,.512,2.776,3.286,1.024,p.graphite,True,cut=.331)
    p.box(.0,.0,1.021,2.581,3.15,.246,p.orange,True,cut=.298)
    p.box(.0,.0,1.437,2.243,2.913,.703,p.slate,True,cut=.216)
    for x in (-.724,.724):
        p.beam((x,.0,1.743),(x*.41,.0,9.72),.256,p.steel,solid=True)
        p.beam((x,.0,1.743),(x*.827,1.049,4.72),.215,p.bronze)
        p.box(x*.827,1.049,3.051,.178,.183,3.343,p.slate)
    for k in range(8):
        off=.698-.049*k
        p.beam((-off,.0,1.852+.892*k),(off,.0,2.744+.892*k),.096,p.bronze)
        p.box(.0,-.016,2.744+.892*k,2.*off,.279,.124,p.graphite)
    p.box(.0,.0,9.924,2.467,3.726,.637,p.slate,True,cut=.267)
    for i in (-1.,1.):
        for j in (-1.,.0,1.):
            x=i*.784
            y=j*1.019
            p.box(x,y,9.539,.727,.884,.337,p.tire,cut=.042)
            p.box(x,y,9.357,.684,.78,.094,p.white,cut=.041)
            p.box(x+(.388*i),y,9.551,.091,.717,.243,p.warm)
    p.box(.0,.0,10.282,2.616,3.911,.156,p.orange,cut=.283)
    p.drum(.0,.0,11.382,.068,.068,2.125,p.steel,12)
    p.drum(.0,.0,12.438,.196,.196,.284,p.beacon,12)


def apron(p):
    """Airside markings and wind baffles. Keep the entire XL bay clear."""
    for side in (-1.,1.):
        x=side*4.818
        for y in (97.347,101.343):
            q=p.moved(x,y)
            q.box(.0,.0,.392,.972,1.117,.784,p.graphite,True,cut=.139)
            q.box(.0,.0,1.773,.363,.376,3.532,p.slate,True,cut=.051)
            q.box(-side*.193,.0,1.991,.074,.187,1.933,p.amber)
            q.beam((.0,.0,2.426),(side*1.44,.0,3.578),.212,p.steel)
            q.box(.0,.0,.841,.682,.924,.127,p.orange)
        q=p.moved(x,99.332)
        q.box(side*1.231,.0,3.669,3.625,5.866,.191,p.slate,True,cut=.24)
        q.box(side*1.231,.0,3.797,3.805,5.962,.081,p.orange,True,cut=.241)
        q.box(side*1.231,.0,3.571,.133,5.139,.064,p.warm)
        for k in range(5):
            xx=side*(1.22+.537*k)
            p.box(x+xx,97.788,.033,.359,2.692,.031,p.hull)
        for k in range(11):
            y=95.284-3.796*k
            p.box(side*3.441,y,.049,.071,3.678,.014,p.orange)
            p.box(side*4.216,y,.049,.056,3.805,.016,p.hull)
            for k in range(3):
                p.beam((side*3.499,y-.829+.944*k,.047),(side*4.119,y-.439+.944*k,.047),.116,p.orange,.013)
        for y in (94.623,82.832,71.041,59.25):
            for d in (-.211,.211):
                p.beam((side*.21,y+d,.039),(side*1.613,y+.889+d,.039),.199,p.hull,.015)
            p.beam((side*.21,y,.043),(side*1.613,y+.889,.043),.073,p.cyan,.017)
        for i in range(14):
            y=67.+i*2.169
            p.box(side*6.315,y,.044,2.266,1.507,.025,p.orange if i%3 else p.slate,cut=.111)
            p.box(side*6.315,y,.062,1.68,.119,.014,p.hull)
        for j in range(5):
            y=73.-j*29.
            p.box(side*38.412,y,.037,5.077,12.941,.021,p.deck,cut=.364)
            p.box(side*37.486,y,.056,1.106,11.947,.012,p.hull)
            for k in range(6):
                p.box(side*39.431,y-4.863+k*1.968,.054,.922,.377,.023,p.warm)
        # Markings facing the outbound pilot.
    p.moved(yaw=180.).label("WALKWAY",.0,-90.157,.044,4.716,1.412,p.hull)
    p.moved(yaw=180.).label("FLIGHT  DECK",.0,-84.517,.044,5.119,1.394,p.orange)
    for k in range(8):
        p.box((k-3.5)*.688,78.715,.041,.418,2.214,.024,p.hull)
    p.box(.0,80.45,.044,5.428,.341,.027,p.orange)


def furnish(a):
    # A is a second, conditional section in the market manifest.
    def put(pid,x,y,angle=.0):
        a.put(pid,world(x,y,DECK),FRAME[3]+angle)
    def lamp(x,y,z):
        a.light(world(x,y,DECK+z),3860.,[1.,.808,.581],5.618,.481,"airside")
    for j,(x,y,angle) in enumerate(OFFICES):
        side=1. if angle==.0 else -1.
        put("sm01_parcels",x,y,angle)
        lamp(x,y-.947*side,2.317)
        a.person(world(x,y,DECK),FRAME[3]+angle-90.,"worker","Parcel office","serve_side")
        a.person(world(x+side*1.06,y-side*2.184,DECK),FRAME[3]+angle+110.,"traveller","Left luggage")
        a.browse([(world(x+side*2.693,MAIN_Y+side*.921,DECK),20.+FRAME[3]+angle,.0),
                 (world(x+side*5.816,MAIN_Y+side*.819,DECK),FRAME[3]+angle-94.,2.32),
                 (world(x+side*4.496,MAIN_Y-side*.971,DECK),FRAME[3]+angle-82.,4.39),
                 (world(x+side*.096,MAIN_Y-side*.94,DECK),FRAME[3]+angle+157.,.0)])
        if j==0:
            put("sm01_luggage",x-3.091,y-.47,24.)
    # Extra bags in the seating bays, away from the seating positions.
    for i,x in enumerate(BERTHS):
        side=(-1.)**i
        put("sm01_apron",x,PIER_Y)
        for s in (-1.,1.):
            for y in (31.344,-41.687,-82.821):
                put("sm01_mast",x+s*50.953,PIER_Y+y,180. if s>0. else .0)
        put("sm01_porter",x+10.257*side,-58.781,180. if i%2 else .0)
        put("sm01_porter",x-51.923*side,PIER_Y+12.814,90.*side)
        put("sm01_luggage",x+16.19*side,-54.91,22.*side)
        put("sm01_luggage",x-11.914*side,-54.779,-19.*side)
        lamp(x+4.561*side,-56.47,3.398)
        a.person(world(x+side*6.472,-56.217,DECK),FRAME[3]+(6. if side>0. else 172.),
                 "mechanic","Flight supplies")
        a.browse([(world(x+side*r,y,DECK),FRAME[3]+(yaw if side>0. else 180.-yaw),delay)
                  for r,y,yaw,delay in ((6.481,-54.818,31.,.0),(10.76,-54.754,-104.,6.827),
                     (14.439,-54.812,-12.,.0),(14.481,-55.343,2.,4.3),
                     (13.171,-55.231,17.,.0),(6.702,-55.271,64.,.0))])
    # Pair the leafless branches with their matching live canopy.
    for j,x in enumerate(RIBS[1:-1],1):
        if x in BERTHS or x==X:
            continue
        if j%4==0:
            put("meridian_next_olive_crown",x-2.635,MAIN_Y+4.028,j*69.-12.)
            put("sm01_fronds",x+1.883,MAIN_Y-4.146,j*21.)
        elif j%4==2:
            put("sm01_fronds",x+3.81,MAIN_Y+4.166,j*33.)
        elif j%4==3:
            put("sm01_fronds",x+2.761,MAIN_Y-4.281,j*47.)
    put("meridian_next_olive_crown",-46.032,2.844,-39.)
    a.put("meridian_next_olive_crown",world(-45.862,-4.597,BASE),FRAME[3]-41.)
    a.put("meridian_next_olive_crown",world(-64.343,-14.871,BASE),FRAME[3]-41.)
    a.put("meridian_next_olive_crown",world(-45.641,-3.372,LOFT),FRAME[3]-81.)


def fronds(p):
    """The existing potted palms are bare branch meshes at a distance."""
    for i in range(24):
        q=p.moved(.047,.0,2.17 if i<15 else 1.61,137.5077*i)
        length=.879+.039*((i*11)%7-3) if i<15 else .566+.048*(i%4)
        lift=.437+.09*(i%4) if i<15 else .284
        def vein(t):
            return (length*t,.068*math.sin(t*math.pi),lift*(1.628*t-1.291*t*t))
        for j in range(9):
            q.beam(vein(j/9.),vein((j+1)/9.),.009,p.sage)
        for j in range(1,11):
            t=j/11.
            for s in (-1.,1.):
                x,y,z=vein(t+.013*s)
                run=(.165+.054*math.sin(t*math.pi))*(.88+.021*((i+j)%6))
                w=s*run*(.582+.429*math.sin(t*math.pi))
                a=(x,y,z)
                b=(x+.6*run,y+.36*w,z+.066)
                c=(x+run*1.122,y+w,z+.008-.22*t)
                d=(x+.273*run,y+w*.513,z+.046)
                mid=(x+.469*run,y+.49*w,z+.057)
                for v,u in ((a,b),(b,c),(c,d),(d,a)):
                    m=p.leaf if (i+j)%6 else p.sage
                    q.face([mid,v,u],m)
                    q.face([u,v,mid],m)

