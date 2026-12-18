"""Arden mail boat.

The aft pressure collar meets a twin set of station doors. The front
footwell projects past the underbody, allowing a view well below the
horizon. All deck markings, cushions and door seals are physical geometry.
"""
from __future__ import annotations

import math

from ...sites.city_gen_v2.waterfront_mesh import oval, rect
from . import crest, plan as a


def floats(p):
    """Three broad, unpowered landing feet and a continuous belly fairing."""
    def hull(width,front,back,z):
        return rect(.0,-(front+back)*.5,z,width,front-back,min(width*.343,1.085),5)
    rows=((2.618,10.012,2.114,-1.72),(4.33,10.621,1.051,-1.368),
          (5.61,10.683,.562,-.621),(5.923,10.598,.32,-.341),
          (5.947,10.544,.21,-.17),(5.911,10.469,.1,-.061))
    p.loft([hull(*r) for r in rows],p.cobalt,True)
    for side in (-1.,1.):
        p.beam((side*2.681,-1.014,-.369),(side*2.794,-8.431,-.384),.241,p.tire,n=9)
        p.beam((side*2.784,-1.021,-.354),(side*2.922,-8.329,-.352),.117,p.orange)
    deck(p)


def gear(p):
    for x,y in ((.0,-8.39),(-1.827,-3.064),(1.827,-3.064)):
        q=p.moved(x,y,-2.483)
        q.taper(.0,.0,.0,1.146,1.79,.219,[(.0,.01),(.079,.0),(.217,.103)],p.tire)
        q.box(.0,.0,.233,.916,1.429,.11,p.steel,cut=.176)
        q.drum(.0,.0,.486,.211,.211,.497,p.silver,14)
        q.drum(.0,.0,.881,.279,.279,.619,p.trim,14)
        for s in (-1.,1.):
            q.beam((.0,s*.372,.262),(.0,s*.896,1.27),.12,p.bronze,n=8)
        q.drum(.0,.0,.754,.296,.296,.066,p.orange,14)
        q.drum(.0,.0,.613,.302,.302,.102,p.trim,14)
        for x in (-.437,.437):
            q.beam((x,.0,.241),(.0,.0,.677),.084,p.bronze,n=8)
            q.box(x,.0,.222,.181,1.132,.054,p.orange)
            for i in range(4):
                q.box(x,(i-1.5)*.249,.254,.116,.064,.027,p.tire)


def deck(p):
    p.box(.0,-5.289,-.116,5.887,10.511,.232,p.deck,True,cut=.231)
    p.box(.0,-.138,-.091,2.968,.292,.182,p.steel,True)
    for side in (-1.,1.):
        p.box(side*2.837,-5.29,.127,.214,10.241,.436,p.wood,True)
        p.box(side*2.699,-5.29,.086,.066,10.214,.038,p.warm)
    p.box(.0,-5.201,.003,4.887,10.269,.022,p.carpet,cut=.241)
    for x in (-1.215,-1.109,1.109,1.215):
        p.box(x,-4.772,.016,.032,8.667,.006,p.brass)
    for i in range(8):
        p.box(.0,-.893-i,.016,2.38,.014,.007,p.graphite)
    p.box(.0,-10.362,.021,5.634,.314,.063,p.darkport,True,cut=.075)
    p.box(.0,-10.156,.047,4.787,.043,.035,p.brass)


