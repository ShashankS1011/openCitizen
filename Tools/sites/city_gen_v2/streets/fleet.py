"""Short-wheelbase autonomous municipal traffic.

Origin at the mean wheel contact point. The dispatch hatch on -Y
slides into the upper roll case. Roller doors on the other side face
the lane, so they permanently stay closed during street service.
"""
from __future__ import annotations
import math

from ..waterfront_mesh import rect
from . import plan as p


def fairing(m,source,paint):
    m.loft([rect((fore+aft)*.5,.0,h,fore-aft,d,cut,3) for h,aft,fore,d,cut in source],paint)


def chassis(m,accent,trim):
    # A dropped central battery tray leaves room under all four swept wheels.
    m.taper(.0,.0,.265,4.11,1.42,.31,[(.0,.075),(.065,.0),(.588,.0)],m.black,n=2)
    m.taper(-.045,.0,.315,1.742,2.22,.17,[(.0,.09),(.095,.018),(.60,.0)],m.graphite)
    for sign in (-1,1):
        m.taper(sign*2.067,.0,.353,.401,2.161,.163,[(.0,.115),(.141,.0),(.57,.0)],m.graphite)
        m.box(sign*2.245,.0,.632,.10,1.89,.091,trim,cut=.03)
        m.box(sign*2.296,.0,.418,.022,.714,.045,m.black)
        for i in range(6):
            m.box(sign*2.272,(i-2.5)*.135,.535,.051,.046,.158,m.black)
        # A flanged cheek extends either side of each wheel. The three
        # suspension housings are on a fixed frame, the wheels turn under it.
        q=m.moved(yaw=0. if sign<0 else 180.)
        q.box(.0,-1.124,.616,1.853,.101,.56,accent,cut=.045)
        q.box(.0,-1.164,.536,1.806,.062,.225,m.black)
        for j in range(7):
            q.box(-.36+j*.12,-1.199,.54,.052,.022,.206,m.graphite)
        for x in (-p.AXLE,p.AXLE):
            q.elevation(x,-.943,.564).box(.0,.0,-.198,.913,.728,.096,m.black,cut=.201,segments=3)
            for radius,depth,offset,slot in ((.465,.326,-.947,m.graphite),(.521,.06,-1.168,accent)):
                edge=[]
                for j in range(13):
                    a=-.121+(math.pi+.242)*j/12.
                    edge.append([(x+(radius+d)*math.cos(a),offset+y,p.RADIUS+(radius+d)*math.sin(a))
                                for d,y in ((-.036,-depth*.5),(.036,-depth*.5),(.036,depth*.5),(-.036,depth*.5))])
                q.loft(edge,slot)
            q.box(x,-1.052,.94,.474,.286,.074,m.graphite)
        for b in (-1,1):
            q.box(b*.707,-1.205,.645,.164,.018,.063,m.amber)
    fairing(m,[(.853,-2.121,2.049,2.226,.24),(.94,-2.266,2.237,2.365,.299),
                (1.044,-2.223,2.195,2.34,.246)],accent)
    # Inset headlights, marker repeaters, rear lamp carriers.
    for side in (-1,1):
        m.box(2.234,side*.667,.876,.124,.438,.108,m.black,cut=.044)
        m.box(2.301,side*.647,.883,.014,.355,.052,m.white)
        m.box(2.309,side*.799,.931,.017,.069,.041,m.white)
        m.box(-2.271,side*.847,.808,.041,.252,.227,m.black)
        m.box(-2.294,side*.847,.883,.009,.189,.025,m.amber)
    m.box(.0,.0,1.164,4.236,2.276,1.56,-1,True,cut=.253,segments=2)


def brake(m):
    for side in (-1,1):
        m.box(-2.30,side*.847,.796,.014,.198,.104,m.beacon)
    m.box(-2.288,.0,.634,.019,1.306,.041,m.beacon)


