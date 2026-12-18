"""Swept train-shed ribs, arched bridge, bronzework and district landmarks."""
import math
from .plan import TOP


def strip(p,pts,w,k,t=None,solid=False):
    for a,b in zip(pts,pts[1:]):
        p.beam(a,b,w,k,t,solid)


def roof_arc(p,x,slot,accent,led,style):
    # Preserve the donor's clipped arc, and let the gallery identify
    # itself by the crown above the common line of eaves.
    if style=='clock':
        section=[(-8.12,15.846),(-7.724,16.984),(-4.114,18.597),(-1.3,19.299),(.33,19.341),(6.6,17.655),(8.69,16.474)]
    elif style=='sunset':
        section=[(-8.12,16.126),(-7.49,17.974),(-1.43,19.166),(-.89,17.351),(3.57,18.789),(4.11,17.231),(8.69,16.292)]
    elif style=='petals':
        section=[(-8.12,16.061),(-6.257,17.737),(-3.617,18.8),(-.869,19.171),(2.831,18.869),(6.173,17.756),(8.69,16.175)]
    elif style=='star':
        section=[(-8.12,16.043),(-5.733,18.007),(-2.227,18.007),(.0,19.533),(3.31,17.641),(6.875,17.641),(8.69,16.316)]
    else:
        section=[(-8.12,15.447),(-5.233,16.791),(-2.,17.026),(.0,17.872),(4.251,17.872),(6.72,16.794),(8.69,15.331)]
    # Hollow-core truss with suspended triangular webbing.
    for dz,thick,mat in ((0.,.35,slot),(-.641,.141,accent),(-.731,.043,led)):
        strip(p,[(x,y,z+dz) for y,z in section],thick,mat)
    for i,((y0,z0),(y1,z1)) in enumerate(zip(section,section[1:])):
        p.beam((x,y0,z0),(x,y0,z0-.649),.091,p.steel)
        p.beam((x,y0,z0-.636),(x,(y0+y1)*.5,(z0+z1)*.5),.084,p.steel)
        p.beam((x,(y0+y1)*.5,(z0+z1)*.5),(x,y1,z1-.636),.084,p.steel)
        if x<-13:
            p.beam((-13.74,y0,z0),(13.74,y0,z0),.154,p.slate,.289)
            for n in range(1,5):
                y=y0+(y1-y0)*n/5.
                z=z0+(z1-z0)*n/5.
                p.beam((-13.57,y,z-.147),(13.57,y,z-.147),.176,
                       p.slate if n%2 else accent,.062)
            p.face([(-13.702,y0,z0+.076),(13.702,y0,z0+.076),
                    (13.702,y1,z1+.076),(-13.702,y1,z1+.076)],p.glass)
    for i,(y,z) in enumerate((section[0],section[-1])):
        u=-7.915 if i==0 else 9.42
        X=abs(x)
        side=math.copysign(1,x)
        a=(x,u,0.)
        m=(x,u,8.173)
        b=(x,y,z)
        p.beam(a,m,.414,slot,.56,True)
        p.beam(m,b,.407,slot,.56,True)
        for delta in (-.207,.207):
            strip(p,[(x+delta,u,.666),(x+delta,u,8.179),(x+delta,y,z)],.083,accent,.591)
        for h in (.0,3.823,7.888):
            p.box(x,u,h+.283,.576,.688,.553,accent,cut=.061)
            p.box(x,u,h+.429,.582,.694,.052,p.brass,cut=.064)
        if not i:
            p.beam((x,u-.315,.757),(x,u-.315,8.03),.058,led,.025)
            p.beam((x,u-.315,8.019),(x,y-.315,z-.341),.058,led,.025)
            p.beam((x,u+.113,11.767),(x,-2.379,13.157),.211,accent,.339)


def bridge(p,slot,accent,led):
    # The elliptical steel ribs continue the panoramic skywalk at +8.5 m.
    for r in range(9):
        x=-13.48+r*3.37
        def curve(w,h):
            return [(x,-.419+w*math.sin(a),TOP+2.249+h*math.cos(a))
                    for a in [math.pi*(i/14.-.5) for i in range(15)]]
        shell=curve(3.127,3.831)
        strip(p,shell,.212,slot,.288)
        strip(p,curve(2.922,3.64),.046,led if r%3==1 else accent)
        for y in (-3.546,2.708):
            p.box(x,y,TOP+1.173,.219,.273,2.359,slot,True)
            p.box(x,y,TOP+.282,.312,.321,.55,accent,cut=.057)
        if r==8:
            continue
        for j,(a,b) in enumerate(zip(shell,shell[1:])):
            step=(3.37,.0,.0)
            add=lambda v: (v[0]+step[0],v[1],v[2])
            if j not in (4,9):
                p.face([a,add(a),add(b),b],p.glass)
            else:
                p.beam(a,add(a),.076,p.bronze)
        for j in (0,2,4,7,10,12,14):
            _,y,z=shell[j]
            p.box(x+1.685,y,z,3.37,.117,.142,p.bronze if j==7 else slot)
        p.box(x+1.685,-.417,TOP+5.916,3.37,.6,.241,slot)
        p.box(x+1.685,-.417,TOP+5.77,3.109,.134,.059,p.lit)
        if r in (0,1,6,7):
            p.window(x+1.685,-3.514,TOP+1.133,3.205,2.196)
    # Horizontal guard flanks the skywalk without closing the rear exit
    # from the stair or the access to the forward panorama.
    for x in (-10.133,10.133):
        p.box(x,-3.548,TOP+1.009,6.538,.108,.079,p.brass)
        p.box(x,-3.537,TOP+.154,6.519,.172,.308,slot,True)
        p.box(x,2.715,TOP+1.051,6.428,.091,.064,p.brass)
        p.box(x,2.715,TOP+.54,6.428,.088,1.08,-1,True)
        for h in (.24,.46,.68,.89):
            p.box(x,2.719,TOP+h,6.433,.023,.029,p.slate)


