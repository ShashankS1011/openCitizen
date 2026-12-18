"""Family of small, load-bearing domestic additions to the dome collar.

Different districts share masonry sizes but fit different superstructures.
The burner has a cylindrical flue. Dyers use a ram-air drying chamber. The
outer houses extend the exhaust fan and a belt of angled light collectors.
"""
from math import pi
import numpy as np

from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import point
from .works import receiver, siphon, tank
from .details import band, cap, horn, iris, rails, ribs, ring, service, shades


def foot(m,h,coat="sand",waist="bronze",neck=.96):
    p,c=m.visual,m.body
    profile=[(-.56,1.35),(-.31,1.46),(.13,1.46),(.24,1.32),
             (.82,1.29),(1.06,1.39),(1.27,1.39),(1.47,1.12),
             (h-.41,neck),(h-.19,neck+.136),(h,neck+.125)]
    p.pot((0.,0.,0.),profile,[coat,coat,waist,coat,coat,waist,coat,coat,waist,waist],24)
    c.pot((0.,0.,0.),[profile[j] for j in (0,1,5,8,10)],"iron",12)
    for i in range(6):
        q=p.place(yaw=i*60.)
        q.brace((1.31,0.,.93),(neck,0.,h-.19),.225,.21,coat,bevel=.024)
        if i%3==1:
            q.rod((1.46,0.,.09),(neck+.146,0.,h-.07),.071,"bronze",8)
        if i%2:
            q.place(yaw=30.).tile((1.062,0.,2.26),(.196,.69,.95),waist,.071,.035)


def windmill(m):
    """A recessed axial fan on the leeward side of a working still."""
    p,c=m.visual,m.body
    foot(m,6.92,"lime","clay")
    for z in (4.49,4.81):
        band(p,z,1.16,.16,"clay",.017,20)
    siphon(p,2.81,1.08,139.,"slate")
    q=p.place((0,0,7.84),pitch=80.)
    q.pot((0,0,0),[(-1.32,.37),(-.94,.96),(-.58,1.18),(.28,1.26),(.46,1.32),
                     (.58,1.32),(.62,1.16),(.15,1.08)],
          ["bronze","lime","clay","sand","lagoon","brass","iron"],24)
    q.disc((0,0,.11),1.13,.157,"coal")
    for i in range(13):
        r=q.place(yaw=i*360./13.)
        r.place((.65,.01,.351),roll=26.).tile((0,0,0),(.844,.23,.045),"bronze",.084,.01,2)
    q.disc((0,0,.352),.283,.41,"slate")
    cap(q,.51,.27,.26,"brass",n=16)
    c.place((0,0,7.84),pitch=80.).disc((0,0,-.25),1.19,1.51,"iron",16)
    horn(p.place((-.78,.0,8.07)),0.,.16,2.17,n=10)


def kiln(m):
    p,c=m.visual,m.body
    foot(m,7.33,"adobe","bronze",1.01)
    band(p,4.18,1.34,.39,"clay")
    band(p,4.59,1.25,.12,"brass")
    p.pot((0.,0.,0.),[(7.19,1.27),(7.91,1.54),(8.31,1.47),
                       (9.82,1.36),(10.39,.95),(10.89,1.24),(11.29,1.32),
                       (11.32,1.),(10.38,.89)],
          ["bronze","lime","iron","clay","lime","sand","slip","coal"],24)
    ribs(p,8.06,10.08,1.49,1.26,12,"bronze",.111,.13)
    for z in (8.45,8.83,9.21,9.59):
        band(p,z,1.54-.075*(z-8.45),.102,"sand",.017,24)
    c.pot((0,0,0),[(7.24,1.29),(8.,1.52),(11.27,1.29)],"iron",12)
    for i in (0,120,240):
        q=p.place(yaw=i)
        q.rod((1.28,0,4.08),(1.38,0,7.69),.101,"iron",8)
    band(p,10.25,1.06,.16,"bronze")
    for i,s in enumerate((-1.,1.)):
        u=p.place((s*1.22,-.5,2.83))
        tank(u,3.58+i*1.04,.32,"slate","bronze")
        p.rod((.74*s,-.4,4.41),(s*1.22,-.5,4.45),.104,"iron",8)
        p.rod((.91*s,-.21,7.89),(s*1.22,-.5,6.41+i*1.04),.097,"bronze",8)


