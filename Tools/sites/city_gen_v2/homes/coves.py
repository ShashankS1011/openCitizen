"""Service spines, pressed panels, removable ceiling coffers and apartment reveals."""
from __future__ import annotations

import math

from .forms import plate
from .layout import SOFFIT


def trim(p,x,y,w,h,z,slot):
    q=p.elevation(x,y,z)
    q.rim(.0,.0,.0,w,h,.021,.117,.024,slot,3)


def panel(p,body,accent,metal):
    """Pressure-formed maintenance door with inset gasket, dogging levers and filter."""
    plate(p,.0,.0,.0,1.16,1.412,.091,body,.127,3)
    plate(p,.0,-.048,.0,1.077,1.33,.032,p.graphite,.116,3)
    plate(p,.0,-.068,.0,1.006,1.249,.036,p.hull,.114,3)
    trim(p,.0,-.081,.681,.843,.117,metal)
    plate(p,.0,-.088,.117,.598,.743,.012,accent,.086,3)
    plate(p,.0,-.097,.037,.463,.312,.017,p.black,.043)
    for j in range(5):
        p.box(.0,-.117,-.071+.051*j,.411,.04,.017,p.steel)
    for s in (-1.,1.):
        for t in (-1.,1.):
            x,y=s*.419,t*.389
            b=p.elevation(x,-.089,y)
            b.drum(.0,.0,.0,.052,.052,.026,p.graphite,9)
            b.drum(.0,.0,.017,.031,.031,.024,metal,6)
            b.box(.0,-t*.032,.038,.014,.087,.012,p.tire)
    p.box(.0,-.113,-.382,.311,.056,.041,metal)
    for j in (-1,0,1):
        p.box(j*.099,-.117,.369,.069,.012,.024,p.lit if j==0 else metal)


def trunk(p,length,slot,chrome):
    for i,r in enumerate((.038,.068)):
        x=(i-.5)*.133
        p.drum(x,.0,length*.5,r,r,length,slot if i else chrome,9)
        for z in (.213,length*.41,length*.70,length-.147):
            p.drum(x,.0,z,r+.019,r+.019,.078,p.graphite,9)
            p.drum(x,.0,z+.037,r+.022,r+.022,.018,chrome,9)
    p.box(.0,.081,length*.5,.319,.068,length+.116,p.graphite)
    p.box(.0,.0,.103,.332,.261,.209,slot,cut=.059)
    p.box(.0,.0,length-.091,.349,.288,.182,slot,cut=.047)


def bay(p,plan,grain,accent,metal):
    """Composed window-side recess and vestibule. Use art cues, not a billboard."""
    q=p.moved(2.632,-.207)
    plate(q,.0,-.008,1.413,1.742,2.41,.033,p.stone,.176,3)
    trim(q,.0,-.029,1.643,2.312,1.413,metal)
    panel(q.moved(x=-.041,y=-.071,z=1.422),grain,accent,metal)
    for k in range(4):
        q.box(.0,-.086,.414+.067*k,1.112,.139,.027,grain)
    r=q.elevation(.0,-.086,2.364)
    r.ring(.0,.0,.0,.138,.138,.041,.036,grain,13)
    r.drum(.0,.0,.011,.061,.061,.018,p.lit,12)
    if plan.kind%2:
        trunk(p.moved(3.527,-.318),2.796,grain,metal)
    else:
        p.box(3.59,-.223,1.482,.147,.152,2.693,grain,cut=.049)
        p.box(3.59,-.302,1.481,.073,.022,1.552,p.lit)
    # Threshold has a low sill and a brass contour, flush with each corridor.
    q=p.moved(plan.front,-.635)
    q.box(.0,.0,.006,1.97,.697,.011,p.graphite,cut=.144,segments=3)
    q.box(.0,.0,.012,1.909,.631,.009,metal,cut=.139,segments=3)
    q.box(.0,.0,.016,1.858,.579,.009,p.deck,cut=.127,segments=3)
    for i in range(7):
        x=(i-3.)*.213
        q.box(x,.0,.022,.031,.372,.006,metal,cut=.014)
    # A collar on each side under an inset electrical slot. The two loads
    # clear the stock 1.6 metre leaf throughout its travel.
    for s in (-1.,1.):
        dx=plan.front+s*1.089
        for t in (-1.,1.):
            z=1.423+t*.898
            plate(p,dx,-.219,z,.191,.826,.084,metal,.041)
            plate(p,dx,-.269,z,.096,.743,.043,grain,.028)
            p.box(dx,-.292,z,.021,.027,.467,p.white)
        p.box(dx,-.228,1.449,.139,.057,.917,p.graphite,cut=.046)
    p.box(plan.front,-.204,2.714,2.321,.225,.403,grain,cut=.07)
    p.box(plan.front,-.322,2.742,1.999,.038,.218,p.slate)
    for s in (-1.,1.):
        for j in range(5):
            p.box(plan.front+s*(.439+.123*j),-.349,2.741,.045,.052,.183,metal)
    # Ceiling cove and under-cabinet power rail.
    q=p.moved(2.885,1.704,SOFFIT-.184)
    q.box(.0,.0,.0,1.599,2.787,.214,grain,cut=.183,segments=3)
    q.box(.0,.0,-.107,1.431,2.627,.043,p.graphite,cut=.155,segments=3)
    q.box(.0,.0,-.129,1.206,2.411,.038,accent,cut=.117,segments=3)
    q.box(-.663,.0,-.124,.046,2.171,.031,p.lit)
    for i in range(9):
        q.box(.031,(i-4)*.239,-.147,1.11,.059,.084,metal,cut=.021)
    p.box(3.36,1.633,2.917,.644,2.478,.423,p.wood,cut=.052)
    # Localised floor mosaic, with a direction change before the galley.
    q=p.moved(.963,3.321)
    q.ring(.0,.0,.013,.548,.548,.013,.011,metal,36)
    q.ring(.0,.0,.014,.604,.604,.021,.011,grain,36)
    for i in range(8):
        a=math.tau*i/8.
        v=q.moved(.46*math.cos(a),.46*math.sin(a),yaw=math.degrees(a))
        v.box(.0,.0,.014,.087,.022,.008,metal)


