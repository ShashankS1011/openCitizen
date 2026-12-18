"""Saddled kilims, articulated stays, ceramic lanterns and a solar baffle."""
from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.canopy import cloth
from .make import Module, solid, collar, point, path, dye, unit


def tent(p, c, corners, tint, bands=7, sag=.291, fringe=False):
    """Warp follows u, selvages v. The four iron thimbles carry real tension."""
    a,b,d,e = map(np.asarray,corners)
    rng = np.random.default_rng(tint.seed+bands)
    def span(u,v):
        u,v = np.broadcast_arrays(u,v)
        bend0 = np.sin(pi*u)
        bend1 = np.sin(pi*v)
        s = (u+.036*(1.-2.*u)*bend1)[...,None]
        t = (v+.043*(1.-2.*v)*bend0)[...,None]
        g = (a*(1.-s)+b*s)*(1.-t)+(d*(1.-s)+e*s)*t
        # The reinforcing cords suppress flutter where panels meet. A
        # shallow wind ripple stays visible where the sail turns into sun.
        weave = np.sin(pi*v*bands)
        ripple = .018*np.sin(7.*pi*u+3.*v)*bend0 + .013*np.cos(19.*pi*v+.6*u)
        g[...,2] += -.52*sag*(bend0+bend1) - .047*weave**2*bend0 + ripple*bend1
        return g
    def patch(v0,v1,material,nv=4):
        u = np.linspace(0.,1.,12)[None,:]
        v = np.linspace(v0,v1,nv)[:,None]
        cloth(p,span(u,v),material,.009)
    for i in range(bands):
        middle = i in (1,bands-2)
        gap = .006 if middle else .001
        if middle:
            patch((i+gap)/bands,(i+.193)/bands,"reed",nv=3)
            patch((i+.193)/bands,(i+.275)/bands,tint.piping,nv=2)
            patch((i+.275)/bands,(i+1.-gap)/bands,tint.sail,nv=4)
        else:
            patch((i+gap)/bands,(i+1.-gap)/bands,
                  "hide" if i==bands-1 else tint.sail,nv=5)
        if i:
            p.tube(span(np.linspace(.001,.999,14),i/bands),.012,"hide",6)
    # Raised woven rolls and hand-tied loops stay on silhouette at the lip.
    for i in (0,1):
        p.tube(span(np.linspace(0.,1.,17),i),.021,"hide",8)
        p.tube(span(i,np.linspace(.0,1.,32)),.022,"reed",8)
    if fringe:
        for i in range(bands*2):
            t = (i+.51)/(2*bands)
            v = np.linspace(t-.219/bands,t+.219/bands,6)
            q = span(1.,v)
            droop = rng.uniform(.093,.157)+.044*np.sin(np.linspace(0.,pi,6))
            edge=q+(unit(b-a)*.045)-point(.0,.0,droop)
            cloth(p,np.stack([q,edge]),tint.piping if i%4==0 else tint.sail,.009)
            p.tube(edge,.011,"reed",6)
            if i%3:
                p.tube([edge[2],edge[2]+[.013,.002,-.068]],.008,"hide",6)
                p.disc(edge[2]+[.014,0.,-.064],.022,.026,tint.enamel,7)
    for q in (a,b,d,e):
        p.disc(q,.082,.056,"bronze",12)
        p.disc(q+[0.,0.,.038],.041,.034,"brass",8)
    # Small double-sided collider at the fabric, away from all circulation.
    u,v = np.meshgrid(np.linspace(0.,1.,6),np.linspace(0.,1.,6))
    cloth(c,span(u,v),"sand",.024)


def lamp(p, at, size=1.):
    """Ribbed lantern at the end of a blackened pull-chain."""
    q=p.place(at,np.eye(3)*size)
    q.pot((0.,0.,0.), [(-.193,.054),(-.124,.104),(-.035,.14),(.146,.119),(.195,.069)],
          "slip",18)
    for i in range(7):
        t=q.place(yaw=360./7.*i)
        t.tube([(.061,0.,-.185),(.143,0.,-.039),(.123,0.,.141),(.067,0.,.192)],
               .009,"bronze",6)
    for z,r in ((-.192,.068),(.146,.124),(.198,.078)):
        q.disc((.0,.0,z),r,.031,"brass",16)
    q.pot((0.,0.,.154),[(0.,.155),(.015,.155),(.073,.081),(.104,.036)],"clay",18)


