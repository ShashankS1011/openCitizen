"""Eight-metre shops overlooking the first and last shuttle platforms."""
from __future__ import annotations

from .desks import parcel


def wall(p,m):
    p.box(.0,.0,2.592,8.,.354,5.165,p.graphite,True)
    for j in range(5):
        x=(j-2)*1.558
        p.elevation().box(x,2.466,.225,1.517,4.376,.162,p.hull,cut=.291,segments=3)
        p.elevation().box(x,2.484,.317,1.387,4.188,.078,m,cut=.191,segments=3)
        p.box(x,-.411,3.822,1.105,.134,.068,p.white)
        for i in range(4):
            p.box(x-.443+i*.293,-.4,1.258,.133,.086,1.254,p.trim,cut=.027)


def cafe(p):
    # Work surface, warmers and a bank of dry tea tins.
    p.box(.0,.0,.521,5.624,.735,1.042,p.wood,True,cut=.087)
    for k in range(31):
        x=(k-15)*.175
        p.box(x,-.388,.536,.123,.087,.854,p.timber,cut=.029)
    p.taper(.0,-.047,1.021,5.801,.921,.128,[(.0,.027),(.032,.0),(.101,.0)],p.stone,True,n=3)
    p.box(.0,-.446,.914,5.281,.058,.038,p.lit)
    for i in range(2):
        x=1.259+i*.533
        p.drum(x,.0,1.431,.221,.221,.618,p.steel if i else p.brass,18)
        p.drum(x,.0,1.727,.226,.226,.101,p.graphite,18)
        p.drum(x,.0,1.824,.093,.093,.127,p.bronze,12)
        p.box(x,-.227,1.421,.171,.186,.16,p.bronze,cut=.036)
        p.drum(x,-.281,1.386,.042,.042,.184,p.black,10)
    for k in range(4):
        for i in range(2+k%3):
            q=p.moved(x=-2.177+k*.247,y=-.181,z=1.119+i*.077)
            q.drum(.0,.0,.074,.093,.093,.145,p.linen,12)
            q.ring(.0,.0,.139,.099,.099,.017,.032,p.blue,12)
    p.box(-1.236,.184,1.221,.478,.261,.212,p.black,cut=.068)
    p.box(-1.236,.056,1.253,.361,.074,.076,p.cyan)
    p.box(.0,3.511,.61,5.754,1.064,1.213,p.slate,True,cut=.084)
    p.box(.0,3.468,1.217,5.811,1.134,.113,p.stone,True,cut=.086)
    for k in range(4):
        z=1.322+.426*k
        p.box(.0,3.573,z,5.588,.525,.086,p.wood,True)
        p.box(.0,3.279,z-.016,5.491,.081,.089,p.warm)
        for j in range(18):
            if (k*7+j*3)%13<3:
                continue
            x=(j-8.5)*.301
            tone=[p.blue,p.hull,p.orange,p.timber,p.cobalt][(k+j*j)%5]
            p.drum(x,3.571,z+.189,.133,.133,.297,tone,12)
            p.drum(x,3.571,z+.348,.133,.133,.034,p.brass,12)
            p.box(x,3.437,z+.184,.098,.027,.081,p.linen)
    for s in (-1.,1.):
        q=p.moved(x=s*2.516)
        q.elevation().box(.0,2.768,.108,1.392,1.754,.192,p.darkport,cut=.104)
        for i,name in enumerate(("SPICE","ROAST","ORCHARD")):
            # Prices are read at order time, only blends on the board.
            q.text(name,.0,-.222,3.171-.391*i,1.14,.166,p.lit)
            q.box(.0,-.221,3.019-.391*i,1.046,.025,.019,p.brass)
        q.drum(.0,.0,3.792,.036,.036,.611,p.brass,8)
    for j in range(3):
        x=(j-1)*1.413
        p.drum(x,1.015,3.552,.023,.023,1.521,p.brass,8)
        p.drum(x,1.015,2.819,.217,.217,.124,p.bronze,12)
        p.drum(x,1.015,2.696,.161,.161,.169,p.warm,12)


