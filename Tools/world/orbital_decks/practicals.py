"""Work lights and fitted equipment, measured against the V6 room shells."""
from __future__ import annotations

import math

from ...sites.city_gen_v2.waterfront_mesh import oval


def pendant(p,x,y,bottom,top):
    # Pressed paper on brass hoops. Narrowing the mouth leaves room to
    # see the cashier beneath a low canopy.
    q=p.moved(x,y,bottom)
    profile=((.008,.048),(.025,.076),(.068,.098),(.157,.103),(.215,.086),(.243,.056))
    q.loft([oval(0.,0.,z,r,r,20) for z,r in profile],p.warm)
    for h,r in profile[1:-1]:
        q.ring(0.,0.,h,r+.002,r+.002,.003,.005,p.bronze,20)
    for j in range(8):
        c,s=math.cos(math.tau*j/8.),math.sin(math.tau*j/8.)
        for (a,r),(b,w) in zip(profile,profile[1:]):
            q.beam((c*r,s*r,a),(c*w,s*w,b),.003,p.brass)
    q.drum(0.,.0,.012,.051,.051,.025,p.bronze,16)
    q.drum(0.,.0,.246,.061,.061,.032,p.tire,16)
    q.ring(0.,.0,.24,.062,.062,.004,.009,p.brass,16)
    p.beam((x,y,bottom+.256),(x,y,top),.013,p.black,n=8)


def ramen(p):
    # Lamp cords all terminate in the original canopy. The thin fabric
    # strips behind the front beam leave clear sight of the open kitchen.
    for j in range(7):
        x=(j-3)*.524
        q=p.moved(x,-.392,2.369)
        colour=p.wine if j in (0,1,5,6) else p.indigo
        drop=.348 if j in (0,1,6) else .302
        for i in range(10):
            a,b=i*.0506-.253,(i+1)*.0506-.253
            f=lambda u:.015*math.sin(u*31.+j)
            q.face([(a,f(a),-drop),(b,f(b),-drop),(b,.0,.0),(a,.0,.0)],colour)
            q.face([(b,f(b),-drop),(a,f(a),-drop),(a,.0,.0),(b,.0,.0)],colour)
            q.beam((a,f(a)-.004,.023-drop),(b,f(b)-.004,.023-drop),.006,p.brass)
        if j in (0,1,5,6):
            q.elevation().ring(.0,-.169,.022,.088,.088,.011,.006,p.brass,24)
            for k in range(-1,2):
                q.box(k*.029,-.026,-.167,.008,.007,.081-.017*k,p.brass)
        else:
            q.text(("HOT","SOBA","BAR")[j-2],0.,-.025,-.148,.365,.103,p.warm)
    for x,y,bottom in ((-1.65,.034,1.942),(-.221,.279,2.094),(.156,.161,1.989),(1.596,.092,1.889)):
        pendant(p,x,y,bottom,2.459)
    p.box(.0,.954,2.331,3.271,.084,.076,p.bronze)
    p.box(.0,.949,2.285,3.17,.073,.027,p.warm)
    # The rear racks fit between the cooking station and the pressure wall.
    for x in (-1.338,1.338):
        q=p.moved(x,2.363,1.272)
        q.box(0.,.0,.551,.882,.088,1.282,p.timber,cut=.03)
        for k in range(4):
            z=k*.303
            q.box(0.,-.094,z,.941,.226,.034,p.wood,cut=.023)
            q.box(0.,-.194,z-.021,.858,.012,.016,p.warm)
            if k==3:
                q.text("MISO" if x<0 else "TEA",.0,-.053,z+.139,.512,.075,p.white)
                continue
            for i in range(4 if k!=1 else 3):
                xx=(i-1.5)*.216
                if (i+k+(1 if x>0 else 0))%3==0:
                    for l in range(3 if x<0 or i==1 else 5):
                        q.loft([oval(xx,-.111,z+.018+.028*l+h,r,r,12) for h,r in
                                ((.0,.041),(.014,.063),(.059,.086))],p.stone)
                else:
                    tint=p.wine if (i+k)%3==1 else p.indigo if x<0 else p.sage
                    q.drum(xx,-.11,z+.108,.074,.074,.181,tint,16)
                    q.drum(xx,-.11,z+.121,.075,.075,.062,p.linen,16)
                    q.drum(xx,-.11,z+.207,.077,.077,.019,p.brass,16)


