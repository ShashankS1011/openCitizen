"""A working counter, franked flight cover and glass sorting wall."""
from __future__ import annotations

import math

from ...sites.city_gen_v2.guesthouse import objects as obj
from ...sites.city_gen_v2.guesthouse.salons import service_bell
from . import crest,plan as a


def envelope(p,x,y,z,yaw=.0,scale=1.,face=True):
    """Back or front of a folded card, on a horizontal or vertical desk."""
    q=p.moved(x,y,z,yaw)
    w,d=.276*scale,.173*scale
    q.box(.0,.0,.001,w,d,.007,p.linen,cut=.009)
    if face:
        for i in range(3):
            q.box(w*.029,-(.005+i*.018)*scale,.007,w*(.38 if i!=2 else .27),.008,.003,p.wood)
        q.box(w*.342,.042*scale,.007,w*.149,d*.267,.006,p.bronze)
        q.box(w*.342,.042*scale,.013,w*.121,d*.217,.007,p.blue)
        q.ring(w*.239,.025*scale,.018,.04*scale,.04*scale,.004,.007,p.cobalt,14)
    else:
        for s in (-1.,1.):
            q.beam((s*w*.485,d*.47,.006),(.0,-d*.184,.006),.008,p.wood,.003)
        q.drum(.0,-.022*scale,.011,.024*scale,.025*scale,.013,p.red,11)
        q.ring(.0,-.022*scale,.017,.026*scale,.025*scale,.006,.009,p.wine,14)


def packet(p,x,y,z,yaw,seed):
    """Bound letter or crated parcel."""
    q=p.moved(x,y,z,yaw)
    w=.22+.037*(seed%4)
    d=.261+.041*(seed%3)
    h=.159+.039*(seed%5)
    mat=(p.sand,p.woodgrain,p.plaster,p.indigo,p.linen,p.hide)[seed%6]
    q.box(.0,.0,h*.5,w,d,h,mat,cut=.014)
    q.box(.0,.0,h*.5,.014,d+.008,h+.01,p.bronze)
    q.box(.0,.0,h*.5,w+.007,.017,h+.009,p.wood)
    q.box(.0,-d*.5,h*.467,w*.571,.013,h*.387,p.wall)
    for i in range(3):
        q.box(-w*.053,-d*.5-.008,h*(.396+.062*i),w*(.37 if i==2 else .269),.009,.006,p.wood)


def slot(p,j,k,n):
    p.box(.0,.0,.0,.453,.108,.311,p.black)
    p.box(.0,-.091,-.153,.48,.361,.031,p.timber)
    p.box(.0,-.249,-.139,.441,.046,.089,p.wood)
    p.box(.0,-.277,-.123,.118,.021,.044,p.brass)
    if n%5 in (1,2):
        q=p.elevation(.0,-.144,-.036)
        for i in range(n%3+1):
            envelope(q,.022*i-.037,.021*i,i*.029,.0 if i==0 else -5.+3.*i,
                     min(.91,.71+.06*i),face=i%2==1)
    elif n%5!=0:
        packet(p,.0,-.126,-.136,3.*math.sin(j+2*k),n%4)


def cases(p):
    """Modular sorting bays with numbered pigeonholes and a floor cupboard."""
    for unit,title in enumerate(("SPICE PIER","CROWN QUAY","HIGHPORT")):
        q=p.moved((unit-1)*1.951,.0)
        q.box(.0,.0,1.651,1.896,.662,3.312,p.wood,True,cut=.087)
        q.box(.0,-.333,1.811,1.837,.136,1.983,p.bronze)
        q.box(.0,-.389,.817,1.956,.372,.137,p.timber,True,cut=.065)
        q.box(.0,-.393,2.801,1.947,.359,.081,p.brass,cut=.034)
        q.box(.0,-.431,2.745,1.819,.158,.029,p.warm)
        for s in (-1.,1.):
            q.box(s*.447,-.311,.429,.841,.146,.592,p.timber,cut=.063)
            q.box(s*.396,-.411,.622,.226,.056,.052,p.brass)
        crest.plate(q,.0,-.388,3.032,1.731,.371,title,p.warm)
        for j in range(4):
            for k in range(5):
                x,z=(j-1.5)*.455,1.097+k*.35
                slot(q.moved(x,-.428,z),j,k,unit*7+j+11*k)
            q.box(x-.231,-.476,1.806,.021,.359,1.771,p.bronze)
        q.box(.913,-.476,1.806,.021,.359,1.771,p.bronze)


