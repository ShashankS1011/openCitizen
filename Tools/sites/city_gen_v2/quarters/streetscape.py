"""Sections of the port, mercantile and old-quarter passage kits."""
from math import cos, pi, sin, tau

from ..harbour.metal import CONCRETE, GRATE, STONE, bend, skin
from ..waterfront_mesh import rect


def quay(m):
    # Short planks fastened between marine rails. No continuous centre stripe.
    m.box(0, 0, -.037, 4., 3.8, .154, -1, True)
    m.box(0, 0, -.018, 4., 3.8, .044, m.black)
    for i in range(16):
        stagger = (.44, -.32, .123, -.956, 1.133, -.41, .862)[i % 7]
        x = (i-7.5)*.25
        for j, (a,b) in enumerate(((-1.54, stagger), (stagger, 1.54))):
            w = b-a-.012
            m.loft([rect(x, (a+b)*.5, z, .241-u, w-u, .015)
                    for z, u in [(0., 0), (.033, 0), (.041, .017)]],
                   m.woodgrain if (i-3*j)%9 == 1 else m.timber)
            for y in (a+.069, b-.069):
                m.drum(x, y, .041, .016, .016, .004, m.tire, n=8)
    for side in (-1, 1):
        a = m.moved(yaw=(1-side)*90)
        a.box(0, 1.567, .02, 4., .049, .046, m.steel)
        a.box(0, 1.75, .016, 4., .282, .025, GRATE)
        for i in range(14):
            x = (i-6.5)*.284
            a.box(x, 1.744, .027, .096, .302, .029, m.tire)
            if i in (2,3,4):
                a.box(x, 1.75, .043, .048, .229, .007, m.cyan)


def paving(m):
    # Split limestone, two different running bonds and a drain against one side.
    m.box(0, 0, -.037, 4., 3.8, .154, -1, True)
    m.box(0, 0, -.015, 4., 3.8, .045, m.black)
    for j in range(5):
        y = (j-2)*.669
        starts = [-2.+k for k in range(5)] if j%2 else [-2., -1.5, -.5, .5, 1.5, 2.]
        for i, (l, r) in enumerate(zip(starts, starts[1:])):
            k = i*5-j*2
            value = .037+(k%7)*.001
            m.loft([rect((r+l)*.5, y, z, r-l-.008-u, .658-u, .015+(k%3)*.004, 2)
                    for z, u in ((.0,.0), (value-.007,0.), (value,.022))],
                   STONE if k%9 in (0,3) else CONCRETE)
    for side in (-1, 1):
        a = m.moved(yaw=(1-side)*90)
        a.box(0., 1.787, .018, 4., .221, .04, m.tire)
        a.box(0., 1.701, .039, 4., .03, .009, m.bronze)
        for j in range(8):
            a.box(j*.5-1.75, 1.794, .039, .35, .103, .008, GRATE)
            if (j == 2 or j == 3) and side == -1:
                a.box(j*.5-1.75, 1.78, .044, .287, .019, .005, m.warm)


