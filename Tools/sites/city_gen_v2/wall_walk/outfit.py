"""Fixtures attached to the streetside houses rather than to the loose props."""
from __future__ import annotations

import math
from random import Random

from ..public_places.medina import rosette, pot
from .architecture import STOPS, X, colour


def planter(p,seed,n):
    """Water-fed verge pots. Leaves curl down over the warm masonry."""
    rng=Random(seed*61+93)
    for side in (-1.,1.):
        p.box(side*.831,-.139,-.121,.099,.514,.214,p.wood)
        p.beam((side*.831,.056,-.441),(side*.831,-.33,-.182),.051,p.bronze)
    p.taper(.0,-.212,.0,2.043,.49,.096,[(-.12,.054),(.125,.017),(.15,.0)],p.adobe)
    p.box(.0,-.215,.146,1.94,.426,.022,p.woodgrain,cut=.078)
    for i in range(n):
        q=p.moved(x=(i-(n-1)*.5)*1.713/(n-1),y=-rng.uniform(.19,.293))
        for k in range(8):
            r=q.moved(yaw=k*137.)
            h,w=rng.uniform(.12,.437),rng.uniform(.061,.148)
            d=rng.uniform(.091,.327)
            a=(.0,.0,.143)
            b=(-w*.425,-d*.45,.141+h*.81)
            c=(.018,-d*.61,.141+h*.88)
            f=(w*.544,-d*.49,.141+h*.92)
            edge=(.031,-d,.141+h)
            for tri in ((a,c,b),(b,c,edge),(a,f,c),(f,edge,c)):
                for v in (tri,tri[::-1]):
                    r.face(v,p.leaf if k%3 else p.sage)
        if rng.random()<.54:
            h=rng.uniform(.266,.758)
            w=rng.uniform(-.134,.134)
            q.beam((.0,-.141,.206),(w*.36,-.329,.198),.014,p.sage)
            q.beam((w*.36,-.329,.198),(w,-.375,-h),.013,p.leaf)
            for j in range(7):
                a=(j+.4)/8.
                u=w*(.36+.64*a)
                v=-.329-.046*a
                z=.198-h*a
                s=1. if j%2 else -1.
                tri=((u,v,z),(u+.127*s,v-.016,z-.093),(u+.129*s,v-.057,z-.032))
                q.face(tri,p.leaf if j%3 else p.sage)
                q.face(tri[::-1],p.leaf if j%3 else p.sage)


def valance(p,w,d,h,accent):
    """Deep stitched valance projecting from the street-facing windows."""
    for j in (-1.,1.):
        x=j*(w*.5-.116)
        p.box(x,.0,-h*.51,.131,.178,h*1.583,p.timber)
        p.beam((x,.0,.0),(x,-d,-h),.061,p.wood,n=8)
        p.beam((x,.0,-h-.563),(x,-d+.039,-h),.053,p.brass,n=8)
    p.beam((-w*.5,-d,-h),(w*.5,-d,-h),.044,p.timber,n=8)
    def point(i,j):
        t=i/28.
        u=j/7.
        return ((t-.5)*w,-u*d,-h*u-.29*u*(1-u)+.026*math.sin(28.*math.pi*t))
    for i in range(28):
        mat=p.linen if i in (0,1,4,23,26,27) else accent
        for j in range(7):
            poly=(point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1))
            p.face(poly,mat)
            p.face(poly[::-1],mat)
        a,b=poly[3],poly[2]
        frill=(a,b,(*b[:2],b[2]-.188),(*a[:2],a[2]-.188))
        p.face(frill,mat)
        p.face(frill[::-1],mat)


def curing(p,style):
    """Skyline ropes with six cuts of dyed cloth looped round the line."""
    for i in (-1.,1.):
        p.drum(i*2.271,0.,1.339,.041,.041,2.678,p.wood,8)
        p.drum(i*2.271,0.,1.818,.066,.066,.166,p.brass,8)
    u=(-2.271,.0,2.574)
    for j in range(6):
        v=((j-2.5)*.755+.375,.034*math.sin(j),2.32+.027*(j-2.5)**2)
        p.beam(u,v,.018,p.hide,n=6)
        tint=(p.oxide,p.fabric,p.linen,p.indigo,p.hide,p.wine)[(j+style)%6]
        h=.626+.441*math.sin((j*3+style)*2.37)
        def fold(a,b):
            t=(a+.482)/9.41
            xyz=[x+(y-x)*t for x,y in zip(u,v)]
            return xyz[0],xyz[1]-.017-.079*b+.035*math.sin(38*t),xyz[2]-h*b+.107*b*(t-.5)**2
        for i in range(8):
            for b0,b1 in ((.0,.891),(.891,.95),(.95,1.)):
                panel=(fold(i,b0),fold(i+1,b0),fold(i+1,b1),fold(i,b1))
                mat=p.linen if b1==.95 else tint
                p.face(panel,mat)
                p.face(panel[::-1],mat)
        u=v


