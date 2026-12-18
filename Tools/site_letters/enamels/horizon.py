"""Eight panoramas for each city. The entire pair of market pennants varies per canopy."""
from __future__ import annotations

from math import cos, sin, pi

from .copper import Copper, curve, mix


def sun(p, x, y, r, phase):
    # A beaten sun, a pair of fine foil rings and a corona stamped by hand.
    for i in range(53):
        a=2*pi*i/53
        u,v=cos(a),sin(a)
        n=r*(1.62+.16*(i%3==2))
        p.line([(x+1.23*r*u,y+1.23*r*v),(x+n*u,y+n*v)],p.body,2.7)
    p.arc(x,y,r*1.16,p.leaf,2)
    p.arc(x,y,r*1.085,p.leaf,1.65,phase,phase+129)
    p.orb(x,y,r,p.leaf)
    p.orb(x,y,r*.94,p.light)
    for i in range(9):
        v=(i/10-.04)*r
        xr=(r*r-v*v)**.5
        p.line([(x-xr,y+v),(x+xr,y+v)],p.leaf,1.+i*.69)


def mesa(p, k, base, front=False):
    start=p.rng.uniform(1,4)
    x=-10
    pts=[(x,base)]
    while x<p.w:
        span=p.rng.randint(64,175)
        coast=base+38*sin(x*.008+start)
        lift=p.rng.uniform(8,95)
        rim=coast-lift
        pts+=[(x,coast),(x+.18*span,coast-11),(x+.25*span,rim+8),
              (x+.26*span,rim),(x+.39*span,rim-3),(x+.41*span,rim+3),
              (x+.64*span,rim+3),(x+.69*span,rim+lift*.5),(x+.77*span,coast-16)]
        x+=span
    p.poly(pts+[(x+10,p.h),(-10,p.h)],k)
    p.line(pts,mix(p.oxide,p.leaf,.45),2.8 if front else 1.4)
    for j in range(2,len(pts)-4,8):
        x,y=pts[j]
        for i in range(4):
            p.line([(x+4+i*4,y+6),(x+i*3,y+8+p.rng.uniform(7,37))],mix(k,p.leaf,.32),2.2)


def windtower(p,x,y,s,colour,tip):
    w=13*s
    p.poly([(x-w*1.5,y),(x+w*1.5,y),(x+w*.63,y-105*s),(x-w*.63,y-105*s)],colour)
    p.line([(x-w*1.4,y),(x-w*.61,y-113*s)],tip,2*s)
    for z,b in ((67,1.28),(74,.88),(103,1.07),(111,.88)):
        p.rect(x-w*b,y-z*s,2*w*b,3*s,colour)
        p.line([(x-w*b,y-z*s),(x,y-z*s)],tip,1.5*s)
    for i in range(3):
        p.rect(x-w*.57+i*.46*w,y-s*98,2.2*s,17*s,tip)
    p.rect(x-.99*s,y-140*s,1.98*s,37*s,colour)
    p.orb(x,y-141*s,2.3*s,p.light)


def town(p,x,y,w,sign=1):
    walk=x
    while abs(walk-x)<w:
        b=p.rng.uniform(27,74)
        v=y+p.rng.uniform(-24,27)
        p.rect(walk-b*.5,v,b,y+65-v,p.ground)
        if p.rng.random()<.59:
            p.orb(walk,v,b*.43,p.ground,b*.4)
            p.arc(walk,v,b*.43,p.leaf,2,190,261,b*.4)
            p.line([(walk,v-b*.38),(walk,v-b*.59)],p.ground,2.6)
        p.rect(walk-b*.54,v,b*1.08,5,p.ground)
        p.rect(walk-b*.54,v,b*.81,1.7,p.leaf)
        for i in range(3):
            if p.rng.random()>.27:
                p.orb(walk+b*(i-1)*.19,v+14,1.9,p.leaf,3.75)
        walk+=sign*(b-4)


