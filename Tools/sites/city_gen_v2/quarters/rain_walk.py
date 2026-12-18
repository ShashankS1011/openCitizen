"""Covered promenade and planted seats, shared by the seven quarters.

The upswept rain collectors are supported on split yokes. The outer edge
(the negative Y side) is kept open so the seating faces a view, a street
or the dial. Modules are grounded at z=0, with a foundation below the tile.
"""
from math import cos, sin, tau
import numpy as np

from ..harbour.metal import bend, skin, CONCRETE, STONE, GRATE, pin
from ..waterfront_mesh import rect
from .rain_calendar import turned, bench


def hood(x,s):
    # The panels are folded along a curved ridge. Rain flows into one
    # low valley above the gutter, then out through the pair of columns.
    u=x/7.3
    amp=1.-u*u
    y = .56 + .29*u*u + s*(2.119+.825*amp)
    z = 3.74 + .358*u*u + s*s*(.451 + .499*u*u) - s*(.245+.132*amp)
    return (x,y,z)


def roof(m):
    # A fan of individual solar louvers and a chalk-coloured underside.
    # A narrow standing seam closes the panel joints. The colour shifts
    # at the edge and at the compression ring on the spine.
    xs = np.linspace(-7.3,7.3,33)
    steps=np.linspace(-1.,1.,15)
    for j,(s0,s1) in enumerate(zip(steps[:-1],steps[1:])):
        face = m.hull if j in (0,1,12,13) else m.cobalt
        surface=[[hood(x,t) for x in xs] for t in (s0,s1)]
        skin(m,surface,.077,face)
        if 1<j<12:
            for shift in (.34,.65):
                seam=[hood(x,s0+shift*(s1-s0)) for x in xs]
                bend(m,seam,.018,.024,m.trim,along=(0.,1.,0.))
        seam=[hood(x,s0) for x in xs]
        bend(m,seam,.039,.057,m.bronze if j in (1,2,7,12,13) else m.slate,along=(0.,1.,0.))
    for x in xs[::4]:
        seam = [hood(x,t) for t in steps]
        bend(m,seam,.083,.088,m.bronze,cut=.012)
        below=[(a,b,z-.124) for a,b,z in seam]
        bend(m,below,.152,.179,m.tire,cut=.031)
        for j in (-1,1):
            bend(m,[(a+.069*j,b,z-.183) for a,b,z in seam],.033,.06,m.steel,cut=.008)
    for s in (-1,1):
        edge = [(x,y,z-.067) for x,y,z in [hood(v,s) for v in xs]]
        bend(m,edge,.149,.23,m.tire,along=(0,1,0),cut=.032)
        bend(m,[(x,y+s*.068,z) for x,y,z in edge],.049,.174,m.brass,along=(0,1,0),cut=.013)
        bend(m,[(x,y+s*.075,z-.016) for x,y,z in edge],.053,.035,m.warm,along=(0,1,0))
        # Exposed timber carries the soffit. The lamellae cast a sharp
        # crescent of shadow across the seating during the day.
        for t in (.21,.28,.35,.42,.49,.56,.63,.7,.77,.84,.91):
            beam = [(x,y,z-.145) for x,y,z in [hood(v,t*s) for v in xs]]
            bend(m,beam,.061,.168,m.wood if t==.49 else m.timber,along=(0,1,0),cut=.011)
    for t in (0.,.162):
        seam=[(x,y,z-.141) for x,y,z in [hood(u,t) for u in xs]]
        bend(m,seam,.242,.244,m.slate,along=(0.,1.,0.),cut=.039)
        bend(m,[(x,y,z-.119) for x,y,z in seam],.165,.069,m.bronze,along=(0.,1.,0.),cut=.018)
    # Use a coarse but folded collision canopy.
    for s0,s1 in zip(steps[::2],steps[2::2]):
        skin(m,[[hood(x,s) for x in xs[::4]] for s in (s0,s1)],.232,-1,True)


