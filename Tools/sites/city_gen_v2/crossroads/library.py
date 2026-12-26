"""Arden Library, Archive Way. The city mark is sunrise in an open book.

The street kit carries all names, return lettering, lights and arms.
The fitted finishes add the entrance relief, pair of suspended street
numbers and window rotors. The optional Archive adds just the crest,
eave folds and door sun. Each level has its own mounting points.
"""
from __future__ import annotations

from itertools import pairwise

from .. import quiet_signs
from .channels import cubic, legend, ribbon


def rail(m):
    """Follow the six real railing spans. Nothing on the walk side."""
    for s in (-1.,1.):
        q=m.moved(y=-16.674,z=.729,side=s).elevation()
        for a,b in ((.0,3.748),(3.748,7.25),(7.25,10.69)):
            wave=cubic((a,.0), (a+.927,.699), (b-.927,-.699), (b,.0), 14)
            ribbon(q,wave,.059,.046,q.brass)
        for x in (.0,3.748,7.25,10.69):
            if x or s>0:
                q.drum(x,.0,.007,.104,.104,.077,q.bronze,12)
                q.drum(x,.0,.049,.062,.062,.021,q.brass,12)


def _title(q, word, width, height, gap, posts):
    # A pair of indexed hang rails tied into the ribs. Return signs
    # stand clear of the 540 mm ribs on the two long flank elevations.
    depth=.149*height
    for d in (-.311,.271):
        z=d*height
        if word=="ARDEN LIBRARY":
            ranges=((-10.063,-.769),(.769,10.063))
        else:
            ranges=((-3.524,3.524),)
        for start,end in ranges:
            q.box((start+end)*.5,-gap+.026,z,end-start,.142,.046*height,q.graphite)
            for edge in (start,end):
                q.box(edge,-gap+.031,z,.071,.167,.069*height,q.bronze,cut=.017)
        for x in posts:
            heel=max(ranges[0][0]+.057,min(ranges[-1][1]-.057,x))
            q.beam((x,.009,z),(heel,-gap+.032,z),.099,q.bronze,depth=.146)
            q.box(x,-.009,z,.158,.069,.216,q.brass,cut=.021)
    face=q.elevation(.0,-gap-.024)
    if word=="ARDEN LIBRARY":
        # Two words of tube writing meet above the door. The rails run on
        # to either side as plain lines.
        quiet_signs.rooftop(face,"ARDEN",height*.94,depth*.4,q.white,key="book",stop=-1.12)
        quiet_signs.rooftop(face,"LIBRARY",height*.94,depth*.4,q.white,start=1.12)
    else:
        quiet_signs.rooftop(face,word,height*.94,depth*.4,q.white,key="book")


def _brackets(m):
    # The narrow lamps use the front pair of existing panel emitters.
    # Return steel to the stone reveal. The pulls stay in the jamb.
    for side in (-1.,1.):
        q=m.moved(side=side)
        for z in (5.215,5.728,6.283):
            q.box(2.446,-9.277,z,.124,1.208,.106,m.bronze)
        q.box(2.442,-9.78,5.835,.12,.17,1.104,m.brass,cut=.024)
        q.box(2.442,-9.857,5.822,.069,.064,.861,m.warm,cut=.019)
    m.box(.0,-9.753,5.814,4.956,.249,.074,m.graphite)
    m.box(.0,-9.823,5.648,4.959,.134,.059,m.bronze)
    m.box(.0,-9.844,6.273,4.988,.129,.079,m.bronze)
    # Different word lengths use the same optical height.
    legend(m.elevation(-1.345,-9.852,5.821), "READING", 1.955,.313,.109,m.white)
    legend(m.elevation(1.214,-9.852,5.821), "ROOMS", 1.652,.313,.109,m.white)
    m.elevation(.0,-9.837,5.807).drum(.0,.0,.032,.274,.274,.142,m.brass,32)
    m.elevation(.0,-9.927,5.807).drum(.0,.0,.0,.214,.214,.088,m.warm,32)
    # Bronze side struts return behind the reading-room letters.
    for side in (-1.,1.):
        q=m.moved(side=side)
        bracket=cubic((1.811,5.642),(2.414,5.631),(2.259,6.261),(2.462,6.263))
        ribbon(q.elevation(y=-9.866),bracket,.056,.062,m.brass)
        for x,z in ((2.394,5.351),(2.392,6.104)):
            q.elevation(x,-9.855,z).drum(.0,.0,.0,.082,.082,.101,m.bronze,16)
            q.elevation(x,-9.855,z).drum(.0,.0,.052,.049,.049,.064,m.brass,8)


def facade(m):
    _title(m.moved(y=-14.155,z=13.693),'ARDEN LIBRARY',20.864,1.886,.423,
           (-10.,-6.,-2.,2.,6.,10.))
    for s in (-1.,1.):
        _title(m.moved(16.497*s,1.,13.839,yaw=s*90.),
               'LIBRARY',8.726,1.174,.354,(-4.,-2.,.0,2.,4.))
    _brackets(m)