def postal(p):
    p.box(.0,.0,.467,5.652,.892,.934,p.slate,True,cut=.143)
    p.box(.0,.0,.922,5.632,.914,.093,p.hull,True,cut=.119)
    p.box(.0,-.463,.433,5.196,.097,.694,p.graphite,cut=.047)
    for k in range(12):
        p.box((k-5.5)*.421,-.504,.426,.253,.071,.462,p.cobalt if k%3 else p.orange,cut=.034)
    for k,x in enumerate((-2.006,1.967)):
        parcel(p.moved(x=x,z=.978,yaw=3.-k*11.),k+1)
    p.box(-.833,.0,1.081,.64,.55,.262,p.graphite,cut=.051)
    p.box(-.833,-.283,1.114,.433,.079,.108,p.white)
    p.box(.0,3.334,1.652,6.661,.716,3.291,p.darkport,True)
    for j in range(5):
        for k in range(8):
            x=(k-3.5)*.831
            z=.436+j*.609
            q=p.elevation(x,2.903,z)
            q.box(.0,.0,.0,.782,.572,.193,p.slate if (j+k)%5 else p.cobalt,True,cut=.041)
            q.box(.169,.091,.093,.322,.19,.056,p.hull,cut=.019)
            q.box(-.217,.115,.121,.132,.057,.035,p.amber if (j+k)%7 else p.cyan)
            q.box(.0,-.102,.121,.584,.068,.074,p.brass)
    for s in (-1.,1.):
        p.box(s*2.494,.0,2.544,.136,.211,3.091,p.graphite,True)
        p.box(s*2.501,-.111,2.614,.174,.087,1.918,p.lit)
    p.elevation().box(.0,2.957,.021,3.726,.649,.161,p.darkport,cut=.116)
    p.text("DISPATCH   24 M",.0,-.114,2.956,2.951,.263,p.amber)
    for s in (-1.,1.):
        p.beam((-1.586,-.114,2.958),(-1.441,-.114,2.958+s*.109),.021,p.white)


def kiosk(p,tea):
    # Assembly yaw faces the concession out onto the public walkway.
    body=p.moved(yaw=180.)
    colour=p.orange if tea else p.cobalt
    body.box(.0,2.228,-.253,8.,4.714,.527,p.graphite,True)
    body.box(.0,2.172,.007,7.938,4.656,.017,p.deck)
    body.box(.0,2.271,5.179,8.,4.971,.578,p.hull,True)
    wall(body.moved(y=4.431),colour)
    for s in (-1.,1.):
        x=s*3.824
        q=body.moved(x=x,y=2.174,yaw=-s*90.)
        q.box(.0,.0,2.482,4.612,.352,5.138,p.graphite,True)
        q.elevation().box(.0,2.481,.199,4.41,4.633,.174,colour,cut=.184)
        for j in range(15):
            q.box((j-7)*.272,-.346,2.133,.069,.121,3.759,p.wood,cut=.018)
        body.box(s*3.405,.0,2.503,1.211,.662,5.136,p.graphite,True)
        for j in (-1.,1.):
            body.box(s*3.401+j*.419,-.342,2.366,.218,.19,4.686,p.hull,cut=.064)
            body.box(s*3.404+j*.422,-.436,2.341,.051,.044,3.928,p.brass)
        body.box(s*3.399,-.371,2.021,.436,.204,3.111,colour,cut=.053)
        body.box(s*3.396,-.48,2.037,.071,.052,2.576,p.lit)
    # The customer counter spans the opening. Staff have a working aisle.
    body.box(.0,1.773,4.71,7.811,5.787,.723,p.hull,True,cut=.327)
    for j in range(25):
        body.box((j-12)*.28,1.63,4.232,.157,5.439,.282,p.timber,cut=.043)
    body.box(.0,1.989,4.168,6.172,.345,.089,p.white)
    body.elevation().box(.0,4.038,1.037,7.673,.997,.446,colour,cut=.224,segments=3)
    body.elevation().box(.0,4.041,1.264,7.473,.848,.104,p.black,cut=.174,segments=3)
    body.text("RIM  TEA" if tea else "POST  OFFICE",.0,-1.332,4.041,5.688,.508,p.lit)
    for s in (-1.,1.):
        q=body.moved(x=s*3.566,y=-.787,yaw=-s*90.)
        q.elevation().box(.0,3.132,.0,1.307,1.278,.241,p.bronze,cut=.168,segments=3)
        q.elevation().box(.0,3.132,.127,1.192,1.184,.134,p.darkport,cut=.148,segments=3)
        q.text("TEA" if tea else "POST",.0,-.206,3.12,1.052,.237,p.warm)
        for side in (-1.,1.):
            q.box(side*.401,-.047,3.916,.108,.144,.393,p.brass)
    if tea:
        cafe(body)
    else:
        postal(body)