def cab(m,paint,trim,number):
    # Blunt nose. The dark band is smoked laminated sensor glass.
    fairing(m,[(1.019,.443,2.204,2.31,.23),(1.103,.436,2.235,2.295,.28),
               (1.265,.462,2.201,2.234,.36)],trim)
    fairing(m,[(1.228,.49,2.206,2.225,.333),(1.443,.504,2.127,2.14,.317),
               (1.856,.55,1.748,1.991,.29),(1.937,.55,1.581,1.846,.244)],m.darkport)
    fairing(m,[(1.881,.52,1.73,2.011,.274),(1.984,.515,1.611,1.939,.289),
               (2.094,.55,1.56,1.767,.352)],paint)
    for side in (-1,1):
        v=lambda x,y,z:(x,side*y,z)
        m.beam(v(1.93,1.023,1.187),v(1.499,.931,1.92),.064,trim)
        m.beam(v(.908,1.107,1.22),v(.861,.955,1.951),.052,paint)
        m.box(2.214,side*.657,1.135,.062,.301,.073,m.white)
        for j in range(3):
            m.box(2.246,side*(.299-j*.098),1.149,.041,.055,.066,paint)
        # Narrow antenna in a cast shoulder. Jointed rearward camera on
        # both flanks and a rail clear of the A-post keep the sensor
        # belt continuous around the puller.
        m.beam(v(1.54,1.026,1.334),v(1.572,1.189,1.518),.046,paint)
        m.box(1.591,side*1.188,1.564,.193,.108,.143,trim,cut=.048,segments=2)
        m.box(1.487,side*1.188,1.567,.032,.081,.081,m.darkport)
        m.box(1.691,side*1.188,1.551,.011,.084,.027,m.amber)
        # Laminated glass joins around the wrap. Thin self-clearing
        # wiper rails sit only across the lower strip of the sensor glass.
        m.beam(v(2.196,.733,1.308),v(2.123,.044,1.482),.021,m.black)
        m.beam(v(2.199,.296,1.31),v(2.161,.411,1.397),.023,paint)
        m.beam(v(1.112,1.135,1.161),v(1.745,1.115,1.165),.037,paint)
        m.box(2.208,side*.186,1.255,.038,.09,.033,m.darkport)
    # Roof camera and front distance strip distinguish the unmanned puller.
    m.drum(1.176,.0,2.112,.311,.324,.073,trim,12)
    m.drum(1.176,.0,2.176,.22,.235,.095,m.darkport,12)
    m.drum(1.176,.0,2.228,.177,.198,.028,paint,12)
    m.box(1.391,.0,2.184,.025,.143,.039,m.white)
    m.moved(x=2.247,yaw=90.).text(number,.0,-.001,1.061,.491,.067,m.black)


def carrier(m,stamp,paint,trim):
    """Insulated body with rear roller shutter and side ID rail."""
    fairing(m,[(.988,-2.196,.727,2.256,.15),(1.151,-2.24,.746,2.314,.169),
               (2.349,-2.185,.708,2.226,.212),(2.484,-2.122,.607,2.138,.239),
               (2.542,-2.053,.54,2.039,.244)],trim)
    m.box(-.75,.0,2.141,2.76,2.04,.604,-1,True)
    m.box(-.602,.0,2.563,2.29,1.521,.043,m.graphite,cut=.094,segments=2)
    for j in range(3):
        m.box(-1.231+.644*j,.0,2.595,.619,1.464,.036,m.darkport,cut=.044)
    for y in (-.88,.88):
        m.beam((-1.926,y,2.542),(.446,y,2.542),.062,trim)
    q=m.moved(x=-2.214,yaw=-90.)
    q.box(.0,.0,1.677,1.843,.128,1.385,m.graphite,cut=.034)
    for j in range(9):
        q.box(.0,-.067,1.077+j*.145,1.755,.027,.135,paint)
    q.text(stamp,.0,-.086,2.041,1.166,.161,trim)
    q.box(.0,-.085,1.439,.92,.05,.085,m.black)
    q.box(.0,-.112,1.442,.516,.025,.045,trim)
    for sign in (-1,1):
        q.box(sign*.771,-.078,1.684,.044,.038,1.304,trim)
        q.box(sign*.821,-.102,2.246,.074,.018,.061,m.amber)


def tractor(m, paint, trim, number):
    chassis(m, paint, trim)
    cab(m, paint, trim, number)


