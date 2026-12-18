"""Address-dependent shared rooms and sheltered garden terraces."""
from __future__ import annotations

import math

from Tools.sites.city_gen_v2.guesthouse import objects as obj,textiles

from . import forms as f
from .layout import BAY,DEPTH,FLOOR,SOFFIT

TITLES=("HEARTH","NIGHT SKY","LOOM","ARBOUR","WORKBENCH")


def shared(p,k):
    grain=(p.timber,p.wood,p.hull,p.timber,p.slate)[k]
    inset=(p.wine,p.indigo,p.bronze,p.sage,p.cobalt)[k]
    # Open works, with a generous free arch to the public gallery.
    p.box(.0,6.366,SOFFIT*.5,BAY-.093,.131,SOFFIT,p.wall,True)
    p.box(.0,3.196,.006,7.423,6.35,.014,p.stone if k in (0,3) else p.deck)
    for s in (-1.,1.):
        p.box(s*3.742,3.2,SOFFIT*.5,.116,DEPTH,SOFFIT,p.wall,True)
        p.box(s*3.666,3.142,.139,.058,6.239,.27,grain)
        p.box(s*3.121,.0,SOFFIT*.5,1.255,.247,SOFFIT,grain,True,cut=.064)
        p.box(s*3.123,-.129,1.586,1.071,.071,2.744,inset)
        p.box(s*2.524,-.098,1.372,.159,.231,2.744,p.brass,cut=.061)
        p.box(s*2.418,-.062,1.557,.058,.083,1.667,p.lit)
        for j in range(5):
            x=s*(2.752+.178*j)
            p.box(x,-.181,1.563,.031,.061,2.147-j*.168,grain)
    p.box(.0,.0,SOFFIT-.352,5.207,.468,.702,grain,True,cut=.092)
    f.plate(p,.0,-.239,SOFFIT-.338,4.805,.541,.066,p.darkport,.117)
    f.mark(p,TITLES[k],.0,-.277,SOFFIT-.334,3.049,.275,p.lit)
    p.box(.0,-.149,2.568,4.714,.068,.022,p.white)
    for y in (1.512,3.681,5.709):
        for s in (-1.,1.):
            q=p.moved(s*2.957,y,SOFFIT-.118)
            q.box(.0,.0,.0,1.399,.226,.238,grain,cut=.063)
            q.box(.0,.0,-.114,1.248,.129,.026,p.lit)
    f.lamp(p,.0,1.441,.347,2.418,p.lit)


def bench(p,length,mat):
    p.box(.0,.0,.204,length,.834,.413,p.wood,True,cut=.133,segments=3)
    n=max(1,round(length/.671))
    for j in range(n):
        x=(j+.5-n*.5)*length/n
        p.box(x,.0,.469,length/n-.013,.844,.173,mat,True,cut=.091,segments=3)
        p.box(x,.296,.715,length/n-.021,.228,.563,mat,True,cut=.071,segments=2)
    p.box(.0,.397,.482,length+.039,.142,.952,p.timber,cut=.051)
    p.box(.0,.383,.947,length+.061,.173,.044,p.brass,cut=.04)


def amphora(p,x,y,z,h,mat):
    q=p.moved(x,y,z)
    rings=((.0,.207),(.183,.326),(.522,.351),(.814,.133),(.898,.114),(.973,.166),(1.,.142))
    q.loft([f.oval(.0,.0,h*z,h*w,h*w,11) for z,w in rings],mat)
    q.drum(.0,.0,h,h*.117,h*.117,.011,p.graphite,11)
    q.ring(.0,.0,h*.526,h*.356,h*.356,.025,h*.062,p.brass,11)