def drives(p,side):
    """Twin annular lift ducts on short swept, ribbed pylons."""
    p=p.moved(x=3.211*side,y=-4.43,z=-.193,side=side)
    # Leading edge tapers forward. The nacelle wraps around a real void.
    outlines=[(.0,-.49,7.112,.481),(.58,-.60,5.214,.419),
              (1.633,-.23,3.273,.316),(2.024,-.11,2.911,.244)]
    p.section().loft([rect(y,.0,x,d,h,h*.38,3) for x,y,d,h in outlines],p.slate,True)
    for i in range(5):
        y=(i-2)*.611
        p.beam((-.378,y,.302),(1.778,y*.721,.131),.095,p.steel)
    q=p.moved(2.331,.0,.0)
    section=[(1.136,-.662),(1.519,-.606),(1.609,-.353),(1.599,.051),
             (1.497,.222),(1.335,.257),(1.189,.082),(1.136,-.662)]
    q.loft([oval(.0,.0,h,r,r,40) for r,h in section],p.hull,False,False)
    q.ring(.0,.0,-.248,1.639,1.639,.142,.217,p.orange,40)
    q.ring(.0,.0,.206,1.438,1.438,.048,.116,p.bronze,40)
    q.ring(.0,.0,-.346,1.219,1.219,.133,.552,p.graphite,40)
    for i in range(15):
        u=q.moved(yaw=i*24.)
        u.box(1.632,.0,-.217,.067,.157,.357,p.graphite,cut=.021)
        u.box(1.667,.0,-.276,.027,.092,.089,p.cyan if i%3==0 else p.trim)
        u.beam((.279,.021,-.192),(1.163,.237,-.301),.23,p.trim,.076)
    q.drum(.0,.0,-.267,.439,.439,.438,p.tire,24)
    q.drum(.0,.0,-.066,.294,.294,.092,p.armour,24)
    q.ring(.0,.0,-.571,.777,.777,.083,.036,p.cyan,34)
    q.ring(.0,.0,-.549,1.136,1.136,.118,.057,p.cobalt,34)
    # Slender aft vanes flank the pressure collar. Keep all appendages
    # behind the rail of the loading bridge.
    fin=p.moved(x=.289,y=1.812,z=.197)
    shape=[(.0,-.267,3.271,.976),(.921,.249,2.897,.771),
           (2.684,.713,1.514,.379),(4.094,1.182,.866,.236)]
    fin.loft([rect(.0,y,h,w,d,.091,2) for h,y,d,w in shape],p.hull,True)
    fin.box(.0,1.182,4.111,.234,.862,.116,p.orange,cut=.074)
    fin.box(.0,1.473,4.194,.143,.241,.098,p.beacon,cut=.055)
    fin.beam((.329,1.22,.758),(.133,1.394,3.974),.173,p.cobalt)
    fin.beam((.414,-.843,.631),(.097,1.046,3.926),.16,p.orange)
    p.taper(.0,-1.016,-.114,1.278,6.501,.605,
            [(-.1,.04),(.18,.0),(.37,.027),(.631,.222)],p.hull,True,4)
    for i in range(7):
        p.box(.0,-2.712+.307*i,.535,.911,.129,.07,p.trim,cut=.061)
    p.box(.0,-3.545,.354,.899,.267,.206,p.amber,cut=.124)
    for s in (-1.,1.):
        p.beam((s*.349,-.261,.284),(s*.416,2.45,.394),.115,p.steel,n=8)


def window(p,w,offset,side):
    q=p.moved(side*2.892,offset,yaw=side*-90.)
    q.box(.0,.0,.331,w,.304,.662,p.hull,True)
    q.window(.0,.0,1.722,w,2.196)
    q.box(.0,-.097,.657,w,.336,.104,p.wood)
    q.box(.0,-.249,.586,w,.068,.039,p.warm)
    q.box(.0,.0,3.082,w,.473,.576,p.darkport,True)
    q.box(.0,-.188,2.794,w,.247,.173,p.bronze)
    q.box(.0,-.175,2.688,w-.32,.212,.062,p.warm)
    q.box(.0,.217,.417,w,.092,.158,p.orange)
    q.box(.0,.211,2.951,w,.213,.117,p.steel)
    q.box(.0,.267,3.163,w,.419,.367,p.hull)
    for x in (-.5*w,.5*w):
        q.box(x,.0,1.691,.175,.398,3.367,p.cobalt,True,cut=.047)
        q.box(x,-.186,1.567,.091,.101,1.917,p.brass)
        q.box(x,.231,1.617,.273,.167,2.582,p.armour)
        q.beam((x*.662,-.121,2.811),(x,-.106,2.242),.127,p.steel)
    if offset> -2.:
        crest.bird(q.moved(yaw=180.),.0,-.292,3.03,.413,p.blue)


def windshield(p):
    """A three-way view with no opaque beam over the pilot's eye-line."""
    # A forward raked windscreen. Keep the centre clean of opaque trim down
    # to the toes. A separate collision shell spans the visible glass.
    vb=[(-2.794,-10.395,.0),(2.794,-10.395,.0),
        (2.164,-11.735,2.996),(-2.164,-11.735,2.996)]
    def pane(points,normal):
        p.face(points,p.glass)
        p.loft([points,[tuple(a+.038*b for a,b in zip(v,normal)) for v in points]],-1,True)
    pane(vb,(.0,-1.,.42))
    for side in (-1.,1.):
        i=0 if side<0. else 1
        low,high=vb[i],vb[3-i]
        f=(2.89*side,-10.261,.086)
        b=(2.89*side,-10.262,3.094)
        t=[f,low,high,b] if side<0. else [low,f,b,high]
        pane(t,(side,-.19,.0))
        p.beam(low,high,.174,p.graphite,n=9)
        p.beam((low[0]-.06*side,low[1],.018),
               (high[0]-.072*side,high[1],2.984),.082,p.brass,n=8)
        p.beam(f,b,.246,p.hull)
        p.beam(high,b,.341,p.cobalt)
        p.beam((f[0],f[1],.067),low,.224,p.slate)
        for y,dx,z in ((-10.134,2.62,2.928),(-10.219,2.671,.343)):
            p.box(side*dx,y,z,.216,.219,.239,p.tire,cut=.064)
            p.box(side*dx,y+.086,z,.126,.137,.167,p.orange,cut=.04)
        p.box(side*2.367,-10.286,.284,.567,.235,.494,p.graphite,True,cut=.079)
        for x in (.072,-.072):
            p.beam((side*2.361+x,-10.393,.314),(side*2.361+x,-10.675,.314),
                   .093,p.white,n=8)
    p.beam(vb[2],vb[3],.255,p.cobalt)
    p.beam((-1.94,-11.65,2.971),(1.94,-11.65,2.971),.053,p.warm)
    # Sun visor above the windshield.
    for height,width,depth,col in ((3.125,4.712,1.823,p.hull),(3.332,4.831,1.929,p.cobalt)):
        p.box(.0,-10.888,height,width,depth,.272,col,cut=.318)
    for side in (-1.,1.):
        p.face(((side*2.185,-11.799,3.072),(side*2.224,-10.017,3.214),
                (side*2.868,-10.313,3.097)),p.hull)


