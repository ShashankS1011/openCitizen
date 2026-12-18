"""Short wheelbase streetcars with step-free cabin floors and clear sight lines."""
from __future__ import annotations

import math

from .route import AXLE, CABIN_Z, TYRE


def step(p):
    """Telescoping sill. Closes the wheel-to-kerb gap before the door opens."""
    p.box(.0,.0,-.027,1.734,.492,.054,p.steel,True,cut=.052,segments=3)
    for i in range(3):
        p.box(.0,-.092+.054*i,.001,1.652,.023,.009,p.graphite)
    p.box(.0,-.212,.001,1.605,.033,.011,p.amber)
    for a in (-1.,1.):
        p.box(a*.759,.061,-.049,.132,.378,.041,p.trim)


def wheel(p):
    """Pivot through the hub on local Y. Both faces usable on either side."""
    q=p.elevation()
    q.drum(.0,.0,.0,TYRE,TYRE,.241,p.tire,32)
    for z in (-.088,.088):
        q.ring(.0,.0,z,TYRE+.001,TYRE+.001,.042,.044,p.black,32)
    for side in (-1.,1.):
        height=.128*side
        q.drum(.0,.0,height,.295,.295,.028,p.slate,24)
        q.ring(.0,.0,.141*side,.282,.282,.024,.02,p.steel,24)
        q.drum(.0,.0,.148*side,.196,.196,.019,p.trim,16)
        q.drum(.0,.0,.165*side,.119,.119,.037,p.bronze,16)
        for i in range(6):
            a=math.pi*i/3.
            c,s=math.cos(a),math.sin(a)
            q.beam((.092*c,.092*s,.17*side),(.257*c,.257*s,.155*side),.037,p.graphite)
            q.drum(.148*c,.148*s,.163*side,.017,.017,.02,p.silver,6)


def leaf(p):
    """The doors slide outboard along the full-length sill."""
    p.box(.0,.0,1.189,.861,.067,2.378,-1,True)
    p.box(.0,.0,.318,.848,.085,.628,p.cobalt,cut=.025)
    p.box(.0,.0,.146,.831,.089,.081,p.brass)
    p.box(.0,.0,2.187,.841,.075,.369,p.slate)
    p.box(.0,-.043,2.177,.583,.023,.049,p.cyan)
    p.box(.0,.043,2.177,.583,.023,.049,p.cyan)
    p.face(((-.394,.0,.619),(.394,.0,.619),(.394,.0,2.018),(-.394,.0,2.018)),p.glass)
    for side in (-1.,1.):
        p.box(side*.395,.0,1.188,.065,.091,2.361,p.graphite)
        p.box(side*.361,-.018,1.276,.013,.071,1.269,p.steel)
        p.box(side*.357,.044,1.199,.026,.023,.777,p.brass)
        p.box(.0,.047,.94,.817,.041,.05,p.steel)
    for i in range(9):
        p.box((i-4)*.062,-.045,.383,.021,.016,.168,p.tire)


def _arch(p,x,skin):
    """Arched wheelhouse with a solid back and flared lip."""
    q=p.elevation(x,-1.239,TYRE)
    q.box(.0,.144,-.309,1.09,.459,.096,p.tire,True,cut=.031)
    for radius,start,width,mat in ((.462,-.167,.192,p.tire),(.524,-.064,.111,skin),(.513,.051,.037,p.brass)):
        loops=[]
        for y,r in ((start,radius),(start+width,radius),(start+width,radius-.059),(start,radius-.059),(start,radius)):
            loops.append([(r*math.cos(a),r*math.sin(a),y) for a in (math.pi*i/18 for i in range(19))])
        for a,b in zip(loops,loops[1:]):
            for i in range(18):
                q.face((a[i],a[i+1],b[i+1],b[i]),mat)


def _seat(p):
    # Two leather seats share the low case over each wheel.
    p.box(.0,.152,.55,1.126,.283,.532,p.tire,True,cut=.063)
    p.box(.0,.044,.779,1.16,.511,.077,p.wood,cut=.032)
    p.box(.0,.0,.812,1.177,.693,.051,p.brass,cut=.041)
    for i in (-1.,1.):
        x=i*.276
        p.box(x,.0,.86,.536,.606,.133,p.fabric,True,cut=.091,segments=4)
        p.box(x,.211,1.146,.526,.143,.63,p.fabric,True,cut=.049,segments=3)
        p.box(x,.21,1.431,.508,.175,.145,p.hide,cut=.048,segments=3)
        p.box(x,.123,1.27,.358,.036,.052,p.brass)
        p.beam((i*.566,-.249,.748),(i*.566,-.283,1.081),.032,p.steel,n=8)
        p.beam((i*.566,-.283,1.081),(i*.566,.217,1.081),.055,p.timber,n=8)
    for i in range(7):
        p.box((i-3)*.112,.302,.571,.086,.044,.125,p.graphite,cut=.021)