def oven(p):
    """Communal baking oven, cooling rack, kettles and breakfast service."""
    q=p.moved(1.561,5.81)
    q.box(.0,.0,1.39,3.318,.929,2.811,p.sand,True,cut=.166,segments=3)
    q.box(.0,-.21,.414,3.623,.968,.833,p.bronze,True,cut=.141)
    f.plate(q,.0,-.448,1.775,3.109,1.73,.302,p.wood,.197,3)
    for i in (-1.,1.):
        h=q.elevation(i*.711,-.603,1.726)
        h.box(.0,.0,.0,1.258,1.381,.087,p.black,cut=.193,segments=4)
        for j in range(3):
            z=(j-1)*.429
            h.box(.0,z,.053,1.105,.306,.062,p.slate,cut=.057)
            h.box(.0,z,.099,.912,.123,.043,p.darkport,cut=.044)
            h.box(.0,z-.083,.132,.792,.021,.021,p.warm)
            h.box(.0,z+.091,.151,.624,.047,.119,p.brass)
    q.box(.0,-.445,.875,3.728,.736,.137,p.stone,True,cut=.094)
    for i in range(6):
        q.drum(-1.432+i*.561,-.672,1.026,.143,.093,.151,p.sand,11)
    obj.archive(p, -2.053,6.041,.0,2.149,136,4,False)
    for s in (-1.,1.):
        bench(p.moved(s*3.176,3.136,yaw=-90.*s),2.686,p.wine)
        q=p.moved(s*2.059,3.142)
        q.drum(.0,.0,.39,.157,.157,.749,p.brass,12,True)
        q.drum(.0,.0,.749,.516,.843,.098,p.timber,18,True)
        obj.place_setting(q,.0,.294,.8,-21.,1)
        obj.place_setting(q,.0,-.318,.8,164.,2)
        f.cove(p,s*2.059,3.142,1.077,.318,p.bronze)


def globe(p,scale):
    q=p.moved(z=.363)
    q.drum(.0,.0,-.131,scale*.737,scale*.737,.473,p.slate,28,True)
    q.drum(.0,.0,.132,scale*.841,scale*.841,.117,p.brass,28,True)
    q.drum(.0,.0,.289,scale*.676,scale*.676,.319,p.indigo,22,True)
    q.drum(.0,.0,.449,scale,scale,.146,p.wood,28,True)
    q.ring(.0,.0,.529,scale*.983,scale*.983,.022,.023,p.lit,28)
    q.ring(.0,.0,.529,scale*.843,scale*.843,.019,.023,p.steel,28)
    q.drum(.0,.0,1.057,.043,.043,1.07,p.brass,9)
    for i in range(4):
        r=scale*(.728-i*.081)
        u=f.rotate(q.moved(z=1.331,yaw=i*61.),.0,.0,.0,(i+1)*17.)
        u.ring(.0,.0,.0,r,r,.039,.053,p.brass if i%2 else p.steel,36)
        a=i*1.31+.613
        u.drum(r*math.cos(a),r*math.sin(a),.0,.077,.077,.102,p.lit if i==1 else p.blue,9)
    q.loft([f.oval(.0,.0,1.335+scale*.174*math.sin(a),
                 scale*.174*math.cos(a),scale*.174*math.cos(a),15)
            for a in (-1.411,-1.13,-.628,-.231,.21,.737,1.19,1.387)],p.lit)


def observatory(p):
    globe(p.moved(.0,3.571),1.023)
    for s in (-1.,1.):
        obj.archive(p.moved(3.407*s,2.013,yaw=-90.*s),.0,.0,.0,2.101,66+int(s),4)
        bench(p.moved(3.147*s,4.663,yaw=-90.*s),2.642,p.indigo)
        f.cove(p,s*2.403,4.673,.875,.434,p.slate)
    q=p.elevation(.0,6.211,1.742)
    q.box(.0,.0,.0,5.731,2.447,.173,p.wood,cut=.143)
    q.box(.0,.0,.079,5.513,2.241,.047,p.darkport,cut=.12)
    for i in range(6):
        r=.322+.433*i
        q.ring(.0,.0,.111,r,r*.374,.011,.023,p.steel if i%2 else p.brass,41)
    for i in range(24):
        a=i*2.113
        q.drum(2.537*math.cos(a),.938*math.sin(a),.128,.037,.037,.021,p.lit,7)


