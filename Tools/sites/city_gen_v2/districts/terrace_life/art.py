"""Dials and signal pieces for Meridian overlooks. Positive Y is the water side."""
from __future__ import annotations

from math import cos, sin, pi, tau

from ...nightlane.metal import cubic
from .. import streetlife


def base(m,f):
    m.lathe([(-.082,.83),(.044,.83),(.084,.806),(.107,.784),
             (.123,.681),(.183,.633),(.231,.604),(.253,.548)],f.center,32)
    m.ring(0.,0.,.109,.781,.781,.063,.024,f.trim,32)
    m.ring(0.,0.,.189,.642,.642,.037,.022,f.light,32)
    m.drum(0.,0.,.067,.821,.821,.302,-1,16,True)
    for i in range(12):
        p = m.moved(yaw=i*30.)
        p.box(0.,.536,.219,.039,.15,.047,f.trim,cut=.014)
        p.drum(0.,.709,.11,.022,.022,.021,m.tire,6)


def clock(m,f):
    """A double gimbal and brass tide hand nested in a split pedestal."""
    base(m,f)
    m.lathe([(.18,.548),(.347,.441),(.38,.434),(.421,.412),(.522,.317),
             (.628,.309),(.658,.351),(.73,.343),(.75,.291)],f.shell,24)
    m.drum(0.,0.,.447,.392,.392,.524,-1,14,True)
    m.ring(0.,0.,.678,.364,.364,.052,.041,f.trim,24)
    z = 2.245
    for side in (-1.,1.):
        p = m.moved(side=side)
        # The splayed support receives the outer axle at the equator.
        line = cubic((.143,0.,.435),(.712,0.,.962),(1.11,0.,1.125),(1.074,0.,z),22)
        p.cable(line,lambda t:.249-.143*t,f.trim,10)
        p.cable([(x,y-.077,z) for x,y,z in line],.042,f.shell,7)
        for a,b in zip(line[::2],line[2::2]):
            p.beam(a,b,.149,-1,solid=True,n=6)
        p.beam((.87,0.,z),(1.165,0.,z),.13,f.center,n=16)
        p.beam((1.048,0.,z),(1.128,0.,z),.206,f.shell,n=16)
        p.beam((1.081,0.,z),(1.104,0.,z),.21,f.light,n=16)
    q=m.moved(z=z)
    for j,(r,pitch) in enumerate(((.953,72.),(.759,121.),(.558,24.))):
        dial=q.pitched(pitch)
        dial.ring(0.,0.,0.,r,r,.062,.128,f.trim if j!=1 else f.shell,56)
        dial.ring(0.,0.,.066,r-.012,r-.012,.025,.023,f.light,56)
        dial.ring(0.,0.,-.066,r-.012,r-.012,.025,.023,f.center,56)
        if j==2:
            continue
        for i in range(24-6*j):
            p = dial.moved(yaw=i*360./(24-6*j))
            p.box(0.,r-.078,.0,.024,.081 if i%3==0 else .046,
                  .126 if i%3==0 else .077,f.center if i%3 else f.trim)
    q.beam((-.908,0.,0.),(.908,0.,0.),.063,f.trim,n=12)
    body = q.pitched(-31.)
    body.lathe([(.301*sin(a),.303*cos(a))
                for a in (pi*(i/16.-.5) for i in range(1,16))],m.enamel,32)
    body.ring(0.,0.,0.,.323,.323,.042,.056,f.trim,32)
    body.ring(0.,0.,0.,.329,.329,.016,.017,f.light,32)
    q.drum(0.,0.,0.,.904,.904,.942,-1,16,True)


def tide(m,f):
    """A sea intake's rotor vanes recovered from the first desalination quay."""
    base(m,f)
    m.lathe([(.216,.524),(.415,.417),(.491,.347),(.608,.277),
             (.782,.236),(.857,.199)],m.weathered,16)
    m.drum(0.,0.,.541,.351,.351,.632,-1,12,True)
    m.beam((0.,0.,.437),(0.,0.,2.125),.234,m.graphite,n=12)
    p=m.moved(z=1.989).pitched(90.)
    p.drum(0.,0.,0.,.934,.934,.563,-1,16,True)
    for sign in (-1.,1.):
        p.ring(0.,0.,sign*.172,1.013,1.013,.043,.089,f.trim,48)
        p.ring(0.,0.,sign*.195,1.009,1.009,.047,.021,f.light,48)
    for n in range(11):
        wing=p.moved(yaw=360.*n/11)
        loops=[]
        for k in range(10):
            t=k/9.
            x=.233+.777*t
            y=.185*t*t-.045*t
            z=.194-.062*t
            dy=.036+.081*sin(pi*t)
            loops.append([(x,y-dy,-z),(x,y-dy+.029,-z),
                          (x,y+dy,z),(x,y+dy-.034,z)])
        wing.loft(loops,f.shell if n%3==0 else m.weathered)
        wing.beam((.988,.142,-.207),(.988,.142,.207),.053,f.trim,n=8)
    p.lathe([(-.251,.311),(.111,.349),(.179,.305),(.203,.229),(.324,.207),
             (.364,.163)],m.weathered,24)
    p.ring(0.,0.,.27,.234,.234,.048,.061,f.shell,24)
    for j in range(8):
        r=p.moved(yaw=45.*j)
        r.drum(.264,0.,.196,.027,.027,.043,m.brass,6)


def signals(m,f):
    """Three suspended light pipes hung from one structural return."""
    base(m,f)
    for j in range(3):
        p=m.moved(yaw=j*120.)
        h=3.96-.74*j
        path=cubic((.201,0.,.179),(.946,.013,h*.552),(.176,.748,h*.756),
                   (.441,.136,h),26)
        p.cable(path,.187,f.trim,12)
        p.cable([(x+.089,y,z) for x,y,z in path],.093,f.shell,10)
        p.cable([(x+.114,y,z) for x,y,z in path],.064,f.light,9)
        for a,b in zip(path[::2],path[2::2]):
            p.beam(a,b,.198,-1,solid=True,n=6)
        p.drum(.441,.136,h,.143,.143,.064,m.graphite,12)
        p.drum(.441,.136,h+.042,.086,.086,.035,f.light,12)


def piece(m,f):
    if f.kind=='garden':
        streetlife.BUILDERS['sculpture'](m.moved(0.,.176))
    else:
        {'dusk':signals,'pearl':clock,'wharf':tide}[f.kind](m.moved(0.,1.179),f)
