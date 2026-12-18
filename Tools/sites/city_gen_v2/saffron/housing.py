"""North-facing projecting balconies, deep shophouses and a service lane."""
from __future__ import annotations

import math

from .craft import canopy, panel, rail, shade
from .plan import BALCONY, LAND, LOFT, REST, X, upstairs

FRONT=X+1.976
LOBBY=-354.21
SOUTH=728.375
NORTH=744.021
# Recessed from the balcony edge, the residential tower sits on seven
# columns and four occupiable ground shop bays below two galleries.
TOWER=(-349.959,736.036,26.707)
OLD=(-338.746,731.493,26.06)
LEVEL=3.369
STACKS=8
OLD_STACKS=4


def colonnade(p):
    mid=(NORTH+SOUTH)*.5
    length=NORTH-SOUTH
    spans=[(end,end+REST)for _,_,end,_,_ in list(upstairs())[:2]]
    for i,z in enumerate((LOFT,BALCONY,TOWER[2])):
        # Only the first two storeys have a passage across the alley.
        p.box((LOBBY-345.69)*.5,mid,z-.14,-345.69-LOBBY,length,.28,p.slate,True,cut=.334)
        p.box(LOBBY+.137,mid,z-.143,.241,length-.082,.234,p.bronze)
        p.box(LOBBY+.006,mid,z-.175,.025,length-.152,.05,p.warm)
        lo=z-(LAND,LOFT,BALCONY)[i]
        for j in range(5):
            y=SOUTH+.381+j*(length-.762)/4.
            post=p.moved(LOBBY+.264,y,z-lo)
            post.box(.0,.0,(lo-.23)*.5,.262,.368,lo-.23,p.graphite,True,cut=.038)
            post.box(-.146,.0,lo*.39,.076,.224,lo*.78,p.timber)
            post.box(-.187,.0,lo*.327,.019,.081,lo*.54,p.red)
            post.box(.0,.0,lo-.483,.293,.491,.162,p.bronze,cut=.046)
            post.beam((.0,.0,lo-.647),(.606,.0,lo-.24),.089,p.bronze)
        if i==2:
            break
        a,b=spans[i]
        m=(a+b)*.5
        p.box((FRONT+LOBBY)*.5,m,z-.13,LOBBY-FRONT,REST,.26,p.graphite,True)
        for j in range(5):
            p.box((FRONT+LOBBY)*.5,a+(j+.5)*REST/5.,z-.009,LOBBY-FRONT-.029,REST/5.-.012,.027,p.timber)
        for y in (a+.026,b-.026):
            rail(p,(FRONT+.033,y,z),(LOBBY+.061,y,z),.989)
        for v,w in ((SOUTH,a),(b,NORTH)):
            rail(p,(LOBBY+.053,v,z),(LOBBY+.053,w,z),1.003)
        rail(p,(LOBBY+.056,SOUTH,z),(-345.984,SOUTH,z),1.061)
        rail(p,(LOBBY+.056,NORTH,z),(-345.984,NORTH,z),1.061)
        rail(p,(-345.922,SOUTH,z),(-345.922,NORTH,z),1.061)
        for j in range(7):
            y=SOUTH+.841+j*2.314
            p.box(-352.8,y,z-.285,1.262,.384,.123,p.graphite,cut=.072)
            p.box(-352.8,y,z-.347,1.152,.248,.03,p.warm,cut=.072)
        q=p.moved(FRONT+.528,a-.517,z+1.494,-89.)
        p.box(FRONT+.541,a-.526,z+.774,.083,.083,1.542,p.steel)
        panel(q,1.033,.628,"TEA" if i==0 else "RECORDS",p.cyan if i else p.warm)
    # Service core, screened exhausts to the lane side and sliding
    # shuttered stores. Leave a broad gallery along each open facade.
    for floor,(z,h) in enumerate(zip((LAND,LOFT,BALCONY),(LOFT,BALCONY,TOWER[2]))):
        p.box(-347.333,mid,z+(h-z)*.5,2.979,length-.463,h-z,p.sand,True,cut=.214)
        for j in range(4):
            y=SOUTH+2.173+j*(length-.691)/4.
            q=p.moved(-348.923,y,z,-90.)
            q.box(.0,.076,1.231,3.204,.158,2.426,p.darkport,True,cut=.043)
            slot=(p.red,p.oxide,p.cobalt,p.blue)[(j+floor)%4]
            for k in range(14):
                q.box(.0,-.028,.131+k*.156,2.917,.086,.132,slot if not k%4 else p.trim,cut=.012)
            q.box(-1.241,-.073,1.393,.142,.104,.386,p.bronze)
            q.box(-1.241,-.134,1.444,.109,.032,.09,p.cyan)
            panel(q.moved(x=1.136,z=2.1,y=-.133),.539,.344,str(floor+1)+str(j+1),p.white)
            q.box(.0,-.971,h-z-.516,2.527,.331,.176,p.slate)
            q.box(.0,-.971,h-z-.62,2.271,.297,.038,p.white)
            # The rear is visible from the service road.
            q=p.moved(-345.794,y,z,90.)
            q.box(.0,.0,1.54,2.397,.174,1.425,p.graphite)
            for k in range(6):
                q.box(.0,-.149,1.015+.194*k,2.236,.152,.061,p.trim)
            q.box(1.383,-.091,1.39,.179,.118,1.742,p.oxide)
        # A warm lantern at every numbered entrance.
        for k in range(3):
            y=SOUTH+.818+6.996*k
            shade(p.moved(LOBBY+.847,y,h-.55),.184,.369,p.warm)
            p.drum(LOBBY+.847,y,h-.31,.021,.021,.157,p.steel,8)
    tea_house(p.moved(-349.088,735.696,LOFT,-90.))
    record_shop(p.moved(-349.089,738.219,BALCONY,-90.))
    # Public balconies are independent of the tenement above.
    panel(p.moved(LOBBY-.153,SOUTH+2.157,BALCONY+1.67,-90.),3.58,.691,"RED VINYL",p.cyan)
    panel(p.moved(LOBBY-.144,NORTH-2.049,LOFT+1.911,-90.),3.58,.693,"SAFFRON TEA",p.warm)
    panel(p.moved(-350.071,SOUTH-.218,TOWER[2]-.267),6.611,.972,"LANTERN HOUSE",p.white,p.red)