def nave(p,frame):
    span=frame.bay_y-frame.spine
    craft=frame.style=="block"
    grain,metal,accent=(p.slate,p.steel,p.orange) if craft else (p.wood,p.brass,p.fabric)
    glow=p.white if craft else p.lit
    q=p.moved(y=frame.spine)
    # Air plenum, dark reveal and continuous indirect emitter at both sides.
    for side in (-1.,1.):
        y=side*1.372
        q.box(.0,y,3.209,30.511,1.151,.183,p.graphite)
        q.box(.0,y,3.132,30.499,.941,.176,grain)
        q.box(.0,y-side*.437,3.038,30.481,.068,.026,glow)
        q.box(.0,y+side*.383,3.048,30.414,.081,.048,metal)
        # Individual filters sit between the real transverse load-bearing ribs.
        for i in range(8):
            x=(i-3.5)*3.8
            q.box(x,y,3.031,3.383,.563,.052,p.black,cut=.108)
            q.box(x,y,3.017,3.264,.491,.034,p.tire,cut=.092)
            for j in range(14):
                r=q.moved(x+(j-6.5)*.217,y,2.986,yaw=14.*side)
                r.box(.0,.0,.0,.067,.49,.071,p.trim if craft else p.bronze,cut=.022)
        for j in range(4):
            x=(j-1.5)*7.6
            t=q.moved(x,y=side*1.527)
            t.box(.0,.0,.003,5.264,.048,.006,metal)
            for sign in (-1.,1.):
                a=t.moved(sign*2.839,yaw=-sign*side*26.)
                a.box(.0,-.102*side,.004,.486,.047,.008,metal)
                a.box(.0,-.248*side,.004,.279,.056,.008,accent)
    # Do not let any low bracket enter the centre walk.
    for i in range(9):
        x=(i-4)*3.785
        t=q.moved(x)
        t.box(.0,.0,3.202,.266,4.63,.176,p.graphite,cut=.058)
        t.box(.0,.0,3.127,.152,4.596,.122,metal,cut=.042)
        for sign in (-1.,1.):
            a=(.0,sign*2.173,2.381)
            b=(.0,sign*1.304,3.082)
            for x1,width,slot in ((.0,.213,grain),(.111,.033,metal),(-.111,.033,metal)):
                t.beam((x1,a[1],a[2]),(x1,b[1],b[2]),width,slot,depth=.178)
            t.box(.0,sign*2.121,2.779,.236,.236,.859,grain,cut=.046)
            t.box(.0,sign*2.003,2.493,.167,.036,.121,glow,cut=.009)
            if i%2==1:
                continue
            # Compressed floor post and badge let residents recognise the
            # passage rhythm from the reverse direction.
            t.box(.0,sign*2.201,1.362,.232,.194,2.727,grain,True,cut=.049)
            t.box(.0,sign*2.11,1.867,.184,.047,.933,accent,cut=.018)
            t.box(.0,sign*2.074,1.879,.06,.059,.731,glow)
            t.box(.0,sign*2.16,.271,.305,.309,.542,p.graphite,True,cut=.074)
            t.box(.0,sign*2.16,.554,.291,.261,.048,metal,cut=.07)
    # Port and starboard escape of the main plenum. Conceal the open joint
    # of the deck reveals with independent splayed kick plates.
    for s in (-1.,1.):
        end=q.moved(s*14.986,yaw=-90.*s)
        for side in (-1.,1.):
            trunk(end.moved(2.061*side,-.017),2.723,grain,metal)


