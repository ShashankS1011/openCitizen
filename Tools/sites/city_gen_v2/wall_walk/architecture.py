"""The three levels of the sandstone houses on the living wall.

Keep the old battlements and triple-arch porch. The working facade
faces the lanes (+Y) inside the city. All dimensions are site metres.
"""
from __future__ import annotations

import math

from ..public_places.medina import rosette
from ..public_places.hoist import reservoir
from . import masonry

NAMES = ("spice","lodge","coppers","survey","weavers","dining")
TITLES = ("SPICE HALL","ROOMS","COPPER WORKS","CHART ROOM","WEAVERS","MINT TEA")
SIGNS = ("KARRAN SPICE","WAYFARER INN","COPPER YARD","WIND ATLAS","INDIGO LOOM","RED LANTERN")
STOPS = (0.,3.98,7.59)
X, Y = 3.932, 3.093
APRON = .164
RADIUS = 1.37


def key(style):
    return "ww01_"+NAMES[style]


def colour(p,style):
    return (p.oxide,p.fabric,p.bronze,p.cobalt,p.indigo,p.wine)[style]


def platform(p):
    """The passenger doors face the street. Each sill stops 15 mm short
    of the skirt, and every tread joins a flush plate inside the arch.
    """
    for i,z in enumerate(STOPS):
        def plate(x0,y0,x1,y1,h=.259):
            p.box((x0+x1)*.5,(y0+y1)*.5,z-h*.5,x1-x0,y1-y0,h,
                  p.sand if i!=1 else p.woodgrain,True)
        edge = 6.746 if i==0 else 7.692 if i==1 else 8.004
        width = 7.716 if i==0 else 7.539
        plate(-width,1.331,X-RADIUS,edge)
        plate(X+RADIUS,1.331,width,edge)
        plate(X-RADIUS,1.331,X+RADIUS,Y-RADIUS)
        plate(X-RADIUS,Y+RADIUS,X+RADIUS,edge)
        p.box(X,Y+RADIUS-.017,z-.042,2.518,.041,.084,p.bronze,True)
        if i==0:
            p.box(.0,4.16,-1.012,15.382,5.602,1.46,p.sand,True,.084)
            # First step nests in a shallow lip of the surrounding apron.
            p.box(.0,9.59,-APRON-.14,3.299,.633,.28,p.sand,True,.037)
            p.box(.0,10.04,-APRON*2-.12,3.045,.471,.24,p.adobe,True,.043)
        else:
            p.box(.0,1.253,z-.254,15.119,.225,.514,p.timber)
        for j in range(8):
            p.box(X+(j-3.5)*.27,Y+1.933,z+.005,.123,.216,.01,p.bronze)
        p.box(X,Y+1.693,z+.008,2.657,.063,.016,p.timber)
    # Square houses. Local shaft back wall and wood-backed runners.
    ceiling = STOPS[-1]+3.37
    p.box(X,Y-RADIUS-.092,ceiling*.5,3.083,.184,ceiling,p.adobe,True)
    for s in (-1.,1.):
        p.box(X+s*(RADIUS+.099),Y,ceiling*.5,.198,2.936,ceiling,p.adobe,True)
        p.box(X+s*(RADIUS+.206),Y,ceiling*.5,.045,2.886,ceiling,p.sand)
    p.box(X,Y,ceiling+.12,3.308,3.246,.24,p.plaster,True,.107)
    p.box(X,Y,ceiling+.25,3.202,3.137,.069,p.timber,cut=.071)
    for i,z in enumerate(STOPS):
        door = p.moved(X,Y+1.453,z,180.)
        next_z = STOPS[i+1] if i<2 else ceiling
        h = next_z-z
        for s in (-1.,1.):
            door.box(s*1.325,.0,1.318,.452,.136,2.637,p.wood,True)
            door.box(s*1.32,-.089,1.336,.159,.126,2.673,p.woodgrain,cut=.016)
            door.box(s*1.116,-.077,1.314,.04,.038,2.632,p.brass)
            for level in (.104,.253,2.336,2.53):
                door.box(s*1.293,-.133,level,.365,.094,.061,p.bronze)
        door.box(.0,.0,(h+2.634)*.5,3.09,.152,h-2.634,p.wood,True)
        door.box(.0,-.096,2.98,2.986,.121,.445,p.sand,cut=.046)
        door.box(.0,-.16,2.98,2.638,.059,.352,p.tire,cut=.029)
        name = ("ARCADE","FLAT","ROOF")[i]
        door.text(f"{i+1}   {name}",.0,-.194,2.98,1.629,.186,p.lit)
        for s in (-1.,1.):
            rosette(door,s*1.087,-.192,2.98,.152,p.brass,p.tire)
        # Right-hand selector and jamb, at the physical panel location.
        door.box(1.366,-.077,1.38,.432,.097,.586,p.bronze,cut=.017)


