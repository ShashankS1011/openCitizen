"""Inlaid stone, street screens and festival lines over the old terraces."""
from __future__ import annotations

import math

from .craft import lanterns, panel, rail, shade
from .plan import ALLEY, BASE, LAND, START, STREET_X, X

COURT=(X,735.,LAND)
UPPER=(-363.,778.,ALLEY)


def flagstones(p,x0,y0,x1,y1,stone,alternate=None,pitch=1.277):
    """A thin wearing course. The original terrace carries the pedestrian."""
    width=x1-x0
    n=max(1,round(width/pitch))
    h=(y1-y0)/max(1,round((y1-y0)/(pitch*.698)))
    for j in range(round((y1-y0)/h)):
        y=y0+(j+.5)*h
        shift=.5 if j%2 else .0
        for i in range(n+(j%2)):
            u=x0+width*max(.0,i-shift)/n
            v=x0+width*min(n,i+1.-shift)/n
            m=alternate if alternate is not None and (i*17+j*7)%23 in (4,11) else stone
            # Vary bevel widths in a repeating five-course bond.
            d=.011+.0012*((j*3+i*7)%5)
            p.box((u+v)*.5,y,.001,v-u-.019,h-.017,.018,m,cut=d)


def drain(p,x,y0,y1):
    """Slotted gutter with staggered service covers."""
    n=max(1,round((y1-y0)/1.631))
    for j in range(n):
        y=y0+(j+.5)*(y1-y0)/n
        d=(y1-y0)/n-.022
        p.box(x,y,.012,.242,d,.013,p.tire,cut=.019)
        for i in range(4):
            p.box(x+.06*(i-1.5),y,.02,.021,d-.022,.009,p.trim)
        for i in range(6):
            p.box(x,y+(i-2.5)*d/6.,.023,.253,.019,.007,p.steel if i==4 else p.slate)


def brass(p,points):
    """Patterns beneath the two race gates continue to the kitchen door."""
    for a,b in zip(points,points[1:]):
        x,y=a
        length=math.dist(a,b)
        heading=math.degrees(math.atan2(-(b[0]-x),b[1]-y))
        q=p.moved(x,y,.0,heading)
        q.box(.0,length*.5,.015,.104,length-.141,.011,p.bronze)
        for side in (-1.,1.):
            q.box(side*.082,length*.5,.018,.024,length-.143,.012,p.brass)
        count=max(1,round(length/1.491))
        for j in range(count):
            at=(j+.5)*length/count
            for side in (-1.,1.):
                q.beam((.133*side,at-.078,.026),(.0,at+.051,.026),.047,p.amber,.011)
            q.box(.0,at-.204,.025,.035,.141,.012,p.warm)
    for x,y in points:
        p.drum(x,y,.019,.16,.16,.014,p.bronze,12)
        p.ring(x,y,.025,.134,.134,.018,.013,p.warm,12)
        p.drum(x,y,.029,.049,.049,.011,p.amber,10)


def spandrel(p,width,h,colour,start,end):
    """A grommeted, shallow hanging canvas with ballast spars."""
    n=12
    for i in range(n):
        def knot(t,y):
            return ((t-.5)*width,y,h-.644*4.*t*(1.-t)+.144*(y-start))
        z=i/n
        g=(i+1)/n
        q=[knot(z,start),knot(g,start),knot(g,end),knot(z,end)]
        m=colour if i%4 else p.wine
        p.face(q,m)
        p.face([(x,y,h-.015)for x,y,h in q][::-1],m)
        for y in (start,end):
            p.beam(knot(z,y),knot(g,y),.037,p.timber,n=6)
        if not i%3:
            p.beam(knot(z,start),knot(z,end),.039,p.bronze,n=6)