def roof(p):
    p.taper(.0,-5.162,.0,6.236,10.294,.657,
            [(3.143,.205),(3.219,.0),(3.474,.023),(3.662,.149),(3.836,.48)],p.cobalt,True,n=4)
    for i in range(8):
        y=-.791-i*1.21
        p.box(.0,y,3.074,5.161,1.158,.298,p.linen,cut=.311)
        p.box(.0,y,2.92,1.281,1.041,.051,p.graphite,cut=.217)
        p.box(.0,y,2.876,1.041,.906,.073,p.wood,cut=.168)
        p.box(.0,y,2.841,.116,.856,.033,p.warm,cut=.055)
        for s in (-1.,1.):
            p.box(s*1.486,y,2.917,.568,.871,.072,p.timber,cut=.119)
            p.box(s*2.349,y,2.804,.525,1.136,.414,p.wood,cut=.196)
            p.box(s*2.289,y,2.628,.307,.828,.123,p.graphite,cut=.077)
            for u in (-.218,.0,.218):
                p.box(s*2.284,y+u,2.565,.362,.053,.023,p.brass)
            p.box(s*1.941,y,2.864,.084,1.061,.097,p.white)
        p.box(.0,y,3.832,3.871,1.128,.143,p.hull,cut=.234,segments=3)
    p.rim(.0,-5.199,3.943,3.591,8.627,.047,.397,.072,p.bronze)
    p.label("SKYLARK",.0,-4.43,3.923,3.412,1.137,p.cobalt)
    p.label("01",.0,-6.78,3.923,2.832,1.811,p.orange)


def threshold(p):
    p.box(.0,-.16,2.882,5.749,.319,.696,p.cobalt,True)
    for side in (-1.,1.):
        x=side*2.164
        p.box(x,-.237,1.284,1.496,.147,2.551,p.steel,True)
        p.box(x,-.323,1.277,1.417,.158,2.439,p.darkport,cut=.045)
        p.box(x,-.411,1.288,1.255,.105,2.096,p.wood,cut=.05)
        p.box(x,.19,1.256,1.416,.052,2.458,p.hull,cut=.021)
        p.box(side*1.466,-.381,1.268,.166,.419,2.548,p.trim,cut=.051)
        p.box(side*1.51,-.609,1.339,.048,.035,1.692,p.cyan)
        p.box(side*1.51,.203,1.339,.051,.033,1.692,p.orange)
        p.beam((x,-.571,.683),(x,-.571,1.792),.053,p.brass,n=8)
        for z in (.677,1.79):
            p.beam((x,-.465,z),(x,-.565,z),.079,p.steel,n=8)
    crest.plate(p,.0,-.36,2.736,3.178,.458,"MIND THE STEP",p.warm)
    crest.plate(p.moved(yaw=180.),.0,-.028,2.917,3.017,.557,"SKYLARK",p.orange)



