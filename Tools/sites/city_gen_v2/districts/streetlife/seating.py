"""A suspended civic seat and a smaller seat made from a retired cargo skid."""
from __future__ import annotations

from math import sin

from ...nightlane.metal import cubic
from ..verge.hardware import FOOT, ribbon

BENCH = ((-.454, .353, .466, 0.), (.454, .353, .466, 0.))
PERCH = ((-.151, .342, .463, 0.),)


def _fin(m):
    """Curved cast wishbone between the recessed keel and a bolted shoe."""
    m.taper(0., 0., 0., .26, .401, .085,
            [(FOOT, .014), (.037, .0), (.066, .02)], m.graphite)
    m.taper(0., 0., 0., .238, .376, .079, [(.049, .0), (.074, .013)], m.brass)
    for i in (-1, 1):
        path = cubic((0., -.04*i, .055), (.014, -.06*i, .211),
                     (.092, .133*i, .22), (.14, .178*i, .338), 6)
        m.loft([[(x+u, y+v, z) for u,v in ((-.053,-.044),(.053,-.044),(.053,.044),(-.053,.044))]
                for x,y,z in path], m.hull)
        m.cable([(x-.054,y,z) for x,y,z in path], .017, m.brass, 5)
    m.solid(.055, 0., .159, .212, .302, .387, cut=.038)


def _spine(m, back):
    """Return the load to the two feet along the outer skin of the seat."""
    def panel(x, t, offset):
        (_, _), (y,z), (u,v), *_ = back(x)
        return y+(u-y)*t+offset, z+(v-z)*t
    for t, h, depth, coat in ((.12,.195,.036,m.graphite),(.174,.024,.041,m.brass),
                               (.822,.096,.022,m.graphite),(.863,.017,.027,m.arc)):
        def edge(x):
            k = t+.045*(x/.975)**4
            return [panel(x,k,-.011),panel(x,k,depth),panel(x,k+h,depth),panel(x,k+h,-.011)]
        ribbon(m,-.972,.972,edge,coat,20)
    for side in (-1.,1.):
        start = (side*.673,*panel(.673,.212,.023))
        end = (side*.84,*panel(.84,.866,.01))
        m.beam(start,end,.074,m.brass,.036)
        for x,y,z in (start,end):
            f = m.moved(x,y,z,180.).elevation()
            f.drum(0.,0.,0.,.053,.053,.053,m.graphite,12)
            f.drum(0.,0.,.029,.027,.027,.019,m.brass,6)


def bench(m):
    # A single curved rail carries the two independent upholstered shells.
    def keel(x):
        h = .035*(x/.985)**4
        return [(.108+h,.327+h),(.526,.262+h),(.641,.318+h),
                (.608,.401+h),(.112+h,.388+h),(.075+h,.352+h)]

    ribbon(m, -1., 1., keel, m.graphite, 14)
    for z, coat, t in ((.346,m.brass,.041),(.355,m.arc,.012)):
        def seam(x):
            h = .035*(x/.985)**4
            y = .061+h+(.004 if t>.02 else 0.)
            return [(y,z+h),(y+.046,z+h),(y+.046,z+t+h),(y,z+t+h)]
        ribbon(m,-.983,.983,seam,coat,14)

    def back(x):
        # The back kicks out at shoulder height and wraps at both ends.
        y = .627 - .088*(x/.978)**6
        z = 1.024 + .124*(x/.978)**4
        return [(y,.331),(y+.062,.344),(y+.17,z-.098),
                (y+.14,z-.026),(y+.063,z),(y-.004,.469)]
    ribbon(m,-.982,.982,back,m.hull,20)
    ribbon(m,-.964,.964,lambda x: [back(x)[k] for k in (0,1,3,4)],-1,6,solid=True)
    _spine(m,back)
    for j in range(3):
        def slat(x):
            y,z = back(x)[0][0],back(x)[4][1]
            a = y-.049+.021*j
            b = .494+(z-.51)*j/3.
            t = (z-.51)/3.-.009
            return [(a,b),(a+.111,b-.012),(a+.119,b+t-.008),
                    (a+.034,b+t),(a+.014,b+t-.012)]
        ribbon(m,-.94,.94,slat,m.timber,18)
    for side in (-1.,1.):
        _fin(m.moved(side*.626,.381,side=side))
        q = m.moved(side*.454,.353)
        q.taper(0.,0.,0.,.894,.53,.119,
                [(.322,.063),(.38,.012),(.403,.0),(.416,.018)],m.hull,n=4)
        q.taper(0.,0.,0.,.853,.49,.107,
                [(.39,.017),(.43,0.),(.454,.012),(.466,.044)],m.fabric,n=4)
        q.rim(0.,0.,.42,.858,.495,.013,.107,.011,m.brass,3)
        q.solid(0.,0.,.384,.891,.495,.164,cut=.075)
        # The end handgrips sweep out of the rear spar. No centre armrest.
        r = m.moved(side*.984,side=side)
        path = cubic((0.,.573,.723),(.042,.238,.725),(.064,.119,.664),(.007,.195,.387),9)
        r.cable(path,lambda u:.095-.026*sin(u*3.14),m.hull,10)
        r.cable([(x+.036,y,z) for x,y,z in path],.018,m.brass,6)
        r.solid(0.,.396,.533,.127,.398,.372,cut=.05)
        for y,z in ((.561,.715),(.19,.398)):
            ring = r.section(.018,y,z)
            ring.drum(0.,0.,.008,.065,.065,.068,m.graphite,14)
            ring.drum(0.,0.,.046,.046,.046,.024,m.brass,14)
            ring.ring(0.,0.,.059,.032,.032,.009,.012,m.arc,12)


