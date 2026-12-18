"""A public passage under the clocks, with a small transit museum above."""
import math
from . import goods
from .plan import AXIS,FLOOR,TOP


def finial(p,dx,slot,led):
    for y in (-6.951,.396,6.094):
        h=FLOOR
        p.box(dx,y,h-.465,.169,.169,.393,p.bronze,cut=.021)
        p.drum(dx,y,h-.742,.191,.191,.204,slot,12)
        p.drum(dx,y,h-.872,.286,.286,.046,p.brass,12)
        p.drum(dx,y,h-1.113,.213,.213,.444,led,12)
        p.drum(dx,y,h-1.342,.236,.236,.049,p.brass,12)
        for i in range(6):
            u,v=math.sin(i*math.tau/6.),math.cos(i*math.tau/6.)
            p.box(dx+.212*u,y+.212*v,h-1.094,.031,.031,.488,p.bronze)
        p.box(dx,y,h-.369,1.482,.184,.096,slot)


def soffit(p,y,z,w,depth,n,c):
    # Recessed ceiling coffers seen from the flights looking up.
    for i in range(n):
        x=w*((i+.5)/n-.5)
        d=w/n-.104
        p.box(x,y,z-.059,d,depth,.112,c,cut=.062)
        p.rim(x,y,z-.134,d-.151,depth-.162,.047,.069,.045,p.brass)
        p.box(x,y,z-.131,.071,depth-.877,.063,p.lit)
    for x in (-w*.5,w*.5):
        p.box(x,y,z-.107,.107,depth,.216,p.bronze)
        p.box(x,y,z-.216,.061,depth-.175,.022,p.lit)


def motif(p,c,x,y):
    q=p.moved(x,y,.007)
    for i in range(8):
        t=q.moved(yaw=45.*i)
        t.face([(-.042,.216,.0),(.0,.092,.0),(.042,.216,.0),(.0,.674,.0)],p.brass)
    q.ring(0.,0.,.0,.289,.289,.018,.009,c)
    q.drum(.0,.0,.001,.076,.076,.016,p.brass,12)


def directory(p,house):
    slot,led=getattr(p,house.slot),getattr(p,house.lamp)
    for hand in (-1.,1.):
        # Panels project only from the wall above the wainscot.
        q=p.moved(hand*5.441,-.236,yaw=-90.*hand)
        q.box(.0,.0,1.738,2.331,.176,2.562,p.wood,cut=.049)
        q.box(.0,-.09,1.748,2.194,.068,2.404,slot,cut=.033)
        q.box(.0,-.131,1.761,2.073,.049,2.225,p.black,cut=.023)
        q.text("DIRECTORY",.0,-.163,2.636,1.841,.218,led)
        for j,title in enumerate(("SKY BRIDGE","MAKERS BOOK","CONCOURSE")):
            z=2.167-.49*j
            q.text(f"{2-j}",-.851,-.167,z,.152,.198,p.brass)
            q.text(title,.112,-.167,z,1.489,.161,p.lit)
            q.box(.0,-.16,z-.212,1.833,.02,.013,p.brass)
        for z in (.48,3.051):
            q.box(.0,.0,z,2.412,.321,.117,p.bronze)
        for x in (-1.158,1.158):
            q.box(x,-.087,1.728,.043,.041,2.467,led)
        finial(p,4.286*hand,slot,led)
        for i in range(3):
            p.box(hand*(3.087+i*.13),-.358,.008,.036,14.292,.015,p.slate if i!=1 else p.brass)
        for h in (-6.21,1.037,7.947):
            motif(p,slot,4.196*hand,h)
        # Tall enamel pilasters mark the street doors and frame the
        # inner aisle, angled for a traveller coming up the hill.
        s=p.moved(side=hand)
        for y in (-7.115,-2.048,1.454,4.16):
            s.box(5.661,y,1.926,.164,.166,3.852,slot,True,.031)
            s.box(5.583,y,2.011,.045,.043,2.941,led)
            for z in (.363,3.508):
                s.box(5.645,y,z,.219,.216,.28,p.brass,cut=.04)
        for z in (3.912,4.014):
            s.box(3.037,-3.044,z,.107,9.959,.071,p.brass)
            s.box(5.547,-3.018,z,.107,9.959,.081,p.bronze)
        s.box(4.358,-3.011,3.933,2.484,9.983,.117,p.slate)
        for v in (-7.624,-5.731,-3.827,-1.895,.0,1.619):
            s.box(4.332,v,3.822,2.446,.157,.116,p.steel)
        for x in (3.33,5.234):
            s.box(x,-3.114,3.846,.057,9.91,.027,led)
    soffit(p,5.636,4.045,11.303,7.092,7,slot)
    soffit(p,-1.073,TOP-.346,11.329,8.763,7,slot)
    # Clear directional marks on the stationary flights. The lower
    # landing remains two metres deep for people crossing the stair.
    for side in (-1.,1.):
        x=side*1.354
        p.label("UP",x,-6.168,.017,1.182,.593,p.lit)
        for d in (-1.,1.):
            p.beam((x,-5.421,.018),(x+d*.377,-5.734,.018),.072,p.brass,.013)
    for j in (-1.,1.):
        p.box(j*4.442,1.79,3.508,2.039,.261,.573,slot)
        p.text("SHOPS",j*4.442,1.646,3.517,1.72,.266,led)
    p.box(.0,9.113,6.685,5.064,.337,.738,slot,True)
    p.text("BRIDGE",.0,8.934,6.681,3.011,.359,led)
    for x,d in ((-2.062,-1.),(2.062,1.)):
        for dz in (-.149,.149):
            p.beam((x,8.914,6.683),(x+.19,8.914,6.683+dz),.059,p.brass,.032)
    # Visitors step off the central flight facing the bridge. Paired
    # signs at the two salon doors lead to the presses on this landing.
    for side in (-1,1):
        q=p.moved(side*6.457,3.297,7.282,-side*90.)
        q.box(.0,.0,.0,2.586,.184,.523,slot,True,.052,3)
        for u in (-1.068,1.068):
            q.drum(u,.0,.567,.028,.028,.667,p.bronze,8)
        for angle,text in ((.0,"MAKERS BOOK"),(180.,"BRIDGE")):
            a=q.moved(yaw=angle)
            a.elevation().rim(.0,.0,.091,2.527,.468,.022,.072,.036,p.brass)
            a.text(text,.0,-.106,.0,2.338,.206,led)
    # Chain links above the lateral stair.
    for sign in (-1.,1.):
        p.beam((sign*2.347,9.093,6.71),(sign*2.347,9.093,8.328),.042,p.brass,n=6)