def chair(p,hero=False):
    """Flight seat with a flexible split headrest and tapered five-point shell.
    The hinge centre and compressed cushion height match the player sit pose.
    """
    cloth=p.wine if hero else p.fabric
    p.taper(.0,.022,.018,.641,.662,.153,
            [(0.,.0),(.057,.0),(.122,.077),(.249,.127)],p.graphite,True,4)
    p.drum(.0,.0,.231,.177,.177,.239,p.steel,16)
    p.ring(.0,.0,.279,.191,.191,.063,.063,p.brass,20)
    p.taper(.0,.0,.221,.68,.663,.086,
            [(.032,.087),(.084,.0),(.124,.0),(.171,.049)],p.wood,True,3)
    p.taper(.0,-.022,.347,.607,.609,.093,
            [(.0,.011),(.063,.0),(.103,.0),(.135,.044)],cloth,True,4)
    p.rim(.0,-.026,.42,.611,.616,.012,.094,.012,p.hide,4)
    q=p.elevation()
    q.loft([rect(.0,.815,-d,w,h,.114,3)
            for d,w,h in ((.473,.606,.911),(.34,.66,1.039),(.231,.639,.964))],p.wood,True)
    q.loft([rect(.0,.802,-d,w,h,.109,4)
            for d,w,h in ((.253,.624,.878),(.206,.626,.837),(.144,.559,.734))],cloth,True)
    q.rim(.0,.787,-.167,.566,.698,.009,.077,.031,p.hide,4)
    for s in (-1.,1.):
        p.beam((s*.13,.341,1.088),(s*.13,.379,1.358),.024,p.brass,n=8)
        u=p.moved(s*.201,.207,1.244,yaw=-s*24.)
        u.taper(.0,.0,-.14,.147,.221,.062,[(.0,.031),(.034,.005),(.118,.0),(.236,.011),(.269,.037)],p.hide,n=4)
        u.box(.0,-.042,.0,.112,.201,.171,cloth,cut=.045,segments=4)
        p.beam((s*.309,-.127,.363),(s*.315,-.221,.63),.059,p.brass,n=8)
        p.box(s*.343,-.067,.629,.094,.529,.096,p.bronze,cut=.044,segments=4)
        p.box(s*.343,-.056,.675,.097,.446,.081,p.hide,cut=.043,segments=4)
        p.drum(s*.342,-.226,.719,.025,.026,.016,p.cyan if hero else p.steel,8)
        p.box(s*.152,.137,.802,.059,.021,.61,p.graphite,cut=.008)
        q.box(s*.151,.711,-.107,.077,.102,.022,p.steel,cut=.016)
    q.box(.0,1.301,-.224,.374,.23,.208,cloth,cut=.071,segments=4)
    q.rim(.0,1.302,-.103,.291,.184,.009,.05,.014,p.hide,3)
    v=p.moved(y=.461,z=.0,yaw=180.)
    v.elevation().box(.0,.752,.0,.517,.497,.076,p.bronze,cut=.074,segments=3)
    v.elevation().box(.0,.753,.033,.483,.452,.061,p.wood,cut=.065,segments=3)
    v.box(.0,-.082,.965,.149,.047,.041,p.brass)
    if hero:
        v.elevation().box(.0,1.144,.038,.497,.192,.055,p.brass,cut=.031,segments=3)
        v.elevation().box(.0,1.144,.058,.47,.17,.034,p.darkport,cut=.024,segments=3)
        crest.bird(v,-.132,-.078,1.144,.136,p.wall,p.orange)
        v.text("01",.061,-.079,1.17,.123,.072,p.warm)
        v.text("OBSERVATION",.06,-.079,1.095,.273,.033,p.wall)


def cabin(p):
    floats(p)
    instrumentation(p)
    wing(p)
    shield(p)
    skids(p)
    roof(p)
    windshield(p)
    threshold(p)
    for side in (-1.,1.):
        drives(p,side)
        turbofan(p,side)
        for i in range(4):
            window(p,2.528 if i else 2.389,-1.464-i*2.528 if i else -1.5335,side)
        for i in range(3):
            chair(p.moved(side*2.263,-3.88-i*1.779,yaw=-side*90.))
        # Tall leather post bags behind the stools and brushed brass catches.
        q=p.moved(side*2.082,-1.719)
        q.box(.0,.0,.28,1.146,1.785,.561,p.wood,True,cut=.097)
        for i in range(3):
            r=q.moved(.0,(i-1)*.534,.59,5.1*math.sin(i+side))
            r.taper(.0,.0,.0,.759,.49,.159,
                    [(.0,.072),(.041,.0),(.423,.0),(.498,.093)],p.hide if i!=1 else p.indigo,True,5)
            for x in (-.221,.221):
                r.box(x,.0,.294,.051,.508,.322,p.wood,cut=.021)
                r.box(x,.0,.479,.051,.366,.071,p.wood,cut=.022)
                r.box(x,.24,.311,.076,.03,.082,p.brass)
            r.beam((-.111,.0,.566),(.111,.0,.566),.047,p.bronze,n=9)
            for x in (-.102,.102):
                r.beam((x,.0,.479),(x,.0,.56),.023,p.steel,n=8)
        # Low flying controls tucked to each side of the windscreen.
        q=p.moved(x=side*2.099,y=-9.596)
        q.taper(.0,.0,.0,1.032,1.226,.122,
                [(.0,.067),(.141,.0),(.513,.0),(.672,.117)],p.wood,True)
        for j in (-1.,1.):
            q.drum(j*.198,-.111,.703,.141,.141,.064,p.graphite,24)
            q.ring(j*.198,-.111,.733,.139,.139,.021,.041,p.brass,24)
            for k in range(12):
                angle=math.tau*k/12.
                q.box(j*.198+math.cos(angle)*.102,-.111+math.sin(angle)*.102,.742,.014,.013,.019,p.wall)
            q.beam((j*.198,-.111,.753),(j*.268,-.067,.753),.021,p.amber)
        q.box(.0,.268,.683,.727,.239,.059,p.darkport,cut=.031)
        for j in range(9):
            q.box((j-4)*.073,.268,.722,.039,.179,.019,p.cyan if j%3==1 else p.steel)
    chair(p.moved(*a.SEAT[:2]),True)
    # The passenger sees daylight through an uninterrupted gangway before
    # reaching the marked chair. Signs face the door as well as the rider.
    crest.way(p,.0,-7.533,2.482,"STARLING POST","01  OBSERVATION",2.631,.574,.421)
    for side in (-1.,1.):
        crest.pointer(p,(side*.849,-1.237),(side*.849,-8.676))
    p.moved(yaw=180.).label("SKYLARK",.0,4.68,.038,1.361,.392,p.brass)


