"""Workshop luminaires, specimen card holders and a mechanical dusk dial."""
from __future__ import annotations

import math
from . import plan as a
from .motifs import pendant,plaque,sprig
from .mail import letter
from .botany import fern


def canopy(p):
    """Pair of gilt cantilevers over the receipt counter, carrying a toothed
    acoustic baffle and a shade. Nothing projects into the public corridors."""
    q=p.moved(y=a.COUNTER,z=a.LAND)
    for s in (-1.,1.):
        x=1.693*s
        q.box(x,.0,1.472,.126,.152,2.953,p.wood,True,cut=.031)
        q.box(x,.0,2.657,.172,.219,.322,p.brass)
        for f in (-1.,1.):
            q.beam((x,f*.046,2.041),(x,f*.978,2.826),.082,p.bronze)
            q.beam((x,f*.051,2.389),(x-s*.627,f*.043,2.852),.076,p.brass)
        q.box(x,.0,2.884,.156,2.847,.184,p.bronze,cut=.037)
        # Reflected task lighting, above head height and present in the geometry.
        q.box(.0,s*1.117,2.852,3.947,.193,.163,p.steel,cut=.039)
        q.box(.0,s*1.117,2.743,3.459,.144,.067,p.warm,cut=.026)
        q.box(.0,s*1.338,2.983,4.514,.079,.227,p.brass,cut=.031)
    for k in range(19):
        x=.229*(k-9)
        z=3.049+.283*math.cos(k*.174-.5*math.pi)
        q.box(x,.0,z,.173,2.689,.332,p.wood if k%5 else p.bronze,cut=.041)
        q.box(x,.0,z-.255,.063,.432,2*(z-3.)+.281,p.fabric,cut=.029)
        q.box(x,.0,z+.168,.108,2.563,.018,p.cobalt)
    for x in (-.84,.84):
        q.drum(x,1.246,2.639,.027,.027,.624,p.bronze,8)
    plaque(q.moved(.0,1.327,2.497,180.),"COLLECTIONS",2.736,.363,p.fabric,True)
    # Rugs mark the queue and both reading alcoves.
    for x,y,w,d in ((.0,1.426,3.739,1.823),(-3.672,-3.923,3.937,2.648),(3.672,-3.923,3.937,2.648)):
        u=q.moved(x,y,.017)
        u.box(.0,.0,.0,w,d,.018,p.fabric if x==0 else p.carpet,cut=.119,segments=3)
        for inset in (.047,.109,.198):
            u.rim(.0,.0,.009,w-2*inset,d-2*inset,.023 if inset<.13 else .033,.137,.009,p.linen)
        for s in (-1.,1.):
            for t in (-1.,1.):
                q2=u.moved(s*(w*.5-.284),t*(d*.5-.283),.017,yaw=45.)
                q2.box(.0,.0,.0,.139,.139,.017,p.linen)
                q2.box(.0,.0,.013,.074,.071,.012,p.bronze)
    # Low hanging shades directly over the two pigeonhole banks.
    for s in (-1.,1.):
        q=p.moved(s*4.829,-29.793,a.LAND)
        q.box(.0,.0,3.159,.318,2.633,.092,p.steel,cut=.068)
        q.box(-s*.293,.0,3.148,.527,2.411,.086,p.hull,cut=.041)
        q.box(-s*.442,.0,3.068,.157,2.252,.083,p.warm,cut=.061)
        for y in (-.966,.966):
            q.box(.0,y,2.787,.053,.067,.811,p.brass)
            q.beam((.0,y,2.851),(-s*.362,y,3.125),.041,p.bronze)
    # A tea tray for each pair of reading chairs. Nothing is placed at a
    # stand-up marker, even when all seats in the gallery are claimed.
    for s in (-1.,1.):
        q=p.moved(s*3.681,-33.717,a.LAND)
        q.drum(.0,.0,.067,.266,.266,.127,p.bronze,16,True)
        q.drum(.0,.0,.281,.096,.096,.423,p.steel,12,True)
        q.drum(.0,.0,.496,.362,.362,.073,p.wood,20,True)
        q.ring(.0,.0,.521,.371,.371,.019,.041,p.brass,24)
        if s>0.:
            for k in range(3):
                letter(q.moved(.07,.007,.542+.019*k,yaw=k*19.))
        else:
            q.box(.0,.072,.571,.379,.231,.073,p.indigo,cut=.019)
            q.box(.0,.072,.61,.379,.231,.014,p.brass,cut=.019)
            q.label("GRAFTS",.0,.072,.625,.291,.073,p.linen)
        q.drum(-.083,-.158,.546,.124,.124,.037,p.hull,14)
        q.drum(-.083,-.158,.611,.067,.067,.117,p.cobalt,12)
        q.ring(-.083,-.158,.674,.067,.067,.01,.022,p.hull,12)
        q.elevation().ring(.0,.619,.158,.046,.041,.013,.017,p.cobalt,12)


