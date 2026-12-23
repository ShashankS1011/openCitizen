"""Weather shrine built into a retired pressure hatch above a quay altar."""
from __future__ import annotations

from math import cos, pi, sin

from ...nightlane.metal import cubic
from ..verge.hardware import FOOT


def _arch(r,n=20):
    spring=1.687
    return [(-r,.773),(r,.773),
            *((r*cos(pi*i/n),spring+r*sin(pi*i/n)) for i in range(n+1))]


def _hood(m):
    # Recessed vaulted shell with a projecting bronze drip edge.
    q = m.elevation(y=.856)
    outline = _arch(.499)
    q.loft([[(x,z,t) for x,z in outline] for t in (0.,.102)],m.graphite)
    q.loft([[(x,z,t) for x,z in _arch(.492,9)] for t in (.001,.092)],-1,True)
    for inner,outer,front,back,coat in (
        (.412,.536,.402,.835,m.weathered), (.419,.551,.366,.462,m.bronze),
        (.438,.492,.348,.395,m.oxide), (.399,.429,.394,.738,m.brass)):
        # All the inner, outer and exposed soffit surfaces are modelled.
        rings = [[(x,y,z) for (x,z),y in ((a,front),(b,front),(b,back),(a,back))]
                 for a,b in zip(_arch(inner)[1:]+_arch(inner)[:1],
                                _arch(outer)[1:]+_arch(outer)[:1])]
        m.loft(rings,coat)
    rings = [[(x,y,z) for (x,z),y in ((a,.37),(b,.37),(b,.83),(a,.83))]
             for a,b in zip(_arch(.41,8)[1:]+_arch(.41,8)[:1],
                            _arch(.53,8)[1:]+_arch(.53,8)[:1])]
    m.loft(rings,-1,True)
    for i in range(13):
        a = pi*i/12
        m.elevation(.474*cos(a),.353,1.687+.474*sin(a)).drum(
            0.,0.,.012,.021,.021,.042,m.brass,6)
    for side in (-1.,1.):
        for h in (.961,1.471):
            m.box(.469*side,.543,h,.189,.422,.093,m.graphite,cut=.036)
            m.box(.469*side,.326,h,.137,.044,.062,m.brass,cut=.018)
            m.elevation(.469*side,.318,h).drum(0.,0.,.018,.026,.026,.053,m.tire,8)


def _dial(m):
    # Compass rose in the original hatch, with a suspended navigator's lens.
    q = m.elevation(0.,.751,1.557)
    q.drum(0.,0.,.026,.338,.338,.074,m.oxide,28)
    q.ring(0.,0.,.061,.35,.35,.034,.045,m.brass,28)
    q.ring(0.,0.,.083,.288,.288,.016,.062,m.bronze,28)
    for i in range(12):
        f=q.moved(yaw=30*i)
        major=i%3==0
        f.box(.296,0.,.088,.109 if major else .063,.017,.042,m.brass)
        if major:
            f.box(.244,0.,.106,.063,.018,.016,m.warm)
    q.ring(0.,0.,.089,.198,.198,.027,.069,m.warm,24)
    q.lathe([(.057,.143),(.092,.162),(.174,.141),(.219,.085),(.239,.031)],m.blue,20)
    q.ring(0.,0.,.164,.158,.158,.029,.019,m.brass,20)
    q.drum(0.,0.,.241,.039,.039,.03,m.warm,14)


def _service_hatch(m):
    """Retain the pressure seal and the old radial vents on the reverse."""
    p = m.moved(y=.853,z=1.669,yaw=180.).elevation()
    p.drum(0.,0.,.005,.343,.343,.013,m.oxide,28)
    p.ring(0.,0.,.012,.32,.32,.022,.014,m.brass,28)
    p.ring(0.,0.,.012,.257,.257,.047,.011,m.weathered,28)
    p.drum(0.,0.,.012,.204,.204,.008,m.tire,24)
    for i in range(10):
        f = p.moved(yaw=36*i)
        f.drum(.231,0.,.018,.015,.015,.011,m.tire,6)
        f.beam((.071,.0,.016),(.181,.036,.016),.01,m.bronze,.014)
    p.ring(0.,0.,.016,.083,.083,.021,.016,m.bronze,14)
    for x in (-.35,.35):
        p.box(x,-.604,.004,.041,.407,.022,m.bronze,cut=.012)
    for z in (-.781,-.426):
        p.box(0.,z,.012,.78,.041,.018,m.weathered,cut=.016)
        for x in (-.351,.351):
            p.drum(x,z,.017,.024,.024,.014,m.brass,6)
    for i in range(4):
        p.box(0.,-.511-.058*i,.006,.456,.024,.023,m.tire,cut=.009)


