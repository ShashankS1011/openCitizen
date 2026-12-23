"""Two small tables. The dining position is the centre of the seat top."""
from __future__ import annotations

from math import cos, radians, sin, tau

from ...nightlane.metal import cubic
from ...waterfront_mesh import oval
from ..verge.hardware import FOOT
from .sail import awning


# The whole bistro setting is angled to the street, including its place settings.
_DX, _DY = .78*cos(radians(16)), .78*sin(radians(16))
COFFEE = ((-_DX, .905-_DY, .46, 106.), (_DX, .905+_DY, .46, -74.))
SUPPER = ((-.835, 1.014, .461, 90.), (.835, 1.014, .461, -90.))


def _petal(m):
    """Wrap a flared back around a spun pedestal, keeping the front open."""
    m.lathe([(FOOT,.203),(.033,.237),(.053,.229),(.082,.134),
             (.115,.087),(.289,.043),(.34,.096),(.366,.21)],m.graphite,18)
    m.ring(0.,0.,.039,.239,.239,.022,.018,m.brass,18)
    m.lathe([(.332,.128),(.376,.262),(.408,.284),(.433,.27)],m.hull,20)
    m.lathe([(.401,.248),(.424,.263),(.452,.248),(.46,.196)],m.fabric,20)
    m.ring(0.,0.,.42,.285,.285,.022,.012,m.brass,20)
    m.drum(0.,0.,.184,.114,.114,.425,-1,8,True)
    m.drum(0.,0.,.405,.277,.277,.11,-1,10,True)

    def shell(section,coat,n=18,solid=False,arc=.904):
        rings = []
        for i in range(n+1):
            t = 2*i/n-1.
            a = t*arc
            h = .934-.181*t*t
            rings.append([(r*sin(a),r*cos(a),z) for r,z in section(h)])
        m.loft(rings,coat,solid)

    def skin(h):
        return [(.227,.362),(.276,.389),(.351,h-.063),(.329,h),(.291,h-.027),(.249,.478)]
    shell(skin,m.hull)
    # Return the bolster slightly before the rolled end of the casting.
    # This also keeps the cut faces of the three trims off the same plane.
    shell(lambda h: [(.221,.497),(.286,.484),(.326,h-.083),(.27,h-.07)],m.fabric,arc=.835)
    shell(lambda h: [(.307,h-.022),(.34,h-.049),(.335,h-.014),(.31,h-.006)],m.brass,arc=.884)
    shell(lambda h: [(.319,h-.102),(.355,h-.109),(.353,h-.087),(.319,h-.078)],m.graphite,arc=.893)
    shell(lambda h: [(.234,.396),(.281,.396),(.338,h),(.27,h)],-1,4,True)


def _demitasse(m):
    m.lathe([(-.003,.054),(.012,.084),(.021,.092),(.027,.088),(.016,.053)],m.enamel,14)
    m.lathe([(.012,.023),(.042,.042),(.091,.055),(.097,.053),(.085,.046)],m.enamel,13)
    m.ring(0.,0.,.091,.056,.056,.009,.008,m.brass,13)
    m.drum(0.,0.,.088,.048,.048,.006,m.wood,13)
    m.cable([(.036,0.,.041),(.067,0.,.041),(.076,0.,.056),
             (.072,0.,.079),(.046,0.,.082)],.012,m.enamel,6)
    m.beam((-.063,-.031,.019),(.089,-.069,.028),.009,m.brass,.005)
    m.drum(-.053,-.034,.02,.022,.013,.007,m.brass,8)


def coffee(m, *, chairs=COFFEE):
    for x,y,_,yaw in chairs:
        _petal(m.moved(x,y,yaw=yaw))
    p = m.moved(0.,.905,yaw=16.)
    # Split bronze lyre stem under a thin-walled timber top.
    # The foot runs across the table, clear of both diners' shoes.
    p.loft([oval(0.,0.,z,r*.55,r,24)
            for z,r in ((FOOT,.218),(.036,.282),(.059,.266),(.094,.134))],m.graphite)
    p.ring(0.,0.,.052,.152,.276,.023,.014,m.brass,24)
    p.drum(0.,0.,.011,.149,.268,.084,-1,10,True)
    for side in (-1.,1.):
        path = cubic((.018*side,0.,.072),(.137*side,-.079*side,.227),
                     (-.068*side,.105*side,.512),(.18*side,0.,.704),10)
        p.cable(path,lambda t: .066+.047*(2*t-1)**2,m.brass,10)
    p.drum(0.,0.,.341,.114,.124,.739,-1,8,True)
    p.lathe([(.664,.221),(.693,.363),(.715,.407),(.728,.41)],m.graphite,32)
    p.ring(0.,0.,.715,.412,.412,.021,.014,m.warm,32)
    p.lathe([(.718,.396),(.729,.416),(.743,.417),(.756,.409)],m.wood,32)
    p.ring(0.,0.,.742,.42,.42,.023,.018,m.brass,32)
    p.ring(0.,0.,.757,.369,.369,.004,.003,m.brass,32)
    p.drum(0.,0.,.712,.416,.416,.088,-1,14,True)
    for side in (-1.,1.):
        _demitasse(p.moved(.261*side,.033*side,.756,yaw=67.*side))
    # An off-centre bud vase with a single coral-coloured spray.
    vase = p.moved(-.039,.208,.756,yaw=26.)
    vase.lathe([(-.003,.039),(.065,.064),(.137,.04),(.18,.02),(.236,.021)],m.enamel,14)
    vase.ring(0.,0.,.232,.024,.024,.006,.013,m.brass,12)
    for i in range(3):
        q = vase.moved(yaw=i*134.)
        h = .46-.056*i
        q.cable(cubic((0.,0.,.193),(0.,0.,.291),(.041,0.,h-.073),(.079,0.,h),6),
                .006,m.fabric,5)
        q.moved(.079,z=h-.022).pitched(22.).lathe(
            [(0.,.007),(.021,.031),(.056,.021),(.082,.005)],m.wine,7)
        q.moved(.014,z=.273).pitched(-32.).lathe(
            [(0.,.005),(.069,.017),(.104,.003)],m.fabric,6)


