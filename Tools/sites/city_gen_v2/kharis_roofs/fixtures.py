"""Repeatable hardware. All coordinates are metres above the original coping."""
from math import pi, sin, cos
import numpy as np
from ..kharis_windworks.clay import point, path
from ..kharis_skyline.details import ring


def collar(p, z, radius, depth, tint, n=24):
    p.disc((0.,0.,z),radius,depth,tint,n,min(.012,depth*.2))


def louvre(p, w, h, bars, frame, vane, *, closed=False):
    """A framed bank in the local XZ plane, facing out along +Y."""
    if closed:
        p.tile((0.,-.022,0.),(w,.068,h),"coal",.015,.003)
    for s in (-1,1):
        p.tile((s*.5*w,0.,0.),(.063,.117,h+.075),frame,.022,.004)
        p.tile((0.,0.,s*.5*h),(w+.093,.124,.059),frame,.017,.005)
    step=(h-.06)/bars
    for i in range(bars):
        q=p.place((0.,.033,step*(i+.5-.5*bars)),roll=-23.)
        q.tile((0.,0.,0.),(w-.03,min(.197,step*1.35),.027),vane,.012,.003,1)
    if w>.83:
        p.tile((0.,.082,0.),(.032,.067,h),frame,.011,.002)


def lock(p, lower, upper, r, coat="bronze", trim="iron", count=8):
    """Cast band, six-sided clamps, brass tangent pins."""
    h=upper-lower
    ring(p,lower+h*.39,r,.018,coat,32,7)
    for j in range(count):
        q=p.place(yaw=(j+.5)*360/count)
        q.tile((0.,r,.5*(upper+lower)),(.085,.059,h),trim,.021)
        q.place((0.,r+.03,lower+h*.39),roll=-90.).disc((0.,0.,0.),.024,.036,coat,6)


def pipe(p, start, bend, end, width=.046, coat="bronze"):
    a,b,c=map(np.asarray,(start,bend,end))
    q=path(a,.8*b+.2*a,.8*b+.2*c,c,n=14)
    p.tube(q,width,coat,10)
    for j in (1,len(q)-3):
        p.rod(q[j],q[j]+.6*(q[j+1]-q[j]),width*1.37,"brass",10)


def vent(p, r, h, coat="bronze"):
    """Open mushroom hood. Daylight shows through the lower throat."""
    p.pot((0.,0.,0.),[(-.054,.88*r),(.13*h,r),(.38*h,.64*r),(.57*h,.64*r)],coat,16)
    for a in range(0,360,60):
        q=p.place(yaw=a)
        q.rod((r*.52,0.,h*.54),(r*.67,0.,h*.82),.016,"iron",6)
    p.pot((0.,0.,0.),[(h*.75,r*1.14),(h*.75+.039,r*1.14),(h,r*.32)],[coat,coat],16)
    collar(p,h,r*.4,.052,"brass",14)


def mast(p, h, width=.086):
    z=0.
    for f,w in ((.37,1.),(.64,.68),(.83,.43),(1.,.25)):
        edge=h*f
        p.rod((0.,0.,z-.04),(0.,0.,edge),width*w,"iron",9)
        collar(p, edge-.032,width*w+.018,.054,"brass",10)
        z=edge
    for a in range(0,360,120):
        q=p.place(yaw=a)
        q.brace((.16,0.,-.04),(.025,0.,.32*h),.048,.045,"bronze")


def grille(p, radius, z, n=16):
    """A radial intake with an actual recess between the ring and the hub."""
    ring(p,z,radius,.055,"bronze",n*2)
    collar(p,z-.06,radius*.895,.06,"coal",n*2)
    for i in range(n):
        q=p.place(yaw=360.*i/n)
        q.brace((.085,-.068,z),(radius-.016,.039,z),.035,.091,"iron")
    collar(p,z+.015,.19,.124,"brass")
    collar(p,z+.086,.127,.062,"iron",12)


def jog(p, q, r, count, z, rise, width, coat):
    for j in range(count):
        a=2.*pi*j/count
        x,y=cos(a),sin(a)
        p.brace((r*x,r*y,z),(q*x,q*y,z+rise),width,width*.76,coat,bevel=.006)
