"""Trade implements for the weighing hall and the ice company.

The parts tell the same story seen from either direction. A ceramic seal,
a crescent counterpoise and an enamel number of turns repeat on the balance,
storage drums, pressure vessels and the solar pump.
"""
from __future__ import annotations

from math import cos, sin, pi

import numpy as np

from ..kharis_windworks.arcade import keycap, impeller, _silt
from .make import Module, point, solid, path, dye, collar
from .shade import lamp


def dial(p, r, tint, phase=0.):
    """Cast bevel, calibrated exposed ring and a sliver of a pointer."""
    p.pot((0.,0.,0.),[(-.30*r,.92*r),(-.077*r,r),(.041*r,r),(.09*r,.96*r)],
          "bronze",24)
    p.disc((0.,0.,r*.12),r*.919,.089*r,"iron",24)
    p.disc((0.,0.,r*.156),r*.656,.052*r,"slip",20)
    for i,t in enumerate(np.linspace(-133.,133.,19)):
        q = p.place(yaw=t)
        major = i%3==0
        q.tile((0.,.791*r,.181*r),
               (r*(.082 if major else .041),r*(.183 if major else .11),r*.041),
               tint.enamel if i>14 else "brass" if major else "slip",0.,0.)
    q=p.place(yaw=phase)
    q.polygon([(-r*.086,-r*.254),(r*.086,-r*.254),(.0,r*.871)],
              .191*r,.249*r,tint.enamel)
    q.disc((0.,0.,.248*r),.164*r,.077*r,"bronze",10)


def vessel(p, at, r, height, tint, i, open_mouth=False):
    q = p.place(at)
    q.pot((0.,0.,0.),[(z*height,r0*r) for z,r0 in
          [(0.,.717),(.049,.761),(.127,.806),(.42,1.),(.669,.984),(.849,.772),
           (.908,.536),(.974,.536),(.987,.594),(1.,.594)]],
          ("clay","slip","ochre","lagoon")[(i*3)%4],14)
    for z,r0,mat in ((.09,.807,"bronze"),(.433,1.02,tint.enamel),
                     (.497,1.018,"slip"),(.889,.668,"bronze")):
        q.disc((0.,0.,z*height),r*r0,height*.037,mat,14,.001)
    if open_mouth:
        q.disc((0.,0.,height+.001),r*.483,.006,"coal",14,.001)
    else:
        q.pot((0.,0.,height),[(0.,r*.43),(.014,r*.457),(.046,r*.37)],"timber",12)
    if r>.113:
        for sign in (-1.,1.):
            q.tube(path((r*sign*.53,0.,.936*height),(r*sign*1.72,0.,.927*height),
                       (r*sign*1.43,0.,.691*height),(r*sign*.987,0.,.573*height),n=7),
                   .014,"bronze",6)


def thermos(p,c,at,w,tint):
    """A speckled glazed reservoir, split collar and a finned evaporator."""
    q=p.place(at); k=c.place(at)
    prof=[(0.,.872),(.102,.878),(.143,.814),(.196,.784),(.273,.935),
          (.331,1.),(1.338,1.),(1.411,.95),(1.548,.687),(1.592,.618),(1.69,.592)]
    q.pot((0.,0.,0.),[(z,r*w) for z,r in prof],"slip",26)
    k.pot((0.,0.,0.),[(z,r*w) for z,r in ((0.,.858),(.361,1.),(1.41,1.),(1.601,.722))],"sand",10)
    for z,h,r,mat in ((.077,.104,.926,"iron"),(.323,.064,1.043,tint.enamel),
                      (.398,.05,1.021,"brass"),(.772,.059,1.036,tint.enamel),
                      (1.32,.091,1.049,"bronze"),(1.431,.042,.971,"brass"),
                      (1.64,.079,.669,"bronze")):
        q.disc((0.,0.,z),r*w,h,mat,22,.008)
    # Exposed evaporator finning and oxidised copper coil around the waist.
    for i in range(12):
        u=q.place(yaw=30.*i)
        u.tile((w+.006,0.,1.03),(.097,.041,.518),tint.enamel,.018,.004,1)
    t=np.linspace(0.,9.*pi,116)
    v=w+.066
    q.tube(point(v*np.sin(t),v*np.cos(t),.799+.512*t/(9.*pi)),.025,"brass",7)
    q.pot((0.,0.,1.66),[(0.,.247),(.046,.266),(.117,.181),(.175,.142)],"iron",18)
    for i in range(6):
        q.disc((0.,0.,1.861+.071*i),.267-.014*i,.039,"bronze" if i%2 else tint.band,16)
    q.disc((0.,0.,1.974),.133,.611,tint.enamel,12)
    q.disc((0.,0.,2.264),.162,.066,"brass",12)
    q.front(0.,w+.027,.593).tile((0.,0.,0.),(.262,.261,.086),"bronze",.042,.008)
    dial(q.front(0.,w+.091,.593),.115,tint,-44.)
    for u in (-1.,1.):
        handle=q.place((u*(w+.098),0.,.0))
        handle.tube([(-u*.096,0.,.341),(0.,0.,.392),(0.,0.,.681),(-u*.093,0.,.764)],
                    .021,"iron",7)


