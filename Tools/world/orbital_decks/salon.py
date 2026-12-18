"""Sundial. A two-sided bar and a lounge looking down on the axial harbour."""
from __future__ import annotations

import math

from ...sites.city_gen_v2.waterfront_mesh import oval


def bottle(p,x,y,z,tint,h=.274):
    q = p.moved(x,y,z)
    q.loft([oval(0.,0.,zh,.038*r,.038*r,10) for zh,r in
            ((0.,.8),(.008,1.),(h*.64,1.),(h*.70,.9),(h*.82,.36),(h,.36))],tint)
    q.drum(0.,0.,h*.414,.039,.039,h*.242,p.stone,10)
    q.drum(0.,0.,h-.012,.016,.016,.027,p.brass,10)


def reserve(p,x,y,z,tint,tall,kind,rotation):
    # Wicker-wrapped cider, fluted cordials and square faceted flasks.
    # Each neck gets a lip, closure and tamper ring. The paper labels face
    # forward, with a little rotation where the keeper put the bottle back.
    q=p.moved(x,y,z,rotation)
    w=(.041,.036,.047,.043)[kind]
    shoulder=(.543,.482,.716,.649)[kind]
    neck=(.406,.315,.522,.247)[kind]
    powder=(1.,1.,.45,.78)[kind]
    hi=tall
    q.loft([oval(0.,0.,h*hi,v*w,v*w,14,power=powder) for h,v in (
        (.0,.85),(.037,1.),(shoulder,1.),(shoulder+.063,.91),
        (.841,neck),(.94,neck),(.941,neck+.057),(.985,neck+.054))],tint)
    paper=(p.stone,p.wine,p.linen,p.slate)[kind]
    lbl=hi*(.306,.292,.399,.359)[kind]
    depth=hi*(.268,.309,.332,.177)[kind]
    q.loft([oval(0.,0.,h,w+.001,w+.001,14,power=powder) for h in
            (lbl-depth*.5,lbl+depth*.5)],paper)
    crest=q.elevation(.0,-w-.002,lbl)
    crest.drum(.0,.0,.0,.013,.018,.003,p.brass if kind!=2 else p.blue,10)
    crest.box(.0,.0,.002,.009,.003,.002,p.wine)
    q.drum(.0,.0,hi-.004,w*neck+.003,w*neck+.003,.017,p.brass if kind!=2 else p.tire,12)
    q.drum(.0,.0,hi*.906,w*neck+.001,w*neck+.001,.011,p.red if kind==0 else p.brass,12)


def stemware(q,side,count):
    q.box(side,.0,.318,.346,.143,.022,q.steel,cut=.018)
    for i in range(count):
        x=side+(i-(count-1)*.5)*.101
        q.drum(x,.0,.298,.038,.038,.009,q.silver,16)
        q.drum(x,.0,.25,.006,.006,.092,q.steel,12)
        q.loft([oval(x,.0,z,r,r,16) for z,r in
                ((.107,.041),(.137,.045),(.165,.042),(.193,.031),(.21,.008))],q.steel,False,False)
        q.ring(x,.0,.106,.042,.042,.005,.008,q.brass,16)


