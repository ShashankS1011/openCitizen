"""Ground-floor homes. Each front, service wall and daylight end is fitted separately.

The shared threshold is a moving leaf in game. A recessed bathroom return
leaves sight through the flat to the real window at the far end of the bay.
"""
from __future__ import annotations

import math

from Tools.sites.city_gen_v2.guesthouse import objects as obj, textiles

from . import forms as f,coves
from .layout import DEPTH,ENTRY,FLOOR,HEIGHT,SOFFIT


def palette(p,kind):
    return ((p.wood,p.fabric,p.brass,p.wall),
            (p.timber,p.wine,p.bronze,p.plaster),
            (p.slate,p.orange,p.steel,p.hull),
            (p.wood,p.indigo,p.brass,p.stone))[kind]


def partition(p,plan):
    grain,accent,metal,skin=palette(p,plan.kind)
    # Plan coordinates are measured from the exterior face of each apartment.
    p.box(.0,DEPTH*.5,.003,7.537,DEPTH,.006,p.timber if plan.kind in (0,3) else p.stone)
    for s in (-1.,1.):
        p.box(3.746*s,DEPTH*.5,SOFFIT*.5,.108,DEPTH,SOFFIT,skin,True)
        p.box(3.678*s,DEPTH*.5,.117,.062,DEPTH-.017,.201,grain)
        p.box(3.63*s,DEPTH*.5,SOFFIT-.09,.15,DEPTH-.117,.156,metal)
    inner=(plan.front-ENTRY*.5,plan.front+ENTRY*.5)
    for lo,hi in ((-3.73,inner[0]),(inner[1],3.73)):
        p.box((lo+hi)*.5,.0,SOFFIT*.5,hi-lo,.393,SOFFIT,skin,True)
        p.box((lo+hi)*.5,-.205,.121,hi-lo,.064,.236,grain)
        # Vertically slotted air return and a reveal in the public gallery.
        p.box((lo+hi)*.5,-.211,2.917,hi-lo,.058,.136,grain)
        for j in range(3):
            p.box((lo+hi)*.5,-.245,2.876+j*.038,hi-lo,.028,.015,metal)
    p.box(plan.front,.0,(HEIGHT+SOFFIT)*.5,ENTRY,.393,SOFFIT-HEIGHT,skin,True)
    # Deep casing hides the single leaf in its full open position. Front
    # jamb reveal is kept wider than the friction margin of the moving leaf.
    q=p.moved(plan.front,.0)
    for s in (-1.,1.):
        x=s*(ENTRY*.5+.041)
        q.box(x,.0,1.214,.104,.453,2.428,metal)
        q.box(x,-.243,1.227,.063,.043,2.369,grain,cut=.017)
        q.box(x,-.271,1.749,.029,.026,.718,p.lit)
        q.box(x,.216,1.12,.024,.066,.865,accent)
    q.box(.0,.0,2.453,1.874,.506,.116,metal,cut=.039)
    q.box(.0,-.249,2.447,1.711,.093,.043,p.graphite)
    q.box(.0,-.249,2.423,.884,.074,.025,p.white)
    q.box(.0,.0,.01,ENTRY+.12,.521,.022,p.trim,True,cut=.048)
    for i in (-1.,1.):
        q.box(.0,i*.213,.022,ENTRY-.023,.021,.008,p.graphite)
    # Host-normal changes which side the brass badge is seen from.
    r=p.moved(-2.357,-.207)
    f.plate(r,.0,.0,1.709,1.782,1.225,.083,grain,.111,3)
    f.plate(r,.0,-.044,1.71,1.686,1.129,.022,accent,.094,3)
    art=r.elevation(.0,-.064,1.668)
    art.ring(.0,.0,.009,.349,.349,.034,.042,metal,28)
    art.drum(.185,.231,.043,.094,.094,.037,p.lit,14)
    for j in range(9):
        x=(j-4)*.148
        rise=.137+(.5+.5*math.sin(j*1.471+plan.kind))*.271
        art.box(x,-.311+rise*.5,.046,.084,rise,.064,p.sand if j%4 else metal,cut=.019)
    r.box(.0,-.019,2.407,1.913,.203,.107,metal,cut=.04)
    r.box(.0,-.104,2.361,1.711,.072,.038,p.lit)
    coves.bay(p,plan,grain,accent,metal)
    # Entry rails and a strip light lead the eye towards the glazing.
    p.box(plan.front,1.126,.012,.894,1.189,.012,p.carpet,cut=.073)
    for x in (plan.front-.708,plan.front+.708):
        p.box(x,2.809,SOFFIT-.047,.052,5.193,.091,grain)
    f.lamp(p,plan.front,1.604,.197,1.493,p.white if plan.kind==2 else p.lit)


