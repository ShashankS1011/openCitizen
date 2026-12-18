"""Pressurised service equipment and field repairs on the skyline.

The older plaster structures carry additions. Retrofits sit on the warm
sides of the buildings, leaving the shaded fronts and inlets open.
"""
import numpy as np

from ..kharis_windworks.clay import path
from .details import band


def tank(q, h, r, coat="lime", stripe="clay"):
    q.pot((0.,0.,0.),[(0.,r*.56),(.15*r,.93*r),(.51*r,r),(.44*h,r),
                       (.48*h,r),(.52*h,r),(.69*h,r),(h-.44*r,r),
                       (h-.16*r,.9*r),(h,.61*r)],
          ["iron","bronze",coat,stripe,coat,stripe,coat,"slip","bronze"],16)
    for z in (.23*h,.83*h):
        band(q,z,r*1.09,r*.17,"iron",.013,16)
    q.rod((0.,0.,h-.13),(0.,0.,h+.12),.41*r,"brass",8)


def service_pod(p,c):
    """A saddlebag retrofit on the harbour tower with an offset pressure line."""
    q=p.place(yaw=-153.)
    b=c.place(yaw=-153.)
    q.tile((3.93,0.,13.45),(2.68,3.31,5.52),"blue",.52,.117,3)
    q.tile((5.19,0.,13.48),(.32,2.72,4.83),"slip",.15,.05,3)
    q.tile((5.37,0.,13.48),(.18,2.43,4.29),"iron",.086,.025,2)
    b.tile((3.98,0.,13.48),(2.87,3.27,5.48),"iron",.32,.001,1)
    for k in (-1,1):
        a=q.place((4.05,k*1.83,11.04))
        tank(a,4.52,.474,"lime","lagoon")
        q.brace((3.1,k*1.28,9.05),(4.8,k*1.28,11.1),.22,.33,"bronze",bevel=.029)
        q.brace((2.65,k*1.59,14.91),(4.08,k*1.59,14.92),.102,.11,"bronze",bevel=.019)
        q.tube(path((4.05,k*1.82,11.06),(4.52,k*1.83,8.83),(3.53,k*2.13,8.81),
                    (2.22,k*2.15,8.81)),.139,"brass",9)
        q.tube(path((4.05,k*1.82,15.63),(4.0,k*1.83,17.29),(3.12,k*2.42,19.09),
                    (1.52,k*2.16,19.18)),.128,"bronze",9)
    for k,z in enumerate(np.linspace(11.75,15.35,12)):
        a=q.place((5.45,0.,z),pitch=18.)
        a.tile((.05,0.,.0),(.51,2.24,.132),"slate" if k%4 else "bronze",.043,.016,2,rim="brass")
    # A bank of angled collector vanes on just one side of the visor.
    for i in (1,2,3,4):
        a=p.place(yaw=i*10.-60.)
        for side in (-1,1):
            a.rod((6.84,side*.43,31.72),(8.84,side*.57,32.),.049,"iron",7)
            a.rod((6.93,side*.45,31.61),(8.23,side*.52,31.25),.069,"bronze",7)
        u=a.place((8.01,0.,31.89),pitch=-8.)
        u.tile((0.,0.,0.),(2.17,1.16,.124),"bronze",.044,.019,2)
        u.tile((0.,0.,.076),(2.01,1.07,.048),"blue",.03,.006,2)
        for t in (-.6,-.2,.2,.6):
            u.tile((t,0.,.112),(.045,1.04,.04),"brass",.009,.003,1)


def manifold(p,c,w,h,high):
    """Back of a passive water collector. Capture runs down into a filter box."""
    q=p.place((0.,-.77*w,.435*h))
    b=c.place((0.,-.77*w,.435*h))
    q.tile((.0,.18,.0),(3.15,1.52,4.51),"lime",.38,.13,3)
    b.tile((.0,.18,.0),(3.12,1.49,4.48),"iron",.28,.001,1)
    q.tile((0.,-.48,.0),(2.83,.46,3.62),"lagoon" if high else "clay",.17,.054,3)
    q.tile((0.,-.712,.0),(2.38,.116,3.36),"iron",.056,.018,2)
    for j in range(9):
        q.tile((0.,-.831,1.36-j*.343),(2.247,.25,.113),"slate",.043,.012,2,rim="bronze")
    for s in (-1.,1.):
        for k in (0,1):
            x=s*(1.16+.39*k)
            z0=.435*h+1.78
            z1=h*(.71+.105*k)
            p.tube(path((x,-1.96,z0),(x,-3.74+.21*k,z0+3.31),
                        (x,-2.55,z1),(x,-.67,z1),n=13),.136,"bronze" if k else "brass",9)
        for k in range(4):
            z=.62*h+1.13*k
            p.tile((s*1.177,-.59*w,z),(.82,.47,.221),"sand",.078,.026)
        q.tile((1.39*s,-.185,-1.71),(.26,1.22,.36),"bronze",.092,.041)
    # A single row of ceramic rain pipes breaks up the longer blank wall.
    if high:
        for j in range(3):
            u=p.place((-1.66,.12-.71*j,.702*h))
            tank(u,4.28-j*.63,.308,"sand","lagoon")
        for z in (.742*h,.805*h):
            p.brace((-1.03,0.,z),(-1.87,-1.69,z),.17,.159,"iron",bevel=.015)


def siphon(p,h,x,side,coat):
    """Small off-axis loop of tubing with its two projecting union nuts."""
    a=p.place(yaw=side)
    tube=path((.63*x,0.,h), (1.7*x,0.,h+.14),
              (1.62*x,0.,h+2.11), (.67*x,0.,h+2.08),n=11)
    for y,r in ((-.16,.074),(.09,.112)):
        a.tube(tube+[0.,y,0.],r,coat,8)
        for k in (2,8):
            d=tube[k+1]-tube[k-1]
            mid=tube[k]+[0.,y,0.]
            a.rod(mid-d*.116,mid+d*.116,1.4*r,"brass",8)
    a.brace((.68*x,0.,h+1.06),(1.39*x,0.,h+1.06),.65,.135,"iron",bevel=.015)


def receiver(p, start, size=1., yaw=0.):
    a=p.place(start,yaw=yaw)
    a.rod((0.,0.,-.18),(0.,0.,size),.239*size,"iron",10)
    b=a.place((0.,0.,size),pitch=54.)
    b.pot((0.,0.,0.),[(height*size,radius*size) for height,radius in
          ((-.11,.135),(-.08,.42),(.14,.76),(.33,1.12),(.419,1.15),(.29,.74),(.09,.39),(.03,.11))],
          ["iron","bronze","blue","bronze","sand","slip","slip"],24)
    for k in range(3):
        f=b.place(yaw=k*120.)
        f.rod((1.03*size,0.,.34*size),(0.,0.,.89*size),.035*size,"bronze",7)
    b.disc((0,0,.92*size),.156*size,.23*size,"brass",n=10)