def cellar(p):
    # Workaday spirits below, stemware and carafes above, large tea tins
    # beside a brass cask. Occupied shelf depths end at the brass grill.
    assortment=(
        ((-.37,0),(-.252,0),(-.034,2),(.214,3),(.331,3)),
        ((-.301,3),(-.154,3),(-.042,0),(.285,2)),
        ((-.339,1),(-.224,1),(-.116,1),(.207,0),(.348,0)),
        ((-.317,2),(.029,0),(.173,2),(.284,2)),
        ((-.336,3),(-.226,3),(-.114,1)),
        ((-.316,1),(-.202,3),(.06,0),(.198,1),(.35,0)),
        ((.118,2),(.231,2),(.344,0)),
        ((-.344,1),(-.216,1),(-.088,1),(.337,2)),
        ((-.346,0),(.108,2),(.225,0),(.344,1)),
        (),
        ((-.346,2),(-.214,0),(.174,1),(.299,1)),
        ((-.346,3),(-.195,1),(.207,3),(.342,3)))
    for n,row in enumerate(assortment):
        j,i=divmod(n,4)
        q=p.moved((i-1.5)*.979,1.351,(1.2465,1.6595,2.0705)[j])
        for k,(x,kind) in enumerate(row):
            tint=(p.blue,p.cobalt,p.fabric,p.indigo,p.black,p.wine,p.red,p.sage)[(n*3+k*5)%8]
            height=(.273,.308,.218,.297)[kind]+.011*((n+k*3)%4-2)
            reserve(q,x,.047*math.sin(n*45.+k*16.),0.,tint,height,kind,((n*13+k*7)%31)-15.)
        if n in (4,6):
            stemware(q,.191 if n==4 else -.19,3)
        if n in (1,3,7,8,10,11):
            x={1:.101,3:-.169,7:.114,8:-.116,10:-.019,11:.034}[n]
            height=.107+.032*(n%4)
            q.drum(x,.016,height*.5,.068,.068,height,q.brass if n%2 else q.wine,16)
            q.drum(x,.016,height+.009,.071,.071,.018,q.silver,16)
            q.box(x,-.054,.5*height,.068,.004,.057,q.linen)
            q.box(x,-.057,.5*height,.044,.004,.016,q.blue)
        if n==9:
            for side in (-1.,1.):
                x=side*.214
                q.box(x,.036,.036,.33,.284,.072,q.bronze,cut=.014)
                barrel=q.elevation(x,.181,.195)
                barrel.loft([oval(0.,.0,z,r,r,20) for z,r in
                    ((0.,.112),(.038,.128),(.148,.139),(.266,.128),(.303,.112))],q.timber)
                for z in (.042,.252):
                    barrel.drum(.0,.0,z,.132,.132,.018,q.brass,20)
                barrel.drum(.0,.0,.312,.028,.028,.047,q.bronze,12)
                barrel.drum(.0,.0,.351,.012,.012,.048,q.steel,10)
                q.drum(x,-.174,.139,.009,.009,.123,q.silver,10)


