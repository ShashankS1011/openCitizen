"""The vessels of the tide and the transit of a distant moon."""
from __future__ import annotations
from math import cos, sin, radians, pi, sqrt, hypot
from .sculpt import (STONE, VEIN, SALT, NIGHT, SEA, BRONZE, EDGE, ENAMEL, LAMP,
                     slab, arc, pin, chase, cast, select, points, cubic, oval)


def sun(m):
    x, y = -1.336, 2.879
    # Broken brass rays disappear successively into the stone apse.
    for i in range(29):
        a = i*360./29.
        u, v = cos(radians(a)), sin(radians(a))
        along = u*x+v*(y-2.01)
        length = min(4.47, -along+sqrt(along**2+4.75**2-x*x-(y-2.01)**2))
        read = length*(.95 if i%3 else 1.)
        q=m.moved(x,y,yaw=a-90.)
        width=.048 if i%3 else .091
        chase(q,[(0.,2.047),(0.,read)],[width*2.6,width*.53],.112,
              .18 if i%3 else .188,EDGE if i%3 else BRONZE,.009)
    pin(m,x,y,2.193,.096,.219,BRONZE,72,.048)
    chase(m,arc(x,y,2.278),.043,.116,.213,EDGE,.011)
    pin(m,x,y,2.065,.191,.248,EDGE,72,.036)
    pin(m,x,y,1.935,.228,.299,BRONZE,72,.047)
    # Hammered radial panels and a very shallow central boss.
    for j in range(23):
        p=arc(x,y,1.32,360.*j/23.+.481,360.*(j+1)/23.-.481,5)
        chase(m,p,1.071,.283,.311+(j%4)*.003,EDGE,.015)
    pin(m,x,y,.759,.256,.334,EDGE,40,.061)
    pin(m,x,y,.624,.314,.349,BRONZE,40,.025)
    m.loft([oval(x,y,h,w,w,32) for w,h in ((.536,.318),(.536,.351),(.45,.37),(.28,.385),(.103,.391))],EDGE)


def horizon(m):
    # Overlapping granite headlands behind the two sails, each split
    # into cut facets along a surveyed ridge line.
    land=[(-4.957, .52),(-4.031,.901),(-3.42,1.027),(-2.33,.531),(-1.58,.846),
          (-.64,.574),(.148,.653),(1.952,.817),(2.813,1.775),
          (3.075,1.709),(3.778,2.162),(4.083,1.867),(4.951,1.48)]
    back=.194
    for j,(a,b) in enumerate(zip(land,land[1:])):
        cast(m,[(a[0],-1.004),(b[0],-1.004)],[a,b],back,.385+.004*(j%4),SALT if j%2 else STONE)
    chase(m,land,.052,.364,.409,VEIN,.009)
    secondary=[(-4.937,-.677),(-4.63,-.529),(-4.262,-.296),(-3.862,-.343),(-3.3,-.061),
               (-2.67,-.47),(-1.99,-.62),(-1.25,-.235),(-.203,-.297),(.243,-.401),
               (1.86,-.556),(2.705,-.613),(3.377,-.102),(3.89,.003),(4.939,.613)]
    cast(m,[(x,-1.243)for x,y in secondary], secondary,.097,.425,SEA)
    chase(m,secondary,.059,.405,.44,BRONZE,.01)
    for k in range(7):
        y=-1.41-.271*k
        slab(m,.0,y,9.88,.182,.074,.192,SEA if k%2 else NIGHT)
        slab(m,.0,y+.081,9.85,.043,.158,.218,EDGE if k==3 else BRONZE)


