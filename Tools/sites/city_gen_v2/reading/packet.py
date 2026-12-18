"""Shipyard section model of the ferry in the Morning Folio.

The east side of the double-height hall has a clear sightline from
the landing, the reading seats and the stair to the printing gallery.
This hangs from real attachment points between the ceiling slats.
"""
from __future__ import annotations

from .forms import bezier,line,mono

HANG=(6.731,-1.863,4.221,-34.)
ANCHORS=((-1.677,.411),(-1.677,-.411),(1.46,.411),(1.46,-.411))


def pontoon(m):
    # A continuous keel, chine and narrow raised rubbing strake all follow
    # the same hand-faired stations. X increases from transom to prow.
    stations=(
        (-2.985,.025,.011),(-2.843,.107,-.079),(-2.566,.153,-.142),
        (-2.27,.178,-.184),(-1.778,.188,-.193),(-1.087,.188,-.193),
        (1.118,.188,-.193),(1.763,.181,-.192),(2.182,.158,-.165),
        (2.477,.121,-.097),(2.679,.078,.016),(2.847,.041,.133),(2.946,.014,.198))
    profile=((-1.,.84),(-.934,.46),(-.755,.23),(-.253,.012),(.253,.012),
             (.755,.23),(.934,.46),(1.,.84),(.915,.994),(-.915,.994))
    sections=[[(x,w*u,keel+v*(.232-keel)) for u,v in profile] for x,w,keel in stations]
    m.loft(sections,m.cobalt)
    for sign in (-1.,1.):
        chine=[(x,sign*w*.924,h+.48*(.233-h)) for x,w,h in stations]
        line(m,chine,.026,m.brass,depth=.044)
        for dz,rad,slot in ((.196,.056,m.bronze),(.228,.031,m.hull)):
            line(m,[(x,sign*w,dz)for x,w,k in stations],rad,slot)
        for a,b in ((-2.543,-2.339),(-2.302,-2.149),(1.945,2.167)):
            m.beam((a,sign*.169,.149),(b,sign*.182,.149),.021,m.warm)


def deck(m):
    # Thin teak terraces with a gate on both sides of the aft landing.
    rows=((-2.862,.303,.171),(-2.633,.597,.209),(-2.314,.85,.231),
          (-1.991,.925,.217),(-1.762,.947,.194),(-.826,.963,.185),
          (1.247,.963,.187),(1.749,.922,.221),(2.026,.832,.243),
          (2.269,.716,.254),(2.488,.537,.263),(2.707,.273,.278),(2.806,.112,.291))
    sections=[[(x,-w,z),(x,-w*.913,z-.117),(x,w*.913,z-.117),(x,w,z),
               (x,w-.021,z+.049),(x,.0,z+.055),(x,-w+.021,z+.049)]for x,w,z in rows]
    m.loft(sections,m.hull)
    for s in (-1.,1.):
        line(m,[(x,s*w,z-.015)for x,w,z in rows],.037,m.bronze,depth=.119)
        line(m,[(x,s*(w+.008),z+.012)for x,w,z in rows],.033,m.warm)
        # Fine post and wire rail interrupted at the gangway.
        for group in (rows[:4],rows[7:]):
            for x,w,z in group:
                m.box(x,s*(w-.032),z+.164,.019,.026,.227,m.brass)
            for off in (.191,.277):
                line(m,[(x,s*(w-.032),z+off)for x,w,z in group],
                     .012 if off<.2 else .019,m.brass)
    for x in (-2.54,-2.427,-2.314,-2.201):
        m.box(x,.0,.291,.103,1.16,.028,m.wood,cut=.012)
    for s in (-1.,1.):
        # Parallel lifts and a folded springboard in the boarding cutout.
        q=m.moved(-1.81,.931*s,.242,yaw=-90*s)
        q.box(.0,-.012,.133,.451,.047,.267,m.hull,cut=.012)
        q.elevation(.0,-.041,.138).rim(.0,.0,.0,.403,.196,.018,.024,.006,m.bronze)
        for j in range(3):
            q.box(.0,-.047,.083+j*.047,.337,.012,.012,m.graphite)
        q.beam((-.28,-.056,.031),(.28,-.056,.031),.069,m.brass,n=10)
        for dx in (-.207,.207):
            q.beam((dx,-.07,.26),(dx,.132,.065),.046,m.graphite,n=8)
            q.box(dx,-.075,.254,.067,.047,.073,m.bronze,cut=.014)
        m.box(-2.79,s*.401,.268,.093,.086,.078,m.bronze,cut=.019)
        m.box(-2.79,s*.401,.323,.131,.117,.037,m.brass,cut=.021)