def wash(p,plan):
    grain,accent,metal,skin=palette(p,plan.kind)
    edge,end=plan.wet
    # Leave a generous opening at the near end of the service wall.
    near=.692
    far=near+1.322
    centre=(-3.699+edge)*.5
    w=edge+3.699
    p.box(centre,.5*(end+.167),.016,w,end-.147,.034,p.stone,True)
    p.box(centre,end,SOFFIT*.5,w+.131,.163,SOFFIT,skin,True)
    for y0,y1 in ((.153,near),(far,end)):
        p.box(edge,(y0+y1)*.5,SOFFIT*.5,.157,y1-y0,SOFFIT,skin,True)
        p.box(edge+.079,(y0+y1)*.5,.219,.057,y1-y0,.427,grain)
    p.box(edge,(near+far)*.5,(2.337+SOFFIT)*.5,.157,far-near,SOFFIT-2.337,skin,True)
    # Sliding blind track and closed return. Curtain is tied by the post,
    # keeping 1.2 m of usable opening on the short travel from sitting area.
    p.box(edge,(near+far)*.5,2.318,.23,far-near+.128,.09,metal)
    p.box(edge,(near+far)*.5,.019,.17,far-near+.072,.035,metal,True)
    for y in (near,far):
        p.box(edge+.021,y,1.173,.186,.103,2.341,grain)
    q=p.moved(edge-.069,far-.099,yaw=90.)
    textiles.drop(q,.0,.0,.387,.113,2.307,accent,.72,plan.kind+71)
    f.lamp(p,centre,1.367,.277,1.672,p.white)
    # A tiled wet recess with a linear waste, exposed riser and overhead rose.
    x0=-3.163
    p.box(x0,end-.672,.061,1.046,1.107,.073,p.slate,True,cut=.108,segments=2)
    p.box(x0,end-.967,.102,.662,.051,.011,p.graphite)
    p.drum(x0,end-.196,1.186,.027,.027,2.11,metal,8)
    p.box(x0,end-.417,2.218,.048,.471,.044,metal)
    p.drum(x0,end-.691,2.209,.161,.161,.048,p.steel,14)
    p.drum(x0,end-.697,2.181,.134,.134,.017,p.slate,14)
    f.plate(p,x0,end-.157,1.122,.469,.167,.118,accent,.043)
    for s in (-1.,1.):
        p.elevation(x0+.147*s,end-.232,1.12).drum(.0,.0,.0,.047,.047,.086,p.silver,11)
    # Cantilever WC with a wall-hung service tank, opposite a ceramic basin.
    x0=edge-.632
    q=p.moved(x0,end-.434)
    q.box(.0,.201,.495,.571,.275,.871,skin,True,cut=.071)
    q.taper(.0,-.071,.043,.451,.739,.175,((.0,.071),(.232,.026),(.382,.0)),p.wall,True,3)
    q.drum(.0,-.107,.447,.227,.333,.055,p.stone,14)
    q.drum(.0,-.107,.473,.196,.286,.027,p.wall,14)
    f.plate(q,.0,.061,.812,.183,.081,.042,p.steel)
    b=p.moved(centre-.194,.451,yaw=180.)
    b.box(.0,.0,.528,1.394,.526,.697,grain,True,cut=.048)
    b.box(.0,.0,.877,1.469,.563,.096,p.stone,True,cut=.062)
    b.drum(.0,-.033,.948,.321,.208,.077,p.wall,16)
    b.drum(.0,-.044,.979,.277,.15,.032,p.steel,16)
    b.box(.0,.153,1.042,.059,.055,.296,metal)
    b.box(.0,.077,1.176,.062,.196,.045,metal)
    for i in range(2):
        f.plate(b,.0,-.261,.366+i*.291,1.293,.254,.026,p.timber)
        b.box(.0,-.283,.439+i*.291,.231,.047,.026,metal)
    f.plate(b,.0,.201,1.779,1.127,1.042,.069,metal,.119,4)
    f.plate(b,.0,.149,1.779,1.058,.97,.042,p.silver,.111,4)
    for s in (-1.,1.):
        b.box(s*.527,.111,1.777,.037,.047,.714,p.white)
        b.drum(s*.532,.0,1.041,.047,.047,.223,p.sage if s>0 else p.linen,8)
    for i in range(3):
        z=1.075+i*.091
        p.box(-3.57,.933,z,.231,.519,.088,p.linen if i%2 else p.indigo,cut=.041)
    p.box(-3.556,.937,1.024,.268,.576,.055,metal)