def express(m,mail=False,drive=tractor):
    label="CIVIC" if mail else "FOLIO"
    number="06" if mail else "14"
    accent=m.orange if mail else m.cobalt
    drive(m,accent,m.hull,"P "+number)
    carrier(m,label,accent,m.hull)
    # The front lip of the mail tray is 8 cm behind the vertical shutter.
    m.box(-.475,-1.156,1.59,1.894,.038,1.112,m.cobalt)
    m.box(-.475,-1.192,1.566,1.631,.053,.831,m.black)
    m.box(-.475,-1.217,1.176,1.648,.055,.137,m.cobalt)
    m.box(-.475,-1.233,1.236,1.571,.042,.023,m.amber)
    m.box(-.477,-1.217,1.938,1.627,.027,.028,m.white)
    m.box(-.477,-1.22,1.848,1.531,.019,.13,m.graphite)
    for j in range(17):
        m.box(-1.169+j*.086,-1.234,1.846,.027,.009,.081,m.black)
    for j in range(8):
        m.box(-.476,-1.222,1.278+j*.057,1.187,.018,.043,m.graphite)
    for x in (-1.17,.221):
        m.box(x,-1.221,1.535,.131,.025,.494,m.hull)
        m.box(x,-1.24,1.534,.079,.018,.411,m.graphite)
        m.beam((x,-1.252,1.367),(x,-1.252,1.697),.013,m.amber,n=6)
        for z in (1.361,1.694):
            m.elevation(x,-1.246,z).drum(.0,.0,.0,.031,.031,.023,m.cobalt,8)
    m.box(-.475,-1.235,1.678,.78,.018,.16,m.cobalt)
    m.text(label+" "+number,-.475,-1.248,1.679,.642,.086,m.white)
    for x in (-1.348,.398):
        m.box(x,-1.204,1.558,.078,.09,.847,m.hull)
    for j in range(4):
        m.box(-1.62,-1.136,1.269+j*.231,.278,.065,.127,m.cobalt)
    m.box(-1.636,-1.154,2.174,.292,.055,.259,m.cobalt)
    m.text(number,-1.636,-1.185,2.173,.224,.188,m.white)
    m.moved(y=1.154,yaw=180.).text(label+" POST",.747,-.031,1.866,2.117,.306,m.cobalt)
    m.box(-.753,1.159,1.541,2.429,.052,.086,m.cobalt)


    if mail:
        # A burnished routing seal visible as the van turns onto the plaza.
        for j in range(5):
            m.box(-1.579,-1.223,1.209+j*.168,.224,.026,.068,m.orange)
        for side in (-1.,1.):
            m.box(-.719,1.188,1.362+.064*side,2.314,.017,.081,m.orange)
        m.box(-.638,.0,2.603,1.961,.422,.033,m.orange)
        for j in range(3):
            m.box(-.958+j*.411,-1.163,2.193,.194,.021,.042,m.orange)


def shutter(m,mail=False):
    # Local Z offsets into the top cassette.
    m.box(-.475,-1.263,1.586,1.641,.018,.735,m.hull)
    m.box(-.475,-1.274,1.337,1.622,.009,.046,m.cobalt)
    m.text("CIVIC" if mail else "FOLIO",-.475,-1.279,1.639,1.154,.217,m.cobalt)
    m.text("HIGHPORT 6" if mail else "READING ROOM",-.475,-1.279,1.441,1.196,.089,m.cobalt)


def envelope(m):
    m.elevation(-.475,-1.242,1.428).box(.0,.0,.0,.555,.316,.021,m.linen,cut=.021)
    for side in (-1.,1.):
        m.beam((-.475+.269*side,-1.255,1.576),(-.475,-1.255,1.421),.014,m.hide)
    m.elevation(-.475,-1.268,1.418).drum(.0,.0,.0,.061,.061,.016,m.wine,12)
    m.text("6",-.475,-1.279,1.419,.041,.072,m.linen)
    m.box(-.474,-1.266,1.297,.616,.027,.045,m.orange)


def delivery(m):
    for i in range(4):
        m.box(-.475,-1.223,1.281+i*.044,1.107,.044,.037,m.linen)
    for x in (-.834,-.114):
        m.box(x,-1.252,1.35,.072,.012,.203,m.blue)
    m.box(-.474,-1.26,1.355,.58,.02,.156,m.hull)
    m.text("CITY",-.475,-1.273,1.353,.414,.105,m.cobalt)