def dryer(m,high=False):
    p,c=m.visual,m.body
    base,band_coat,canvas = ("adobe","clay","madder") if high else ("lime","blue","indigo")
    top=9.26 if high else 5.62
    foot(m,top,base,band_coat)
    if high:
        band(p,5.12,1.14,.36,"clay",.056)
        for i in range(4):
            iris(p.place(yaw=i*90.),(1.06,0,6.32),.513,"bronze",14)
    q=p.place((0.,0.,top-.03))
    c.place((0.,0.,top-.03)).pot((0,0,0),[(0.,1.27),(.72,1.62),(3.16,1.42),
                                         (3.37,1.57),(4.28,.26)],"iron",14)
    q.pot((0,0,0),[(0.,1.04),(.46,1.62),(.81,1.62),(.89,1.18),
                    (3.01,1.18),(3.12,1.64),(3.34,1.66)],
          [base,band_coat,"bronze","coal","bronze",base],24)
    for i in range(8):
        a=q.place(yaw=i*45.)
        a.rod((1.36,0,.74),(1.36,0,3.19),.111,"timber")
        if i%4==2:
            continue
        u,v=np.meshgrid(np.linspace(0.,1.,7),np.linspace(0.,1.,13))
        # Sides are fixed to short stiles between the upper and lower drums.
        line=1.36-.40*u
        curve=.143*np.sin(pi*v)*np.sin(pi*u)
        cloth(a,point(line+curve,.96*u+curve,3.17-2.438*v),
              "linen" if i%3==0 else canvas,.018)
    for i in (1.17,2.43):
        ring(q,i,1.43,.049,"brass",24,6)
    cap(q,3.29,.96,1.51,base,band_coat,24)
    if high:
        siphon(p,3.21,1.09,138.,"iron")
        horn(q,4.17,.34,1.19,n=11)
    else:
        receiver(q,(0.,0.,4.11),.913,-105.)


def still(m):
    p,c=m.visual,m.body
    foot(m,3.34,"lime","lagoon")
    profile=[(3.27,1.02),(3.49,1.32),(3.77,1.31),(5.72,1.31),(5.97,.96),(6.43,.91),
             (7.87,.58),(8.18,.68)]
    p.pot((0.,0.,0.),profile,["slate","lagoon","slip","lagoon","iron","bronze","iron"],24)
    c.pot((0,0,0),[profile[j] for j in (0,1,3,7)],"iron",14)
    for i in range(5):
        q=p.place(yaw=i*72.)
        w=q.place((1.42,0.,4.74),pitch=9.)
        w.tile((0,0,0),(.21,1.44,2.31),"slate",.08,.021)
        w.tile((.095,0,0),(.086,1.29,2.21),"blue",.026,.009)
        for z in (-.67,-.23,.23,.67):
            w.tile((.142,0,z),(.039,1.38,.048),"brass",.009,.003,1)
    for z in (6.51,6.83,7.15,7.47):
        band(p,z,.96-.2*(z-6.51),.115,"brass",n=16)
    for k,s in enumerate((-1.,1.)):
        q=p.place((.28*s,0,8.09))
        horn(q,0.,.192,1.13+k*1.55,n=12)
    siphon(p,1.21,1.14,-27.,"iron")


def gate(m,flag=False):
    p,c=m.visual,m.body
    tint="clay" if flag else "lagoon"
    shell=[(-.71,2.06),(-.17,2.29),(.41,2.25),(3.42,1.94),(6.79,1.69),
           (7.38,2.54),(7.68,2.59),(7.74,1.71),(9.86,1.76),
           (10.17,2.21),(10.53,2.06)]
    p.pot((0.,0.,0.),shell,["iron","bronze","adobe","sand","lime","bronze",
                           "slate","iron","bronze",tint],28)
    c.pot((0.,0.,0.),shell,"bronze",16)
    ribs(p,.38,6.93,2.19,1.78,8,"sand",.38,.37)
    rails(p,7.68,2.44,.84,20,"bronze")
    ribs(p,7.68,10.23,1.88,1.97,12,"lime",.15,.154)
    if flag:
        cap(p,10.46,1.4,1.88,"lime","bronze",n=24)
        c.disc((0,0,11.),1.62,1.24,"iron",12)
        receiver(p,(0.,0.,11.72),1.87,-87.)
        siphon(p,3.14,1.84,16.,"bronze")
        shades(p,10.48,1.65,3.74,-1.,.36,12,("blue","indigo","indigo"))
        c.pot((0,0,0),[(9.22,3.71),(9.36,3.73),(10.42,1.81)],"iron",12)
    else:
        service(p,2.97,2.21,12)
        q=p.place((0.,0.,10.51))
        q.disc((0,0,.36),1.77,.81,"sand",n=24)
        for k in range(3):
            a=q.place(yaw=120.*k)
            horn(a.place((.93,0.,.75)),0.,.56,3.+k*2.42)
            a.rod((.97,0.,.74),(1.85,0.,3.21),.091,"bronze")
        c.disc((0,0,10.87),1.76,.75,"iron")
        ring(q,3.17,1.84,.089,"brass",24,7)
