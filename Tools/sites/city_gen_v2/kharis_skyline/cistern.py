"""The water cooperative and the spice market have different silhouettes.

Two hollow intakes face the prevailing rain wind. They drain into the bank
of old cisterns. The bazaar's lower tower has a flared canopy and screens
to make its direction readable from the opposite side of town.
"""
import numpy as np

from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import path, point
from .works import manifold, receiver, siphon
from .details import band, cap, horn, iris, rails, ribs, ring, service, shades


def throat(p,c,w,h,outer,accent):
    # Back wall follows a rolled inlet whose front is angled out. The pan is
    # inset behind two hand-set diagonal mullions and the inlet shutters.
    a=np.arange(32)*np.pi/16.
    def rim(x,y,z,nose=0.):
        return point(w*x*np.sign(np.cos(a))*np.sqrt(np.abs(np.cos(a))),
                     w*y*np.sign(np.sin(a))*np.sqrt(np.abs(np.sin(a)))+nose,
                     z)
    mouth=[rim(.76,.7,0.),rim(.81,.79,.44),rim(.815,.75,.72),
           rim(.63,.625,h*.42),rim(.7,.66,h*.69),
           rim(.84,.74,h*.91,.11*w),rim(.884,.86,h-.41,.15*w),rim(.886,.86,h,.15*w)]
    p.loft(mouth,[outer,accent,outer,outer,outer,"sand","bronze"])
    c.loft([mouth[k][::4] for k in (0,3,5,7)],"iron")
    z0=h*.52
    face=p.place((0.,w*.62,z0),roll=-8.)
    height=h*.428
    face.tile((0.,.16,0.),(1.4*w,.48,height),"bronze",.095,.03,3)
    face.tile((0.,.36,0.),(1.24*w,.24,height-.42),"coal",.048,.023)
    count=max(7,int((height-.38)/.55))
    for i,z in enumerate(np.linspace(.53-height*.5,height*.5-.51,count)):
        face.place((0.,.54,z),roll=-24.).tile((0.,.10,.0),(w*1.22,.48,.113),
                    "slate" if i%3 else accent,.036,.013,2,rim="brass")
    for side in (-1,1):
        x=side*w*.637
        face.rod((x,.574,-height/2.),(x,.574,height/2.),.089,"brass",9)
        face.brace((x,.778,-height/2.),(x*.51,.79,height/2.),.143,.195,"sand",bevel=.016)
    for k in range(4):
        r=p.place(yaw=k*90.)
        q=r.place((w*.66,0.,h*.157))
        iris(q,(.11*w,0,0),w*.414,"bronze")
    rim_top = mouth[-1]
    p.tube(rim_top,.104,accent,loop=True)
    p.tile((0.,w*.15,h+.035),(1.41*w,1.34*w,.168),"slate",.45,.054,3)
    cap(p.place((0.,w*.14,0.)),h+.061,w*.44,w*.65,outer,accent)
    manifold(p,c,w,h,h>24.)
    if h>24.:
        # Off-centre, tracked receiver on a concrete cap. A sloped metal
        # ladder follows the shoulder and ends at the scanner deck.
        receiver(p,(0.,w*.14,h+.35*w),1.67,18.)
        for x in (-.48,.48):
            p.rod((x,-w*.62,h*.81),(x,-w*.82,h+.58),.077,"bronze",8)
        for t in np.linspace(0.,1.,13):
            y,z=-w*(.62+.20*t),h*.81+(h*.19+.58)*t
            p.rod((-.5,y,z),(.5,y,z),.057,"brass",7)
    else:
        horn(p.place((0.,w*.14,0.)),h+.34*w,.24*w,w*1.7)


