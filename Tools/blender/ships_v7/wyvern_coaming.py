"""Demister casing wrapping the Wyvern panel sills. Hull space in metres.

The original paired return ducts and retaining pads remain under this cover.
The datum matches the clamps in wyvern_helm.py. No part of the cover travels
with an actuator or occupies the overhead and side panes.
"""
from __future__ import annotations

import math
import numpy as np

if __package__:
    from .build_wyvern_faceplate import rounded
    from .build_wyvern_refit import crest
    from .wyvern_refit_mesh import disc, norm, ring
else:
    from build_wyvern_faceplate import rounded
    from build_wyvern_refit import crest
    from wyvern_refit_mesh import disc, norm, ring

X,Y,Z=np.eye(3)
# Section, forward offset, total depth, crown and lower edge, in mm.
# The fairing rolls over the shoulder and trails under the return at
# each end. Widths include the 129 mm clips below the plenum.
SECTIONS = (
    (-452.,  1.,  61., -4.,-53.),
    (-426.,  3., 119.,  9.,-56.),
    (-384.,  6., 154., 19.,-57.),
    (-342.,  8., 180., 25.,-58.),
    (-291.,  9., 192., 26.,-58.),
    (-206., 11., 202., 26.,-56.),
    (-170., 14., 209., 26.,-53.),
    (-143., 16., 212., 26.,-52.),
    ( 129., 17., 214., 26.,-49.),
    ( 177., 14., 206., 26.,-49.),
    ( 209.,  9., 196., 26.,-49.),
    ( 272.,  5., 186., 26.,-48.),
    ( 313.,  3., 172., 24.,-44.),
    ( 331.,  2., 149., 21.,-36.),
    ( 351.,  0.,  95., 12.,-31.),
    ( 364.,  0.,  55.,  4.,-21.),
)


