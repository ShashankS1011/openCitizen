"""Fixtures and joinery. Local -Y faces the occupant, local Z is vertical."""
from __future__ import annotations

import math

from Tools.site_letters import outline
from Tools.sites.city_gen_v2 import quiet_signs
from Tools.sites.city_gen_v2.waterfront_mesh import oval,rect
from Tools.world.orbital_decks.parts import Part

from .layout import HEIGHT,SOFFIT


def mark(p,s,x,y,z,w,h,mat,style="civic"):
    if p.flip:
        raise ValueError("Lettering requires the actual face of the sign")
    if quiet_signs.replaces(s,w,h,style):
        return quiet_signs.draw(p.mesh,lambda u,v:p.pt(x+u,y,z+v),s,w,h,mat,style=style)
    points,indices=outline(s,w,h,style)
    pts=[(x+u,y,z+v) for u,v in points]
    for tri in indices:
        p.face([pts[i] for i in tri],mat)


def plate(p,x,y,z,w,h,d,mat,r=.025,n=2):
    p.elevation(x,y,z).box(0.,0.,0.,w,h,d,mat,cut=r,segments=n)


def rotate(p,x,y,z,a):
    angle=math.radians(a)
    c,s=math.cos(angle),math.sin(angle)
    return Part(p.mesh,lambda u,v,h:p.pt(x+u,y+v*c-h*s,z+v*s+h*c),p.flip)


def lamp(p,x,y,reach=.37,width=1.29,slot=None):
    """Under-slung diffuser with stamped saddles and an inset reveal."""
    p=p.moved(x,y,SOFFIT-reach)
    for a in (-1,1):
        dx=a*width*.374
        p.box(dx,.0,reach*.5,.038,.031,reach,p.bronze)
        p.box(dx,.0,reach-.042,.111,.196,.077,p.graphite,cut=.018)
    p.box(.0,.0,.032,width,.213,.113,p.graphite,cut=.077,segments=2)
    p.box(.0,.0,-.031,width-.046,.196,.044,p.brass,cut=.061)
    p.box(.0,.0,-.053,width-.118,.139,.052,slot if slot is not None else p.lit,cut=.051)


def cove(p,x,y,d,r,material):
    """Shallow cone fixture with a translucent-style ring of milk glass."""
    q=p.moved(x,y,SOFFIT-d)
    q.drum(.0,.0,d*.5,.018,.018,d,p.graphite,8)
    q.drum(.0,.0,d-.046,.166,.166,.084,p.slate,12)
    q.loft([oval(0.,0.,h*r,w*r,w*r,16) for h,w in
            ((.0,.953),(.104,1.),(.333,.912),(.51,.417),(.594,.195))],material)
    q.drum(.0,.0,-.003,r*.871,r*.871,.024,p.lit,16)
    q.ring(.0,.0,.048*r,r*.995,r*.995,.026,.026,p.brass,16)
    q.drum(.0,.0,r*.581,r*.263,r*.263,.047,p.brass,14)


def leaf(p):
    """A real 1.6 m travelling door fitting a 216 mm pocket."""
    p.box(.0,.0,HEIGHT*.5,1.60,.151,HEIGHT,p.graphite,True)
    for a in (0.,180.):
        q=p.moved(yaw=a)
        plate(q,.0,-.074,1.25,1.479,2.176,.046,p.bronze,.121,3)
        plate(q,.0,-.091,1.265,1.427,2.082,.027,p.hull,.104,3)
        plate(q,.0,-.106,1.266,1.247,1.834,.012,p.steel,.143,4)
        plate(q,.0,-.113,1.269,1.208,1.756,.008,p.wood,.127,4)
        for k in range(9):
            x=(k-4)*.117
            plate(q,x,-.118,1.369,.029,1.131-.012*k*k,.009,p.bronze,.012)
        h=q.elevation(-.431,-.118,1.284)
        h.box(.0,.0,.0,.144,.602,.034,p.graphite,cut=.067,segments=5)
        h.box(.0,.0,.016,.077,.484,.025,p.black,cut=.035,segments=3)
        h.box(.0,.178,.031,.053,.031,.016,p.white)
        q.box(.0,-.093,.095,1.543,.037,.101,p.steel)
        for x in (-.752,.752):
            q.box(x,-.085,1.44,.012,.026,.432,p.warm)
        q.box(.0,-.105,2.22,.464,.027,.017,p.lit)