def fork(m,x):
    y = 1.24
    foot=m.moved(x,y)
    foot.taper(0,0,-.076,.935,.917,.225,[(0.,0.),(.215,0.),(.28,.08),(.76,.178)],STONE)
    foot.rim(0,0,.113,.948,.938,.057,.226,.059,m.bronze)
    foot.taper(0,0,.66,.619,.589,.155,[(0,0.),(.14,.008),(.228,.077)],m.tire)
    foot.rim(0,0,.81,.565,.536,.052,.141,.065,m.brass)
    foot.box(0,0,.359,.796,.826,.914,-1,True)
    for j in (-1,1):
        for k in (-1,1):
            pin(foot,j*.293,k*.282,.19,.047)
    # The two arms grow out of a common socket but pass either side of
    # a revealed bronze drain tube. Its mouth terminates in the valley.
    target=hood(x,.155)
    m.beam((x,y,.66),target,.177,m.bronze,n=20)
    for side in (-1,1):
        t=-.891 if side<0 else .915
        u,v,z=hood(x,t)
        chain=[(x,y+.105*side,.691),(x,y+.147*side,1.656),
               (x,y+.238*side,2.214),(x,y+.392*side,2.621),
               (x,y+.667*side,2.968),(x,y+1.01*side,3.232),
               (x,y+(v-y)*.655,3.472),(x,y+(v-y)*.881,z-.398),
               (u,v,z-.127)]
        sizes=[.381,.283,.253,.24,.24,.23,.206,.165,.109]
        bend(m,chain,sizes,[.245,.201,.189,.195,.271,.246,.179,.144,.083],m.hull,cut=.034)
        for j in (-1,1):
            l=[(a+j*w*.5,b,c) for (a,b,c),w in zip(chain,sizes)]
            bend(m,l,.062,.081,m.bronze,cut=.011)
            bend(m,[(a+j*.032,b,c) for a,b,c in l],.018,.029,m.warm)
        for i in range(5):
            m.beam(chain[i],chain[i+1],.262,-1,.224,True)
        for j in (1,3,6):
            a,b,c=chain[j]
            m.beam((a-.214,b,c),(a+.214,b,c),.095,m.graphite,n=16)
            for h in (-1,1):
                m.section(a,b,c).drum(0,0,h*.217,.036,.036,.026,m.brass,14)


def sit(m,n):
    """Sculpted public pew with slatted back and paired swept cantilevers."""
    m.box(0,.02,.241,n,.627,.506,-1,True)
    m.box(0,.28,.646,n,.161,.533,-1,True)
    for x in (-n*.38,n*.38):
        a=m.moved(x=x)
        a.taper(0,0,-.052,.312,.627,.086,[(0,0),(.138,0),(.22,.055)],m.tire)
        p=[(0,-.122,.06),(0,-.118,.231),(0,-.058,.337),
           (0,.208,.379),(0,.256,.512),(0,.339,.864)]
        bend(a,p,.153,.107,m.bronze,cut=.028)
        a.beam((0,-.288,.341),(0,.26,.358),.109,m.tire,.086)
        for j in (-1,1):
            a.section(j*.082,-.064,.319).drum(0,0,0,.046,.046,.033,m.steel,14)
    for j in range(5):
        m.box(0,-.243+j*.109,.414,n,.098,.081,m.wood if j==1 else m.timber,cut=.021)
    for t in (.0,.119,.238):
        m.box(0,.217+.196*t,.581+t,n,.072,.108,m.wood if t==0 else m.timber,cut=.024)
    for j in (-1,1):
        a=m.moved(j*n*.376)
        bend(a,[(0,-.118,.435),(0,-.098,.546),(0,-.038,.611),(0,.224,.615)],.081,.066,m.steel,cut=.016)
        a.box(0,.09,.646,.088,.212,.031,m.hide,cut=.021)
        m.box(j*(n*.5-.088),-.28,.399,.102,.067,.103,m.bronze,cut=.019)


def lamp(m,x):
    z=hood(x,0.)[2]
    a=m.moved(x,.762,z)
    for j in (-1,1):
        a.drum(j*.462,0,-.351,.032,.032,.669,m.bronze,10)
    a.taper(0,0,-.79,1.486,.318,.104,[(0.,.049),(.06,.009),(.127,0.),(.168,.065)],m.graphite)
    a.rim(0,0,-.723,1.509,.327,.043,.097,.032,m.brass)
    a.box(0,0,-.781,1.298,.158,.063,m.warm,cut=.058,segments=3)
    for j in (-1,1):
        a.box(j*.673,0,-.734,.049,.259,.131,m.bronze,cut=.019)


def loggia(m):
    roof(m)
    for j in (-1,1):
        fork(m,j*3.65)
        sit(m.moved(j*5.27,1.245),1.84)
        sit(m.moved(j*1.43,1.245),2.658)
    for x in (-5.47,0,5.47):
        lamp(m,x)


def lights():
    for x in (-5.47,0,5.47):
        z=hood(x,0.)[2]-.83
        yield dict(id='reading',priority=2,point=[x,.762,z],aim=[0.,0.,-1.],
                   axis=[1.,0.,0.],width_m=1.296,height_m=.157,
                   reach_m=5.1,lumens=907,colour=[1.,.621,.414])



def lantern(m):
    """Recessed kerb light. Its sloping cover sheds rain into the trough."""
    m.taper(0,0,0,.213,.343,.062,[(0.,0.),(.234,.013),(.27,.044)],m.tire)
    m.rim(0,0,.101,.218,.348,.041,.058,.089,m.brass)
    m.box(0,0,.254,.127,.223,.046,m.warm,cut=.026,segments=2)
    for j in (-1,1):
        m.box(j*.082,0,.209,.035,.31,.126,m.steel,cut=.016)