def gate(p):
    """A framed window leaf, with a continuous pressure seal on both faces."""
    for side in (-1.,1.):
        x=side*.658
        p.box(x,.0,1.259,.095,.126,2.494,p.graphite,True)
        p.box(x,.0,1.437,.076,.145,1.298,p.steel)
    p.box(.0,.0,.449,1.353,.134,.899,p.cobalt,True)
    p.box(.0,.0,2.233,1.353,.134,.548,p.cobalt,True)
    p.window(.0,.0,1.438,1.277,1.128)
    for yaw in (.0,180.):
        q=p.moved(yaw=yaw)
        q.box(.0,-.071,.46,1.228,.061,.767,p.hull,cut=.026)
        q.box(.0,-.087,.887,1.299,.072,.069,p.brass)
        q.box(.0,-.087,1.984,1.299,.073,.069,p.brass)
        q.box(.0,-.073,2.159,1.191,.025,.116,p.orange)
        crest.bird(q,.0,-.096,.47,.693,p.cobalt,p.orange)
        for i in range(4):
            q.box((i-1.5)*.239,-.082,2.335,.17,.031,.034,p.warm)



def instrumentation(p):
    # At a seated eye height, two hooded gimbals bracket the view down to
    # the water. The low centre remains clear down to the glass toe line.
    for side in (-1.,1.):
        q=p.moved(side*.594,-10.368)
        q.taper(.0,.0,.0,.514,.366,.103,
                [(.0,.031),(.072,.0),(.129,.0),(.279,.091),(.583,.092),(.761,.066)],p.wood,True)
        q.box(.0,.0,.751,.424,.337,.148,p.bronze,cut=.068,segments=3)
        q.box(.0,.0,.822,.437,.349,.081,p.darkport,cut=.061,segments=3)
        q.box(.0,.0,.896,.177,.117,.139,p.graphite,cut=.048)
        u=q.moved(y=-.039,z=.176,yaw=180.).elevation()
        for r,z,c in ((.149,.0,p.cobalt),(.139,.032,p.brass),(.123,.048,p.graphite)):
            u.drum(.0,.886,z,r,r,.037,c,28)
        u.ring(.0,.886,.078,.103,.103,.012,.012,p.steel,28)
        for j in range(20):
            t=math.tau*j/20.
            r=.115 if j%5 else .134
            u.beam((.087*math.cos(t),.886+.087*math.sin(t),.095),
                   (r*math.cos(t),.886+r*math.sin(t),.095),.009,p.wall)
        u.beam((.0,.886,.099),(.059*side,.933,.099),.017,p.orange)
        u.drum(.0,.886,.119,.019,.019,.019,p.brass,14)
        u.box(.0,.725,.083,.292,.058,.067,p.graphite,cut=.021)
        for i in range(3):
            u.box((i-1)*.08,.725,.119,.041,.024,.016,p.cyan if i!=2 else p.amber)
        q.beam((side*.077,.0,.496),(side*.858,.0,.154),.057,p.steel,n=8)
        q.beam((side*.808,.0,.091),(side*1.378,.0,.226),.04,p.brass,n=8)
        # A curved brass crash rail keeps the bottom corners in view.
        q.beam((.0,.113,.592),(-side*.348,.077,.247),.045,p.brass,n=8)
        q.beam((-side*.348,.077,.247),(-side*.594,.076,.192),.043,p.brass,n=8)
        p.beam((side*2.471,-10.049,1.981),(side*2.244,-10.564,2.857),.117,p.trim,n=8)
    # Keep angular reference points on the glass within both window edges.
    for s in (-1.,1.):
        for j in range(5):
            z=.668+j*.106
            y=-10.363-z*.447
            x=s*(1.013+.186*z)
            p.box(x,y,z,.097 if j%4==0 else .033,.012,.009,p.brass)
    # Sleek lateral grab rails and little cabin call boxes.
    for s in (-1.,1.):
        for y in (-2.73,-4.958,-7.84):
            x=s*2.199
            p.beam((x,y,2.064),(x,y,2.706),.036,p.brass,n=9)
            v=p.elevation(x,y,2.083)
            v.ring(.0,.0,.0,.11,.13,.021,.047,p.hide,20)
        p.box(s*1.986,-7.969,.291,.713,.191,.629,p.graphite,True,cut=.067)
        p.box(s*1.986,-7.962,.745,.702,.306,.327,p.brass,True,cut=.047)
        p.box(s*1.986,-7.956,.891,.618,.266,.053,p.wood,cut=.043)