def tea_house(p):
    """Glazed ceramics in the open tea shop behind the serving shelf."""
    p.box(.0,.0,1.17,3.496,.149,2.287,p.wood,True,cut=.037)
    p.box(.0,-.174,.464,3.411,.36,.928,p.timber,True,cut=.06)
    for j in range(6):
        x=(j-2.5)*.547
        p.box(x,-.367,.451,.491,.036,.73,p.wood)
        p.box(x,-.395,.721,.217,.038,.033,p.brass)
    for i in range(3):
        z=.929+i*.408
        p.box(.0,-.208,z,3.446,.418,.062,p.timber,True)
        p.box(.0,-.422,z,3.446,.033,.034,p.brass)
        p.box(.0,-.371,z-.023,3.366,.043,.032,p.warm)
        for j in range(10):
            x=(j-4.5)*.338
            kind=(i*3+j*7)%11
            if kind in (1,8):
                continue
            q=p.moved(x,-.238,z+.032)
            if kind<5:
                hue=(p.blue,p.blue,p.wine,p.sage,p.orange)[kind]
                q.drum(.0,.0,.132,.114,.114,.264,hue,12)
                q.drum(.0,.0,.272,.119,.119,.043,q.brass,12)
                q.box(.0,-.114,.122,.086,.018,.149,q.linen)
                for k in range(3):
                    q.box(.0,-.127,.092+k*.033,.039,.008,.011,q.wood)
            else:
                for k in range(2+kind%3):
                    q.drum(.0,.0,.051+k*.06,.092,.092,.093,q.stone,12)
                    q.ring(.0,.0,.094+k*.06,.104,.104,.021,.023,q.blue,12)
    panel(p.moved(y=-.312,z=2.235),3.483,.441,"TEA   BLENDS",p.white,p.red)
    for s in (-1.,1.):
        p.box(s*1.711,-.222,1.113,.079,.464,2.226,p.bronze,True)
        q=p.moved(s*1.511,-.533,1.991)
        shade(q,.117,.339,p.amber,12)
        q.drum(.0,.0,.307,.017,.017,.241,p.brass,8)
    # Scales and a kettle on a separate customer return.
    q=p.moved(-1.135,-1.541)
    q.box(.0,.0,.446,.963,.661,.892,p.timber,True,cut=.044)
    q.box(.0,.0,.921,1.032,.696,.063,p.wood,True,cut=.041)
    q.drum(.168,.0,1.017,.178,.178,.119,p.black,16)
    q.drum(.168,.0,1.217,.145,.145,.279,p.steel,14)
    q.drum(.168,.0,1.364,.119,.119,.046,p.bronze,14)
    q.beam((.211,.0,1.103),(.427,.0,1.341),.081,p.brass,n=8)
    q.box(-.222,.0,1.006,.299,.409,.107,p.blue,cut=.049)
    q.drum(-.222,.0,1.067,.139,.139,.039,p.brass,14)


