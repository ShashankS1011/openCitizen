"""Trade emblems and strips. Draw all marks at final physical aspect ratio."""
from __future__ import annotations

from math import cos, sin, pi

from .copper import Copper, curve, mix


def rose(p,x,y,r,ink,detail,s):
    for i in range(8):
        a=i*pi/4
        u,v=cos(a),sin(a)
        k=r*(1. if i%2==0 else .65)
        pts=[(x,y),(x+.19*r*(u-v),y+.19*r*(v+u)),(x+k*u,y+k*v)]
        p.poly(pts,ink)
        p.poly([pts[0],(x+r*.19*(u+v),y+r*.19*(v-u)),pts[2]],detail)
    p.orb(x,y,r*.14,p.ground)
    p.orb(x,y,r*.078,p.light)
    p.arc(x,y,r*.76,ink,s*2.1)


def emblem(p,kind,x,y,s=1.):
    """One maker's mark in a nominal 130 px circle."""
    k,l,pale,dark=p.leaf,p.light,p.patina,p.ground
    def glyph(pts):
        return [(x+s*a,y+s*b) for a,b in pts]
    def shape(pts,c):
        p.poly(glyph(pts),c)
    def stroke(pts,c=k,w=5):
        p.line(glyph(pts),c,w*s)
    def point(a,b,r,c=l,ry=None):
        p.orb(x+s*a,y+s*b,r*s,c,None if ry is None else ry*s)
    def ring(a,b,r,c=k,w=5,start=0,end=360,ry=None,angle=0):
        p.arc(x+s*a,y+s*b,r*s,c,w*s,start,end,None if ry is None else ry*s,angle)
    if kind in (0,1):
        if kind==0:
            point(0,4,53,k,39)
            shape([(-54,-37),(54,-37),(54,6),(-54,6)],dark)
            stroke([(-51,8),(51,8)],l,6)
            stroke([(-24,46),(24,46)],l,7)
            stroke([(12,-3),(60,-43)],pale,5)
            stroke([(21,-2),(64,-31)],pale,4)
        else:
            ring(36,7,24,k,7)
            stroke([(-49,-7),(-41,25),(-24,40),(19,40),(35,29),(39,-7),(-49,-7)],l,7)
            stroke([(-54,50),(46,50)],k,4)
            ring(-8,1,28,pale,3,9,170,5)
        for i in (-25,-9,7):
            stroke(curve([(i,-18),(i+16,-34),(i-19,-34),(i+1,-56)]),l,4)
    elif kind in (2,9,12):
        ring(0,0,53,k,3,184,356)
        stroke([(-53,8),(-53,39),(-16,39),(-16,9),(0,-4),(16,9),(16,39),(53,39),(53,8)],l)
        shape([(-39,39),(-39,2),(0,-34),(39,2),(39,39),(27,39),(27,6),(0,-19),(-27,6),(-27,39)],k)
        stroke([(-51,50),(51,50)],pale,5)
        if kind==2:
            for i in (-1,0,1):point(i*34,-57+abs(12*i),4)
        if kind==9:
            stroke([(0,-27),(0,-64)],k,4)
            point(0,-55,5,pale)
    elif kind==3:
        shape([(-48,-37),(0,-54),(48,-37),(43,10),(24,42),(0,59),(-24,42),(-43,10)],k)
        shape([(-40,-30),(0,-45),(40,-30),(36,10),(21,35),(0,49),(-21,35),(-36,10)],dark)
        rose(p,x,y-2*s,37*s,l,pale,s)
    elif kind==4:
        for f in (-1,1):
            stroke([(0,45),(19*f,34),(51*f,32),(51*f,-34),(24*f,-33),(0,-20),(0,44)],l)
            stroke([(9*f,15),(27*f,7),(41*f,7)],k,4)
        p.star(x,y-40*s,s*15,k)
    elif kind in (5,6,7):
        # Longbow surface rails and a vessel suspended above them.
        ring(-12,14,74,k,5,214,317,40,-.36)
        shape([(-55,21),(-21,-4),(22,-3),(57,-23),(65,-18),(17,20)],l)
        stroke([(-53,34),(10,34),(58,2)],pale,5)
        stroke([(-33,47),(14,47)],k,3)
        if kind==7:
            point(33,-41,12,pale)
    elif kind in (8,14):
        ring(0,0,49,k,5,90,372)
        ring(0,0,39,pale,4,252,568)
        for i in range(8):
            a=i*pi/4
            stroke([(48*cos(a),48*sin(a)),(61*cos(a),61*sin(a))],k,7)
        if kind==14:
            point(0,0,28,l)
            point(5,-3,20,p.body)
            point(-4,-11,6,l)
        else:
            shape([(0,-29),(-24,17),(24,17)],l)
            shape([(0,-6),(-7,8),(7,8)],dark)
    elif kind==10:
        ring(0,-3,49,k,4,188,349)
        shape([(-53,3),(-23,23),(31,23),(55,3)],l)
        shape([(2,-38),(31,-4),(2,-4)],k)
        shape([(-5,-26),(-29,-4),(-5,-4)],pale)
        for j in (32,47):
            stroke([(a,j+4*sin(a*.16)) for a in range(-47,51,3)],pale,4)
    elif kind==11:
        rose(p,x,y,60*s,l,pale,s)
    elif kind==13:
        ring(0,0,56,pale,6,20,340)
        shape([(-13,-38),(13,-38),(13,-12),(38,-12),(38,12),(13,12),
               (13,38),(-13,38),(-13,12),(-38,12),(-38,-12),(-13,-12)],l)
    else:
        ring(0,0,42,k,4,168,367)
        ring(0,0,55,l,2,193,350)
        for i in range(5):
            a=i*20-40
            stroke([(a,0),(a,36-(i%2)*9)],l,6)
        stroke([(-56,2),(56,2)],pale,7)
        stroke([(-51,45),(51,45)],k,3)


def starscape(p,n):
    """An enamel instrument centred on a wave or desert wind diagram."""
    x,y=p.w*.5,p.h*.5
    for j in range(18):
        pts=[(i,y+82*sin(j*.09+i*.008+n)+j*6-55) for i in range(-20,p.w+28,9)]
        p.line(pts,mix(p.low,p.body,j/18),2+(j%6==0))
    for i in range(2):
        x1=x+(-1 if i else 1)*312
        p.arc(x1,183,67,p.leaf,1.8,55,300,58,i*pi)
        p.arc(x1,183,120,p.leaf,1.8,240,486,26,.58-i*1.16)
        p.orb(x1,183,36,p.low)
        p.orb(x1,183,32,p.patina if i else p.oxide)
        p.orb(x1+(-1 if i else 1)*9,178,26,p.ground)
        for v in (-1,1):
            p.star(x1+v*78,183+v*65,13,p.light)
    p.orb(x,y,142,p.ground)
    for i in range(52):
        a=i*2*pi/52
        r=144+(19 if i%4==0 else 7)
        p.line([(x+137*cos(a),y+137*sin(a)),(x+r*cos(a),y+r*sin(a))],p.leaf,4.5)
    p.arc(x,y,138,p.oxide,5.5)
    p.arc(x,y,125,p.leaf,2)
    p.arc(x,y,158,p.leaf,3.2,198,341)
    p.arc(x,y,158,p.leaf,3.2,18,161)
    emblem(p,n,x,y,1.77)
    return p