def cocktail_bar(p,*,open_middle=False,label="SUNDIAL"):
    """Keep each stock interaction at its documented local transform.
    The top is at 1.08 m, cushions at 0.77 m. The clear working aisle allows
    a 40 cm capsule behind the counter and a backbar visible over the staff.
    """
    p.taper(0.,-.486,0.,3.946,.53,.085,[(.0,.016),(.17,.016),(.216,0.),(.939,0.)],p.wood,True)
    p.box(0.,-.48,.109,3.951,.568,.165,p.black,cut=.064)
    for i in range(39):
        x = (i-19)*.098
        p.box(x,-.758,.581,.062,.074,.699,p.timber,cut=.015)
    p.taper(0.,-.491,.923,4.,.749,.109,[(0.,.021),(.022,0.),(.066,0.)],p.brass)
    p.taper(0.,-.493,.982,4.012,.772,.113,[(0.,.012),(.022,0.),(.086,0.),(.098,.011)],p.stone,True,4)
    p.box(0.,-.798,.899,3.826,.035,.021,p.warm)
    if open_middle:
        # Standing service has a clean central lane with the rails
        # terminated at the two inner brackets, clear of guest boots.
        for side in (-1.,1.):
            p.beam((side*.604,-.913,.274),(side*1.906,-.913,.274),.045,p.brass,n=10)
    else:
        p.beam((-1.906,-.913,.274),(1.906,-.913,.274),.045,p.brass,n=10)
    for i in range(4):
        x = -1.855+i*1.23666
        p.beam((x,-.75,.274),(x,-.913,.274),.041,p.brass,n=8)
    for x in ((-1.18,1.18) if open_middle else (-1.18,0.,1.18)):
        p.drum(x,-1.12,.035,.238,.238,.07,p.graphite,20)
        p.drum(x,-1.12,.358,.049,.049,.692,p.brass,12,True)
        p.ring(x,-1.12,.307,.206,.206,.021,.022,p.silver,20)
        p.beam((x-.202,-1.12,.307),(x+.202,-1.12,.307),.023,p.brass,n=8)
        p.drum(x,-1.12,.641,.223,.223,.084,p.bronze,24)
        p.loft([oval(x,-1.12,z,r,r,24) for z,r in
                ((.663,.218),(.682,.235),(.729,.241),(.761,.227),(.77,.202))],p.fabric,True)
        p.ring(x,-1.12,.684,.24,.24,.013,.009,p.brass)
        p.drum(x,-.686,1.083,.08,.08,.006,p.wood)
        p.ring(x,-.686,1.09,.081,.081,.003,.014,p.bronze)
    for x in (-1.679,.588):
        salt = p.moved(x,-.441,1.08)
        salt.box(0.,0.,.014,.329,.319,.028,p.tire,cut=.03)
        for k in range(9):
            salt.box(0.,(k-4)*.032,.03,.296,.011,.01,p.steel)
        for k in range(2):
            salt.loft([oval(k*.1-.055,0.,z,r,r,12) for z,r in
                       ((.032,.028),(.122,.032),(.139,.026))],p.silver,False,False)
    bottle(p,-1.428,-.262,1.081,p.fabric)
    bottle(p,1.731,-.469,1.081,p.cobalt)
    # Rear storage bank, with exposed casks below the service shelf.
    p.box(0.,1.496,.596,4.,.728,1.192,p.wood,True,cut=.089,segments=3)
    p.box(0.,1.465,1.204,4.032,.738,.085,p.stone,cut=.083,segments=3)
    p.box(0.,1.784,1.989,3.984,.173,1.786,p.black,True)
    for i in range(4):
        x = (i-1.5)*.958
        p.elevation(x,1.134,.611).box(0.,0.,.014,.94,1.,.051,p.bronze,cut=.042)
        p.elevation(x,1.134,.611).box(0.,0.,.057,.883,.963,.046,p.slate,cut=.041)
        p.box(x,1.019,.923,.616,.052,.039,p.silver)
        p.elevation(x,1.704,1.927).box(0.,0.,.049,.951,1.516,.081,p.bronze,cut=.129,segments=3)
        for k in range(12):
            p.box(x+(k-5.5)*.071,1.596,1.934,.032,.059,1.206,p.brass,cut=.009)
    for i in range(5):
        p.box((i-2)*.979,1.46,2.067,.045,.554,1.668,p.bronze)
    for z in (1.635,2.046,2.457):
        p.box(0.,1.447,z,3.976,.529,.049,p.wood)
        p.box(0.,1.174,z,3.976,.034,.033,p.brass)
        p.box(0.,1.218,z-.039,3.915,.047,.027,p.warm)
    cellar(p)
    p.taper(0.,1.45,2.493,4.12,.907,.111,[(0.,.059),(.078,0.),(.395,0.),(.421,.038)],p.wood)
    p.elevation().box(0.,2.72,-.966,3.738,.333,.156,p.black,cut=.068,segments=3)
    p.text(label,0.,.879,2.72,1.594,.184,p.warm)
    for side in (-1,1):
        p.box(side*1.328,.875,2.713,.706,.029,.022,p.brass)
        p.box(side*1.971,1.109,2.013,.067,.079,1.732,p.steel)