def balance(a):
    m=Module("beam",(5.206,-2.482,.0),180.)
    p,c=m.visual,m.walk
    tint=dye(a.seed)
    # A live cash desk butts against the left of the stone plinth.
    solid(p,-.61,.61,-.487,.487,-.035,.112,"sand",.017)
    p.tile((0.,0.,.47),(1.132,.841,.797),"timber",.121,.033)
    p.tile((0.,0.,.858),(1.231,.927,.118),"slip",.081,.017)
    solid(c,-.59,.592,-.466,.465,-.017,.918)
    solid(c,-.147,.147,-.322,.119,.911,2.228)
    for i in range(3):
        z=.252+.223*i
        p.tile((0.,.415,z),(.922,.091,.187),"cedar",.041,.009)
        for u in (-.314,.314):
            q=p.place((u,.462,z))
            q.tube([(-.071,0.,0.),(-.067,.036,.016),(.067,.036,.016),(.071,0.,0.)],
                   .011,"bronze",7)
            for x in (-.074,.074):
                keycap(q.front(),x,0.,0.,.018)
        p.tile((0.,.468,z),(.158,.036,.092),tint.enamel,.016)
    p.pot((0.,-.108,.924),[(0.,.226),(.061,.226),(.118,.141),(.197,.106),
          (.876,.061),(.938,.158)],"bronze",18)
    for z,r in ((1.082,.143),(1.516,.096),(1.72,.102)):
        p.disc((0.,-.108,z),r,.074,"brass",16)
    # A working scale hangs from three independent wires at each end.
    pivot=p.place((0.,.008,1.89),pitch=3.4)
    pivot.tile((0.,0.,0.),(1.172,.084,.09),"bronze",.023)
    pivot.tube(path((-.591,0.,-.023),(-.31,.0,.137),(.31,.0,.137),(.591,.0,-.023),n=12),
               .016,"brass",7)
    for sign in (-1,1):
        anchor=pivot.at((sign*.426,0.,0.))
        tray=np.subtract(anchor,(0.,0.,.611))
        pivot.front(sign*.426,0.,0.).disc((0.,0.,0.),.053,.154,tint.enamel,12)
        for t in np.arange(3)*2.*pi/3.:
            p.rod(anchor,tray+[.178*cos(t),.178*sin(t),.031],.006,"brass",6)
        p.pot(tray,[(-.021,.093),(0.,.136),(.043,.205),(.051,.203),(.054,.187)],
              "bronze",19)
        if sign<0:
            p.pot(tray,[ (.05,.163),(.071,.147),(.112,.031)],"clay",17)
        else:
            for x,y in ((-.057,0.),(.069,-.041),(.045,.07)):
                p.disc(tray+[x,y,.094],.048,.097,"brass",8)
    dial(p.front(.0,.064,1.916),.234,tint,29.)
    for x,r in ((-.452,.073),(-.267,.067),(.369,.121)):
        vessel(p,(x,.31,.917),r,.193,tint,round(77*r))
    return m