def orrery(p):
    """Elliptical brass map behind the Sky Club reception desk."""
    p.box(.0,.045,1.758,2.858,.308,2.592,p.wood,True,cut=.117,segments=3)
    f=p.elevation(0.,-.124,1.805)
    f.box(.0,.0,.0,2.788,2.369,.087,p.indigo,cut=.071,segments=3)
    f.rim(.0,.0,.052,2.706,2.284,.026,.082,.018,p.brass,4)
    f.rim(.0,.0,.054,2.609,2.187,.009,.076,.013,p.warm,4)
    # The orbits are deliberately off-axis around the small raised sun.
    for i in range(4):
        r=.28+i*.257
        orbit=f.moved(.0,-.159,.056+i*.007,12.+i*7.)
        orbit.ring(.0,.0,.0,r,r*.521,.011,.015,p.brass,64)
        angle=(3.98,.673,5.615,2.773)[i]
        x,y=math.cos(angle)*r,math.sin(angle)*r*.521
        size=(.039,.059,.074,.108)[i]
        orbit.drum(x,y,.021,size,size,.03,p.steel if i<2 else p.timber,24)
        orbit.ring(x,y,.038,size*1.079,size*1.079,.011,.012,p.warm,24)
        orbit.ring(x,y,.051,size*.746,size*.746,.006,.011,p.brass,20)
    f.drum(0.,-.159,.079,.125,.125,.052,p.brass,24)
    f.ring(0.,-.159,.114,.097,.097,.018,.021,p.warm,24)
    for j in range(47):
        a=j*2.4
        u,v=math.cos(a)*(1.198-(j*5%7)*.088),math.sin(a)*.768-.168
        r=.006+.003*(j%4)
        f.drum(u,v,.048,r,r,.007,p.white if j%3==0 else p.brass,8)
    p.elevation().box(.0,2.614,.193,2.423,.382,.069,p.black,cut=.064,segments=3)
    p.text("SKY  CLUB",.0,-.236,2.613,1.947,.212,p.warm)
    p.box(.0,-.066,3.046,2.759,.451,.097,p.bronze,cut=.044)
    p.box(.0,-.242,2.988,2.603,.065,.031,p.white)
    for side in (-1.,1.):
        p.drum(side*1.411,-.087,1.754,.031,.031,2.464,p.brass,12)


def clinic(p):
    """The existing scanner, monitors and central partition remain in place."""
    for side in (-1.,1.):
        x=side*3.2
        # A wall-mounted headwall around the existing two metre chart.
        q=p.moved(x,3.593,.0)
        q.elevation().rim(.0,2.052,.0,2.15,1.263,.054,.068,.054,p.steel)
        q.elevation().rim(.0,2.052,.051,2.088,1.202,.013,.051,.012,p.cyan)
        q.box(.0,.007,2.849,2.842,.171,.238,p.hull,cut=.061)
        q.box(.0,-.094,2.842,2.657,.067,.199,p.cobalt,cut=.033)
        q.text("IMAGING   02" if side>0 else "IMAGING   01",.0,-.131,2.852,1.843,.104,p.white)
        q.box(.0,-.114,2.715,2.137,.25,.049,p.steel)
        q.box(.0,-.182,2.683,1.958,.091,.028,p.white)
        q.box(.0,.0,1.146,2.588,.14,.354,p.wall,cut=.051)
        for i in range(6):
            u=(i-2.5)*.393
            q.box(u,-.071,1.14,.362,.048,.208,p.slate,cut=.013)
            for j in (-1,1):
                t=q.elevation(u+j*.077,-.101,1.14)
                t.drum(0.,0.,.0,.052,.052,.017,p.black,12)
                t.ring(0.,0.,.018,.047,.047,.009,.014,p.brass if i%2 else p.steel,12)
            q.box(u,-.114,1.215,.048,.015,.01,p.cyan if i!=4 else p.amber)
        # Power umbilical and low-voltage lines, bundled over the monitor.
        for j in range(3):
            u=side*(1.427+.086*j)
            line=[(side*.974,3.477,3.638),(side*.974,3.407-.085*j,3.407),
                  (x+u,3.407-.085*j,3.407),(x+u,3.407-.085*j,3.145),(x+u,3.44,1.254),
                  (x+1.27*side,3.481,1.157)]
            for a,b in zip(line,line[1:]):
                p.beam(a,b,.059,p.cobalt if j==1 else p.graphite,n=12)
        for h in (1.437,2.59,3.046):
            q.box(side*1.516,.0,h,.39,.676,.084,p.steel,cut=.033)
        # Supply cabinet facing the mobile scanner. All corners are tight
        # to the wall so the aisle from each bed to its trolley stays open.
        store=p.moved(side*1.124,3.512,.0)
        store.box(.0,.0,1.581,1.569,.351,3.162,p.slate,True,cut=.082,segments=3)
        for j in range(2):
            h=.783 if not j else 2.316
            store.elevation().box(.0,h,.192,1.486,1.435,.106,p.hull,cut=.076,segments=3)
            for k in (-1,1):
                u=k*.362
                store.elevation().box(u,h,.247,.687,1.361,.046,p.wall,cut=.047)
                store.box(u-k*.246,-.303,h-.139*j,.029,.077,.416,p.steel,cut=.013)
            store.box(.0,-.19,h+.735,1.333,.073,.026,p.cyan if j else p.steel)
        badge=store.elevation(.0,-.299,2.522)
        badge.drum(.0,.0,.0,.173,.173,.009,p.blue,24)
        badge.box(0.,.0,.008,.047,.194,.003,p.hull)
        badge.box(0.,.0,.009,.192,.046,.003,p.hull)
        store.text("SUPPLIES",.0,-.276,2.829,.572,.071,p.blue)
        # Suspended task light rails flank each existing imaging ring.
        for offset in (-1.,1.):
            xx=x+offset
            for y in (.488,2.459):
                p.drum(xx,y,3.326,.031,.031,.743,p.steel,10)
                p.drum(xx,y,3.555,.114,.114,.216,p.slate,12)
            p.box(xx,1.467,2.99,.22,2.481,.114,p.hull,cut=.064)
            p.box(xx,1.467,2.919,.164,2.367,.035,p.white,cut=.048)
        p.box(x,3.67,.469,2.264,.127,.482,p.wall)
        p.box(x,3.593,.471,2.207,.048,.389,p.steel)
        for i in range(6):
            p.box(x,3.553,.329+i*.058,1.932,.046,.028,p.tire)