def _head(p,skin,front):
    """End gallery facing along +X. Wide windscreen over the automatic controls."""
    p.box(.0,.0,.52,.411,2.421,.612,skin,True,cut=.16,segments=4)
    p.box(.111,.0,.401,.319,2.261,.204,p.trim,cut=.119,segments=4)
    p.box(.24,.0,.39,.127,1.843,.087,p.tire,cut=.039)
    p.box(.198,.0,.733,.045,1.611,.161,p.black,cut=.019)
    for i in range(13):
        p.box(.231,(i-6)*.105,.733,.036,.023,.116,p.steel)
    for side in (-1.,1.):
        y=side*.952
        p.box(.14,y,.664,.186,.396,.224,p.tire,cut=.051)
        p.box(.232,y,.679,.046,.303,.102,p.white if front else p.beacon,cut=.022)
        p.box(.211,y,.543,.048,.311,.037,p.amber if front else p.beacon)
        p.box(-.15,side*1.177,1.654,.183,.184,2.124,p.graphite,True,cut=.078)
        p.beam((-.11,side*1.154,.856),(-.386,side*1.154,2.799),.093,p.bronze)
        p.beam((-.069,side*1.126,.859),(-.34,side*1.126,2.801),.021,p.warm)
    if front:
        # Stand-up driver's lectern looking out through the broad windscreen.
        p.box(-.337,.0,.798,.193,.693,.931,p.slate,True,cut=.041)
        p.box(-.327,.0,1.288,.288,.862,.133,p.timber,True,cut=.067)
        p.box(-.348,.0,1.357,.239,.788,.044,p.brass,True,cut=.046)
        p.box(-.347,.0,1.383,.211,.731,.021,p.cobalt,cut=.031)
        for i in range(7):
            p.box(-.371,(i-3)*.084,1.398,.096,.043,.031,p.cyan if i<4 else p.amber,cut=.011)
        p.box(-.254,.0,1.484,.09,.652,.196,p.black,True,cut=.027)
        p.moved(-.314,.0,1.489,-90.).text("BAY  Q1",.0,.0,.0,.574,.114,p.white)
    p.box(-.169,.0,1.716,.14,2.462,1.925,-1,True)
    pane=((.023,-1.179,.837),(.023,1.179,.837),(-.273,1.179,2.679),(-.273,-1.179,2.679))
    p.face(pane,p.glass)
    p.box(-.21,.0,.87,.381,2.375,.154,p.trim,True,cut=.072)
    p.box(-.23,.0,.941,.336,2.373,.061,p.timber,cut=.021)
    for y in (-1.073,-.743,.743,1.073):
        p.drum(-.207,y,.985,.023,.023,.052,p.cyan)
    p.beam((-.375,-1.131,1.308),(-.375,1.131,1.308),.048,p.brass,n=8)
    p.box(-.247,.0,2.738,.297,2.452,.352,p.graphite,True,cut=.092)
    p.box(-.087,.0,2.723,.052,1.954,.277,p.black)
    p.moved(-.042,.0,2.727,90.).text("Q1   WATERFRONT",.0,.0,.0,1.729,.147,p.amber)
    p.box(-.412,.0,2.725,.052,1.918,.271,p.black)
    p.moved(-.446,.0,2.682,-90.).text("QUAY CIRCULAR",.0,.0,.0,1.287,.098,p.warm)
    p.box(-.189,.0,2.926,.45,2.5,.084,p.brass,cut=.039)
    if front:
        for y in (-.577,.577):
            p.beam((.071,y-.417,.911),(.039,y,.933),.034,p.graphite)
            p.beam((.039,y,.933),(-.154,y+.136,2.071),.035,p.tire)
    else:
        p.box(.219,.0,.491,.119,.514,.113,p.stone)
        p.moved(.285,.0,.495,90.).text("Q  17",.0,.0,.0,.401,.079,p.black)