def _stool(m):
    # Retaining hoops surround a squat, repurposed mooring drum.
    m.lathe([(FOOT,.201),(.053,.234),(.088,.214),(.122,.158),(.306,.169),(.365,.238)],
            m.tire,14)
    for z,r in ((.055,.235),(.314,.204)):
        m.ring(0.,0.,z,r,r,.047,.028,m.bronze,14)
    for i in range(7):
        m.moved(yaw=360*i/7).box(.157,0.,.201,.056,.111,.215,m.orange,cut=.016)
    m.lathe([(.33,.209),(.363,.273),(.417,.272),(.428,.251)],m.weathered,16)
    m.lathe([(.39,.213),(.424,.263),(.45,.251),(.461,.179)],m.hide,16)
    m.ring(0.,0.,.409,.278,.278,.023,.015,m.bronze,16)
    m.drum(0.,0.,.209,.216,.216,.485,-1,9,True)
    m.drum(0.,0.,.403,.272,.272,.116,-1,10,True)


def _bowl(m):
    # A deep bowl with a turned lip and a few visible toppings in the broth.
    m.lathe([(-.002,.067),(.019,.068),(.053,.111),(.122,.142),(.132,.139),(.105,.12)],
            m.enamel,16)
    m.drum(0.,0.,.109,.125,.125,.012,m.orange,16)
    m.ring(0.,0.,.124,.144,.144,.013,.012,m.red,16)
    for j in range(8):
        a = tau*j/8.
        q = m.moved(.061*cos(a),.068*sin(a),.114,yaw=j*137.)
        q.box(0.,0.,0.,.033,.016,.013,m.sage if j%3 else m.enamel,cut=.005)
    for side in (-1.,1.):
        m.beam((-.176,-.042+side*.013,.132),(.163,.081+side*.008,.133),.011,m.bronze,n=6)


def supper(m):
    for x,y,_,yaw in SUPPER:
        _stool(m.moved(x,y,yaw=yaw))
    p = m.moved(0.,1.014)
    p.taper(0.,0.,0.,.444,.874,.098,[(FOOT,.042),(.04,.0),(.091,.057)],m.tire)
    for y in (-.311,.311):
        p.beam((0.,y,.042),(0.,y*.69,.707),.137,m.weathered,.118)
        p.drum(0.,y,.089,.126,.126,.119,m.bronze,10)
        p.box(0.,y*.88,.328,.152,.167,.178,m.orange,cut=.041)
    p.box(0.,0.,.407,.097,.604,.11,m.tire)
    p.solid(0.,0.,.322,.193,.723,.724,cut=.068)
    p.taper(0.,0.,0.,.918,1.091,.159,[(.661,.108),(.706,.0),(.751,.014)],m.bronze,n=4)
    p.taper(0.,0.,0.,.866,1.042,.136,[(.731,.006),(.761,.0)],m.weathered,n=4)
    p.solid(0.,0.,.712,.905,1.082,.098,cut=.136)
    for side in (-1.,1.):
        q = p.moved(.223*side,-.044*side,.761,yaw=90.+90.*side)
        _bowl(q)
        q.drum(.034,.299,.063,.054,.054,.131,m.enamel,10)
        q.ring(.034,.299,.126,.058,.058,.012,.013,m.bronze,10)
        q.drum(.034,.299,.129,.047,.047,.003,m.tire,10)
    carafe = p.moved(-.029,.372,.759)
    carafe.lathe([(0.,.071),(.044,.087),(.227,.086),(.273,.046),(.358,.041)],m.red,14)
    carafe.drum(0.,0.,.344,.049,.049,.068,m.tire,12)
    carafe.cable([(.063,0.,.093),(.132,0.,.127),(.127,0.,.249),(.042,0.,.283)],.028,m.bronze,6)
    awning(m)
