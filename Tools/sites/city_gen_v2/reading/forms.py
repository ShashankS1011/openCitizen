"""Modelling frames for the four exhibits. Dimensions in metres in the host library."""
from __future__ import annotations

import math

from Tools.site_letters import outline
from Tools.sites.city_gen_v2 import quiet_signs
from Tools.sites.city_gen_v2.waterfront_mesh import rect
from Tools.world.orbital_decks.parts import Part


def roll(m,x=0.,y=0.,z=0.,angle=0.):
    """Frame tilted around X, e.g. a folio propped up toward its reader."""
    a=math.radians(angle)
    c,s=math.cos(a),math.sin(a)
    return Part(m.mesh,lambda u,v,h:m.pt(x+u,y+c*v-s*h,z+s*v+c*h),m.flip)


def face(m,x,y,z,w,h,slot,corner=0.,segments=2):
    """Flat colour on a panel facing +Z. No internal backs or coplanar volumes."""
    m.face(rect(x,y,z,w,h,corner,segments),slot)


def legend(m,text,x,y,z,width,height,slot,style="civic"):
    if m.flip:
        raise ValueError(f"Reversed legend {text}")
    if quiet_signs.replaces(text,width,height,style):
        return quiet_signs.draw(m.mesh,lambda u,v:m.pt(x+u,y+v,z),text,width,height,slot,style=style)
    points,indices=outline(text,width,height,style)
    vertices=[(x+u,y+v,z) for u,v in points]
    for tri in indices:
        m.face([vertices[i] for i in tri],slot)


def route(m,x,y,z,n,width,height,slot):
    legend(m,str(n),x,y,z,width,height,slot,"transit")


def line(m,points,diameter,slot,depth=None,n=4):
    for a,b in zip(points,points[1:]):
        m.beam(a,b,diameter,slot,depth=depth,n=n)


def bezier(a,b,c,d,segments=10):
    def sample(t):
        s=1.-t
        return tuple(s**3*i+3*t*s*s*j+3*s*t*t*k+t**3*l for i,j,k,l in zip(a,b,c,d))
    return [sample(k/segments) for k in range(segments+1)]


def stripe(m,points,width,slot):
    """Connected flat strip in a chart plane, with a common vertex at each join."""
    last=None
    for i,(x,y,z) in enumerate(points):
        a=points[max(0,i-1)]
        b=points[min(i+1,len(points)-1)]
        u,v=b[0]-a[0],b[1]-a[1]
        s=width*.5/math.hypot(u,v)
        pair=((x+s*v,y-s*u,z),(x-s*v,y+s*u,z))
        if last:
            m.face((last[0],pair[0],pair[1],last[1]),slot)
        last=pair


def sweep(m,x,y,z,r,t,begin,extent,slot,n=32):
    """Planar band, including arcs with a return path."""
    for k in range(n):
        a,b=(math.radians(begin+extent*j/n) for j in (k,k+1))
        if b<a:
            a,b=b,a
        m.face([(x+s*math.cos(u),y+s*math.sin(u),z)
                for s,u in ((r,a),(r,b),(r-t,b),(r-t,a))],slot)


def washer(m,x,y,z,r,slot=None):
    m.drum(x,y,z,r,r,.33*r,slot if slot is not None else m.brass,n=10)
    m.drum(x,y,z+.208*r,.57*r,.57*r,.116*r,m.black,n=6)


def mono(m,x,y,z,r,slot):
    """Harbour mark, a crest of water passing through two moving leaves."""
    sweep(m,x,y,z,r,.11*r,12.,156.,slot,20)
    for band in range(3):
        w=r*(.98-band*.172)
        stripe(m,[(x+w*(i/7.-1.),y-r*(.071+band*.247-.138*math.sin(math.pi*i/7.)),z)
                  for i in range(15)],.103*r,slot)
    m.face([(x+r*dx,y+r*dy,z)for dx,dy in ((.0,.188),(.347,.366),(.0,.597),(-.347,.366))],slot)
