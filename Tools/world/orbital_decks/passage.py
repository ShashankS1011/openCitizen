"""Glazed pressure links, open station doors and the shuttle guideway."""
from __future__ import annotations

import math


def threshold(p,width=4.,chamber=True):
    """Cassette accepting a nominal 2.80 m × 3.2 m corridor mouth."""
    h = 5.18 if chamber else 4.06
    for sign in (-1,1):
        x = sign*(width*.5+1.438)*.5
        p.box(x,0.,1.69,width*.5-1.438,.34,3.38,p.graphite,True)
        for face in (p,p.moved(yaw=180.)):
            face.box(x,-.18,1.768,width*.5-1.52,.085,3.13,p.hull,cut=.027)
            face.box(sign*1.47,-.215,1.304,.087,.076,2.61,p.steel)
            face.box(sign*1.47,-.264,1.529,.029,.019,1.79,p.cyan)
            face.box(sign*1.47,-.235,.214,.188,.039,.41,p.tire)
            face.beam((sign*1.46,-.21,2.58),(sign*.993,-.21,3.13),.124,p.steel)
            face.beam((sign*1.46,-.281,2.6),(sign*.993,-.281,3.15),.033,p.cyan)
        p.elevation().box(sign*1.70,1.46,0.,.183,.34,.513,p.tire,cut=.031)
        p.elevation().box(sign*1.70,1.477,.263,.14,.237,.016,p.blue,cut=.018)
        for i in range(4):
            p.box(sign*1.7,-.277,1.414+i*.038,.093,.013,.011,p.cyan)
    p.box(0.,0.,(h+3.15)*.5,width,.46,h-3.15,p.slate,True)
    for face in (p,p.moved(yaw=180.)):
        face.elevation(0.,-.229,3.392).box(0.,0.,.03,width-.02,.464,.078,p.steel,cut=.115)
        face.elevation(0.,-.299,3.392).box(0.,0.,.02,width-.18,.337,.073,p.black,cut=.092)
        face.box(0.,-.318,3.205,1.962,.068,.022,p.white)
        for side in (-1.,1.):
            face.box(side*1.554,-.359,3.392,.154,.021,.052,p.cyan)
        if chamber:
            face.elevation().box(0.,4.274,.241,width-.13,1.16,.124,p.hull,cut=.077)
            face.box(0.,-.314,4.271,width-.43,.043,.422,p.trim)


def rail(p,width,y,style):
    # y plane on the outside of the walking surface
    for x in (-.425*width,.425*width):
        p.beam((x,y,.023),(x,y,.967),.064,p.steel)
        for z in (.084,.482,.908):
            p.beam((x,y,z),(x,y+.174,z),.078,p.graphite)
    p.beam((-width*.5,y,.975),(width*.5,y,.975),.075,style,n=8)
    p.beam((-width*.5,y,.821),(width*.5,y,.821),.025,p.silver,n=6)


def window_wall(p):
    """Four-metre bay on the outside of the pedestrian walk, facing north."""
    p.box(0.,0.,.236,4.,.21,.472,p.slate,True)
    p.box(0.,0.,4.579,4.,.26,1.182,p.slate,True)
    p.window(0.,0.,2.23,4.,3.572)
    for side in (-1,1):
        x = side*1.938
        p.box(x,.0,2.419,.124,.43,4.838,p.graphite,True)
        p.box(x,.218,2.281,.115,.056,4.56,p.steel)
        for z in (1.05,3.687):
            p.box(x,.259,z,.119,.041,.084,p.cyan)
        p.beam((x,-.118,3.63),(side*1.332,-.118,4.33),.22,p.hull)
        p.beam((x,.161,3.76),(side*1.463,.161,4.131),.176,p.steel)
    p.box(0.,.187,.431,3.927,.273,.073,p.steel)
    p.box(0.,.154,.341,3.81,.055,.019,p.amber)
    p.box(0.,.179,4.386,3.88,.2,.436,p.wall)
    p.box(0.,.262,4.169,3.246,.253,.046,p.white)
    p.box(0.,-.205,4.679,3.918,.31,.589,p.hull,cut=.078)
    p.box(0.,-.248,.194,3.852,.29,.32,p.hull,cut=.064)
    # Handrail attached to the interior sill.
    rail(p.moved(yaw=180.),4.,-.341,p.bronze)
    for j in range(7):
        p.box(-.821+j*.274,-.222,4.174,.19,.136,.11,p.trim)


def ribs(p,outer,height,x,concession=False):
    """Carry the ceiling on a cranked steel frame at each change of bay."""
    for s in (-1,1):
        a = (x,s*outer,.022)
        b = (x,s*outer,height-1.43)
        c = (x,s*(outer-1.24),height-.131)
        if not (concession and s<0.):
            p.beam(a,b,.222,p.graphite,.37)
        p.beam(b,c,.244,p.slate,.412)
        p.beam((x,b[1]-s*.133,b[2]-.25),(x,c[1]-s*.31,c[2]-.185),.132,p.steel,.157)
        p.beam((x,b[1]-s*.198,b[2]-.24),(x,c[1]-s*.32,c[2]-.248),.033,p.warm)
        if not (concession and s<0.):
            p.box(x,s*outer,.22,.34,.39,.44,p.graphite,cut=.045)
            p.box(x,s*outer,3.1,.256,.405,.168,p.steel)
    p.box(x,0.,height-.088,.245,2.*outer-2.33,.262,p.slate)
    p.box(x,0.,height-.231,.135,2.*outer-2.59,.045,p.trim)


