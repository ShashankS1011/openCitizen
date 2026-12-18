"""Serviceable linings behind each preserved facade. Z datum is the old street sill."""
from __future__ import annotations

import math

from . import forms as f,coves
from .layout import FLOOR,SOFFIT,WINDOWS,DEPTH,Floor
from .carve import SILL,CROWN,window


def lintel(p,lo,hi,y,t,z0,z1,mat,solid=True):
    p.box((lo+hi)*.5,y,(z0+z1)*.5,hi-lo,t,z1-z0,mat,solid)


def daylight(p,frame):
    """Splay each actual cut into a sill, a seat-depth jamb and a bronze air return."""
    short=frame.style=="deco"
    slate=frame.style=="block"
    skin=p.slate if slate else p.wall
    trim=p.steel if slate else p.bronze
    sill=SILL-FLOOR
    crown=CROWN-FLOOR
    height=crown-sill
    for x in frame.bays:
        u,width=window(frame.style,x)
        q=p.moved(u,frame.front.rear-.128)
        edge=x-u
        lintel(q,edge-3.799,edge+3.799,.0,.217,.0,sill,skin)
        lintel(q,edge-3.799,edge+3.799,.0,.217,crown,SOFFIT,skin)
        q.window(.0,.014,(sill+crown)*.5,width+.109,height+.115)
        for side in (-1.,1.):
            centre=(edge+side*(width*.5+3.798))*.5
            q.box(centre,.0,sill+height*.5,3.798+side*edge-.5*width,.208,height,skin,True)
            q.box(side*width*.5,-.035,sill+height*.5,.109,.383,height+.107,trim)
            q.box(side*(width*.5-.083),-.026,sill+height*.5,.036,.136,height,p.graphite)
            q.box(side*width*.274,.0,sill+height*.5,.057,.188,height,trim)
        q.box(.0,-.069,sill,width+.156,.471,.077,trim)
        q.box(.0,-.073,crown,width+.247,.514,.127,p.graphite)
        q.box(.0,-.051,crown-.279,width,.124,.043,trim)
        q.box(.0,-.317,crown-.052,width-.032,.067,.016,p.lit)
        for i in range(3):
            q.box(.0,-.171,sill-.218+i*.042,width-.221,.103,.023,trim)
        # Exterior shadow cap and edge fastenings. No simulated interior behind glass.
        q.box(.0,.184,crown+.078,width+.261,.50,.151,trim,cut=.061)
        q.box(.0,.152,sill-.055,width+.362,.385,.114,trim,cut=.056)
        for s in (-1.,1.):
            q.box(s*(width*.5+.015),.139,sill+.5*height,.145,.259,height+.189,trim,cut=.036)
            if short:
                for j in range(4):
                    q.box(s*(2.818+.182*j),.127,SOFFIT*.5,.085,.133,SOFFIT,trim,cut=.027)
        if not short:
            # A hooded air intake, explicitly seated on the original cladding.
            for side in (-1.,1.):
                for i in range(3):
                    q.box(side*(.5*width+.14+.063*i),.166,sill+.616,.033,.117,2.473,trim,cut=.014)


def media(p,style):
    return {"step":(p.stone,p.wall,p.wood,p.bronze,p.fabric),
            "block":(p.deck,p.wall,p.slate,p.steel,p.orange),
            "deco":(p.stone,p.plaster,p.timber,p.brass,p.wine)}[style]