def wing(p):
    """Broad flared leading shoulders frame the observation bubble."""
    for s in (-1.,1.):
        q=p.moved(x=s*2.71,y=-6.728,z=-.443,side=s)
        # Continuous cambered outer wing tied to the motor ring.
        section=[(.0,-.19,7.81,1.529,.131),(.567,.007,7.176,1.372,.197),
                 (1.249,.923,5.671,.983,.227),(1.984,1.829,3.291,.619,.171),
                 (2.839,2.166,2.332,.338,.014)]
        r=q.section()
        r.loft([rect(y,z,x,d,h,h*.447,4) for x,y,d,h,z in section],p.hull,True)
        r.loft([rect(y-.327*d,z+.037,x,d*.231,h*.962,h*.319,3) for x,y,d,h,z in section],p.orange)
        r.loft([rect(y-.214*d,z+.177,x,d*.113,h*.981,h*.237,3) for x,y,d,h,z in section],p.blue)
        r.loft([rect(y-.117*d,z+.153,x,d*.043,h*.981,h*.237,3) for x,y,d,h,z in section],p.brass)
        # Corrugated service access on the wing shoulder.
        for i in range(6):
            u=q.moved(.417+i*.134,-.398+i*.04,.85-.038*i)
            u.box(.0,.0,.0,.091,.986,.079,p.trim,cut=.027)
        for delta,z,c in ((.0,.0,p.slate),(.047,.08,p.warm)):
            q.beam((.02,-3.826-delta,.0+z),(.711,-3.274-delta,.057+z),.147-delta,p.cobalt if c==p.slate else c,n=8)
            q.beam((.719,-3.274-delta,.062+z),(1.44,-1.35,.129+z),.147-delta,c,n=8)
        for i in range(4):
            q.box(.713,-2.876+.423*i,.686,.491,.177,.154,p.graphite,cut=.061)
        # Twin aft fan cowls remain outboard of the sliding door pockets.
        r=p.moved(x=2.052*s,y=-.967,z=-.618,side=s).elevation()
        for rad,off,c in ((.876,.17,p.graphite),(.783,.076,p.bronze),(.704,-.119,p.cobalt),(.562,-.203,p.tire)):
            r.drum(.0,.0,off,rad,rad,.423,c,22)
        r.ring(.0,.0,-.467,.488,.488,.086,.147,p.cyan,26)
        for i in range(14):
            r.moved(yaw=360*i/14).box(.657,.0,-.313,.115,.057,.196,p.armour)



def nozzle(p,r,active=False):
    """Gas path along -Y, from a collar recessed in its surrounding nacelle."""
    q=p.elevation()
    sections=[(.0,.994),(.213,.977),(.328,.883),(.489,.792),(.821,.929),
              (.867,.894),(.813,.852),(.504,.673),(.263,.552)]
    q.loft([oval(.0,.0,d*r,s*r,s*r,32) for d,s in sections],p.tire,False,False)
    q.drum(.0,.0,.284*r,r*.614,r*.614,.057*r,p.black,28)
    q.ring(.0,.0,.146*r,1.024*r,1.024*r,.104*r,.144*r,p.bronze,32)
    q.ring(.0,.0,.294*r,.433*r,.433*r,.096*r,.089*r,p.cyan if active else p.steel,28)
    for i in range(16):
        u=q.moved(yaw=22.5*i)
        u.beam((.797*r,.0,.477*r),(.909*r,.0,.822*r),.214*r,p.armour,.045*r)
        u.beam((.802*r,.0,.517*r),(.866*r,.0,.703*r),.042*r,p.bronze,.054*r)
        if i%4==0:
            u.box(.989*r,.0,.156*r,.102*r,.347*r,.224*r,p.trim)