def record_shop(p):
    """A listening booth, sleeve bins and a real turntable."""
    p.box(.0,.0,1.183,3.694,.243,2.369,p.graphite,True,cut=.064)
    p.box(.0,-.161,1.261,3.379,.089,1.864,p.wood)
    for row in range(2):
        z=1.361+row*.547
        for k in range(7):
            x=(k-3)*.461
            if (k+row*7)%11==3:
                continue
            c=(p.cobalt,p.oxide,p.blue,p.linen,p.wine,p.red,p.sage)[(k+row*3)%7]
            sleeve=p.elevation(x,-.214,z)
            sleeve.box(.0,.0,.0,.409,.409,.051,c)
            sleeve.drum(.0,.0,.033,.177,.177,.024,p.tire,18)
            sleeve.drum(.0,.0,.053,.065,.065,.023,p.amber if k%2 else p.white,12)
        p.box(.0,-.271,z-.223,3.416,.281,.047,p.timber)
    panel(p.moved(y=-.31,z=2.439),3.643,.438,"RED   VINYL",p.white,p.red)
    p.box(.0,-.241,.586,3.618,.457,1.171,p.wood,True,cut=.061)
    # Keep a full straight approach on the gallery side.
    q=p.moved(.0,-1.982)
    q.box(.0,.0,.454,2.636,.702,.908,p.timber,True,cut=.07)
    q.box(.0,.0,.932,2.703,.752,.074,p.graphite,True,cut=.061)
    for j in (-1.,1.):
        f=q.moved(j*.739,.0,.97)
        if j>0.:
            f.box(.0,.0,.051,.819,.59,.102,p.bronze,cut=.034)
            f.drum(-.072,.0,.126,.248,.248,.048,p.tire,24)
            f.drum(-.072,.0,.16,.066,.066,.022,p.red,16)
            f.drum(.318,.191,.166,.047,.047,.128,p.silver,12)
            f.beam((.318,.191,.23),(.142,-.056,.17),.021,p.steel)
        else:
            f.box(.0,.0,.144,.817,.511,.289,p.wood)
            for k in range(17):
                tint=(p.wine,p.orange,p.blue,p.linen,p.oxide)[k%5]
                f.box((k-8)*.044,.0,.257,.031,.422,.304+.018*(k%4),tint)
    q.box(.0,-.366,.754,2.451,.048,.071,p.cyan)
    q.box(.0,-.351,.357,2.585,.071,.721,p.wine)