def runner(p,axis,length,style):
    slab,skin,grain,trim,accent=media(p,style)
    q=p.moved(.0,axis)
    q.box(.0,.0,.003,length,1.048,.006,p.graphite,cut=.144)
    q.box(.0,.0,.007,length-.113,.97,.006,accent,cut=.121)
    n=round(length/.85)
    for i in range(n):
        x=((i+.5)/n-.5)*length
        q.box(x,.0,.011,length/n-.019,.879,.006,p.carpet if style!="block" else p.deck)
    for s in (-1.,1.):
        q.box(.0,.67*s,.005,length-.122,.038,.01,trim)
        q.box(.0,.687*s,SOFFIT-.054,length-.012,.08,.109,grain)
    for i in range(int(length//3.)):
        x=(i+.5-int(length//3)*.5)*2.938
        f.lamp(q,x,.0,.21,1.493,p.white if style=="block" else p.lit)


def spine(p,frame):
    """Public spine, always open between community rooms and the flats."""
    front=frame.front
    slab,skin,grain,trim,accent=media(p,frame.style)
    length=front.rear-front.front-.32
    mid=(front.front+front.rear)*.5
    p.box(.0,mid,.029,30.77,length+.264,.1,slab,True)
    p=p.moved(z=FLOOR)
    p.box(.0,mid,SOFFIT+.093,30.706,length+.218,.185,skin,True)
    # Two solid bridges either side of the cut, from the existing lobby.
    half=front.opening*.5
    for index,(lo,hi) in enumerate(((-15.41,front.gate-half),(front.gate+half,15.41))):
        lintel(p,lo,hi,front.front+.127,.20,.0,SOFFIT,skin)
        p.box((lo+hi)*.5,front.front+.23,.088,hi-lo,.037,.176,grain)
    lintel(p,front.gate-half,front.gate+half,front.front+.127,.20,2.824,SOFFIT,skin)
    for s in (-1.,1.):
        p.box(s*15.288,mid,SOFFIT*.5,.199,length+.311,SOFFIT,skin,True)
        end=p.moved(s*15.104,frame.spine,yaw=-90*s)
        f.plate(end,.0,.0,1.688,3.792,1.534,.18,grain,.171,4)
        f.plate(end,.0,-.112,1.688,3.56,1.317,.06,accent,.135,4)
        f.mark(end,"HOMES",.0,-.148,1.917,2.238,.366,p.lit)
        f.mark(end,"01   02   03   04",.0,-.148,1.361,2.781,.207,p.linen,"transit")
    wet=frame.style=="block"
    # Lie a flush plate over the original bevel. The blocker belongs to the room floor.
    p.box(front.gate,front.front-.062,-.034,front.opening-.203,.618,.069,trim,True,cut=.031)
    f.portal(p.moved(front.gate,front.front),front.opening,.55,2.793,skin,grain,
             "LOFTS" if wet else "RESIDENCES")
    runner(p,frame.spine,28.161,frame.style)
    coves.nave(p,frame)
    coves.lobby(p,frame)
    # The fourth bay doubles as the lobby. Clear route down its midline.
    x0=min(frame.bays,key=lambda v:abs(front.gate-v))
    q=p.moved(x0,front.front+.31)
    for s in (-1.,1.):
        q.box(3.704*s,3.179,SOFFIT*.5,.201,6.413,SOFFIT,skin,True)
        for j in range(5):
            y=.512+j*1.241
            q.box(3.604*s,y,SOFFIT*.5,.102,.177,SOFFIT,grain)
            q.box(3.565*s,y,1.874,.038,.067,1.693,trim)
        q.box(3.58*s,3.24,.882,.166,6.407,.054,trim)
    h=q.moved(2.96,3.662,yaw=-90)
    h.box(.0,.0,1.142,3.885,1.03,2.284,grain,True,cut=.089,segments=3)
    for row in range(4):
        for i in range(7):
            x=(i-3)*.536
            z=.491+row*.467
            f.plate(h,x,-.527,z,.513,.443,.052,skin if (i+row)%4 else p.timber,.031)
            h.box(x+.133,-.561,z-.031,.098,.033,.052,trim)
            h.box(x-.117,-.566,z+.122,.047,.031,.017,p.white if (5*i-row)%6==1 else p.slate)
    h.box(.0,.0,2.311,3.966,1.166,.096,trim,cut=.084)
    f.mark(h,"LOCKERS",.0,-.562,2.178,1.233,.105,p.lit)
    # Bench and a ribbed planter on the quieter side of the entry.
    q.box(-2.883,3.644,.217,.943,2.784,.434,grain,True,cut=.117,segments=3)
    q.box(-2.883,3.644,.49,.989,2.846,.122,accent,True,cut=.114,segments=3)
    for y in (1.637,5.661):
        f.fern(q,-2.934,y,1.417,y*3.)
    for i in range(5):
        y=.667+i*1.28
        q.box(.0,y,SOFFIT-.143,7.118,.246,.291,grain)
        q.box(.0,y,SOFFIT-.289,5.903,.073,.024,p.white if wet else p.lit)
    if wet:
        # Raised shutter end has a 1.22 m recess to the new lobby door.
        gate=p.moved(front.gate,front.front-.866)
        gate.box(.0,.0,2.747,4.706,.931,.272,p.graphite)
        for s in (-1.,1.):
            gate.box(1.945*s,.0,1.267,.597,.691,2.534,p.slate,True,cut=.073)
            for j in range(11):
                gate.box(1.943*s,-.362,.202+j*.207,.48,.058,.064,p.steel)
    daylight(p,frame)


def walk(p,frame):
    """Caps over the oblique cuts, sheltered outdoor gallery and two real pavilions."""
    front=frame.front
    px=front.gate
    slab,skin,grain,trim,accent=media(p,"deco")
    # Walk through the overlapping crescent ribs, then into a lit porch.
    p.box(px,-1.197,.038,1.839,7.869,.082,slab,True)
    p.box(px,-3.137,.017,1.774,4.757,.027,trim,True)
    p.box(px,2.543,.038,1.865,1.241,.082,slab,True)
    p.box(.0,4.077,.038,11.53,2.279,.082,slab,True)
    p.box(.0,8.607,.038,30.647,6.917,.082,slab,True)
    p=p.moved(z=FLOOR)
    # The exposed cut face along the right rib needs a longer return.
    for s in (-1.,1.):
        begin=-4.234 if s<0 else front.front
        length=2.731-begin
        x=px+.874*s
        y=begin+.5*length
        p.box(x,y,1.401,.109,length,2.815,skin,True)
        p.box(x-.051*s,y,.133,.033,length,.252,grain)
        p.box(x-.058*s,y,2.632,.049,length,.172,trim)
        p.box(x-.082*s,y,2.557,.027,length,.023,p.lit)
        for i in range(6):
            y0=begin+length*(i+.37)/6.
            p.box(x-.067*s,y0,1.213,.032,.108,2.283,grain)
            p.box(x-.081*s,y0,1.216,.024,.024,2.084,p.brass)
    # Chamfer the projecting original rib with a splayed reveal.
    for sign in (0.,.041):
        a=(2.693+sign,-6.632,1.401)
        b=(3.763+sign,-6.632,1.401)
        p.beam(a,b,.097,trim if sign else skin,depth=2.812,solid=not sign)
    p.box(px,-1.934,2.803,1.94,9.44,.156,skin,True)
    for i in range(5):
        f.lamp(p.moved(px,-4.181+i*1.508,-.619),.0,.0,.089,1.068)
    # Directional lettering just above the real arch, no folded-through desk.
    z=2.509
    p.box(px,-4.811,z,.979,.184,.273,grain,cut=.041)
    p.box(px,-4.811,z+.151,.727,.142,.157,trim)
    f.mark(p,"GARDEN",px,-4.907,z-.012,.823,.09,p.lit)
    f.portal(p.moved(px,2.411),1.802,.623,2.561,p.plaster,p.wood,"COURT")
    # A stem canopy reaches out into the inner arc. Its eaves have honest thickness.
    p.box(px,2.293,2.884,2.294,1.429,.236,p.wood,True,cut=.061)
    p.box(.0,4.308,3.221,11.748,2.951,.226,p.timber,True,cut=.153,segments=3)
    for i in range(21):
        p.box((i-10)*.554,4.309,3.072,.087,2.813,.099,p.wood)
    for s in (-1.,1.):
        x0=5.532*s
        for y in (3.13,4.773):
            p.drum(x0,y,1.584,.142,.142,3.168,p.bronze,13,True)
            p.drum(x0,y,.211,.173,.173,.422,p.brass,13)
        p.box(3.769*s,8.731,SOFFIT+.129,7.66,6.861,.26,p.plaster,True,cut=.157,segments=3)
        p.box(3.769*s,8.731,SOFFIT+.261,7.743,6.941,.063,p.wood,cut=.172,segments=3)
        p.box(7.691*s,8.761,SOFFIT*.5,.277,6.478,SOFFIT,p.plaster,True)
        for i in range(7):
            p.box(7.842*s,5.932+i*.939,SOFFIT*.5,.091,.162,SOFFIT,p.brass)
        # The two open teahouses share a grid with the paired flats.
        q=p.moved(11.425*s,8.729)
        for a in (-1.,1.):
            for b in (-1.,1.):
                q.drum(a*3.44,b*2.834,1.49,.112,.112,2.98,p.wood,12,True)
                q.drum(a*3.44,b*2.834,.233,.168,.168,.467,p.brass,12)
        for i in range(10):
            q.box((i-4.5)*.78,.0,3.143,.191,6.48,.157,p.timber,cut=.044)
        for y in (-2.838,2.838):
            q.box(.0,y,3.003,7.452,.228,.166,p.graphite,cut=.043)
    p.box(.0,8.75,SOFFIT+.057,.176,6.666,.219,p.plaster)
    runner(p,frame.spine,9.376,"deco")
    coves.throat(p)
    daylight(p,frame)


def build(p,style):
    frame=Floor(style,(),())
    if style=="deco":
        walk(p,frame)
    else:
        spine(p,frame)