def sails(m):
    # Two deeply cambered sails, one close-hauled and one flying loose.
    # Trace each edge independently so the ridge turns in the stone.
    chase(m,[(.25,-2.685),(.25,5.646)],[.193,.102],.089,.579,BRONZE,.026)
    pin(m,.25,5.597,.13,.51,.604,EDGE,16,.021)
    cast(m,[(.253,5.314),(1.771,5.381)],[(.253,5.552),(1.771,5.412)],
         .334,.541,EDGE,.044)
    chase(m,[(.184,4.936),(-3.862,-2.103)],.036,.087,.428,EDGE,.01)
    chase(m,[(.388,4.968),(4.239,-1.746)],.031,.085,.416,EDGE,.009)
    bow=cubic((-3.911,-1.926),(-3.152,.419),(-1.248,3.136),(.052,5.084),28)
    clew=cubic((.024,-1.448),(-.983,.893),(-.608,3.272),(.124,5.117),28)
    cast(m, bow, clew, .136,.452,VEIN,.158)
    chase(m,bow,.069,.421,.495,EDGE,.01)
    chase(m,clew,.073,.417,.491,BRONZE,.01)
    chase(m,[bow[0],clew[0]],.093,.181,.617,BRONZE,.016)
    stay=cubic((.59,-1.398),(1.863,1.201),(1.142,3.119),(.516,4.447),28)
    edge=cubic((4.127,-1.94),(3.664,.569),(1.937,3.232),(.58,4.485),28)
    cast(m,stay,edge,.143,.449,STONE,.193)
    chase(m,stay,.081,.427,.477,EDGE,.017)
    chase(m,edge,.103,.421,.491,BRONZE,.019)
    chase(m,[stay[0],edge[0]],.098,.18,.649,EDGE,.018)
    # Two bronze inset seams run down the sheltered side of the fabric.
    for side,(a,b) in enumerate(((bow,clew),(edge,stay))):
        t=.125
        path=[(p[0]*(1-t)+q[0]*t,p[1]*(1-t)+q[1]*t)for p,q in zip(a[:-7],b[:-7])]
        chase(m,path,.043,.444,.539 if not side else .556,BRONZE,.009)
    # Riveted prow and tapering plank courses.
    low=cubic((-4.096,-2.15),(-2.297,-3.778),(2.41,-3.668),(4.366,-1.896),24)
    upper=cubic((-4.096,-2.042),(-1.924,-2.692),(2.608,-2.447),(4.366,-1.79),24)
    cast(m,low,upper,.079,.493,BRONZE,.107)
    chase(m,upper,.15,.415,.62,EDGE,.026)
    for j in (5,8,11,14,17,20):
        x,y=(.43*u+.57*v for u,v in zip(low[j],upper[j]))
        pin(m,x,y,.079,.523,.625,EDGE,14,.023)
        pin(m,x,y,.036,.607,.632,NIGHT,12)


def tide(m):
    sun(m)
    horizon(m)
    sails(m)
    # Four offset rollers. A pale lip follows each crest and then
    # disappears into the alternating green ceramic troughs.
    layers=[(-3.389,.332,.77),(-3.997,.194,1.08),(-4.723,.354,1.51),(-5.317,.176,1.038)]
    for j,(y,h,freq) in enumerate(layers):
        xs=points(-4.891,4.891,44)
        top=[(x,y+h*sin(x*freq+j*1.92)+.132*cos(x*1.696-.718)) for x in xs]
        bottom=[(x,v-.362-.117*cos(x*.99-j*2.03)) for x,v in top]
        bottom=[(x,max(v,-5.743))for x,v in bottom]
        d=.481-.073*j
        cast(m,bottom,top,.066,d,SEA if j%2 else ENAMEL,.051)
        chase(m,top,.094,.239,d+.043,VEIN if j%2==0 else EDGE,.02)
        chase(m,bottom,.045,.114,d+.011,BRONZE,.009)
    for x,y,size,tilt in ((3.077,4.404,.892,9.),(3.882,3.538,.793,-7.),(3.549,2.762,.617,-17.)):
        q=m.moved(x=x,y=y,yaw=tilt)
        for path in (cubic((-.445,.549),(-.239,.472),(-.111,.262),(.0,.0),9),
                     cubic((.0,.0),(.207,.308),(.594,.419),(.941,.472),9)):
            line=[(u*size,v*size) for u,v in path]
            width=[.023+size*.062*sin(n*pi/11.)for n in range(len(line))]
            chase(q,line,width,.083,.246,VEIN)


def orbit(m,x,y,r,stretch,angle,d):
    # The diagonal bronze axes divide the map into seasons.
    q=m.moved(x,y,yaw=angle)
    for u in (-1.,1.):
        chase(q,[(u*r,.0),(u*(r+.416),.0)],[.204,.117],.182,d-.024,BRONZE,.018)
        pin(q,u*(r+.357),.0,.184,.195,d,EDGE,20,.028)
        pin(q,u*(r+.357),.0,.092,d-.043,d+.039,ENAMEL,20,.012)
    chase(m,arc(x,y,r,0,360,92,stretch,angle),.154,.124,d,BRONZE,.022)
    chase(m,arc(x,y,r,0,360,92,stretch,angle),.048,d-.033,d+.018,EDGE,.012)


def sphere(p,x,y):
    # Twelve latitude cuts give a gently turning, hand-faceted body.
    r=1.851
    def radius(t):
        return r*cos(radians(t))
    def height(t):
        return .451+.201*sin(radians(t))
    rows=[oval(x,y,height(t),radius(t),radius(t),64)for t in points(.0,84.,11)]
    p.loft(rows,VEIN)
    chase(p,arc(x,y,1.926,n=88),.146,.214,.483,BRONZE,.024)
    # Longitudes and two tropics hug the curved dome. The strips run
    # through the ceramic skin into solid stone on their inner side.
    q=p.moved(x,y,yaw=-19.)
    def seam(a,b):
        sections=[]
        for t in points(-1.,1.,32):
            u,v=a(t),b(t)
            z=.451+.201*sqrt(max(.0,1.-u*u-v*v))
            sections.append((r*u,r*v,z))
        strips=[]
        for j,(u,v,z) in enumerate(sections):
            last=sections[max(0,j-1)]
            nxt=sections[min(len(sections)-1,j+1)]
            du,dv=nxt[0]-last[0],nxt[1]-last[1]
            length=hypot(du,dv)
            strips.append([(u-dv*w/length,v+du*w/length,z+d)
                           for w,d in ((-.022,-.031),(.022,-.031),(.022,.013),
                                       (.013,.022),(-.013,.022),(-.022,.013))])
        q.loft(strips,BRONZE)
    for d in (-.546,.0,.546):
        near=sqrt(1.-d*d)
        seam(lambda t: t*near*.979,lambda t:d)
    for a in (-.697,.0,.697):
        seam(lambda t:a*sqrt(1.-(.979*t)**2),lambda t:t*.979)
    # The foreground band passes the globe on the near side.
    trace=arc(x,y,3.593,197.,340.,72,.342,24.)
    chase(p,trace,.211,.406,.716,BRONZE,.039)
    chase(p,trace,.069,.692,.728,EDGE,.017)


