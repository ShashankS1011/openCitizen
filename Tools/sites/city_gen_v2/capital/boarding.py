"""Arrival bridge climbing from the original ferry apron into the ferry hall."""
from __future__ import annotations

from .motifs import arrow, balustrade, light, navigation, pile, sign
from .plan import BASE, BOARDING, EAST, FIRST, GOING, STEPS


def bridge(p):
    # Keep the 4.4 m stepped approach between the benches and the foot
    # of the original Spice Pier stairs. Step past the waist-high rail.
    half=2.17
    for j in range(STEPS):
        z=BASE*(j+1)/STEPS
        x=BOARDING-GOING*(j+.5)
        p.box(x,.0,z*.5,GOING+.003,half*2,z,p.stone,True)
        p.box(x+GOING*.38,.0,z+.003,.049,half*2-.119,.014,p.bronze)
        p.box(x+GOING*.503,.0,z-.073,.021,half*2-.249,.026,p.warm)
    span=FIRST-EAST
    center=EAST+span*.5
    p.box(center,.0,BASE-.158,span+.01,4.94,.316,p.steel,True)
    p.box(center-.759,.0,BASE-.449,span-2.331,4.846,.367,p.slate)
    for i in range(16):
        x=EAST+span*(i+.5)/16
        p.box(x,.0,BASE+.004,span/16-.027,4.128,.019,p.timber,cut=.041)
        for s in (-1.,1.):
            p.box(x,s*1.876,BASE+.016,span/16-.151,.064,.008,p.brass)
            if i%2==0:
                p.box(x,s*1.992,BASE+.019,.422,.077,.01,p.warm)
    for s in (-1.,1.):
        y=s*2.114
        balustrade(p,(BOARDING+.351,y,.0),(BOARDING,y,.0),True,steps=True)
        balustrade(p,(BOARDING,y,.0),(FIRST,y,BASE),True,steps=True)
        balustrade(p,(FIRST,y,BASE),(EAST,y,BASE),True)
        p.box(center,y,BASE-.346,span-.78,.462,.269,p.cobalt)
        p.box(center,y*1.061,BASE-.236,span-.619,.083,.065,p.white)
    for j in range(5):
        x=EAST+1.466+j*3.842
        for s in (-1.,1.):
            p.beam((x,s*2.236,BASE-.26),(x,s*2.551,BASE+3.674),.24,p.steel,.294,True)
            p.beam((x,s*2.049,BASE+.211),(x,s*2.323,BASE+3.626),.066,p.cyan)
            p.beam((x,s*2.408,BASE+2.491),(x,s*.56,BASE+4.214),.173,p.bronze)
            p.beam((x,s*2.433,BASE+3.58),(x,.0,BASE+4.355),.218,p.cobalt)
            p.box(x,s*2.236,BASE+.39,.417,.471,.92,p.slate,cut=.075)
            if j%2==0:
                pile(p.moved(z=BASE-.384),x,s*1.851,.574,26.)
        p.box(x,.0,BASE+3.691,.25,5.551,.213,p.slate)
        light(p.moved(x,.0,BASE+3.501,90.),.0,.0,.0,3.321)
    # Two rounded barrel roofs with a continuous clerestory.
    for s in (-1.,1.):
        p.beam((center,s*2.789,BASE+3.514),(center,.0,BASE+4.39),span+.22,p.cobalt,.161)
        p.box(center,s*2.772,BASE+3.565,span+.426,.241,.374,p.steel,cut=.061)
        p.box(center,s*2.906,BASE+3.583,span+.417,.029,.07,p.warm)
        for j in range(15):
            x=EAST+.711+1.246*j
            p.beam((x,s*2.787,BASE+3.61),(x,.0,BASE+4.492),.128,p.brass,.113)
    p.box(center,.0,BASE+4.527,span+.532,.534,.183,p.bronze,cut=.079)
    frame=p.moved(FIRST-.889,.0,BASE+3.43,90.)
    sign(frame,"CAPITAL  QUAY",4.972,.916)
    sign(frame.moved(y=.149,yaw=180.),"SPICE  PIER",4.926,.909)
    for y in (-1.652,1.652):
        frame.box(y,.044,.597,.06,.136,.491,p.slate)
    # Primary guide sign directly in the landing field of view, on a
    # single pier rooted just beyond the existing north railing.
    q=p.moved(-4.805,5.352,.0)
    pile(q,.0,.0,.407,23.)
    q.box(.0,.0,.709,.312,.23,3.19,p.trim)
    q.box(.0,.0,1.841,5.332,.19,1.692,p.cobalt,cut=.051)
    sign(q.moved(z=2.261),"CAPITAL  QUAY",5.683,.98)
    q.text("LIFT  AND  BERTHS",.36,-.132,1.519,4.08,.241,p.white)
    arrow(q,-2.018,-.164,1.511,False)
    q.box(.0,.0,1.094,5.407,.216,.138,p.steel)
    navigation(p.moved(FIRST-2.491,2.291,BASE+2.162,90.),"04",.424)

