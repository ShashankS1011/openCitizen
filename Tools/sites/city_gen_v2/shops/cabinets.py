"""Twelve metres of shopfront furniture per pair of tenants.

The rear millwork and the goods above it belong to the same visual module.
A different aisle and ceiling casting can be chosen for the same shop.
"""
from __future__ import annotations

import math
from random import Random

from Tools.sites.city_gen_v2.homes.forms import plate,rotate,fern
from Tools.sites.city_gen_v2.waterfront_mesh import rect
from . import stock
from .marks import accents,crown

ROUND=(0,5,14)
SHELVED=(2,3,6,8,9,10,15)


def counter(p,role):
    """Square, floating, panelled or half-round shop fronts with a till at one end."""
    m,edge,light=accents(p,role)
    style=(3,0,1,2,0,3,2,1,1,3,2,1,3,0,3,2)[role]
    top=(edge,p.timber,p.stone,p.slate)[style]
    p.box(.0,2.925,.469,5.378,.644,.917,p.graphite,cut=.073)
    p.box(.0,2.626,.128,5.213,.177,.166,p.slate,cut=.059)
    if style==0:
        for i in range(6):
            x=(i-2.5)*.85
            plate(p,x,2.605,.516,.84,.739,.148,m,.104,3)
            plate(p,x,2.526,.489,.713,.574,.056,p.wood,.077)
            p.box(x,2.486,.699,.372,.037,.016,edge)
    elif style==1:
        for i in range(5):
            x=(i-2)*.984
            p.box(x,2.629,.518,.936,.208,.772,p.timber,cut=.071)
            for j in range(5):
                dx=x+(j-2)*.164
                p.box(dx,2.509,.526,.068,.035,.61,m,cut=.014)
            p.box(x,2.495,.153,.891,.024,.031,edge)
    elif style==2:
        for j in range(8):
            x=(j-3.5)*.645
            p.box(x,2.641,.514,.612,.258,.734,m,cut=.124,segments=3)
            p.box(x,2.502,.759,.231,.021,.061,edge)
            p.box(x,2.498,.707,.071,.026,.017,p.graphite)
    else:
        for j in range(4):
            x=(j-1.5)*1.203
            plate(p,x,2.599,.509,1.148,.721,.152,p.slate,.11,3)
            for i in range(2):
                z=.509+(i-.5)*.323
                plate(p,x,2.529,z,1.056,.316,.06,m,.054)
                p.box(x,2.486,z+.057,.455,.037,.037,p.steel)
                p.box(x-.407,2.484,z-.017,.101,.029,.038,edge)
    p.box(.0,2.803,.901,5.337,.647,.062,p.graphite,cut=.118)
    p.box(.0,2.838,.983,5.417,.754,.116,top,cut=.136,segments=3)
    p.box(.0,2.455,.984,5.118,.021,.023,m)
    p.box(.0,2.467,.912,4.926,.019,.013,edge)
    # Swivel display on an inclined armature. Neutral pages and a few rules
    # avoid suggesting a new button, currency or navigation target.
    x=2.208 if role%2 else -2.208
    q=p.moved(x,2.746,1.041,yaw=10. if x>0 else -10.)
    q.box(.0,.0,.026,.378,.261,.052,p.graphite,cut=.081)
    q.beam((.0,.054,.027),(.0,.086,.241),.061,edge)
    a=rotate(q,.0,.0,.265,-18.)
    plate(a,.0,.0,.0,.431,.286,.066,p.tire,.04,2)
    plate(a,.0,-.034,.0,.373,.235,.016,p.cobalt,.009)
    for j in range(5):
        w=(.119,.146,.09,.121,.15)[j]
        a.box(-.146+w*.5,-.046,.056-.028*j,w,.008,.011,p.linen)
    a.elevation(.089,-.046,.0).ring(.0,.0,.003,.047,.047,.011,.007,p.bronze,13)
    for j in range(3):
        q.box(-.149+.039*j,-.104,.061,.027,.044,.017,p.trim)