def number(p,index):
    q=p.moved(y=-.121,z=2.74)
    plate(q,.0,-.241,.0,.75,.432,.041,p.graphite,.048)
    plate(q,.0,-.264,.0,.606,.371,.023,p.darkport,.044)
    mark(q,f"0{index}",.0,-.279,.0,.399,.221,p.lit,"transit")
    for sign in (-1.,1.):
        q.box(.342*sign,-.269,.0,.016,.012,.217,p.brass)


def downstand(p,x,y,z,w,mat,r=.106):
    """Recessed fluted architrave, facing the viewer."""
    p.box(x,y,z,w,.225,.179,mat,cut=.06)
    p.box(x,y-.124,z-.046,w-.091,.047,.034,p.brass)
    for s in (-1.,1.):
        dx=x+(.5*w-.093)*s
        p.box(dx,y,z*.5,.154,.212,z,mat,cut=r*.5)
        p.box(dx,y-.107,z*.5,.029,.027,z-.167,p.brass)
        p.box(dx,y,.133,.171,.232,.266,p.slate,cut=.031)


def portal(p,width,walk,head,skin,trim,title):
    """In-situ front threshold. keep clear of all original embedded objects."""
    x0=width*.5
    for s in (-1.,1.):
        x=(x0-.079)*s
        p.box(x,.0,head*.5,.174,walk,head,skin,True,cut=.039,segments=2)
        p.box(x,-walk*.5,head*.5,.191,.138,head,trim,cut=.028)
        p.box(x-s*.081,-walk*.5-.017,head*.527,.021,.074,head*.79,p.lit)
        p.box(x,-walk*.5-.041,.247,.198,.176,.494,p.graphite,cut=.035)
    p.box(.0,.0,head-.052,width+.059,walk,.217,skin,True)
    p.box(.0,-walk*.5-.051,head-.043,width+.117,.122,.261,trim,cut=.041)
    p.box(.0,-walk*.5-.12,head-.039,width-.264,.023,.214,p.darkport)
    mark(p,title,.0,-walk*.5-.134,head-.041,width-.52,.112,p.lit)
    p.box(.0,-walk*.39,head-.171,width-.328,.039,.033,p.white)
    p.box(.0,.0,.011,width-.167,walk+.116,.022,p.steel,cut=.022)
    for v in (-.29,-.14,.0,.14,.29):
        p.box(.0,v*walk,.023,width-.368,.027,.007,p.graphite)


def fern(p,x,y,h,seed,mat=None,base=.0):
    """Cut leaf clusters at three lengths, rooted at the lip of a ridged planter."""
    p=p.moved(x,y,base)
    w=.274*h
    p.loft([oval(0.,0.,h*z,w*r,w*r,13) for z,r in
            ((.0,.821),(.08,.823),(.19,.982),(.401,1.),(.429,.955))],mat or p.sage)
    if base==.0 and h>.8:
        p.drum(.0,.0,.204*h,w*.95,w*.95,.404*h,-1,8,True)
    p.drum(.0,.0,h*.422,w*.939,w*.939,.021,p.graphite,13)
    p.ring(.0,.0,h*.419,w,w,.023,.043,p.brass,13)
    for i in range(14):
        a=i*2.4+seed
        q=p.moved(z=.425*h,yaw=math.degrees(a))
        ell=h*(1.+.073*math.sin(5*a))
        u=(.155,.288,.413)[i%3]*ell
        t=(.736,.528,.363)[i%3]*ell
        b=.052*ell
        v=[(.0,.0,.0),(u*.477,-b,t*.54),(u*.496,.0,t*.64),(u*.477,b,t*.54),
           (u,.0,t)]
        for i0,j,k in ((0,1,2),(0,2,3),(2,1,4),(2,4,3)):
            pts=(v[i0],v[j],v[k])
            q.face(pts,p.leaf if i%3 else p.sage)
            q.face(pts[::-1],p.sage)
