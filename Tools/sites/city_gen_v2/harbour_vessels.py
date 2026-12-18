"""Original vessels for the Crescent Bay water and low-altitude routes.

The waterbus is also a pier building. Its doors and gangway line up with
the terminal mesh and its paired collider exposes the complete salon.
"""
from __future__ import annotations

import math

if __package__:
    from .coastal_service import FERRY, FREEBOARD, LIGHTER, TAXI
    from .waterfront_mesh import Model, oval, rect
    from .wayfinding import lettering
else:
    from coastal_service import FERRY, FREEBOARD, LIGHTER, TAXI
    from waterfront_mesh import Model, oval, rect
    from wayfinding import lettering


def hull(m,length,beam,z,paint):
    # A gull bow with a fine entry and a squarer transom. The origin is
    # on the waterline at midships, the bow points along positive X.
    def frame(level,w,f=1.):
        plan = [(-.94,-.95),(-.75,-1.),(.44,-1.),(.66,-.94),(.81,-.76),
                (.92,-.5),(.989,-.21),(1.,0.),(.989,.21),(.92,.5),
                (.81,.76),(.66,.94),(.44,1.),(-.75,1.),(-.94,.95),
                (-.99,.74),(-.99,-.74)]
        return [(.5*length*x*f,y*.5*beam*w,level) for x,y in plan]
    first = frame(-1.88,.65,.82)
    m.face(first[::-1],m.steel,True)
    for level,w,f,mat in ((-.97,.88,.9,m.steel),(.36,.964,.976,m.red),(.51,.986,.976,m.slate),
                          (.74,.985,.983,m.ivory),(.83,.991,.985,m.gold),
                          (z-.48,.997,.996,paint),(z-.37,1.02,.999,m.cyan),
                          (z-.15,1.02,1.,m.steel),(z,1.,1.,m.titanium)):
        second = frame(level,w,f)
        m.band(first,second,mat,True)
        first = second
    m.face(first,m.stone,True)
    for sign in (-1.,1.):
        for i in range(7):
            x = length*(-.34+.104*i)
            m.box(x,sign*beam*.504,1.03,.43,.24,1.21,m.dark,cut=.116)
            m.box(x,sign*beam*.517,1.19,.45,.169,.104,m.slate)
        for x in (-.23*length,-.16*length,.08*length,.15*length,.22*length):
            m.beam((x,sign*beam*.507,1.29),(x+.75,sign*beam*.506,.92),.083,m.ink,.31)
        m.box(-length*.486,sign*beam*.238,.43,1.22,beam*.221,1.72,m.slate,True,.3)
        m.box(-length*.513,sign*beam*.238,.19,.164,beam*.178,.53,m.cyan,cut=.063)
        for z0 in (.02,.22,.42):
            m.box(-length*.517,sign*beam*.238,z0,.16,beam*.173,.058,m.steel)


def _mast(m,x,y,h):
    m.drum(x,y,h*.25,.17,.17,h*.5,m.steel,10)
    m.drum(x,y,h*.65,.081,.081,h*.71,m.titanium,8)
    m.drum(x,y,h,.145,.145,.31,m.beacon,8)
    m.box(x,y,h*.47,.51,2.69,.27,m.ivory,cut=.12)
    for sign in (-1.,1.):
        m.drum(x,y+sign*1.1,h*.47+.176,.13,.13,.19,m.amber,8)
    for k in range(3):
        m.drum(x,y,h*(.63+k*.09),.29-.04*k,.29-.04*k,.056,m.gold,12)


