"""The dyers, messengers and camel train roofs. Tied and repaired in strips."""
from math import pi
import numpy as np

from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import point, path
from .fixtures import louvre, vent, ring, pipe, collar


def _post(p, c, x, y, z, h=0.):
    q=p.place((x,y,h))
    q.tile((0.,0.,.12),(.248,.249,.337),"adobe",.08,.028)
    q.rod((0.,0.,.117),(0.,0.,z-h+.046),.067,"timber",9)
    for a in (.312,z-h-.086,z-h+.043):
        collar(q,a,.082,.058,"bronze",10)
    c.tile((x,y,.5*(z+h)),(.17,.17,z-h+.077),"sand",0.,0.,1)


def _cut(p, fn, joins, colors, edge, thickness=.014):
    # Each border follows the same raised seams as the cloth. A shared
    # interpolant keeps the cut edges watertight under the windward curl.
    for i,(a,b) in enumerate(zip(joins,joins[1:])):
        u,v=np.meshgrid(np.linspace(a,b,11),np.linspace(0.,1.,13))
        cloth(p,fn(u,v),colors[i],thickness)
    for a in joins:
        v=np.linspace(0.,1.,23)
        q=fn(a+v*0.,v)
        p.tube(q,.017,edge,6)
    for a in (0.,1.):
        u=np.linspace(-1.,1.,41)
        p.tube(fn(u,a+0.*u),.031,edge,7)


def _shelter(p,c,high):
    # Trade shade with the two back corners lashed to a raised mast and
    # a slack lee edge. Sunlight reaches the sleeping bench from the side.
    def form(u,v):
        w=4.*v*(1.-v)
        dip=1.-u*u
        x=u*(1.14+.096*v-.078*w)
        y=-1.012+2.174*v+.047*dip*(1.-2.*v)
        z=((2.338 if high else 1.842)+(.184 if high else -.232)*u)*(1.-v)
        z+=(1.39+.092*u)*v-.178*dip-.165*w-.081*dip*w
        z+=.036*np.sin(pi*u*3.)*w-.041*np.sin(v*2.*pi)*dip
        return point(x,y,z)
    stripe="madder" if high else "indigo"
    outline="linen" if high else "reed"
    dye="canvas" if high else "linen"
    for u in (-1.,1.):
        for v in (0.,1.):
            x,y,z=form(np.array([u]),np.array([v]))[0]
            _post(p,c,x,y,z)
            knee=form(np.array([u*.591]),np.array([v]))[0]
            p.rod((x,y,z*.71),knee,.034,"bronze",7)
    _cut(p,form,[-1.,-.829,-.644,.401,.706,1.],
         [stripe,outline,dye,stripe,dye],outline)
    for v in (0.,1.):
        u=np.linspace(-1.,1.,35)
        q=form(u,np.full_like(u,v))
        drop=.146+.055*np.sin(pi*(u+1.)*4.)**2
        base=q+point(.011*u,.053*(2.*v-1.),-drop)
        cloth(p,np.array([q,base]),stripe)
        p.tube(base,.014,outline,n=6)
    if high:
        # Slatted privacy back with rolled mat, water jar and corner pot.
        louvre(p.place((0.,-1.006,.63),yaw=180.),2.245,1.14,7,"timber","timber")
        c.tile((0.,-1.,.63),(2.27,.165,1.18),"sand",0.,0.,1)
        p.tile((-.22,-.553,.146),(1.973,.763,.391),"adobe",.139,.036)
        p.tile((-.236,-.507,.377),(1.867,.697,.112),"madder",.125,.029)
        p.rod((-.984,-.19,.529),(-.984,-.792,.529),.144,"linen",16)
        c.tile((-.231,-.572,.197),(1.948,.704,.436),"lime",0.,0.,1)
        q=p.place((.897,.395,0.))
        q.pot((0.,0.,0.),[(-.04,.127),(.213,.266),(.36,.241),(.481,.096),(.537,.139)],"clay",16)
        collar(q,.535,.094,.036,"iron",12)
    else:
        for s in (-1,1):
            q=p.place((s*.646,-.241,0.))
            q.tile((0.,0.,.199),(.763,1.658,.481),"sand",.117,.034)
            for k in range(7):
                q.rod((-.356,k*.216-.673,.446),(.356,k*.216-.673,.446),.079,
                      "reed" if k%2 else "timber",10)
            c.tile((s*.646,-.241,.221),(.754,1.65,.543),"sand",0.,0.,1)
    # Collision follows the four edges and the sagged centre of the roof.
    u,v=np.meshgrid(np.linspace(-1.,1.,5),np.linspace(0.,1.,4))
    cloth(c,form(u,v),"sand",.064)