def _folio(q, r, *, thickness=.063, light=False):
    # Fan of pressed leaves against a clear sky. Curved spines meet
    # in the binding. Three alternate tips overlap in relief.
    for i in range(3):
        rise=(i-1)*thickness*.8
        length=r*(1.-.076*i)
        page=cubic((.0,.0), (.292*length,.338*length),
                   (.753*length, (.069+.121*i)*length),
                   (length, (.304+.122*i)*length), 10)
        ribbon(q, page, thickness*(1.68 if i==0 else 1.), thickness*1.648,
               q.warm if light and i==1 else (q.bronze if i==0 else q.brass),
               rise, taper=lambda t:1.114-.589*t)
    if not q.flip:
        q.box(.0,.0,.0,thickness*1.827,thickness*1.81,thickness*3.733,q.bronze)


def _dawn(q, r, *, warm=False):
    # Rolled outer circle above the horizon. The solar disk is one
    # turned casting with two smaller enamel caps.
    q.ring(.0,.0,.0,r,r,.068*r,.175*r,q.bronze,48)
    q.ring(.0,.0,.087*r,.984*r,.984*r,.021*r,.046*r,q.brass,48)
    q.drum(.0,.0,.025*r,.498*r,.498*r,.233*r,q.bronze,32)
    q.drum(.0,.0,.149*r,.442*r,.442*r,.064*r,q.brass,32)
    q.drum(.0,.0,.188*r,.377*r,.377*r,.037*r,q.warm if warm else q.white,32)
    for k in range(15):
        f=q.moved(yaw=k*24.)
        f.box(.718*r,.0,.0,.486*r,.072*r,.085*r,q.brass)
    q.box(.0,.0,-.046*r,2.17*r,.102*r,.12*r,q.bronze)


def crest(m):
    # Two hanger castings hug the central rib and the stone behind the
    # removed donor plaque. The highest sun is visible above the word.
    # The two lower returns meet at a single gilded spine.
    g=m.elevation(.0,-14.951,11.365)
    g.box(.0,.0,.0,.164,.596,.344,m.bronze,cut=.056,segments=3)
    g.box(.0,.0,.173,.054,.47,.051,m.brass,cut=.02)
    m.box(.0,-14.124,17.086,.236,1.144,.217,m.bronze)
    m.box(.0,-14.438,16.213,.233,.704,.861,m.graphite)
    _dawn(m.elevation(.0,-14.721,16.951),1.008,warm=True)
    for s in (-1.,1.):
        q=m.moved(side=s)
        _folio(q.elevation(.0,-14.912,15.392),4.541,thickness=.104,light=True)
        for x,z in ((.0,15.429),(2.,16.241),(4.,16.452)):
            if x or s>0:
                q.box(x,-14.565,z,.159,.811,.214,m.bronze)
                q.box(x,-14.478,z,.24,.275,.257,m.brass,cut=.038)
        _sweeps(q)
        # Luminous hinge, following the flank ribs under the word.
        p=m.moved(16.504*s,1.,11.357,yaw=90.*s)
        for sign in (-1.,1.):
            a=p.moved(side=sign)
            _folio(a.elevation(.0,-.418),3.392,thickness=.083,light=True)
            for x,z in ((2.,.650),(0.,.0)):
                if x or sign>0:
                    a.box(x,-.199,z,.093,.495,.156,m.bronze)


def _sweeps(q):
    # Split bronze page beneath the main casting. A flush light traces
    # the lower edge. The points fold up at the two outside corners.
    path=cubic((.0,11.218),(3.53,12.759),(9.273,10.762),(12.595,13.121),22)
    upper=[(x,z+.294) for x,z in path]
    face=q.elevation(.0,-14.939)
    ribbon(face,path,.19,.342,q.bronze)
    ribbon(face,path,.061,.048,q.warm,.186)
    ribbon(face,upper,.063,.127,q.brass)
    for x,z in path[2:-1:4]:
        q.box(x,-14.911,z+.163,.061,.106,.318,q.brass)
    for x in (2.,6.,10.):
        for a,b in pairwise(path):
            if a[0]<=x<b[0]:
                z=a[1]+(x-a[0])*(b[1]-a[1])/(b[0]-a[0])
                q.beam((x,-13.594,10.758),(x,-14.846,z),.122,q.graphite,depth=.203)
                q.box(x,-14.186,z,.142,1.456,.143,q.bronze)
    for i,x in enumerate((11.281,11.853,12.425)):
        lo=11.821+i*.208
        tip=14.58+.655*i
        q.box(x,-14.421,(lo+tip)*.5,.141,.369,tip-lo,q.bronze,cut=.036,segments=2)
        q.box(x,-14.604,(lo+tip)*.5,.068,.037,tip-lo-.153,q.brass)
        for z in (lo+.436,tip-.426):
            q.box(x,-14.016,z,.094,.863,.089,q.graphite)