def _bridge(m,w,d,h,paint):
    def outline(k,a,b,dx=0.):
        return rect(dx,0.,k*h,w*a,d*b,.42,3)
    base = outline(0.,.96,.89)
    m.loft((base,outline(.27,.92,.91)),paint,True)
    m.loft((outline(.24,.94,.94),outline(.31,.94,.95)),m.steel,True)
    low,high = outline(.31,.91,.93),outline(.86,1.,1.,.34)
    m.band(low,high,m.ink,True)
    for i,(a,b) in enumerate(zip(low,high)):
        if i%2==0:
            m.beam(a,b,.111,m.titanium)
        if math.dist(a,low[i-1])>1.3:
            for f in (.26,.5,.74):
                left = tuple(u+f*(v-u) for u,v in zip(a,low[i-1]))
                right = tuple(u+f*(v-u) for u,v in zip(b,high[i-1]))
                m.beam(left,right,.083,m.steel)
    m.loft((outline(.855,1.07,1.057,.35),outline(.95,1.07,1.057,.35)),paint,True)
    m.loft((outline(.95,1.,1.,.35),outline(1.,.9,.84,.3)),m.ivory)
    m.box(.46,0.,h+.22,2.32,d*.48,.43,m.steel,True,.34)
    for sign in (-1.,1.):
        m.box(.43,sign*d*.52,h*.858,w*.62,.096,.092,m.window)
        m.box(.23,sign*d*.43,h+.05,1.7,.28,.28,m.beacon if sign>0. else m.cyan,cut=.08)


def _passenger_seat(m,x,sign):
    y = sign*2.31
    m.box(x,y,.23,1.28,.46,.42,m.slate,True,.147)
    m.box(x,y,.48,1.49,.81,.126,m.wood,True,.123)
    m.box(x,y+.34*sign,.862,1.54,.131,.8,m.slate,True,.054)
    for side in (-1.,1.):
        a = x+side*.341
        m.box(a,y,.559,.652,.727,.107,m.teal,cut=.086,segments=2)
        m.box(a,y+.29*sign,.891,.657,.19,.69,m.teal,cut=.093,segments=2)
        m.box(a,y+.24*sign,1.225,.57,.25,.136,m.ivory,cut=.093,segments=2)
        m.box(x+side*.728,y,.746,.07,.644,.1,m.titanium,cut=.031)
        m.box(x+side*.728,y-.22*sign,.67,.07,.112,.23,m.titanium)


