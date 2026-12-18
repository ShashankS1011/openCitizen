"""Matched orders for the two facades. Shared springing height and cornice,
individual stones, drip channels, eroded joints and bonded inlays."""
from random import Random

from .sculpt import (STONE, VEIN, SALT, NIGHT, SEA, BRONZE, EDGE, ENAMEL, LAMP,
                     slab, arc, chase, pin, select, cast, cubic)

SPRING = 2.01


def runnels(p, x, y, width, length, inset, seed, metal=False):
    """Scalloped staining under a projecting edge. Keep it on its own stone."""
    r = Random(seed)
    mat = BRONZE if metal else SALT
    for j in range(r.randrange(2,6)):
        side = r.uniform(-.42, .42)*width
        reach = (.21 + r.random()*.75)*length
        w = max(.021, width*r.uniform(.031, .104))
        start = (x+side, y)
        end = (x+side+r.uniform(-.051, .027)*width, y-reach)
        stroke = cubic(start, (start[0]+w*.24,y-reach*.17),
                       (end[0]-w*.19, end[1]+reach*.26), end, 4)
        chase(p, stroke, [w, w*.86, w*.64, max(.013,w*.48), max(.011,w*.23)], inset-.012,
              inset+.0023+j*.0007, mat)


def crown(m, sky):
    # Deep drip cap stepped back from the roof. Dead loads line up
    # with the two cut-stone outriggers on the terminal wall.
    slab(m, 0., 8.13, 13.21, 1.52, -.012, .105, NIGHT, .026)
    slab(m, 0., 9.093, 14.37, .727, -.014, .342, STONE, .053)
    slab(m, 0., 9.419, 14.21, .117, .119, .398, VEIN, .024)
    slab(m, 0., 9.612, 14.744, .211, -.021, .574, NIGHT, .029)
    slab(m, 0., 9.782, 15.061, .258, -.018, .628, VEIN, .041)
    slab(m, 0., 8.705, 13.993, .104, .109, .301, BRONZE, .016)
    for j in range(-13,14):
        x = .469*j
        w = .135 if j%3 else .254
        height = .808 if j%3 else 1.043
        slab(m, x, 8.684-.5*height, w, height, .084, .273, STONE, .028)
        if not j%3:
            slab(m, x, 7.954, .102, .554, .234, .3, EDGE, .014)
    slab(m, 0., 7.449, 12.663, .192, -.01, .397, BRONZE, .028)
    slab(m, 0., 7.539, 12.116, .077, .371, .423, EDGE, .014)
    slab(m, 0., 7.308, 12.092, .087, .078, .313, NIGHT, .015)
    for s in (-1.,1.):
        for j in range(5):
            if j%2==int(sky):
                runnels(m, s*(1.386+j*1.139), 9.323, .281, .483, .342, 47+j+int(s*7))
        for j in range(8):
            slab(m, s*(1.118+.643*j), 7.253, .417, .126, .08, .331, VEIN, .015)
    # Keystones align with the senate dome above. The four brass
    # shoulders climb away from the spandrels towards this centre.
    slab(m, 0., 7.537, 1.377, 2.088, .257, .466, VEIN, .071, .2)
    slab(m, 0., 7.552, 1.061, 1.79, .457, .496, BRONZE, .013, .196)
    pin(m, 0., 7.794, .409, .466, .509, NIGHT, 28, .015)
    select(m, .0, 7.794, 0. if sky else 22.5, .372, .5, .057)
    for s in (-1., 1.):
        slab(m, s*.137, 7.04, .041, .405, .484, .522, EDGE)
    slab(m, 0., 7.02, .063, .533, .488, .538, ENAMEL, .008)