def pier(p,w,z,top,paint):
    if top<=z:
        return
    p.box(.0,.0,(top+z)*.5,w,.272,top-z,paint,True)
    if z==.0:
        p.box(.0,.0,.164,w,.347,.328,p.sand)
        p.box(.0,.0,.376,w,.315,.084,p.timber)
        p.box(.0,.0,top-.146,w,.326,.174,p.woodgrain)


def screen(p,wide,high,mat):
    """Open lattice. Sun and sight lines reach the fitted room."""
    for side in (-1.,1.):
        p.box(0.,0.,side*(high*.5-.052),wide,.384,.104,p.timber,True)
        p.box(side*(wide*.5-.052),0.,.0,.104,.294,high,p.wood,True)
    for j in range(5):
        x = (j-2)*wide/5.7
        p.box(x,0.,0.,.044,.178,high-.04,p.timber,True)
        p.box(x,0.,high*.14,.067,.193,high*.09,p.brass)
        p.box(x,0.,-high*.16,.067,.193,high*.09,p.bronze)
    for z in (-high*.24,high*.24):
        p.box(0.,0.,z,wide,.194,.042,mat)


def door_head(p,w,h,paint):
    """Shallow brick arch over a straight-sided human opening."""
    r = .5*w
    def pt(t,j):
        a = math.pi*t/16
        return ((r+j)*math.cos(a),h+(.422+j)*math.sin(a))
    for k in range(16):
        edge = .012
        low,high = pt(k+edge,0.),pt(k+1-edge,0.)
        outer,rim = pt(k+edge,.172),pt(k+1-edge,.172)
        for a,b,c,d,mat,depth in ((low,outer,rim,high,p.sand if k%2 else paint,.186),
                                   (outer,(outer[0],h+.63),(rim[0],h+.63),rim,paint,.138)):
            verts = [a,b,c,d]
            u = p.elevation()
            u.loft([[(x,z,t) for x,z in verts] for t in (-depth,depth)],mat,True)
    for s in (-1.,1.):
        p.box(s*(r+.065),.0,h*.5,.13,.392,h,p.sand,True)
        p.box(s*(r+.071),.0,h-.022,.216,.432,.164,p.timber)
        p.box(s*(r+.065),-.206,h*.5,.045,.029,h-.13,p.bronze)