def treewell(m):
    """A shared linden grows from the elevated soil ring above the reservoir."""
    turned(m,[(-.162,2.56),(.089,2.56),(.115,2.53),(.151,2.491)],CONCRETE,56)
    m.ring(0,0,.106,2.561,2.561,.124,.047,m.bronze,56)
    m.ring(0,0,.152,2.432,2.432,.273,.024,GRATE,56)
    turned(m,[(.127,1.771),(.313,1.763),(.389,1.795),(.658,1.873),(.78,1.873)],STONE,56)
    m.ring(0,0,.669,1.912,1.912,.254,.119,m.tire,56)
    m.ring(0,0,.744,1.944,1.944,.32,.081,m.bronze,56)
    m.ring(0,0,.781,1.893,1.893,.24,.045,m.brass,56)
    m.drum(0,0,.786,1.672,1.672,.039,GRATE,56)
    m.ring(0,0,.809,.928,.928,.09,.062,m.steel,40)
    bench(m,1.819,6,visible=(0,1,3,4))
    for t in (90.,270.):
        a=m.moved(yaw=t)
        for k in (-1,1):
            lantern(a.moved(2.17,k*.655,.162))
        for i in range(-4,5):
            bar=a.moved(yaw=i*2.81)
            bar.box(2.146,0,.172,.426,.063,.031,m.slate,cut=.018)
    for k in range(24):
        a=m.moved(yaw=k*15.)
        pin(a,1.827,0,.811,.036)
        a.box(1.735,0,.821,.121,.014,.044,m.steel)
        if k%3==0:
            a.box(1.481,0,.813,.417,.045,.095,m.tire,cut=.017)
            a.drum(1.635,0,.84,.079,.079,.092,m.graphite,12)
            a.drum(1.635,0,.879,.062,.062,.034,m.warm,12)
    m.drum(0,0,.023,2.522,2.522,.26,-1,28,True)
    m.drum(0,0,.314,2.36,2.36,.342,-1,28,True)
    m.drum(0,0,.62,1.881,1.881,.347,-1,28,True)


def bed(m):
    """Self-watering window garden with a teak reading seat at each end."""
    m.taper(0,0,-.203,6.727,1.642,.534,[(0.,.058),(.29,.058),(.369,0.),(.544,.005)],m.tire)
    m.rim(0,0,.124,6.744,1.669,.063,.539,.05,m.bronze)
    m.taper(0,0,.31,6.636,1.581,.469,[(.0,.087),(.11,.072),(.442,0.),(.515,.041)],STONE)
    m.rim(0,0,.666,6.635,1.587,.136,.469,.108,m.bronze)
    m.rim(0,0,.804,6.649,1.604,.238,.472,.081,m.slate)
    m.rim(0,0,.847,6.544,1.499,.037,.387,.056,m.brass)
    m.box(0,0,.817,6.23,1.204,.067,GRATE,cut=.206,segments=3)
    for h in (-1,1):
        a=m.moved(yaw=(1-h)*90.)
        a.box(0,-.768,.47,5.867,.065,.083,m.tire,cut=.027)
        for i in range(-4,5):
            a.box(i*.642,-.793,.465,.481,.024,.031,m.warm)
            a.box(i*.642+.284,-.779,.495,.084,.045,.374,m.bronze,cut=.013)
        sit(a.moved(1.43,-1.116),2.128)
        a.box(2.838,0,.829,.118,1.565,.084,m.steel,cut=.028)
        for j in (-1,1):
            lamp=a.moved(2.826,.681*j,.885,yaw=90)
            lantern(lamp)
        a.box(3.284,0,.38,.122,.555,.463,m.graphite,cut=.059)
        for k in range(5):
            a.box(3.362,0,.242+k*.063,.047,.44,.038,m.slate,cut=.01)
    m.box(0,0,.383,6.611,1.618,.936,-1,True,cut=.474,segments=3)


def quay(m):
    """Narrow free-standing seat between walled plots."""
    sit(m,2.74)
    for j in (-1,1):
        a=m.moved(j*1.496)
        a.taper(0,0,-.071,.325,.931,.142,[(.0,.02),(.149,.0),(.661,.031),(.713,.067)],STONE)
        a.box(0,0,.289,.307,.899,.689,-1,True)
        a.rim(0,0,.137,.345,.951,.067,.131,.069,m.bronze)
        a.box(0,0,.635,.236,.812,.079,m.tire,cut=.101,segments=2)
        a.box(0,-.154,.668,.185,.425,.041,m.bronze,cut=.073,segments=2)
        a.box(0,.185,.688,.162,.195,.065,m.warm,cut=.057,segments=2)

