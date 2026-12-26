"""Shared street architecture for the public rooms between Meridian buildings."""
from __future__ import annotations

from math import cos, sin, tau

from ..nightlane.metal import BULB, COOL, MINT, cubic, louvres, radial
from . import courtyard
from .public_art import PREFIX, arbours, flight, machinery


def canopy(m, cloth, lamp):
    """Catenary awning fixed to two uprights and a tensioned front spar."""
    for sign in (-1,1):
        x = sign*1.43
        q = m.moved(x,.58)
        q.taper(0,0,0,.48,.56,.082,[(-.012,.03),(.11,0),(.24,.02),(.41,.063)],m.slate)
        q.box(0,0,2.04,.177,.246,3.57,m.graphite,cut=.038)
        q.solid(0,0,1.91,.22,.29,3.84,cut=.035)
        q.box(-sign*.058,-.121,2.49,.045,.018,1.61,m.bronze)
        for z in (.55,1.32,2.85,3.38,3.74):
            q.box(0,0,z,.235,.28,.074,m.steel,cut=.021)
        for y,z in ((-2.54,2.92),(1.22,3.27)):
            m.beam((x,.58,3.75),(sign*2.39,y,z),.065,m.steel,n=8)
            m.beam((x,.58,2.69),(sign*2.39,y,z-.05),.079,m.graphite,n=8)
        m.beam((x,.58,2.29),(x,-.72,2.75),.085,m.bronze,n=6)
    m.box(0,.58,3.39,3.03,.19,.137,m.slate,cut=.035)
    m.box(0,-2.55,2.89,4.91,.095,.115,m.graphite,cut=.025)
    m.box(0,-2.609,2.9,4.53,.024,.032,lamp)
    m.box(0,1.22,3.245,4.87,.104,.088,m.steel)
    # Each narrow membrane has its own rolled hem and is tautest at
    # the hoops. Reverse faces give the cloth a visible underside.
    seams = []
    for j in range(9):
        x = (j-4)*.60
        edge = cubic((x,-2.55,2.93),(x,-1.75,2.79),(x,-.15,3.41),(x,.58,3.49),9)
        edge += [(x,1.22,3.28)]
        m.cable(edge,.033,m.steel if j%2==0 else m.tire,6)
        if seams:
            prev = seams[-1]
            for a,b,c,d in zip(prev,edge,edge[1:],prev[1:]):
                coat = cloth if j not in (2,7) else m.enamel
                m.face((a,b,c,d),coat)
                m.face((d,c,b,a),coat)
            hem = cubic(prev[0],(x-.48,-2.55,2.59),(x-.12,-2.55,2.59),edge[0],7)
            for a,b in zip(hem[1:-1],hem[2:]):
                m.face((hem[0],a,b),coat)
                m.face((hem[0],b,a),coat)
            m.cable(hem,.016,m.bronze,5)
        seams.append(edge)
    for x in (-.96,.96):
        m.beam((x,-.29,2.62),(x,-.29,3.29),.029,m.tire,n=8)
        head = m.moved(x,-.29,2.49)
        head.lathe([(-.08,.144),(.01,.182),(.143,.051)],m.graphite,n=18)
        head.drum(0,0,-.083,.137,.137,.024,m.warm)
    m.fixture('serving',(0.,-.56,2.48),(0.,0.,-1.),(1.35,.32),2160,4.76,BULB)