def saloon(m):
    # Interior mullions, sprung benches and a suspended fabric roof.
    m.taper(-.018,.0,.165,3.927,1.691,.311,[(.0,.083),(.146,.0),(.228,.021)],m.cobalt,n=5)
    m.box(-.043,.0,.406,3.755,1.57,.037,m.wood,cut=.305,segments=5)
    for i in range(7):
        x=-1.299+i*.408
        for s in (-1.,1.):
            m.box(x,s*.441,.493,.209,.471,.131,m.hull,cut=.035,segments=2)
            m.box(x-.094,s*.441,.612,.062,.465,.215,m.bronze,cut=.021)
            m.box(x-.056,s*.441,.627,.023,.407,.133,m.cobalt,cut=.011)
    # The end caps curve from the low deck to a slender upper wheelhouse.
    for s in (-1.,1.):
        end=m.moved(1.537*s,.0,yaw=90*s)
        lower=[(x,-a,.411) for x,a in ((-.766,.0),(-.627,.294),(-.439,.417),
                                      (.0,.479),(.439,.417),(.627,.294),(.766,.0))]
        upper=[(x*.876,y*.88+.094,.861+.073*(1.-abs(x))) for x,y,z in lower]
        for row in lower,upper:
            line(end,row,.041,m.brass)
        for j,(a,b) in enumerate(zip(lower,upper)):
            end.beam(a,b,.053,m.hull)
            if j:
                end.face((lower[j-1],a,b,upper[j-1]),m.glass)
        m.box(.0,s*.759,.402,3.134,.061,.04,m.warm,cut=.015)
        m.box(.0,s*.717,.839,3.059,.069,.031,m.white,cut=.014)
        for j in range(9):
            x=-1.531+.38275*j
            a=(x,s*.77,.411)
            b=(x*.948,s*.684,.889)
            m.beam(a,b,.037,m.hull,depth=.061)
            if j:
                pts=(a0,a,b,b0)
                m.face(pts if s<0 else pts[::-1],m.glass)
            a0,b0=a,b
        q=m.moved(.0,s*.856,.313,yaw=0. if s<0 else 180.)
        q.text("LANDINGS",.0,-.006,.0,.817,.079,m.hull)
        for x in (-1.274,1.274):
            q.box(x,.007,.0,.171,.012,.104,m.bronze)
            q.text("14",x,-.003,.0,.106,.067,m.white)
    m.taper(-.055,.0,.859,4.079,1.639,.51,[(.0,.043),(.024,.0),(.058,.0),(.103,.093)],m.hull,n=6)
    m.rim(-.055,.0,.916,4.087,1.651,.049,.521,.019,m.brass,6)
    # Narrow strips of glazed roof interrupted by a crew hatch and evaporators.
    for s in (-1.,1.):
        for j in range(8):
            x=-1.619+j*.228
            m.box(x,s*.448,.975,.188,.347,.044,m.cobalt,cut=.031,segments=2)
        for i in range(4):
            m.box(-1.596+i*.14,s*.094,.987,.074,.107,.069,m.bronze)
    m.box(-.484,.0,.985,.431,.534,.079,m.graphite,cut=.117,segments=3)
    m.rim(-.484,.0,1.017,.386,.492,.021,.106,.017,m.brass,3)
    m.box(-.484,.0,1.026,.317,.14,.022,m.blue,cut=.037)
    # The pilot house has continuous wrap-around amber lighting and a
    # faceted blue clerestory, with the boarding side cut away for the handrail.
    m.taper(.925,.0,.954,1.337,1.114,.326,[(0.,.0),(.097,.001),(.317,.085)],m.cobalt,n=4)
    m.rim(.925,.0,1.042,1.355,1.127,.04,.331,.031,m.warm,4)
    m.taper(.897,.0,1.274,1.361,1.136,.301,[(0.,.019),(.032,.0),(.109,.134)],m.hull,n=5)
    for sign in (-1.,1.):
        for x in (.573,.849,1.142):
            m.beam((x,sign*.561,1.051),(x-.04,sign*.485,1.297),.029,m.brass)
    for y in (-.272,.0,.272):
        m.beam((1.593,y,1.052),(1.514,y,1.305),.031,m.brass)
    m.drum(.815,.0,1.395,.162,.162,.068,m.bronze,16)
    m.drum(.815,.0,1.458,.126,.126,.059,m.white,16)
    m.drum(.815,.0,1.494,.146,.146,.037,m.cobalt,16)
    for y in (-.212,.212):
        m.beam((.535,y,1.347),(.481,y,1.568),.036,m.graphite,n=8)
    m.beam((.481,-.325,1.568),(.481,.325,1.568),.042,m.brass,n=8)


