"""Sun-baked profiles. Lower roofs carry paired vents and working terraces."""
from math import pi, cos, sin
import numpy as np

from ..kharis_windworks.clay import point, _rim
from .fixtures import collar, vent, lock, louvre, ring, grille, pipe, jog


def vault(p,c):
    """Hooded plaster vault on a deep shutter with external tension hoops."""
    a = np.linspace(0.,pi,26)
    # The barrel runs along -Y, so the XZ profile is counterclockwise.
    def arch(x, y, rise, z, angles=a):
        return point(x*np.cos(angles),y,z+rise*np.sin(angles))
    for q,n in ((p,26),(c,10)):
        arc = np.linspace(0.,pi,n)
        rows = []
        for y,s in ((1.26,.94),(1.15,1.),(-1.15,1.),(-1.26,.94)):
            rows.append(arch(s*1.26,y,s*1.52,-.083,arc))
        q.loft(rows,"sand",smooth=True)
    for y in (-1.18,-.484,.484,1.18):
        p.tube(arch(1.25,y,1.496,-.046),.074 if abs(y)>1. else .044,
               "lime" if abs(y)>1. else "bronze",9)
    for rot in (0.,180.):
        q=p.place(yaw=rot)
        q.tile((0.,1.26,.36),(1.28,.093,.76),"adobe",.068,.016)
        louvre(q.place((0.,1.33,.368)),1.07,.554,6,"bronze","timber",closed=True)
        for x in (-.232,0.,.232):
            q.place((x,1.263,.973),roll=-90.).disc((0.,0.,.005),.081,.062,"coal",13)
    vent(p.place((0.,-.758,1.37)),.21,.472)
    c.disc((0.,-.758,1.531),.19,.563,"sand",8,0.)


def basin(p,c):
    """Low cistern. Fitted rope handles keep the paired sealed lids readable."""
    for v in (p,c):
        v.tile((0.,0.,.178),(2.33,2.06,.464),"adobe",.39,.082,5 if v==p else 1)
        for a in (-1,1):
            v.disc((a*.571,.076,.54),.464,.474,"clay",22 if v==p else 8,.042 if v==p else 0.)
    for a in (-1,1):
        q=p.place((a*.571,.076,0.))
        collar(q,.729,.491,.099,"bronze")
        collar(q,.786,.403,.075,"lime")
        ring(q,.822,.353,.017,"blue",24)
        q.tube([(-.114,0.,.797),(-.101,0.,.889),(.101,0.,.889),(.114,0.,.797)],.024,"iron",9)
        pipe(p,(.616*a,-.744,.318),(.738*a,-.77,.582),(.651*a,-.294,.538))
    for a in range(0,360,180):
        q=p.place(yaw=a)
        louvre(q.place((0.,1.02,.189)),.563,.173,2,"bronze","iron",closed=True)


def cupola(p,c):
    """Small stepped lantern. Its open upper ring gives a band of daylight."""
    p.pot((0.,0.,0.),[(-.083,1.106),(.12,1.12),(.215,.953),(.47,.924),
            (.56,.91),(.754,.596),(.77,.535)],["adobe","lime","adobe","clay","lime","bronze"],28)
    for i in range(8):
        q=p.place(yaw=45.*i)
        q.tile((0.,.936,.34),(.383,.037,.164),"coal",.017)
        for x in (-.151,-.05,.05,.151):
            q.tile((x,.961,.354),(.03,.05,.218),"clay",.011)
        q.brace((.461,0.,.716),(.512,0.,1.123),.054,.084,"bronze")
    p.pot((0.,0.,0.),[(1.013,.654),(1.038,.66),(1.183,.526),(1.285,.232),(1.31,.07)],
          ["bronze","clay","clay","brass"],32)
    c.pot((0.,0.,0.),[(-.076,1.095),(.56,.887),(.77,.579),(1.084,.593),(1.29,.184)],"sand",10)


def _course(q, sections, coat, radius=.173, n=4):
    def loop(z,w,d):
        rim=_rim(w,d,radius,n)
        return point(rim[:,0],rim[:,1],z)
    q.loft([loop(*s) for s in sections],coat)


