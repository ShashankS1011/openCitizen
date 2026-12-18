"""Six neighbouring waterfront lots. Existing pose, support footprint and skyway."""
from __future__ import annotations

import math

from .. import skyline
from ..capital.motifs import corner, navigation, sign
from ..waterfront_mesh import oval

LOTS={129:"exchange",130:"rise",59:"regent",85:"aventine",69:"ribbon",110:"harp"}
NAMES=dict(exchange="THE EXCHANGE",rise="SUNRISE",regent="REGENT HOTEL",
           aventine="AVENTINE",ribbon="THE RIBBON",harp="HARP HALL")


def part(name):
    return "wg01_"+name


def stem(p,x,y,z,h):
    p.drum(x,y,z+h*.479,.317,.317,h*.963,p.steel,8,True)
    for i in range(7):
        a=1.-i*.112
        p.drum(x,y,z+i*h*.105,a,a,1.071,p.bronze if i%2 else p.sand,12)
    p.drum(x,y,z+.963*h,.319,.319,.771,p.beacon,12)


def band(p,x,y,z,rx,ry,rz):
    """A faceted copper dome with a lantern rather than a flat mechanical roof."""
    def section(t):
        a=math.pi*.48*t
        return oval(x,y,z+rz*math.sin(a),rx*math.cos(a),ry*math.cos(a),32)
    for k in range(9):
        a,b=section(k/9.),section((k+1)/9.)
        p.band(a,b,p.fabric if k<8 else p.brass,True)
        for i,(u,v) in enumerate(zip(a,b)):
            if i%2==0:
                p.beam(u,v,.172 if i%4 else .273,p.bronze,.192)
            if k%2==0:
                p.beam(a[i-1],u,.096,p.brass)
    p.drum(x,y,z+rz-.145,1.192,1.192,1.073,p.sand,16)
    p.drum(x,y,z+rz+.549,.851,.851,.622,p.lit,16)
    p.drum(x,y,z+rz+.918,1.011,1.011,.244,p.bronze,16)


def facade(p,z,count,fn,kind="capsule",seed=133,period=5,ledge=.46,fins=0,height=3.866,light=False):
    # Reuse the city's recessed transoms as a local bay grammar, with the
    # new facades' brighter spandrels and materials specific to this block.
    q=p.moved()
    q.dark=p.darkport
    q.ink=p.cobalt if light else p.graphite
    q.window=p.lit
    q.titanium=p.trim
    return skyline.stack(q,z,count,fn,kind,p.wall if light else p.sand,p.steel if light else p.bronze,
                          seed,height=height,ledge=ledge,period=period,fins=fins)