def portico(a, cold=False):
    s,y,z = (a.setback,a.y-5.97,-a.drop) if cold else (0.,-6.13,.0)
    m=Module("wake" if cold else "count",(s,y,z))
    # Local canopy frame has the shoulders at x=-2 and x=+2.
    p,c=(x.place(yaw=90.) for x in (m.visual,m.walk))
    tint=dye(a.seed,cold)
    if cold:
        w,span,h0,h1=1.781,1.782,3.676,2.932
    else:
        w,span,h0,h1=1.912,2.717,3.884,3.153
    sockets=[]
    for i in (-1,1):
        u=w*i
        q=p.place((u,0.,0.))
        near=np.array([u,.446,h0+.156*i])
        far=np.array([u*(1.06 if i==1 else 1.016),span,h1-.115*i])
        sockets.extend((near,far))
        q.tile((0.,.31,3.372),(.172,.325,1.321),"timber",.047,.009)
        for level in (2.819,3.124,3.563):
            q.tile((0.,.401,level),(.224,.191,.098),"bronze",.015)
            q.front(0.,.487,level).disc((0.,0.,0.),.035,.043,"brass",8)
        p.brace(near+[0.,-.063,-.071],far+[0.,.103,-.079],.109,.149,"cedar",bevel=.009)
        # Thin articulated cantilevers carry the shade without planting
        # bollards along the threshold or cutting into a street path.
        foot=np.array([u,.382,2.401])
        p.rod(foot,far+[0.,0.,-.137],.044,"bronze")
        collar(p,.78*foot+.22*far+[.0,.0,-.026],.54*foot+.46*far+[.0,.0,-.071],
               .066,tint.enamel)
        p.rod((u,.396,2.389),(u,.396,2.83),.054,"iron")
        p.tile(foot,(.181,.168,.207),"clay",.041)
        p.rod((u,.382,h0+.322),far,.015,"iron",8)
    tent(p,c,sockets,tint,6 if cold else 8,.297,fringe=True)
    p.rod(sockets[1]+[0.,.023,-.048],sockets[-1]+[0.,.023,-.048],.035,"timber")
    stem=sockets[1]+[.08,0.,-.544]
    p.rod(stem+[0.,0.,.154],sockets[1],.011,"iron",7)
    lamp(p,stem,.832)
    return m


def head(a):
    m=Module("dais",(a.setback,a.y,a.balcony))
    p,c=m.visual,m.walk
    tint=dye(a.seed,True)
    # A higher rear corner gives the lookout a clear lifted silhouette.
    mounts=[(-1.59,-3.76,2.782),(4.772,-3.695,3.534),
            (-1.56,-1.041,3.305),(4.736,-1.132,2.756)]
    for x,y,z in mounts:
        p.rod((x,y,-.065),(x,y,z+.264),.062,"timber")
        for left,right,rad,coat in ((0.,.271,.097,"bronze"),(.272,.479,.074,tint.enamel),
                                     (1.046,1.165,.086,"brass"),(z-.26,z-.13,.083,"bronze"),
                                     (z+.121,z+.214,.077,"slip")):
            collar(p,(x,y,left),(x,y,right),rad,coat)
        solid(c,x-.069,x+.069,y-.069,y+.069,-.116,z+.21)
    tent(p,c,mounts,tint,6,.406,fringe=True)
    for i in (0,1):
        a0,b0=np.asarray(mounts[i]),np.asarray(mounts[i+2])
        p.brace(a0+[0.,-.119,-.069],b0+[0.,.124,-.069],.089,.136,"cedar",bevel=.007)
        for q,other in ((a0,b0),(b0,a0)):
            p.brace(q+[0.,0.,-.732],q*.727+other*.273+[0.,0.,-.118],.063,.076,"bronze")
    # Pull lines and a pair of copper shades follow the slope of the cloth.
    pts=path(np.add(mounts[0],(0.,0.,-.243)),(1.77,-3.69,2.048),
             np.add(mounts[1],(0.,0.,-.326)),n=25)
    p.tube(pts,.015,"hide",7)
    for q in pts[[6,13,19]]:
        p.rod(q,q-(.0,.0,.213),.012,"iron",6)
        lamp(p,q-(.0,.0,.398),.81)
    return m


def louver(a):
    m=Module("lantern",(2.,-6.,a.upper+3.584))
    p,c=m.visual,m.walk
    tint=dye(a.seed)
    # The western stair bay has no original roof. Keep daylight passing
    # through ceramic fins and a narrow central opening above the landing.
    for sign in (-1,1):
        solid(p,-2.151,2.129,sign*1.849-.115,sign*1.849+.115,-.043,.193,"timber",.013)
        solid(c,-2.,2.,sign*1.849-.121,sign*1.849+.121,-.047,.181)
        for x in (-1.891,-.481,.481,1.887):
            p.tile((x,1.841*sign,.226),(.163,.343,.186),"bronze",.021)
            p.rod((x,1.852*sign,-.036),(x,1.852*sign,.703),.046,"brass")
        for d in (.481,1.891):
            x=d*sign
            p.brace((x,-1.97,.629),(x,1.983,.629),.124,.159,"cedar",bevel=.011)
        for i in range(11):
            b=p.place((1.183*sign,(i-5)*.335,.524),roll=-28.+i*.889)
            b.tile((0.,0.,0.),(1.563,.388,.057),tint.enamel if i%3 else "slip",.034,.009)
        solid(c,.414*sign if sign>0 else -1.936,1.936 if sign>0 else -.414,-1.848,1.85,.523,.576)
    p.rod((-.481,0.,.612),(.481,0.,.612),.042,"bronze")
    p.rod((0.,0.,-.741),(0.,0.,.612),.011,"iron")
    lamp(p,(0.,0.,-.954),1.119)
    return m
