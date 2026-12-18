"""An accessible marine rooftop with a shaded tea table, observatory and cloister."""
from __future__ import annotations

import math

from ..winter_garden.glasshouse import blade,blossom,pot
from ..capital import motifs
from ..waterfront_mesh import oval
from . import objects as obj
from . import suites
from .plan import STAIR,WELL
from .structure import bird


def canopy(p):
    # The landing is never a hole under a roof walker. Full walls and fixed
    # glass enclose three sides. Only the descending half of the cut is open.
    for x in (WELL-.071,9.781):
        p.box(x,6.118,1.75,.199,5.113,3.5,p.wood,True)
        for j in range(8):
            p.box(x,3.829+j*.654,1.714,.302,.119,3.329,p.brass,True,.039)
    b=p.moved(7.48,8.784,yaw=180.)
    b.window(.0,.0,1.666,4.672,3.417)
    for x in (-2.24,-1.097,.0,1.097,2.24):
        b.box(x,.0,1.748,.124,.134,3.501,p.brass,True)
    for x in (WELL,7.48,9.737):
        p.box(x,3.589,1.68,.249,.236,3.472,p.wood,True,.072,3)
    p.box(7.458,3.607,3.381,4.727,.282,.376,p.wood,True,.093)
    p.box(7.496,6.004,3.583,4.928,5.857,.282,p.wood,True,.311,5)
    p.rim(7.496,6.004,3.582,4.976,5.877,.065,.324,.049,p.brass,6)
    p.box(7.494,6.013,3.767,4.617,5.451,.197,p.fabric,True,.268,5)
    p.window(6.384,3.613,2.218,2.121,2.466)
    motifs.sign(p.moved(6.403,3.391,2.577),"ROOF",1.684,.577,p.fabric,p.lit)
    for x in (6.359,8.623):
        p.drum(x,6.091,3.449,.349,.349,.132,p.brass,17)
        p.drum(x,6.091,3.39,.311,.311,.078,p.white,17)
    motifs.sign(p.moved(5.011,6.147,1.727,yaw=-90.),"GARDEN",3.158,.622,p.wood,p.lit)


def planter(p,x,y,a,count,seed):
    q=p.moved(x,y,yaw=a)
    w=.536*count
    q.box(.0,.0,.343,w,.734,.686,p.stone,True,.163,4)
    q.box(.0,.0,.683,w-.189,.576,.038,p.wood,cut=.123,segments=3)
    q.rim(.0,.0,.586,w+.034,.768,.038,.169,.062,p.brass,4)
    for j in range(count):
        blossom(q.moved((j-.5*(count-1))*.483,.119*(-1)**j,.702),seed+j,
                .863+.202*math.cos(.36*j+seed),seed%2==0)