def tympanum(m):
    # The stone arch belongs to the pavilion. Carry the brass scrolls
    # forward off it, beneath the archive's three recessed outer ribs.
    m.box(.0,-9.321,6.338,5.048,1.204,.111,m.bronze)
    q=m.elevation(.0,-9.624,6.497)
    for s in (-1.,1.):
        wing=q.moved(side=s)
        fan=cubic((.0,-.155),(.43,1.736),(1.444,1.719),(2.344,.168))
        ribbon(wing,fan,.15,.202,m.bronze)
        ribbon(wing,fan,.034,.054,m.brass,.115)
        _folio(wing.moved(y=-.084,z=.181),2.234,thickness=.068,light=True)
    m.box(.0,-9.192,7.544,.213,.979,.267,m.bronze)
    _dawn(m.elevation(.0,-9.745,7.622),.759,warm=True)


def oculus(m):
    # A centre clasp above the public door. Cast a small brass annulus
    # with opal cabochon on the measured socket in the street layer.
    f=m.elevation(.0,-9.958,5.808)
    f.ring(.0,.0,.029,.247,.247,.057,.086,m.bronze,32)
    f.drum(.0,.0,.059,.194,.194,.061,m.brass,28)
    f.drum(.0,.0,.099,.16,.16,.052,m.white,28)


def _pendant(g):
    g.ring(.0,.0,.0,1.034,1.034,.067,.145,g.bronze,40)
    g.ring(.0,.0,.0,.914,.914,.026,.11,g.brass,40)
    for side in (-1.,1.):
        q=g.moved(side=side)
        q.box(.936,.0,.0,.228,.104,.124,g.brass)
        q.beam((.847,.473,.0),(.0,1.576,.0),.056,g.bronze)
        q.beam((.763,-.643,.0),(.0,-1.379,.0),.052,g.bronze)
    g.box(.0,-1.542,.0,.082,.557,.124,g.brass)
    # Indexed rim and a turned drop catch daylight from either direction.
    for d in (-1.,1.):
        g.ring(.0,.0,.077*d,1.022,1.022,.017,.019,g.brass,40)
        g.ring(.0,.0,.056*d,.91,.91,.016,.021,g.warm,40)
    g.drum(.0,-1.817,.0,.119,.119,.156,g.bronze,18)
    g.drum(.0,-1.817,.0,.079,.079,.21,g.warm,18)
    for z in (.253,-.218):
        g.box(.0,z,.0,1.761,.039,.078,g.bronze)


def porches(m):
    for s in (-1.,1.):
        x=14.775*s
        y,z=-10.539,6.762
        m.box(x,y,8.977,.291,.684,.501,m.bronze,cut=.067)
        m.box(x,y,8.717,.212,.526,.046,m.brass)
        m.beam((x,y,8.737),(x,y,z+1.),.076,m.bronze,n=8)
        for h in (8.612,8.35):
            m.drum(x,y,h,.079,.079,.044,m.brass,12)
        _pendant(m.section(x,y,z))
        for side in (-1.,1.):
            q=m.moved(x,y,z,yaw=90.*side)
            quiet_signs.on(q.elevation(.0,-.031),"14",1.399,.832,.02,m.white,look="enamel",mark="book")
    # Existing jamb sconces used to sit on the broad blue plates.
    # The building now carries them directly on gilded steel lugs.
    for s in (-1.,1.):
        for z in (2.449,3.802):
            m.box(s*3.096,-9.827,z,.116,.187,.074,m.bronze)
            m.box(s*3.096,-9.815,z,.15,.038,.116,m.brass)


def windows(m):
    # Two deliberately different paper-cut suns behind the glass,
    # with an open centre so people working behind them are visible.
    for i,x in enumerate((-7.813,7.813)):
        q=m.elevation(x,-7.879,5.393)
        for s in (-1.,1.):
            u=.741*s
            q.box(u,2.304,.0,.03,3.154,.032,m.bronze)
            q.box(u,3.795,.0,.137,.231,.125,m.brass)
            q.box(u,.882,.0,.109,.217,.099,m.brass)
        q.ring(.0,.0,.0,1.166,1.166,.064,.101,m.bronze,40)
        q.ring(.0,.0,.0,1.012,1.012,.014,.064,m.brass,40)
        # An astrolabe west and a sixteen-point tide rose east.
        for j in range(8):
            a=q.moved(yaw=45.*j)
            a.box(.958,.0,.0,.343,.037,.073,m.brass)
            if i:
                a.beam((.0,.0,.0),(.938,.0,.0),.041,m.brass)
                for sign in (-1.,1.):
                    a.loft([[(.0,.0,z),(.854,.0,z),(.203,.081*sign,z)][::int(sign)]
                                             for z in (-.013,.013)],m.bronze)
        if not i:
            for sign in (-1.,1.):
                q.moved(yaw=sign*28.).ring(.0,.0,sign*.024,.941,.429,.031,.049,m.brass,36)
            q.ring(.0,.0,.0,.873,.873,.032,.079,m.bronze,40)
            q.moved(yaw=31.).box(.0,.0,.0,1.764,.047,.055,m.brass)
            q.moved(yaw=-37.).box(.0,.0,.0,1.764,.029,.043,m.bronze)
        q.drum(.0,.0,.0,.132,.132,.144,m.brass,16)
        q.drum(.0,.0,.0,.086,.086,.172,m.warm,16)

