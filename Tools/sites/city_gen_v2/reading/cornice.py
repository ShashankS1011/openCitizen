"""Archive Way. A continuous tide line turns the two blind corners.

Dimensional lettering on the main street layer. Its secondary lights
and sculpted returns here stay clear of the stair, door and approach.
"""
from __future__ import annotations
import math

from .forms import bezier,line
from ..crossroads import library as harbour


def section(m,path,r0,r1,h0,h1,slot,lip=.013):
    """Loft a chamfered coping along a path with explicit exterior normals."""
    v=min(lip,(r1-r0)*.4,(h1-h0)*.4)
    shape=((r0,h0+v),(r0,h1-v),(r0+v,h1),(r1-v,h1),
           (r1,h1-v),(r1,h0+v),(r1-v,h0),(r0+v,h0))
    rows=[[(x+r*dx,y+r*dy,z+h) for r,h in shape] for x,y,z,dx,dy in path]
    m.loft(rows,slot)


def corner(m):
    # Double-curved eyebrow projects out of the old eaves, clearing the
    # upper frame's bottom edge by over a metre. Each section is continuous.
    x0,y0,r=13.585,-12.279,3.251
    path=[(.0,y0-r,9.687,.0,-1.),(8.2,y0-r,9.687,.0,-1.)]
    path.extend([(8.2+(x0-8.2)*i/12,y0-r,9.687+.228*(1.-math.cos(math.pi*i/12)),.0,-1.)for i in range(1,12)])
    for j in range(29):
        a=math.pi*.5*j/28.
        path.append((x0+r*math.sin(a),y0-r*math.cos(a),10.143+.14*math.sin(2.*a)**2,math.sin(a),-math.cos(a)))
    for j in range(1,14):
        t=j/13.
        path.append((x0+r,y0+9.336*t,10.143-.193*(1.-math.cos(math.pi*t)),1.,.0))
    path.extend(((x0+r,4.27,9.757,1.,.0),(x0+r,10.847,9.757,1.,.0)))
    section(m,path,-.918,.102,-.46,.478,m.graphite,.056)
    section(m,path,-.29,.251,.236,.516,m.hull,.052)
    section(m,path,-.041,.307,.514,.642,m.brass,.021)
    section(m,path,.062,.149,-.168,.193,m.cobalt)
    section(m,path,.147,.172,.027,.088,m.warm)
    section(m,path,-.56,.267,-.364,-.112,m.bronze,.028)
    section(m,path,-.228,.31,-.448,-.368,m.brass)
    section(m,path,-.09,.176,-.503,-.445,m.white,.011)
    # The lower cove is lit on its underside. Connect it back to the
    # actual stone shoulder, without occluding the upper window sightline.
    section(m,path,-1.985,-.24,-.351,-.134,m.cobalt,.026)
    for k in range(10):
        x=.839+k*1.316
        z=9.687+(.228*(1.-math.cos(math.pi*(x-8.2)/(x0-8.2))) if x>8.2 else .0)
        m.box(x,-14.737,z-.403,.111,1.875,.129,m.brass,cut=.021)
        m.box(x,-15.684,z+.029,.069,.123,.387,m.bronze)
    for j in range(10):
        y=-11.646+2.46*j
        t=min(1.,(y-y0)/9.336)
        z=10.143-.193*(1.-math.cos(math.pi*t))-.429
        m.box(16.461,y,z,.961,.098,.116,m.bronze)
        m.beam((16.883,y,z),(15.719,y,8.893),.118,m.bronze)
    # A single fluted bookend at each corner, clipped back to the stone
    # in plan. Brass hinge pins and the light on the leading edge come
    # from the same set of survey-bearing sections.
    for j in range(9):
        a=math.radians(6.5+j*9.625)
        q=m.moved(x0+(r-.197)*math.sin(a),y0-(r-.197)*math.cos(a),10.631,yaw=math.degrees(a))
        z=2.069+2.191*math.sin(a*2.)**1.4
        wing=[]
        for i in range(10):
            t=i/9.
            x=.029*math.sin(math.pi*t)
            y=.324*t-.248*math.sin(math.pi*t)
            d=.186+.138*math.cos(math.pi*t*.74)
            wing.append([(x+du,y+dv,z*t)for du,dv in ((-.099,-d),(.099,-d),(.116,d*.86),(.076,d),(-.076,d),(-.116,d*.86))])
        q.loft(wing,m.hull if j%2==0 else m.bronze)
        line(q,[(.0,w[0][1]-.012,w[0][2])for w in wing],.034,m.brass)
        q.box(.0,.024,.176,.344,.688,.291,m.graphite,cut=.058,segments=2)
        q.box(.0,.0,.318,.318,.679,.038,m.brass,cut=.041)
        q.elevation(.0,-.339,.173).drum(.0,.0,.0,.092,.092,.143,m.brass,n=12)
        q.box(.0,.294,z,.131,.198,.071,m.warm,cut=.035)
    # Lowered profile over the entrance beaks.
    for k in range(7):
        a0=math.radians(k*15.)
        q=m.moved(x0+(r+.124)*math.sin(a0),y0-(r+.124)*math.cos(a0),10.061,yaw=math.degrees(a0))
        q.box(.0,.0,.133,.076,.198,.584,m.bronze,cut=.022)


def gate(m):
    # Portico. The old timber leaves are parked in the jambs. A keyed
    # closer above each leaf, twin receivers and pilaster ribs show why.
    harbour.oculus(m)
    for s in (-1.,1.):
        q=m.moved(2.542*s,-8.415,5.31,yaw=-90.*s)
        q.box(.0,.0,.0,2.295,.21,.165,m.bronze,cut=.042)
        q.box(.0,-.092,-.029,2.138,.092,.068,m.brass)
        for dx in (-.93,.93):
            q.drum(dx,.0,-.085,.093,.093,.135,m.brass,n=16)
            q.drum(dx,.0,-.121,.064,.064,.134,m.graphite,n=12)
            q.beam((dx,.0,.054),(dx*.475,-.143,-.033),.083,m.bronze,depth=.044)
        q.box(.0,-.142,-.018,.927,.079,.062,m.warm,cut=.022)
        # Opal rib folds into the actual points of the arch pediment.
        for n in (0,1,2):
            a=2.644+.093*n
            path=bezier((s*a,-9.94-.116*n,6.328),
                        (s*(a-.006),-10.134-.166*n,8.279),
                        (.972*s,-10.093-.149*n,8.588+.048*n),
                        (.0,-10.09-.146*n,8.638+.092*n),16)
            line(m,path,.068 if n==1 else .113,m.white if n==1 else m.bronze,depth=.081)
        for x in (4.593,7.789,11.36):
            # Narrow bay lights fixed against the canopy, leaving all
            # of the existing panes below eye level completely transparent.
            panel=m.moved(s*x,-9.652,7.957)
            width=1.887 if x<6. else 2.914
            panel.box(.0,.0,.0,width,.255,.328,m.graphite,cut=.055,segments=2)
            panel.box(.0,-.112,-.015,width-.068,.094,.222,m.brass,cut=.033)
            panel.box(.0,-.157,-.052,width-.241,.029,.074,m.warm)
            panel.box(.0,.09,-.164,width-.153,.291,.042,m.white)
            for u in (-1.,1.):
                panel.box(u*(width*.477),.372,.0,.077,.823,.121,m.bronze)
                panel.beam((u*(width*.394),.018,.081),(u*(width*.45),.286,.933),.039,m.brass,n=6)


def build(m):
    for s in (-1.,1.):
        corner(m.moved(side=s))
    harbour.crest(m)
    gate(m)