def stamper(p,x,y,z):
    """Hand canceller and hinged ink well."""
    q=p.moved(x,y,z)
    q.taper(.0,.0,.005,.258,.332,.052,
            [(.0,.0),(.026,.0),(.047,.018)],p.bronze,True,3)
    q.drum(.0,.0,.057,.087,.087,.022,p.slate,20)
    q.drum(.0,.0,.114,.073,.073,.025,p.steel,20)
    q.drum(.0,.0,.172,.017,.017,.108,p.steel,12)
    for s in (-1.,1.):
        q.beam((.0,s*.128,.031),(.0,s*.113,.189),.027,p.cobalt)
        q.beam((.0,s*.113,.189),(.0,.0,.211),.027,p.cobalt)
    q.beam((.0,.0,.211),(.184,.0,.289),.022,p.brass,n=9)
    q.beam((.177,-.082,.289),(.177,.082,.289),.057,p.wood,n=10)
    q.box(.0,.254,.028,.18,.089,.054,p.tire,cut=.012)
    q.box(.0,.254,.058,.142,.076,.017,p.indigo,cut=.017)


def till(p):
    """A low staffed counter. Preserve the central eye-line over the post bag."""
    p.taper(.0,.0,.0,4.347,.812,.39,
            [(.0,.053),(.121,.018),(.226,.0),(.873,.0),(.935,.082)],p.wood,True,7)
    p.rim(.0,.0,.117,4.381,.831,.035,.388,.064,p.brass,6)
    p.rim(.0,.0,.846,4.381,.831,.035,.388,.047,p.brass,6)
    p.box(.0,.0,.967,4.468,.903,.122,p.stone,True,cut=.408,segments=7)
    p.rim(.0,.0,.967,4.493,.925,.031,.418,.049,p.bronze,6)
    for s in (-1.,1.):
        for i in range(11):
            p.box(s*(.979+.075*i),-.407,.509,.042,.053,.571,p.brass,cut=.01)
        p.box(s*2.129,.0,2.042,.156,.151,2.095,p.wood,True,cut=.042)
        for z in (1.187,1.507,2.596,2.81):
            p.drum(s*2.129,.0,z,.145,.144,.047,p.brass,14)
        p.beam((s*2.129,.0,2.228),(s*1.538,.0,2.996),.076,p.brass)
    crest.bird(p,.0,-.449,.498,.642,p.brass,p.brass)
    p.box(.0,.0,3.147,4.627,1.187,.332,p.wood,True,cut=.328,segments=4)
    p.rim(.0,.0,3.191,4.659,1.204,.062,.311,.091,p.brass,5)
    p.box(.0,-.161,2.979,3.705,.631,.064,p.graphite,cut=.173)
    p.box(.0,-.143,2.931,3.114,.163,.032,p.warm,cut=.03)
    crest.plate(p,.0,-.638,3.201,3.152,.743,"POSTMASTER",p.warm,"FLIGHT COVERS")
    for side in (-1.,1.):
        q=p.moved(side*2.221,.0,3.11,90.*side)
        crest.plate(q,.0,-.105,.0,1.121,.483,"POST",p.warm)
    envelope(p,-.229,-.077,1.03,7.)
    envelope(p,-.429,-.122,1.047,-17.,face=False)
    envelope(p,-.47,-.127,1.066,-11.)
    stamper(p,-.997,.035,1.027)
    service_bell(p,.683,-.214,1.029)
    obj.lamp(p,1.633,.123,1.031)
    obj.stack(p,1.177,-.046,1.03,93,3)
    obj.cup(p,-1.739,.078,1.03,16.)
    # Roll of perforated commemorative labels on the brass tape printer.
    q=p.moved(.272,.151,1.042)
    q.box(.0,.0,.036,.238,.261,.083,p.cobalt,cut=.036)
    q.section().drum(.03,.147,.0,.069,.069,.129,p.linen,17)
    for side in (-1.,1.):
        q.box(.086*side,.031,.112,.029,.067,.161,p.steel)
        q.section().drum(.03,.147,.084*side,.036,.036,.073,p.brass,14)
    q.beam((.0,-.157,.081),(.0,.0,.189),.112,p.wall,.012)