def assay(p):
    """A three-channel inspection canopy fitted over the original ore shelf."""
    q=p.moved(-4.64,.0,.0,90.)
    q.box(.0,.0,2.439,4.389,.116,1.242,p.weathered,True,cut=.046)
    q.box(.0,-.029,2.482,4.233,.097,.855,p.slate,cut=.052)
    q.box(.0,-.103,2.816,4.148,.069,.114,p.orange)
    q.text("SAMPLE  ARCHIVE",.0,-.133,2.568,2.618,.192,p.white)
    for i,specimen in enumerate(("BAUXITE","QUARTZ","NICKEL")):
        x=(i-1)*1.45
        t=q.moved(x,-.156,2.195)
        t.elevation().box(.0,.0,.0,1.267,.337,.132,p.black,cut=.058,segments=3)
        t.text(specimen,.0,-.073,.047,.872,.101,p.warm)
        for j in range(13):
            t.box((j-6)*.079,-.072,-.082,.058,.018,.029,p.cyan if j<4+(7*i)%10 else p.slate)
        rack=q.moved(x,-.586,1.952)
        rack.box(.0,.0,.0,1.389,.903,.098,p.tire,cut=.074)
        rack.box(.0,-.451,.025,1.33,.045,.091,p.orange)
        for j in (-1,1):
            rack.beam((j*.593,.381,.06),(j*.593,-.321,.059),.066,p.steel,n=8)
            rack.beam((j*.631,-.171,.065),(j*.631,.448,.397),.046,p.graphite,n=8)
        rack.drum(.0,.0,-.065,.347,.347,.062,p.slate,24)
        rack.ring(.0,.0,-.116,.31,.31,.059,.024,p.white,24)
        rack.drum(.0,.0,-.123,.174,.174,.019,p.cyan,24)
        rack.box(.0,-.425,-.059,.955,.081,.034,p.white)
    q.box(.0,-.139,.271,4.289,.289,.481,p.graphite,True,cut=.073)
    q.box(.0,-.311,.427,4.08,.08,.061,p.orange)
    for i in range(-4,5):
        q.box(i*.432,-.29,.234,.372,.106,.25,p.weathered,cut=.046)
        for j in range(3):
            q.box(i*.432,-.352,.184+j*.049,.264,.049,.026,p.tire)
    for x in (-2.164,2.164):
        q.drum(x,-.149,1.699,.054,.054,3.292,p.graphite,12)
        for h in (.836,1.301,2.694,3.299):
            q.drum(x,-.149,h,.083,.083,.116,p.steel,12)
    for j in range(3):
        offset=.123*j
        q.beam((-2.18,-.149,3.317+offset),(2.18,-.149,3.317+offset),.069,p.steel,n=10)
    for x in (-1.711,1.711):
        q.beam((x,-.097,3.291),(x,-.87,3.291),.139,p.weathered)
    q.box(.0,-.831,3.218,3.803,.242,.139,p.tire,cut=.07)
    q.box(.0,-.831,3.129,3.604,.169,.061,p.white,cut=.051)