def pier(m, side, sky):
    # The uprights bed directly on the original face. Their scalar
    # projections deliberately differ from the broad crown and plinth.
    p=m.moved(side=side)
    slab(p, 6.576, -.173, 2.081, 17.323, -.018, .109, NIGHT, .039)
    seed=928+int(side*37)+int(sky)*308
    random=Random(seed)
    for j in range(6):
        y=-5.335+j*2.23
        slab(p, 7.245, y, .726, 2.19, .058, .274, STONE if j!=4 else SALT, .032)
        cap=.339+random.uniform(-.008,.011)
        slab(p, 6.013, y, .458, 2.196, .066, cap, STONE, .033)
        if j in (0, 2, 3):
            runnels(p, 6.028, y+1.036, .352, 1.095, cap, seed+j)
        if j in (1, 3):
            runnels(p, 7.402, y+1.04, .168, 1.481, .274, 184+seed+j)
    # Single fluted shaft backed by two thinner sloping members.
    for x,w,h,front in ((7.004, .145, 14.71, .323),
                        (7.584, .205, 15.28, .483),
                        (5.784, .134, 14.76, .462)):
        slab(p, x, .183, w, h, .081, front, VEIN, .025)
    slab(p, 6.597, .018, .583, 14.81, .053, .421, BRONZE, .06)
    slab(p, 6.597, .417, .369, 13.574, .415, .444, NIGHT, .018)
    for k in (-1, 0, 1):
        shaft=6.597+k*.114
        slab(p, shaft, .831, .057, 12.554, .426, .471, EDGE, .014)
        slab(p, shaft, -5.932, .063, .793, .44, .502, SALT, .015)
    for j in range(5):
        y=-5.322+j*2.89
        slab(p, 6.597, y, .557, .188, .421, .49, BRONZE, .017)
        pin(p, 6.597, y, .079, .483, .519, EDGE, 12, .009)
        pin(p, 6.597, y, .037, .509, .535, SEA, 8)
    # Split bronze shutter, held in a limestone band. Leave wide gaps
    # behind the projecting dressings so the reveal can cast a shadow.
    for j in range(4):
        y=-5.099+j*3.378
        slab(p, 7.291, y, .357, 3.119, .263, .302, NIGHT, .014)
        for k in range(8):
            v=y-1.387+.359*k
            block=p.moved(7.291,v,yaw=-14.)
            slab(block,0.,0.,.292,.112,.274,.388, BRONZE if k!=5 else EDGE, .017)
        for z in (-1.442,1.449):
            pin(p,7.281,y+z,.037,.284,.402,EDGE,8)
    for x, y, w, d, cap in ((6.627, 6.977, 2.162, .283,.46),
                             (6.68, 7.283, 2.273, .273,.523),
                             (6.728, 7.71, 2.378, .514,.607),
                             (6.761, 8.084, 2.364, .181,.479)):
        slab(p,x,y,w,d,.034,cap,STONE if d>.25 else VEIN,.036)
    for k in range(3):
        slab(p,6.597+(k-1)*.419,7.727,.258,.196,.602,.647,BRONZE,.021)
    # A single slender raking fin throws a distinct silhouette down
    # each outside edge. The bronze shoe protects its foot in the rain.
    slab(p,7.779,-.19,.228,14.131,-.02,.293,SALT,.029)
    slab(p,7.826,-.172,.154,13.169,.258,.331,BRONZE,.024)


def arch(m):
    # Front face of the stone blocks remains visible through these
    # courses. Broken joints across the iridescent slate infill.
    slab(m, 0., -.077, 11.661, 15.02, -.016, .071, NIGHT, .022)
    for row in range(5):
        y=-4.984+row*1.554
        n=4+row%2
        w=10.355/n
        for j in range(n):
            x=w*(j-(n-1)*.5)
            slab(m, x,y,w-.027,1.531,.056,.103,SEA,.012)
    # The fan of the apse is assembled a stone at a time. Split the
    # dark ceramic voussoirs and bed each on a separate backing.
    pin(m, 0., SPRING, 5.142, .049, .117, SEA, 100)
    for j in range(18):
        path=arc(0., SPRING, 4.049, j*10.+.177, (j+1)*10.-.177, 5)
        chase(m,path,2.19,.098,.142,SEA if j%5 else NIGHT,.018)
    for radius,w,top,mat in ((5.405,.72,.173,NIGHT),(5.091,.099,.303,BRONZE),
                             (5.027,.044,.31,EDGE),(5.761,.162,.32,VEIN)):
        chase(m,arc(0.,SPRING,radius,.0,180.,64),w,.061,top,mat,min(w*.11,.021))
        for side in (-1.,1.):
            slab(m,side*radius,-1.883,w,7.794,.036,top-.003,mat,min(w*.11,.024))
    for j in range(31):
        a=j*180./31.
        rib=arc(0.,SPRING,5.416,a+.133,a+180./31.-.133,4)
        chase(m,rib,.491,.144,.345 if j%5 else .387,VEIN if j%5 else STONE,.036)
    for side in (-1.,1.):
        for j in range(4):
            y=-4.796+j*1.94
            slab(m,side*5.414,y,.488,1.901,.098,.362,VEIN,.034)
            slab(m,side*5.414,y-.85,.378,.054,.346,.392,BRONZE,.007)
        # Small cast patens in the triangular spaces between the
        # round arch and the horizontal transom above it.
        x,y=side*4.987,6.191
        pin(m,x,y,.834,.062,.203,BRONZE,36,.028)
        pin(m,x,y,.739,.163,.224,SEA,36,.014)
        select(m,x,y,17.4*side,.665,.213,.074,VEIN)
        pin(m,x,y,.095,.28,.298,EDGE,12,.008)