def casing(m,s):
    a=np.array([7.827,s*.418,1.058])
    b=np.array([8.114,s*1.085,1.089])
    h=norm(b-a)
    n=norm(Z-h[2]*h)
    v=np.cross(n,h)*s
    centre=(a+b)*.5
    def p(u,d,z):
        return centre+.001*(h*u+v*d+n*z)

    def section(u,d,w,z,g):
        i=min(w*.12,15.5)
        back=d-.5*w
        lip=d+.5*w
        return [p(u,q,r) for q,r in (
            (back+8.,g),(back,g+8.),(back,z-8.),(back+4.,z-3.),
            (back+9.,z),(lip-i,z),(lip-i*.54,z-1.2),(lip-i*.19,z-5.3),
            (lip,z-10.),(lip-1.,z-18.),(lip-6.,z-23.),
            (lip-9.,g+9.),(lip-19.,g))]
    rows=[section(*span) for span in SECTIONS]
    m.loft(rows,"Keel")

    # Continuous rolled rim. The side facing the pilot is a darker
    # graphite return, with one thin strip of exposed brightwork.
    for index,palette in [(7,"Slate"),(9,"Carbon"),(10,"Seal")]:
        for start,end in zip(rows,rows[1:]):
            m.face([start[index],start[index+1],end[index+1],end[index]]+
                   np.asarray(v)*.00049,palette,v+n*(.28 if index==7 else -.15))
    def edge(node, offset, width, height, paint):
        m.loft([ring(row[node]+v*.0011+n*offset*.001,v,n,width*.001,height*.001)
                for row in rows[1:-1]],paint)
    edge(8,.0,1.1,1.75,"Steel")
    edge(10,-1.,2.7,4.3,"Carbon")

    def cap(u,d,w,g,r,z):
        return rounded(p(u,d,z),h,v,w*.001,g*.001,r*.001,5)
    def cover(u,d,seq,paint):
        m.loft([cap(u,d,*item) for item in seq],paint)
    def rim(u,d,outer,inside,paint,lining=None):
        m.sleeve([cap(u,d,*item) for item in outer],
                 [cap(u,d,*item) for item in inside],paint,lining)
    # Rain seal and roll-formed louvre frame. The metal strip has a
    # continuous return at the corners, leaving the duct as a dark line.
    cover(0.,.0,((369.,151.,33.,22.),(365.,146.,32.,29.5)),"Seal")
    rim(0.,.0,((362.,144.,31.,29.),(359.,142.,31.,32.3)),
        ((337.,120.,23.,29.),(340.,123.,24.,32.3)),"Slate","Keel")
    rim(0.,.0,((353.,136.,27.,32.1),(352.,135.,27.,32.9)),
        ((349.,132.,26.,32.1),(348.,131.,26.,32.9)),"Steel")
    cover(0.,.0,((338.,121.,23.,29.),(337.,120.,23.,30.)),"Carbon")
    # A shallow sweep in the leading edges directs the demisting air
    # forward. Alternate dark sides and narrow satin facets in silhouette.
    for j in range(-7,8):
        at=20.9*j
        d=47.-max(abs(j)-5,0)**2*1.8
        spans=[]
        for q in (-d,-d+4.,d-4.,d):
            t=1.-.19*(abs(q)==d)
            start=at-q*.135
            spans.append([p(start+x*t,q,30.+z*t) for x,z in
                          ((-4.,-1.),(-3.6,.8),(.8,4.7),(3.2,4.7),(3.5,2.4),(2.,-1.))])
        m.loft(spans,"Keel")
        for start,end in zip(spans,spans[1:]):
            m.face(np.array([start[1],start[2],end[2],end[1]])+n*.00022,"Seal",n)
            m.face(np.array([start[2],start[3],end[3],end[2]])+n*.00023,"Slate" if j%5 else "Steel",n)
    # Two slim isolation bars cross the louvres just under the blades.
    for sign in (-1.,1.):
        m.beam(p(-156.,sign*29.,31.1),p(156.,sign*29.,31.1),.0032,.0017,"Seal",n,.00043)
        m.beam(p(-137.,sign*55.,30.1),p(136.,sign*55.,30.1),.003,.0011,"Slate",n)
    # Small handle on a pivot pawl. The two side plates attach to
    # the existing paired pads. They are separate from the lighted
    # filter and heat selectors on the upright face below.
    for side in (-1.,1.):
        u=-267.5 if side<0 else 253.
        cover(u,0.,((135.,143.,21.,18.),(130.,139.,23.,26.8)),"Carbon")
        cover(u,0.,((126.,135.,21.,26.5),(122.,131.,19.,28.4)),"Slate")
        cover(u,0.,((111.,123.,17.,28.),(108.,120.,17.,29.)),"Keel")
        c=p(u,3.,28.7)
        def land(depth,radius):
            return disc(c+n*(depth*.001),n,radius*.001,24)
        m.loft([land(.0,32.),land(1.5,32.),land(2.35,30.)],"Carbon")
        m.sleeve([land(2.,29.5),land(3.7,28.)],[land(2.,25.),land(3.7,25.)],"Slate")
        m.loft([land(2.1,22.),land(3.,20.),land(4.,18.)],"Steel")
        angle=math.radians(38.*side)
        axis=h*math.cos(angle)+v*math.sin(angle)
        q=c+n*.004
        m.beam(q-axis*.015,q+axis*.015,.0073,.00155,"Seal",n,.00029)
        m.beam(q+axis*.015,q+axis*.027,.0036,.0017,"Copper",n)
        for f in (-1.,1.):
            m.keeper(p(u+40.*f,39.*side,29.15),n,.0045,"Steel",10)
        for i in range(3):
            u0=u+side*(38.-i*9.)
            m.beam(p(u0,-48.*side,29.17),p(u0-8.*side,-35.*side,29.17),
                   .0034,.0007,"Bronze" if not i else "Slate",n)

    # A central spring clip on the manifold, engraved with the same
    # split-wing insignia as the switch rail. Its legs hide in the seam.
    cover(0.,77.,((90.,25.,5.,22.),(86.,25.,5.,29.2),(78.,22.,4.,31.)),"Carbon")
    cover(0.,77.,((63.,17.,4.,30.),(61.,15.,3.,31.9)),"Slate")
    crest(m,p(0.,77.,32.14),-h*s,-v,.021,"Ceramic","Bronze")
    for side in (-1.,1.):
        m.box(p(23.*side,77.,32.12),(.0031,.0113,.0008),"Bronze",.0006,basis=(h,v,n))
        m.keeper(p(34.*side,77.,31.1),n,.0032,"Steel")
        # Two narrow release seams. No moving part intersects this lip.
        m.beam(p(189.*side,-59.,26.11),p(189.*side,71.,26.11),.0024,.00072,"Carbon",n)