def dial(p):
    """A freestanding astrolabe, read from the negative Y side."""
    for x in (-1.634,1.634):
        p.drum(x,.0,.171,.239,.239,.342,p.graphite,12,True)
        p.drum(x,.0,1.259,.093,.093,2.139,p.bronze,12,True)
        p.drum(x,.0,2.248,.148,.148,.221,p.brass,12)
        p.box(x,.0,2.386,.126,.127,.127,p.warm,cut=.042)
    p.beam((-1.617,.0,1.832),(1.617,.0,1.832),.076,p.steel,n=8)
    e=p.elevation(z=1.818)
    for r in (.763,1.161,1.388):
        for j in range(24):
            u=math.pi*j/24.
            v=math.pi*(j+1)/24.
            P=(r*math.cos(u),r*math.sin(u),.0)
            Q=(r*math.cos(v),r*math.sin(v),.0)
            e.beam(P,Q,.034,p.brass if r>1.2 else p.bronze)
            if r>1.2:
                f=1.241 if j%4==0 else 1.299
                e.beam(P,(math.cos(u)*f,math.sin(u)*f,.0),.023,p.warm if j>=12 else p.cyan)
    for s in (-1.,1.):
        plaque(p.moved(s*1.116,-.036,2.035),"DAWN" if s>0 else "DUSK",.687,.192,p.cobalt,True)
    p.elevation().drum(.0,1.821,.067,.112,.112,.277,p.brass,12)
    p.elevation().drum(.0,1.821,.213,.084,.084,.037,p.white,12)


def needle(p):
    """The inner tip is hinged to the engraved astrolabe on the viewing rail."""
    p.box(.0,.0,.581,.052,.071,1.163,p.brass)
    p.elevation().drum(.0,.919,.0,.174,.174,.083,p.hull,16)
    p.elevation().drum(.0,.919,.059,.131,.131,.061,p.amber,16)
    for j in range(12):
        u=p.elevation(z=.919).moved(yaw=j*30.)
        u.box(.0,.221,.0,.033,.073,.048,p.brass)


def lamp(p):
    """Porcelain stair pendant, two tiers of indirect light."""
    for z,r,h,m in ((.178,.129,.244,p.bronze),(-.013,.448,.103,p.hull),(-.073,.476,.07,p.brass),
                    (-.204,.359,.226,p.linen),(-.294,.388,.113,p.brass),(-.352,.347,.063,p.warm)):
        p.drum(.0,.0,z,r,r,h,m,16)
    for k in range(8):
        q=p.moved(yaw=k*45.)
        q.box(.385,.0,-.162,.037,.045,.282,p.bronze)
        q.beam((.13,.0,.211),(.454,.0,.025),.049,p.brass)


def lamps(p):
    """A task-light circuit. Sixteen metres of suspended tubing follows
    the open axis and two stair runs, with all cables landing on steel."""
    for s in (-1.,1.):
        x=s*a.STAIR
        q=p.moved(x,-19.303,9.274)
        q.box(.0,.0,.0,.16,14.321,.131,p.graphite)
        for y in (-6.961,6.961):
            q.beam((.0,y,.0),(s*3.232,y-.208,-1.348),.093,p.steel)
            # Splay from a bracket rather than ending cables loose below the dome.
            angle=math.radians(45. if y>0 else 112.5)
            endpoint_x=s*(a.WALL*math.sin(angle)-a.STAIR)
            end_y=a.AXIS+a.WALL*math.cos(angle)+19.303
            q.beam((s*3.232,y-.208,-1.348),(endpoint_x,end_y,-1.791),.142,p.bronze)
        for y,h in ((-17.876,5.51),(-21.612,6.882),(-25.411,7.991)):
            lamp(p.moved(x,y,h))
            p.drum(x,y,(h+9.272)*.5,.033,.033,9.279-h,p.brass,8)
        q=p.moved(x,a.TAIL-1.136,9.271)
        q.box(.0,.0,.0,2.267,.073,.112,p.steel)
    # Central cross-members avoid the crown and support the arrival shades.
    q=p.moved(y=-12.337,z=9.269)
    q.box(.0,.0,.0,14.641,.143,.118,p.graphite)
    q.box(.0,.0,-.067,13.871,.092,.063,p.brass)
    for x,h in ((-3.312,4.762),(.0,5.217),(3.312,4.762)):
        p.drum(x,-12.337,(9.278+h)*.5,.031,.031,9.278-h,p.steel,8)
        lamp(p.moved(x,-12.337,h))
    for x in (-4.367,4.367):
        p.beam((x,-12.391,9.28),(x,a.AXIS+(a.WALL-abs(x)*math.sin(math.pi/8))/math.cos(math.pi/8),7.446),.064,p.brass)

