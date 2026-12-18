"""Return elevations for the stepped residential crescent.

Keep the original chevron railings, portico, inhabited ground floor and
second house across the rear court. The upper street-facing alcoves are
solid blind recesses. New fittings start on the slab at 5.6 m.
"""
from __future__ import annotations

import math

from .frames import crest, office
from .panes import window


def planter(p,width,seed):
    p.box(0,-.365,0,width,.816,.158,p.hull,cut=.106,segments=3)
    p.box(0,-.654,.193,width*.947,.381,.349,p.bronze,cut=.09)
    p.box(0,-.66,.357,width*.929,.344,.071,p.graphite,cut=.051)
    # Two layers of cut leaves. Leave shadow gaps between clumps.
    for j in range(7):
        x=(j-3)*width*.12
        q=p.moved(x,-.669,.352,yaw=j*77.+seed*5)
        for k in range(5):
            r=q.moved(yaw=72.*k)
            h=.211+.234*(.5+.5*math.sin(j+3*k+seed))
            a,b,c,d=(0,0,0),(.159,-.069,h*.728),(.29,0,h),(.159,.069,h*.728)
            for tri in ((a,b,c),(c,d,a)):
                r.face(tri,p.sage if k%3 else p.leaf)
                r.face(tri[::-1],p.leaf)


def balcony(p,width,style,idx):
    if style==1:
        planter(p,width,idx)
        return
    p.box(0,-.331,0,width,.898,.112,p.hull,cut=.132,segments=2)
    p.box(0,-.76,.752,width-.212,.072,.095,p.brass)
    for j in range(-2,3):
        x=(width-.354)*j*.25
        p.box(x,-.745,.396,.064,.083,.751,p.bronze)
        if j<2:
            p.beam((x,-.743,.232),(x+(width-.354)*.25,-.743,.683),
                   .042,p.steel if style==2 else p.brass)
    for s in (-1,1):
        p.box(s*(width*.5-.161),-.43,.752,.053,.649,.095,p.brass)
        p.beam((s*width*.379,-.674,-.038),(s*width*.379,.071,-.194),.072,p.bronze)


def tier(p,bottom,top,count,span,outer,inner,floors,style):
    # Original ribs are overlapping tangential boxes, not radial wedges.
    # Pair two ribs for each room. Leave the visible casement below the
    # outside corners and let the brass jamb return to the real masonry.
    angle=span/count
    unit=math.radians(angle)
    pitch=2.*math.tan(unit)*inner
    height=(top-bottom)/floors
    # Recessed glass under the original small gold light trays. Fit the
    # actual 0.14 m deep dark panels, keeping both sides of every balcony
    # rail exposed and the stone divider between adjacent balconies.
    width=(unit*outer+.16)*.64
    for k in range(count):
        a=(k+.5-count*.5)*angle
        face=p.moved(yaw=a).moved(y=-outer-.11)
        for i in range(floors):
            panel=face.moved(z=bottom+i*height)
            low,hi=1.168,height*.52+(height-.95)*.5-.086
            h=hi-low
            mid=(hi+low)*.5
            index=11*k+7*i+13*style+count
            window(panel,0,-.047,mid,width-.204,h,index%16,index//4%4)
            for s in (-1,1):
                x=s*(width*.5-.056)
                panel.box(x,-.046,mid,.116,.16,h+.147,p.bronze,cut=.032)
                panel.box(x,-.132,mid,.043,.032,h-.067,p.steel)
            panel.box(0,-.044,hi+.02,width-.123,.139,.092,p.brass)
            # Sculpted apron and sill behind, clear of the actual rails.
            panel.box(0,-.021,.86,width-.077,.122,.568,p.slate,cut=.053)
            panel.box(0,-.082,low-.028,width-.057,.184,.12,p.bronze)
            for j in (-1,0,1):
                panel.elevation().box(j*width*.265,.895,.089,width*.222,.273,.035,
                                      p.cobalt if (k+style)%2 else p.graphite,cut=.061)
            if style==2 or (style==1 and index%2):
                panel.box(.144*width,-.085,mid,.047,.097,h+.047,p.brass)
    for k in range(count//2):
        a=(2*k+1-count*.5)*angle
        f=p.moved(yaw=a).moved(y=-inner+.059,yaw=180.)
        w=pitch-.091
        for i in range(floors):
            t=f.moved(z=bottom+(i+.5)*height)
            index=style*31+k*13+i*7+count
            office(t,0,0,w,height-.083,index,colour=p.bronze)
            if (i+k+style)%3==0:
                balcony(t.moved(z=-height*.5+.268),w-.123,style,index)
            t.box(w*.5-.071,-.084,.0,.167,.661,height-.054,p.hull,cut=.058)
            t.box(w*.5-.071,-.441,.0,.073,.088,height-.45,
                  p.lit if i==floors-1 and k%2 else p.brass)
        f.box(0,-.134,top-.083,pitch-.029,.817,.192,p.bronze,cut=.042)
        if style==2:
            f.box(-.721,-.191,top-.089,.073,.731,.345,p.brass,cut=.028)
    for sign in (-1,1):
        # Long wing end of the last box, now visible from the hills
        # instead of a solid six-storey strip of cream concrete.
        wing=p.moved(yaw=(span-angle)*.5*sign)
        q=wing.moved(x=sign*(unit*outer+.16)*.5,y=-(outer+inner)*.5,yaw=sign*90.)
        width=outer-inner-.614
        n=3 if width>8.41 else 2
        w=width/n
        for i in range(floors):
            z=bottom+(i+.5)*height
            for j in range(n):
                x=(j+.5-n*.5)*w
                office(q,x,z,w-.083,height-.116,17*i+5*j+style*3,rail=int(i==floors-1))
                if (i+j+style)%4==1:
                    balcony(q.moved(x=x,z=z-height*.5+.298),w-.138,style,i+17*j)
        for s in (-1,1):
            x=s*(width*.5+.057)
            q.box(x,-.116,(top+bottom)*.5,.352,.813,top-bottom+.38,p.hull,cut=.096)
            q.box(x,-.552,(top+bottom)*.5,.132,.091,top-bottom-.316,p.bronze)
        q.box(0,-.177,top-.148,width+.52,.746,.353,p.bronze,cut=.096)


def build(p,style=0):
    centre=p.moved(y=13.5)
    tier(centre,5.6,25.6,10,82.,23.2,12.2,5,style)
    tier(centre,25.6,33.6,6,52.,21.4,12.8,2,style)
    tier(centre,33.6,39.6,4,32.,19.6,13.6,2,style)
    # A fluted fan bridges the shallow crown on the enclosed upper level.
    q=p.moved(y=.031,z=39.31,yaw=180.)
    for j in range(-5,6):
        r=1.03-.811*abs(j/5.)**1.7
        q.box(j*.269,-.376,r*.5,.186,1.059,r+.491,p.bronze,cut=.059)
        q.box(j*.269,-.931,r*.479,.069,.083,r+.093,p.warm if j%3==0 else p.brass)
    if style==2:
        crest(q,0,-1.033,.056,.51)

