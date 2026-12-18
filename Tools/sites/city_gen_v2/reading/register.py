"""The two returns above the working room. Low vertical storage, deep upper mechanisms.

A card wheel, measuring light and keeper bridge face the stair. Opposite
them, framed rolls of old surveys hang over the local history shelves.
The outer baffles turn into the existing timber roof and stop short of
the clerks' suspended case lights. Dimensions from the pavilion datum.
"""
from __future__ import annotations

import math

from .forms import bezier,face,legend,line,mono,route,washer


def cassette(m,index):
    m.box(1.462,.0,.537,.733,.536,.682,m.graphite,cut=.067)
    m.rim(1.465,.0,.831,.748,.553,.042,.061,.081,m.bronze)
    m.rim(1.465,.0,.912,.735,.547,.024,.052,.018,m.brass)
    for i in range(4):
        x=1.463+.152*(i-1.5)
        h=.923+.021*math.sin(index*.82+i*1.663)
        slot=(m.hull,m.cobalt,m.wine,m.linen,m.hide,m.fabric)[(index*5+i*3+index//2)%6]
        if (index+i)%11==0:
            continue
        m.box(x,.0,h-.135,.14,.412,.27,slot,cut=.023)
        face(m,x,.0,h+.002,.069,.253,m.graphite)
        face(m,x,-.101,h+.003,.061,.018,m.brass)
        face(m,x,.121,h+.003,.058,.03,m.linen)
    m.box(.999,.0,.685,.201,.383,.352,m.bronze,cut=.03)
    m.drum(.999,.0,.863,.079,.079,.033,m.brass,12)
    washer(m,.999,.0,.872,.042)
    m.box(1.854,.0,.799,.123,.278,.182,m.cobalt,cut=.016)
    face(m,1.855,.0,.897,.051,.209,m.warm if index%7==0 else m.brass)


def wheel(m):
    # Derived from the Landings 14 folio of the ferry route.
    # The carrier runs on two rails with four trunnions. The fixed
    # reader floats in front of the return at the foot of the wheel.
    p=m.moved(13.952,-2.017,5.863,yaw=-90.).elevation()
    p.box(.0,.0,.013,5.529,4.742,.214,m.wood,cut=.31,segments=4)
    p.box(.0,.0,.122,4.997,4.591,.081,m.cobalt,cut=.261,segments=4)
    p.rim(.0,.0,.155,4.948,4.558,.039,.293,.071,m.brass,5)
    for s in (-1.,1.):
        p.box(2.637*s,.0,.211,.141,4.73,.293,m.bronze)
        p.box(2.635*s,.0,.371,.051,4.247,.031,m.warm)
    p.drum(.0,.0,.169,1.871,1.871,.138,m.graphite,n=72)
    for r,w,z,h,mat in ((1.348,.091,.395,.102,m.bronze),(1.863,.071,.346,.146,m.brass),
                        (1.976,.046,.209,.037,m.hull),(2.114,.156,.178,.035,m.bronze),
                        (2.144,.046,.347,.282,m.brass),(.899,.109,.637,.277,m.bronze),
                        (.806,.023,.735,.091,m.warm)):
        p.ring(.0,.0,z,r,r,w,h,mat,segments=64)
    for k in range(14):
        angle=360*k/14.
        q=p.moved(yaw=angle)
        q.box(.573,.0,.582,1.009,.095,.104,m.brass)
        q.box(.734,.0,.712,.416,.036,.21,m.graphite)
        q.box(.648,.0,.824,.181,.032,.024,m.brass)
        cassette(q,k)
    for k in range(4):
        angle=45.+90.*k
        q=p.moved(yaw=angle)
        q.box(2.479,.0,.273,1.017,.194,.249,m.graphite,cut=.051)
        q.drum(2.201,.0,.454,.145,.145,.275,m.bronze,n=16)
        q.drum(2.201,.0,.605,.112,.112,.048,m.brass,n=16)
        washer(q,2.201,.0,.631,.058)
        for s in (-1.,1.):
            q.drum(2.602,.268*s,.177,.121,.121,.147,m.brass,n=12)
            q.beam((2.603,.268*s,.214),(2.318,.088*s,.347),.061,m.bronze)
    p.drum(.0,.0,.459,.538,.538,.787,m.bronze,n=42)
    p.drum(.0,.0,.841,.476,.476,.168,m.brass,n=42)
    p.drum(.0,.0,.878,.448,.448,.146,m.cobalt,n=42)
    mono(p,.0,.041,.958,.324,m.hull)
    legend(p,"INDEX",.0,-.237,.958,.449,.083,m.brass)
    # The inspection bridge is an open frame crossing one selected
    # cassette. Two trolleys return it to the actual track.
    q=p.moved(yaw=360.*11/14.)
    q.rim(1.462,.0,1.089,.901,.691,.073,.081,.097,m.brass)
    q.rim(1.462,.0,1.167,.819,.609,.027,.073,.043,m.warm)
    for s in (-1.,1.):
        q.box(1.982,.307*s,.888,.336,.091,.524,m.graphite)
        q.box(2.047,.307*s,.601,.131,.109,.316,m.bronze)
        q.drum(2.047,.307*s,1.135,.075,.075,.066,m.brass,n=14)
    for s in (-1.,1.):
        a=p.moved(2.192*s,-1.945,.286)
        a.drum(.0,.0,.0,.218,.218,.257,m.bronze,n=16)
        a.drum(.0,.0,.146,.151,.151,.069,m.indigo,n=16)
        route(a,.0,.0,.19,"01" if s<0 else "14",.235,.122,m.hull)


def vault(m,width,idx):
    # Long rolls tilt slightly down to the front. Each brass hanger
    # bears on its own track, not on the movable shelf below.
    m.box(.0,.0,.103,width,3.831,.263,m.wood,cut=.369,segments=4)
    m.rim(.0,.0,.227,width-.114,3.705,.125,.32,.255,m.bronze,5)
    m.rim(.0,.0,.428,width-.157,3.657,.035,.303,.081,m.brass,5)
    m.box(.0,.0,.237,width-.335,3.44,.041,m.cobalt,cut=.242,segments=3)
    m.box(.0,-1.51,.586,width-.15,.134,.699,m.bronze,cut=.047)
    m.box(.0,-1.429,.592,width-.181,.078,.647,m.hull)
    m.box(.0,1.474,.549,width-.106,.184,.718,m.bronze,cut=.031)
    m.box(.0,1.368,.617,width-.394,.049,.501,m.warm)
    m.box(.0,1.167,.767,width-.314,.078,.069,m.brass)
    for j in range(9):
        x=.309*(j-4)
        extent=1.334+.467*math.cos(.483*j+idx*1.07)+.571*math.sin(.693*j-.695*idx)
        y1=1.172-extent
        q=m.moved(x,.0,.0)
        q.box(.0,1.294,.652,.089,.414,.23,m.graphite,cut=.016)
        q.box(.0,1.098,.645,.279,.138,.272,m.bronze,cut=.042)
        q.drum(.0,1.101,.781,.062,.062,.043,m.brass,n=12)
        q.beam((.0,1.023,.619),(.0,y1,.619),.18,m.linen if (j+idx)%3 else m.hull,n=12)
        q.beam((.0,.943,.619),(.0,.867,.619),.204,m.cobalt,n=12)
        q.beam((.0,y1+.023,.619),(.0,y1-.066,.619),.232,m.bronze,n=12)
        q.box(.0,y1+.216,.708,.111,.37,.031,m.hide)
        face(q,.0,y1+.243,.725,.063,.197,m.brass)
        q.box(.0,-1.116,.288,.033,.467,.044,m.brass)
        q.box(.0,-1.343,.289,.192,.028,.083,m.hull)
    for s in (-1.,1.):
        m.box(1.118*s,-1.61,.685,.121,.342,.723,m.bronze,cut=.039)
        washer(m,1.118*s,-1.596,1.054,.047)
    q=m.moved(.0,-1.503,.946)
    q.box(.0,.0,.0,1.841,.401,.082,m.cobalt,cut=.094)
    q.rim(.0,.0,.04,1.813,.367,.018,.084,.023,m.brass)
    legend(q,("TIDE TABLES","LAND SURVEYS")[idx],.0,.0,.044,1.556,.146,m.linen)


def returns(m):
    p=m.moved(-13.961,.0,5.911,yaw=90.).elevation()
    for j,y in enumerate((-1.741,1.653)):
        vault(p.moved(y),3.318,j)
    # The baffles turn the outer acoustic board into the wall in
    # section. Every foot hangs higher than the top of the cases.
    for s in (-1.,1.):
        wall=m.moved(x=s*13.961,yaw=90.*s)
        for j in range(9):
            # Local X runs along the wall. Position in unreflected
            # library coordinates to retain the same roof end points.
            y=-5.613+j*1.233
            arch=bezier((.0,7.817),(.398,8.242),(.797,8.111),(1.313,8.762),10)
            q=wall.moved(s*y)
            q.loft([[(x,d+.022,h)for x,d in ((-.074,t-.076),(.074,t-.076),(.074,t+.105),(-.074,t+.105))]
                    for t,h in arch],m.bronze)
            line(q,[(.0,t+.15,h)for t,h in arch[4:]],.049,m.brass)
        wall.box(.0,.021,7.847,11.834,.24,.117,m.wood)
        wall.box(.0,.648,8.15,11.834,.131,.114,m.brass)
        wall.box(.0,.689,8.078,11.692,.116,.039,m.warm)
        for j in range(5):
            x=-4.84+j*2.39
            wall.box(x,.871,8.185,.11,.666,.104,m.bronze)


def build(m):
    wheel(m)
    returns(m)