def galley(p,plan):
    """Appliances mounted to the service return, with a passable aisle."""
    grain,accent,metal,skin=palette(p,plan.kind)
    q=p.moved(3.331,1.641,yaw=-90.)
    q.box(.0,.0,.461,2.469,.616,.875,grain,True,cut=.059,segments=2)
    q.box(.0,.0,.898,2.502,.681,.089,skin,True,cut=.076,segments=2)
    q.box(.0,.262,1.477,2.462,.095,1.104,p.slate,True)
    for i in range(5):
        x=(i-2)*.473
        f.plate(q,x,-.313,.512,.451,.721,.041,accent if i==1 else grain,.029)
        q.box(x,-.349,.784,.242,.051,.029,metal)
        if i in (0,4):
            f.plate(q,x,-.349,.476,.381,.339,.026,p.graphite)
            q.box(x,-.377,.709,.267,.018,.027,p.lit)
    q.box(.0,.024,2.347,2.43,.471,.717,grain,True,cut=.047)
    for i in range(4):
        x=(i-1.5)*.581
        f.plate(q,x,-.217,2.337,.553,.645,.052,skin,.034)
        q.box(x,-.244,2.074,.261,.034,.028,metal)
    q.box(.0,-.161,1.978,2.27,.057,.039,p.white)
    # Induction plate, hob rings and water point.
    q.box(.663,-.035,.953,.812,.494,.034,p.graphite,cut=.047)
    for sign in (-1.,1.):
        q.ring(.666+sign*.173,-.033,.974,.147,.147,.012,.012,p.orange,15)
    q.box(-.423,-.023,.947,.561,.404,.022,p.steel,cut=.091)
    q.box(-.423,-.023,.961,.461,.316,.013,p.slate,cut=.071)
    q.box(-.292,.179,1.057,.053,.054,.251,metal)
    q.box(-.292,.084,1.176,.056,.245,.059,metal)
    q.box(-.292,-.025,1.155,.051,.059,.113,p.silver)
    for i in range(5):
        x=.093+.194*i
        q.box(x,.112,1.562,.757/5.,.207,.028,metal)
        q.drum(x,.123,1.678,.066,.066,.193,(p.sage,p.hull,accent,p.brass,p.carpet)[i],10)
        q.drum(x,.123,1.778,.069,.069,.029,p.steel,10)
    obj.cup(q,-.917,.0,.943,23.,plan.kind==2)
    if plan.kind in (0,3):
        a=p.moved(2.417,2.667)
        a.box(.0,.0,.509,.866,.401,1.003,grain,True,cut=.075)
        a.box(.0,.0,1.041,1.084,.517,.096,skin,True,cut=.132,segments=3)
        obj.stack(a,.122,.0,1.092,16+plan.kind,2)