def deck(p):
    canopy(p)
    for x,y,u,v in ((-9.68,-8.657,9.685,-8.657),
                    (-9.676,8.671,5.231,8.671),
                    (-9.676,-8.657,-9.676,8.671),
                    (9.689,-8.657,9.689,3.623)):
        motifs.balustrade(p,(x,y,.0),(u,v,.0),True,h=1.218)
    # Vertically separated deck planks. Flushed brass mooring lines trace
    # the clear path from the stair to the west lookout.
    for i in range(41):
        x=(i-20.)*.466
        y1=3.657 if x>4.976 else 8.599
        p.box(x,(y1-8.59)*.5,.011,.453,y1+8.59,.022,p.timber)
    for x in (5.692,8.327,-.811,-3.671):
        y1=3.53 if x>4.976 else 8.551
        p.box(x,(y1-8.574)*.5,.023,.039,y1+8.574,.013,p.brass)
    planter(p,-7.993,-7.924,.0,5,31)
    planter(p,-2.919,-7.961,.0,5,16)
    planter(p,6.326,2.983,.0,3,24)
    ilex(p.moved(-8.771,-.911,.022),13,2.518)
    ilex(p.moved(.318,-4.738,.022),15,2.881)
    ilex(p.moved(7.729,-2.314,.022),31,2.283)
    game(p.moved(3.976,-5.612,.022,yaw=-11.))
    obj.rug(p.moved(z=.022),3.912,-5.426,5.231,4.11,p.indigo)
    planter(p,9.033,-6.313,90.,5,22)
    planter(p,.126,7.99,.0,6,123)
    q=p.moved(-5.227,-6.416,.027,yaw=-14.)
    q.drum(.0,.0,.066,.906,.906,.132,p.stone,12,True)
    q.ring(.0,.0,.133,.861,.861,.042,.029,p.brass,12)
    suites.instrument(q.moved(z=.138))
    q.label("COAST",.0,.654,.145,.817,.167,p.bronze)
    p.box(.0,-8.633,.656,2.476,.218,1.417,p.wood,True,.081,4)
    motifs.sign(p.moved(.0,-8.501,.857,yaw=180.),"SEA GARDEN",2.117,.473,p.wood,p.lit)
    for x,y in ((-8.362,-2.981),(-8.547,6.988),(4.23,3.331),(3.996,-7.447)):
        q=p.moved(x,y,.022)
        q.drum(.0,.0,.249,.193,.193,.498,p.wood,13,True)
        q.drum(.0,.0,1.339,.071,.071,2.558,p.brass,10,True)
        q.drum(.0,.0,2.423,.216,.216,.576,p.lit,14)
        q.drum(.0,.0,2.711,.284,.284,.138,p.wood,13)
        for z in (2.168,2.409,2.666):
            q.drum(.0,.0,z,.238,.238,.039,p.brass,14)
    # A late-afternoon table under the public solarium.
    q=p.moved(-4.761,3.523,.025)
    q.box(.0,.0,.093,2.339,.734,.186,p.wood,True,.221,4)
    q.box(.0,.0,.391,1.951,.344,.652,p.wood,True,.111,4)
    q.box(.0,.0,.724,3.429,1.126,.132,p.stone,True,.343,6)
    q.rim(.0,.0,.688,3.473,1.179,.061,.35,.069,p.brass,5)
    obj.tea(q,-.892,-.063,.791,-19.)
    obj.reading(q,.774,.074,.791,155.)
    obj.cup(q,.0,.303,.791,93.)
    for x,y in ((-8.949,2.281),(-1.268,6.694),(4.21,7.677)):
        pot(p.moved(x,y,.023),int(abs(x+y)*87),.424,.612,x<0.)
    for x in (-8.132,-1.424):
        for y in (.948,6.162):
            p.box(x,y,1.721,.237,.242,3.442,p.wood,True,.089,4)
            vine(p.moved(x,y),x*.7+y*.2)
            for z in (.162,3.226):
                p.box(x,y,z,.41,.41,.319,p.brass,True,.138,3)
            for s in (-1.,1.):
                p.beam((x,y,2.741),(x+.678*s,y,3.386),.154,p.timber,.159,True)
    for y in (.951,6.161):
        p.box(-4.756,y,3.417,7.66,.289,.312,p.wood,True,.087)
    for j in range(12):
        p.box(-8.116+j*.609,3.544,3.616,.193,6.223,.168,p.timber,True,.071)
    for x in (-6.112,-4.768,-3.424):
        p.drum(x,3.549,3.264,.029,.029,.613,p.brass,8)
        p.drum(x,3.549,2.911,.264,.264,.397,p.lit,17)
        p.drum(x,3.549,2.677,.277,.277,.087,p.wood,15)


def profile(p,variant):
    """Three weather vanes and sunshade profiles, all on the same bearers."""
    q=p.moved(-4.765,3.553,3.686)
    accent=(p.fabric,p.indigo,p.wine)[variant]
    if variant==0:
        # Pleated canvas over a central timber ridge.
        for j in range(9):
            x=(j-4)*.812
            s=q.moved(x=x)
            for d in (-1.,1.):
                s.beam((.0,.0,.956),(.0,3.321*d,.031),.796,
                      accent if j%2==0 else p.linen,.139,True)
                s.box(.0,d*3.272,-.192,.789,.108,.492,
                      accent if j%2==0 else p.linen,True,.041)
                s.box(.0,d*3.266,-.42,.794,.131,.047,p.brass)
        q.box(.0,.0,.977,7.624,.194,.178,p.brass,True,.079)
    elif variant==1:
        # A ribbed arched canopy with a translucent banded silhouette.
        for i in range(10):
            def point(k):
                a=(k-5.)*math.pi/12.
                return math.sin(a)*3.258,math.cos(a)*1.844-.445
            y0,z0=point(i)
            y1,z1=point(i+1)
            q.beam((.0,y0,z0),(.0,y1,z1),7.586,accent,.097,True)
            for x in (-3.769,-1.871,.0,1.871,3.769):
                q.beam((x,y0,z0),(x,y1,z1),.097,p.brass,.223)
    else:
        for i in range(3):
            q.box(.0,.0,.142+i*.324,7.378-i*1.394,6.31-i*1.291,.387,accent,True,.387,5)
            q.rim(.0,.0,.196+i*.324,7.414-i*1.394,6.346-i*1.291,.057,.405,.067,p.brass,4)
    for side in (-1.,1.):
        x=side*(3.279 if variant==0 else 2.321)
        q.drum(x,.0,1.272,.071,.071,2.788,p.brass,10,True)
        bird(q.moved(x,.0,2.411),.944,p.brass)
        q.drum(x,.0,2.753,.104,.104,.191,p.lit,10)
    # An enamel fan at the roofline, tied through the rail to the front
    # mullions. A brass sunrise and a stepped lit marquee make the roof
    # distinct from the circular tern seal below it.
    t=p.moved(.0,-8.746,1.782)
    for x in (-1.674,.0,1.674):
        t.box(x,.018,-.842,.127,.152,1.822,p.bronze,True,.039,3)
    fan=t.elevation()
    rad=1.485 if variant==1 else 1.239
    fan.drum(.0,.0,.0,rad,rad,.177,accent,48,True)
    fan.ring(.0,.0,.091,rad-.058,rad-.058,.036,.044,p.brass,48)
    fan.drum(.0,.0,.128,.656,.656,.089,p.brass,33)
    fan.ring(.0,.0,.176,.613,.613,.059,.036,p.warm,33)
    for j in range(15):
        a=(j-7)*math.pi/21.
        u,v=math.sin(a),math.cos(a)
        h=rad-.042+.337*(j%2)
        fan.beam((u*.688,v*.688,.106),(u*h,v*h,.106),
                 .059,p.lit if j%2 else p.brass,.053)
    for side in (-1.,1.):
        for j in range(4):
            w=(1.753-j*.324)*(1.+variant*.144)
            q=t.moved(x=side*(2.095+w*.5),z=.316-.224*j)
            q.box(.0,.0,.0,w,.156,.174,p.brass,True,.062,3)
            q.box(.0,-.087,.0,w-.062,.052,.056,p.warm,cut=.018)
    for face in (-1.,1.):
        q=t.moved(y=face*.266,yaw=.0 if face<.0 else 180.)
        q.elevation().box(.0,.0,.0,4.377,1.065,.175,accent,True,.246,6)
        q.elevation().rim(.0,.0,.091,4.259,.987,.034,.211,.041,p.brass,4)
        q.text("TERN",.0,-.107,.0,2.695,.724,p.lit)
        for x in (-1.719,1.719):
            q.elevation(x,-.096,.0).drum(.0,.0,.0,.132,.132,.093,p.brass,15)



