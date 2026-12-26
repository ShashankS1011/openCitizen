"""Capital apron, loading crane, waterside foundations and edge markers."""
from __future__ import annotations

import math

from .motifs import balustrade, pile
from .plan import APRON


def plate(p,points,z,mat):
    """A flat sheet with a free outline, 16 mm thick."""
    p.loft([[(x,y,z+h) for x,y in points] for h in (-.008,.008)],mat)


def wedge(p,r0,r1,a,b,z,mat,n=1):
    """A piece of a flat round between two angles."""
    for k in range(n):
        u,v=a+(b-a)*k/n,a+(b-a)*(k+1)/n
        plate(p,[(r*math.cos(w),r*math.sin(w)) for r,w in ((r0,u),(r1,u),(r1,v),(r0,v))],z,mat)


def field(p):
    """The landing deck: calm working plates, blast plates in the middle, one clear landing ring, supply trenches
    and bounded loading areas. Nothing here collides or stands up; the solid breakwater lies below."""
    for i in range(-5,6):
        for j in range(-10,11):
            x,y=i*9.84,j*9.589
            if (abs(i)==5 and abs(j)==10) or math.hypot(x,y)<17.:
                continue
            # One long strip along each edge is a tone lighter; three plates were replaced and are still new.
            mat=p.graphite if abs(i)>3 else p.slate if (i,j) in ((-2,7),(3,-4),(1,-8)) else p.deck
            p.box(x,y,.004,9.80,9.549,.016,mat,cut=.21)
    # Blast plates: two rounds of wedges with open joints, darkened by heat, held by a ring of tinted metal.
    for r0,r1,n,mat,m in ((3.,13.2,12,p.tire,3),(13.4,24.6,24,p.graphite,2)):
        for j in range(n):
            wedge(p,r0,r1,math.tau*j/n+.004,math.tau*(j+1)/n-.004,.022,mat,m)
    p.ring(.0,.0,.028,25.2,25.2,.62,.024,p.bronze,96)
    p.ring(.0,.0,.028,2.9,2.9,.42,.024,p.bronze,32)
    for w,d in ((2.2,.26),(.26,2.2)):
        p.box(.0,.0,.02,w,d,.024,p.wall)
    # The landing ring, open where the approach and the foot route cross it.
    for q in range(4):
        a=math.pi/2.*q+math.radians(9.)
        wedge(p,35.1,36.7,a,a+math.radians(72.),.032,p.wall,18)
        wedge(p,33.5,33.95,a,a+math.radians(72.),.032,p.orange,18)
    for j in range(24):
        a=math.tau*(j+.5)/24.
        q=p.moved(38.3*math.cos(a),38.3*math.sin(a),yaw=math.degrees(a))
        q.box(.0,.0,.026,.62,.30,.02,p.tire)
        q.box(.0,.0,.036,.34,.14,.016,p.warm)
    # From the sea to the ring: arrows that close up towards the landing place.
    for j in range(4):
        y,w=-88.+j*11.6,4.4-j*.6
        for side in (-1.,1.):
            p.beam((side*w,y,.036),(.0,y+w,.036),.9,p.wall,.016)
    for side in (-1.,1.):
        # Supply trench along the field, with lids, and a cross trench to the load balcony.
        x=side*29.52
        p.box(x,.0,.024,1.36,188.,.018,p.tire)
        for j in range(-19,20):
            p.box(x,j*4.82,.036,1.05,4.52,.012,p.trim)
        for j in (-6,-2,2,6):
            q=p.moved(x,j*14.46)
            q.box(.0,.0,.040,2.5,2.9,.018,p.tire,cut=.3)
            q.box(.0,.0,.050,1.7,2.1,.012,p.orange,cut=.2)
            q.box(.0,.0,.057,1.45,1.85,.010,p.graphite,cut=.16)
        p.box(side*41.6,78.,.024,22.8,1.1,.018,p.tire)
        for j in range(5):
            p.box(side*(32.2+j*4.6),78.,.036,4.3,.82,.012,p.trim)
        # Loading areas beside the ring: a thin frame with open corners; hatching where nobody may stand.
        for y0,y1 in ((-70.,-46.),(46.,70.)):
            for y in (y0,y1):
                p.box(side*36.,y,.030,7.4,.36,.016,p.wall)
            for u in (31.4,40.6):
                p.box(side*u,(y0+y1)/2.,.030,.36,18.,.016,p.wall)
        for j in range(8):
            y=-14.+j*4.
            p.beam((side*44.6,y,.034),(side*46.8,y+2.2,.034),.85,p.orange,.016)


