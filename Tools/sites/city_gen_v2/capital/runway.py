"""Capital apron, loading crane, waterside foundations and edge markers."""
from __future__ import annotations

import math

from .motifs import balustrade, pile
from .plan import APRON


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
    # Each large plate has a gasket and recessed service plates. Nothing
    # collidable is raised within the declared landing volume.
    for i in range(-5,6):
        for j in range(-10,11):
            x=i*9.84
            y=j*9.589
            if abs(i)==5 and abs(j)==10:
                continue
            mat=p.deck if (13*i+27*j)%11 in (2,3,6) else p.armour
            p.box(x,y,.004,9.798,9.54,.016,mat,cut=.372)
            for side in (-1,1):
                q=p.moved(x+side*4.306,y-3.863,.016)
                q.box(.0,.0,.0,.547,1.176,.014,p.graphite,cut=.134)
                q.box(.0,.0,.009,.469,1.075,.008,p.steel,cut=.104)
                for k in (-1,0,1):
                    q.box(.0,k*.27,.015,.315,.105,.007,p.slate)
            if abs(i)<3 and not j%3:
                p.box(x,y+4.177,.017,5.381,.148,.011,p.steel)
    # Inset compass, centre plumb and a graduated line either side.
    for r,w,tint in ((8.5,.181,p.orange),(18.08,.294,p.hull),(18.921,.193,p.orange),
                     (36.,.592,p.hull),(37.391,.238,p.orange)):
        p.ring(.0,.0,.019,r,r,w,.015,tint,112)
    for j in range(36):
        q=p.moved(yaw=j*10.)
        q.box(.0,34.22,.044,.41 if j%3==0 else .174,2.344 if j%3==0 else .903,.014,p.hull)
        q.box(.0,38.234,.048,2.45,.334,.019,p.warm if j%3==0 else p.slate)
    p.box(.0,.0,.023,6.044,1.221,.012,p.hull)
    for side in (-1.,1.):
        for j in range(-11,12):
            y=j*8.437
            p.box(side*42.613,y,.03,.221,8.355,.02,p.hull)
            p.box(side*43.152,y,.034,.419,5.577,.026,p.orange)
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
            p.box(side*(1.082+j*3.681),-97.674,.027,1.922,3.164,.022,p.hull)
            p.box(side*(1.082+j*3.681),-100.209,.032,1.874,.331,.023,p.cyan)
        # Marked foot route to/from the normal aft ramp.
        p.box(side*2.894,73.939,.019,.16,55.341,.011,p.hull)
        for j in range(13):
            p.box(side*3.267,98.561-j*4.095,.029,.183,1.794,.02,p.warm)
        for j in range(4):
            p.beam((side*1.112,52.314+j*9.28,.038),(.0,53.269+j*9.28,.038),.209,p.hull,.018)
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
        for j in range(11):
            d=side*(15.879+j*6.691)
            p.box(.0,d,.033,.489,3.13,.014,p.hull)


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

