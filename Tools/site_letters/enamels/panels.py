"""Select signs by location, commerce and physical UV layout."""
from __future__ import annotations

from math import cos, sin, pi

from .copper import Copper, curve, mix
from .horizon import vista
from .marks import emblem, starscape, rose


# Several of the old urban UVs stand in for a whole family of businesses.
# No arrow, address, fixed platform or promise that the next door is open.
WORDS = {
    "Port": ("NOODLES", "CAFE", "MARKET", "CONCORD", "ARCHIVE", "MAGLEV", "CONCOURSE",
             "STARPORT", "SALVAGE", "TERRACES", "HARBOUR GUILD", "EMBASSY", "RESIDENCES",
             "CLINIC", "OPTICS", "GALLERIA"),
    "Dune": ("BROTH", "TEA", "SOUK", "WATCH", "LEDGERS", "PORTERS", "CONCOURSE",
             "STARPORT", "EXCHANGE", "TERRACES", "WATER GUILD", "COUNCIL", "LODGINGS",
             "INFIRMARY", "GLASSWORKS", "ARCADE"),
    "Service": ("KITCHEN", "CAFE", "STORES", "OFFICE", "RECORDS", "TRANSFER", "CONCOURSE",
                "DEPARTURES", "RECLAIM", "COMMONS", "FREIGHT", "RECEPTION", "QUARTERS",
                "CLINIC", "OPTICS", "GALLERY"),
}
TONE = {
    "Port": ("kiln","bay","ink","fog","ink","bay","bay","fog","ochre","reed","ink","indigo","dawn","bay","fog","indigo"),
    "Dune": ("dawn","reed","ochre","indigo","reed","dawn","ink","kiln","indigo","kiln","ink","reed","ochre","bay","dawn","ochre"),
    "Service": ("metal",)*16,
}


def ribbon(p,n,dune):
    if dune:
        for a in range(-50,2100,128):
            x,y=a+50,96
            p.poly([(x-64,y),(x,y-82),(x+64,y),(x,y+82)],p.oxide if n==9 else p.low)
            for r,c in ((62,p.leaf),(45,p.ground)):
                p.poly([(x-.74*r,y),(x,y-r),(x+.74*r,y),(x,y+r)],c)
            p.star(x,y,(13 if n==9 else 19),p.light)
            for f in (1,-1):
                p.line([(x-64,y+39*f),(x-35,y+77*f),(x-26,y+68*f)],p.leaf,5.)
    else:
        for x in range(-118,2100,256):
            for i in range(5):
                v=72+i*15
                p.line(curve([(x,v),(x+82,v-110),(x+184,v+110),(x+256,v)]),
                       p.leaf if i%2 else p.patina,5.8)
            p.star(x+183,46,15,p.light)
            p.star(x+73,146,14,p.light)
    return p


def turnout(p,n,dune):
    """A pair of brass plates showing either vents or the hanging brazier."""
    x,y=492,184
    for f in (-1,1):
        for j in range(5):
            for a in (-1,1):
                p.line(curve([(x+f*(61+j*9),y+60*a),(x+f*261,y+a*(187-j*8)),
                              (x+f*315,y-a*49),(x+f*531,y+a*(130-18*j))]),
                       p.body if j%3 else p.leaf,3)
        for j in range(3):
            xp=x+f*(198+102*j)
            r=(51,33,24)[j]
            if dune:
                p.line([(xp,0),(xp,y-r)],p.leaf,4)
                p.poly([(xp-r*.6,y),(xp,y-r),(xp+r*.6,y),(xp,y+r)],p.oxide if j%2 else p.patina)
                p.poly([(xp-r*.31,y),(xp,y-r*.69),(xp+r*.31,y),(xp,y+r*.69)],p.light)
                p.line([(xp,y+r),(xp,y+r+27)],p.leaf,3)
                p.orb(xp,y+r+27,5,p.leaf)
            else:
                p.orb(xp,y,r,p.body)
                p.arc(xp,y,r+3,p.leaf,3,0,270)
                rose(p,xp,y,r*.86,p.light,p.patina,.89)
    p.arc(x,y,144,p.leaf,3.5,0,360,140)
    for i in range(2):
        p.arc(x,y,121-i*7,p.patina,2,197+i*180,340+i*180)
    emblem(p,n,x,y,1.56)
    return p


def field(region,n):
    if region=="Service":
        return industrial(n)
    dune=region=="Dune"
    if n in (8,9):
        return ribbon(Copper(2048,192,("ochre" if n==9 else "indigo") if dune else "bay",721+n),n,dune)
    if n in (0,1,4,5):
        return vista(region,n)
    kind=({2:8,3:1,6:2,7:11} if dune else {2:10,3:11,6:5,7:14})[n]
    p=Copper(984,368,TONE[region][n+2],112+n)
    p.sky(end=mix(p.body,p.low,.56))
    p.stars(53,17,342)
    if n in (2,7):
        return starscape(p,kind)
    return turnout(p,kind,dune)