def _bracket(m):
    # A folded leaf spring carries the tray from the rear. Its folded edge
    # and the safety pin remain visible from the pedestrian's side.
    m.taper(0.,0.,0.,.193,.298,.039,[(FOOT,.011),(.04,0.),(.079,.018)],m.tire)
    m.box(0.,0.,.221,.116,.168,.354,m.weathered,cut=.022)
    m.beam((0.,-.017,.087),(0.,-.394,.321),.079,m.oxide,.097)
    m.beam((0.,-.099,.083),(0.,-.257,.311),.046,m.orange)
    m.beam((0.,.073,.323),(0.,-.481,.336),.123,m.graphite,.076)
    m.solid(0.,-.029,.164,.128,.172,.398)
    for z in (.108,.271):
        pin=m.section(-.086,-.024,z)
        pin.drum(0.,0.,.082,.044,.044,.178,m.tire,10)
        for x in (-.013,.178):
            pin.drum(0.,0.,x,.027,.027,.023,m.brass,6)


def perch(m):
    for x in (-.527,.468):
        _bracket(m.moved(x,.547))
    m.taper(0.,.353,0.,1.533,.573,.122,[(.298,.069),(.337,.0),(.397,.019)],m.oxide,n=3)
    m.taper(0.,.342,0.,1.51,.544,.096,[(.374,.023),(.411,.0)],m.weathered,n=3)
    # Replacement planks stop just short of a riveted instrument recess.
    for j in range(5):
        q = m.moved(-.158,.13+j*.106)
        q.taper(0.,0.,0.,1.136-.008*(j%2),.099,.018,
                [(.394,.005),(.449,.0),(.463,.011)],m.woodgrain if j!=3 else m.timber,n=1)
        for x in (-.493,.483):
            q.drum(x,0.,.463,.014,.014,.006,m.tire,6)
    m.solid(-.137,.349,.389,1.215,.548,.148,cut=.071)
    # The worn safety stripe ends at the rolled corners.
    m.box(-.178,.079,.366,1.017,.029,.051,m.orange,cut=.01)
    for j in range(7):
        m.box(-.588+j*.154,.062,.356+.008*(j%2),.019+.003*j,.009,
              .012+.004*(j%3), m.oxide)
    for x in (-.636,.345):
        p = m.moved(x,.573)
        p.beam((0.,0.,.318),(0.,.115,.929),.071,m.weathered,.077)
        p.beam((0.,.018,.418),(0.,.075,.618),.09,m.orange,.082)
        for y,z in ((.049,.536),(.103,.822)):
            pin = p.moved(y=y+.035,z=z,yaw=180.).elevation()
            pin.drum(0.,0.,0.,.034,.034,.048,m.tire,9)
            pin.drum(0.,0.,.026,.019,.019,.013,m.brass,6)
    for j in range(3):
        p = m.moved(-.146,.579+j*.023,.607+.121*j)
        p.box(0.,0.,0.,1.156,.087,.095,m.graphite if j==0 else m.oxide,cut=.029)
        for i in range(4):
            p.box(-.422+i*.282,-.041,0.,.25,.024,.057,
                  m.weathered if j<2 else m.orange,cut=.009)
        for x in (-.493,.491):
            p.elevation(x,-.045).drum(0.,0.,.011,.023,.023,.031,m.brass,6)
    m.solid(-.147,.624,.648,1.147,.108,.546,cut=.034)
    # A field splice, cable ties and a flask in the original cup socket.
    for side in (-.48,-.41,.218):
        path = [(side,.676,.887),(side,.548,.91),(side,.498,.596),(side,.592,.53)]
        m.cable(path,.026,m.tire,6)
    m.cable(cubic((.35,.683,.825),(.524,.722,.892),(.686,.645,.759),(.591,.505,.375),9),
            .027,m.tire,7)
    p = m.moved(.552,.294,.408)
    p.drum(0.,0.,.004,.163,.163,.031,m.tire,14)
    p.ring(0.,0.,.042,.139,.139,.023,.058,m.weathered,14)
    p.lathe([(.013,.089),(.062,.099),(.27,.097),(.296,.052),(.323,.05)],m.hide,12)
    p.drum(0.,0.,.329,.057,.057,.04,m.brass,12)
    for z in (.092,.247):
        p.ring(0.,0.,z,.103,.103,.014,.027,m.graphite,12)
    p.cable([(.063,0.,.1),(.138,0.,.12),(.138,0.,.24),(.064,0.,.262)],.027,m.tire,6)
    p.solid(0.,0.,.112,.212,.21,.264,cut=.059)