def dunes(p, n):
    loc=(638,342,674,264,476,339,692,446)[n]
    sun(p,loc,(153,132,150,112,145,164,136,117)[n],(82,88,73,72,94,71,78,68)[n],n*65)
    if n in (1,4,7):
        side=1 if n!=4 else -1
        x,y=loc+side*252,69
        p.orb(x,y,32,p.patina)
        p.orb(x+9,y-4,30,p.low)
        p.arc(x,y,57,p.light,2,74,308,13,-.4)
    mesa(p,mix(p.oxide,p.low,.35),251)
    if n%3==0 or n==5:
        mesa(p,p.low,294,True)
    # Low dusk. The sails are silhouettes on the light side of the sky.
    for j in range(n%4+1):
        x=(229+57*n+j*42)%780+60
        y=82+14*j+19*(n%3)
        if abs(x-loc)<109:
            x+=203 if loc<486 else -203
        p.poly([(x-18,y),(x+16,y-5),(x+6,y),(x+1,y+3),(x-11,y+4)],p.ground)
        p.poly([(x-8,y-1),(x-3,y-7),(x+6,y-5),(x+8,y-3)],p.ground)
        p.line([(x-62,y+6),(x-15,y+1)],p.leaf,1.28)
    if n in (1,2,3,4,7):
        k=(.75,1.24,.89,.68,1.2,.84,.81,1.12)[n]
        centre=(718,667,395,444,226,607,561,579)[n]
        for j in (-1,1):
            windtower(p,centre+85*j,255,k*(1+.13*j),p.ground,p.leaf)
        p.orb(centre,234,68*k,p.ground,55*k)
        p.arc(centre,234,68*k,p.leaf,2,188,264,55*k)
        p.rect(centre-69*k,232,k*138,60,p.ground)
        p.line([(centre,235-55*k),(centre,235-82*k)],p.ground,3)
        p.orb(centre,235-68*k,4*k,p.ground)
        town(p,centre,252,320)
        town(p,centre-15,250,352,-1)
    else:
        for j in range(4):
            x=(811 if n==5 else 161)+j*52
            windtower(p,x,262,(.72,1.24,.87,.62)[j],p.ground,p.leaf)
        town(p,54 if n!=5 else 746,250,512)
    for j,k in enumerate([p.oxide,p.low,p.ground]):
        pts=[(x,276+31*j+27*sin(.009*x+n*5+j*1.18)+13*sin(.021*x+j))
             for x in range(-4,p.w+8,4)]
        p.poly(pts+[(p.w,p.h),(0,p.h)],k)
        p.line(pts,p.leaf,3.3 if j==0 else 1.8)
        for m in range(1,4):
            start=(j*125+n*64)%535
            for u in (start-535,start,start+535):
                segment=[(x,y+m*5) for x,y in pts if u<=x<u+140-m*21]
                if segment:
                    p.line(segment,mix(k,p.leaf,.36),1.2)

def dock(p,x,y,s):
    # Three swept tiers, picture windows, magnetic skids, elevated wheelhouse.
    def hull(vertices, colour):
        p.poly([(x+a*s,y+b*s) for a,b in vertices],colour)
    def beam(a,b,c,d,colour,t):
        p.line([(x+a*s,y+b*s),(x+c*s,y+d*s)],colour,t*s)
    for i in (0,1):
        u=-89+163*i
        hull([(u,9),(u+7,28),(u+32,28),(u+46,3)],p.ground)
        beam(u+7,23,u+30,23,p.patina,4.5)
    hull([(-156,-9),(77,-9),(143,-22),(172,-19),(112,10),(-138,10)],p.ground)
    beam(-140,1,100,1,p.leaf,2)
    hull([(-117,-9),(-92,-47),(72,-47),(118,-10)],p.ground)
    hull([(-60,-46),(-50,-69),(30,-69),(44,-46)],p.ground)
    for j in range(5):
        beam(-46+16*j,-62,-44+16*j,-52,p.patina,10)
    for j in range(11):
        a=j*16-89
        hull([(a,-40),(a+10,-40),(a+15,-20),(a+2,-20)],p.light)
    beam(-110,-47,82,-47,p.leaf,3.4)
    beam(-62,-70,39,-70,p.leaf,3.5)
    beam(-30,-70,-30,-95,p.ground,3.8)
    beam(-10,-70,-10,-85,p.ground,3.2)
    p.orb(x-30*s,y-95*s,2.8*s,p.light)
    beam(-166,-1,-153,-1,p.light,2)


