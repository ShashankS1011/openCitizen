"""Salvaged equipment in the yards, freight and cistern districts."""
from math import pi, cos, sin
import numpy as np

from ..kharis_windworks.clay import point, path
from .fixtures import collar, louvre, vent, pipe, grille, ring, mast, lock, jog


def receiver(p,c):
    """Directional receiver. Braced pedestal, open feed cage and twin coax."""
    p.tile((0.,0.,.11),(2.16,1.984,.364),"sand",.34,.078)
    c.tile((0.,0.,.12),(2.083,1.97,.381),"sand",0.,0.,1)
    collar(p,.32,.855,.194,"iron")
    collar(p,.446,.639,.158,"bronze")
    p.pot((0.,0.,0.),[(.412,.61),(.653,.34),(1.328,.293),(1.47,.373)],"iron",16)
    c.pot((0.,0.,0.),[(.203,.704),(1.412,.312)],"iron",8)
    jog(p,.316,.633,6,.468,.761,.092,"bronze")
    for x in (-.372,.372):
        p.tile((x,0.,1.352),(.112,.436,.57),"blue",.043,.016)
        p.place((x,0.,1.451),pitch=90.).disc((0.,0.,0.),.193,.203,"brass",16)
    q=p.place((0.,0.,1.435),roll=-51.)
    b=c.place((0.,0.,1.435),roll=-51.)
    q.pot((0.,0.,0.),[(-.092,.287),(.198,.373),(.338,.385),(.429,.294)],"bronze",16)
    b.pot((0.,0.,0.),[(-.089,.343),(.362,.39),(.703,1.073)],"sand",10)
    # Turn the back, rim and concave collecting surface as one section.
    radii=np.linspace(.091,1.08,15)
    profile=[(.278+.301*r*r,r) for r in radii]+[(.694,1.08)]
    profile.extend((.352+.295*r*r,r) for r in radii[-2::-1])
    q.pot((0.,0.,0.),profile,["slate"]*14+["brass"]+["lime"]*14,36,closed=False)
    ring(q,.665,1.081,.033,"iron",36)
    collar(q,.372,.193,.139,"iron")
    for a in range(0,360,30):
        r=q.place(yaw=a)
        t=np.linspace(.283,1.064,12)
        r.tube(point(t,t*0.,.272+.301*t*t),.027,"bronze",6)
        if a%120==0:
            r.rod((1.047,0.,.678),(.078,0.,1.325),.036,"iron",8)
    collar(q,1.324,.164,.254,"brass")
    collar(q,1.45,.129,.091,"iron")
    for j in (-1.,1.):
        p.tube(path((.29*j,-.235,1.341),(.87*j,-.48,.764),(.095*j,-1.244,.57),
                    (.713*j,-.551,.226),n=19),.052,"iron")


def venturi(p,c):
    """Offset filter heads, pleated separators and clean return pipe."""
    for j,x in enumerate((-.472,.651)):
        q=p.place((x,j*.554-.262,0.))
        b=c.place((x,j*.554-.262,0.))
        w,h=(.707,1.739) if not j else (.481,1.063)
        profile=[(-.045,w),(.213,w),(.258,w*.734),(h-.337,w*.779),(h-.24,w),(h,w)]
        q.pot((0.,0.,0.),profile,["adobe","iron","iron","slate","blue"],24)
        b.pot((0.,0.,0.),[(-.037,w),(h,w)],"sand",10)
        for i in range(16):
            a=q.place(yaw=22.5*i)
            a.brace((w*.771,0.,.243),(w*.851,0.,h-.255),.069,.097,
                    "bronze" if i%4==1 else "slate")
        collar(q,h-.217,w*1.037,.077,"brass")
        grille(q,w*.894,h+.048)
        for z in np.linspace(.337,h-.421,3):
            ring(q,z,w*.849,.032,"bronze",24)
    for j in (0,1):
        y=-.16-j*.27
        p.tube(path((-.21,y,1.376),(.543,y,1.637),(.71,-.381,1.201),(.697,.013,.61)),.083,
               "iron" if j else "bronze")
    pipe(p,(-.64,.244,1.478),(-.85,.947,1.063),(.466,.743,.247),.115,"iron")
    p.tile((.478,-.668,.21),(1.034,.654,.49),"slate",.085,.024)
    c.tile((.478,-.668,.193),(1.034,.654,.47),"sand",0.,0.,1)
    louvre(p.place((.478,-.975,.248),yaw=180.),.736,.268,3,"bronze","iron",closed=True)