def _votive(q, h):
    q.lathe([(-.004,.039),(.013,.064),(.048,.069),(.056,.065)],q.bronze,11)
    q.drum(0.,0.,.017+h*.5,.045,.045,h,q.linen,10)
    q.drum(0.,0.,h+.023,.006,.006,.021,q.tire,6)
    q.moved(z=h+.025).pitched(9.).lathe([(0.,.006),(.02,.019),(.065,.003)],q.warm,7)


def _cord(m, x, h, y, tail):
    m.cable(cubic((x,.418,h),(.929*x,y-.03,h-.069),(1.184*x,y+.024,tail+.097),
                  (x,y,tail),8),.013,m.wine,6)
    q=m.moved(x,y,tail)
    q.ring(0.,0.,0.,.029,.029,.024,.047,m.brass,8)
    q.drum(0.,0.,-.022,.015,.015,.106,m.wine,7)
    for i in range(5):
        q.beam((0.,0.,-.054),(.014*(i-2),.006*(i%3),-.139+.006*i),.009,m.wine,n=5)


def _offering(m):
    q=m.moved(-.046,.327,.835)
    q.lathe([(-.013,.073),(.033,.097),(.056,.141),(.096,.167)],m.bronze,16)
    q.ring(0.,0.,.095,.171,.171,.016,.021,m.brass,16)
    q.drum(0.,0.,.098,.147,.147,.024,m.oxide,16)
    for i in range(3):
        q.beam((.033*i-.055,0.,.096),(.072*i-.137,.039,.432-.033*i),.011,m.tire,n=5)
        q.drum(.072*i-.137,.039,.432-.033*i,.008,.008,.018,m.warm,6)
    for x,y,h in ((-.332,.422,.147),(-.372,.236,.094),(-.202,.137,.057),
                  (.281,.427,.124),(.354,.238,.061),(.195,.179,.085)):
        _votive(m.moved(x,y,.835),h)
    # Offerings in the foreground include an old marine medallion and
    # three folded prayer slips tied under a cord, away from the candles.
    for i in range(3):
        m.moved(.052,.135,.837+.008*i,yaw=23.-i*16.).box(
            0.,0.,0.,.138,.072,.009,m.linen,cut=.008)
    m.box(.065,.141,.851,.022,.114,.027,m.wine)
    token = m.moved(-.08,.107,.84)
    token.drum(0.,0.,0.,.041,.041,.013,m.brass,12)
    token.ring(0.,0.,.008,.035,.035,.007,.009,m.bronze,12)


def shrine(m):
    m.taper(0.,.462,0.,1.139,.794,.116,
            [(FOOT,.034),(.128,0.),(.186,.034),(.224,.099)],m.graphite,n=3)
    m.taper(0.,.498,0.,1.039,.693,.101,
            [(.172,.041),(.297,.092),(.621,.022),(.75,.0)],m.oxide,n=3)
    m.taper(0.,.445,0.,1.147,.829,.178,
            [(.676,.113),(.771,.0),(.807,.006),(.835,.052)],m.bronze,n=3)
    m.solid(0.,.466,.384,1.043,.707,.888,cut=.094)
    m.solid(0.,.445,.789,1.133,.809,.092,cut=.096)
    # A faded crimson hanging strip softens the front of the old casing.
    for side in (-1.,1.):
        q=m.moved(side*.376,.169)
        q.beam((0.,.038,.171),(0.,-.011,.724),.054,m.weathered,.068)
        q.box(0.,.0,.431,.079,.076,.064,m.brass,cut=.014)
        for z in (.262,.564):
            q.elevation(y=.013,z=z).drum(0.,0.,.028,.023,.023,.063,m.tire,6)
    cloth=[]
    for i in range(17):
        x=(i-8)*.029
        y=.139+.016*sin(i*1.659)
        z=.248+.069*cos(i*.391)+.011*sin(i*2.391)
        cloth.append([(x,y,z),(x,y+.013,z),(x,.186,.724),(x,.161,.724)])
    m.loft(cloth,m.wine)
    m.cable([r[0] for r in cloth],.015,m.brass,5)
    _hood(m)
    _dial(m)
    _service_hatch(m)
    _cord(m,-.339,2.034,.305,1.431)
    _cord(m,-.295,2.052,.369,1.741)
    _cord(m,.338,2.046,.317,1.506)
    _offering(m)