def _waterbus(m):
    hull(m,25.12,7.32,FREEBOARD,m.teal)
    m = m.moved(0.,0.,FREEBOARD)
    # A planked passenger aisle opens straight to the shore gangway.
    m.box(-.28,0.,.007,16.6,2.74,.012,m.wood,cut=.21)
    for i in range(11):
        m.box(-.28,(i-5)*.246,.014,16.59,.01,.008,m.slate)
    for side in (-1.,1.):
        m.box(-.27,side*1.37,.019,16.62,.104,.013,m.gold)
    for x in (-1.78,1.78):
        m.box(x,2.46,.022,.084,2.31,.014,m.amber)
    for sign in (-1.,1.):
        y = sign*3.14
        for x0,x1 in ((-9.12,-2.24),(2.24,7.43)) if sign>0. else ((-9.12,7.43),):
            x = .5*(x0+x1)
            width = x1-x0
            m.box(x,y,.471,width,.25,.97,m.pearl,True,.079)
            m.box(x,y,.292,width+.013,.268,.203,m.teal)
            m.box(x,y,.992,width+.014,.368,.122,m.gold,True)
            m.box(x,y,2.669,width,.34,.44,m.ivory,True,.11)
            m.box(x,y,2.445,width,.37,.12,m.titanium)
            count = round(width/2.97)
            for i in range(count+1):
                u = x0+i*width/count
                m.box(u,y,1.498,.213,.392,3.01,m.slate,True,.061)
                m.box(u,y+sign*.21,1.628,.107,.069,2.17,m.gold)
                if i<count:
                    m.box(u+width/(2*count),y+sign*.18,2.677,width/count-.31,.051,.093,m.cyan)
        for x in (-7.67,-5.83,-3.99,3.62,5.46):
            _passenger_seat(m,x,sign)
        # Wind guards at either end of the saloon.
        m.box(-9.12,sign*1.56,1.42,.23,3.22,2.92,m.slate,True)
        m.box(7.37,sign*1.56,1.42,.23,3.22,2.92,m.ivory,True)
        m.box(7.215,sign*2.25,1.66,.131,1.24,1.35,m.ink)
        m.box(7.139,sign*2.25,1.131,.08,1.11,.081,m.amber)
        m.box(-10.89,sign*2.32,.68,2.89,1.71,1.46,m.teal,True,.3,3)
        m.box(-10.89,sign*2.32,1.39,2.78,1.62,.12,m.titanium,cut=.34)
        for i in range(8):
            m.box(-11.85+i*.281,sign*2.32,1.486,.131,1.31,.1,m.slate)
        m.beam((-10.96,sign*2.4,1.44),(-10.96,sign*2.18,2.49),.47,m.steel,n=10)
        m.box(-10.96,sign*2.16,2.41,.79,.73,.19,m.dark,cut=.2)
    # Illuminated tide and route board inside the salon.
    m.box(-8.945,0.,1.61,.196,4.23,1.786,m.ink,cut=.062)
    lettering(m.mesh,lambda u,v:m.pt(-8.831,u,2.18+v),"CRESCENT BAY",3.97,.316,m.amber)
    lettering(m.mesh,lambda u,v:m.pt(-8.831,u,.833+v),"WATERBUS",2.41,.126,m.ivory)
    m.box(-8.811,0.,1.62,.031,3.39,.04,m.cyan)
    for i in range(9):
        m.box(-8.78,(i-4)*.414,1.62,.026,.11,.131,m.amber if i==4 else m.ivory)
    # Boarding canopy, recessed luminous strips and a raised wheelhouse.
    m.box(-.934,0.,2.951,17.36,6.98,.326,m.slate,True,.54,3)
    m.box(-.934,0.,3.16,17.48,7.05,.114,m.ivory,cut=.58,segments=3)
    for y in (-2.33,-1.05,1.05,2.33):
        m.box(-.91,y,2.797,15.72,.196,.113,m.window)
        for x in (-8.48,-5.32,-2.41,2.36,5.06):
            m.box(x,y,2.746,.081,.22,.07,m.dark)
    for i in range(6):
        for y in (-1.57,1.57):
            m.box(-8.254+1.925*i,y,3.316,1.84,2.603,.128,m.ink,cut=.11)
    _bridge(m.moved(5.14,0.,3.072),4.47,5.23,2.42,m.teal)
    _mast(m.moved(4.39,0.,5.69),0.,0.,2.77)
    for sign in (-1.,1.):
        m.beam((7.22,sign*3.18,2.93),(10.4,sign*2.32,.31),.27,m.teal,.54,True)
        m.beam((7.22,sign*3.19,3.21),(10.4,sign*2.33,.59),.113,m.cyan)
        m.drum(10.43,sign*1.29,.48,.45,.45,.959,m.slate,10,True)
        m.drum(10.43,sign*1.29,.99,.54,.54,.166,m.titanium,10)
        m.box(-1.,sign*3.53,3.12,5.78,.118,.746,m.teal)
        lettering(m.mesh,lambda u,v:m.pt(-1.-sign*u,sign*3.612,3.126+v),"CRESCENT",5.32,.505,m.ivory)


def _lighter(m):
    hull(m,30.88,9.62,2.41,m.orange)
    m = m.moved(0.,0.,2.41)
    m.box(-10.55,0.,1.41,6.15,8.56,2.92,m.teal,True,.54,2)
    _bridge(m.moved(-10.33,0.,2.79),5.87,8.87,3.02,m.orange)
    _mast(m.moved(-11.66,0.,6.),0.,0.,4.)
    for i in range(3):
        for j in range(3):
            x,y = -4.11+i*5.24,(j-1)*2.68
            for k in range(1+int((i+j)%3==2)):
                z = 1.22+k*2.39
                mat = (m.red,m.steel,m.teal,m.orange,m.pearl)[(i+3*j+k)%5]
                m.box(x,y,z,5.04,2.51,2.32,mat,True,.092)
                for s in (-1.,1.):
                    for n in range(11):
                        m.box(x+(n-5)*.404,y+s*1.25,z,.14,.12,1.99,mat)
                    for dx in (-2.46,2.46):
                        m.box(x+dx,y+s*1.25,z,.166,.156,2.43,m.titanium)
                        m.box(x+dx,y+s*.591,z,.163,.041,2.38,m.steel)
                        m.box(x+dx,y+s*1.23,z+1.09,.27,.199,.21,m.gold)
    for sign in (-1.,1.):
        m.box(10.27,sign*2.75,2.63,1.18,.85,5.34,m.titanium,True,.19)
        m.beam((10.37,sign*2.75,2.31),(5.16,sign*2.79,7.22),.91,m.orange,.77)
        m.beam((5.16,sign*2.79,7.22),(-.12,sign*2.79,7.96),.824,m.orange,.69)
        m.beam((5.31,sign*2.79,7.47),(10.41,sign*2.75,5.05),.164,m.steel)
        m.box(-.12,sign*2.79,7.63,1.33,.98,.87,m.slate,cut=.11)
        m.box(-.12,sign*2.79,7.12,.981,.74,.166,m.amber)
        m.drum(11.53,sign*1.63,.33,.59,.59,.782,m.steel,12,True)
    m.box(10.34,0.,5.44,1.24,6.44,.812,m.slate,True,.19)