def malqaf(p,c):
    """Forked wind scoop. A real void between the four sides casts across the vanes."""
    step=[(-.058,2.33,2.112),(.181,2.31,2.11),(.335,2.13,1.91),
          (1.995,1.565,1.41),(2.15,1.59,1.452)]
    _course(p,step,["adobe","lime","adobe","adobe"])
    _course(c,step,"adobe",n=1)
    for z,w,d,h,tint in ((.341,2.216,2.,.114,"lime"),(1.93,1.713,1.548,.064,"clay"),
                         (2.118,1.878,1.652,.15,"lime"),(3.318,1.94,1.687,.196,"sand")):
        p.tile((0.,0.,z),(w,d,h),tint,.123,.027,4)
    # Wooden putlogs lock the wall across the taper. Recessed slots form
    # a staggered band below them on the two long sides.
    for yaw in (0.,90.):
        q=p.place(yaw=yaw)
        reach=1.047 if yaw==0 else 1.119
        for x in (-.473,0.,.473):
            q.brace((x,-reach,1.583),(x,reach,1.583),.104,.126,"timber",bevel=.014)
    for yaw in (0.,180.):
        q=p.place((0.,0.,0.),yaw=yaw)
        for j in (-1,0,1):
            z=1.174-.169*abs(j)
            y=.955-(z-.335)*.15
            u=q.place((.223*j,y,z),roll=8.53)
            u.tile((0.,0.,0.),(.147,.057,.147),"clay",.026)
            u.tile((0.,.033,0.),(.093,.015,.086),"coal",.006)
    for sx in (-1,1):
        for sy in (-1,1):
            p.tile((sx*.709,sy*.593,2.73),(.204,.204,1.296),"adobe",.074,.016)
            p.brace((sx*.933,sy*.85,.206),(sx*.669,sy*.598,2.088),.164,.181,"sand",bevel=.046)
    for a in (0.,90.,180.,270.):
        q=p.place(yaw=a)
        w,y=(1.217,.6) if a%180==0 else (1.005,.712)
        louvre(q.place((0.,y,2.702)),w,.986,8,"timber","bronze")
        q.tile((0.,y+.105,3.45),(w+.216,.165,.15),"clay",.051,.022)
        for s in (-1,1):
            q.rod((s*.41,y-.087,3.153),(s*.41,y+.325,3.153),.052,"timber",8)
            q.brace((s*.41,y,2.922),(s*.41,y+.254,3.164),.048,.073,"bronze")
    for s in (-1,1):
        p.tile((s*.493,.033,3.485),(.135,1.41,.27),"sand",.064,.031)
    c.tile((0.,0.,2.785),(1.674,1.49,1.429),"sand",0.,0.,1)


def furnace(p,c):
    """Twin throat salt kiln. Thick brick cuffs take the heat from thin ironwork."""
    p.tile((0.,0.,.209),(2.651,1.795,.521),"adobe",.3,.08,5)
    c.tile((0.,0.,.201),(2.598,1.76,.496),"adobe",0.,0.,1)
    for s,h in ((-1,2.42),(1,1.684)):
        q=p.place((s*.584,.0,0.))
        profile=[(.36,.621),(.583,.64),(.86,.513),(h-.363,.316),(h-.183,.356),(h,.39)]
        q.pot((0.,0.,0.),profile,["adobe","sand","clay","clay","sand"],22)
        c.pot((s*.584,0.,0.),[(.36,.63),(.641,.621),(h-.171,.314),(h+.224,.468)],"adobe",9)
        for z,r in ((h,.425),(h-.247,.371),(.57,.661)):
            collar(q,z,r,.079,"bronze")
        for i in range(6):
            u=q.place(yaw=i*60.)
            u.brace((.338,0.,h),(.434,0.,h+.295),.036,.061,"iron")
        q.pot((0.,0.,0.),[(h+.207,.494),(h+.244,.505),(h+.39,.195)],["bronze","iron"],18)
        ring(q,h+.23,.503,.027,"brass",24)
        pipe(q,(.169,-.609,.328),(.178,-.91,h*.66),(.171,-.311,h*.864),.046,"bronze")
    p.tube([(-.58,0.,.6),(-.46,.59,.83),(0.,.757,.86),(.46,.59,.83),(.58,0.,.6)],.105,"iron",10)


def still(p,c):
    """Glazed rain funnel. The outer cone has a separate interior and low drain."""
    collar(p,.095,1.093,.276,"lime",32)
    collar(p,.393,.871,.361,"clay",32)
    lock(p,.255,.578,.866,"bronze","iron",12)
    p.pot((0.,0.,0.),[(.445,.602),(.948,.367),(1.143,.351),(1.252,.423)],"lime",28)
    p.pot((0.,0.,0.),[(1.114,.32),(1.273,.507),(1.76,1.24),(1.854,1.277),
          (1.944,1.247),(1.943,1.168),(1.765,1.096),(1.23,.168)],
          ["blue","lagoon","blue","blue","brass","slip","slip"],40,closed=False)
    collar(p,1.241,.185,.055,"iron")
    ring(p,1.943,1.193,.042,"brass",40)
    jog(p,1.17,.549,12,1.24,.51,.057,"bronze")
    for i in range(0,360,90):
        q=p.place(yaw=i)
        pipe(q,(.342,0.,1.22),(.967,0.,.995),(.673,0.,.321),.052,"bronze")
    c.pot((0.,0.,0.),[(-.041,1.061),(.528,.868),(1.196,.413),(1.94,1.248)],"lime",10)
