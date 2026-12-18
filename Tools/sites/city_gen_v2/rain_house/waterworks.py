"""A sidereal clock with a three-way distributor. Each glazed receiver
has its own hydraulic lever, measuring scale, drain and matching emblem.
"""
from __future__ import annotations

import math
from random import Random

from . import plan as a
from .craft import arrow,block,courses,grille,lantern,oval,pot,prism,quatrefoil,rosette,rug,sign,tile_band


def paint(p,i):
    return (p.cobalt,p.wine,p.fabric)[i]


def badge(p,x,y,z,r,i):
    """Warp threads, kiln flame and the wind palm, inlaid into the valve."""
    q=p.elevation(x,y,z)
    accent=paint(p,i)
    q.drum(.0,.0,.0,r,r,.028,p.bronze,24)
    q.drum(.0,.0,.018,r*.929,r*.929,.021,accent,24)
    q.ring(.0,.0,.029,r*.983,r*.983,r*.066,.024,p.brass,24)
    def tip(points,mat):
        prism(q,[(u*r,v*r) for u,v in points],.037,.015,mat)
    if i==0:
        for j in (-1,0,1):
            v=j*.376
            tip(((v,.665-abs(v)*.549),(v+.126,.0),(v,-.665+abs(v)*.549),(v-.126,.0)),
                p.linen if j else p.lit)
        for j in (-1.,1.):
            q.box(.0,j*.606*r,.055,r*.916,r*.054,.012,p.brass)
    elif i==1:
        tip(((-.544,-.275),(-.476,.006),(-.173,.203),(.014,.727),(.363,.291),(.481,-.211),
             (.31,-.536),(-.206,-.609)),p.lit)
        tip(((-.194,-.267),(.03,.04),(.248,-.214),(.028,-.626)),p.orange)
    else:
        for j in (-1,0,1):
            tip(((-.041,.0),(j*.532-.187,.353-.166*abs(j)),(j*.661,.656-.357*abs(j)),
                 (j*.522+.121,.232-.21*abs(j))),p.linen)
        q.box(.0,-.188*r,.046,.096*r,.846*r,.018,p.brass)
        q.box(.0,-.611*r,.042,.578*r,.085*r,.021,p.lit)


def bend(p,start,mid,end,r,m,n=8):
    last=start
    for j in range(1,n+1):
        t=j/n
        target=tuple(x*(1.-t)**2+2.*y*t*(1.-t)+z*t*t for x,y,z in zip(start,mid,end))
        p.beam(last,target,r,m,n=11)
        last=target


def flowpipes(p,x,y,z):
    """Joints in the copper rising main and individual tracking bands."""
    for j in range(3):
        q=p.moved(x+(j-1)*.113,y,z)
        q.drum(.0,.0,1.518,.042,.042,3.032,p.bronze,12)
        for h in (.188,1.774,2.643):
            q.drum(.0,.0,h,.063,.063,.121,paint(p,j),11)
            q.drum(.0,.0,h-.073,.066,.066,.029,p.brass,11)
            q.drum(.0,.0,h+.073,.066,.066,.029,p.brass,11)


