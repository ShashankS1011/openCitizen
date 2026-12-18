"""Bookcases, individual volumes, periodical slings and platen machinery."""
from __future__ import annotations
import math
from ..crossroads import library as harbour
from random import Random

from . import plan as p


def books(m,x,y,z,length,dice):
    # A different shelf break, cover stock, spine band and label on each
    # volume. Occasional flat stacks interrupt the bound annuals.
    colours=(m.cobalt,m.linen,m.wine,m.fabric,m.indigo,m.hide,m.wine,m.slate,m.wood)
    width=round(length/.105)
    x-=length*.5
    i=0
    while i<width:
        count=min(width-i,dice.choices((1,2,3),(8,3,2))[0])
        w=count*length/width
        back=dice.uniform(.0,.026)
        if count==3:
            h=.0
            for j in range(dice.randrange(2,5)):
                tall=dice.uniform(.046,.069)
                m.box(x+w*.5+(.016 if j%2 else .0),y,z+h+tall*.5,w-.024,.243,tall,dice.choice(colours))
                m.box(x+w*.5,y-.124,z+h+tall*.5,w-.051,.01,tall*.69,m.linen)
                h+=tall
        elif count==1 or dice.random()>.13:
            h=dice.uniform(.253,.371)
            m.box(x+w*.5,y+back,z+h*.5,w-.006,.252,h,dice.choice(colours))
            m.box(x+w*.5,y-.127+back,z+h*.767,w-.024,.008,.037,m.brass if count==1 else m.linen)
            if dice.random()<.5:
                m.box(x+w*.5,y-.127+back,z+.036,w-.024,.008,.008,m.brass)
        x+=w
        i+=count


def catalogue(m,number=0):
    width=3.06
    dice=Random(71313+number)
    m.box(.0,.0,1.265,width,.466,2.53,-1,True)
    m.box(.0,.124,1.255,width-.07,.194,2.496,m.wood)
    for x in (-1.49,-.496,.496,1.49):
        m.box(x,.0,1.269,.071,.476,2.538,m.wood)
        m.box(x,-.239,1.398,.013,.013,2.204,m.brass)
    m.box(.0,.0,.133,width,.455,.26,m.bronze,cut=.026)
    m.box(.0,.0,2.554,width+.066,.535,.092,m.wood)
    m.box(.0,-.224,2.49,width-.1,.027,.022,m.warm)
    for j in range(5):
        z=.29+.422*j
        m.box(.0,.0,z-.024,width,.445,.045,m.timber)
        for x in (-.999,.0,.999):
            books(m,x,-.094,z,.882,dice)
    m.box(.0,.0,2.376,width,.49,.183,m.bronze)
    m.text(("ATLAS","MERIDIAN","SCIENCES","SOUND","POST","GARDEN")[number%6],.0,-.248,2.373,2.228,.12,m.linen)


def hood(m,x,y,drop):
    for d in (-.37,.37):
        m.beam((x+d,y,drop),(x+d,y,drop+1.836),.012,m.graphite,n=6)
    m.taper(x,y,drop-.103,1.184,.274,.077,[(.0,.0),(.121,.0),(.207,.082)],m.bronze)
    m.box(x,y,drop-.132,1.106,.214,.065,m.white,cut=.038)


def study(m):
    m.box(.0,.0,.393,3.163,1.264,.786,-1,True)
    m.box(.0,.0,.761,3.224,1.311,.07,m.wood,cut=.137,segments=4)
    m.box(.0,.0,.718,3.167,1.265,.034,m.brass,cut=.107,segments=4)
    for x in (-1.148,1.148):
        m.drum(x,.0,.065,.365,.365,.104,m.bronze,24)
        m.drum(x,.0,.379,.167,.167,.711,m.bronze,20)
        for sign in (-1.,1.):
            q=m.moved(x,sign*.199,.799,yaw=0 if sign<0 else 180.)
            q.box(.0,-.084,.012,.524,.312,.024,m.wine)
            for d in (-.121,.121):
                q.box(d,-.084,.025,.239,.272,.014,m.linen)
                for j in range(5):
                    q.box(d,j*.033-.173,.033,.157,.008,.002,m.hide)
        m.beam((x,.0,.801),(x,.0,1.234),.03,m.brass,n=8)
        m.elevation(x,.0,1.247).box(.0,.0,.0,.526,.112,.15,m.fabric,cut=.049,segments=2)
        m.box(x,.0,1.195,.467,.112,.017,m.warm)
    m.box(.0,.0,.901,1.184,.318,.214,m.timber,cut=.012)
    books(m,.0,.0,1.011,1.046,Random(758))