def arcade(p,style):
    accent = colour(p,style)
    for side in (-1.,1.):
        wall = p.moved(7.526*side,4.055,.0,90.)
        pier(wall,5.389,.0,3.731,p.adobe)
        wall = p.moved(4.463*side,6.612,.0)
        pier(wall,6.316,.0,3.731,p.adobe)
        for x in (1.814,3.673,5.584,7.077):
            if side>0 and abs(x-X)<RADIUS+.09:
                p.box(side*x,5.667,3.586,.153,2.324,.242,p.woodgrain,cut=.027)
            else:
                p.box(side*x,4.083,3.586,.153,5.629,.242,p.woodgrain,cut=.027)
        # Low panels below the preserved louvres.
        for k in range(10):
            q = p.moved(side*(1.699+k*.592),6.781,.654)
            q.box(.0,.0,.0,.516,.018,.431,p.timber,cut=.015)
            q.box(.0,.008,.0,.412,.021,.345,p.wood,cut=.014)
    p.box(0.,6.615,3.382,2.633,.282,.719,p.plaster,True)
    door = p.moved(0.,6.612,0.,180.)
    door_head(door,2.32,2.431,p.adobe)
    # Internal wall lining and tile band for the old retaining wall.
    p.box(-2.568,1.489,1.872,10.187,.186,3.744,p.plaster,True)
    p.box(-2.568,1.603,.629,10.187,.062,.484,p.woodgrain)
    for z in (.306,.978):
        p.box(-2.568,1.631,z,10.159,.051,.068,p.timber)
    for k in range(21):
        p.box(-7.32+.469*k,1.64,.619,.432,.021,.395,accent if k%4==1 else p.wood)
    # A carved frame hung from the porch roof, above head height.
    shield = p.moved(.0,9.397,4.151,180.)
    frame = shield.elevation()
    frame.box(.0,.0,-.023,4.137,.819,.176,p.woodgrain,cut=.09)
    frame.box(.0,.0,.061,4.039,.762,.044,p.brass,cut=.09)
    frame.box(.0,.0,.086,3.964,.701,.032,accent,cut=.075)
    shield.text(SIGNS[style],.0,-.108,.066,2.876,.298,p.lit)
    shield.text("ARCADE   01       ROOF   03",.0,-.108,-.189,2.44,.079,p.wall)
    for s in (-1.,1.):
        rosette(shield,s*1.727,-.11,.0,.221,p.brass,accent)
        for k in range(2):
            p.box(s*(1.418+k*.234),9.251,4.023,.074,.389,.487,p.bronze)
        # Same bay number seen from both sides of an entrance.
        rosette(door,s*1.574,-.159,1.976,.27,p.brass,accent)
        rosette(p,s*1.574,6.434,1.976,.27,p.brass,accent)
    p.box(.0,6.442,2.974,2.396,.078,.338,p.wood)
    p.text("STREET",.0,6.386,2.973,1.059,.138,p.warm)
    guide=p.moved(1.752,1.71,2.013,180.)
    guide.elevation().box(.0,.0,.0,1.23,.396,.173,p.timber,cut=.043)
    guide.text("LIFT",.108,-.093,.0,.625,.142,p.lit)
    for s in (-1.,1.):
        guide.beam((-.528,-.095,.0),(-.376,-.095,s*.094),.038,p.brass)
    guide.box(-.383,-.101,.0,.317,.019,.026,p.brass)
    turn = p.moved(.0,6.816,3.305,180.)
    turn.box(.0,.0,.0,2.437,.113,.437,p.bronze,cut=.039)
    turn.box(.0,-.061,.0,2.292,.022,.359,p.tire,cut=.032)
    turn.text(TITLES[style],.0,-.076,.0,1.913,.156,p.lit)
    # Deep soffits, strips of warm light at the lift and counter.
    for x in (-4.349,-.351,4.116):
        p.box(x,5.53,3.515,2.226,.226,.08,p.bronze,cut=.061)
        p.box(x,5.54,3.466,2.144,.175,.024,p.lit,cut=.044)
    for s in (-1.,1.):
        p.box(s*1.28,4.13,.006,.087,4.51,.012,accent)
        p.box(s*1.383,4.13,.006,.053,4.51,.012,p.timber)
    # Two courses around the ground floor mouth of the lift.
    p.box(3.459,4.987,.006,3.524,.089,.012,p.timber)
    p.box(3.201,4.987,.009,2.316,.044,.013,p.brass)