def ice(a):
    m=Module("separator",(a.setback+1.017,a.y-2.441,-a.drop),90.)
    p,c=m.visual,m.walk
    # Vessel fronts face east. Cross-feed from the compact kitchen
    # stays above the operable workstation and crosses the slit in the roof.
    p,c=(q.place(yaw=180.) for q in (p,c))
    tint=dye(a.seed,True)
    for x in (-.87,.224):
        thermos(p,c,(x,0.,0.),.443,tint)
    for x in (-.87,.224):
        line=path((x,.0,2.248),(x,.0,2.72),(x,.167,2.717),
                  (x,.991,2.694),n=11)
        p.tube(line,.076,"bronze",11)
        p.rod((x,.987,2.694),(x,4.213,2.694),.072,"brass")
        for v in (1.19,2.74,3.817):
            collar(p,(x,v,2.694),(x,v+.142,2.694),.111,tint.enamel)
    # Manifold seats into the bottom of the terrace under the cistern.
    p.tile((-.318,4.147,2.716),(1.454,.348,.176),"iron",.046)
    for y in (.909,3.11):
        p.tile((-.323,y,2.611),(1.421,.113,.078),"timber",.029)
        for x in (-.991,.345):
            p.rod((x,y,2.614),(x,y,3.575),.021,"bronze")
    for z in (1.082,1.227):
        p.rod((-.673,-.263,z),(.214,-.263,z),.039,"bronze",9)
    x,y=a.setback,a.y
    pp,cc=m.bench((0.,0.,-a.drop))
    _coolhouse(pp.place((x+2.97,y-.784,.0)),cc.place((x+2.97,y-.784,.0)),tint)
    _spill(pp,cc,x,y,tint)
    return m


def condenser(a):
    """Street air circuit under the overhanging tank terrace."""
    m=Module("radiator",(a.setback,a.y-2.14,-a.drop),90.)
    p,c=m.visual,m.walk
    tint=dye(a.seed,True)
    # Set the lower stone into the step in ground level along this wall.
    solid(p,-1.243,1.353,.127,.907,-.77,.218,"sand",.042)
    solid(c,-1.214,1.331,.16,.897,-.707,2.038)
    p.tile((.034,.482,1.114),(2.412,.674,1.913),"iron",.129,.047)
    for x in (-1.133,1.202):
        p.tile((x,.572,1.158),(.186,.699,2.015),"clay",.056,.016)
        for z in (.343,1.934):
            p.tile((x,.657,z),(.236,.62,.108),"brass",.02)
    p.tile((-.236,.622,1.019),(1.475,.691,1.459),"bronze",.154,.038)
    impeller(p.front(-.236,.973,1.019),.604,.109,13,tint.enamel)
    for x in (-.971,.502):
        for z in (.471,1.473):
            keycap(p.front(),x,z,.916,.042)
    f=p.front(.806,.821,1.118)
    f.tile((0.,0.,0.),(.431,1.716,.161),"bronze",.043,.012)
    dial(f.place((0.,.531,.091)),.183,tint,-40.)
    for i in range(8):
        f.place((0.,-.714+.132*i,.084),roll=27.).tile(
            (0.,0.,0.),(.359,.094,.117),tint.enamel if i%4==2 else "iron",.017)
    for x in (-.917,-.678,.143,.367):
        p.tube([(x,.719,1.611),(x,.717,2.118),
                (x+.064,.69,2.292),(x+.064,.697,2.842),
                (x+.064,.589,2.959),(x+.064,.237,2.966)],.077,"bronze",10)
        collar(p,(x+.064,.697,2.415),(x+.064,.697,2.517),.12,tint.enamel)
    for z in (1.932,2.839):
        p.brace((-1.023,.778,z),(.529,.778,z),.092,.102,"timber")
    p.tile((-.215,.729,1.824),(1.771,.534,.119),"timber",.032)
    _silt(p,(-.243,.826,1.88),1.229,.281,.053,tint.seed)
    # Roof service valve with a real continuous turn down to the coolant.
    q=p.place((.173,-4.939,a.balcony+a.drop))
    q.tube([(.0,-.341,.981),(.0,.266,.981),(.0,.418,.892),(.0,.424,.334),
            (.0,.422,-.403),(.0,.626,-.572),(.0,2.983,-.572),(.0,4.092,-.572),(.0,4.373,-.711),(.0,4.852,-.784)],.086,"bronze",12)
    q.front(0.,.429,.631).disc((0.,0.,.051),.127,.164,"brass",12)
    ring=q.front(0.,.429,.631)
    t=np.arange(18)*pi/9
    ring.tube(point(.212*np.cos(t),.212*np.sin(t),.159),.022,"clay",8,loop=True)
    for k in np.arange(4)*pi/2:
        ring.rod((0.,0.,.135),(.21*cos(k),.21*sin(k),.159),.016,"brass",6)
    return m