def anchorage(p):
    """A 206 × 112 m breakwater. The 192 × 96 m protected area is inside."""
    p.taper(.0,.0,-2.167,112.,2.*APRON,8.2,[(.0,1.15),(.416,.181),(.903,.0),
            (1.462,.0),(1.693,.136),(2.167,.098)],p.slate,True)
    p.rim(.0,.0,-1.384,112.037,206.034,.423,8.242,.198,p.graphite,1)
    p.rim(.0,.0,-.969,112.062,206.062,.44,8.237,.126,p.orange,1)
    p.rim(.0,.0,-.552,111.93,205.92,.344,8.215,.068,p.cyan,1)
    support=p.moved(z=-1.91)
    for i in range(5):
        x=(i-2)*24.
        p.box(x,.0,-2.348,3.28,196.,1.45,p.graphite,cut=.434)
        for j in range(-4,5):
            y=22.*j
            pile(support,x,y,2.638,32.,True)
            p.box(x,y,-10.817,5.984,5.986,2.192,p.tire,cut=.858)
            if j!=4:
                p.beam((x,y,-9.698),(x,y+13.,-2.284),1.008,p.steel)
                p.beam((x,y+22.,-9.698),(x,y+9.,-2.284),1.008,p.graphite)
    for j in range(-4,5):
        y=22.*j
        p.box(.0,y,-2.236,108.,2.216,1.099,p.graphite,cut=.36)
        for side in (-1.,1.):
            p.beam((side*48.,y,-8.073),(side*55.475,y,-1.767),1.96,p.steel)
            p.box(side*55.492,y,-3.429,1.794,3.25,5.875,p.slate,cut=.343)
            for offset in (-1.,1.):
                p.box(side*56.412,y+offset*.894,-3.911,.42,.41,4.486,p.tire,cut=.101)
            p.box(side*56.487,y,-1.284,.216,2.776,.555,p.orange)
    field(p)
    for side in (-1.,1.):
        for j in range(-11,12):
            y=j*8.437
            p.box(side*42.613,y,.03,.42,8.437,.02,p.wall)
            p.box(side*44.036,y,.035,.228,1.071,.022,p.white)
            p.box(side*47.682,y,.025,.149,8.422,.017,p.steel)
            p.box(side*51.617,y,.023,1.328,7.952,.036,p.graphite)
            p.box(side*51.626,y,.041,.349,5.857,.013,p.amber if j%3 else p.cyan)
            if j%3==0:
                q=p.moved(side*54.571,y,.0)
                q.box(.0,.0,.356,.941,2.319,.706,p.slate,True,cut=.123)
                q.box(.0,.0,.719,.911,2.236,.075,p.steel,cut=.116)
                q.box(.0,.0,.786,.626,1.976,.128,p.orange,cut=.113)
                for v in (-.583,.583):
                    q.drum(.0,v,.874,.191,.191,.106,p.white,12)
        # Two load balconies. One receives a crane, the other a service
        # gantry. Neither overhangs the corresponding opposite pier.
        x=side*55.393
        balustrade(p,(x,-92.915,.0),(x,70.382,.0),industrial=True)
        balustrade(p,(x,85.623,.0),(x,92.915,.0),industrial=True)
        p.box(side*56.924,78.,-.813,3.422,15.519,1.62,p.slate,True,cut=.39)
        balustrade(p,(side*58.311,70.382,.0),(side*58.311,85.623,.0),industrial=True)
        for y in (70.382,85.623):
            balustrade(p,(x,y,.0),(side*58.311,y,.0),industrial=True)
            p.beam((side*54.641,y,-4.764),(side*58.201,y,-1.466),.683,p.steel)
        for j in range(12):
            p.box(side*(1.082+j*3.681),-97.674,.027,1.1,3.164,.022,p.wall)
            p.box(side*(1.082+j*3.681),-100.209,.032,1.874,.331,.023,p.cyan)
        # Marked foot route to/from the normal aft ramp.
        p.box(side*2.894,73.939,.026,.24,55.341,.014,p.wall)
        for j in range(13):
            p.box(side*3.267,98.561-j*4.095,.029,.183,1.794,.02,p.warm)
        for j in range(4):
            p.beam((side*1.112,52.314+j*9.28,.038),(.0,53.269+j*9.28,.038),.34,p.wall,.018)
        # Rear corner ladders and edge barriers keep a straight line to
        # each of the transfer readers. No poles intrude on the skybox.
        balustrade(p,(side*6.16,102.429,.0),(side*46.991,102.429,.0),industrial=True)
        balustrade(p,(side*47.11,102.36,.0),(side*55.387,93.061,.0),industrial=True)
        balustrade(p,(side*55.37,-93.069,.0),(side*48.47,-102.172,.0),industrial=True)
        p.box(side*23.96,-102.24,.024,47.892,.336,.019,p.orange)
        for j in range(6):
            y=99.36
            x=side*(10.+5.36*j)
            p.box(x,y,.283,4.72,1.278,.566,p.tire,True,cut=.244)
            p.box(x,y,.558,4.17,.976,.214,p.orange,True,cut=.112)
            p.box(x,y,.697,3.847,.562,.123,p.steel)
            p.box(x,y,.801,2.122,.261,.146,p.white)