def balcony(p,style):
    q = p.moved(z=STOPS[1])
    accent = colour(p,style)
    top = STOPS[2]-STOPS[1]-.253
    # Open east gallery facing the old city. Its narrow, unbroken eastern
    # edge provides a clear route from the lift into the flat.
    q.box(1.665,3.056,top*.5,.304,3.514,top,p.adobe,True)
    q.box(1.665,7.167,top*.5,.304,.694,top,p.adobe,True)
    q.box(1.665,5.818,2.936,.304,2.024,.634,p.plaster,True)
    door_head(q.moved(1.665,5.818,0.,90.),1.884,2.085,p.adobe)
    # Western bedroom and the salon share an outward-facing loggia.
    q.box(-2.817,7.484,.422,9.083,.299,.844,p.plaster,True)
    q.box(-2.817,7.484,3.022,9.083,.298,.667,p.adobe,True)
    for x0,x1 in ((-7.359,-5.133),(-3.383,-1.435),(.315,1.809)):
        q.box((x0+x1)*.5,7.484,1.756,x1-x0,.287,1.86,p.plaster,True)
    for x in (-4.258,-.56):
        screen(q.moved(x,7.484,1.757),1.75,1.842,accent)
        q.box(x,7.728,2.755,2.487,.649,.14,p.timber,cut=.045)
    q.box(-7.305,4.383,top*.5,.332,6.328,top,p.adobe,True)
    q.box(-1.62,1.391,top*.5,11.495,.187,top,p.plaster,True)
    for side in (-1.,1.):
        q.box(side*7.379,4.448,.547,.328,6.445,1.094,p.adobe,True)
        q.box(side*7.379,4.448,1.13,.401,6.547,.121,p.sand)
    # Upper porch above the three recessed bays.
    q.box(4.567,8.988,.715,5.95,.299,.828,p.sand,True)
    q.box(4.567,8.988,1.127,6.11,.364,.114,p.timber)
    for side in (-1.,1.):
        q.box(7.373*side,8.297,.571,.343,1.722,1.142,p.sand,True)
    for x in (-7.02,-5.676,-4.332,-2.988,-1.644,-.3,1.044):
        q.beam((x,1.332,3.196),(x,8.117,3.196),.162,p.timber,n=8)
    # The stepped wing extends on small timber brackets.
    for x in (2.23,3.875,5.61,7.212):
        q.box(x,7.895,1.579,.139,.139,3.158,p.woodgrain,True,.026)
        q.beam((x,7.87,2.24),(x,7.129,3.094),.079,p.timber)
        for side in (-1.,1.):
            q.beam((x,7.878,2.597),(x+side*.463,7.878,3.108),.092,p.timber)
        for z in (.057,2.221,2.475):
            q.box(x,7.895,z,.194,.194,.096,p.brass)
    q.box(4.674,7.89,3.16,5.832,.178,.149,p.timber)
    q.box(4.664,7.996,3.008,5.828,.089,.206,accent)
    for k in range(7):
        rosette(q.moved(yaw=180.),-2.299-k*.791,-8.052,3.,.112,p.brass,accent)
    # Arched shade for the upstairs rooms with a full-depth sill.
    for j in range(4):
        x = -6.762+j*2.623
        q.box(x,7.681,.876,.107,.096,1.753,p.wood)
        q.box(x,7.764,.839,.178,.163,.24,accent)
    # Lighting and an exterior name plaque.
    q.box(4.456,6.469,3.168,3.184,.142,.111,p.wood)
    q.box(4.456,6.469,3.102,2.954,.064,.032,p.warm)
    q.box(-2.398,7.689,1.871,1.248,.186,1.367,p.wood,cut=.079)
    q.box(-2.398,7.785,1.871,1.143,.092,1.194,accent,cut=.062)
    rosette(q.moved(yaw=180.),2.398,-7.836,1.871,.678,p.brass,p.wood)


def shade(q,x,y,length,depth,h,sag,mat):
    """Small wind ripples across a sagging two-colour awning."""
    def fabric(i,j):
        u,v = i/19.,j/9.
        dip = (4.*u*(1.-u)+v*(1.-v))*sag
        w = .037*math.sin(34.*u+3.*v)*math.sin(math.pi*u)
        return (x+(u-.5)*length,y+(v-.5)*depth,h-dip-.316*v+w)
    for i in range(19):
        for j in range(9):
            vertices = [fabric(i,j),fabric(i+1,j),fabric(i+1,j+1),fabric(i,j+1)]
            colour_idx = q.wall if i in (1,2,16,17) else mat
            q.face(vertices,colour_idx)
            q.face(vertices[::-1],colour_idx)
            if j==8:
                a,b = vertices[3],vertices[2]
                edge = [a,(*a[:2],a[2]-.173),(*b[:2],b[2]-.173),b]
                q.face(edge,colour_idx)
                q.face(edge[::-1],colour_idx)
    for i in (0,19):
        for j in (0,9):
            x0,y0,z = fabric(i,j)
            q.drum(x0,y0,z*.5,.061,.061,z+.14,q.woodgrain,10,True)
            q.drum(x0,y0,z,.093,.093,.152,q.brass,10)
            q.drum(x0,y0,.493,.132,.132,.985,q.sand,10)
        q.beam(fabric(i,0),fabric(i,9),.104,q.wood,n=8)