def older(p):
    """A smaller brick corner block. Curved sealed street windows."""
    w,d,h=6.533,14.091,OLD[2]-LAND
    p.box(.0,.0,h*.5,w,d,h,p.oxide,True,cut=.833,segments=3)
    for angle,length,dx,dy in ((-90.,d,-.5*w,.0),(90.,d,.5*w,.0),
                                (.0,w,.0,-.5*d),(180.,w,.0,.5*d)):
        f=p.moved(dx,dy,.0,angle)
        n=4 if length>d*.9 else 2
        bay=(length-1.516)/n
        for j in range(n):
            x=(j+.5-n*.5)*bay
            g=f.moved(x=x)
            g.box(.0,-.096,2.014,bay-.356,.247,3.951,p.black,True,cut=.03)
            g.box(.0,-.204,1.926,bay-.539,.095,2.024,p.blue)
            for i in range(4):
                g.box((i-1.5)*(bay-.564)*.247,-.242,2.034,.064,.113,2.211,p.steel)
            for k in range(6):
                g.box(.0,-.282,.117+k*.099,bay-.569,.132,.059,p.trim)
            g.box(.0,-.297,2.913,bay-.595,.025,.097,p.warm)
            g.box(.0,-.582,3.606,bay+.093,1.171,.187,p.red if j%2 else p.wood,cut=.049)
            if angle==-90.:
                panel(g.moved(y=-.335,z=3.297),bay-.35,.442,("COLD STORE","FERRY REPAIR","CABLES","BAIT")[j])
            g.box(.0,-.212,5.916,bay-.118,.441,2.316,p.bronze,True,cut=.058)
            g.box(.0,-.461,5.889,bay-.418,.082,1.981,p.darkport)
            g.box(.0,-.508,6.311,bay-.456,.037,.117,p.cyan if j%2 else p.amber)
            for k in range(7):
                g.box(.0,-.56,5.131+k*.251,bay-.287,.263,.061,p.graphite)
        f.box(.0,-.086,h-.256,length-.816,.493,.346,p.graphite,True)
    # Concrete corbels shoulder the oversailing residential floors.
    for side in (-1.,1.):
        for k in (-5.31,-2.51,.0,2.51,5.31):
            p.beam((side*3.257,k,h-1.566),(side*4.291,k,h-.161),.381,p.bronze)
    p.box(.0,.0,h-.216,8.751,15.667,.431,p.slate,True,cut=.896)


def level(p,older=False):
    """One occupied floor. Reverse selected instances at build time."""
    height=LEVEL
    rain=p.oxide if older else p.sand
    filled=p.warm if older else p.lit
    p.box(.0,.0,height*.5,7.841,14.597,height,rain,True,cut=.916,segments=4)
    p.box(.0,.0,.14,8.334,15.157,.278,p.graphite,True,cut=.966,segments=2)
    p.box(.0,.0,.276,8.296,15.081,.084,p.steel,cut=.914)
    for angle,w,x,y,n in ((.0,7.841,.0,-7.299,3),(180.,7.841,.0,7.299,3),
                          (-90.,14.597,-3.921,.0,6),(90.,14.597,3.921,.0,6)):
        q=p.moved(x,y,.0,angle)
        bay=(w-1.796)/n
        for j in range(n):
            f=q.moved((j+.5-.5*n)*bay,.0,.0)
            f.box(.0,-.155,1.792,bay-.098,.391,2.473,p.graphite,True,cut=.069)
            f.box(.0,-.373,1.784,bay-.212,.077,2.304,p.darkport)
            lit=(j+int(angle/90.)+int(older))%3==0
            f.box(.0,-.416,2.109,bay-.309,.046,1.504,filled if lit else p.blue)
            f.box(.0,-.45,1.804,.072,.081,2.134,p.trim)
            f.box(.0,-.465,2.428,bay-.118,.122,.064,p.wood)
            if not j%2:
                for k in range(5):
                    f.box(.0,-.507,2.832-k*.153,bay-.157,.224,.046,p.trim)
            if n>3 and j in (0,2 if older else 3,5):
                f.box(.0,-.66,.475,bay+.155,.788,.194,p.slate)
                f.box(.0,-.912,1.024,bay+.082,.117,1.076,rain)
                for k in range(8):
                    f.box((k-3.5)*bay/8.,-.988,1.009,.067,.052,.891,p.bronze)
                f.box(.0,-.938,1.581,bay+.166,.154,.069,p.red)
                if j==0:
                    f.box(.0,-.976,1.314,bay-.249,.025,.061,p.amber)
            elif j==1:
                f.box(.0,-.562,.869,1.314,.42,.612,p.trim)
                f.elevation(.0,-.79,.874).drum(-.32,.0,.0,.245,.245,.086,p.black,12)
                for k in range(7):
                    f.box(.337,-.811,.681+k*.062,.554,.072,.029,p.graphite)
        q.box(.0,-.414,height-.182,w-1.591,.442,.164,p.bronze,cut=.026)
    for s in (-1.,1.):
        for d in (-1.,1.):
            for j in range(3):
                p.drum(s*(3.464+.24*(j-1)),d*(6.978-.239*(j-1)),
                       height*.5,.134,.134,height-.12,p.red if j==1 else p.steel,10)