def press(p):
    """A sail loft. Part-spun cloth runs down a row of capstans and open battens."""
    for s in (-1.,1.):
        q=p.moved(3.241*s,3.142,yaw=-90.*s)
        q.box(.0,.0,.513,4.638,.767,1.013,p.slate,True,cut=.111)
        q.box(.0,.0,1.042,4.716,.849,.087,p.steel,True,cut=.079)
        for i in range(9):
            x=(i-4)*.478
            q.drum(x,.0,1.271,.147,.147,.328,(p.linen,p.wine,p.fabric,p.carpet,p.sand)[i%5],12)
            for z in (1.107,1.432):
                q.drum(x,.0,z,.174,.174,.031,p.bronze,11)
            q.drum(x,.0,1.454,.047,.047,.242,p.steel,8)
            q.box(x,-.392,.531,.406,.049,.845,p.timber)
        for y in (-1.,1.):
            q.box(y*2.112,.047,1.962,.078,.107,1.757,p.graphite)
        q.box(.0,.047,2.797,4.386,.126,.126,p.slate)
        q.box(.0,.066,2.733,3.931,.074,.034,p.white)
    h=p.moved(.0,5.437)
    h.box(.0,.0,.484,4.367,1.127,.967,p.wood,True,cut=.142)
    for s in (-1.,1.):
        h.box(s*2.017,.0,1.864,.176,.377,2.038,p.brass,True)
        h.beam((-2.11,s*.179,2.626),(2.11,s*.179,2.626),.157,p.steel,n=12)
    for i in range(3):
        x=(i-1)*1.196
        textiles.drop(h,x-.583,-.242,1.165,.867,2.612,(p.linen,p.fabric,p.wine)[i],.021,float(i))
    for s in (-1,1):
        q=p.moved(s*1.68,2.713)
        q.box(.0,.0,.498,1.071,2.27,.932,p.steel,True,cut=.089)
        q.box(.0,.0,.932,1.193,2.386,.071,p.timber,True,cut=.068)
        for k in range(5):
            q.box(.0,.461,.989+.106*k,.711,.49,.097,(p.indigo,p.wine,p.sage,p.carpet,p.linen)[k],cut=.059)
        obj.stack(q,.037,-.44,.969,13*s,3)


def arboretum(p):
    for s in (-1.,1.):
        q=p.moved(2.71*s,3.634,yaw=-90*s)
        q.box(.0,.0,.386,4.693,1.19,.769,p.sage,True,cut=.208,segments=3)
        q.box(.0,.0,.763,4.739,1.238,.153,p.graphite,True,cut=.209,segments=3)
        for i in range(7):
            f.fern(q,(i-3)*.651,.022,.761+.293*math.sin(i*2.11),1.238*i,p.adobe,.828)
        for x in (-1.981,1.981):
            q.box(x,.0,1.841,.062,.062,2.097,p.steel)
        q.box(.0,.0,2.88,4.609,.368,.126,p.steel)
        q.box(.0,.0,2.804,4.352,.247,.033,p.white)
    p.drum(.0,4.253,.528,.856,.856,1.028,p.wood,19,True)
    p.drum(.0,4.253,1.036,.933,.933,.112,p.sage,19,True)
    f.fern(p,.0,4.253,1.703,2.835,p.stone,1.089)