def station_model(p):
    # The harbour on a brass table. A miniature catenary rail, a ferry,
    # crown roof, the two arcades and the ridge in relief.
    p.taper(0.,0.,.0,4.023,1.394,.169,((.0,.0),(.094,.0),(.188,.129),(.84,.166)),p.wood,True)
    p.box(.0,.0,.865,4.023,1.388,.114,p.brass,True,.128,3)
    p.box(.0,.0,.936,3.861,1.248,.055,p.cobalt,cut=.113)
    from .objects import relief
    relief(p)
    p.box(.0,-.699,.774,3.298,.041,.171,p.darkport,cut=.011)
    p.text("THE RIDGE LINE",0.,-.725,.773,2.361,.119,p.lit)


def gallery(p,house):
    c,led=getattr(p,house.slot),getattr(p,house.lamp)
    directory(p,house)
    q=p.moved(z=TOP)
    # Back right terrace adjacent to the top of the flight. The public
    # dial is below eye height, visible from the opposite windows.
    station_model(q.moved(9.541,6.538))
    for hand in (-1.,1.):
        x=hand*12.958
        q.box(x,-.306,.072,.714,4.735,.144,c,True,.14)
        for y in (-2.019,1.374):
            q.box(x,y,.426,.629,.668,.577,p.bronze,True,.068)
            goods.bouquet(q.moved(x,y,.715),1 if hand<0 else 2)
        # Hanging pendants are kept well above the upper walkway.
        for n in (0,1,2):
            x=hand*(2.093+n*3.373)
            q.drum(x,-.376,4.378,.028,.028,2.496,p.brass,8)
            q.drum(x,-.376,3.153,.257,.257,.256,c,12)
            q.drum(x,-.376,3.001,.19,.19,.168,led,12)
            q.drum(x,-.376,3.106,.286,.286,.033,p.brass,12)
    for y in (-2.478,1.894):
        q.box(.0,y,.009,24.893,.036,.018,p.brass)
    for x in (-10.237,10.237):
        # Fixed steel seats overlook the easterly roof gardens.
        q.box(x,-4.129,.391,3.033,.563,.268,p.wood,True,.048)
        q.box(x,-4.116,.511,2.936,.527,.107,c,cut=.053)
        for d in (-1.,1.):
            q.box(x+1.038*d,-4.101,.19,.14,.441,.38,p.graphite)
            q.box(x+1.517*d,-4.088,.601,.047,.561,.333,p.brass)
    # A windbreak by the tea seats. The arched passage remains open
    # behind it. Each branch has a distinct view across the neighbourhood.
    q.box(-9.571,5.652,.181,6.133,.809,.361,p.stone,True,.115)
    q.box(-9.571,5.652,.397,5.971,.644,.071,p.wood,cut=.076)
    for m in range(8):
        goods.bouquet(q.moved(-12.164+m*.742,5.648,.434,yaw=m*45.),m)