def stairs(m):
    # Gallery landing field. Rise around 18 cm, run 47 cm. The broad
    # footway at y=-18 to -16.8 remains completely open across both.
    m.box(.0,-15.478,-.382,22.61,2.384,1.095,m.stone,True)
    m.box(.0,-16.672,.123,22.625,.055,.068,m.bronze)
    for side in (-1,1):
        for i in range(6):
            x=side*(11.305+.46*(i+.5))
            top=.158-(i+1)*.161
            m.box(x,-15.478,(top-1.21)*.5,.468,2.384,top+1.21,m.stone,True)
            m.box(x+side*.23,-15.478,top-.025,.021,2.254,.027,m.bronze)
            m.box(x+side*.235,-15.478,top-.086,.022,.613,.038,m.warm)
        # Rails stop short of the final tread. No post protrudes onto the
        # landing or blocks the original entrance stair.
        for y in (-16.621,-14.386):
            m.beam((side*14.028,y,.058),(side*11.182,y,1.076),.066,m.bronze,n=8)
            m.beam((side*14.028,y,.011),(side*11.182,y,1.023),.017,m.warm,n=6)
            m.beam((side*14.028,y,-.356),(side*11.182,y,.656),.066,-1,1.026,True)
            for x,h in ((14.,-.816),(12.886,-.487),(11.287,.149)):
                m.box(side*x,y,h+.456,.087,.088,1.062,m.bronze)
    for x in (-10.69,-7.25,-3.748,.0,3.748,7.25,10.69):
        m.box(x,-16.612,.643,.107,.11,1.069,m.slate)
        m.box(x,-16.612,1.171,.131,.123,.074,m.brass)
    m.box(.0,-16.612,.664,22.624,.094,1.031,-1,True)
    m.box(.0,-16.612,1.161,22.624,.093,.061,m.bronze)
    m.box(.0,-16.612,1.114,22.624,.041,.019,m.warm)
    m.box(.0,-16.612,.363,22.618,.076,.081,m.bronze)
    for i in range(130):
        m.box(-11.157+.173*i,-16.612,.742,.024,.038,.762,m.graphite)
    harbour.rail(m)


def press(m):
    # Illustrated masthead visible on the timbers between the twin yokes.
    m.box(.0,.0,1.041,3.052,1.148,2.082,-1,True)
    m.box(.0,.0,.072,3.146,1.236,.144,m.slate,cut=.084)
    m.taper(.0,.0,.134,2.989,1.102,.091,[(.0,.0),(.088,.0),(.146,.05),(.764,.05)],m.cobalt)
    m.box(.0,.0,.948,3.113,1.154,.119,m.wood,cut=.102)
    m.box(.0,-.019,1.026,2.036,.926,.071,m.steel,cut=.069)
    for x in (-1.26,1.26):
        m.box(x,-.549,.574,.321,.102,.501,m.bronze)
        for j in range(6):
            m.box(x,-.615,.431+.07*j,.244,.031,.016,m.graphite)
        m.box(x,-.015,1.564,.241,.616,1.133,m.bronze,cut=.061)
        m.elevation(x,-.321,1.821).ring(.0,.0,.0,.207,.207,.029,.102,m.brass,segments=32)
        m.elevation(x,-.349,1.821).drum(.0,.0,.0,.136,.136,.134,m.graphite,n=24)
        m.beam((x,-.427,1.821),(x+.064,-.427,1.918),.023,m.warm)
        m.box(x,-.324,1.391,.166,.079,.124,m.warm)
    m.box(.0,.14,2.154,2.91,.64,.245,m.bronze,cut=.063)
    m.box(.0,.14,2.283,2.831,.609,.049,m.brass,cut=.063)
    m.text("FOLIO",.0,-.196,2.149,1.313,.181,m.linen)
    m.box(.0,.431,1.556,2.351,.131,.955,m.graphite)
    for i in range(4):
        z=1.166+.203*i
        m.beam((-1.197,.293,z),(1.197,.293,z),.163,m.timber if i%2 else m.slate,n=14)
    for i in range(17):
        m.box(.0,-.151,1.231+i*.013,.706,.43,.012,m.linen if i%5 else m.hide)
    m.box(.0,-.266,1.148,1.09,.573,.193,m.cobalt,cut=.03)
    m.box(.0,-.558,1.167,.622,.033,.099,m.warm)
    m.text("ARCHIVE",.0,-.58,1.164,.534,.064,m.black)
    for x in (-.68,.68):
        m.box(x,-.518,.56,1.24,.121,.556,m.wood)
        m.box(x,-.59,.587,.783,.042,.081,m.brass)
    for i in range(3):
        x=.723+i*.094
        m.drum(x,-.426,1.083,.038,.038,.041,(m.cyan,m.graphite,m.amber)[i],n=12)