def clock(p):
    """The panel is physically bolted to the inboard wall and looks north."""
    q=p.moved(a.ROTOR[0],10.686,a.UPPER,180.)
    q.box(-.167,.014,1.539,3.512,.18,3.131,p.hull,True,cut=.041)
    q.box(-.187,-.069,1.536,3.448,.044,2.981,p.slate,True,cut=.011)
    for x in (-1.854,1.441):
        q.box(x,-.073,1.58,.13,.217,3.18,p.timber,True,.023)
        for h in (.244,.937,2.19,2.869):
            q.box(x,-.156,h,.186,.153,.154,p.brass,cut=.019)
    q.box(-.184,-.108,.109,3.397,.24,.238,p.stone,True,.025)
    q.box(-.178,-.079,3.076,3.681,.298,.243,p.woodgrain,True,.057)
    tile_band(q,-.212,-.151,3.036,3.389,.172,p.blue,p.wall,21)
    for i in range(20):
        q.box(-1.716+.163*i,-.14,2.953,.073,.211,.192,p.timber)
    # Hydrostatic head applied to the central selector.
    rotor=q.elevation(y=-.184,z=a.ROTOR[2]-a.UPPER)
    rotor.drum(.0,.0,.0,.756,.756,.18,p.hull,42,True)
    rotor.drum(.0,.0,.085,.657,.657,.115,p.cobalt,40)
    for radius,z,t,d,c in ((.772,.073,.035,.126,p.bronze),(.681,.16,.036,.051,p.brass),
                           (.635,.13,.082,.044,p.sand),(.491,.141,.012,.026,p.brass),
                           (.317,.144,.012,.019,p.brass)):
        rotor.ring(.0,.0,z,radius,radius,t,d,c,42)
    for i in range(36):
        ring=rotor.moved(yaw=i*10.)
        ring.box(.0,.589,.162,.018,.092 if i%3 else .129,.014,p.bronze)
        if i%3==1:
            ring.drum(.0,.727,.126,.022,.022,.031,p.brass,6)
    for i in range(3):
        b=math.radians(90.+i*120.)
        x,z=math.cos(b),math.sin(b)
        plate=rotor.moved(yaw=i*120.)
        plate.box(.0,.413,.151,.061,.193,.028,paint(p,i))
        plate.box(.0,.413,.166,.016,.178,.01,p.lit)
        badge(q,x*.952,-.233,1.326+z*.943,.174,i)
    for j,s in enumerate((-1.,1.)):
        # The narrow handholes have an inset bezel and hand-painted legend.
        m=paint(p,j+1)
        sign(q,s*1.009,-.245,.511,.735,.232,a.NAMES[j+1],p.lit,m)
        q.beam((s*1.179,-.127,.139),(s*1.179,-.127,2.351),.061,p.bronze,n=11)
        bend(q,(s*.514,-.106,1.648),(s*.973,-.123,2.203),(s*1.171,-.132,1.664),.071,p.brass)
    # Adjacent timekeeper has an independent double-ended hand.
    face=q.elevation(-.953,-.198,2.216)
    face.drum(.0,.0,.0,.498,.498,.162,p.bronze,32)
    face.drum(.0,.0,.079,.44,.44,.065,p.wall,32)
    face.ring(.0,.0,.106,.456,.456,.023,.062,p.brass,40)
    for i in range(24):
        face.moved(yaw=i*15.).box(.0,.371,.128,.024,.11 if i%6==0 else .061,.023,p.slate)
    sign(q,.0,-.242,2.598,.948,.237,"INDIGO",p.lit,p.cobalt)
    sign(q,.0,-.166,.342,.916,.272,"DIVERT",p.lit,p.cobalt)
    sign(q,.913,-.184,2.421,.782,.472,"BELL",p.lit,p.fabric,"METER")
    q.box(.883,-.117,1.906,.443,.126,.452,p.bronze,cut=.024)
    quatrefoil(q,.88,-.183,1.909,.182,p.brass,p.cobalt)
    flowpipes(q,-1.553,-.209,.0)
    lantern(q,.016,-.449,2.925,.103,.217,stem=.221)
    # Keep the spinning hand clear of a visitor leaning in to read it.
    q.box(.0,-.228,1.316,.867,.331,.868,-1,True)
    # Direction signs remain readable from the register bridge.
    west=p.moved(-2.951,12.221,a.UPPER,90.)
    sign(west,.0,-.07,1.746,2.523,.434,"DYE   LOFT",p.lit,p.fabric)
    arrow(west,1.044,-.151,1.748,.0,.122,p.lit)
    sign(west,.0,-.069,1.271,2.496,.384,"UPPER   MARKET",p.lit,p.cobalt)
    arrow(west,-1.06,-.156,1.268,180.,.12,p.lit)
    # Outside the arch above the preserved stone lintel.
    q=p.moved(4.646,12.343,a.UPPER,-90.)
    sign(q,.0,-.285,3.114,2.496,.366,"BASINS   AND   TEA",p.lit,p.cobalt)


def selector(p):
    """Local X and Z stay in the dial plane. Zero points up at INDIGO."""
    q=p.elevation()
    q.drum(.0,.0,.0,.153,.153,.142,p.bronze,21)
    q.ring(.0,.0,.053,.293,.293,.031,.069,p.brass,28)
    for j in range(6):
        arm=q.moved(yaw=j*60.)
        arm.box(.0,.189,.073,.037,.194,.061,p.bronze)
        arm.drum(.0,.298,.095,.038,.038,.117,p.timber,9)
    prism(q,[(-.047,-.134),(.047,-.134),(.057,.433),(-.057,.433)],.128,.056,p.brass)
    prism(q,[(-.118,.372),(.0,.693),(.118,.372)],.137,.041,p.lit)
    q.drum(.0,.0,.163,.094,.094,.083,p.brass,13)
    q.drum(.0,.0,.211,.061,.061,.045,p.blue,8)