def festival(p):
    """Awnings over the old level lane, attached to the shop and stair side."""
    for j,(x,y,a,b) in enumerate(((-367.73,731.47,4.396,3.29),(-369.861,737.123,4.88,4.779),
                                   (-370.52,743.317,5.017,6.113))):
        end=X-2.039
        q=p.moved((x+end)*.5,y)
        width=end-x
        # The shop end projects from the fascia. At Lantern House two
        # slender bronze masts support the line above the sill.
        for c,h in ((x,a),(end,b)):
            p.box(c,y,h*.5,.098,.111,h,p.bronze,True)
            p.box(c,y,.244,.194,.212,.481,p.graphite,True,cut=.033)
            p.drum(c,y,h+.022,.125,.125,.137,p.red,10)
        p.beam((x,y,a),(end,y,b),.043,p.tire,n=6)
        low=min(a,b)-.058
        if j:
            for c,h in ((x,a),(end,b)):
                p.beam((c,y-1.29,low),(c,y+1.337,low+.381),.094,p.timber,n=6)
                p.beam((c,y-1.291,low),(c,y,low-.927),.052,p.bronze)
                p.beam((c,y+1.33,low+.378),(c,y,low-.782),.052,p.bronze)
            spandrel(q,width,low,p.fabric if j%2 else p.indigo,-1.29,1.33)
            lanterns(q.moved(y=-1.29),width,low-.048,1.137,.627,j%2==1,j)
        else:
            lanterns(q,width,low,1.271,.192,True,j)
    # Shop blinds over the street level are deliberately unequal in depth.
    for i,(x,y,w,h) in enumerate(((-368.771,730.829,4.782,3.817),(-370.125,736.76,4.423,3.88),
                                  (-371.195,743.401,4.083,3.934))):
        q=p.moved(x,y,h,90.)
        for k in range(7):
            z=-.21+.096*math.sin(i+k*.747)
            q.box(w*(k-3)/7.,-.348,z,w/7.-.024,.041,.483,p.wine if i!=1 else p.indigo)
            q.box(w*(k-3)/7.,-.382,z-.129,w/7.-.051,.016,.029,p.linen)


def street(p):
    q=p.moved(z=LAND)
    # Follow the angled corner of the station plaza without overlaying
    # the existing rail ramp. The far court meets the older stone walk.
    for x0,y0,x1,y1,mat in ((-377.239,722.697,-374.92,727.27,p.slate),
                            (-374.92,722.697,-372.91,729.474,p.slate),
                            (-372.91,722.697,-368.466,746.833,p.deck),
                            (-368.466,722.697,-363.971,746.833,p.stone),
                            (-363.971,722.697,-358.721,746.833,p.deck),
                            (-358.721,728.197,-354.441,746.833,p.stone),
                            (-354.441,728.197,-345.527,746.833,p.deck),
                            (-345.527,728.197,-343.119,740.97,p.stone)):
        flagstones(q,x0,y0,x1,y1,mat,p.slate if mat!=p.slate else None)
    for x in (-368.432,-363.967,-357.36):
        drain(q,x,728.431,746.369)
    for x in (-368.194,-364.218):
        q.box(x,737.589,.012,.109,18.317,.008,p.bronze)
        for j in range(14):
            q.box(x,729.02+j*1.331,.02,.062,.119,.009,p.amber)
    brass(q,[(-377.189,723.809),(-369.835,723.98),(STREET_X,725.99),(X,726.396),(X,START-.203)])
    festival(q)
    # Service vestibules beneath the eastern galleries and public return signs.
    for x,y,a,title in ((-363.239,743.661,180.,"STATION"),(-363.198,735.19,180.,"EXIT")):
        panel(q.moved(x,y,2.256,a),1.096,.511,title,p.cyan)
        q.box(x,y,1.179,.076,.097,2.363,p.bronze,True)
    rail(q,(-363.428,751.272,.0),(-348.12,751.272,.0))