def loft(p,c):
    """A low tapered lantern roof striped in salvaged hull plates."""
    p.tile((0.,0.,.093),(2.864,2.502,.33),"adobe",.192,.037)
    c.tile((0.,0.,.079),(2.834,2.472,.314),"sand",0.,0.,1)
    for v in (p,c):
        v.tile((0.,0.,.572),(2.437,1.832,.746),"iron",.17,.04,4 if v==p else 1)
        v.tile((0.,0.,1.035),(2.667,2.113,.232),"slate",.183,.051,4 if v==p else 1)
    for a in (0.,180.):
        q=p.place(yaw=a)
        for j in (-1.,1.):
            louvre(q.place((.532*j,.953,.552)),.923,.492,5,"bronze","blue",closed=True)
            q.brace((1.327*j,1.123,.177),(1.17*j,.966,1.017),.134,.134,"sand",bevel=.031)
        r=q.place(yaw=90.)
        r.place((0.,1.223,.567),roll=-90.).disc((0.,0.,0.),.308,.072,"bronze",16)
        for x in (-.13,-.065,0.,.065,.13):
            r.tile((x,1.268,.58),(.028,.052,.435),"iron")
    for j in range(7):
        x=.343*(j-3)
        p.tile((x,.0,1.152),(.327,1.971,.077),"slate" if j in (2,5) else "blue",.054,.01)
    vent(p.place((.719,.337,1.166)),.207,.41,"iron")
    c.disc((.719,.337,1.36),.204,.376,"sand",8,0.)


def spar(p,c):
    """Ship antenna on a ring drive, with the hinge and both guy stays."""
    collar(p,.138,.741,.398,"adobe")
    collar(p,.376,.685,.148,"slate")
    collar(p,.461,.626,.12,"bronze")
    c.pot((0.,0.,0.),[(-.04,.739),(.484,.653),(.644,.329),(2.321,.247),(3.974,.061)],"sand",8)
    mast(p.place((0.,0.,.42)),3.585,.167)
    for a in range(0,360,120):
        q=p.place(yaw=a)
        q.tile((0.,.974,.093),(.242,.253,.317),"adobe",.062,.019)
        q.brace((0.,.609,.46),(0.,.146,1.443),.106,.116,"iron")
        q.tube(path((0.,.986,.209),(.01,.331,1.662),(0.,.064,2.923)),.015,"iron",6)
    q=p.place((0.,0.,2.371),yaw=32.)
    q.rod((-.743,0.,0.),(.743,0.,0.),.058,"iron",10)
    for x in (-.591,.591):
        q.tile((x,0.,0.),(.284,.181,1.038),"slate",.047,.014)
        q.tile((x,.098,.0),(.237,.079,.953),"lime",.037,.017)
        q.tile((x,-.117,-.33),(.15,.132,.261),"blue",.024)
        q.tube(path((0.,-.092,-.347),(x*.74,-.35,-1.158),(x,-.123,-.431)),.02,"bronze")
    for h in (1.325,2.183,2.796):
        collar(p,h,.183,.074,"bronze")
        ring(p,h,.197,.041,"brass",20)
    q=p.place((-.693,-.587,0.))
    q.tile((0.,0.,.288),(.593,.545,.661),"iron",.063,.021)
    q.tile((0.,0.,.583),(.632,.613,.152),"sand",.067,.021)
    c.tile((-.693,-.587,.299),(.603,.56,.691),"sand",0.,0.,1)
    pipe(p,(-.584,-.335,.31),(-.811,.496,.35),(-.291,.557,.336),.046)