def surround(p,role):
    m,edge,light=accents(p,role)
    p.box(.0,3.371,1.988,5.781,.127,3.975,p.slate)
    p.box(.0,3.261,1.854,5.574,.096,3.68,m)
    for s in (-1.,1.):
        p.box(s*2.718,3.006,1.899,.118,.559,3.756,edge,cut=.044)
        p.box(s*2.694,2.717,2.206,.031,.027,1.812,p.graphite)
        p.box(s*2.564,3.182,1.84,.01,.179,3.69,p.steel)
    p.box(.0,3.027,2.967,5.354,.425,.243,p.graphite,cut=.071)
    p.box(.0,2.806,2.963,5.183,.034,.162,m)
    p.box(.0,2.834,2.843,5.013,.055,.021,p.lit)
    if role in (1,5,6,8,13,15):
        # Curved moulding returns around the shelf ends.
        for x in (-2.52,2.52):
            p.drum(x,2.979,1.953,.112,.151,1.897,p.timber,14)
            for z in (1.162,2.74):
                p.ring(x,2.979,z,.119,.159,.023,.073,edge,14)
    else:
        for s in (-1.,1.):
            for k in range(8):
                p.box(s*2.526,3.027,1.282+k*.194,.103,.306,.044,p.graphite,cut=.014)


def grid(p,role):
    """The back wall. Width 4.72 m and 1.76 m of usable stack height."""
    m,edge,light=accents(p,role)
    columns=2 if role==8 else 4
    levels=2 if role in (3,9,10)else 3
    width=4.712/columns
    height=1.736/levels
    seed=Random(50+role)
    for i in range(columns):
        x=(i-(columns-1)*.5)*width
        for j in range(levels):
            z=1.05+j*height
            q=p.moved(x,2.997,z)
            q.box(.0,.132,height*.5,width-.036,.127,height,p.wood if role%2 else p.graphite)
            q.box(.0,.0,.024,width,.519,.048,edge if role!=8 else p.timber,cut=.016)
            q.box(.0,-.271,.038,width*.96,.036,.039,m)
            q.box(.0,-.294,.042,width*.121,.017,.048,p.linen)
            obj=q.moved(y=-.12,z=.049)
            if role==2:
                for t in range(3):
                    stock.loaf(obj,(t-1)*.341,.0,.0,i+j+t)
            if role==3:
                for k in range(2):
                    fern(obj,(k-.5)*.549,.0,seed.uniform(.42,.661),i+j+k,p.sand if seed.randrange(2) else p.timber)
            if role==6:
                for k in range(3):
                    stock.vessel(obj,(k-1)*.354,.0,.0,seed.uniform(.232,.442),
                                 seed.uniform(.125,.161),seed.choice((p.sand,p.hull,p.blue,p.wine)),i+j+k)
            if role==8:
                if i==1 and j==1:
                    stock.bookrow(obj.moved(x=-.457),5,1.41,.436)
                    for k in range(3):
                        obj.moved(.811,.0,yaw=4.*k-6.).box(.0,.0,.055+k*.108,.584,.302,.106,(p.red,p.graphite,p.cobalt)[k])
                else:
                    stock.bookrow(obj,i+j*4,width-.081,height-.054)
            if role==9:
                stock.radio(obj,.982 if (i+j)%3 else .711,i+j)
            if role==10:
                for k in range(4):
                    stock.fabric(obj,(k-1.5)*.263,.0,seed.uniform(.549,.761),.12,seed.choice((p.wine,p.sand,p.fabric,p.linen)))
            if role==15:
                for k in range(4):
                    stock.sugar(obj,(k-1.5)*.246,.0,.0,.097+(i+j+k)%3*.007,j+k)
        p.box(x-width*.5,2.971,1.919,.049,.492,1.749,p.timber)
    p.box(2.36,2.971,1.919,.049,.492,1.749,p.timber)
    if role==2:
        for j in range(3):
            z=1.344+.579*j
            plate(p,.0,2.738,z,1.56,.549,.475,p.slate,.063)
            plate(p,.0,2.497,z,1.415,.429,.049,p.tire,.061)
            plate(p,.0,2.471,z,1.221,.268,.028,p.darkport,.047)
            plate(p,.0,2.457,z-.017,1.019,.035,.011,p.amber,.011)
            p.box(.0,2.48,z+.117,.929,.061,.031,p.silver,cut=.012)