def roof(p):
    p.box(.0,.0,.32,8.453,15.221,.641,p.graphite,True,cut=1.146,segments=4)
    p.box(.0,.0,.567,8.664,15.443,.132,p.oxide,cut=1.152,segments=4)
    for s in (-1.,1.):
        q=p.moved(.0,s*3.548,.0)
        q.drum(.0,.0,1.833,2.896,2.896,2.393,p.slate,24,True)
        for j in range(4):
            q.ring(.0,.0,1.039+j*.538,3.011,3.011,.183,.168,p.bronze,24)
        q.drum(.0,.0,3.14,2.369,2.369,.216,p.tire,24,True)
        for j in range(4):
            q.moved(yaw=j*45.).box(.0,.0,3.291,4.865,.116,.144,p.trim)
        for j in range(10):
            c=math.radians(j*36.)
            q.box(2.941*math.cos(c),2.941*math.sin(c),2.842,.126,.126,.181,p.beacon)
    p.drum(-3.161,.0,4.052,.127,.127,6.843,p.steel,10)
    for h in (3.812,5.183,6.62):
        p.drum(-3.161,.0,h,.466,.466,.317,p.red,12)
        p.box(-3.161,.0,h,1.517,.096,.09,p.trim)
    p.drum(-3.161,.0,7.412,.131,.131,.196,p.beacon,10)


def tank(p):
    """The old dock store saves rainwater behind movable copper screens."""
    p.box(.0,.0,.193,8.54,15.188,.386,p.graphite,True,cut=1.04,segments=4)
    p.box(.0,.0,.388,8.718,15.364,.139,p.red,True,cut=1.083,segments=4)
    q=p.moved(y=-2.764,z=.431)
    q.drum(.0,.0,2.819,2.49,2.49,5.639,p.oxide,28,True)
    for k in range(7):
        q.ring(.0,.0,.383+.806*k,2.531,2.531,.131,.126,p.bronze,28)
    for i in range(16):
        r=q.moved(yaw=22.5*i)
        r.box(.0,2.527,2.89,.084,.143,5.748,p.wood)
        if i in (0,4,8,12):
            r.box(.0,2.622,3.142,.089,.037,3.248,p.amber)
        a,b=math.radians(11.25),math.radians(11.25+22.5)
        def arc(radius,h):
            return [(radius*math.cos(t),radius*math.sin(t),h) for t in (a,b)]
        for z0,r0,z1,r1,m in ((5.3,2.58,5.973,3.389,p.red),(5.973,3.389,6.134,3.396,p.bronze),
                              (6.134,3.396,5.721,.63,p.steel)):
            r.face([*arc(r0,z0),*arc(r1,z1)[::-1]],m,True)
    q.drum(.0,.0,5.731,.744,.744,.17,p.tire,18,True)
    q.ring(.0,.0,6.172,3.385,3.385,.102,.139,p.brass,32)
    for sign in (-1.,1.):
        q=p.moved(sign*2.767,3.358,.451)
        q.box(.0,.0,1.172,1.511,6.208,2.344,p.slate,True,cut=.241)
        for j in range(6):
            q.box(sign*.803,.0,.251+.383*j,.313,5.622,.116,p.bronze)
        for y in (-1.696,1.696):
            q.drum(.0,y,2.668,.586,.586,.663,p.trim,12,True)
            q.drum(.0,y,3.036,.713,.713,.167,p.graphite,12,True)
            q.drum(.0,y,3.135,.426,.426,.052,p.tire,12)
        p.beam((sign*2.485,-2.779,2.424),(sign*2.485,.617,2.424),.331,p.red,n=10)
    p.drum(-2.215,6.151,5.189,.168,.168,8.624,p.trim,12)
    for h in (5.422,6.672,7.95,9.032):
        p.box(-2.215,6.151,h,1.49,.268,.25,p.orange,cut=.081)
    p.drum(-2.215,6.151,9.564,.213,.213,.186,p.beacon,8)