def gallery(p,name):
    wide=name=="harp"
    w,d=(64.818,51.413) if wide else (42.439,45.814)
    label=NAMES[name]
    light=name in ("rise","aventine","harp")
    primary=p.hull if light else p.sand
    metal=p.steel if light else p.bronze
    shade=p.cobalt if light else p.fabric
    # Deep downstand, recessed 5.8 m shaded gallery at pavement level.
    # Keep its foundation above the subway crossing on the Exchange lot.
    p.box(.0,.0,-2.382,w-2.193,d-2.196,5.131,p.slate,True,cut=2.137,segments=3)
    p.box(.0,.0,3.413,w-12.4,d-12.4,6.801,p.darkport,True,cut=1.83,segments=4)
    for j in range(4):
        a,b=(w,d) if j%2==0 else (d,w)
        q=p.moved(yaw=90.*j).moved(y=-b*.5)
        for i in range(7 if a<54. else 9):
            n=6 if a<54. else 8
            x=(i-n*.5)*(a-3.756)/n
            if i*2==n:
                continue
            corner(q,x,1.519,.127,6.555,.998)
            q.beam((x,1.519,5.144),(x,2.472,6.659),.261,p.steel)
            q.box(x,1.471,5.551,1.312,1.413,.258,metal,cut=.143)
            q.box(x,1.471,5.701,1.319,1.422,.053,p.warm,cut=.148)
        for direction in (-1.,1.):
            for i in range(4 if a<54. else 7):
                x=direction*(4.181+i*2.671)
                q.box(x,6.042,3.316,2.532,.376,5.788,metal)
                q.box(x,5.798,3.326,2.367,.187,5.416,p.cobalt if (i*3+j)%4 else p.graphite)
                q.box(x,5.672,1.081,2.374,.127,.299,p.timber)
                q.box(x,5.662,4.613,2.374,.134,.104,p.lit if (i+j)%3 else p.steel)
                q.box(x-1.181,5.732,3.397,.071,.285,5.629,primary)
                if i%2==1:
                    for r in range(5):
                        q.box(x+.813*direction,5.553,1.677+r*.637,.251,.311,.247,p.warm if r==4 else p.steel)
            q.box(direction*1.357,5.931,2.42,2.621,.606,4.757,shade,True)
            q.box(direction*.34,5.575,2.183,.128,.126,1.731,p.brass)
            q.box(direction*1.593,5.596,3.467,1.822,.071,1.618,p.darkport)
            q.box(direction*2.771,5.659,2.347,.213,.598,4.472,primary)
        q.box(.0,3.207,4.957,8.392,5.989,.363,metal,True,cut=.734,segments=3)
        q.box(.0,3.228,4.742,8.237,5.67,.076,p.timber)
        q.box(.0,3.229,4.692,7.996,.394,.052,p.warm)
        sign(q.moved(y=.143,z=5.082),label,8.84,1.267,shade)
        # Inlaid light bays and waiting benches line the arcade.
        for side in (-1.,1.):
            for i in range(2):
                x=side*(6.889+i*5.421)
                q.box(x,4.789,.382,3.627,.941,.561,p.stone,True,cut=.174,segments=3)
                for k in range(5):
                    q.box(x,4.793+(k-2)*.171,.689,3.494,.154,.065,p.timber,cut=.062)
                q.box(x,3.571,6.37,4.891,.131,.136,p.warm)
    p.box(.0,.0,6.849,w,d,.862,primary,True,cut=1.31,segments=4)
    for z,h in ((6.454,.223),(7.226,.161)):
        p.box(.0,.0,z,w+.314,d+.31,h,metal,cut=1.334,segments=4)
    facade(p,7.263,2,lambda t:(.0,.0,w-3.-2.18*t,d-3.-2.911*t,4.391),
           period=2,seed=len(name)*53,ledge=.527,height=3.113,light=light)
    p.box(.0,.0,13.729,w-.459,d-.449,.659,primary,True,cut=1.261,segments=3)
    p.box(.0,.0,13.483,w-.283,d-.276,.08,p.warm,cut=1.214,segments=3)


def exchange(p):
    """A stepped clock tower marks the two approaches to Parliament."""
    gallery(p,"exchange")
    # The existing angled glass link meets this particular corner at +13.02.
    p.box(18.031,18.385,12.613,8.032,8.168,.814,p.stone,True,cut=.389,segments=2)
    for x,y in ((15.243,22.162),(21.736,15.668)):
        corner(p,x,y,12.719,17.321,.712)
    p.box(18.031,18.381,17.326,8.224,8.287,.611,p.plaster,True,cut=.687,segments=2)
    p.box(18.031,18.381,17.57,8.248,8.31,.134,p.warm,cut=.682,segments=2)
    z=14.016
    for i,count in enumerate((8,10,6,3)):
        w,d=(38.7-i*5.792,39.22-i*5.511)
        z=facade(p,z,count,lambda t:(.0,.0,w-1.724*t,d-1.724*t,2.944),
                 kind="chamfer",seed=67+count*359,period=4,ledge=.649,height=3.879,fins=2)
        for s in (-1.,1.):
            for x in (-.293,.293):
                p.box(x*w,s*(d*.5-.362),z-count*1.939,1.647,1.768,count*3.887,p.sand,cut=.216,segments=2)
                p.box(x*w,s*(d*.5+.541),z-count*1.937,.271,.082,count*3.886,p.brass)
    p.box(.0,.0,z+7.872,17.933,17.933,15.883,p.graphite,True,cut=1.41,segments=3)
    for j in range(4):
        q=p.moved(z=z+7.414,yaw=90.*j).moved(y=-9.069)
        day=q.elevation()
        day.drum(.0,.0,.0,6.894,6.894,.771,p.bronze,48,True)
        day.drum(.0,.0,.427,6.384,6.384,.168,p.fabric,48)
        day.ring(.0,.0,.524,6.249,6.249,.129,.088,p.warm,48)
        day.ring(.0,.0,.533,4.869,4.869,.114,.096,p.brass,48)
        for i in range(60):
            a=i*math.pi/30.
            x,y=math.sin(a),math.cos(a)
            wide=i%5==0
            t=5.115 if wide else 5.634
            day.beam((x*t,y*t,.6),(x*6.091,y*6.091,.6),.275 if wide else .112,p.lit if wide else p.brass)
        # Sun and moon motifs around a central star, legible in silhouette.
        for i in range(8):
            a=i*math.pi/4.
            r=3.771 if i%2==0 else 2.193
            x,y=math.sin(a),math.cos(a)
            day.face(((x*r,y*r,.61),(-.527*y,.527*x,.61),(.0,.0,.86)),p.brass)
            day.face(((x*r,y*r,.61),(.0,.0,.86),(.527*y,-.527*x,.61)),p.sand)
        day.drum(.0,.0,.743,.841,.841,.518,p.warm,24)
        for a in (-1.,1.):
            q.box(a*7.724,.0,.248,1.145,1.072,15.471,p.plaster)
            q.box(a*7.731,-.667,.126,.211,.18,14.221,p.lit)
    z+=15.82
    p.box(.0,.0,z,19.141,19.141,1.127,p.sand,True,cut=1.588,segments=3)
    band(p,.0,.0,z+.414,8.85,8.85,8.718)
    stem(p,.0,.0,z+9.676,15.932)