def face(p,role):
    m,edge,light=accents(p,role)
    q=p.elevation(.0,2.98,1.973)
    if role==0:
        q.drum(.0,.0,.0,.786,.786,.136,p.darkport,36)
        q.ring(.0,.0,.121,.731,.731,.075,.122,p.silver,34)
        q.ring(.0,.0,.161,.626,.626,.017,.029,p.cyan,32)
        q.drum(.0,.0,.179,.497,.497,.093,p.cobalt,28)
        q.drum(.0,.0,.235,.407,.407,.033,p.graphite,28)
        q.drum(.0,.0,.257,.336,.336,.039,p.blue,24)
    else:
        stock.dial(q,.789,-.748 if role==14 else 1.086,p.wall,role==14)
    for s in (-1,1):
        x=s*1.691
        p.box(x,3.059,1.949,1.447,.099,1.743,p.graphite)
        if role==14:
            for j in range(5):
                u=x+(j-2)*.265
                p.drum(u,2.96,1.937,.081,.081,1.751,p.brass if j%2 else p.steel,12)
                p.drum(u,2.914,1.749+(j%3)*.16,.119,.119,.231,p.cobalt,12)
        else:
            for j in range(3):
                z=1.086+j*.564
                p.box(x,2.921,z,1.441,.445,.041,edge)
                if role==5:
                    for a in range(2):
                        stock.dial(p.elevation(x+(a-.5)*.684,2.879,z+.249),.247,j+2.*a,p.linen)
                        p.box(x+(a-.5)*.684,2.88,z+.054,.413,.191,.071,p.timber)
                else:
                    for a in range(3):
                        q=p.elevation(x+(a-1)*.453,2.87,z+.237)
                        q.drum(.0,.0,.0,.195,.195,.292,p.steel,14)
                        q.drum(.0,.0,.145,.152,.152,.047,p.graphite,14)
                        q.drum(.0,.0,.174,.119,.119,.031,p.cobalt if a%3 else p.bronze,14)
                        q.ring(.0,.0,.192,.092,.092,.021,.023,p.tire,16)
                        p.box(x+(a-1)*.453,2.884,z+.051,.247,.233,.073,p.slate)