def _coolhouse(p,c,tint):
    """Ceramic hood and exchange manifold around the streamed work counter.
    The actual drawers, taps, prep slot and hand targets remain accessible.
    """
    # In the kitchen frame x runs along the 2.10 m worktop, the operator
    # stands on -Y. Keep the middle clear for hand work.
    p.tile((0.,.088,2.152),(2.188,.534,.14),"timber",.047,.013)
    p.tile((0.,.061,2.23),(2.132,.511,.081),"brass",.031)
    p.loft([point(np.array([1.,-1.,-1.,1.])*sx,[sy,sy,-sy,-sy],z)
            for sx,sy,z in ((1.047,.209,2.23),(.891,.166,2.439),
                            (.529,.132,2.62),(.453,.12,2.651))],"clay",smooth=False)
    p.tile((0.,-.119,2.556),(.851,.141,.096),tint.enamel,.024)
    p.tile((0.,.113,2.779),(.596,.298,.336),"bronze",.062,.013)
    solid(c,-1.07,1.074,-.199,.284,2.121,2.432)
    # Relieved curved insets and small intake shutters conceal the square
    # upper cabinet facing while leaving the free prep surface untouched.
    for i,x in enumerate((-.797,-.284,.235,.758)):
        m=p.place((x,-.042,1.774),yaw=180.)
        m.tile((0.,0.,0.),(.492,.083,.48),"bronze",.05,.013)
        m.tile((0.,.042,0.),(.446,.021,.413),tint.enamel,.083,.004)
        if i==1:
            dial(m.front(0.,.069,.0),.173,tint,-47.)
        else:
            for j in range(4):
                m.place((0.,.081,-.146+j*.093),roll=21.).tile(
                    (0.,0.,0.),(.371,.091,.053),"timber",.013,.003,1)
    for x in (-1.063,1.084):
        p.tube([(x,.06,.748),(x,.046,1.231),(x,.031,2.021),(x,-.075,2.135)],
               .041,"bronze",9)
        for z in (.927,1.395,1.893):
            collar(p,(x,.039,z),(x,.039,z+.088),.056,tint.enamel)
    for x,z in ((-.713,.279),(-.22,.348),(.643,.284)):
        vessel(p,(x,-.229,.935),.092,z,tint,round(93*x),True)
    # The two vessels drain into a continuous, ventilated base.
    q=p.place((-1.904,-1.181,.0))
    q.tile((.0,.0,.062),(1.121,2.211,.162),"bronze",.102,.022)
    q.tile((.0,.0,.114),(1.17,2.097,.075),"iron",.112,.017)
    for s in range(12):
        q.tile((.482,(s-5.5)*.147,.136),(.167,.059,.055),tint.enamel,.013,.004,1)
    solid(c,-2.418,-1.387,-2.262,-.079,-.015,.147)


def _spill(p,c,x,y,tint):
    """Hanging lamps and a dry spice basin on the public side of the bar."""
    for u,v,z in ((x+2.996,y-2.364,2.364),(x+5.496,y-5.728,2.681)):
        p.rod((u,v,z+.16),(u,v,3.713),.014,"bronze",6)
        lamp(p,(u,v,z),1.02)
    # Short insulated service counter. No fixture intrudes into the existing
    # prep position on the north side or the east-west aisle on the south.
    q=p.place((x+2.979,y-3.596,0.),yaw=180.)
    q.tile((0.,0.,.419),(2.151,.647,.921),"timber",.107,.026)
    q.tile((0.,0.,.87),(2.227,.767,.137),"bronze",.138,.019)
    q.tile((0.,0.,.932),(2.14,.744,.053),"slip",.129,.011)
    for i in range(8):
        u=(i-3.5)*.246
        q.tile((u,.325,.403),(.207,.089,.706),tint.enamel if i%4 else "clay",.043,.013)
        keycap(q.front(),u,.663,.371,.024)
    for i,(u,v,r) in enumerate(((-.819,.095,.136),(-.536,.024,.097),(-.752,-.167,.071),
                                (.789,-.083,.112),(.567,.026,.081))):
        vessel(q,(u,v,.958),r,.283+.169*np.sin(12.*i+.267),tint,i,True)
    q.pot((0.,0.,.959),[(0.,.189),(.041,.228),(.155,.413),(.184,.427),
                          (.197,.383)],"clay",24)
    # A heaped layer of red salt with a ribbed metal scoop.
    q.pot((0.,0.,1.151),[(.0,.378),(.04,.297),(.153,.134),(.161,.047)],"ochre",19)
    q.rod((.153,.053,1.213),(.462,.239,1.422),.019,"brass",8)
    solid(c,x+1.882,x+4.074,y-3.951,y-3.225,-.006,.958)