def riser(m, width):
    # Between levels. An opaque plenum behind a restrained horizontal grille
    # takes the ends of the overhead span, clear of projecting balcony rails.
    # Use a single solid rather than separate fins as the collision hull.
    depth = {4:1.2,6:1.8,8:2.8}[width]
    h, w = 3.54, width
    m.box(0, depth*.5, (h-.024)*.5, w, depth, h+.024, -1, True)
    m.box(0, (depth+.013)*.5, h*.5, w-.04, depth-.134, h-.038, m.graphite, cut=.056)
    for side in (-1,1):
        a = m.moved(y=(1-side)*depth*.5,yaw=90*(1-side))
        for dz in (.09,3.426):
            a.box(0, depth*.5, dz, w, depth, .228, m.tire, cut=.03)
            a.box(0, .023, dz, w-.083, .024, .086, m.bronze)
        for k in range(width//2):
            u = k*2-(w*.5-1)
            a.box(u, .062, 1.749, 1.86, .063, 2.952, m.slate, cut=.029)
            for i in range(10):
                a.box(u, .039, .704 + i*.213, 1.674, .058, .117, m.tire, cut=.018)
                a.box(u, .021, .756+i*.213, 1.685, .029, .021, m.weathered)
            a.box(u, .038, 2.94, 1.46, .061, .235, m.graphite, cut=.02)
            a.box(u+.33, .011, 2.955, .53, .022, .039, m.warm)
            for x in (-.93, .93):
                a.box(u+x, .051, 1.72, .057, .102, 3.202, m.steel, cut=.01)
    for side in (-1., 1.):
        a = m.moved(x=(width-.073)*.5*side, y=depth/2, yaw=side*90)
        for j in range(4):
            a.box((j-1.5)*depth*.191, 0., 1.72, .079, .07, 3.29,
                  a.bronze if j == 0 else a.tire, cut=.019)


def sail(m):
    # A high double-curved fabric canopy falling away from the shop windows.
    # Its pointed edges issue from actual cleats set into the walls.
    def point(x, y):
        return (x*(1.36-.278*(1.-y*y)), y*2.09, 5.038+.64*y*y+.41*x*y-.45*x*x)
    grid = [[point((i-6)/6., (j-10)/10.) for i in range(13)] for j in range(21)]
    # skin expects sections with a consistent XY orientation.
    skin(m, list(map(list,zip(*grid))), .033, m.linen)
    for s in (-1., 1.):
        edge = [point(s, (j-10)/10.) for j in range(21)]
        bend(m, edge, .081, .079, m.cobalt, sides=8)
        edge = [point((i-6)/6., s) for i in range(13)]
        bend(m, edge, .107, .088, m.tire, sides=8, along=(0.,1.,0.))
        for x in (-1., 1.):
            u,v,z = point(x,s)
            m.box(u,v,z,.235,.51,.31,m.steel,cut=.045)
            m.box(u,v,z,.235,.51,.31,-1,True)
    for x in (-.073, .073):
        bend(m,[point(x, (j-10)/10.) for j in range(21)],.061,.061,m.bronze,sides=8)
    for s in (-1., 1.):
        _,y,z = point(0.,s*.46)
        m.beam((0,y,z),(0,y,z-.32),.06,m.tire,n=8)
        m.drum(0,y,z-.36,.243,.243,.145,m.cobalt)
        m.drum(0,y,z-.439,.181,.181,.026,m.warm)


def coffer(m):
    # Repeated open ribs and barrel vault. The clerestory splits daylight
    # over the walk instead of covering it with a continuous soffit.
    def xyz(x, t):
        return (x, 2.247*sin(t), 4.47+1.31*cos(t))
    for i in range(5):
        x = (i-2)*.563
        arc = [xyz(x, (k/26.-.5)*pi) for k in range(27)]
        bend(m, arc, .142, .184, m.steel if i%2 else m.bronze, cut=.021)
        if i%2==0:
            for side in (-1, 1):
                pt = xyz(x, side*pi*.5)
                m.box(*pt, .301, .537, .752, m.tire, cut=.055)
                m.box(*pt, .301, .537, .752, -1, True)
    for j in range(15):
        t = (j/14.-.5)*pi
        p,q = xyz(-1.237,t), xyz(1.237,t)
        m.beam(p, q, .081, m.tire, n=8)
        if j in (1, 13):
            a = m.moved(y=p[1],z=p[2]-.05)
            a.box(0, 0, 0, 2.353, .11, .076, m.bronze)
            a.box(0, 0, -.043, 2.29, .077, .02, m.warm)


def shades(m):
    # Layered sunshades, cable carrier and a route of warm guide lamps.
    for side in (-1.,1.):
        a = m.moved(yaw=0 if side>0 else 180)
        a.box(0, 2.214, 4.488, 2.609, .48, .626, m.tire, cut=.024)
        a.box(0, 2.214, 4.488, 2.609, .48, .626, -1, True)
        a.box(0, 2., 4.584, 2.45, .073, .147, m.bronze)
        for i in range(8):
            x = i*.32 - 1.12
            end = .74-.46*cos(i*.727-.77)
            lower = 4.014 - .43*cos(i*.727-.36)
            a.beam((x, 2.173, 4.42), (x, end, lower), .27,
                   m.sage if i in (0,1) else m.oxide, .084)
            a.beam((x, 2.17, 4.387), (x, end, lower-.04), .055, m.bronze, .06)
        a.box(0, 1.551, 4.13, 2.453, .081, .115, m.tire)
        a.box(0, 1.54, 4.072, 1.869, .054, .015, m.warm)
    for dx in (-1.24,1.24):
        m.beam((dx,2.222,4.715),(dx,-2.222,4.715),.064,m.tire,n=8)


BUILDERS = dict(quay04=quay, shale04=paving, vault=coffer, sail=sail, shade=shades,
                relay04=lambda m:riser(m,4),relay06=lambda m:riser(m,6),relay08=lambda m:riser(m,8))
