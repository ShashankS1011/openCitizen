"""Signature wares for an instrument shop on Arden and the adjacent trades."""
from __future__ import annotations

import math

from Tools.sites.city_gen_v2.homes.forms import fern,plate,rotate
from Tools.sites.city_gen_v2.waterfront_mesh import oval,rect


def plinth(p,edge):
    p.box(.0,.0,.027,.871,.475,.054,p.graphite,cut=.123,segments=3)
    p.box(.0,.0,.071,.787,.431,.043,edge,cut=.094,segments=3)
    p.box(.0,.0,.127,.72,.398,.078,p.darkport,cut=.111,segments=3)
    for x in (-.27,.27):
        p.box(x,-.191,.132,.091,.018,.028,p.lit)


def orbiter(p,edge):
    """A tiny archival satellite over an azimuth stand with pleated sail arrays."""
    plinth(p,edge)
    q=p.moved(z=.869)
    p.drum(.0,.077,.439,.024,.024,.682,edge,10)
    p.drum(.0,.076,.172,.127,.127,.069,p.steel,14)
    r=q.elevation()
    r.drum(.0,.0,.0,.178,.178,.391,p.hull,14)
    r.ring(.0,.0,.121,.201,.201,.036,.124,p.slate,14)
    r.drum(.0,.0,.201,.137,.137,.035,p.tire,16)
    r.drum(.0,.0,.225,.106,.106,.022,p.cobalt,14)
    r.ring(.0,.0,.244,.091,.091,.011,.016,p.cyan,14)
    for hand in (-1.,1.):
        q.beam((hand*.119,.0,.0),(hand*.38,.0,.0),.041,p.silver,n=8)
        a=rotate(q,hand*.371,.0,.0,hand*13.)
        a.box(.0,.0,.0,.217,.034,.841,edge,cut=.011)
        for j in range(7):
            z=(j-3)*.112
            a.box(.0,-.019,z,.192,.017,.099,p.cobalt)
            a.box(.0,-.031,z,.021,.008,.09,p.steel)
        q.beam((hand*.146,.0,.104),(hand*.234,-.026,.424),.013,edge)
        q.drum(hand*.231,-.026,.417,.026,.026,.032,p.orange,8)


def pressure(p,slot):
    """A cloth and ceramic storm collar on the clothier's display lift."""
    plinth(p,p.brass)
    p.drum(.0,.0,.319,.031,.031,.342,p.bronze,10)
    p.loft([oval(.0,.0,z,rx,ry,15) for z,rx,ry in (
        (.414,.229,.134),(.451,.236,.147),(.546,.198,.127),
        (.703,.216,.128),(.828,.291,.157),(.902,.284,.129),(.981,.142,.106))],slot)
    p.ring(.0,.0,.949,.206,.16,.039,.079,p.slate,20)
    p.ring(.0,.0,1.004,.202,.158,.046,.039,p.steel,20)
    p.drum(.0,.0,.971,.156,.119,.054,p.darkport,16)
    p.box(.0,-.144,.686,.028,.034,.447,p.steel)
    p.ring(.0,.0,.471,.243,.162,.038,.042,p.graphite,16)
    for s in (-1.,1.):
        a=p.elevation(.247*s,.0,.863)
        a.box(.0,.0,.0,.189,.173,.263,p.armour,cut=.052,segments=3)
        a.box(.0,.009,.127,.128,.107,.025,p.timber,cut=.036,segments=3)
        p.beam((s*.28,.031,.81),(s*.381,.101,.638),.144,slot,n=7)
        q=p.elevation(s*.137,-.127,.764)
        q.box(.0,.0,.0,.176,.147,.061,p.graphite,cut=.03)
        q.box(.0,.02,.034,.098,.02,.012,p.lit)
        for i in range(4):
            q.box((i-1.5)*.031,-.021,.043,.017,.02,.015,p.steel)
    p.beam((.173,.059,.859),(.189,.065,1.091),.017,p.graphite)
    p.drum(.191,.063,1.105,.018,.018,.052,p.orange,8)


def wave(p):
    """Physical equalizer pick-ups on a turntable display."""
    plinth(p,p.steel)
    p.box(.0,.0,.307,.726,.248,.284,p.wood,cut=.082)
    p.box(.0,.0,.452,.897,.271,.069,p.tire,cut=.093)
    for j in range(15):
        h=.153+.651*(.45+.305*math.sin(j*.894)+.15*math.cos(j*2.1))
        x=(j-7)*.055
        p.drum(x,.0,.426+h*.5,.019,.019,h,p.bronze if j%2 else p.steel,8)
        p.drum(x,.0,.437+h,.019,.019,.041,p.lit,8)
    plate(p,.0,-.137,.284,.503,.144,.039,p.graphite,.044,2)
    for k in range(7):
        p.box((k-3)*.061,-.159,.284,.027,.021,.049,p.orange if k>4 else p.lit)