def madder(p,c):
    _shelter(p,c,True)


def indigo(p,c):
    _shelter(p,c,False)


def sail(p,c):
    """Three-point extraction cone with a trade-wind twist and an off-axis flue."""
    collar(p,.12,.758,.337,"adobe")
    collar(p,.357,.615,.152,"blue")
    q=p.place((-.147,-.082,0.))
    for m,n in ((p,18),(c,8)):
        m.pot((-.147,-.082,0.),[(-.055,.545),(.392,.618),(1.652,.31),(2.916,.153)],"lime",n)
    for i in range(3):
        a=p.place((-.147,-.082,0.),yaw=120.*i+19.)
        b=c.place((-.147,-.082,0.),yaw=120.*i+19.)
        a.brace((1.077,0.,.0),(.307,0.,1.462),.159,.164,"adobe",bevel=.037)
        b.brace((1.061,0.,-.023),(.324,0.,1.461),.154,.16,"sand",bevel=0.)
        a.rod((.331,0.,1.376),(1.184,.235,1.681),.039,"bronze",9)
        a.rod((.175,0.,2.803),(.591,.426,3.232),.049,"bronze",9)
        a.tube(path((.58,.41,3.225),(.909,.438,2.89),(.902,.188,2.111),(1.184,.235,1.681)),.034,"timber")
        v,u=np.meshgrid(np.linspace(0.,1.,21),np.linspace(0.,1.,7))
        inner=point(.175+.156*v,0.*u,2.803-1.427*v)
        curve=path((.58,.41,3.225),(.909,.438,2.89),(.902,.188,2.111),(1.184,.235,1.681),n=21)
        skin=inner*(1.-u[:,:,None])+curve[None,:,:]*u[:,:,None]
        skin[:,:,1]+=.119*np.sin(u*pi)*np.sin(v*pi)
        cloth(a,skin,"linen" if i==1 else "canvas",.018)
        a.tube(skin[1],.014,"clay",6)
        cloth(b,skin[::3,::5],"sand",.046)
    vent(q.place((0.,0.,2.74)),.212,.54,"bronze")
    for z,r in ((1.451,.397),(2.735,.193)):
        collar(q,z,r,.062,"blue")


def awl(p,c):
    """Worktable pushed up against a crenellated lee parapet."""
    for j in (0,1):
        a=p.place(yaw=90.*j)
        b=c.place(yaw=90.*j)
        a.tile((0.,-1.113,.35),(2.425,.301,.79),"adobe",.134,.063)
        b.tile((0.,-1.113,.391),(2.39,.296,.92),"adobe",0.,0.,1)
        for i in (-2,-1,0,1,2):
            a.tile((.444*i,-1.108,.753),(.342,.336,.254),"sand",.078,.028)
    for s in (-1,1):
        for x in (-.614,.517):
            p.rod((x,-.341+s*.184,-.017),(x,-.341+s*.184,.487),.052,"timber",8)
    p.tile((-.049,-.363,.488),(1.367,.545,.115),"timber",.051,.022)
    c.tile((-.05,-.36,.266),(1.342,.541,.612),"sand",0.,0.,1)
    for j in range(4):
        p.rod((-.603+.176*j,-.528,.603),(-.603+.176*j,-.148,.603),.072,"reed",10)
    for j,h in enumerate((.754,.443,.611)):
        q=p.place((.574-j*.444,.655,0.))
        q.disc((0.,0.,h*.5),.194,h,"clay",20,.019)
        collar(q,h,.221,.078,"bronze")
        collar(q,h+.04,.162,.074,"reed")
        ring(q,h*.25,.201,.022,"timber",18,7)
        c.disc((.574-j*.444,.655,h*.5),.204,h+.026,"sand",8,0.)
