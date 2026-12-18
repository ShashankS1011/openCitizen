"""Docking structures and inhabited modules on the original V6 armature."""
from __future__ import annotations

import math

from ...sites.city_gen_v2.waterfront_mesh import oval


def apertures(p,x,y,z,count,rows,pitch_x,pitch_z):
    """Lit cabin openings, with staggered blinds and taller common rooms."""
    width = count*pitch_x
    height = rows*pitch_z
    p.elevation().box(x,z,-y,width,height,.34,p.black,cut=.346)
    for i in range(count):
        xx = x+(i+.5-count*.5)*pitch_x
        for j in range(rows):
            zz = z+(j+.5-rows*.5)*pitch_z
            span = pitch_x*.795
            h = pitch_z*.611
            if i in (0,count-1):
                h*=.88
                span*=.856
            p.box(xx,y-.168,zz,span,.177,h,p.darkport,cut=.052)
            p.box(xx,y-.257,zz-h*.487,span,.213,.04,p.steel)
            shade = (i*5+j*3+i*j*2)%13
            if shade not in (0,5,8,11):
                tint = p.lit if shade<9 else p.white
                p.box(xx,y-.267,zz-h*.039,span*.901,.038,h*(.404+.287*(shade%3)/2.),tint)
                if shade%3==1:
                    p.box(xx,y-.29,zz,span*.106,.069,h,p.black)
        if i%3==1:
            p.box(xx+pitch_x*.5,y-.294,z,.195,.191,height,p.graphite)
    for s in (-1.,1.):
        p.box(x,y-.15,z+s*height*.51,width+.27,.383,.178,p.trim)


def viewport(p,foundry):
    """Forty-metre approach lantern at the west hangar collar.
    Front faces -Y. An incoming ship has 34 m of clear width throughout.
    """
    trim = p.orange if foundry else p.cobalt
    shell = p.weathered if foundry else p.hull
    tint = p.amber if foundry else p.cyan
    for s in (-1.,1.):
        x = s*22.971
        p.taper(x,0.,-7.1,8.681,25.948,1.67,
                [(0.,1.231),(3.512,.196),(6.4,.273),(27.64,.13),(30.28,1.342)],p.slate,True)
        for y in (-9.,-2.69,3.62,9.8):
            p.taper(s*25.916,y,-4.136,5.276,5.754,.736,
                    [(.0,.594),(2.,.05),(23.04,.0),(25.855,.811)],shell)
            p.box(s*28.364,y,7.542,.78,4.57,12.059,p.graphite,cut=.299)
            for j in range(4):
                p.box(s*28.714,y,4.487+j*1.846,.323,3.341,.396,p.steel)
            for h in (.378,14.496):
                p.box(s*28.51,y,h,.406,3.682,.393,tint)
            p.box(s*18.688,y,7.945,.447,4.953,14.567,p.trim)
            p.box(s*18.462,y,8.027,.293,3.273,10.203,trim)
            for z in (2.911,13.23):
                p.box(s*18.437,y,z,.499,2.676,.256,tint)
        p.elevation(x,-12.87,7.367).box(0.,0.,.313,6.92,21.806,2.615,shell,cut=1.112,segments=2)
        p.elevation(x,-12.758,7.416).box(0.,0.,1.542,6.192,18.661,1.222,trim,cut=.852)
        p.elevation(x,-12.944,7.375).box(0.,0.,2.063,4.279,17.897,.871,p.black,cut=.614)
        p.text("01",x,-15.479,10.475,3.276,3.14,p.white)
        for j in range(5):
            y = -14.86
            for k in (-1.,1.):
                z = j*1.632-.073
                p.beam((x+k*1.642,y,z-.686),(x,y,z+.186),.339,tint,1.342)
        p.drum(x,0.,21.183,2.098,2.098,3.172,p.graphite,12)
        p.drum(x,0.,25.94,.308,.308,7.152,p.steel,10)
        p.drum(x,0.,29.604,.437,.437,.551,p.beacon,12)
    p.box(.0,-2.07,20.148,48.812,19.834,4.176,p.slate,True,cut=2.7)
    for s in (-1.,1.):
        p.beam((s*20.948,-10.41,14.313),(s*13.602,-10.41,20.661),1.883,p.trim,1.366,True)
        p.beam((s*19.82,-11.216,14.47),(s*14.244,-11.216,19.237),.414,tint)
    p.elevation().box(0.,21.535,11.476,40.187,8.021,2.481,shell,cut=1.661)
    p.elevation().box(0.,21.449,12.619,37.597,6.533,1.831,trim,cut=1.159)
    p.elevation().box(0.,21.547,13.704,35.638,5.674,.892,p.black,cut=.838)
    p.text("ANCHORAGE" if foundry else "HIGHPORT",0.,-14.215,21.634,28.91,3.77,p.warm if foundry else p.white)
    p.box(.0,-13.906,18.982,28.872,.517,.283,tint)
    p.taper(.0,0.,21.25,35.36,17.795,2.53,
            [(.0,1.83),(4.46,.0),(7.938,.0),(8.67,.833)],shell,True)
    apertures(p,0.,-8.934,27.314,18,1,1.547,2.843)
    for i in range(3):
        p.box((i-1)*9.91,1.36,30.419,8.131,11.112,1.836,p.trim,cut=1.063)
        p.box((i-1)*9.91,1.36,31.176,7.261,9.841,1.317,trim,cut=1.126)
    # The lower deck is beneath the original surface and approach lane.
    p.taper(0.,-.31,-9.184,49.721,26.597,2.424,
            [(.0,2.131),(4.5,.0),(7.131,.1)],p.graphite,True)
    p.elevation().box(.0,-5.573,13.243,39.592,5.927,1.63,shell,cut=.825)
    p.elevation().box(.0,-5.604,14.211,36.331,4.417,.858,p.black,cut=.706)
    p.text("BRANNOCH   REFINERY" if foundry else "ARDEN   ORBITAL",0.,-14.682,-5.679,28.147,2.261,tint)
    for s in (-1.,1.):
        y = -25.
        p.beam((s*21.243,y,-.597),(s*21.243,-7.812,-.597),1.227,trim)
        for k in range(6):
            u = y+k*2.634
            p.box(s*21.243,u,.174,1.154,1.599,.499,shell)
            p.box(s*21.243,u,.431,.75,1.027,.183,tint)