def meridian(m):
    # The observation wheel is supported by a flight of stepped
    # stone shoulders with a small enameled pivot at the meridian.
    for k in range(-5,6):
        height=2.433-abs(k)*.265
        x=k*.786
        slab(m,x,-5.642+height*.5,.733,height,.041,.204,STONE,.037)
        slab(m,x,-5.59+height*.5,.262,height-.247,.165,.233,BRONZE,.023)
        slab(m,x,-5.631+height*.5,.084,height-.489,.209,.254,NIGHT,.013)
    for s in (-1.,1.):
        q=m.moved(side=s)
        arm=cubic((.497,-3.71),(2.014,-3.401),(3.433,-2.743),(4.598,-.64),24)
        fixed=cubic((.462,-4.726),(2.083,-4.18),(4.048,-2.884),(4.707,-.677),24)
        cast(q,fixed,arm,.033,.292,STONE,.123)
        chase(q,arm,.132,.265,.419,EDGE,.024)
        chase(q,fixed,.081,.254,.349,BRONZE,.018)
        for j in (5,10,15,20):
            base,height=((a+b)*.5 for a,b in zip(arm[j],fixed[j]))
            pin(q,base,height,.081,.236,.424,BRONZE,14,.021)
    slab(m,0.,-3.413,.331,4.633,.076,.326,BRONZE,.033)
    for j in range(3):
        slab(m,.0,-5.557+.264*j,3.013-.48*j,.227,.201,.401+.044*j,
             VEIN if j!=1 else EDGE,.043)
    pin(m,0.,-3.534,.775,.112,.477,BRONZE,48,.041)
    pin(m,0.,-3.534,.577,.423,.514,NIGHT,40,.026)
    select(m,0.,-3.534,0.,.539,.498,.076,EDGE)
    pin(m,0.,-3.534,.066,.562,.589,LAMP,12)


def sky(m):
    x,y=.0,1.333
    # Celestial coordinates and the rim of the instrument.
    for r,width,z,mat in ((4.464,.149,.211,BRONZE),(4.381,.065,.239,EDGE),
                           (3.978,.098,.216,EDGE),(3.865,.032,.186,STONE),
                           (3.527,.025,.164,BRONZE),(2.733,.027,.171,VEIN)):
        chase(m,arc(x,y,r,n=96),width,.078,z,mat,.009)
    for i in range(72):
        q=m.moved(x,y,yaw=5.*i)
        h=(.146,.222,.339)[2 if i%6==0 else 1 if i%3==0 else 0]
        slab(q,.0,4.069+h*.5,.041 if i%6 else .133,h,.061,.242 if i%6 else .265,
             VEIN if i%6 else EDGE,.0 if i%6 else .015)
    for a in (18.,78.,138.,198.,258.,318.):
        chase(m,arc(x,y,3.078,a-11,a+11,12),.052,.12,.199,EDGE,.009)
    # Raised facets of the sky map. Avoid a flat field behind the rings.
    for j in range(14):
        a=360.*j/14.
        chase(m,arc(x,y,2.859,a+.588,a+23.687,9),1.118,.083,.168,NIGHT if j%2 else SEA,.014)
    meridian(m)
    orbit(m, x,y,3.833,.376,65.,.357)
    orbit(m, x,y,3.593,.342,24.,.415)
    orbit(m, x,y,3.636,.519,131.,.398)
    sphere(m,x,y)
    # The satellite and its small scale marks make the tilt legible
    # beside the great central astrolabe without repeating its silhouette.
    for u,v,r in ((-3.853,-.605,.469),(3.223,3.53,.453),(-1.648,5.417,.201)):
        pin(m,u,v,r,.077,.381,BRONZE,36,.029)
        pin(m,u,v,.76*r,.345,.414,ENAMEL,28,.023)
        pin(m,u,v,.49*r,.379,.441,VEIN,24,.021)
    for j,(u,v,w) in enumerate(((-2.73,5.299,.422),(2.071,5.513,.287),
                (4.376,-1.1,.401),(-4.25,-1.566,.192),(-3.639,3.886,.341),(.935,6.115,.217))):
        select(m,u,v,22.5*j,w,.102,.174,VEIN)