def cistern(m):
    p,c=m.visual,m.body
    shell=[(-.79,2.69),(-.46,2.96),(.0,2.98),(2.31,2.54),(4.92,2.75),
           (6.91,2.31),(7.76,2.31),(9.3,3.51),(9.98,3.72),(10.21,3.67)]
    p.pot((0.,0.,0.),shell,["adobe","bronze","sand","sand","lime","lagoon","lime","bronze","sand"],40)
    c.pot((0.,0.,0.),[shell[k] for k in (0,1,5,8,9)],"iron",16)
    ribs(p,.13,6.9,2.83,2.36,12,"lime",.44,.44)
    ring(p,5.4,2.74,.148,"lagoon")
    service(p,7.34,2.78,18)
    rails(p,10.18,3.52,1.,28,"bronze")
    for i in range(4):
        q=p.place(yaw=i*90.+15.)
        iris(q,(2.77,0,3.32),1.13,"lagoon")
    for i,s in enumerate((-1,1)):
        h=28.45 if s>0 else 20.06
        span=3.47
        q=p.place((span*s,0.,14.55),yaw=6.*s)
        qc=c.place((span*s,0.,14.55),yaw=6.*s)
        for x in (p,c):
            x.brace((s*.88,0,9.42),(span*s,0,15.06),2.91,3.63,"sand",bevel=.361)
        throat(q,qc,2.46,h,"lime","lagoon" if s>0 else "blue")
        for sign in (-1.,1.):
            pipe=path((s*1.85,1.22*sign,9.56),(s*1.65,1.62*sign,11.98),
                      (s*4.86,1.47*sign,12.12),(s*5.01,1.04*sign,16.01),n=14)
            p.tube(pipe,.194,"bronze",12)
            p.tube(pipe+[.32*s,0,.16],.112,"brass",9)
        for sign in (-1.,1.):
            q.rod((sign*1.46,-.95,.49),(sign*1.38,-1.13,h*.79),.139,"bronze",9)
            q.rod((sign*1.38,-1.13,h*.79),(sign*1.64,-1.29,h-.16),.139,"bronze",9)
    # Open lattice between the stepped chimneys with three tension lines
    # above it. A short chain of dark blue shades is tied to their leeward side.
    for z in (16.27,19.74,23.21):
        p.brace((-2.54,0.,z),(2.54,0.,z),1.47,.31,"slate",bevel=.061)
    for sign in (-1,1):
        for i in range(2):
            k=sign*(-1)**i
            p.brace((-2.09*k,.53*sign,16.38+i*3.47),(2.09*k,.53*sign,19.61+i*3.47),
                    .22,.28,"brass",bevel=.021)
        for a in (0,1):
            b=18.7+a*3.47
            p.rod((-1.94,.88*sign,b), (1.94,.88*sign,b),.077,"bronze")
    for i in range(3):
        u=np.linspace(0.,1.,21)
        p.tube(point(-2.22+4.46*u,-1.+.58*i,
                     30.85+1.04*i-2.12*u+6.11*u**2),.059,"iron",7)
    u,v=np.meshgrid(np.linspace(0.,1.,11),np.linspace(0.,1.,13))
    # Both fabric selvedges terminate at the narrow vertical posts. The
    # posts extend through each corner into a bracket welded to the duct.
    for s in (-1.,1.):
        x=-2.21 if s<0 else 2.30
        for h in ((23.92,28.77) if s<0 else (25.29,29.11)):
            p.rod((x,-1.23,h),(3.41*s,-1.0,h),.089,"bronze",9)
        p.tube(point(np.full(13,x),-1.23-.54*np.sin(np.pi*v[:,0]),
                     np.linspace(28.77 if s<0 else 29.11,23.92 if s<0 else 25.29,13)),.071,"timber",7)
    def panel(i):
        a=(i+u)/3.
        return point(-2.21+4.51*a,-1.23-.54*np.sin(np.pi*v),
                     (28.77-2.16*a+2.5*a*a)-v*(4.85-1.03*a))
    for i in range(3):
        surface=panel(i)
        cloth(p,surface,"indigo" if i!=1 else "linen",.04)
        p.tube(surface[0],.085,"timber")
        p.tube(surface[-1],.086,"brass")


def bazaar(m):
    p,c=m.visual,m.body
    profile=[(-.51,1.59),(-.22,1.91),(.51,1.99),(2.16,1.63),(6.12,1.78),
             (9.56,2.21),(10.92,3.55),(11.33,3.55),(11.48,2.4),
             (15.74,2.41),(17.39,1.95),(20.33,1.74),(20.93,2.27),(21.14,2.20)]
    p.pot((0.,0.,0.),profile,["iron","bronze","lime","sand","adobe","lime",
                               "clay","sand","blue","lagoon","lime","bronze","slip"],36)
    c.pot((0.,0.,0.),[profile[i] for i in (0,1,4,5,6,7,8,9,11,13)],"iron",20)
    for i in range(6):
        q=p.place(yaw=i*60.)
        iris(q,(1.68,0,4.15),.84,"bronze")
        q.brace((1.86,0.,6.42),(2.99,0.,11.03),.34,.34,"timber",bevel=.061)
        q.brace((2.46,0.,12.1),(2.46,0.,16.82),.42,.42,"sand",bevel=.051)
        q.brace((2.19,0.,13.15),(5.48,0.,14.37),.131,.19,"bronze",bevel=.018)
        b=q.place(yaw=30.)
        b.tile((2.394,0.,13.62),(.215,1.85,3.67),"coal",.094,.03,2)
        for j in range(4):
            b.rod((2.565,-.69+j*.46,11.42),(2.565,-.69+j*.46,15.62),.067,"brass",8)
    for k in (11.,133.,258.):
        siphon(p,6.23,1.91,k,"bronze")
    rails(p,11.31,3.32,.97,24,"bronze")
    shades(p,16.05,2.02,6.14,-1.55,.47,18,("madder","canvas","canvas","linen","canvas","canvas"),"ochre")
    c.pot((0,0,0),[(14.,5.86),(14.24,6.),(15.98,2.18)],"iron",18)
    service(p,18.32,2.28,12,"clay")
    ring(p,19.62,1.91,.117,"lagoon")
    cap(p,21.06,3.42,2.26,"lagoon","brass")
    c.pot((0,0,0),[(21.,2.25),(22.87,1.94),(24.41,.53)],"iron",14)
    horn(p,24.46,.419,2.21)
    ring(p,25.33,.62,.077,"bronze",18,7)
    for k in range(3):
        q=p.place(yaw=k*120.)
        q.rod((.134,0.,25.21),(.619,0.,25.33),.048,"bronze",8)
    for j in range(9):
        q=p.place(yaw=j*40.)
        q.tube([(2.265*np.cos(t),0.,21.06+3.42*np.sin(t))
                for t in np.linspace(0.,np.pi/2.,14)],.091,"brass")
        q.rod((2.03,0.,21.11),(2.43,0.,22.2),.067,"bronze")