def industrial(n):
    """Equipment ID and handling marks. Preserve the warning-strip UVs."""
    if n in (8,9):
        p=Copper(2048,192,"metal",550+n)
        for i in range(-1,17):
            x,y=i*128,96
            if n==8:
                p.line([(x-18,31),(x+28,y),(x-18,161)],p.leaf if i%4 else p.patina,23)
            else:
                p.poly([(x-100,192),(x+48,0),(x+103,0),(x-45,192)],p.leaf)
        return p
    p=Copper(984,368,"metal",375+n)
    p.sky(end=p.low)
    x,y=207,186
    for i in range(64):
        a=i*pi/32
        r=112-10*(i%4==0)
        p.line([(x+122*cos(a),y+122*sin(a)),(x+r*cos(a),y+r*sin(a))],
               p.leaf if i%4==0 else p.patina,3.5)
    p.arc(x,y,132,p.body,4,8,344)
    p.arc(x,y,94,p.body,7,59,270)
    p.arc(x,y,94,p.oxide if n in (2,4) else p.leaf,9,276,394)
    if n==2:
        p.poly([(206,114),(163,201),(203,201),(185,249),(252,171),(208,171),(234,114)],p.leaf)
    elif n==4:
        p.arc(x,y,63,p.oxide,10)
        p.line([(x-42,y+42),(x+42,y-42)],p.oxide,11)
    else:
        emblem(p,(15,14,8,11,11,7,9,8)[n],x,y,1.)
    p.label(("K8","R4","E2","L7","Z1","V5","H3","D6")[n],531,175,255,142,p.light,"transit")
    for i in range(41):
        w=(3 if i%4==0 else 1.5)
        p.rect(389+7*i,284,w,14+(i%4==0)*11,p.leaf)
    for i in range(18):
        p.rect(729+10*i,83,p.rng.choice((1.5,3,5,7)),171,p.body if i%4 else p.patina)
    p.label("9"+str(n*317+516),812,285,182,44,p.leaf)
    return p


def decorative(p,dune):
    # At oblique angles the return still shows a small, clear maker's mark.
    for j in range(2):
        side = 1-2*j
        x=109 if not j else p.w-104
        if dune:
            for i in range(4):
                p.line(curve([(x+(-104+i*21)*side,0),(x-136*side,72),(x-112*side,106),
                              (x+(-30+i*18)*side,190)]),p.body,4.)
        for dy in (-1,1):
            p.line([(x+side*22,95+dy*75),(x+side*83,95+dy*75),(x+side*136,95+dy*64),
                    (x+side*212,95+dy*64)],p.body,3)
            p.line([(x+side*21,95+dy*81),(x+side*76,95+dy*81)],p.leaf,2)
    for j in range(3):
        p.arc(910,95,36+j*14,p.leaf if j==0 else p.body,2+j,230+j*20,504-j*20)
    p.star(910,95,18,p.leaf)


def urban(region,n):
    dune=region=="Dune"
    if n>=16:
        p=Copper(340 if n<18 else 644,358,TONE[region][(0,8,5,1)[n-16]],418+n)
        p.sky()
        if n<18:
            p.arc(170,177,144,p.leaf,4,23,330)
            p.arc(170,177,131,p.patina,2,120,375)
            emblem(p,0 if n==16 else 8,170,177,1.72)
        elif n==18:
            for i in range(4):
                u=i*63+77
                cols=[p.patina,p.oxide,p.leaf,p.light]
                p.line([(34,u),(140+i*61,u),(240+i*61,u+64),(610,u+64)],cols[i],7)
                for x in (51,111,487,569):
                    y=u+(64 if x>171 else 0)
                    p.orb(x,y,13,cols[i])
                    p.orb(x,y,7,p.ground)
            emblem(p,7,510,71,.93)
        else:
            for i,item in enumerate(("TEA", "BROTH", "BUN")):
                y=64+i*113
                if i==2:
                    p.orb(88,y,48,p.leaf,26)
                    p.arc(87,y,32,p.ground,5,197,264,22)
                    p.arc(98,y,24,p.ground,5,187,249,25)
                    p.arc(106,y,13,p.ground,5,183,253,24)
                else:
                    emblem(p,1-i,88,y,.71)
                p.label(item,319,y,249,52,p.light,"copper" if dune else "civic")
                for j in range(i+2):
                    p.orb(516+j*22,y,6.4,p.leaf)
                if i<2:
                    p.line([(52,y+56),(595,y+56)],p.body,2.5)
        return p
    p=Copper(1000,190,TONE[region][n],302+n)
    p.sky(end=mix(p.ground,p.low,.60))
    decorative(p,dune)
    emblem(p,n,109,95,.95)
    p.label(WORDS[region][n],516,96,622,87,p.light,"copper" if dune else "civic")
    return p
