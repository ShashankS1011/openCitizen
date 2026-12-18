"""The last Arden ferry. A scale diorama built inside the model's open bays.

Distinct activities under the lit eaves of the exhibit. The slings,
clear perimeter glazing, sliding saddles and destination stay visible.
Everything here is part of the static museum exhibit, not a live actor.
"""
from __future__ import annotations

import math

from ..reading.packet import HANG
from ..reading.forms import bezier, face, line, mono
from ..waterfront_mesh import oval


def turning(p,rows,slot,n=10):
    p.loft([oval(x,.0,z,a,b,n) for x,z,a,b in rows],slot)


def seated(m,clothes,cap,angle,reading,neck):
    # A lacquered miniature with separate limbs, manuscript or travelling
    # satchel, cap and scarf. The boots make contact with the cabin sole.
    turning(m,((.018,-.002,.044,.058),(.014,.039,.048,.064),
               (.021,.099,.039,.073),(.018,.137,.04,.081),
               (.022,.149,.032,.061),(.027,.156,.024,.037)),clothes,12)
    m.drum(.025,.0,.16,.023,.028,.019,m.bronze,10)
    side=1. if angle>0 else -1.
    for s in (-1.,1.):
        m.beam((.012,s*.029,.027),(.149,s*.039,.013),.051,m.cobalt,n=7)
        m.beam((.143,s*.039,.021),(.134+s*.011,s*.039,-.123),.04,m.slate,n=7)
        m.box(.153+s*.011,s*.039,-.122,.081,.044,.026,m.bronze,cut=.011,segments=2)
        elbow=(.046,.082*s,.062)
        m.beam((.021,.061*s,.126),elbow,.039,clothes,n=7)
        palm=(.113,.043*s,.109)if reading else(.112,s*.047,.038)
        m.beam(elbow,palm,.031,clothes,n=7)
        m.drum(*palm,.017,.016,.022,m.brass,8)
    head=m.moved(neck,.0,.167,yaw=angle)
    turning(head,((.006,-.005,.021,.018),(.008,.007,.031,.027),
                  (.0,.03,.037,.033),(.0,.054,.031,.026),
                  (.0,.057,.017,.02)),m.brass)
    head.box(.041,.0,.025,.011,.011,.011,m.brass,cut=.004)
    if cap:
        head.drum(.009,.0,.044,.059,.046,.008,m.bronze,14)
        turning(head,((.0,.043,.042,.038),(-.006,.064,.037,.034),
                      (-.004,.076,.021,.022)),m.hull)
        head.drum(.0,.0,.054,.041,.038,.009,m.cobalt,12)
    else:
        turning(head,((-.014,.019,.024,.033),(-.006,.037,.04,.036),
                      (-.006,.061,.035,.033),(-.004,.071,.014,.015)),m.bronze)
        head.drum(-.039,.0,.023,.018,.021,.037,m.graphite,10)
    m.drum(.023,.0,.145,.043,.051,.018,m.wall,12)
    m.beam((.058,side*.019,.145),(.062,side*.041,.072),.016,m.wall)
    if reading:
        q=m.moved(.112,.0,.108,yaw=90.)
        for s in (-1.,1.):
            a=(.0,-.012,-.039)
            b=(s*.067,.016,-.036)
            c=(s*.071,-.012,.053)
            d=(.0,-.04,.057)
            pts=[a,b,c,d]
            q.face(pts if s>0 else pts[::-1],m.red)
            q.face([(x,y+.002,z)for x,y,z in (pts if s<0 else pts[::-1])],m.wall)
            q.beam(b,c,.005,m.brass)
        q.beam(a,d,.007,m.brass)
    else:
        q=m.moved(.105,.0,.064,yaw=87.)
        q.box(.0,.0,.0,.124,.071,.044,m.hide,cut=.01)
        q.box(.0,.0,.018,.131,.076,.019,m.bronze,cut=.01)
        for s in (-1.,1.):
            q.box(.043*s,.0,.028,.012,.074,.005,m.hull)