def clock(p,led):
    for r,h,d,m in ((1.601,.03,.188,p.black),(1.56,.135,.06,p.brass),(1.488,.179,.04,p.cobalt),
                    (1.342,.227,.04,p.slate),(1.304,.251,.025,p.black),(.912,.27,.042,p.cobalt)):
        p.drum(.0,.0,h,r,r,d,m,52)
    for r,y,w,c in ((1.579,.207,.056,p.brass),(1.394,.205,.027,led),(1.215,.308,.036,p.brass),
                    (.973,.309,.03,p.brass),(.85,.313,.021,p.steel)):
        p.ring(0.,0.,y,r,r,w,.043,c,48)
    for n in range(60):
        a=math.tau*n/60.
        x,y=math.sin(a),math.cos(a)
        r=1.13 if n%5 else .98
        p.beam((r*x,r*y,.306),(1.212*x,1.212*y,.306),.028 if n%5 else .071,
               p.brass if n%5 else p.white,.018)


def emblem(p,style,led):
    if style=='clock':
        clock(p,led)
        return
    p.drum(0.,0.,.07,1.616,1.616,.172,p.black,44)
    p.ring(0.,0.,.164,1.62,1.62,.067,.069,p.brass,48)
    p.ring(0.,0.,.177,1.49,1.49,.021,.027,led,48)
    if style=='sunset':
        for i in range(-7,8):
            w=2.*math.sqrt(1.127**2-(i*.148)**2)
            p.box(.0,i*.148,.21,w,.094,.038,(p.beacon,p.warm,p.cyan)[(i+7)//5],cut=.021)
        p.box(.0,-.1,.235,.134,2.469,.069,p.black)
    else:
        n={"petals":7,"nest":3,"star":6}[style]
        for i in range(n):
            a=i*360./n
            q=p.moved(yaw=a)
            if style=='petals':
                q.ring(.0,.751,.219,.292,.54,.063,.061,led,16)
            elif style=='nest':
                q.beam((-.416,-.662,.205),(.941,.659,.206),.102,p.timber)
                q.beam((-.903,-.108,.209),(.892,.021,.21),.063,led)
            else:
                q.beam((-.332,.637,.212),(.0,1.233,.219),.09,led)
                q.beam((.332,.637,.212),(.0,1.233,.219),.09,led)
        p.drum(.0,.0,.216,.177,.177,.061,p.brass,16)


def hall(p,house):
    slot,accent,led=(getattr(p,s)for s in (house.slot,house.finish,house.lamp))
    for x in (-13.511,-5.642,5.642,13.511):
        roof_arc(p,x,slot,accent,led,house.motif)
    bridge(p,slot,accent,led)
    # Marquee high enough to see both stair landings from the street.
    p.box(.0,-6.728,7.281,11.27,.509,1.299,slot,cut=.126)
    p.box(.0,-7.002,7.267,10.946,.101,1.072,p.black,cut=.046)
    for x in (-5.631,-2.743,2.743,5.631):
        p.box(x,-6.594,7.617,.122,.144,1.592,accent)
        p.beam((x,-6.517,7.22),(x,-5.457,8.163),.129,accent)
    for z in (6.676,7.882):
        p.box(.0,-6.982,z,11.268,.147,.079,p.brass)
    for s in (-1,1):
        for j in range(5):
            p.box(s*(4.421+.146*j),-7.075,7.277,.063,.066,.812-.112*j,accent if j%2 else led)
    p.box(.0,-5.788,8.197,27.641,.297,.491,slot,cut=.071)
    for u in (-.201,.189):
        p.box(.0,-5.96,8.197+u,27.152,.067,.041,p.brass)
    for x in (-1.,1.):
        p.beam((x*.688,-6.086,8.131),(x*.417,-6.272,10.236),.144,p.bronze)
        p.beam((x*2.911,-5.69,8.113),(x*.807,-6.192,10.04),.132,p.brass)
        for i in range(4):
            p.box(x*(4.97+.493*i),-6.088,8.159,.261,.574,.089,accent)
    emblem(p.elevation(0.,-6.27,10.164),house.motif,led)
    from . import atrium
    atrium.gallery(p,house)