def lodging(p):
    """Three passenger decks on paired hardpoints. One service side,
    one observation side. Cabins step back to meet the ring's curvature.
    """
    p.taper(0.,0.,-3.83,44.376,21.244,2.921,
            [(0.,2.096),(2.347,1.004),(4.197,.09),(10.114,.0),(12.176,.935),
             (12.376,2.108),(15.245,2.111),(17.821,3.919)],p.slate,True,3)
    p.rim(.0,.0,-.277,44.517,21.474,.691,2.912,.715,p.hull,3)
    p.rim(.0,.0,6.32,44.298,21.139,.552,2.872,.503,p.wood,3)
    p.rim(.0,.0,8.363,43.104,19.963,.642,2.791,.379,p.hull,3)
    for s in (-1.,1.):
        q = p.moved(yaw=180. if s>0 else 0.)
        apertures(q,0.,-10.481,3.263,24,2,1.513,2.541)
        apertures(q,0.,-8.491,10.158,18,1,1.837,2.451)
        q.box(.0,-10.859,.729,37.118,.512,.251,p.cobalt)
        for j in range(4):
            x=(j-1.5)*9.431
            q.box(x,-10.278,6.472,8.787,2.614,.82,p.hull,cut=.37)
            q.box(x,-11.538,6.348,8.174,.119,.192,p.cyan if j%2 else p.warm)
            q.taper(x,-8.912,7.152,8.978,3.481,.439,
                    [(0.,.0),(1.606,.842)],p.steel)
            for xx in (-4.416,4.416):
                q.beam((x+xx,-11.118,.613),(x+xx,-11.118,6.236),.432,p.graphite,.552)
                q.beam((x+xx,-11.157,6.614),(x+xx,-9.026,8.594),.457,p.steel)
        q = p.moved(x=s*21.894,yaw=s*90.)
        q.elevation().box(.0,3.473,.133,14.428,7.079,2.331,p.hull,cut=.631)
        q.elevation().box(.0,3.386,1.353,13.56,6.175,1.226,p.graphite,cut=.474)
        for j in range(10):
            q.box((j-4.5)*1.283,-2.082,3.116,.982,.661,4.216,p.steel)
            q.box((j-4.5)*1.283,-2.33,3.874,.697,.216,.314,p.warm)
        for i in range(2):
            x=s*(5.91+10.137*i)
            p.box(x,0.,13.922,8.782,13.114,1.352,p.hull,cut=.623)
            p.box(x,.0,14.597,8.211,10.616,.826,p.trim,cut=.617)
            p.box(x,.0,15.012,6.461,9.182,.488,p.black,cut=.45)
            for j in range(7):
                p.box(x+(j-3)*.825,.0,15.245,.401,8.832,.379,p.steel)
    # Two lines of expansion joints.
    for x in (-14.268,-4.671,4.671,14.268):
        p.box(x,0.,-3.381,4.361,16.7,3.156,p.trim,cut=.714)
        p.box(x,.0,-4.041,2.772,15.008,2.264,p.cobalt,cut=.312)
    p.drum(0.,0.,15.018,3.074,3.074,2.936,p.hull,20)
    p.ring(0.,0.,16.286,3.139,3.139,.442,.319,p.cyan,20)