def crane(p):
    """Folded maintenance boom. The hook sits outside the protected beam."""
    p.taper(.0,.0,.0,7.4,8.114,1.193,[(.0,.233),(.489,.0),(1.076,.0),(1.572,.427)],p.graphite,True,3)
    p.drum(.0,.0,1.774,2.944,2.944,.72,p.slate,24,True)
    p.drum(.0,.0,2.175,2.872,2.872,.218,p.orange,24)
    for j in range(18):
        q=p.moved(yaw=j*20.)
        q.drum(0.,2.661,2.32,.119,.119,.139,p.steel,6)
    p.box(.0,.0,3.334,3.482,4.326,2.144,p.slate,True,cut=.517)
    for x in (-1.231,1.231):
        for side in (-1.,1.):
            p.beam((x,side*1.846,4.237),(x*.73,side*.615,27.042),.649,p.orange,.707,True)
        for j in range(7):
            z=4.61+2.875*j
            s=(-1)**j
            p.beam((x*(1.-.034*j),s*(1.84-.155*j),z),
                   (x*(.966-.034*j),-s*(1.685-.155*j),z+2.875),.301,p.trim)
        p.box(x,-5.152,21.712,.72,26.271,.814,p.orange)
        p.box(x,-5.152,22.067,.801,25.653,.141,p.steel)
        p.beam((x,.0,27.045),(x,-17.927,22.148),.079,p.tire,n=8)
        p.beam((x,.0,27.013),(x,-10.33,22.083),.071,p.tire,n=8)
        p.beam((x,.0,27.015),(x,7.452,22.052),.084,p.tire,n=8)
        p.beam((x,-15.317,21.541),(x*.482,-15.32,10.218),.044,p.tire,n=6)
    for j in range(11):
        p.box(.0,-18.001+j*2.563,21.638,2.67,.262,.235,p.graphite)
    p.box(.0,.0,27.137,3.046,1.929,.612,p.graphite,cut=.19)
    for j in (-1.,1.):
        p.drum(j,.0,27.644,.213,.213,.47,p.beacon,12)
    p.box(.0,5.902,20.639,3.458,4.229,1.475,p.slate,cut=.482)
    p.box(.0,-15.317,9.936,2.585,1.733,1.237,p.orange,cut=.239)
    for x in (-.81,.81):
        p.drum(x,-15.317,9.192,.26,.26,.34,p.graphite,10)
    p.box(.0,-15.317,8.971,3.758,.564,.273,p.graphite,cut=.101)
    p.box(.0,-15.317,8.842,3.145,.462,.119,p.white)
    p.box(.0,1.844,18.631,4.161,6.441,2.562,p.cobalt,cut=.369)
    p.box(.0,-1.387,18.762,3.775,.272,1.296,p.black,cut=.125)
    p.box(.0,-1.539,19.512,3.579,.081,.149,p.white)
    p.box(.0,-1.531,17.927,3.474,.116,.222,p.orange)
    for z in (7.,13.,17.1):
        p.box(.0,.0,z,3.341,3.558,.347,p.graphite,cut=.216)
        p.box(.0,.0,z+.23,3.172,3.315,.135,p.orange)

