"""Work lights and objects set out on the three original reading desks."""
from __future__ import annotations

import math

from ..reading.folio import DESKS
from ..waterfront_mesh import oval
from ..reading.forms import face, mono, sweep, washer
from .leaves import ticket, pencil


def shade(m,metal,automatic):
    """A rounded enamel hood around the existing green canvas insert.

    Leave the live diffuser, page optic, numbered top bail, lamp-post
    clearance and end bearings intact. The post and original shade
    envelope are from streets.shelves.study and reading.folio.shade.
    """
    profile=((-1.,1.178),(-1.,1.234),(-.977,1.267),(-.932,1.288),
             (-.813,1.306),(-.656,1.316),(-.347,1.323),(.0,1.325),
             (.347,1.323),(.656,1.316),(.813,1.306),(.932,1.288),
             (.977,1.267),(1.,1.234),(1.,1.178))
    # Turn each edge into a raised brass bead. The continuous sheet
    # reaches under both bands and the cap, with no overlapping faces.
    # There is 3 mm clearance at the brass saddle up at 1.3305.
    for lower,upper in zip(profile,profile[1:]):
        y,z=lower
        v,h=upper
        m.face([(-.227,.109*y,z),(.227,.109*y,z),(.227,.109*v,h),(-.227,.109*v,h)],metal)
    for s in (-1.,1.):
        q=m.moved(side=s)
        q.loft([[(x,.111*y,z+.0025)for y,z in profile[::-1]]
                for x in (.2215,.231)],m.bronze)
        q.loft([[(x,.112*y,z+.002)for y,z in profile[::-1]]
                for x in (.208,.218)],m.brass)
        # Fixed valance on each side conceals the optics of the old lamp
        # but not the actual warm source. Its small apertures echo the chart.
        v=m.moved(.0,-s*.108,1.214,yaw=.0 if s>0 else 180.)
        v.box(.0,-.001,-.031,.47,.015,.019,m.brass,cut=.005)
        v.box(.0,.004,-.042,.433,.009,.006,m.warm)
        v.box(.0,.007,.065,.413,.014,.006,m.bronze)
        p=v.elevation(.0,-.002,.0)
        for k in (-1.,1.):
            p.box(.197*k,.017,.0,.013,.093,.004,m.bronze)
            for j in range(2):
                face(p,.126*k,-.007+j*.009,.002,.124,.0029,m.brass)
        # The clamped transmission dial is thin enough for the swing arm.
        p.drum(.0,.018,.001,.041,.035,.015,m.bronze,n=18)
        p.drum(.0,.018,.009,.035,.029,.004,m.cobalt,n=18)
        mono(p,.0,.018,.0116,.02,m.brass)
    if automatic:
        # A pull, on the right, well inside the corner of the worktop.
        m.beam((.19,-.085,1.19),(.191,-.086,1.061),.005,m.brass,n=6)
        m.drum(.191,-.086,1.077,.012,.012,.025,m.bronze,n=10)
        m.drum(.191,-.086,1.064,.009,.009,.018,m.amber,n=10)
    # The formed collar around the foot is above the post's real bronze disc.
    m.ring(.0,.0,.822,.076,.076,.009,.019,m.brass,18)
    for i in range(4):
        a=math.radians(i*90.+30.)
        washer(m,.062*math.sin(a),.062*math.cos(a),.834,.007)


def press(m):
    # Hinged date stamp on the blotter, not a second interactable bell.
    m.taper(.0,.0,.0,.131,.089,.017,[(.0,.0),(.006,.0),(.017,.006)],m.wood,n=3)
    m.box(.0,.0,.018,.126,.082,.019,m.bronze,cut=.011)
    m.box(.0,.0,.028,.104,.057,.008,m.cobalt,cut=.013)
    for s in (-1.,1.):
        x=.047*s
        m.box(x,.0,.046,.017,.069,.038,m.brass,cut=.007)
        m.beam((x,-.022,.061),(x,.014,.124),.011,m.bronze,n=6)
        m.section(x,.0,.076).drum(.0,.0,.0,.026,.026,.021,m.graphite,16)
    for i in range(5):
        x=.016*(i-2)
        m.section(x,.0,.074).drum(.0,.0,.0,.032,.032,.014,m.bronze if i==2 else m.hull,14)
        for side in (-1.,1.):
            m.box(x,.031*side,.074,.009,.009,.004,m.graphite)
    m.box(.0,.017,.129,.112,.03,.018,m.brass,cut=.008)
    m.beam((-.064,.017,.159),(.064,.017,.159),.025,m.hide,n=10)
    m.drum(.0,.017,.145,.017,.017,.033,m.bronze,12)