def plinth(m, sky):
    slab(m, .0,-7.85,14.516,3.547,-.016,.128,SALT,.054)
    slab(m,.0,-9.686,14.102,.461,-.018,.463,STONE,.051)
    slab(m,.0,-9.376,14.457,.193,-.014,.543,VEIN,.037)
    slab(m,.0,-9.172,14.832,.168,.086,.415,BRONZE,.023)
    for k in range(9):
        slab(m,(k-4)*1.377,-8.798,1.341,.602,.116,.295,STONE,.047)
    slab(m,.0,-8.328,14.121,.321,.031,.472,VEIN,.049)
    slab(m,.0,-7.337,13.762,1.719,.083,.204,NIGHT,.022)
    # The narrow slot is a screened return opening with divided
    # louvres. The angle of the blades is reversed on the other wing.
    for k in range(-3,4):
        x=k*1.617
        for i in range(4):
            y=-7.797+.306*i
            slab(m,x,y,1.498,.129,.195,.358-.027*(i%2),BRONZE,.012)
            slab(m,x,y+.032,1.437,.042,.347-.027*(i%2),.37-.027*(i%2),EDGE,.008)
        slab(m, x+.793,-7.269,.149,1.624,.179,.448,STONE,.024)
        q=m.moved(x,-7.355, yaw=23 if sky else -23)
        slab(q,.0,.0,.151,1.579,.179,.395,VEIN,.015)
    slab(m,-5.674,-7.269,.149,1.624,.179,.448,STONE,.024)
    slab(m,0.,-6.472,13.663,.221,.09,.504,EDGE,.025)
    slab(m,0.,-6.158,13.787,.391,.09,.662,STONE,.054)
    slab(m,0.,-5.883,13.975,.184,.074,.724,VEIN,.028)
    for s in (-1.,1.):
        p=m.moved(side=s)
        slab(p,6.537,-7.31,1.549,1.727,.107,.43,STONE,.059)
        for k in range(3):
            slab(p,6.537+(k-1)*.412,-7.338,.153,1.196,.4,.508,BRONZE,.026)
        slab(p,6.652,-6.318,2.171,.263,.08,.555,VEIN,.049)
        slab(p,6.601,-8.287,2.079,.343,.081,.615,VEIN,.049)
        slab(p,7.564,-7.7,.347,2.559,-.02,.382,SALT,.039)
        for j in range(3):
            x=(1+j)*1.377+.142*s
            runnels(p,x,-8.556,.793,.446,.295,812+j+int(73*s)+29*int(sky))
    for j in range(-4,5):
        slab(m,j*1.364,-9.634,.664,.223,.455,.493,BRONZE,.011)
        slab(m,j*1.364,-9.634,.471,.046,.483,.502,LAMP,.007)



def rebate(m, sky):
    # The thin apron under the cornice carries the upper edge back
    # to the pavilion. The top band tucks under the existing roof lip.
    # Deliberately retain a 33 cm reveal of the original stone beyond it.
    slab(m, .0, 10.85, 16.626, 2.14, -.017, .057, SALT, .013)
    slab(m, .0, 11.553, 16.747, .404, -.021, .158, NIGHT, .019)
    slab(m, .0, 11.809, 16.994, .194, -.023, .282, STONE, .032)
    slab(m, .0, 11.347, 16.691, .082, .045, .194, BRONZE, .017)
    seed=572 if sky else 387
    g=Random(seed)
    w=15.286/7
    for j in range(-3,4):
        x=j*w
        top=.139+g.uniform(-.009,.012)
        slab(m,x,10.537,w-.031,1.484,.039,top,STONE,.022)
        if j in (1,-3 if sky else -2):
            runnels(m,x+g.uniform(-.67,.52),11.235,.973,.893,top,seed+j)
    # Slender cast-bronze vertical returns. Paired bands at the levels
    # where the adjoining wing's lower and upper storeys meet the masonry.
    for side in (-1.,1.):
        p=m.moved(side=side)
        slab(p,8.218,-.083,.349,22.993,-.02,.111,SALT,.025)
        slab(p,8.218,-.26,.181,22.808,.09,.178,BRONZE,.023)
        slab(p,8.218,-.26,.084,22.557,.169,.197,NIGHT,.007)
        for y in (-8.0,-2.25,3.25,8.0):
            slab(p,8.218,y,.442,.341,-.014,.249,STONE,.041)
            slab(p,8.218,y+.071,.367,.058,.228,.268,VEIN,.009)
        for y in (-10.228,9.935):
            slab(p,7.892,y,.52,2.572,-.012,.183,STONE,.037)
        slab(p,7.786,8.857,.725,.965,-.016,.259,STONE,.046)
        slab(p,7.846,8.54,.871,.218,.223,.385,BRONZE,.027)
        slab(p,7.638,-9.458,.881,.742,-.017,.294,STONE,.039)
    # Well-worn footing. Joint locations are offset from the lower lights
    # to keep their housings on full stones. Darker replacement at one end.
    slab(m,.0,-10.832,16.022,2.376,-.026,.075,SALT,.026)
    slab(m,.0,-11.771,16.781,.441,-.014,.259,NIGHT,.043)
    slab(m,.0,-11.522,16.894,.153,-.021,.374,STONE,.029)
    for i in range(-3,4):
        x=2.181*i
        cap=.174+g.uniform(-.014,.008)
        slab(m,x,-10.632,2.15,1.584,.043,cap,SALT if i==(-3 if sky else 2) else STONE,.031)
        if i%2==int(sky):
            runnels(m,x+g.uniform(-.24,.21),-9.908,1.35,1.264,cap,seed+97+i)
    slab(m,.0,-10.064,15.254,.189,-.019,.293,VEIN,.033)
    slab(m,.0,-9.935,15.292,.091,.074,.336,BRONZE,.015)




