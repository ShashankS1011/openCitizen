"""Archive Way outside exhibition. Two sections of the first landing.

The original side bays are stone in front of the mullions, including the
existing inset glass. The new, deep cases sit above pedestrian headroom
here. Only a shallow caption extends down into the old stone recess.
Coordinates within each exhibit are across, up, toward the street.
"""
from __future__ import annotations

import math

from .forms import face,legend,mono,route,stripe,sweep,washer


def relief(m,x,y,z,stations,thick,slot):
    """Ruled contour section. Stations are (distance, lower, upper)."""
    m.loft([[(x+u,y+v,z+w)for v,w in ((a,.0),(b,.0),(b,thick),(a,thick))]
            for u,a,b in stations],slot)


def sun(m,x,y,z,r):
    c=m.moved(x,y,z)
    c.drum(.0,.0,.0,r,r,.107,m.brass,n=56)
    c.drum(.0,.0,.045,.87*r,.87*r,.081,m.amber,n=56)
    for radius,thickness,slot in ((1.17,.031,m.warm),(1.43,.012,m.brass)):
        sweep(c,.0,.0,-.047,r*radius,thickness,-89.,360.,slot,72)
    for i in range(44):
        a=math.radians(360*i/44)
        w=r*(.384 if i%4==0 else .182)
        p=r*1.06+w*.5
        c.moved(p*math.cos(a),p*math.sin(a),-.049,yaw=math.degrees(a)).box(
            .0,.0,.0,w,.029,.046,m.brass)


def dock(m):
    """Cantilevered terminal cut across the upper and lower levels."""
    x0=-3.48
    for x,z,h in ((-3.,-.107,1.97),(-2.24,-.561,1.36),(-1.941,-1.147,.916)):
        m.box(x,z,.327,.323,h,.254,m.graphite)
        m.box(x-.037,z,.473,.117,h,.052,m.brass)
    m.box(-2.981,.373,.374,.861,1.561,.296,m.sand,cut=.151)
    m.box(-2.493,.091,.415,.368,.744,.247,m.hull,cut=.108)
    for i in range(5):
        m.box(-3.26+i*.131,.426,.557,.053,.882,.143,m.bronze)
    m.box(-2.963,1.024,.501,1.181,.144,.279,m.graphite,cut=.072)
    m.box(-2.98,1.128,.513,.904,.067,.186,m.brass,cut=.028)
    for j in range(8):
        x=-2.414+j*.137
        m.box(x,.051-j*.108,.548,.205,.134,.221,m.hull)
    m.box(-2.337,-.768,.622,2.296,.114,.118,m.graphite,cut=.052)
    m.box(-2.34,-.716,.688,2.31,.043,.035,m.warm)
    for i in range(6):
        x=x0+.118+i*.329
        m.box(x,-.601,.687,.031,.234,.044,m.brass)
    m.box(-2.517,-.483,.691,1.738,.032,.041,m.brass)
    for j in range(3):
        x=2.55+j*.273
        h=.387+j*.384
        m.box(x,.5*h-.708,.205,.19,h,.144,m.bronze)
        m.box(x,-.732+h,.274,.246,.068,.213,m.hull)
    m.box(2.712,-.84,.26,1.427,.435,.312,m.hull,cut=.094)
    for i in range(12):
        m.box(2.241+.095*i,-.812,.426,.036,.294,.073,m.graphite)