def gate(p):
    """The lane is recessed between two towers. Frame the old fascia."""
    q=p.moved(-355.628,781.53,ALLEY,-90.)
    for s in (-1.,1.):
        x=s*3.684
        q.box(x,.0,2.682,.346,.382,5.364,p.wood,True,cut=.064)
        q.box(x,.0,.497,.492,.521,.994,p.slate,True,cut=.073)
        q.box(x,.0,.951,.554,.572,.153,p.bronze,cut=.084)
        q.beam((x,.0,3.277),(x-s*1.326,.0,4.644),.189,p.red)
        q.beam((x,.0,3.86),(x,.956,4.773),.192,p.red)
        q.box(x,-.192,2.548,.093,.046,2.886,p.brass)
        q.box(x,-.226,2.603,.045,.027,2.679,p.amber)
        shade(q.moved(x-s*.46,-.112,3.329),.323,.919,p.warm)
        q.drum(x-s*.46,-.112,4.033,.022,.022,.407,p.trim)
    q.box(.0,.0,4.793,8.403,.813,.47,p.oxide,True,cut=.079)
    q.box(.0,-.072,4.611,8.736,1.11,.117,p.red,True)
    q.box(.0,.0,5.044,8.729,1.492,.252,p.bronze,True)
    for j in range(32):
        q.drum((j-15.5)*.263,-.483,5.119,.076,.156,.246,p.red,8)
    q.box(.0,.229,5.581,7.521,.581,.991,p.darkport)
    q.box(.0,.0,6.193,7.619,.711,.246,p.red,True)
    panel(q.moved(y=-.133,z=5.601),7.68,1.637,"NOODLE LANE",p.warm,p.red)
    panel(q.moved(y=-.36,z=4.341),4.969,.633,"SAFFRON KITCHEN",p.white,p.blue)
    panel(q.moved(y=.449,z=4.285,yaw=180.),4.572,.661,"BRIDGE TO STATION",p.warm)
    for j in range(8):
        x=(j-3.5)*.568
        q.box(x,.0,3.754,.533,.039,.653,p.wine if j%3!=1 else p.indigo)
        q.box(x,-.031,3.541,.478,.037,.036,p.orange)
        q.elevation(x,-.041,3.793).ring(.0,.0,.0,.14,.142,.022,.022,p.linen,12)


def upper(p):
    q=p.moved(z=ALLEY)
    for x0,x1,c in ((-373.682,-365.342,p.deck),(-365.342,-362.88,p.slate),
                    (-362.88,-359.161,p.stone),(-359.161,-355.057,p.deck)):
        start=770.061 if x1<=-365.342 else 775.183
        flagstones(q,x0,start,x1,786.721,c,p.slate if c==p.deck else None)
    for x in (-365.291,-359.1):
        drain(q,x,775.493,786.722)
    # From the top stair, follow the brass inlay into the serving lane.
    brass(q,[(X,BASE+.223),(X,781.53),(-355.246,781.53)])
    for i,(x,y) in enumerate(((-362.873,785.748),(-357.43,785.748),(-357.43,778.493))):
        q.drum(x,y,2.683,.094,.094,5.366,p.trim,10,True)
        q.drum(x,y,.336,.208,.208,.672,p.bronze,10,True)
        q.drum(x,y,5.397,.141,.141,.139,p.amber,10)
        if i:
            q.ring(x,y,5.27,.147,.147,.017,.109,p.red,10)
    lanterns(q.moved(-360.1515,785.748),5.443,5.232,1.071,.743)
    # Flanking lights leave the shop name visible from the stairs.
    q.beam((-357.43,778.493,5.21),(-357.43,785.748,5.21),.032,p.tire,n=6)
    for y in (778.944,779.589,784.563,785.225):
        shade(q.moved(-357.43,y,4.822),.181,.522,p.cyan,10)
        q.drum(-357.43,y,5.123,.014,.014,.211,p.bronze,8)
    gate(p)
    # Preserve the road steps on the west side and the existing lane
    # exit gap to the east. The pavilion has its own back wall.
    rail(q,(-374.576,768.641,.0),(-363.18,768.641,.0))
    rail(q,(-358.92,768.641,.0),(-355.319,768.641,.0))