def rise(p):
    """Early morning sun catches the scalloped tray edges of paired slabs."""
    gallery(p,"rise")
    for i,(y,n) in enumerate(((-9.181,15),(8.513,26))):
        def rail(t):
            return (2.993*math.sin(t*math.pi*1.18),y,34.612-5.317*t,14.397,6.294)
        z=facade(p,14.012,n,rail,seed=407+i*119,period=3,ledge=.639,light=True,fins=5,height=3.477)
        x=rail(1.)[0]
        p.box(x,y,z+.411,30.497,15.712,.893,p.wall,True,cut=6.56,segments=5)
        p.box(x,y,z+1.922,21.271,9.568,2.239,p.steel,True,cut=4.35,segments=4)
        for j in range(13):
            p.box(x+(j-6)*1.503,y,z+3.467,1.216,7.179,.719,p.cobalt)
        if i:
            stem(p,x-8.,y,z+2.954,10.423)
    for j in range(4):
        z=22.421+j*12.176
        p.box(.0,.0,z,18.443,7.131,3.348,p.graphite,True)
        for s in (-1.,1.):
            p.box(.0,.0,z+s*1.616,20.416,6.416,.412,p.steel)
            p.box(s*9.213,.0,z,.113,6.332,2.479,p.lit)


def regent(p):
    """Twin copper drums rise unequally above the old hotel loggia."""
    gallery(p,"regent")
    for i in range(2):
        n=27 if i==0 else 35
        x0=-9.511 if i==0 else 8.816
        def column(t):
            return (x0,(-3.914 if i==0 else 2.791)-t,16.62-3.137*t,32.713-9.771*t,4.)
        z=facade(p,14.012,n,column,kind="ellipse",seed=264*i,ledge=.31,period=5,height=3.616,fins=6)
        x,y,w,d,_=column(1.)
        p.drum(x,y,z+.317,w*.514,d*.516,.789,p.bronze,32,True)
        band(p,x,y,z+.597,w*.483,d*.473,6.711)
        stem(p,x,y,z+7.892,13.486 if i else 6.572)
    for i in range(3):
        z=24.371+i*31.184
        p.box(.0,.0,z,12.411,9.741,6.412,p.stone,True)
        p.box(.0,.0,z,12.571,9.889,5.381,p.cobalt)
        for j in range(5):
            p.box(.0,.0,z-2.212+j*1.074,12.588,9.923,.101,p.warm)