def bar(m, fruit=False, sheltered=False):
    """Sunken cabinets with a serving ledge, suspended lamps and goods."""
    lamp = m.jade if fruit else m.honey
    if sheltered:
        # The arbour is the roof. Hang the task light from the steel
        # uprights on the tea cabinet and leave the sides open.
        for side in (-1.,1.):
            x=1.30*side
            m.beam((x,.78,1.88),(x,.78,2.38),.051,m.graphite,n=8)
            m.beam((x,.78,2.38),(x,-.47,2.53),.051,m.bronze,n=8)
            m.beam((x,.78,2.11),(x,.43,2.42),.022,m.steel,n=8)
        m.box(0.,-.47,2.53,2.73,.27,.117,m.armour,cut=.026)
        m.box(0.,-.49,2.465,2.47,.19,.032,m.warm)
        m.fixture('serving',(0.,-.49,2.43),(0.,0.,-1.),(1.19,.17),1730,4.72,BULB)
    else:
        canopy(m, m.blue if fruit else m.orange, lamp)
    m.taper(0,0,0,3.46,2.,.23,[(-.032,.03),(.051,0.),(.135,.032),(.169,.099)],m.graphite)
    m.solid(0.,0.,.069,3.44,1.98,.207,cut=.18)
    m.rim(0.,0.,.16,3.28,1.83,.049,.126,.046,m.steel)
    m.box(0.,-.522,.58,3.04,.745,.82,m.slate,cut=.109)
    m.taper(0.,-.56,.96,3.26,.926,.15,[(0.,.024),(.043,.0),(.108,.009)],m.bronze)
    m.solid(0.,-.532,.612,3.17,.894,.946,cut=.13)
    m.box(0.,-.907,.856,2.82,.042,.035,lamp)
    for i in range(4):
        door = m.elevation((i-1.5)*.704,-.899,.555)
        door.plate(.665,.48,.027,m.graphite)
        door.banding(.621,.435,.032,.04,m.steel)
        door.box(.179,.164,.048,.16,.02,.03,m.tire)
        if i in (0,3):
            louvres(door.moved(z=.032),.44,.24,m.slate,m.black,count=6)
    m.box(0.,.80,1.14,2.74,.22,1.89,m.slate,cut=.047)
    m.solid(0.,.79,1.133,2.81,.26,1.955,cut=.031)
    for j in range(3):
        shelf = m.moved(0.,.54,1.07+j*.422)
        shelf.box(0.,0.,0.,2.77,.46,.069,m.graphite,cut=.047)
        shelf.box(0.,-.222,-.027,2.5,.022,.012,lamp)
        shelf.beam((-1.37,-.221,.125),(1.37,-.221,.125),.027,m.brass,n=8)
        for i in range(11):
            can = shelf.moved((i-5)*.226,-.043,.038)
            h = .22+((3*j+i)%4)*.035
            can.drum(0.,0.,h/2,.086,.086,h,(m.orange,m.steel,m.blue,m.brass)[(i//3+j)%4],10)
            can.drum(0.,0.,h,.078,.078,.018,m.graphite,10)
            can.ring(0.,0.,h*.7,.088,.088,.011,.038,m.enamel,10)
    for i in range(3):
        k = m.moved((i-1)*.91,-.55,1.069)
        if fruit:
            k.taper(0.,0.,0.,.83,.668,.04,[(0.,.034),(.181,0.)],m.slate)
            k.rim(0.,0.,.172,.847,.684,.027,.048,.037,m.steel)
            for u in range(4):
                for v in range(3):
                    c = k.moved((u-1.5)*.183,(v-1)*.177,.247+.02*((u+v)%2))
                    c.lathe([(-.076,.058),(-.02,.09),(.043,.081),(.089,.026)],
                            (m.orange,m.brass,m.blue)[i],9)
        else:
            k.drum(0.,0.,.058,.291,.266,.109,m.tire)
            k.drum(0.,.058,.471,.194,.194,.75,m.steel,22)
            for z in (.15,.28,.733,.829):
                k.ring(0.,.058,z,.217,.217,.026,.052,m.graphite,20)
            k.ring(0.,.058,.706,.201,.201,.015,.021,lamp,20)
            k.beam((0.,.056,.47),(0.,-.271,.47),.091,m.brass,n=12)
            k.beam((0.,-.272,.47),(0.,-.272,.36),.072,m.steel,n=12)
            k.cable(cubic((0.,.048,.826),(.23,0.,1.18),(.33,.33,.92),(.21,.93,.589)),.049,m.tire)


def hoist(m):
    """Loading winch above a reel of shore power cable."""
    courtyard.reel(m)
    q = m.moved(0.,.98)
    q.taper(0,0,0,1.34,.64,.11,[(-.02,.02),(.18,.0),(.48,.087),(.76,.115)],m.slate)
    q.solid(0,0,2.27,.98,.61,4.57,cut=.06)
    for side in (-1,1):
        x = side*.353
        q.box(x,0,2.59,.196,.243,3.94,m.orange,cut=.04)
        q.beam((x,0.,2.76),(x,-1.41,4.37),.184,m.slate)
        q.beam((x,0.,4.34),(x,0.,5.42),.127,m.graphite,n=8)
        q.beam((x,0.,5.36),(x,-3.48,4.52),.033,m.steel,n=8)
        q.beam((x,-3.53,4.41),(x,.29,4.41),.241,m.orange)
        for i in range(12):
            q.box(x,-3.41+i*.298,4.53,.259,.06,.061,m.graphite)
    q.beam((-.51,0.,5.34),(.51,0.,5.34),.26,m.graphite,n=12)
    q.drum(0.,0.,5.51,.18,.18,.24,m.honey)
    q.box(0.,-2.87,4.28,1.06,.58,.51,m.slate,cut=.092)
    q.solid(0.,-1.62,4.39,1.,3.90,.384)
    for side in (-1,1):
        q.beam((side*.26,-2.87,4.31),(side*.26,-2.87,2.96),.031,m.steel,n=8)
    q.box(0.,-2.87,2.94,.95,.26,.33,m.orange,cut=.065)
    q.box(0.,-2.87,2.761,.713,.166,.026,m.white)
    q.solid(0.,-2.87,2.95,.96,.27,.36,cut=.049)
    q.fixture('task',(0.,-2.87,2.73),(0.,0.,-1.),(.61,.14),1780,4.7,COOL)


def orrery(m):
    """A navigation instrument and a circular seat beneath the meridian rings."""
    m.drum(0,0,.123,1.67,1.67,.294,m.graphite,36)
    m.drum(0,0,.327,1.79,1.79,.146,m.steel,48)
    m.drum(0,0,.217,1.82,1.82,.49,-1,24,True)
    for i in range(28):
        q = m.moved(yaw=i*360/28)
        q.box(1.505,0,.448,.57,.303,.113,m.bronze,cut=.036)
        if i%7==0:
            q.box(1.73,0,.37,.131,.164,.063,m.jade)
    m.lathe([(.359,1.16),(.69,.98),(.868,.48),(1.7,.24),(3.65,.146)],m.slate,32)
    m.drum(0,0,1.94,.577,.577,3.12,-1,12,True)
    for height,r in ((.64,1.06),(.84,.62),(1.1,.451)):
        m.ring(0,0,height,r,r,.128,.079,m.brass,32)
    hub = m.moved(z=3.46)
    hub.lathe([(-.536,.118),(-.333,.396),(.0,.509),(.291,.426),(.536,.112)],m.warm,32)
    for i,(radius,tilt,yaw) in enumerate(((1.88,82,4),(1.49,51,-37),(1.12,73,58))):
        ring = hub.moved(yaw=yaw).pitched(tilt)
        ring.ring(0.,0.,0.,radius,radius,.103,.123,m.brass if i==0 else m.graphite,56)
        ring.ring(0.,0.,.064,radius-.041,radius-.041,.021,.021,m.jade,56)
        for j in range(24):
            a = j*tau/24.
            x,y = radius*cos(a),radius*sin(a)
            ring.drum(x,y,0.,.052,.052,.195 if j%3==0 else .139,m.steel,7)
        a = (i+1)*2.38
        planet = ring.moved(radius*cos(a),radius*sin(a))
        planet.lathe([(-.205,.03),(-.128,.15),(.0,.19),(.13,.143),(.205,.03)],m.blue,16)
        planet.ring(0.,0.,0.,.233,.233,.062,.028,m.arc,18)
        path = radial(0.,360.,radius-.06,20)
        for start,end in zip(path,path[1:]):
            ring.beam(start,end,.16,-1,n=6,solid=True)
    m.fixture('shade',(0.,0.,2.98),(0.,0.,-1.),(.54,.54),2050,5.3,MINT)


MODELS = {'ub49_square_tea': bar,
          'ub49_square_produce': lambda m: bar(m, True),
          'ub49_square_hoist': hoist,
          'ub49_square_orrery': orrery,
          'ub49_square_kettle': lambda m: bar(m, sheltered=True)}
MODELS.update({PREFIX + fn.__name__: fn for fn in (
    machinery.tideclock, machinery.flywheel, flight.chimes, flight.gliders,
    arbours.hanginggarden, arbours.lanterns, arbours.fountain,
)})