def bed(p,plan):
    """Daybed, double sleeping niche, paired bunks or a low window berth."""
    grain,accent,metal,skin=palette(p,plan.kind)
    edge,end=plan.wet
    # Local headboard is on +Y. Head facing a side wall frees the window.
    q=p.moved(-2.476,4.468,yaw=90.)
    double=plan.kind==1
    berth=plan.kind==2
    width=1.58 if double else (1.004 if berth else 1.279)
    half=width*.5
    q.box(.0,.0,.211,width+.169,2.191,.391,grain,True,cut=.127,segments=3)
    q.box(.0,1.095,1.08,width+.319,.176,2.148,metal,True,cut=.078)
    for k in range(7):
        u=(k-3)*width/.815*.109
        q.box(u,1.01,1.114,width*.122,.092,1.779-.064*abs(k-3),accent,cut=.031)
    for i in range(2 if berth else 1):
        z0=i*1.279
        r=q.moved(z=z0)
        r.box(.0,.0,.431,width+.104,2.23,.103,grain,True,cut=.119)
        r.box(.0,.0,.559,width,2.118,.176,p.linen,True,cut=.114,segments=3)
        r.box(.0,-.326,.693,width+.016,1.494,.187,accent,True,cut=.127,segments=4)
        r.box(.0,.377,.749,width+.022,.241,.164,p.linen,cut=.066,segments=3)
        for j in range(2 if double else 1):
            a=r.moved((j-.5)*.728 if double else .0,.719,.718,yaw=3.-5.*j)
            a.box(.0,.0,.047,.662,.393,.148,p.wall,cut=.104,segments=3)
            a.box(.0,.0,.019,.674,.399,.027,p.linen,cut=.111,segments=3)
        for v in (-.694,-.591):
            r.box(.0,v,.789,width+.021,.049,.018,p.hide,cut=.024)
        for side in (-1.,1.):
            x=(half+.057)*side
            r.box(x,.958,.941,.067,.134,.477,metal)
            r.box(x,.887,.965,.041,.04,.378,p.lit)
    if berth:
        for u in (-half,half):
            for y in (.893,-.993):
                q.box(u,y,1.178,.071,.066,2.344,metal)
            q.box(u,.0,2.174,.065,2.019,.049,p.slate)
        for i in range(4):
            q.box(.0,-1.108,.55+i*.319,width-.027,.067,.043,metal)
    else:
        # A continuous, projected shadow pocket over the bed.
        q.box(.0,.786,2.261,width+.293,.734,.125,grain,cut=.051)
        q.box(.0,.624,2.197,width-.097,.058,.044,p.lit)
        q.box(.0,.747,2.171,width-.082,.251,.019,metal)
    if plan.kind in (1,2):
        # An open timber screen, offset from the foot of the bed so the
        # sleeping niche and wet-room entrance have independent routes.
        for i in range(5):
            y=6.116-i*.146
            p.box(.071,y,SOFFIT*.5,.114,.066,SOFFIT,grain,True)
            p.box(.131,y,1.134,.019,.063,.281,metal)
    obj.rug(p,-.354,4.531,1.157,1.727,p.carpet if berth else p.hide,.117)
    f.lamp(p,-2.034,4.412,.197,1.24)
    # Wardrobe and reading pocket at the foot of the service wall.
    w=p.moved(-2.379,end+.231,yaw=180.)
    w.box(.0,.0,1.369,2.242,.309,2.612,grain,True,cut=.049)
    for i in range(3):
        x=(i-1)*.694
        f.plate(w,x,-.161,1.369,.661,2.444,.034,skin if i!=2 else accent,.073,2)
        w.box(x+.207,-.202,1.327,.038,.059,.485,metal)
    w.box(.0,.0,2.722,2.337,.442,.147,metal,cut=.041)
    if plan.kind==3:
        for i in range(7):
            p.box(-1.274+i*.213,5.95,2.837,.109,.066,.641,p.timber)
    # Small ledger chest in the dead corner of the outer reveal.
    p.box(-3.119,5.914,.349,.911,.611,.682,grain,True,cut=.087)
    p.box(-3.119,5.914,.721,.972,.642,.077,skin,True,cut=.083)
    obj.stack(p,-3.31,5.913,.762,76+plan.kind,3)
    obj.lamp(p,-2.881,5.846,.762,metal)


def flat(p,plan):
    q=p.moved(z=FLOOR,side=plan.hand)
    partition(q,plan)
    wash(q,plan)
    bed(q,plan)
    galley(q,plan)