def exterior_truss(p,length,width,depth,height):
    """Continuous pressure jacket below the internal deck and roof."""
    for s in (-1.,1.):
        x = -length*.5
        y = s*width
        p.beam((x,y,-.36),(-x,y,-.36),.61,p.hull,.64)
        p.beam((x,y,-depth),(-x,y,-depth),.35,p.slate)
        p.beam((x,y,height+.08),(-x,y,height+.08),.42,p.slate)
        p.beam((x,y-s*.25,height+.38),(-x,y-s*.25,height+.38),.232,p.steel,n=8)
        p.beam((x,y,-depth+.206),(-x,y,-depth+.206),.248,p.cobalt)
        n = round(length/2)
        for j in range(n):
            a,b = x+j*length/n,x+(j+1)*length/n
            lo,hi = (-depth,-.44) if j%2 else (-.44,-depth)
            p.beam((a,y,lo),(b,y,hi),.154,p.graphite,.22)
            p.box(a+.2,y+s*.31,-.428,.31,.1,.108,p.black)
            p.box(a+.2,y+s*.381,-.428,.206,.047,.059,p.amber)
        for i in range(2):
            bottom = -depth+.24+.39*i
            p.beam((x,y*.746,bottom),(-x,y*.746,bottom),.28,p.steel if i else p.cobalt,n=8)
            for xx in (-length*.32,0.,length*.32):
                p.beam((xx-.05,y*.746,bottom),(xx+.05,y*.746,bottom),.35,p.graphite,n=8)
    p.box(0.,0.,height+.11,length,2*width-.277,.222,p.graphite)
    p.box(0.,0.,-depth+.032,length,2*width-.277,.135,p.graphite)
    for j in range(round(length/2)):
        x = -length*.5+1.+2*j
        p.box(x,0.,-depth-.109,1.946,2*width-1.27,.24,p.slate,cut=.17)
        p.box(x,0.,-depth-.24,1.537,2*width-2.21,.112,p.trim,cut=.21)
        p.box(x,0.,height+.24,1.969,2*width-1.2,.118,p.hull,cut=.15)
        p.box(x,0.,height+.314,1.646,2*width-1.7,.064,p.trim,cut=.08)
        p.box(x,0.,height+.355,1.212,2*width-2.2,.071,p.slate,cut=.11)


def elevated_link(p):
    """Eight-metre connectors between the original galley and the skyway."""
    p.box(0.,0.,-.232,8.,8.,.464,p.graphite,True)
    p.box(0.,0.,4.224,8.,8.,.332,p.slate,True)
    exterior_truss(p,8.,3.74,1.61,4.306)
    for x in (-3.83,0.,3.83):
        ribs(p,3.776,4.101,x)
    for sign in (-1.,1.):
        y = sign*3.82
        p.box(0.,y,.28,8.,.24,.56,p.slate,True)
        p.window(0.,y,2.08,8.,3.14)
        p.box(0.,y,3.887,8.,.26,.568,p.slate,True)
        p.box(0.,y-sign*.114,.495,8.,.212,.096,p.steel)
        p.box(0.,y-sign*.145,.382,8.,.074,.03,p.warm)
        p.box(0.,y-sign*.34,3.83,8.,.602,.48,p.wall)
        p.box(0.,sign*3.381,3.58,7.76,.092,.059,p.white)
        p.beam((-4.,sign*3.49,1.),(4.,sign*3.49,1.),.092,p.bronze,n=10)
        for x in (-3.83,0.,3.83):
            p.beam((x,sign*3.74,1.),(x,sign*3.49,1.),.064,p.steel)
        p.box(0.,sign*1.633,.003,8.,.089,.007,p.blue)
        p.box(0.,sign*1.806,.004,8.,.033,.008,p.cyan)
        p.box(0.,sign*2.39,4.002,8.,.92,.13,p.wall)
        p.box(0.,sign*1.718,3.984,8.,.1,.132,p.warm)
        for x in (-3.,-1.,1.,3.):
            p.box(x,sign*2.665,.003,1.964,1.527,.008,p.stone,cut=.13)
    for x in (-3.,-1.,1.,3.):
        p.box(x,0.,.004,1.978,3.045,.009,p.deck,cut=.082)
        p.box(x,0.,3.97,1.779,2.742,.205,p.graphite,cut=.197)
        p.box(x,0.,3.849,1.58,2.53,.056,p.wall,cut=.153)
        p.rim(x,0.,3.804,1.316,2.233,.04,.16,.022,p.white)