def album(p):
    """Matching two-colour display. Stamps and overlays are separate meshes."""
    q=p.moved(*a.STAMP,yaw=180.)
    q.box(.0,.279,.379,2.888,.287,3.703,p.cobalt,True,cut=.118)
    q.box(.0,.167,-1.075,2.633,.782,.829,p.wood,True,cut=.174)
    q.box(.0,.246,1.383,2.728,.247,1.274,p.timber,True,cut=.094)
    v=q.elevation()
    v.box(.0,.0,.0,2.364,1.214,.221,p.wood,cut=.092,segments=4)
    v.box(.0,.0,.113,2.237,1.113,.074,p.brass,cut=.078,segments=4)
    v.box(.0,.0,.143,2.171,1.028,.047,p.linen,cut=.063,segments=4)
    v.box(.0,.0,.162,2.133,.987,.037,p.linen,cut=.051,segments=3)
    v.rim(.0,.0,.187,2.082,.938,.018,.042,.011,p.blue,3)
    for side in (-1.,1.):
        # A perforated frame around the place for each cancellation.
        v.ring(side*.477,.086,.189,.273,.273,.011,.019,p.bronze,31)
        for i in range(8):
            v.moved(side*.478,.086,.0,yaw=i*45.).box(.0,.303,.197,.042,.019,.012,p.wood)
    q.text("HIGHPORT",-.472,-.207,-.322,.734,.091,p.cobalt)
    q.text("MERIDIAN",.472,-.207,-.322,.734,.091,p.wine)
    crest.plate(q,.0,.0,1.026,2.679,.775,"FIRST FLIGHT",p.warm,"A POSTMARK FROM EACH SHORE")
    q.box(.0,-.101,-.682,2.858,.726,.149,p.stone,True,cut=.089)
    q.box(.0,-.453,-.702,2.483,.056,.041,p.brass)
    q.box(.0,-.191,.69,2.361,.514,.141,p.wood,cut=.059)
    q.box(.0,-.237,.617,2.047,.157,.035,p.warm)
    for s in (-1.,1.):
        q.box(1.299*s,-.141,.415,.126,.238,2.384,p.bronze,cut=.056)
        q.box(1.299*s,-.237,.163,.057,.114,1.49,p.brass)
    envelope(q,.687,-.163,-.61,8.,1.36)
    envelope(q,.502,-.215,-.592,-4.,1.28,False)
    q.box(-.624,-.177,-.597,.518,.31,.044,p.cobalt,cut=.021)
    q.label("LOG",-.621,-.193,-.564,.317,.139,p.orange)
    # Back of the freestanding cabinet carries a map facing returning visitors.
    b=q.moved(y=.484,yaw=180.)
    crest.plate(b,.0,.0,.645,2.586,.728,"POST OFFICE",p.white,"FIRST FLIGHT    STAMPS")
    crest.bird(b,.0,-.119,-.113,.841,p.brass,p.amber)


def stamp(p,red=False):
    col=p.wine if red else p.cobalt
    q=p.moved(yaw=180.).elevation().moved(.477 if red else -.477,.086,.214)
    q.ring(.0,.0,.0,.239,.239,.036,.015,col,32)
    q.ring(.0,.0,.016,.176,.176,.009,.013,col,32)
    if red:
        # Lantern Room tower and water.
        for j in range(3):
            q.box(.0,-.071+j*.044,.022,.194-.03*j,.03,.011,col)
        q.box(.0,.043,.016,.033,.129,.021,col)
        for s in (-1.,1.):
            q.beam((.0,.127,.026),(s*.121,.056,.026),.022,col)
    else:
        q.ring(.0,.0,.022,.131,.056,.021,.021,col,18)
        q.drum(.0,.0,.031,.049,.051,.03,col,17)
        q.box(.0,.0,.041,.101,.211,.011,col,cut=.032)
    for j in range(5):
        y=(j-2)*.05
        q.beam((.142,y,.031),(.326,y+.025,.031),.014,col,.016)
        q.beam((.326,y+.025,.031),(.459,y-.039,.031),.014,col,.016)


def office(p):
    q=p.moved(*a.DESK,yaw=-90.)
    till(q)
    cases(q.moved(y=3.717))
    for s in (-1.,1.):
        # Vertical bins frame the postmaster without hiding their face.
        r=q.moved(s*3.147,3.686)
        r.box(.0,.0,2.013,.546,.511,4.042,p.graphite,True,cut=.082)
        for i in range(3):
            r.drum((i-1)*.156,-.261,2.214,.062,.062,4.436,p.steel,10)
            r.drum((i-1)*.156,-.261,2.217,.066,.067,.936,p.brass,10)
    q.box(.0,3.718,3.866,6.769,.753,.239,p.wood,True,cut=.138)
    crest.bird(q,.0,3.042,4.141,1.756,p.warm,p.orange)
    for x in (-1.792,1.792):
        q.box(x,3.311,4.113,1.232,.237,.143,p.brass)
        q.box(x,3.133,4.112,1.02,.203,.039,p.warm)
    album(p)