def freight(m,drive=tractor):
    drive(m,m.orange,m.graphite,"92 A")
    carrier(m,"ASTER",m.orange,m.graphite)
    for side in (0.,180.):
        q=m.moved(-.736,.0,yaw=side)
        q.box(.0,-1.142,1.722,2.427,.059,1.33,m.orange,cut=.021)
        for j in range(4):
            x=(j-1.5)*.574
            q.box(x,-1.17,1.742,.535,.012,1.134,m.graphite)
            q.elevation(x,-1.186,1.849).box(.0,.0,.0,.483,.713,.046,m.orange,cut=.061)
            for k in range(4):
                q.box(x,-1.192,1.254+k*.045,.284,.024,.014,m.black)
        q.box(.0,-1.219,1.816,1.87,.033,.464,m.graphite)
        q.text("ASTER",.0,-1.239,1.812,1.566,.318,m.orange)


def produce(m,drive=tractor):
    drive(m,m.blue,m.hull,"F 8")
    m.box(-.699,.0,1.203,2.762,2.274,.376,m.hull,cut=.082)
    m.box(-.692,.0,1.559,2.601,2.07,.544,m.graphite,cut=.046)
    for x in (-1.958,-1.091,-.269,.576):
        for y in (-1.065,1.065):
            m.box(x,y,1.655,.078,.097,1.024,m.hull,cut=.013)
    for j in range(3):
        x=-1.542+j*.851
        for side in (-1,1):
            q=m.moved(x,.0,yaw=0. if side==1 else 180.)
            q.box(.0,-1.06,1.646,.748,.106,.543,m.blue)
            for h in range(5):
                q.box(.0,-1.121,1.733-h*.063,.666,.035,.041,m.graphite)
            q.box(.0,-1.127,1.842,.711,.039,.034,m.hull)
            q.box(.0,-1.147,1.536,.333,.019,.083,m.orange)
    for y in (-.875,.875):
        m.beam((-2.112,y,1.921),(.612,y,1.921),.089,m.blue)
    m.box(-.731,.0,1.976,2.726,2.2,.168,m.hull,cut=.085,segments=2)
    m.box(-.731,.0,2.049,2.531,2.017,.058,m.blue,cut=.114,segments=2)
    for side in (-1,1):
        q=m.moved(-.743,.0,yaw=0 if side>0 else 180)
        q.box(.0,-1.149,1.197,2.036,.061,.274,m.blue,cut=.028)
        q.text("HARBOR FRESH",.0,-1.182,1.211,1.731,.158,m.hull)


def commuter(m):
    trim=m.red
    chassis(m,trim,m.graphite)
    fairing(m,[(1.023,-2.249,2.213,2.325,.34),(1.232,-2.202,2.206,2.304,.34)],trim)
    fairing(m,[(1.201,-2.18,2.11,2.274,.286),(1.366,-2.09,1.968,2.196,.304),
               (1.724,-1.649,1.53,2.015,.316),(1.843,-1.346,1.314,1.926,.402)],m.darkport)
    fairing(m,[(1.772,-1.625,1.488,2.019,.311),(1.892,-1.37,1.296,1.962,.361),
               (1.935,-1.241,1.199,1.886,.366)],trim)
    m.box(-.238,.0,1.928,1.926,1.476,.046,m.darkport,cut=.157,segments=2)
    m.box(.768,.0,2.019,.318,.912,.172,m.graphite,cut=.073,segments=2)
    m.box(.931,.0,2.029,.032,.758,.099,m.white)
    for side in (-1,1):
        v=lambda x,y,z:(x,y*side,z)
        m.beam(v(-1.97,1.056,1.21),v(-1.339,.983,1.819),.069,trim)
        m.beam(v(1.909,1.061,1.21),v(1.214,.972,1.819),.061,trim)
        m.beam(v(-.083,1.154,1.188),v(-.11,.971,1.839),.07,m.graphite)
        m.box(.0,side*1.157,1.122,2.872,.029,.074,m.white)
        m.box(2.202,side*.684,1.106,.046,.346,.064,m.white)
        q=m.moved(yaw=0 if side<0 else 180.)
        q.box(.0,-1.215,.852,1.505,.046,.273,m.graphite)
        q.text("TAXI",.0,-1.242,.851,.891,.195,m.white)