def turbofan(p,side):
    """Organic hipped engine nacelle whose casing also protects the windows."""
    q=p.moved(4.242*side,.0,1.137,side=side)
    frame=q.elevation()
    def shell(name,sections):
        # Station spans run from the tail to the nose, tapering forward.
        frame.loft([oval(x,z,depth,w,h,24) for depth,x,z,w,h in sections],name)
    shell(p.slate,((.932,.0,.0,.884,1.047),(1.23,.012,.036,1.076,1.251),
                   (2.197,.13,.219,1.189,1.421),(3.823,.131,.173,1.012,1.154),
                   (5.201,.129,-.046,.974,.991),(7.267,.121,-.387,.719,.802),
                   (8.863,.039,-.617,.641,.692),(10.263,-.167,-.886,.459,.438)))
    shell(p.hull,((1.331,.0,.141,1.102,1.222),(1.666,.111,.197,1.198,1.413),
                  (3.629,.182,.223,1.052,1.227),(4.698,.173,.119,1.009,1.074),
                  (6.431,.173,-.109,.962,.941),(8.389,.177,-.386,.729,.738),
                  (9.883,.071,-.717,.546,.539)))
    shell(p.cobalt,((1.568,.039,.138,1.179,1.502),(2.275,.149,.223,1.229,1.481),
                    (2.507,.141,.231,1.117,1.38)))
    for depth,sz in ((2.514,1.174),(2.727,1.151),(3.979,1.077)):
        frame.ring(.142,.196,depth,sz,sz*1.193,.122,.1,p.bronze,28)
    u=q.moved(y=-.946,yaw=180.)
    nozzle(u,.903,True)
    q.box(1.012,-4.222,.254,.295,2.182,.619,p.cobalt,cut=.084)
    for i in range(8):
        q.box(1.151,-3.444-i*.224,.261,.059,.096,.453,p.steel,cut=.017)
    q.box(1.012,-5.953,-.044,.361,1.33,.277,p.orange,cut=.107)
    q.box(1.125,-5.956,.118,.138,1.087,.085,p.cyan)
    # Manoeuvring jets sit along the shoulder at an angle to the main flow.
    nozzle(q.moved(.912,-2.003,.786,yaw=90.),.301)
    nozzle(q.moved(.834,-6.331,-.219,yaw=90.),.264)
    nozzle(q.moved(-.112,-9.902,-.764),.426)
    for y,z,r in ((-4.86,-1.359,.683),(-7.421,-1.647,.592)):
        d=q.moved(.0,y,z)
        d.drum(.0,.0,.057,r,r,.163,p.tire,20)
        d.ring(.0,.0,-.074,.933*r,.933*r,.091,.197,p.armour,22)
        d.ring(.0,.0,-.109,.618*r,.618*r,.078,.179,p.bronze,22)
        d.ring(.0,.0,-.117,.469*r,.469*r,.084,.134,p.cyan,18)
        for i in range(8):
            d.moved(yaw=i*45.).box(.779*r,.0,-.175,.284*r,.046,.128,p.slate)
    q.box(.554,-7.896,.219,.754,1.772,.226,p.graphite,cut=.127)
    q.box(.841,-7.94,.237,.252,1.463,.191,p.beacon if side<0. else p.cyan,cut=.109)
    # Narrow hand-painted serial on the side pressure belt.
    r=p.moved(3.282*side,-5.928,3.127,90.*side)
    r.box(.0,.0,.0,4.089,.264,.427,p.cobalt,cut=.087)
    r.text("STARLING POST",.224,-.144,.001,3.081,.249,p.hull)
    crest.bird(r,-1.654,-.134,.0,.361,p.warm,p.orange)