def platen(m):
    m.box(.0,-.117,.0,1.689,.594,.138,m.bronze,cut=.038)
    m.box(.0,-.117,-.089,1.485,.503,.053,m.brass)
    for x in (-.688,.688):
        m.drum(x,-.113,.152,.061,.061,.326,m.steel,12)
        m.drum(x,-.113,.027,.083,.083,.193,m.slate,12)
    m.box(.0,-.412,.0,.748,.02,.056,m.warm)
    # A brass push bar mechanically tied to the moving bed. Set out
    # beyond the masthead so the stroke does not cross the nameplate.
    for sign in (-1.,1.):
        root=(sign*.723,-.377,-.008)
        end=(sign*.568,-.754,-.619)
        m.beam(root,end,.071,m.brass,n=8)
        m.elevation(*root).drum(.0,.0,.0,.083,.083,.149,m.cobalt,14)
        m.beam((sign*.47,-.754,-.619),end,.137,m.brass,n=10)
    m.beam((-.474,-.754,-.619),(.474,-.754,-.619),.101,m.hide,n=12)
    m.box(.0,-.802,-.619,.439,.011,.056,m.warm)


def build(m):
    stairs(m)
    harbour.facade(m)
    # Book islands face one another across the west reading room.
    for i,y in enumerate((-1.741,1.653,8.067)):
        catalogue(m.moved(-13.548,y,1.23,yaw=90.),i)
    for i,x in enumerate((-6.311,-2.873,1.796)):
        catalogue(m.moved(x,11.647,1.23),i+3)
    study(m.moved(-7.709,2.268,1.23,yaw=-90.))
    study(m.moved(-6.154,8.469,1.23))
    for i,x in enumerate((-11.954,-8.714,5.738,9.162)):
        catalogue(m.moved(x,11.63,5.21),i+1)
    for x in (-8.712,-1.1,8.66):
        hood(m,x,8.626,7.357)
    study(m.moved(-5.165,8.907,5.21))
    press(m.moved(1.837,10.832,5.21))
    for j,x in enumerate((-11.38,10.789)):
        m.box(x,11.164,8.278,4.166,.111,.494,m.cobalt)
        m.text(("FRONT PAGE","CITY DESK")[j],x,11.095,8.274,3.772,.304,m.linen)
    m.box(.0,6.188,4.696,7.681,.143,.723,m.cobalt)
    m.text("FOLIO DESK",.0,6.103,4.702,6.824,.461,m.linen)
    m.box(.0,6.083,4.279,6.034,.213,.064,m.warm)
    m.box(7.841,6.208,4.663,3.716,.121,.652,m.wood)
    m.text("PRESS   1",7.831,6.133,4.681,3.266,.297,m.linen)
    for x in (7.97,8.42):
        for sign in (-1.,1.):
            m.beam((x,6.121,4.648+sign*.113),(x+.076,6.121,4.648),.022,m.warm)
    # Two public tokens on the desk. The centre stays clear for the
    # visitor's sightline to the archivist.
    for sign in (-1.,1.):
        q=m.moved(sign*1.829,5.338,2.196,yaw=sign*23.)
        q.box(.0,.094,.146,.624,.363,.257,m.wood,cut=.034)
        q.box(.0,.003,.449,.521,.071,.323,m.cobalt,cut=.021)
        q.text("FOLIO",.0,-.037,.518,.401,.084,m.linen)
        q.text("CALL",.0,-.037,.411,.244,.072,m.warm)
        q.drum(.0,-.119,.298,.081,.081,.071,m.brass,14)