def returns(part, sky):
    # Continue the two stone spandrels of the curved wing around its
    # inside cheek. This portion is visible obliquely across the pool.
    # The slab, the plinth and the projecting roof each stop at a
    # different distance from the face. Respect their individual reveals.
    side=-1. if sky else 1.
    q=part.moved(x=9.*side,yaw=90.*side,side=side).elevation()
    slab(q,1.566,-.055,2.048,23.647,-.022,.081,SALT,.019)
    for y,h in ((-10.03,3.9),(-5.225,5.594),(.5,5.73),
                (5.737,4.463),(9.94,3.932)):
        slab(q,1.587,y,1.833,h-.038,.034,.114,STONE,.025)
    slab(q,.645,-.05,.255,23.781,-.014,.211,VEIN,.032)
    slab(q,2.401,-.035,.147,23.73,-.017,.16,BRONZE,.021)
    for k in (-1,0,1):
        slab(q,1.534+.327*k,-.128,.143,19.937,.076,.17,VEIN,.025)
    for y,h in ((-5.26,4.447),(.5,4.207),(5.62,3.329)):
        slab(q,4.641,y,4.494,h,-.02,.081,NIGHT,.019)
        for k in range(4):
            x=2.983+1.112*k
            slab(q,x,y,1.063,h-.114,.069,.099,SEA,.011)
            slab(q,x-.439,y,.084,h-.123,.084,.194,BRONZE,.017)
            slab(q,x-.304,y,.071,h-.127,.084,.147,BRONZE,.014)
        slab(q,6.817,y,.224,h-.038,.062,.195,STONE,.019)
    # Shadow slots under the dressed bands, with alternating weathering.
    for j,(y,w,h) in enumerate(((-7.545,6.48,.724),(-2.25,6.514,1.463),
                                (3.25,6.514,1.463),(7.518,6.48,.772))):
        x=.483+.5*w
        slab(q,x,y,w,h,-.023,.218,STONE,.029)
        slab(q,x,y+.5*h-.063,w-.069,.142,.137,.263,VEIN,.021)
        slab(q,x,y-.5*h+.028,w-.103,.082,.084,.187,NIGHT,.014)
        slab(q,1.554,y,2.163,h+.074,.162,.303,VEIN,.036)
        if j in (1,2):
            runnels(q,1.528,y+.5*h-.029,1.28,.978,.303,1547+j+int(side*11))
            runnels(q,5.614,y+.5*h-.136,.842,.95,.218,1383+j+int(side*8))
    slab(q,1.752,11.718,2.514,.364,-.025,.227,STONE,.031)
    slab(q,2.397,-11.786,3.839,.379,-.021,.264,STONE,.033)
    for y in (-11.434,11.411):
        slab(q,1.743,y,2.537,.165,-.017,.183,BRONZE,.022)
    slab(q,3.378,-9.817,1.589,3.519,-.024,.108,SALT,.033)
    slab(q,3.413,-9.843,1.411,3.254,.081,.141,STONE,.021)



def build(m, sky):
    rebate(m, sky)
    arch(m)
    for side in (-1., 1.):
        pier(m, side, sky)
    crown(m,sky)
    plinth(m,sky)