def _taxi(m):
    # A six-place skimmer with separate lifting ducts, a canopy and
    # luggage sponsons. The body tapers on independent axial sections.
    def section(x,y,z,ry,rz):
        return [(x,y+u,z+v) for u,v,_ in oval(0.,0.,0.,ry,rz,18,power=.74)]
    sections = [(-6.1,.3,.63,.49),(-5.,.17,1.32,.91),(-3.12,.18,1.49,1.51),
                (.86,.21,1.48,1.56),(2.92,.13,1.31,1.28),(4.74,-.19,1.03,.83),(5.81,-.36,.52,.29)]
    m.loft([section(x,0.,z,w,h) for x,z,w,h in sections],m.pearl,True)
    m.loft([section(x,0.,z,w,h) for x,z,w,h in
            ((-.28,.93,1.39,.74),(.94,.83,1.458,1.02),(2.97,.58,1.24,.95),
             (4.87,.06,.88,.681),(5.18,-.027,.573,.34))],m.ink,True)
    for sign in (-1.,1.):
        m.box(-.94,sign*1.436,.024,6.48,.247,1.21,m.orange,True,.113)
        for k in range(3):
            x = -3.12+1.14*k
            m.box(x,sign*1.47,.638,1.053,.216,.914,m.ink,cut=.107)
            m.box(x,sign*1.56,.212,.84,.096,.065,m.amber)
        m.beam((2.09,sign*1.36,.05),(1.66,sign*.81,1.64),.095,m.gold,.081)
        m.beam((-4.33,sign*1.01,-.19),(-4.96,sign*1.81,2.37),.23,m.teal,1.1,True)
        m.beam((-5.19,sign*1.79,2.51),(-4.71,sign*1.92,2.25),.149,m.beacon,.32)
        m.box(-4.22,sign*1.65,-.19,3.31,.86,1.032,m.slate,True,.23,3)
        m.box(-5.94,sign*1.65,-.19,.194,.78,.812,m.cyan,cut=.094)
        for k,x in enumerate((-3.28,2.76)):
            y = sign*(3.21 if not k else 2.78)
            m.beam((x+.53,sign*1.14,-.22),(x,y,-.76),.42,m.teal,1.37,True)
            m.ring(x,y,-.642,1.28,1.28,.279,.712,m.slate,28,True)
            m.ring(x,y,-.417,1.303,1.303,.25,.17,m.orange,28)
            m.ring(x,y,-1.,1.218,1.218,.21,.087,m.cyan,28)
            m.drum(x,y,-.57,.416,.416,.724,m.titanium,14)
            for j in range(8):
                a = j*math.tau/8.
                m.beam((x,y,-.521),(x+1.11*math.cos(a),y+1.11*math.sin(a),-.428),.23,m.steel,.126)
        m.box(4.64,sign*.89,-.49,.81,.269,.207,m.amber,cut=.131)
    m.box(.42,0.,-1.109,6.19,2.36,.512,m.teal,True,.39,3)


def make_vessel(mesh,slots,pid):
    m = Model(mesh,slots)
    {FERRY:_waterbus, LIGHTER:_lighter, TAXI:_taxi}[pid](m)