def horizon(q,w,entry=False):
    # Outer face +Y, pressure window. A row of north panels omits the
    # centre bay for the skyway threshold.
    for i in range(round(w/4)):
        x = (i+.5)*4.-w*.5
        if entry and x==-4.:
            continue
        q.box(x,0.,.34,4.,.348,.68,q.slate,True)
        q.window(x,0.,2.959,4.,4.731)
        q.box(x,0.,5.741,4.,.386,1.129,q.hull,True)
        q.box(x,-.227,.627,3.942,.23,.075,q.timber)
        q.box(x,-.233,.502,3.896,.083,.034,q.warm)
        q.box(x,-.247,5.341,3.98,.331,.243,q.wood)
        q.box(x,-.359,5.235,3.799,.259,.088,q.warm)
        q.box(x,.239,5.684,3.93,.244,.824,q.slate,cut=.074)
        q.box(x,.258,5.687,3.427,.338,.55,q.trim,cut=.121)
        q.beam((x-1.881,-.339,1.013),(x+1.881,-.339,1.013),.064,q.bronze,n=10)
        for s in (-1.,1.):
            xx = x+s*1.906
            q.box(xx,0.,3.014,.192,.571,6.028,q.graphite,True)
            q.box(xx,-.298,2.638,.146,.111,5.276,q.wood)
            q.box(xx,-.366,2.381,.04,.024,3.99,q.brass)
            q.beam((xx,-.282,1.013),(xx,-.363,1.013),.071,q.brass)
            q.beam((xx,.17,3.869),(xx-s*1.079,.17,5.482),.249,q.hull)
            q.beam((xx,-.248,3.991),(xx-s*.875,-.248,5.256),.139,q.bronze)
            q.beam((xx,-.299,4.15),(xx-s*.833,-.299,5.25),.051,q.warm)