def sun_hand(p):
    """24 hour hand. Midday is the uppermost hour."""
    q=p.elevation()
    prism(q,[(-.048,-.112),(.044,-.112),(.023,.232),(.0,.392),(-.029,.232)],.011,.037,p.indigo)
    q.drum(.0,.0,.028,.049,.049,.057,p.brass,12)
    q.drum(.0,-.114,.014,.067,.067,.039,p.bronze,14)
    q.drum(.0,-.117,.043,.036,.036,.036,p.lit,12)


def vessels(p):
    """Three visible 5-measure gauges with a top fill and copper drain.
    The meter strength is readable from the moving line and engraved
    numerals. Each tank has a dedicated water mesh and a wet overflow.
    """
    for i,x in enumerate(a.TAPS):
        m=paint(p,i)
        q=p.moved(x,a.PIPE,a.STREET,180.)
        q.box(.0,.023,1.427,1.758,.211,2.824,p.adobe,True,cut=.08)
        q.box(.0,-.137,.209,1.663,1.221,.397,p.deck,True,cut=.079)
        q.box(.0,-.283,.342,1.711,.963,.148,p.stone,True,cut=.065)
        q.rim(.0,-.348,.391,1.692,.824,.069,.124,.08,p.bronze)
        q.box(.0,-.391,.415,1.507,.559,.042,p.slate,cut=.067)
        for j in range(12):
            q.box((j-5.5)*.119,-.603,.442,.083,.083,.027,p.bronze)
        q.box(.0,-.146,1.512,1.664,.142,2.293,p.wall,True,cut=.081)
        for s in (-1.,1.):
            q.box(s*.843,-.181,1.489,.092,.348,2.741,p.timber,True,cut=.031)
            q.drum(s*.747,-.339,1.431,.037,.037,2.065,p.bronze,11)
            for z in (.611,1.634,2.068):
                q.drum(s*.747,-.338,z,.058,.058,.103,m,11)
                q.drum(s*.747,-.339,z-.054,.061,.061,.021,p.brass,11)
        # Each cylinder has a measured sill and a glass front.
        guide=q.moved(.0,-(a.FLOW_Y-a.PIPE),a.FLOOR-a.STREET)
        guide.box(.0,.131,.762,.535,.258,1.463,p.slate,True,cut=.023)
        guide.window(.0,-.148,.694,.511,1.391)
        for z in (.0,1.376):
            guide.box(.0,.011,z,.591,.321,.054,p.bronze,True,.047)
            guide.box(.0,.011,z+.033,.547,.317,.018,p.brass)
        for s in (-1.,1.):
            guide.box(s*.256,.0,.685,.047,.306,1.383,p.bronze,True,.013)
            guide.box(s*.225,-.137,.681,.022,.049,1.389,p.brass)
        for k in range(1,6):
            level=k*a.HEIGHT
            guide.box(-.336,-.108,level,.218,.071,.191,p.cobalt,cut=.016)
            guide.text(str(k),-.356,-.146,level,.124,.147,p.lit)
            guide.box(-.186,-.156,level,.155,.032,.022,p.brass)
            guide.box(.195,-.155,level,.131,.03,.011,p.brass)
            guide.box(-.193,-.156,level-.113,.098,.025,.014,p.stone)
        # Heavy bronze cock and exposed detachable toggle on the left.
        v=guide.elevation(.508,-.028,a.ARM-a.FLOOR)
        v.drum(.0,.0,.0,.193,.193,.204,p.bronze,26,True)
        v.drum(.0,.0,.107,.171,.171,.051,m,24)
        v.ring(.0,.0,.116,.165,.165,.018,.072,p.brass,24)
        for j in range(5):
            v.moved(yaw=j*71.).drum(.0,.148,.157,.013,.013,.057,p.wood,8)
        guide.beam((.482,.0,.677),(.479,.0,1.69),.076,p.bronze,n=13)
        bend(guide,(.479,.0,1.69),(.484,.0,1.806),(.37,.0,1.811),.075,p.bronze)
        guide.beam((.37,.0,1.811),(.141,.0,1.811),.077,p.bronze,n=12)
        bend(guide,(.141,.0,1.811),(.0,.0,1.812),(.0,.0,1.695),.077,p.bronze)
        guide.drum(.0,.0,1.648,.056,.056,.121,p.brass,15)
        guide.drum(.0,.0,1.589,.046,.046,.024,p.tire,15)
        for v in (.102,.591,1.023,1.328):
            guide.drum(.476,.0,v,.051,.051,.083,p.brass,12)
        # The side dial repeats the outlet emblem and shows the local rate.
        badge(guide,-.531,-.027,1.501,.189,i)
        sign(q,.0,-.253,2.673,1.552,.421,a.NAMES[i],p.lit,m)
        q.box(.0,-.229,2.916,1.854,.563,.138,p.woodgrain,cut=.047)
        tile_band(q,.0,-.522,2.921,1.737,.127,m,p.stone,14)
        for s in (-1.,1.):
            q.beam((s*.591,-.162,2.46),(s*.587,-.452,2.899),.068,p.brass)
        lantern(q,.824,-.611,2.457,.094,.192,stem=.337)
        q.beam((.824,-.151,2.91),(.824,-.657,2.909),.044,p.bronze,n=9)
        q.box(-.509,-.362,.977,.253,.137,.079,p.bronze,cut=.023)
        q.beam((-.394,-.411,.994),(-.662,-.411,.991),.097,p.brass,n=10)
        q.beam((-.574,-.406,.918),(-.573,-.533,.657),.075,p.brass,n=9)
        q.drum(-.567,-.521,.654,.066,.066,.042,p.bronze,12)
    rug(p,9.002,12.493,a.STREET,5.89,1.387,3)
    # Named hand taps read laterally down the length of the row.
    for j in range(4):
        p.box(6.03+j*1.962,12.337,a.STREET+.009,.063,2.771,.017,p.brass)
    # Clogged floor drains, with a separate dirt line near the curb.
    p.box(9.203,13.556,a.STREET+.006,6.002,.303,.017,p.bronze)
    for j in range(51):
        p.box(6.27+j*.117,13.548,a.STREET+.02,.086,.242,.013,p.graphite)