def shield(p):
    """Tiled forebody deflects heat below the glass, with upturned chines."""
    p.elevation().loft([rect(.0,z,y,w,h,h*.363,5)
                        for y,z,w,h in ((6.261,-1.066,4.543,.875),(8.78,-.948,5.141,.963),
                                        (10.238,-.916,5.779,1.361),(10.683,-.963,5.346,1.397),
                                        (11.419,-1.299,4.706,1.154),(12.1,-1.661,3.774,.604),
                                        (12.377,-1.818,3.056,.244))],p.darkport,True)
    for s in (-1.,1.):
        q=p.moved(side=s)
        q.elevation().loft([rect(x,z,y,w,h,h*.243,3)
                            for y,x,z,w,h in ((9.451,2.611,-.111,.897,.932),
                                             (10.681,2.437,-.088,.852,1.139),
                                             (11.464,2.123,-.421,.746,1.137),
                                             (12.433,1.568,-.908,.518,.853),
                                             (12.651,1.361,-1.236,.384,.377))],p.hull)
        q.beam((2.722,-10.529,.176),(1.683,-12.489,-.663),.173,p.cobalt)
        q.beam((2.678,-10.531,.279),(1.697,-12.531,-.556),.087,p.orange)
        q.beam((2.621,-10.316,.073),(2.164,-11.737,2.936),.179,p.bronze,n=8)
        q.beam((2.693,-10.443,.119),(2.281,-11.755,2.986),.217,p.hull,n=9)
        q.beam((2.693,-10.559,.173),(2.281,-11.884,2.976),.06,p.orange,n=9)
        q.beam((2.137,-11.953,2.98),(2.821,-9.221,3.331),.353,p.cobalt,.364)
        q.beam((2.211,-11.932,3.09),(2.848,-9.223,3.393),.167,p.orange,.174)
        q.beam((2.419,-11.711,2.536),(3.361,-9.904,.145),.274,p.cobalt,.364)
        q.beam((2.492,-11.677,2.542),(3.449,-9.904,.169),.187,p.hull,.287)
        for j in range(5):
            y=-10.901-j*.289
            z=-.676-j*.171
            r=q.moved(.0,y,z)
            r.beam((.081,.0,.0),(1.794-.113*j,.0,.0),.21,p.graphite,.286)
        q.beam((.0,-12.461,-1.881),(1.459,-12.469,-1.888),.211,p.armour)
        q.beam((1.484,-12.444,-1.336),(1.517,-12.437,-1.927),.147,p.steel,n=8)
        # Repeated ceramic panels along the underside.
        for i in range(8):
            for j in range(3):
                q.box(.807+j*.678,-1.732-1.103*i,-1.771+j*.299,
                      .622,.948,.206,p.tire if (i+j)%4 else p.graphite,cut=.073)
        for x in (1.902,2.491):
            q.box(x,-11.017,-.411,.337,.623,.331,p.steel,cut=.092)
            q.box(x,-11.312,-.377,.237,.127,.221,p.white,cut=.055)
        # Paired ceramic hoops seal each pane from the exterior.
        for i in range(3):
            y=-2.728-i*2.528
            q.beam((3.124,y,.207),(3.124,y,3.274),.238,p.hull,.421)
            q.beam((3.086,y,2.988),(2.619,y,3.764),.276,p.steel,.403)
            q.beam((2.736,y,3.704),(2.142,y,3.914),.284,p.armour,.394)
            q.box(3.318,y,2.638,.162,.148,1.197,p.bronze,cut=.04)
            q.box(3.411,y,2.636,.044,.066,.822,p.hull)
        q.box(2.716,-6.347,3.711,.594,6.472,.358,p.cobalt,cut=.216)
        q.box(2.771,-6.218,3.921,.257,4.446,.123,p.orange,cut=.083)


def skids(p):
    for side in (-1.,1.):
        q=p.moved(side=side)
        for y in (-4.491,-6.838):
            q.beam((1.778,y,-1.011),(3.431,y,-.609),.383,p.steel)
        for i in range(8):
            q.box(2.613,-4.319-i*.419,-.934,.777,.193,.189,p.armour,cut=.062)
        # Door side where personnel see the paired route colours.
        for z,span in ((1.908,.768),(1.743,.657),(1.578,.431)):
            q.box(2.118,.207,z,span,.028,.101,p.orange)
        q.box(2.152,.177,.406,1.314,.079,.146,p.cobalt)
    # Heat tiles end before the forward arc of the landing legs.


def visor(p):
    """An articulated two-cheek ceramic shield. Even fully deployed, the
    centre 2.34 metres and the starboard and port portholes remain clear.
    """
    p.beam((-2.441,.0,.0),(2.441,.0,.0),.318,p.graphite,n=14)
    p.taper(.0,-.194,.0,4.521,.44,.142,
            [(-.104,.0),(.016,.0),(.079,.035)],p.bronze,n=3)
    for s in (-1.,1.):
        q=p.moved(side=s)
        q.taper(1.697,-.873,.0,1.051,1.773,.216,
                [(-.164,.064),(-.112,.0),(.0,.0),(.111,.057)],p.hull,n=4)
        q.box(1.683,-1.016,.121,.781,1.038,.092,p.slate,cut=.161)
        for i in range(5):
            q.box(1.677,-.556-i*.197,.178,.57,.112,.049,p.tire,cut=.046)
        q.box(1.199,-.81,-.064,.034,1.307,.051,p.orange)
        q.beam((1.461,-1.644,-.081),(.451,-.286,-.081),.157,p.cobalt)
        q.beam((1.473,-1.601,-.162),(.463,-.257,-.162),.049,p.brass)
        q.box(1.687,-1.581,-.154,.416,.144,.069,p.amber)
        q.beam((2.226,.0,.0),(2.476,.0,.0),.428,p.steel,n=12)