def rooftop(p,style):
    paint = colour(p,style)
    q = p.moved(z=STOPS[2])
    # A recessed lounge on the roof, beyond the old wall. The wall walk
    # remains in view, with a second parapet at the 0.67 m change in level.
    for side in (-1.,1.):
        q.box(side*7.342,4.621,.528,.387,6.763,1.056,p.sand,True)
        q.box(side*7.342,4.621,1.059,.439,6.867,.112,p.timber)
        q.box(side*7.342,4.621,.767,.423,6.788,.063,p.adobe)
    q.box(-1.758,1.425,.569,11.306,.29,1.138,p.adobe,True)
    q.box(-1.758,1.435,1.146,11.351,.363,.123,p.sand)
    q.box(-2.881,8.866,-3.271,9.112,.167,.632,p.adobe,True)
    q.box(-2.881,8.866,-2.927,9.123,.216,.086,p.timber)
    q.box(.0,7.867,.346,14.726,.318,.692,p.adobe,True)
    q.box(.0,7.861,.702,14.864,.362,.096,p.sand)
    for i in range(11):
        q.box((i-5)*1.391,7.86,.92,.293,.293,.448,p.sand,True)
    q.beam((-7.278,7.861,1.123),(7.278,7.861,1.123),.098,p.woodgrain,solid=True,n=8)
    # Upper edge of the hoist has a stepped weather cap. Survey houses
    # harvest water. Tea rooms and inns have a tiled crown.
    if style in (1,4,5):
        masonry.cupola(p,X,Y,STOPS[2]+3.66,.729,p.sand)
    else:
        reservoir(p,X,Y,STOPS[2]+3.662,1.227 if style!=3 else 1.749,1.018)
        for s in (-1.,1.):
            q.beam((X-.846,Y+s*.419,4.16),(X-1.897,Y+s*.419,4.16),.104,p.brass,n=10)
            q.beam((X-1.897,Y+s*.419,4.16),(X-1.897,Y+s*.419,.226),.104,p.brass,n=10)
            for z in (.78,2.29,3.875):
                q.drum(X-1.897,Y+s*.419,z,.087,.087,.124,p.tire,12)
    q.box(X-1.638,Y,1.62,.189,2.961,3.24,p.sand,True)
    q.box(X+1.638,Y,1.62,.187,2.961,3.24,p.timber,True)
    # The three upper decks have different skyline profiles and uses.
    if style in (0,1,5):
        masonry.cupola(p,-3.734,3.377,STOPS[2]-.03,.631 if style!=1 else .677,p.plaster)
        if style==1:
            masonry.cupola(p,-1.313,3.231,STOPS[2]-.03,.447,p.adobe)
    else:
        reservoir(q,-4.124,2.782,.0,2.202,.943)
        if style!=2:
            reservoir(q,-2.437,2.406,.0,1.654,.577)
    if style in (0,4,5):
        shade(q,-.213,5.122,4.008,3.824,3.586,.271,paint)
    elif style in (1,3):
        shade(q,.891,4.798,2.409,4.272,3.302,.225,paint)
    else:
        # Repair shop has a pergola of weathered salvaged timber.
        for x in (-2.902,1.624):
            for y in (2.434,6.962):
                q.box(x,y,1.594,.141,.139,3.188,p.woodgrain,True)
            q.box(x,4.719,3.168,.148,4.775,.146,p.tire)
        for j in range(14):
            q.box(-.632,2.525+j*.341,3.288,5.232,.252,.141,p.timber)
    # Low bathing lanterns tucked under each parapet cap.
    for x in (-6.282,-3.518,2.117,4.953):
        q.box(x,7.691,.501,.672,.056,.253,p.bronze,cut=.022)
        q.box(x,7.654,.511,.529,.027,.137,p.warm)


def build(p,style):
    masonry.restore(p)
    masonry.porch(p,style)
    platform(p)
    arcade(p,style)
    balcony(p,style)
    rooftop(p,style)
    from .outfit import dress
    dress(p,style)