def spire(p,x,y,w,h):
    body=mix(p.ground,p.low,p.rng.random()*.5)
    p.rect(x-w/2,y-h*.74,w,h*.74,body)
    for i in range(3):
        b=w*(.44-.071*i)
        v=y-h*(.79+.058*i)
        p.rect(x-b,v,b*2,h*.12,body)
        p.line([(x-b,v),(x+b,v)],p.leaf,1.75)
    p.orb(x,y-h*.9,w*.26,body,h*.1)
    p.rect(x-1.3,y-1.16*h,2.6,.23*h,body)
    if w>32:
        for f in (-.34,-.14,.14,.34):
            p.line([(x+f*w,y-h*.72),(x+f*w,y)],p.body,2)
        for v in range(16,int(h*.74)-10,11):
            if p.rng.random()>.45:
                p.line([(x-w*.45,y-v),(x+w*.4,y-v)],p.patina,2.)
    p.line([(x-w*.5,y),(x-w*.5,y-h*.74)],p.leaf,2.4)


def coast(p,n):
    loc=(683,492,376,633,715,291,478,653)[n]
    sun(p,loc,158,73+n%4*9,105+n*51)
    if n in (1,2,3,4):
        for r in (123,155,159):
            p.arc(loc,158,r*3.8,p.patina if r!=155 else p.light,
                  1.6 if r!=155 else 4.3,184,364,r*.52,-.24)
        p.star(loc-258,161,9,p.light)
    # Far side reflections and a shallow cut along the waterfront.
    p.rect(0,259,p.w,109,p.body)
    for x in range(-3,p.w+30,26):
        b=p.rng.uniform(21,50)
        h=p.rng.uniform(36,99)*(1-.58*max(0,1-abs(x-loc)/195))
        p.rect(x,260-h,b,h,mix(p.low,p.body,.45))
        p.rect(x-1,261,b,h*.5,mix(p.low,p.body,.46))
    city=(348,281,733,198,258,702,204,334)[n]
    for i in range(11):
        x=city+36*(i-5)
        b=p.rng.uniform(34,83)
        h=p.rng.uniform(65,164)*(1-.054*abs(i-5))
        if i==5:
            h,b=203,65
        spire(p,x,263,b,h)
        p.rect(x-b*.5,264,b,h*.46,mix(p.ground,p.body,.34))
    # Modern viaduct behind the ferry. Scalloped steel and waterline.
    for i in (0,1):
        pts=curve([(-10,149+17*i),(166,87+17*i),(531,245+17*i),(1028,195+17*i)],96)
        for x,y in pts[(2+i*5)::12]:
            p.line([(x,y),(x,264)],p.low if i==0 else p.ground,9)
            p.line([(x-23,y),(x,y+19),(x+23,y)],p.low if i==0 else p.ground,7)
        p.line(pts,p.low if i==0 else p.ground,10)
        p.line(pts,p.leaf,2.3)
    x=loc+(.5-n%2)*81
    for i in range(81):
        u=p.rng.uniform(0,p.w)
        v=p.rng.uniform(264,361)
        p.line([(u-32,v),(u+p.rng.uniform(5,54),v)],p.low if i%3 else p.patina,p.rng.uniform(1,6))
    for v in range(264,343,6):
        r=p.rng.uniform(20,84)
        p.line([(loc-r,v),(loc+r,v)],mix(p.oxide,p.light,.71),3.5)
    if n%2==0:
        dock(p,x+17,212,1.14)
    else:
        dock(p,x+8,236,.77)
        dock(p,x+224,149,.39)
    for i in range(6):
        p.line([(x-85+8*i,257+4*i),(x-115+19*i,257+4*i)],p.patina,1.75)
    for i in range(3):
        p.line(curve([(-5,330+16*i),(122,262+16*i),(466,412+16*i),(p.w+5,307+16*i)],65),
               (p.leaf,p.ground,p.patina)[i],(6.,21.,4.)[i])


def vista(region, n):
    desert=region=="Dune"
    colours=(("dawn","indigo","ochre","reed","indigo","ochre","ink","kiln")
             if desert else ("bay","fog","ink","kiln","bay","dawn","fog","ink"))
    p=Copper(984,368,colours[n],(231 if desert else 435)+n)
    p.sky(end=mix(p.oxide,p.body,.55 if desert else .9))
    p.stars(56,13,174)
    (dunes if desert else coast)(p,n)
    return p
