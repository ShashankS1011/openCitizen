"""The old condenser doubles as the base for an open harbour lookout.

All near-ground structure is the original machine and its access. The new
lantern straddles its cooling stack and clears the small sensor mast aft.
"""
from math import pi
import numpy as np

from ..kharis_windworks.clay import path, point
from .works import service_pod
from .details import band, horn, iris, rails, ribs, ring, service


def dockmaster(m):
    p,c=m.visual,m.body
    sections=[(-1.14,1.89),(-.83,2.13),(.48,2.13),(1.81,1.93),(4.35,1.94),
              (5.11,2.42),(7.55,3.78),(9.4,3.34),(11.1,3.11),(18.1,2.84),
              (22.6,2.71),(25.,4.23),(25.47,6.55),(26.46,7.65),(27.,7.72)]
    p.pot((0,0,0),sections,["bronze","iron","bronze","iron","clay","lime",
                              "lime","ochre","lime","sand","bronze","iron","blue","bronze"],48)
    c.pot((0,0,0),[sections[j] for j in (0,1,4,6,10,12,14)],"iron",24)
    for h in (.12,2.06,3.91):
        ring(p,h,2.04,.115,"brass")
    ribs(p,1.69,6.84,1.96,3.28,12,"bronze",.29,.28)
    band(p,7.52,3.98,.47,"slip")
    band(p,7.21,3.89,.16,"blue")
    for i in range(8):
        q=p.place(yaw=i*45.)
        q.brace((3.51,0,8.95),(2.74,0,22.35),.62,.47,"sand",bevel=.055)
        q.brace((3.82,0,7.68),(3.49,0,9.83),.85,.55,"lime",bevel=.074)
        q.rod((3.68,0,9.15),(2.944,0,22.78),.093,"bronze")
        q.brace((2.65,0,21.9),(6.43,0,25.55),.39,.58,"iron",bevel=.071)
        q.brace((3.,0,22.08),(7.18,0,26.25),.23,.19,"brass",bevel=.035)
        if not i%2:
            b=q.place(yaw=22.5)
            iris(b,(3.06,0,12.54),.95,"lagoon")
            for t in (-.68,.68):
                b.rod((3.064,t,13.13),(2.946,t,16.7),.106,"bronze")
        else:
            q.place(yaw=22.5).tile((3.01,0.,14.01),(.34,1.28,4.51),"blue",.126,.052,3)
        if i in (2,3,6,7):
            # Curved return steam mains between ring and condenser.
            q.tube(path((2.4,.49,21.65),(4.24,.49,21.36),(3.57,.49,16.98),
                        (2.66,.49,16.96),n=11),.154,"bronze",11)
    for h,r in [(10.51,3.41),(15.95,3.11),(20.33,2.92)]:
        ring(p,h,r,.124,"bronze")
    # Unequal weights on the tower form a shadow line around its mid-level
    # maintenance walk, with four short outriggers beneath it.
    band(p,16.8,4.46,.49,"iron")
    band(c,16.8,4.46,.49,"iron",n=24)
    band(p,16.98,4.5,.133,"brass")
    rails(p,17.04,4.31,.89,24)
    ribs(p,15.31,16.62,2.85,4.14,8,"blue",.20,.24)
    service(p,21.62,3.11,18,"blue")
    # Faceted outward-tilting bridge windows under a deep visor.
    windows=[(26.89,6.47),(27.66,6.25),(28.12,6.42),(30.41,7.32),
             (30.79,7.95),(31.17,8.38),(31.39,8.38),(31.59,7.74),
             (32.26,5.56),(32.28,3.78),(33.27,3.47)]
    p.pot((0,0,0),windows,["lime","slate","coal","iron","iron","lime",
                           "lagoon","lime","blue","slate"],36,smooth=False)
    c.pot((0,0,0),windows,"iron",24)
    rails(p,26.92,7.48,.94,36)
    for i in range(36):
        q=p.place(yaw=i*10.)
        q.brace((6.28,0.,27.67),(7.64,0.,30.68),.19,.21,
                "brass" if i%3 else "slip",bevel=.027)
        if i%3==0:
            q.tile((7.58,0,26.38),(.35,1.79,.46),"lime",.107,.03,2)
            q.tile((7.761,0,26.38),(.054,1.21,.17),"lagoon",.021,.009,1)
            q.brace((3.4,0.,33.05),(7.85,0.,31.48),.3,.29,"bronze",bevel=.034)
        if i%3==1:
            q.brace((6.49,.57,28.08),(7.57,.61,30.61),.062,.067,"lagoon",bevel=.009)
    ring(p,30.56,7.59,.081,"brass",36)
    band(p,33.37,3.75,.46,"bronze")
    band(p,33.77,3.45,.54,"lime")
    band(c,33.6,3.53,.91,"iron")
    service_pod(p,c)
    # One very long listening mast, a tilted receiver and a counterweight
    # cluster. No twin elements of the same height against the skyline.
    a=p.place((-1.34,.92,33.94))
    horn(a,0.,1.14,16.4,"iron","bronze")
    c.rod((-1.34,.92,33.92),(-1.34,.92,47.2),.59,"iron")
    for k in range(3):
        q=a.place(yaw=120.*k)
        q.rod((.3,0,8.48),(1.82,0,.045),.104,"bronze")
        q.rod((.3,0,10.57),(1.53,0,11.28),.064,"brass")
        q.rod((1.53,0,11.18),(1.53,0,13.81),.057,"iron")
    for h in (8.54,9.16,13.96):
        band(a,h,.772,.19,"slip",.016,24)
    for x,y,h in [(1.,1.93,5.12),(-2.13,-1.51,7.4),(-1.,-2.64,4.3)]:
        horn(p.place((x,y,33.8)),0.,.37,h)
    p.rod((1.28,-.85,33.82),(1.28,-.85,37.3),.59,"iron")
    c.rod((1.28,-.85,33.8),(1.28,-.85,37.3),.59,"iron")
    d=p.place((1.28,-.85,37.3),yaw=-125.,pitch=59.)
    d.pot((0.,0.,0.),[(-.36,.48),(-.22,1.12),(.21,2.17),(.81,3.15),
                        (1.01,3.12),(.35,2.06),(-.07,.95),(-.09,.12)],
          ["iron","blue","blue","bronze","slip","slip","slip"],40)
    c.place((1.28,-.85,37.3),yaw=-125.,pitch=59.).disc((0.,0.,.32),2.98,.53,"iron")
    for k in range(12):
        q=d.place(yaw=k*30.)
        q.rod((.42,0,-.32),(3.14,0,.85),.073,"iron")
        if k%4==1:
            q.rod((2.85,0,.77),(.0,0.,2.06),.048,"bronze")
    d.disc((0,0,2.11),.224,.38,"brass")
    # A continuous truss under the eaves. Each chevron meets the same
    # attachment lines, with a deliberate clear band for the windows.
    t = np.arange(73)*pi/36.
    z = 25.92 + .45*(np.arange(73)%2)
    r = 7.12 + .55*(np.arange(73)%2)
    p.tube(point(np.cos(t)*r,np.sin(t)*r,z),.058,"brass",7,loop=True)