def pod(p):
    """A capillary planter mounted on a seed vault with an insect-light lattice."""
    plinth(p,p.steel)
    p.drum(.0,.0,.207,.237,.237,.083,p.graphite,15)
    p.drum(.0,.0,.268,.16,.16,.062,p.brass,16)
    fern(p,.0,.0,.822,3,p.hull,base=.293)
    for j in range(5):
        a=p.moved(yaw=j*72.)
        a.drum(.236,.0,.755,.014,.014,1.083,p.steel,7)
        a.beam((.239,.0,1.124),(.0,.0,1.394),.018,p.silver)
    for z in (.373,1.155,1.29):
        p.ring(.0,.0,z,.271,.271,.03,.032,p.brass,19)
    p.drum(.0,.0,1.282,.234,.234,.039,p.lit,17)
    p.drum(.0,.0,1.341,.252,.252,.092,p.graphite,17)
    p.drum(.0,.0,1.413,.096,.096,.093,p.steel,14)


def chamber(p,flaky):
    """A proofing cylinder with nested thermal bells and ribbed heat fins."""
    plinth(p,p.bronze)
    for z in (.169,1.034):
        p.drum(.0,.0,z,.241,.241,.106,p.steel,16)
        p.ring(.0,.0,z+.033,.249,.249,.026,.029,p.bronze,16)
    for x in (-.291,.291):
        p.box(x,.0,.602,.087,.247,.894,p.slate,cut=.038,segments=3)
        for j in range(8):
            p.box(x,-.13,.323+j*.075,.05,.043,.024,p.timber)
        p.box(x,-.134,.902,.02,.021,.137,p.amber)
    for j in range(3):
        z=.263+j*.243
        p.drum(.0,.0,z,.214,.214,.033,p.brass,16)
        flaky(p,.0,.0,z+.016,j)
        p.ring(.0,.0,z-.023,.182,.182,.015,.02,p.amber,16)
    p.loft([oval(.0,.0,z,r,r,17) for z,r in ((1.091,.201),(1.177,.112),(1.209,.091))],p.bronze)
    p.drum(.0,.0,1.237,.039,.039,.086,p.graphite,9)


def control(p):
    """A fold-out surveying receiver, with its calibration card and aerials."""
    plinth(p,p.brass)
    p.box(.0,.0,.294,.846,.352,.248,p.slate,cut=.064,segments=3)
    a=rotate(p,.0,.006,.476,-11.)
    for s in (-1.,1.):
        q=a.moved(.197*s)
        q.box(.0,.0,.252,.378,.128,.621,p.graphite,cut=.036)
        plate(q,.0,-.067,.25,.346,.559,.03,p.cobalt,.066,4)
        q.elevation(.0,-.088,.311).ring(.0,.0,.0,.122,.122,.012,.014,p.steel,19)
        q.elevation(.0,-.092,.311).ring(.0,.0,.0,.075,.075,.011,.017,p.cyan,16)
        q.box(.0,-.104,.311,.014,.016,.287,p.hull)
        for j in range(3):
            q.box(.0,-.097,.091-j*.028,.194+j*.027,.012,.012,p.orange if j==0 else p.steel)
        p.beam((s*.341,.104,.351),(s*.477,.059,1.279),.017,p.steel,n=7)
    for j in range(4):
        p.box(.162*(j-1.5),-.191,.25,.091,.071,.072,p.tire,cut=.021)


def summit(p,key):
    """The moon, a pair of satellites, a radial generator or a rosette."""
    if key==0:
        p.drum(.0,.0,.10,.417,.417,.103,p.hull,27)
        p.drum(-.225,.063,.166,.336,.336,.166,p.cobalt,26)
        for j in range(19):
            p.moved(yaw=j*360./19.).box(.0,.661,.101,.032,.057+.057*(j%5==0),.024,p.silver)
    elif key==1:
        p.ring(.0,.0,.107,.54,.231,.031,.064,p.brass,26)
        for r in (-1.,1.):
            u=p.moved(yaw=54.*r)
            u.ring(.0,.0,.145+.043*r,.574,.246,.034,.054,p.timber,25)
            u.drum(.543,.0,.144,.127,.127,.103,p.lit if r>0 else p.hull,13)
        p.drum(.0,.0,.208,.162,.162,.106,p.brass,16)
    elif key==2:
        for j in range(8):
            u=p.moved(yaw=j*45.)
            u.beam((.0,.231,.094),(.163,.681,.111),.113,p.slate)
            u.box(.103,.468,.169,.014,.238,.029,p.orange)
        p.drum(.0,.0,.113,.243,.243,.114,p.hull,18)
        p.drum(.0,.0,.161,.183,.183,.096,p.cobalt,16)
    else:
        for j in range(6):
            a=p.moved(yaw=j*60.)
            a.ring(.0,.315,.136,.134,.323,.04,.058,p.brass,16)
        p.drum(.0,.0,.151,.141,.141,.098,p.lit,12)
