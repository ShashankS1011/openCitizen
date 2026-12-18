"""Starling Post signwriting, bird and letterpress details."""
from __future__ import annotations
import math


def bird(p,x,y,z,w,colour,sun=None):
    # Swept wings and a forked tail in a brass-lined circular postmark.
    q=p.elevation(x,y,z)
    if sun is not None:
        q.ring(.0,.0,.0,.451*w,.451*w,.015*w,.014,sun,36)
        q.drum(.173*w,.124*w,.009,.121*w,.121*w,.008,sun,26)
    for t in (((-.51,.269),(-.087,-.017),(.048,.01)),
              ((-.466,.143),(-.039,-.064),(.17,.016)),
              ((-.408,.021),(-.012,-.102),(.163,-.034)),
              ((-.212,-.287),(.144,-.023),(.012,-.055)),
              ((-.13,-.31),(.119,-.028),(-.041,-.082)),
              ((.021,-.089),(.28,.032),(.095,.061)),
              ((-.053,-.047),(.488,.362),(.028,.046)),
              ((.093,-.022),(.38,.151),(.044,.031)),
              ((.168,.024),(.282,.022),(.197,.05))):
        if sum(t[i-1][0]*pt[1]-pt[0]*t[i-1][1] for i,pt in enumerate(t))<0.:
            t=t[::-1]
        q.loft([tuple((a*w,b*w,th) for a,b in t) for th in (.013,.021)],colour)


def plate(p,x,y,z,w,h,title,colour,sub=None):
    q=p.elevation(x,y,z)
    q.box(.0,.0,.0,w,h,.139,p.bronze,cut=.107*h,segments=4)
    q.box(.0,.0,.066,w-.058,h-.054,.083,p.darkport,cut=.09*h,segments=4)
    q.rim(.0,.0,.109,w-.143,h-.125,.011,.068*h,.008,p.brass,3)
    u=.146*h if sub else .0
    p.text(title,x,y-.122,z+u,w-.32*h,h*(.309 if sub else .524),colour)
    if sub:
        p.text(sub,x,y-.121,z-.221*h,w-h*.431,h*.133,p.wall)


def way(p,x,y,z,title,back,w,h,drop):
    for s in (-1.,1.):
        p.beam((x+s*w*.397,y,z+h*.42),(x+s*w*.397,y,z+drop+h*.5),.032,p.steel,n=8)
    for q,text in ((p.moved(x,y-.041,z),title),(p.moved(x,y+.041,z,180.),back)):
        plate(q,.0,.0,.0,w,h,text,p.warm)


def pointer(p,start,end,width=.089):
    """Inset guide stripe on the ground with a brushed metal edge."""
    dx,dy=end[0]-start[0],end[1]-start[1]
    heading=math.degrees(math.atan2(dy,dx))
    d=math.hypot(dx,dy)
    q=p.moved(*start,yaw=heading)
    q.box(d*.5,.0,.031,d,width+.038,.005,p.bronze)
    q.box(d*.5,.0,.035,d,width,.004,p.blue)
    for i in range(int(d//1.402)):
        x=(i+.53)*1.402
        for s in (-1.,1.):
            q.beam((x,s*.067,.039),(x+.091,.0,.039),.028,p.amber,.006)