def docket(m):
    q=m.moved(-.564,-.413,.797,yaw=-8.)
    q.box(.0,.0,.002,.457,.281,.004,m.hide,cut=.027,segments=3)
    q.rim(.0,.0,.004,.428,.26,.004,.018,.0015,m.bronze,2)
    ticket(q.moved(-.099,.011,.005,yaw=-11.),7,True)
    ticket(q.moved(-.093,.046,.008,yaw=8.),14,True)
    pencil(q.moved(-.08,-.077,.005,yaw=-84.))
    press(q.moved(.091,.036,.005,yaw=7.))
    # Carbon ribbon in its low tin with the lid slid to the side.
    q.drum(.066,-.076,.015,.04,.04,.021,m.bronze,20)
    q.drum(.066,-.076,.026,.034,.034,.005,m.red,20)
    q.drum(.141,-.084,.008,.036,.036,.006,m.brass,n=20)
    q.ring(.141,-.084,.013,.0345,.0345,.003,.009,m.cobalt,20)
    face(q,.141,-.084,.0115,.029,.014,m.hide)


def maps(m):
    p=m.moved(.012,-.439,.798,yaw=5.)
    # Worn chart case with a partly released thong and paper insert.
    p.box(.0,.0,.01,.567,.291,.023,m.hide,cut=.013,segments=2)
    p.box(.0,.0,.019,.539,.263,.014,m.wall,cut=.012)
    p.box(-.022,.009,.033,.523,.274,.013,m.cobalt,cut=.009)
    p.box(-.226,.006,.044,.031,.282,.009,m.bronze)
    p.box(-.223,.023,.048,.054,.064,.012,m.brass,cut=.009)
    p.box(-.224,.024,.055,.031,.034,.009,m.bronze,cut=.006)
    for i in range(6):
        q=p.moved(.139+i*.021,.022,.04,yaw=6.-3.*i)
        q.box(.0,.0,.002,.014,.21,.005,m.hide if i%2 else m.brass)
    q=p.moved(.0,.025,.04)
    sweep(q,.0,.0,.001,.103,.004,21.,313.,m.brass,22)
    mono(q,.0,.0,.001,.058,m.wall)
    for k in range(5):
        q.box(.209,-.129+k*.021,.0,.031,.011,.009,m.brass)
    pencil(m.moved(-.356,-.291,.797,yaw=41.))


def ferrule(m):
    # The 26 mm rim fits the legs of the existing map and optics tables.
    # The lower edge follows the floor, inside the surveyed table envelope.
    for side in (-1.,1.):
        p=m.moved(side*1.148,.0)
        def profile(points):
            # Matching ring stations preserve a continuous rolled edge
            # where the enamel, bronze and brass transitions meet.
            before=None
            for radius,z,mat in points:
                ring=oval(.0,.0,z,radius,radius,20)
                if before is not None:
                    p.band(before,ring,mat)
                before=ring
        profile(((.361,-.0005,None),(.383,.014,m.graphite),
                 (.377,.025,m.graphite),(.342,.043,m.graphite)))
        profile(((.356,.084,None),(.383,.091,m.brass),(.376,.108,m.brass),
                 (.245,.133,m.cobalt),(.195,.157,m.cobalt),(.203,.168,m.brass),
                 (.194,.195,m.brass),(.179,.211,m.graphite),
                 (.178,.587,m.graphite),(.198,.612,m.graphite),
                 (.22,.638,m.bronze),(.259,.698,m.bronze),(.245,.714,m.bronze)))
        for i in range(8):
            u=p.moved(yaw=45.*i)
            # The three visible faces of each brass flute. Both ends
            # disappear into the collars, the rear into the column.
            path=((-.012,-.16),(-.012,-.185),(.012,-.185),(.012,-.16))
            for (x,y),(a,b) in zip(path,path[1:]):
                u.face([(x,y,.185),(a,b,.185),(a,b,.607),(x,y,.607)],m.brass)
        # A shadow line and a narrow enamel insert just below each edge.
        q=m.moved(yaw=0. if side<0. else 180.)
        q.box(.0,-.603,.688,2.872,.051,.039,m.graphite,cut=.021)
        q.box(.0,-.629,.684,2.828,.009,.011,m.brass)
        q.box(.0,-.638,.723,2.883,.018,.009,m.cobalt)
        for sign in (-1.,1.):
            x=1.149*sign
            q.box(x,-.622,.678,.129,.037,.076,m.bronze,cut=.015)
            q.box(x,-.647,.684,.086,.015,.026,m.brass)


def build(m):
    for i,frame in enumerate(DESKS):
        q=m.moved(*frame)
        ferrule(q)
        for s in (-1.,1.):
            shade(q.moved(1.148*s),m.blue if i!=2 else m.cobalt,i==0 and s<0.)
        if i==0:
            docket(q)
        elif i==2:
            maps(q)