def ilex(p,seed,h):
    """A pair of trained evergreen standards in wheeled slate planters."""
    q=p
    q.taper(.0,.0,.0,1.073,1.073,.337,
            ((.0,.117),(.061,.102),(.211,.091),(.629,.0),(.669,.047)),p.slate,True,4)
    q.rim(.0,.0,.607,1.099,1.099,.094,.327,.059,p.brass,5)
    q.drum(.0,.0,.676,.479,.479,.023,p.woodgrain,16)
    trunk=(.061,-.016,h*.78)
    q.beam((-.023,.032,.667),trunk,.108,p.timber,solid=True,n=9)
    for i in range(8):
        t=(seed+.38*i)*math.tau
        r=.287+.247*math.cos(i*.93)
        anchor=(math.sin(t)*r,math.cos(t)*r,h*.884+.339*math.sin(i+seed))
        q.beam((trunk[0],trunk[1],h*(.56+.021*i)),anchor,.044,p.woodgrain,n=6)
        spray=q.moved(*anchor)
        for j in range(33):
            a=seed*19.+j*137.491
            r=.303+.151*math.sin(a)
            ht=.161+.206*math.cos(i+j*2.467)
            blade(spray,a,r,ht,.098,(p.leaf,p.leaf,p.sage,p.fabric)[j%4],.061+.103*math.sin(i+j))
        for j in range(5):
            a=t+j*5.12
            spray.drum(math.sin(a)*.218,math.cos(a)*.218,.0,.041,.041,.095,
                       p.orange if j%2 else p.sand,6)
    for j in range(18):
        blade(q.moved(z=.687),j*137.5,.418,.112,.078,p.leaf,.013)


def vine(p,seed):
    """Pairs of offset runners wind up the timber posts into the trellis."""
    for twig in range(2):
        prev=(.0,.0,.0)
        for i in range(33):
            t=seed+twig*math.pi+i*.512
            z=.476+.077*i
            c=(.176*math.sin(t),.176*math.cos(t),z)
            p.beam(prev,c,.021,p.sage)
            prev=c
            q=p.moved(*c)
            for j in range(3):
                a=90.-math.degrees(t)+j*73.-69.
                ht=.108+.092*math.sin(t+j*2.28)
                blade(q,a,.179+.057*math.cos(t*3.1),ht,.072,p.leaf if j else p.sage,.123)
            if i%11==3:
                q.drum(c[0]*.61,c[1]*.61,.0,.052,.052,.066,p.wine,7)


def game(p):
    """Low, stable appointments. A brass draughts board mid-game on a low table."""
    p.drum(.0,.0,.066,.45,.45,.132,p.wood,14,True)
    p.drum(.0,.0,.359,.211,.211,.614,p.bronze,13,True)
    p.box(.0,.0,.669,1.24,1.071,.134,p.timber,True,.132,5)
    p.rim(.0,.0,.701,1.241,1.075,.031,.147,.037,p.brass)
    p.box(.0,.0,.743,.817,.817,.025,p.brass,cut=.05)
    for i in range(8):
        for j in range(8):
            x=(i-3.5)*.091
            y=(j-3.5)*.091
            p.box(x,y,.757,.09,.09,.011,p.stone if (i+j)%2 else p.wood)
            if (i+j)%2 or i-j==2 or j==3 or j==4 or i+j==8:
                continue
            p.drum(x,y,.779,.035,.035,.035,p.indigo if j<3 else p.wine,10)
            p.ring(x,y,.796,.031,.031,.009,.007,p.brass,10)
    for i in range(3):
        p.drum(.479,-.324,.779+i*.036,.035,.035,.035,p.wine,10)
    obj.cup(p,-.502,.23,.739,-73.)