def foil(m,forward):
    # A section through the curved foil. A darker root shows the join.
    x=1.27 if forward else -1.549
    for side in (-1.,1.):
        p0=(x,.604*side,-.126)
        p1=(x-.181,.778*side,-.574)
        m.beam(p0,p1,.086,m.cobalt,.269)
        m.beam((x+.124,.643*side,-.247),(x-.093,.79*side,-.592),.022,m.brass)
        m.drum(x-.191,.778*side,-.594,.118,.08,.131,m.bronze,n=12)
        path=bezier((x-.25,0.,-.626),(x-.165,side*.849,-.649),
                    (x-.353,side*1.133,-.582),(x-.516,side*1.313,-.344),9)
        for a,b in zip(path,path[1:]):
            m.beam(a,b,.213,m.hull,.049)
        line(m,[(u+.098,v,h+.019)for u,v,h in path],.025,m.bronze)
        m.box(x-.508,1.297*side,-.339,.187,.068,.101,m.cobalt,cut=.021)
        m.box(x-.502,1.311*side,-.323,.107,.05,.012,m.warm)
    m.drum(x-.211,.0,-.638,.217,.067,.054,m.bronze,12)


def tackle(m):
    # Two lifting saddles meet a pair of linear carriages above the model.
    # Each post continues into the old acoustic ceiling at z=9.30.
    for side in (-1.,1.):
        m.box(-.115,side*.411,2.239,4.98,.117,.124,m.bronze,cut=.032)
        m.box(-.115,side*.411,2.311,5.023,.161,.047,m.hull,cut=.041)
        m.box(-.115,side*.5,2.242,4.935,.018,.034,m.warm)
        for i in range(5):
            m.box(-2.432+i*1.174,.411*side,2.221,.123,.193,.252,m.graphite)
    for x,y in ANCHORS:
        sign=1. if y>0 else -1.
        m.box(x,y,4.931,.388,.244,.373,m.bronze,cut=.056,segments=2)
        m.box(x,y,4.722,.298,.174,.183,m.brass,cut=.041)
        m.drum(x,y,4.573,.068,.068,.157,m.cobalt,10)
        for off in (-.037,.037):
            m.beam((x+off,y,4.651),(x+off,y,2.385),.019,m.brass,n=6)
        m.box(x,y,2.329,.243,.223,.192,m.graphite,cut=.024)
        m.drum(x,y,2.425,.089,.089,.18,m.bronze,10)
        m.drum(x,y,2.515,.078,.078,.047,m.brass,12)
        m.drum(x,y,2.551,.057,.057,.032,m.white,10)
        m.beam((x,y,2.22),(x,sign*.827,1.957),.114,m.bronze,depth=.061)
        m.beam((x-.086,sign*.825,1.97),(x-.086,sign*.825,2.212),.033,m.cobalt)
        m.beam((x+.086,sign*.825,1.97),(x+.086,sign*.825,2.212),.033,m.cobalt)
        m.beam((x,y,2.229),(x,sign*.868,2.229),.096,m.bronze,.053)
        q=m.moved(x,sign*.825,1.947,yaw=180 if sign>0 else 0.).elevation()
        q.drum(.0,.0,.0,.154,.154,.118,m.graphite,24)
        q.ring(.0,.0,.059,.149,.149,.027,.021,m.brass,20)
        q.drum(.0,.0,.072,.066,.066,.047,m.bronze,16)
        q.drum(.0,.0,.101,.033,.033,.023,m.white,12)
        # Bronze lifting pins lie outside the cabin, never through a window.
        for dx in (-.094,.094):
            grip=(x+dx,sign*.956,.235)
            m.beam((x+dx,sign*.831,1.955),grip,.017,m.brass,n=6)
            m.box(x+dx,sign*.956,.247,.048,.061,.111,m.bronze,cut=.013)
        m.box(x,sign*.956,.212,.294,.097,.078,m.graphite,cut=.037)
    for x in (-1.677,1.46):
        m.box(x,.0,2.213,.208,.903,.122,m.hull,cut=.036)
        m.box(x,.0,2.149,.109,.731,.024,m.white,cut=.013)
    for s in (-1.,1.):
        # One assembly code on the viewing side of the display spar.
        q=m.moved(-.119,s*.469,2.219,yaw=180 if s>0 else 0.)
        q.box(.0,.0,.0,1.945,.085,.277,m.cobalt,cut=.021)
        q.box(.0,-.04,-.123,1.911,.04,.024,m.brass)
        q.text("OLD FERRY",.0,-.048,.0,1.36,.154,m.white)
        mono(q.elevation(.838,-.051),.0,.0,.0,.083,m.warm)
        mono(q.elevation(-.838,-.051),.0,.0,.0,.083,m.warm)


def exhibit(m):
    q=m.moved(*HANG)
    for s in (-1.,1.):
        pontoon(q.moved(.0,.593*s))
    for front in (True,False):
        foil(q,front)
    deck(q)
    saloon(q)
    tackle(q)