def panorama(p):
    """Central chandelier and suspended radial ceiling on a glass viewing deck."""
    # Exposed edges on three sides. The north edge abuts the walk and
    # carries the back of the banquette instead of a view into the rail girder.
    p.box(0.,0.,-.271,24.,20.,.542,p.slate,True)
    p.box(0.,0.,6.322,24.,20.,.549,p.hull,True)
    horizon(p.moved(y=-9.798,yaw=180.),24.)
    horizon(p.moved(x=11.798,yaw=-90.),20.)
    horizon(p.moved(x=-11.798,yaw=90.),20.)
    for x,w in ((-5.,14.),(9.,6.)):
        p.box(x,9.794,3.026,w,.412,6.052,p.graphite,True)
        p.box(x,9.556,1.005,w,.127,2.01,p.wood)
        p.box(x,9.553,2.,w,.203,.051,p.brass)
        p.box(x,9.536,2.051,w,.126,.022,p.warm)
        for i in range(round(w/.211)):
            p.box(x-w*.5+.09+i*.211,9.551,3.947,.128,.156,3.802,p.timber,cut=.041)
        p.box(x,9.459,5.864,w,.522,.329,p.wood)
    p.box(4.,9.795,5.61,4.,.41,.93,p.slate,True)
    p.elevation().box(4.,4.116,-9.547,3.618,.927,.157,p.black,cut=.174)
    p.text("DEPARTURES",4.,9.449,4.123,2.736,.271,p.warm)
    for i in range(6):
        for j in range(5):
            x,y = i*4.-10,j*4.-8
            p.box(x,y,.004,3.983,3.983,.019,p.stone,cut=.051)
            p.box(x,y,-.515,3.798,3.88,.196,p.trim,cut=.44)
            p.box(x,y,-.609,3.438,3.422,.159,p.cobalt,cut=.524)
            p.box(x,y,6.669,3.969,3.969,.224,p.slate,cut=.148)
            p.box(x,y,6.777,3.529,3.443,.138,p.trim,cut=.29)
    for i in range(24):
        x = float(i)-11.5
        p.box(x,0.,5.912,.956,19.66,.342,p.wall,cut=.201)
        for j in range(4):
            p.box(x+(j-1.5)*.197,0.,5.726,.104,19.46,.098,p.timber,cut=.026)
    # Inlaid circular carpet and overhead lantern canopy.
    q = p.moved(x=-2.32,y=.56)
    q.drum(0.,0.,.018,7.084,7.084,.01,p.carpet,96)
    q.drum(0.,0.,.028,3.654,3.654,.01,p.fabric,80)
    q.drum(0.,0.,5.688,6.667,6.667,.214,p.wood,96)
    for radius in (3.411,3.654,6.841,7.088):
        q.ring(0.,0.,.031,radius,radius,.046,.018,p.brass,96)
    for radius in (1.923,3.246,5.038,6.711):
        q.ring(0.,0.,5.371,radius,radius,.154,.623,p.bronze,80)
        q.ring(0.,0.,5.046,radius-.02,radius-.02,.111,.044,p.warm,80)
    for i in range(24):
        u = q.moved(yaw=i*15.)
        u.beam((.616,0.,5.437),(6.578,0.,5.437),.116,p.timber,.335)
        u.box(6.285,0.,.037,.806,.036,.012,p.brass)
    for i in range(19):
        u = q.moved(yaw=i*137.508)
        radius = .371*math.sqrt(i+.25)
        h = 3.47+.56*math.sin(i*.605)
        u.beam((radius,0.,h+.3),(radius,0.,5.618),.021,p.brass,n=8)
        u.loft([oval(radius,0.,h+z,r,r,20) for z,r in
                ((-.128,.083),(-.081,.141),(.059,.169),(.132,.148),(.206,.082))],p.warm)
        u.drum(radius,0.,h+.224,.091,.091,.122,p.bronze,16)
        u.ring(radius,0.,h+.128,.152,.152,.018,.031,p.brass)
        u.drum(radius,0.,h-.132,.091,.091,.049,p.brass,16)
    # Waiting bench / communal low table. Seat instances remain independent
    # so their seat, hand and partner transforms reach the SmartObject registry.
    for x,y in ((-4.983,4.076),(-.525,-3.162),(-6.624,-.712)):
        p.drum(x,y,.099,.458,.458,.198,p.bronze,24,True)
        p.drum(x,y,.313,.241,.241,.398,p.wood,18,True)
        p.drum(x,y,.504,.629,.629,.074,p.timber,36,True)
        p.ring(x,y,.547,.606,.606,.043,.021,p.brass,36)
        for i in range(2):
            p.drum(x-.193+i*.299,y-.163+i*.304,.555,.091,.091,.022,p.bronze)
            p.drum(x-.193+i*.299,y-.163+i*.304,.612,.053,.053,.119,p.stone)
            p.drum(x-.193+i*.299,y-.163+i*.304,.676,.041,.041,.011,p.wood)
    # The visible exterior has the same dimensions and placement as the lounge.
    for s in (-1.,1.):
        x = s*11.819
        p.beam((x,-9.819,-1.211),(x,9.79,-1.211),.58,p.slate)
        p.beam((x,-9.819,6.442),(x,9.79,6.442),.56,p.slate)
        for j in range(5):
            y = (j-2)*4.
            p.beam((x,y-1.977,-1.19),(x,y+1.997,-.304),.181,p.steel)
            p.box(x+s*.289,y,6.461,.085,3.671,.136,p.warm)
    for x in (-11.918,-8.,0.,8.,11.918):
        p.beam((x,-10.,-1.205),(x,10.,-1.205),.466,p.hull)
    for y in (-9.87,9.82):
        p.beam((-12.,y,-1.21),(12.,y,-1.21),.541,p.slate)
        p.beam((-12.,y,6.517),(12.,y,6.517),.568,p.slate)
    p.elevation(0.,-10.14,.016).box(0.,0.,.029,21.863,1.677,.255,p.cobalt,cut=.279)
    p.text("SUNDIAL    02",0.,-10.343,-.04,12.976,.984,p.warm)