def workshop(p):
    q=p.moved(.0,5.811)
    q.box(.0,.0,.479,6.394,.869,.949,p.slate,True,cut=.097)
    q.box(.0,.0,.948,6.517,.904,.101,p.steel,True,cut=.039)
    q.box(.0,.37,1.887,6.25,.168,1.876,p.graphite,True)
    for i in range(14):
        x=(i-6.5)*.427
        for j in range(2):
            f.plate(q,x,-.433,.323+.389*j,.395,.34,.048,p.slate if i%4 else p.orange)
            q.box(x,-.478,.332+.389*j,.192,.041,.073,p.graphite)
        if i%3:
            h=q.elevation(x,.246,2.067)
            h.ring(.0,.0,.021,.158,.158,.04,.067,p.silver,12)
            h.box(.0,-.373,.013,.097,.568,.052,p.steel)
            h.box(.0,-.611,.017,.149,.238,.089,p.orange)
        else:
            q.drum(x,.0,1.26,.181,.181,.517,p.silver,11)
            q.ring(x,.0,1.387,.193,.193,.033,.037,p.graphite,11)
    f.lamp(p,.0,5.151,.467,3.071,p.white)
    for s in (-1.,1.):
        t=p.moved(s*2.581,2.622)
        t.box(.0,.0,.589,1.927,1.324,1.169,p.graphite,True,cut=.174)
        t.box(.0,.0,1.167,2.049,1.424,.137,p.orange,True,cut=.188)
        # Suspended inertial bearing with a split housing.
        u=t.elevation(z=1.872)
        u.ring(.0,.0,.0,.67,.67,.141,.641,p.slate,23)
        u.ring(.0,.0,.315,.624,.624,.049,.091,p.silver,23)
        for i in range(14):
            a=math.tau*i/14.
            u.drum(.594*math.cos(a),.594*math.sin(a),.374,.042,.042,.044,p.steel,6)
        for i in range(5):
            a=math.tau*i/5.
            u.beam((.0,.0,.0),(.569*math.cos(a),.569*math.sin(a),.0),.087,p.steel,depth=.169)
        u.drum(.0,.0,.0,.181,.181,.701,p.orange,17)


def terrace(p,kind):
    # The colonnade frame leaves both sides of the terrace open to the path.
    # Keep y<1.20 free as the route from the inner garden to the rear parapet.
    if kind==0:
        bench(p.moved(.0,5.471),4.72,p.fabric)
        for i in (-1,1):
            q=p.moved(i*1.19,4.139)
            q.drum(.0,.0,.381,.214,.214,.742,p.brass,12,True)
            q.drum(.0,.0,.749,.635,.635,.069,p.wood,19,True)
            obj.tea(q,.0,.0,.786)
        for x in (-2.711,2.711):
            f.fern(p,x,3.095,1.21,x*4.,p.stone)
    elif kind==1:
        for i in (-1,1):
            p.box(i*2.112,3.597,.409,1.437,3.808,.818,p.wood,True,cut=.221,segments=3)
            p.rim(i*2.112,3.597,.759,1.522,3.905,.119,.236,.111,p.brass)
            for j in range(4):
                f.fern(p,i*2.112,2.247+j*.89,1.172-.331*math.cos(j),i*j,p.adobe,.818)
    elif kind==2:
        globe(p.moved(x=-1.072,y=3.924),.99)
        bench(p.moved(2.438,3.688,yaw=-90.),3.547,p.indigo)
        obj.stack(p,2.461,4.717,.556,143,3)
    else:
        for j in range(2):
            q=p.moved(-1.557+j*3.114,4.747)
            q.box(.0,.0,.644,2.306,1.163,1.28,p.plaster,True,cut=.189)
            q.box(.0,.0,1.289,2.362,1.263,.076,p.wood,True,cut=.179)
            for i in range(5):
                h=.303+.23*math.cos(j*3.+i*2.)
                amphora(q,(i-2)*.413,.0,1.328,h,(p.blue,p.wood,p.sand,p.sage,p.indigo)[i])
        p.box(.0,5.856,.367,6.241,.421,.73,p.stone,True,cut=.146)
    # Draped half-height rear shade, gutter and tie cords.
    p.beam((-3.429,5.971,2.736),(3.429,5.971,2.736),.078,p.brass,n=8)
    for x in (-3.235,1.196):
        textiles.drop(p,x,5.951,1.987,1.452,2.741,(p.linen,p.sage,p.indigo,p.linen)[kind],.612,1.72+kind)


def build(p,index):
    q=p.moved(z=FLOOR)
    shared(q,index)
    (oven,observatory,press,arboretum,workshop)[index](q)