def coach(p,scarlet=False):
    skin=p.red if scarlet else p.blue
    p.taper(.0,.0,.0,7.391,1.854,.219,((.111,.121),(.221,.038),(CABIN_Z,.0)),p.graphite,True,3)
    p.box(.0,.0,.309,7.417,1.947,.072,p.deck,True)
    p.box(.0,-.919,.248,2.821,.916,.184,p.slate,True)
    p.box(.0,-1.136,.337,1.748,.456,.018,p.steel)
    for i in (-1.,1.):
        p.box(.0,i*.568,.349,6.716,.069,.006,p.bronze)
    p.box(.0,-1.308,.351,1.663,.062,.011,p.warm)
    for i in range(10):
        p.box((i-4.5)*.17,-1.344,.289,.106,.047,.029,p.amber)
    # Fluted roof, screened cooling ducts and end caps.
    p.taper(.0,.0,2.815,7.591,2.778,.442,((.0,.067),(.112,.0),(.231,.133),(.266,.298)),skin,True,5)
    p.box(.0,.0,2.804,7.083,2.534,.105,p.linen,cut=.256,segments=4)
    p.rim(.0,.0,2.919,7.609,2.792,.059,.451,.032,p.brass,5)
    p.box(-.417,.0,3.139,5.216,1.403,.13,p.slate,cut=.119)
    for i in range(14):
        p.box(-.47+(i-6.5)*.264,.0,3.214,.151,1.143,.047,p.graphite,cut=.025)
    for x in (-2.87,2.87):
        p.drum(x,.0,3.128,.257,.257,.146,p.slate,16)
        p.ring(x,.0,3.219,.221,.221,.026,.025,p.cyan,16)
    for side in (-1.,1.):
        q=p.moved(yaw=180. if side>0 else .0)
        for sign in (-1.,1.):
            x=sign*AXLE
            _arch(q,x,skin)
            _seat(q.moved(x,-.986,.0,180.))
            q.box(sign*1.381,-1.103,.624,.935,.402,.772,p.graphite,True,cut=.068)
            q.box(sign*1.382,-1.284,.619,.971,.162,.742,skin,cut=.071)
            q.box(sign*3.192,-1.126,.636,.572,.377,.818,skin,True,cut=.071)
            q.box(sign*3.512,-1.106,.613,.332,.354,.763,skin,True,cut=.069)
            q.box(sign*3.116,-1.099,.184,.61,.31,.073,p.tire,cut=.038)
            q.box(sign*1.389,-1.099,.189,.917,.312,.075,p.tire,cut=.038)
            for j in range(6):
                q.box(sign*(1.162+.091*j),-1.377,.573,.031,.029,.369,p.slate)
            q.box(x,-1.289,.911,1.312,.124,.226,skin,cut=.04)
            q.box(sign*2.171,-1.282,1.052,2.594,.147,.092,p.brass,True)
            q.box(sign*2.171,-1.304,1.133,2.577,.112,.091,p.cobalt)
            q.window(sign*2.198,-1.254,1.842,2.639,1.382)
            q.box(sign*2.171,-1.27,2.614,2.623,.178,.282,p.hull,True)
            q.box(sign*2.171,-1.299,2.738,2.623,.167,.068,p.trim)
            q.box(sign*2.171,-1.274,2.809,2.681,.161,.081,p.warm)
            for u in (.914,2.992,3.447):
                q.box(sign*u,-1.253,1.82,.112,.168,1.491,p.steel,True)
                q.box(sign*u,-1.342,1.815,.064,.033,1.362,p.brass)
            q.text("BAY  LINE",sign*2.481,-1.366,2.611,1.283,.142,p.cobalt)
            q.box(sign*.912,-1.243,1.471,.122,.184,2.598,p.graphite,True)
            q.box(sign*.912,-1.338,1.588,.051,.017,2.286,p.amber)
            q.beam((sign*1.286,-.811,.359),(sign*1.286,-.811,2.713),.055,p.brass,n=10)
        q.box(.0,-.696,2.673,6.311,.112,.087,p.timber,cut=.036)
        q.box(.0,-.696,2.621,6.014,.063,.039,p.white)
        q.beam((-3.173,-.817,2.511),(3.173,-.817,2.511),.047,p.steel,n=8)
        q.box(.0,-1.255,2.77,7.111,.157,.183,p.graphite,True,cut=.056)
        if side>0:
            q.box(.0,-1.158,.661,1.871,.319,.901,skin,True)
            q.box(.0,-1.17,1.062,1.812,.37,.074,p.brass)
            q.window(.0,-1.252,1.794,1.754,1.489)
            q.box(.0,-1.189,2.544,1.854,.261,.396,p.graphite,True)
            # The service controller mounts the current destination board here.
            q.box(.0,-1.034,2.543,1.806,.043,.268,p.black)
            q.box(.0,-1.006,2.697,1.813,.036,.027,p.brass)
            q.box(.0,-1.006,2.386,1.813,.036,.024,p.brass)
            q.box(.0,-1.109,1.343,1.824,.067,.059,p.timber)
        else:
            q.box(.0,-1.244,2.776,1.766,.119,.198,p.slate,True)
            q.box(.0,-1.322,2.763,1.742,.057,.182,p.black)
            q.text("WATCH YOUR STEP",.0,-1.36,2.769,1.514,.097,p.amber)
    for sign in (-1.,1.):
        _head(p.moved(3.619*sign,.0,.0,180. if sign<0. else .0),skin,sign>0.)