def lobby(p,frame):
    sf=frame.style
    g=frame.front.gate
    if sf=="step":
        # Frieze above the preserved concierge. Curved baffles turn the
        # hard podium seam into a lit soffit.
        q=p.moved(-.643,frame.front.front-.042)
        plate(q,.0,.0,2.142,5.036,1.421,.093,p.wood,.261,4)
        plate(q,.0,-.067,2.142,4.891,1.294,.065,p.slate,.234,4)
        for j in range(19):
            x=(j-9)*.241
            rise=.389+.657*(.5+.5*math.cos(.753*j))
            plate(q,x,-.127,2.126,.133,rise,.092,p.bronze if j%3 else p.brass,.044)
        for sign in (-1.,1.):
            q.box(2.17*sign,-.164,2.147,.024,.067,.639,p.lit)
        q.box(.0,-.101,2.995,5.112,.338,.134,p.wood,cut=.064)
        q.box(.0,-.218,2.944,4.821,.061,.041,p.lit)
        q.box(.0,-.081,1.372,4.874,.217,.066,p.brass,cut=.085)
        for i in range(5):
            x=-5.184+i*.339
            q.box(x,-.042,1.971,.127,.171,3.942,p.bronze,cut=.037)
            q.box(x,-.132,2.547,.042,.017,1.749,p.warm)
        a=p.moved(5.351,-5.428,1.558)
        panel(a,p.slate,p.fabric,p.brass)
    else:
        # Mark the rolling grille's full-down slot with flush safety tracery.
        q=p.moved(g,-8.421)
        q.box(.0,.0,-.021,4.641,.271,.028,p.slate)
        for s in (-1.,1.):
            for i in range(6):
                k=q.moved(s*(.796+i*.247),-.01,-.003,side=s,yaw=31.*s)
                k.box(.0,.0,.0,.116,.262,.019,p.orange)
        for x in (-1.33,1.33):
            trunk(q.moved(x,.527,-.041),2.531,p.slate,p.steel)


def throat(p):
    # Anodized ribs sit proud of the arcade, tapering away above the
    # shoulder zone. The side return also screens the existing planter.
    px=2.85
    for i in range(5):
        y=-3.767+i*1.487
        p.box(px,y,2.645,1.723,.173,.132,p.wood,cut=.033)
        for s in (-1.,1.):
            x=px+s*.777
            p.beam((x,y,2.108),(px+s*.364,y,2.613),.134,p.bronze,depth=.107)
            p.box(x,y,1.417,.079,.127,1.86,p.brass)
            p.box(x-s*.038,y,1.744,.027,.096,.531,p.lit)
            p.box(x,y,.327,.111,.148,.583,p.wood,cut=.04)
            p.box(x,y,2.549,.217,.163,.167,p.bronze,cut=.029)
        p.box(px,y,.012,1.51,.091,.024,p.brass)
    p.box(px,-.937,.009,1.347,6.92,.019,p.carpet,cut=.207)
    q=p.moved(3.204,-6.751)
    plate(q,.0,.0,1.356,1.133,2.722,.168,p.wood,.127)
    for i in range(5):
        x=(i-2)*.209
        plate(q,x,-.091,1.38,.114,2.451-.197*abs(i-2),.121,p.brass,.046)
    for i in (-1.,1.):
        q.box(.197*i,-.167,1.496,.058,.047,1.056,p.lit)
    # Garden side of a restored frame, fluted launch rails and a small
    # curved face above the two suite thresholds.
    for sign in (-1.,1.):
        x=sign*5.641
        p.box(x,5.319,2.957,4.087,.281,.271,p.bronze,cut=.101)
        for j in range(5):
            p.box(sign*(4.071+.244*j),5.109,1.377,.062,.132,2.572,p.brass,cut=.027)