def guests(m):
    # Four pegs in fourteen benches leave clear views to the far bank.
    # Ferryman, readers and an overnight case. Position them between the
    # actual leaning mullions rather than evenly at the window centres.
    for row,s,dx,dy,yaw,slot,cap,book,neck in (
            (0,1.,-.016,.132,24.,m.red,False,True,.013),
            (3,-1.,.006,.127,-9.,m.hull,False,True,.031),
            (4,-1.,.013,.026,-5.,m.red,True,False,.039),
            (6,1.,.015,.126,54.,m.blue,True,False,.037)):
        seated(m.moved(-1.299+.408*row+dx,s*.441+dy,.559),slot,cap,yaw,book,neck)
    # Stowed luggage on a spare bench.
    case=m.moved(.74,.459,.559,yaw=-9.)
    case.box(.0,.0,.056,.117,.238,.112,m.hide,cut=.029,segments=2)
    for y in (-.071,.071):
        case.box(.0,y,.057,.123,.019,.115,m.bronze,cut=.006)
        case.box(.0,y,.115,.05,.027,.011,m.brass)
    case.beam((.0,-.039,.124),(.0,.039,.124),.014,m.graphite)
    for s in (-1.,1.):
        case.drum(.0,.037*s,.115,.009,.009,.019,m.brass,8)


def loops(m):
    # Tungsten hand loops under the upper conductor. A narrow layer of
    # translucent-looking ribbed opal alternates with open stretches.
    for sign in (-1.,1.):
        y=.259*sign
        m.beam((-1.495,y,.827),(1.475,y,.827),.025,m.brass,n=8)
        for j in range(4):
            x=-1.223+j*.794
            m.beam((x,y,.859),(x,y,.828),.028,m.bronze)
        for j in range(6):
            x=-1.144+j*.434
            m.beam((x,y,.839),(x-.006,y,.774),.011,m.hide,n=6)
            h=m.elevation(x-.006,y,.75)
            h.ring(.0,.0,.0,.03,.032,.009,.011,m.brass,14)
            h.box(.0,-.027,.0,.032,.008,.014,m.wall)
        for j in range(7):
            x=-1.167+.389*j
            # Valanced roof diffuser and timber ceiling ribs.
            m.box(x,sign*.476,.846,.329,.229,.028,m.bronze,cut=.037)
            m.box(x,sign*.476,.829,.294,.194,.009,m.warm,cut=.032)
            m.box(x,sign*.584,.83,.294,.023,.026,m.hull)
            m.box(x-.185,sign*.352,.847,.022,.683,.032,m.hull)
            m.box(x-.185,sign*.352,.827,.013,.685,.009,m.warm)
        # Brushed sill with alternating small route lights.
        for j in range(8):
            x=-1.34+.383*j
            m.box(x,.792*sign,.436,.347,.023,.017,m.brass)
            if j not in (0,3,7):
                m.box(x,.809*sign,.435,.212,.012,.011,m.warm)
    for x in (-1.508,-.79,.748,1.501):
        m.drum(x,.0,.642,.013,.013,.434,m.brass,8)
        m.drum(x,.0,.449,.021,.021,.048,m.bronze,10)
    # One opaline route strip gives the central bay a different silhouette.
    for x in (-1.13,1.125):
        m.box(x,.0,.735,.342,.043,.218,m.bronze,cut=.014)
        m.box(x,.0,.847,.241,.051,.047,m.graphite,cut=.014)
        for s in (-1.,1.):
            p=m.moved(x,s*.022,.734,yaw=180 if s>0 else .0).elevation()
            face(p,.0,.0,.002,.312,.182,m.warm,.014)
            mono(p,.0,.0,.004,.068,m.cobalt)
            for side in (-1.,1.):
                for j in range(2):
                    face(p,side*.119,.028-.049*j,.004,.047,.016,m.bronze)