def aventine(p):
    """Light façade with expressed diagonal ties following the profile."""
    gallery(p,"aventine")
    def inward(t):
        d=2.762*math.sin(t*math.pi)
        return (1.132*math.sin(4.*t),2.021*t,37.322-11.423*t-2.*d,39.787-9.848*t-2.*d,5.113)
    z=facade(p,14.032,29,inward,kind="ellipse",seed=702,period=6,ledge=.49,height=3.778,light=True)
    def edge(i,t):
        x,y,w,d,_=inward(t)
        theta=math.pi*(i/5.+.373*t)
        c,s=math.cos(theta),math.sin(theta)
        return x+math.copysign(abs(c)**.76,c)*(w*.5+1.175),y+math.copysign(abs(s)**.76,s)*(d*.5+1.175),14.031+(z-14.031)*t
    for i in range(10):
        for j in range(16):
            a,b=edge(i,j/16.),edge(i,(j+1)/16.)
            p.beam(a,b,.793,p.hull,n=8)
            if j%4==0:
                p.drum(*a,.778,.778,.634,p.brass,12)
    x,y,w,d,_=inward(1.)
    p.drum(x,y,z+.584,w*.56,d*.548,1.396,p.wall,32,True)
    p.drum(x,y,z+2.29,w*.482,d*.477,2.836,p.steel,32,True)
    for i in range(5):
        p.ring(x,y,z+1.439+i*.651,w*.492,d*.486,.229,.187,p.silver,36)
    stem(p,x,y,z+3.527,22.448)


def ribbon(p):
    """Stepping marine terraces facing the glass arcade."""
    gallery(p,"ribbon")
    for j in range(6):
        z=14.021+18.282*j
        w,d=(38.536-2.783*j,40.262-4.224*j)
        y=2.033*j
        top=facade(p,z,5,lambda t:(.0,y,w,d,5.172),seed=472+j*51,period=5,
                   ledge=.471,height=3.657,light=j%2==0)
        p.box(.0,y,top,w+.818,d+.921,.751,p.sand,True,cut=5.173,segments=4)
        p.box(.0,y,top+.295,w+.883,d+.999,.097,p.warm,cut=5.249,segments=4)
        for k in range(7):
            x=(k-3)*w*.109
            p.box(x,y-d*.5+1.551,top+.842,w*.093,1.756,1.328,p.fabric,cut=.617)
            p.box(x,y-d*.5+1.551,top+.346,w*.103,1.932,.302,p.stone,cut=.617)
    band(p,.0,y,top+.52,9.763,6.749,4.497)


def harp(p):
    """Conference hall. Sky lobby between a pair of swept towers, bright vertical ribs."""
    gallery(p,"harp")
    for i in range(2):
        s=1. if i==0 else -1.
        n=41 if i==0 else 28
        def wing(t):
            return (s*(15.19+5.062*math.sin(t*math.pi*.96)),1.7*math.cos(t*4.2),22.374-6.287*t,41.49-12.171*t,5.617)
        z=facade(p,14.027,n,wing,seed=319*i+191,period=5,ledge=.48,height=3.719,light=True)
        def edge(t,j):
            x,y,w,d,r=wing(t)
            return (x+(w*.5+.919)*s,y+(d*.5-r)*j/4.,14.027+(z-14.027)*t)
        for k in range(7):
            for j in range(-4,5):
                p.beam(edge(k/7.,j),edge((k+1)/7.,j),.537 if j%3==0 else .382,p.hull,.747)
        for j in range(5):
            x,y,w,d,_=wing(1.)
            h=1.497-j*.119
            p.box(x,y,z+h*.5,w+1.5-j*2.517,d+1.469-j*2.441,h,p.wall if j%2==0 else p.bronze,True,cut=4.,segments=4)
            z+=h
        stem(p,x,y,z,19.833)
    for z in (43.199,87.657):
        p.box(.0,.0,z,28.281,18.53,7.438,p.cobalt,True)
        for side in (-1.,1.):
            p.box(.0,.0,z+side*3.806,29.23,19.078,.939,p.hull)
            p.box(.0,.0,z+side*3.336,29.145,19.177,.163,p.warm)
            for i in range(6):
                x0=(i-3)*4.333
                p.beam((x0,side*9.518,z-3.343),(x0+4.427,side*9.518,z+3.346),.368,p.steel)
                p.beam((x0,side*9.518,z+3.343),(x0+4.427,side*9.518,z-3.346),.231,p.steel)


MODULES={part(fn.__name__):fn for fn in (exchange,rise,regent,aventine,ribbon,harp)}