def hotel(p):
    """A stepped belt fitted round the split blade of the Highport spire."""
    # Radius 25 m at the centre remains clear for the existing vertical core.
    def band(sections,slot,solid=False):
        p.loft([oval(.0,.0,z,r,r,36,math.radians(5.)) for z,r in sections],slot,solid)
    band([(-2.,26.21),(.0,31.391),(2.25,36.217),(3.628,37.914),
          (18.649,37.914),(22.11,31.122),(24.861,30.712)],p.graphite,True)
    p.ring(.0,.0,.0,32.289,32.289,1.494,1.624,p.steel,36)
    p.ring(.0,.0,2.483,37.181,37.181,1.191,.293,p.amber,36)
    p.ring(.0,.0,3.776,38.471,38.471,1.721,1.574,p.hull,36)
    p.ring(.0,.0,18.316,38.673,38.673,1.704,1.247,p.hull,36)
    p.ring(.0,.0,19.13,37.629,37.629,1.798,.421,p.warm,36)
    p.ring(.0,.0,24.273,31.928,31.928,1.561,.614,p.trim,36)
    for i in range(18):
        q=p.moved(yaw=i*20.)
        apertures(q,.0,-37.914,10.927,6,3,1.914,3.932)
        q.box(.0,-37.743,7.083,12.53,1.288,.626,p.steel,cut=.198)
        q.box(.0,-37.743,11.048,12.53,1.288,.593,p.bronze,cut=.198)
        q.box(.0,-37.743,15.054,12.53,1.288,.567,p.steel,cut=.198)
        if i%3:
            q.box(0.,-33.172,21.421,11.241,4.227,1.652,p.trim,cut=.395)
            q.box(0.,-32.497,22.438,9.497,3.224,1.191,p.hull,cut=.636)
        else:
            q.taper(.0,-38.482,2.993,9.465,7.341,1.163,
                    [(0.,2.141),(3.04,.523),(13.471,.414),(19.436,1.954)],p.cobalt)
            q.elevation().box(.0,11.087,41.376,6.179,11.79,1.612,p.steel,cut=.916)
            for j in range(4):
                q.box((j-1.5)*1.339,-42.334,11.627,.673,.713,9.34,p.hull)
            q.box(0.,-42.575,9.433,6.177,.529,1.735,p.graphite)
            q.box(0.,-42.849,9.538,5.912,.238,.357,p.cyan)
            q.beam((0.,-39.911,21.721),(0.,-21.892,30.941),2.071,p.slate)
            q.beam((0.,-39.911,1.384),(0.,-21.892,-7.341),1.972,p.slate)
        v = p.moved(yaw=i*20.+10.)
        v.box(.0,-38.121,11.241,.729,1.764,14.494,p.hull)
        v.box(.0,-38.964,11.833,.279,.281,9.614,p.cobalt)


def bracket(p):
    """Forty-eight metres of load path beneath the moving shuttle."""
    for s in (-1.,1.):
        u = s*4.793
        v = s*2.862
        p.beam((-24.,u,.0),(24.,u,.0),.941,p.slate,solid=True)
        p.beam((-24.,v,-6.423),(24.,v,-6.423),1.143,p.hull,solid=True)
        p.beam((-24.,v,-7.012),(24.,v,-7.012),.238,p.orange)
        p.beam((-24.,s*1.589,-4.856),(24.,s*1.589,-4.856),1.067,p.steel,n=10)
        for i in range(8):
            x = -24.+i*6.
            p.beam((x,u,-.164),(x,v,-6.398),.619,p.trim)
            if i%2:
                p.beam((x+6.,u,-.312),(x,v,-6.317),.417,p.graphite)
            else:
                p.beam((x,u,-.312),(x+6.,v,-6.317),.417,p.graphite)
            p.box(x,u,.0,1.381,1.488,1.591,p.hull,cut=.247)
            p.box(x,u+s*.769,.0,.782,.143,.198,p.cyan)
        for x in (-15.,-3.,9.,21.):
            p.box(x,s*1.448,-4.387,.372,2.321,4.623,p.trim)
    for x in (-23.748,-12.,0.,12.):
        p.beam((x,-2.762,-6.105),(x,2.762,-6.105),.978,p.slate)
        p.box(x,.0,-3.117,.683,4.921,3.77,p.cobalt)
    p.box(.0,.0,-6.585,48.,4.949,.518,p.slate)
    for j in range(6):
        p.box((j-2.5)*8.,.0,-6.944,7.669,4.574,.309,p.trim,cut=.48)
        p.box((j-2.5)*8.,.0,-7.202,6.491,1.991,.281,p.graphite,cut=.336)