def toggle(p):
    """Vertical valve lever. Its visible rotation follows the actual fill."""
    q=p.elevation()
    q.drum(.0,.0,.0,.072,.072,.079,p.brass,12)
    q.box(.0,.151,.0,.048,.307,.063,p.bronze)
    q.box(.0,.296,.025,.109,.188,.139,p.woodgrain,cut=.041,segments=2)
    q.drum(.0,.327,.079,.046,.046,.102,p.lit,11)
    q.drum(.0,.327,.127,.037,.037,.031,p.brass,11)


def water(p):
    """Unit height, floor pivot. Finer volume changes occur at the lip."""
    p.box(.0,.0,.49,.44,.215,.98,p.blue,cut=.032,segments=3)
    p.box(.0,-.006,.989,.444,.22,.021,p.cyan,cut=.022)
    p.box(.0,.0,.968,.451,.227,.014,p.wall,cut=.024)
    for j in range(9):
        p.drum((j-4)*.045,-.106,.46,.005,.005,.85,p.cobalt,6)


def spill(p):
    """A short fluted jet, concentric froth and a vertical core."""
    p.drum(.0,.0,.11,.036,.036,.212,p.blue,11)
    p.ring(.0,.0,.014,.088,.088,.027,.024,p.white,13)
    p.drum(.0,.0,.026,.064,.064,.052,p.cyan,12)
    for j in range(5):
        q=p.moved(yaw=j*72.)
        q.beam((.034,.0,.057),(.106,.0,.116),.009,p.wall,n=6)
        q.drum(.128,.0,.09,.008,.008,.011,p.cyan,6)
        q.drum(.031,.0,.127,.006,.006,.176,p.wall,6)



def mark(p):
    """Sliding brass jaw clips to the outside of the tank. The two index
    lines bracket the whole acceptance window around a numbered division.
    """
    q=p.elevation()
    q.box(.245,.0,.0,.052,.246,.018,p.bronze,cut=.007)
    for side in (-1.,1.):
        q.box(.082,side*.0972,.0,.344,.009,.014,p.lit)
        q.box(.195,side*.0972,.0,.121,.021,.024,p.brass)
    prism(q,[(.286,.0),(.179,.051),(.179,-.051)],.018,.018,p.lit)


def active_job(p):
    """Hinged order rail above the duplicate slips."""
    q=p.elevation()
    q.rim(.0,.0,.0,.549,.97,.018,.034,.026,p.lit)
    prism(q,[(-.072,.549),(.072,.549),(.0,.466)],.015,.017,p.lit)