def wheelhouse(m):
    # Raised amber visors under the existing white roof. The model's
    # stepped wheelhouse is solid, so the inset shutters are dark enamel.
    for sign in (-1.,1.):
        def uv(x,t,offset=.0):
            return x-.026*t,sign*(.566-.082*t+offset),1.079+.181*t
        for a,b in ((.608,.811),(.892,1.106),(1.191,1.277)):
            pts=(uv(a,.0),uv(b,.0),uv(b,1.),uv(a,1.))
            m.face(pts if sign<0 else pts[::-1],m.graphite)
            m.beam(pts[2],pts[3],.019,m.brass)
            m.beam(pts[0],pts[1],.016,m.warm)
            m.beam(uv(a+.046,.124,.003),uv(a+.021,.923,.003),.01,m.slate)
        m.beam((.462,.503*sign,1.299),(1.306,.503*sign,1.299),.041,m.bronze)
        m.beam((.463,.515*sign,1.277),(1.286,.515*sign,1.277),.015,m.brass)
        m.drum(.259,.43*sign,1.0,.081,.081,.086,m.bronze,12)
        m.drum(.259,.43*sign,1.055,.049,.049,.061,m.brass,12)
        m.drum(.259,.43*sign,1.094,.027,.027,.035,m.lit,12)
        m.beam((1.598,.018*sign,1.082),(1.598,sign*.264,1.082),.021,m.warm)
        m.beam((1.538,.018*sign,1.286),(1.538,sign*.264,1.286),.026,m.brass)
    # Compact weather vane with its own counterweight.
    p=m.moved(.484,.0,1.57)
    p.drum(.0,.0,.037,.022,.022,.109,m.brass,10)
    p.drum(.0,.0,.088,.039,.039,.048,m.cobalt,10)
    p.drum(.0,.0,.12,.024,.024,.024,m.warm,10)
    p.beam((-.078,.0,.103),(.116,.0,.103),.018,m.hull)
    p.box(-.106,.0,.109,.069,.017,.085,m.brass,cut=.008)



def pennant(m,loop,i,ink,length):
    # A paper slip stiffened with a tiny contrasting sewn hem. Turn
    # each side independently, leaving thickness at the leeward edge.
    arc=math.sin(i*1.96)
    def at(s,t,d=.0):
        notch=(1.-abs(s))*.39 if i in (1,4,6) else .0
        k=t*(1.-notch)
        width=.104 if i in (1,4,6) else .124*(1.-k*.94)
        x,y,z=loop
        return (x+width*s-.081*k,
                y+.048*math.sin(s*1.43+t*2.73)*t+.04*arc*t+d,
                z-.004-length*k+.037*s*t*arc)
    for j in range(4):
        a,b=j*.25,(j+1)*.25
        for side in (-1.,1.):
            left, right = (-1.,.0) if side<0 else (.0,1.)
            slot=m.linen if j==2 and i in (1,5,6) else ink
            for k in (-1.,1.):
                p=[at(s,t,.002*k)for s,t in ((left,a),(right,a),(right,b),(left,b))]
                m.face(p if k>0 else p[::-1],slot)
        m.face([at(1.,a,-.002),at(1.,b,-.002),at(1.,b,.002),at(1.,a,.002)],m.bronze)
        m.face([at(-1.,a,.002),at(-1.,b,.002),at(-1.,b,-.002),at(-1.,a,-.002)],m.bronze)
    for t in (-1.,1.):
        x,y,z=at(t,.0)
        m.drum(x,y,z,.009,.009,.046,m.brass,6)
    m.beam(at(-1.,.0),at(1.,.0),.021,m.hull)


def bunting(m):
    # The historical colours run from a stepped endpost on the stern
    # landing to the forecast strip of the pilot house.
    p=m.moved(-2.538,.0,.301)
    p.drum(.0,.0,.035,.136,.111,.087,m.bronze,14)
    p.drum(.0,.0,.118,.057,.057,.117,m.cobalt,12)
    p.drum(.0,.0,.632,.018,.018,1.19,m.brass,10)
    p.drum(.0,.0,1.216,.032,.032,.089,m.bronze,10)
    p.drum(.0,.0,1.271,.023,.023,.041,m.warm,12)
    for sign in (-1.,1.):
        p.beam((.0,.0,.267),(.056,.406*sign,.0),.016,m.bronze,n=6)
    p.beam((.0,.169,1.218),(.0,-.169,1.218),.021,m.brass)
    curve=bezier((-2.54,.113,1.518),(-1.661,.14,1.381),
                 (-.348,.294,1.286),(.481,.312,1.566),36)
    line(m,curve,.013,m.bronze,n=6)
    for i,ink in enumerate((m.wine,m.linen,m.blue,m.wine,m.blue,m.cobalt,m.wine,m.linen)):
        anchor=curve[4*i+4]
        pennant(m,anchor,i,ink,.184+.048*math.cos(i*.89))
    m.beam((-2.538,.0,1.186),(-2.538,.0,1.353),.048,m.hull,n=8)
    # Spring ladders are part of the cutaway on the aft deck.
    for sign in (-1.,1.):
        y=.722*sign
        for j in range(2):
            x=-2.33+.221*j
            m.beam((x,y,.222),(x,y,.548),.021,m.hull,n=6)
            m.beam((x,y,.548),(x,y+.072*sign,.465),.021,m.brass,n=6)
        for j in range(3):
            m.beam((-2.331,y,.322+j*.068),(-2.101,y,.322+j*.068),.018,m.brass,n=6)