def packet(m):
    # A shadow play with the same strakes and long overhanging upper
    # canopy as the suspended packet visitors will find above the hall.
    sun(m,.941,.494,.096,.981)
    dock(m)
    q=m.moved(.236,-.718,.471)
    hull=((-1.528,-.11,.037),(-.941,-.166,.037),(.583,-.158,.052),
          (1.382,-.079,.173),(1.823,.274,.312))
    relief(q,.0,.0,.0,hull,.122,m.hull)
    stripe(q,[(a,c-.038,.128) for a,b,c in hull],.047,m.brass)
    q.box(-.175,.216,.037,1.976,.439,.111,m.graphite,cut=.14)
    for k in range(6):
        q.box(-.942+.298*k,.235,.094,.212,.191,.025,m.warm,cut=.041)
    q.box(-.122,.469,.055,2.421,.104,.151,m.hull,cut=.052)
    q.box(-.521,.611,.036,.591,.247,.108,m.graphite,cut=.074)
    q.box(-.54,.725,.11,.788,.087,.095,m.brass,cut=.04)
    q.box(-.723,.917,.073,.04,.365,.041,m.hull)
    q.box(-.029,-.164,.127,1.951,.083,.073,m.bronze,cut=.036)
    for x in (.811,1.026,1.241):
        q.box(x,.153,.079,.031,.142,.045,m.hull)
    q.box(1.014,.238,.079,.544,.027,.039,m.hull)
    # Stepped depth never tiles. Each painted contour has an independent
    # wavelength and a small front lip, casting across the layer behind.
    for i,mat in enumerate((m.cobalt,m.bronze,m.indigo,m.cobalt)):
        z=.451+.119*i
        points=[]
        for j in range(53):
            x=-3.474+j*6.948/52.
            v=-.999-i*.25+.132*math.sin(x*2.6-.79*i)+.081*math.sin(4.8*x+.58*i)
            points.append((x,-2.121,v))
        relief(m,.0,.0,z,points,.09,mat)
        stripe(m,[(x,y,z+.094) for x,_,y in points],.032,(m.brass,m.hull,m.warm,m.brass)[i])


def chart(m):
    # Longitudinal cut through bedrock and the river archive foundations.
    # The perforated bronze bridges read in silhouette from down the street.
    sun(m,-1.011,.691,.107,.744)
    for i,mat in enumerate((m.hull,m.bronze,m.cobalt,m.indigo)):
        z=.248+i*.15
        pts=[]
        for j in range(45):
            x=6.89*(j/44.-.5)
            v=min(1.97,-.69+i*.091+.244*math.sin(i*1.44+x*3.07)+abs(x/2.34)**2.4)
            pts.append((x,-2.14,v-.46*i))
        relief(m,.0,.0,z,pts,.11,mat)
        stripe(m,[(x,b,z+.115)for x,a,b in pts],.044,m.brass)
    for s in (-1.,1.):
        q=m.moved(side=s)
        for j in range(6):
            h=.342+(1.-math.cos(j*math.pi/14.))*3.2
            q.box(2.398-j*.148,.672-h*.5,.579,.109,h,.206,m.hull)
        q.box(1.711,.592,.65,.364,2.09,.238,m.cobalt,cut=.16)
        q.box(1.713,.712,.819,.105,1.89,.129,m.brass,cut=.051)
        q.box(1.711,1.621,.644,.454,.141,.339,m.hull,cut=.055)
        q.drum(1.711,1.61,.833,.075,.075,.032,m.warm,n=12)
        for k in range(8):
            a=(1.611,1.482-.1*k,.626)
            b=(.045+k*.193,.731,.622)
            q.beam(a,b,.024,m.brass)
    m.box(.0,.671,.684,5.46,.152,.267,m.bronze)
    m.box(.0,.714,.826,5.451,.05,.041,m.warm)
    for i in range(4):
        m.box(.0,-.816-.101*i,.836,3.25-.487*i,.037,.071,m.cyan if i==0 else m.brass)


def instrument(m,side):
    angle=-114. if side<0 else 41.
    # Counterweighted tide dial. Engraved inner datum, two witnesses
    # on the travelling bezel and the winding key at six o'clock.
    m.drum(.0,.0,.24,1.741,1.741,.331,m.graphite,n=56)
    m.ring(.0,.0,.326,1.924,1.924,.09,.11,m.brass,segments=64)
    m.ring(.0,.0,.432,1.761,1.761,.103,.108,m.hull,segments=64)
    for j in range(60):
        q=m.moved(yaw=6.*j)
        h=.24 if j%5==0 else .117
        face(q,1.606-h*.5,.0,.415,h,.053 if j%5==0 else .031,m.brass)
        if j%5==0:
            q.box(1.8,.0,.341,.234,.093,.089,m.graphite)
    sweep(m,.0,.0,.412,1.277,.015,.0,360.,m.brass,64)
    sweep(m,.0,.0,.429,1.245,.045,-153.,212.,m.cyan,43)
    p=m.moved(yaw=angle)
    relief(p,.0,.0,.594,((-.603,-.102,.102),(.32,-.094,.094),(1.498,-.027,.027)),.139,m.brass)
    p.drum(-.525,.0,.611,.168,.168,.21,m.bronze,n=16)
    p.box(.89,.0,.744,.98,.046,.038,m.warm)
    p.drum(.0,.0,.519,.315,.315,.278,m.bronze,n=32)
    p.drum(.0,.0,.684,.204,.204,.297,m.hull,n=24)
    washer(m,.0,.0,.837,.134)
    mono(m,.0,.726,.41,.322,m.hull)
    for j in range(3):
        q=m.moved(yaw=j*120.+30.)
        q.box(1.978,.0,.223,.322,.237,.37,m.bronze)
        q.box(1.838,.0,.413,.216,.132,.096,m.brass)
        washer(q,1.828,.0,.469,.052)