def dress(p,style):
    accent=colour(p,style)
    # The masonry behind each plaster lining varies with the adjoining
    # bastion. Recessing the shelving keeps the same clear aisles everywhere.
    p.box(-5.449,4.363,3.661,.273,6.188,7.342,p.plaster,True)
    p.box(-6.369,6.325,1.833,2.054,.351,3.666,p.adobe,True)
    for z in (0.,STOPS[1]):
        p.box(-5.303,4.16,z+.329,.062,5.167,.651,p.timber)
        p.box(-5.269,4.16,z+.671,.062,5.167,.074,p.wood)
        p.box(-5.305,4.063,z+3.183,.057,5.08,.223,p.woodgrain)
        for i in range(8):
            p.box(-5.266,2.143+i*.605,z+.352,.036,.516,.463,accent,cut=.016)
    # A screened utility closet covers the old buttress next to the cab.
    for j,z in enumerate(STOPS[:2]):
        p.box(6.461,4.481,z+1.668,1.884,.176,3.34,p.adobe,True)
        p.box(6.39,4.593,z+1.282,1.546,.077,2.561,p.wood)
        for k in range(15):
            p.box(6.386,4.636,z+1.717+.047*k,1.392,.077,.027,p.woodgrain)
        for side in (-1.,1.):
            x=6.388+side*.373
            p.box(x,4.639,z+.868,.691,.037,1.577,p.timber)
            p.box(x,4.673,z+.862,.573,.031,1.375,p.wood)
            p.box(x,4.693,z+.879,.494,.024,1.252,p.woodgrain)
            p.box(6.388+side*.071,4.755,z+1.08,.043,.119,.196,p.brass)
        p.box(6.406,4.596,z+2.813,1.39,.059,.304,p.bronze)
        p.moved(yaw=180.).text("STORES",-6.406,-4.633,z+2.815,.986,.116,p.linen)
    q=p.moved(z=STOPS[2])
    q.box(-6.391,3.505,1.327,1.962,4.188,2.654,p.sand,True,cut=.197)
    q.box(-6.391,3.505,2.668,2.09,4.263,.124,p.timber,cut=.219)
    for y in (2.397,4.477):
        q.box(-5.411,y,1.411,.133,1.701,1.886,p.bronze,cut=.037)
        for j in range(16):
            q.box(-5.333,y,.601+.111*j,.096,1.547,.067,p.woodgrain)
        q.box(-5.381,y,2.326,.144,1.361,.062,p.lit)
    # Back-light the existing pair of porch shutters and fit a wooden
    # grille. The street-facing inset in the historical shell was blank.
    for s in (-1.,1.):
        r=p.moved(s*4.8,6.946,2.071,180.)
        r.elevation().box(.0,.0,.0,1.143,.917,.037,p.wood,cut=.03)
        r.elevation().box(.0,.0,.021,1.056,.844,.026,p.warm,cut=.021)
        for k in range(-4,5):
            r.box(.115*k,-.055,.0,.074,.081,.895,accent if k%3 else p.timber)
        for k in range(-2,3):
            r.box(.0,-.097,.178*k,1.161,.072,.04,p.wood)
        rosette(r,.0,-.132,.0,.232,p.brass,accent)
    # Street side. Choose a distinct bay for the sun hood on each style.
    q=p.moved(yaw=180.)
    if style in (1,3,5):
        valance(q.moved(4.258,-7.679,6.842),2.66,1.527,.428,accent)
    if style in (0,1,4):
        valance(q.moved(.56,-7.67,6.87),2.77,1.346,.411,accent)
    flower=.56 if style%2 else 4.258
    planter(q.moved(flower,-7.673,4.943),style,7+style%3)
    if style in (1,3,4):
        planter(q.moved(-4.458,-8.922,5.091),7+style,8)
    if style in (0,1,3):
        planter(q.moved(2.681,-7.951,8.204),5+style,8)
    if style in (1,4):
        curing(q.moved(.446,-7.561,7.57),style)
    # A thin roll-up banner hanging from the arch, recessed behind the
    # shared market roofing. In the two trades it marks a blade of shade.
    x=-4.505 if style%2 else 4.371
    for s in (-1.,1.):
        q.drum(x+.681*s,-8.63,3.314,.014,.014,.776,p.brass,8)
    q.beam((x-.829,-8.63,3.008),(x+.829,-8.63,3.008),.064,p.wood,n=8)
    for j in range(-5,6):
        z=3.029-.016*math.sin(j*.42)
        q.box(x+.118*j,-8.627,z-.24,.121,.026,.492,p.linen if abs(j)==4 else accent)
        q.box(x+.118*j,-8.627,z-.429,.122,.033,.037,p.brass)
    rosette(q,x,-8.65,2.802,.228,p.brass,accent)
    # No market fittings at the top of the central stair.
    if style in (0,2,4):
        for j in range(4):
            pot(q,2.507+j*.327,-7.106,.015,.152,.46+.123*math.cos(j),p.oxide if j%2 else p.adobe)