def struts(m):
    for x in (-1.549,1.27):
        for s in (-1.,1.):
            a=(x+.064,.779*s,.128)
            b=(x-.048,.971*s,-.187)
            c=(x-.216,.74*s,-.579)
            m.beam(a,b,.062,m.bronze,depth=.089)
            m.beam(b,c,.042,m.hull,n=8)
            g=m.moved(*b,yaw=180. if s>0. else 0.)
            h=g.elevation()
            h.drum(.0,.0,.0,.067,.067,.129,m.cobalt,12)
            h.drum(.0,.0,.062,.055,.055,.022,m.brass,12)
            h.drum(.0,.0,.082,.032,.032,.021,m.warm,10)
            m.beam((x-.103,.71*s,-.282),b,.043,m.brass)
            m.box(x+.026,.787*s,.071,.221,.141,.057,m.bronze,cut=.027)
    # Painted sponson flashes, inboard of the existing chine.
    for s in (-1.,1.):
        for i in range(3):
            x=-2.054+.139*i
            m.beam((x,.773*s,.029),(x+.074,.782*s,.162),.037,m.hull)


def keel(m):
    # Seen from the base of the stairs. A reinforced bridge-deck
    # between the hulls, with two exposed trunks and a glazed strip.
    p=m.elevation(.0,.0,.145).elevation()
    p.taper(-.026,.0,.0,4.285,.737,.209,
            [(.0,.031),(.079,.0),(.106,.0),(.149,.065)],m.bronze,n=3)
    p.taper(-.026,.0,.142,4.146,.602,.167,
            [(.0,.0),(.036,.022)],m.cobalt,n=4)
    p.rim(-.026,.0,.166,4.136,.592,.015,.165,.013,m.brass,4)
    p.taper(-.051,.0,.175,3.741,.236,.114,
            [(.0,.0),(.025,.016),(.052,.051)],m.graphite,n=4)
    p.box(-.053,.0,.226,3.618,.117,.018,m.bronze,cut=.052,segments=3)
    for j in range(10):
        x=-1.679+j*.358
        p.box(x,.0,.239,.312,.071,.018,m.warm if j in (1,4,5,8) else m.hull,
              cut=.023,segments=2)
    for side in (-1.,1.):
        y=side*.191
        p.beam((-1.817,y,.179),(1.779,y,.179),.052,m.brass,n=8)
        for x in (-1.406,-.821,.717,1.434):
            p.box(x,y,.197,.067,.098,.053,m.bronze,cut=.016)
            p.box(x,y,.223,.039,.063,.011,m.hull,cut=.007)
        p.beam((-1.875,.368*side,.103),(1.843,.368*side,.103),.042,m.brass,n=6)
    # A clamped bearing around the central journal.
    p.drum(-.055,.0,.212,.211,.211,.084,m.bronze,24)
    p.drum(-.055,.0,.259,.179,.179,.021,m.cobalt,24)
    p.ring(-.055,.0,.271,.156,.156,.012,.012,m.brass,22)
    mono(p,-.055,.0,.272,.112,m.hull)
    for x in (-1.796,-.641,.548,1.676):
        for sign in (-1.,1.):
            stem=(x,.517*sign,-.067)
            m.beam((x,.311*sign,.061),stem,.072,m.bronze,depth=.096)
            m.beam((x-.016,.322*sign,.031),stem,.046,m.brass)
    # A brass toe follows each inner keel. The total height stays
    # well above both the existing lifting foils and every walkway.
    for sign in (-1.,1.):
        pts=[(x,.593*sign,z)for x,z in (
              (-2.56,-.133),(-2.28,-.179),(-1.67,-.192),
              (1.12,-.192),(1.74,-.191),(2.18,-.161),(2.446,-.1))]
        line(m,pts,.061,m.bronze,depth=.028)
        line(m,[(x,y,z-.012)for x,y,z in pts],.013,m.brass)


def build(m):
    q=m.moved(*HANG)
    guests(q)
    loops(q)
    bunting(q)
    wheelhouse(q)
    struts(q)
    keel(q)