def instruments(p,role):
    m,edge,light=accents(p,role)
    if role==1:
        for k in range(6):
            x=(k-2.5)*.766
            for j in range(2):
                z=1.485+j*.871
                p.box(x,3.096,z,.749,.236,.764,p.timber if k%2 else p.steel,cut=.077)
                plate(p,x,2.967,z,.706,.703,.047,p.graphite,.072)
                stock.disc(p,x,2.929,z,.32,k+j)
        for k in range(2):
            q=p.moved((1.-2*k)*1.131,2.714,1.119)
            q.box(.0,.0,.0,1.04,.417,.157,p.tire,cut=.071)
            for x in [-.233,.233]:
                q.drum(x,.0,.087,.189,.189,.047,p.silver,20)
                q.drum(x,.0,.117,.153,.153,.029,p.tire,20)
                q.drum(x,.0,.136,.054,.054,.012,p.red,12)
                q.beam((x+.177,.162,.118),(x+.074,.052,.149),.017,p.brass)
    if role==4:
        for k in range(4):
            x=(k-1.5)*1.146
            section=p.moved(x,2.826,1.042)
            section.box(.0,.0,.158,.964,.569,.316,p.wood,cut=.123,segments=3)
            section.box(.0,.0,.321,.987,.589,.035,p.brass,cut=.123,segments=3)
            stock.planets(section.moved(z=.339),(-1)**k*11.,k==1)
    if role==7:
        p.box(.0,2.93,1.202,4.751,.548,.317,p.wood,cut=.071)
        for k in range(5):
            x=(k-2)*.933
            stock.tea(p.moved(x,2.913,1.363),1.+.156*(k%2))
        for k in range(-4,5):
            stock.vessel(p,k*.388,2.619,1.041,.134,.091,p.hull,k)
    if role==11:
        for j in range(7):
            x=(j-3)*.697
            z=1.041+(j%3)*.213
            if j%3:
                p.box(x,2.834,(1.041+z)*.5,.612,.592,z-1.041,p.slate,cut=.067)
            stock.lantern(p.moved(x,2.834,z),.275,j)
            p.drum(x,2.833,2.654,.026,.026,.357,p.wood,8)
            p.drum(x,2.833,2.471,.085,.085,.121,p.lit,12)
    if role==12:
        for j in range(5):
            x=(j-2)*.934
            z=1.996+j%2*.131
            q=p.moved(x,2.884,z)
            stock.kite(q,.861,1.27,p.cobalt if j%2 else p.red)
            q.drum(.0,.0,(.636+2.88-z)*.5,.009,.009,2.88-z-.636,p.steel,6)
    if role==13:
        for j in range(4):
            q=p.moved((j-1.5)*1.184,2.85,1.041)
            q.box(.0,.0,.078,1.075,.57,.156,p.timber,cut=.056)
            q.box(.0,.0,.184,1.092,.593,.06,p.brass,cut=.056)
            stock.harp(q.moved(z=.214,yaw=(-1)**j*9.),1.119)


def front(p,role,side):
    """An open, roofed case, on a stone plinth protected by the old mullions."""
    m,edge,light=accents(p,role)
    q=p.moved(1.698*side,.374,.0)
    q.box(.0,.0,.377,1.307,.612,.718,m,cut=.067,segments=3)
    q.box(.0,.0,.744,1.369,.659,.076,edge,cut=.041)
    if role in (0,4,5,9,12,14):
        for j in range(3):
            z=.219+j*.163
            plate(q,.0,-.31,z,1.143,.113,.04,p.slate,.052,2)
            q.box(.34*side,-.339,z,.177,.016,.022,edge)
    elif role in (1,3,10,13):
        for j in range(7):
            x=(j-3)*.147
            plate(q,x,-.321,.389,.113,.544,.051,p.darkport,.052,3)
            q.box(x,-.354,.391,.012,.011,.27,p.brass)
    else:
        plate(q,.0,-.315,.377,1.206,.608,.061,edge,.103,3)
        plate(q,.0,-.35,.377,1.119,.526,.021,p.wood,.081,3)
        for j in range(4):
            q.box(.0,-.365,.264+.076*j,.791,.013,.018,p.timber)
    for s in (-1.,1.):
        q.box(.577*s,.0,1.631,.046,.367,1.724,p.darkport)
        q.box(.578*s,-.195,1.633,.026,.039,1.654,edge)
    q.box(.0,.0,2.415,1.407,.566,.103,p.graphite,cut=.047)
    q.box(.0,-.29,2.409,1.274,.027,.02,edge)
    q.box(.0,-.122,2.36,1.063,.071,.012,p.lit)
    stock.vignette(q.moved(z=.782),role,side)


def shop(p,role):
    surround(p,role)
    counter(p,role)
    if role in ROUND:
        face(p,role)
    elif role in SHELVED:
        grid(p,role)
    else:
        instruments(p,role)
    for side in (-1.,1.):
        front(p,role,side)
    crown(p,role)