def gallery(p,*,concession=False):
    """Shared 12 m span. South edge accepts three view or door cassettes.
    The north rail lane remains physically clear for the moving shuttle.
    """
    p.box(0.,0.,-.292,12.,12.,.584,p.graphite,True)
    p.box(0.,0.,5.266,12.,12.,.292,p.slate,True)
    exterior_truss(p,12.,5.747,2.18,5.38)
    for x in (-5.832,-2.,2.,5.832):
        ribs(p,5.765,5.121,x,concession)
    # Continuous viewing ribbon on the rail side.
    p.box(0.,5.756,.324,12.,.34,.648,p.graphite,True)
    p.window(0.,5.79,2.257,12.,3.254)
    p.box(0.,5.792,4.456,12.,.35,1.393,p.hull,True)
    for i in range(6):
        x = -5.+i*2.
        p.box(x,-2.792,.004,1.982,4.146,.011,p.deck,cut=.086)
        p.box(x,-5.292,.007,1.984,.56,.019,p.trim,cut=.046)
        p.box(x,-.249,.007,1.984,.737,.019,p.slate,cut=.047)
        p.box(x,-2.902,4.948,1.944,5.46,.368,p.wall,cut=.183)
        p.box(x,-2.867,4.714,1.581,2.618,.166,p.graphite,cut=.189)
        for j in range(8):
            p.box(x-.61+.174*j,-2.868,4.618,.093,2.331,.074,p.wood,cut=.027)
        for j in range(6):
            p.box(x,-5.47+j*.069,.018,1.65,.036,.027,p.steel)
        p.box(x,-2.761,.011,1.9,2.47,.009,p.carpet,cut=.05)
        for y in (-4.403,-1.308):
            p.box(x,y,4.613,1.896,.135,.13,p.brass)
            p.box(x,y,4.537,1.679,.109,.036,p.warm)
        # North side equipment runs behind a maintenance barrier.
        p.box(x,3.,4.964,1.96,5.025,.24,p.trim,cut=.11)
        p.box(x,3.,4.78,1.43,4.275,.149,p.slate,cut=.145)
        for y in (1.35,4.687):
            p.box(x,y,4.613,1.692,.153,.077,p.white)
    for y in (-4.096,-1.432):
        p.box(0.,y,.016,12.,.107,.016,p.blue)
        p.box(0.,y,.029,12.,.035,.015,p.cyan)
        p.box(0.,y,4.59,12.,.118,.149,p.brass)
    for y in (1.674,4.535):
        p.box(0.,y,.015,12.,.51,.03,p.tire)
        p.box(0.,y,.063,12.,.246,.083,p.steel)
        p.box(0.,y,.115,12.,.167,.053,p.graphite)
    for y in (5.4,):
        p.box(0.,y,.134,12.,.093,.256,p.orange)
        p.box(0.,y,.279,12.,.048,.056,p.amber)
    # Pressure barrier with a single opening. All non-stop bays have a
    # matching window closing this opening.
    for sign in (-1,1):
        x = sign*3.651
        p.box(x,.302,.216,4.698,.174,.432,p.slate,True)
        p.window(x,.31,1.769,4.698,2.708)
        p.box(x,.302,3.215,4.698,.214,.249,p.slate,True)
        p.window(x,.30,3.94,4.698,1.423)
        p.box(x,.302,4.861,4.698,.223,.532,p.hull,True)
        for edge in (1.369,3.69,5.918):
            p.box(sign*edge,.30,2.514,.134,.223,5.029,p.steel,True)
            p.box(sign*edge,.165,1.685,.046,.084,2.49,p.slate)
        p.box(x,.198,1.169,4.61,.067,.039,p.steel)
        p.box(x,.158,1.169,4.59,.024,.023,p.cyan)
    p.box(0.,.296,4.104,2.612,.267,1.997,p.slate,True)
    p.box(0.,.294,3.035,2.61,.18,.174,p.black,True)
    p.box(0.,.158,3.279,2.591,.123,.158,p.steel)
    p.box(0.,.072,3.232,2.349,.069,.053,p.white)


def shutter(p):
    p.window(0.,0.,1.769,2.616,2.711)
    p.box(0.,0.,.214,2.612,.16,.428,p.slate,True)
    p.box(0.,-.096,1.169,2.61,.067,.039,p.steel)
    p.box(0.,-.137,1.169,2.61,.024,.023,p.cyan)


def endcap(p):
    p.box(0.,0.,2.578,12.,.348,5.156,p.graphite,True)
    for i in range(4):
        x = i*3.-4.5
        p.elevation().box(x,2.522,.169,2.86,4.68,.28,p.slate,cut=.266)
        p.elevation().box(x,2.522,.317,2.698,4.5,.17,p.hull,cut=.232)
        p.elevation().rim(x,2.522,.41,2.514,4.243,.049,.191,.048,p.black)
        p.elevation().box(x,2.522,-.201,2.91,4.71,.18,p.trim,cut=.245)
        p.elevation().box(x,2.522,-.314,2.696,4.392,.079,p.cobalt,cut=.178)