def case(m,width):
    # A rolled external brass return meets the existing roof columns.
    m.box(.0,.0,-.055,width,4.749,.19,m.cobalt,cut=.27,segments=5)
    m.rim(.0,.0,.036,width,4.749,.181,.268,.981,m.bronze,5)
    m.rim(.0,.0,.222,width-.218,4.548,.135,.243,.738,m.hull,5)
    m.rim(.0,.0,1.017,width-.08,4.661,.096,.325,.11,m.brass,5)
    m.rim(.0,.0,.254,width-.473,4.271,.041,.141,.039,m.warm,3)
    # The broad pane is a single inserted outward face. There is no
    # duplicate back surface to darken the exhibit at grazing incidence.
    face(m,.0,.0,1.006,width-.281,4.434,m.glass,.191,5)
    for side in (-1.,1.):
        m.box(.0,2.095*side,.869,width-.807,.045,.151,m.warm)
        for u in (-.41,.0,.41):
            washer(m,u*width,2.286*side,1.124,.034)
        for v in (-1.143,.0,1.143):
            m.box(side*(width*.5-.121),v,1.124,.267,.497,.093,m.graphite,cut=.077)
            m.box(side*(width*.5-.121),v,1.173,.132,.417,.052,m.brass,cut=.042)
            washer(m,side*(width*.5-.121),v,1.203,.047)


def caption(m,x,w,title,legend_text,number):
    q=m.moved(x,-2.993,.0)
    q.box(.0,.0,.033,w,.874,.238,m.graphite,cut=.069)
    q.rim(.0,.0,.148,w-.074,.808,.03,.067,.039,m.brass)
    q.box(-.365*w,.0,.164,.041,.671,.05,m.brass)
    label_x=.0675*w
    route(q,-.431*w,.0,.157,number,w*.102,.47,m.hull)
    legend(q,title,label_x,.115,.157,w*.648,.255,m.hull)
    legend(q,legend_text,label_x,-.173,.157,w*.666,.106,m.warm)
    mono(q,.451*w,.0,.157,.151,m.brass)


def side(m,s):
    # Floor z1.23, case bottom 3.5145. Distinct east/west records,
    # with the pairing reversed around the actual external uprights.
    e=m.moved(14.526*s,2.,5.889,yaw=s*90.).elevation()
    for x,w in ((-s*1.999,7.322),(s*4.379,4.694)):
        q=e.moved(x,.0,.0)
        case(q,w)
        q=q.moved(z=.029)
        if w>5.:
            if s<0:
                packet(q)
            else:
                chart(q)
        else:
            instrument(q,s)
        for side in (-1.,1.):
            # Return to the stone behind the mullions. Suspended from
            # the existing lintel without impinging on the side passage.
            q.box((w*.5-.447)*side,2.37,.305,.236,.234,.905,m.bronze)
            q.beam(((w*.5-.447)*side,2.446,.105),((w*.5-.447)*side,2.303,.925),.116,m.brass)
    if s<0:
        caption(e,1.999,7.322,"BEFORE ARCHIVE WAY","FERRY LANDING   WEST STEPS","14")
        caption(e,-4.379,4.694,"LOW WATER","THE MORNING FOLIO","01")
    else:
        caption(e,-1.999,7.322,"THE NEW CROSSING","ABOVE THE CHANNEL   EAST BANK","15")
        caption(e,4.379,4.694,"HIGH WATER","THE EVENING FOLIO","02")


def build(m):
    for s in (-1.,1.):
        side(m,s)
