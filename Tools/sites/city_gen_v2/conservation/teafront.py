"""Hand-cut Third Bell lettering, cloth valance and engraved enamel panels."""
from __future__ import annotations

import math

from . import teaware
from ..crossroads import third_bell


def badge(m,x,y,z,r):
    q=m.elevation(x,y,z)
    q.ring(.0,.0,.0,r,r,.048*r,.019,q.brass,32)
    q.drum(.0,.0,-.012,r*.958,r*.958,.024,q.fabric,32)
    teaware.sprig(q.moved(z=.008),.874*r)
    for side in (-1.,1.):
        q.drum(side*r*.604,-.469*r,.004,.036*r,.036*r,.008,q.brass,8)


def signs(m):
    third_bell.fittings(m)
    # Timber skirts and a ventilated plinth on the return facing the lane.
    a=m.moved(8.67,4.762,yaw=90.)
    for x,w in ((-3.506,2.434),(2.684,4.094)):
        a.box(x,-.17,.374,w,.055,.568,m.wood)
        for i in range(4):
            a.box(x,-.206,.164+i*.138,w,.032,.096,m.timber,cut=.008)
        n=round(w/1.2)
        for k in range(n+1):
            a.box(x+(w-.083)*(k/n-.5),-.222,.376,.069,.063,.603,m.bronze,cut=.009)
        a.box(x,-.228,.734,w,.059,.052,m.brass)
        a.box(x,-.188,.081,w,.111,.127,m.bronze,cut=.011)


def valance(m):
    # A pair of hanging rails, with folded fabric panels suspended by
    # brass tabs. Return faces make the cloth legible from inside too.
    m.box(.0,-.461,3.006,3.063,.078,.071,m.wood,cut=.019)
    m.box(.0,-.501,3.016,3.066,.017,.016,m.brass)
    for side in (-1.,1.):
        m.beam((side*1.496,-.117,3.179),(side*1.496,-.487,3.006),.048,m.brass)
        m.box(1.496*side,-.459,3.006,.065,.113,.092,m.brass,cut=.024)
    for i in range(7):
        x=(i-3)*.404
        h=.422+.037*math.cos(i*1.47)
        shade=m.wine if i in (0,6) else m.fabric
        for side in (-1.,1.):
            m.box(x+side*.121,-.46,2.958,.036,.038,.069,m.brass)
        last=None
        for fall in (.0,.28,.68,.842,.884,.953,.978,1.):
            row=[]
            for j in range(13):
                u=j/12.-.5
                sag=.018*(1.-4.*u*u)+.019*u*math.sin(i)
                offset=(.006+.015*fall)*math.sin(u*math.tau*2.+i*.731)
                row.append((x+u*.388,-.464+offset,2.947-fall*(h+sag)))
            if last:
                mat=m.brass if fall in (.884,.978) else shade
                for j in range(12):
                    face=(last[j],row[j],row[j+1],last[j+1])
                    m.face(face,mat)
                    m.face(face[::-1],mat)
            last=row
        if i in (0,3,6):
            m.elevation(x,-.481,2.772).drum(.0,.0,.0,.073,.073,.043,m.bronze,16)
            badge(m,x,-.504,2.772,.134 if i==3 else .108)


def entry(m):
    signs(m)
    valance(m)
    # A recessed timber threshold with scraper bars and flush copper ends.
    m.box(.0,.008,.074,3.09,.391,.012,m.bronze)
    for i in range(7):
        m.box(.0,-.136+i*.043,.084,2.726,.021,.014,m.black)
    for side in (-1.,1.):
        x=1.187*side
        m.box(1.396*side,.0,.085,.046,.346,.012,m.brass)
        for j in range(8):
            m.box(x,.563+.514*j,.077,.059,.414,.011,m.brass)
            m.box(1.319*side,.57+.514*j,.075,.168,.472,.012,m.timber,cut=.011)
            m.box(1.319*side,.343+.514*j,.08,.172,.024,.01,m.bronze)
        m.box(.816*side,2.537,.083,.011,4.279,.005,m.brass)
        for j in range(9):
            q=m.moved(.922*side,.518+j*.488,.085,yaw=45.)
            q.box(.0,.0,.0,.081,.081,.004,m.brass)
            q.box(.0,.0,.003,.048,.048,.003,m.fabric)




def hanging(m):
    """Botanical study in the plaster bay between the boiler and tea store."""
    u=m.moved(-1.978,9.309,.0)
    u.box(.0,.04,.383,1.732,.128,.685,m.wood)
    u.box(.0,-.011,.702,1.747,.083,.069,m.bronze)
    q=u.elevation(.0,.0,1.714)
    q.box(.0,.0,.0,.911,1.621,.023,m.wine)
    q.box(.0,.0,.015,.781,1.48,.012,m.linen)
    u.beam((.0,-.031,2.883),(.0,.097,2.883),.037,m.brass,n=8)
    for side in (-1.,1.):
        u.beam((-.544,-.029,1.714+side*.808),(.544,-.029,1.714+side*.808),.069,m.wood,n=10)
        u.beam((.509*side,-.029,2.521),(.0,-.011,2.883),.013,m.bronze,n=6)
        q.box(side*.425,.0,.012,.019,1.575,.011,m.brass)
    # Ink and gold over linen. This is a pressed cutting, not a second
    # illuminated sign. Its edges stay dark in the corridor to the boiler.
    stem=((-0.178,-.633),(-.03,-.344),(-.075,-.146),(.0,.013),
          (.072,.287),(.044,.38),(.127,.571))
    for a,b in zip(stem,stem[1:]):
        q.beam((*a,.024),(*b,.024),.013,m.wood)
    for i,(j,a,h) in enumerate(((1,54.,.387),(1,-63.,.292),(2,78.,.237),
                                (3,-53.,.354),(3,37.,.347),(4,-73.,.233),(5,49.,.282))):
        leaf=q.moved(*stem[j],.027+i*.001,yaw=a)
        for side,colour in ((1.,m.fabric),(-1.,m.sage)):
            pts=((.0,.0,.0),(side*.051,.259*h,.0),(side*.067,.491*h,.0),
                 (side*.048,.728*h,.0),(.0,h,.0))
            leaf.face(pts if side>0. else pts[::-1],colour)
        leaf.box(.0,.443*h,.0,.007,.856*h,.007,m.brass)
    q.box(.21,-.578,.026,.155,.145,.014,m.wine)
    teaware.sprig(q.moved(.21,-.572,.036),.077)


def joinery(m):
    # Fitted to the drawer rails of the host. The gripped portion is
    # polished brighter than the oxidised finger plates on either side.
    for i in range(10):
        x=1.706+(i-4.5)*.547
        for j in range(5 if i in (0,1,8,9) else 1):
            q=m.elevation(x,8.672,.445+j*.507)
            q.box(.0,-.069,.0,.238,.074,.035,m.bronze,cut=.017)
            q.box(.0,-.068,.066,.128,.032,.015,m.brass,cut=.007)
            for side in (-1.,1.):
                q.drum(side*.101,-.067,.019,.012,.012,.009,m.brass,8)
            q.box(.0,.091,.017,.224,.073,.015,m.timber,cut=.006)
            q.box(.0,.091,.027,.206,.059,.009,m.linen)
            m.text(f"{5*i+5-j:02d}",x,8.636,.536+j*.507,.134,.038,m.wood)
    # Inlaid ridge line across the four front panels of the scale counter.
    # Carry the pattern across the stiles rather than stamping each panel.
    for i in range(4):
        x=1.721+(i-1.5)*1.158
        q=m.elevation(x,5.309,.531)
        q.rim(.0,.0,.0,1.061,.491,.025,.038,.027,m.wood,3)
        q.rim(.0,.0,.002,.943,.412,.007,.021,.012,m.brass)
        for side in (-1.,1.):
            for end in (-1.,1.):
                q.drum(.42*side,.174*end,.036,.017,.017,.014,m.bronze,10)
        for j in range(3):
            row=[]
            for k in range(19):
                dx=(k/18.-.5)*.762
                u=x+dx
                z=.055*math.sin(3.*u+j*1.17)+.027*math.cos(7.8*u+j*.88)
                row.append((dx,z+.058-j*.06))
            for (a,b),(c,d) in zip(row,row[1:]):
                z=.004+.002*j
                q.face(((a,b,z),(c,d,z),(c,d+.009,z),(a,b+.009,z)),
                       m.brass if j==0 else m.bronze)
        if i==2:
            q.drum(.062,.056,.003,.076,.076,.004,m.brass,24)
    # Protect the front edge at the two high-wear spots. The centre of
    # the work surface is intentionally open in front of the buyer.
    m.box(1.721,5.311,.995,4.807,.021,.061,m.wood)
    m.box(1.721,5.302,1.015,4.801,.014,.019,m.brass)
    for x in (-.537,3.975):
        m.box(x,5.309,.972,.261,.038,.091,m.bronze,cut=.014)
        for side in (-1.,1.):
            m.elevation(x+.094*side,5.285,.97).drum(.0,.0,.0,.012,.012,.014,m.brass,10)
    m.box(1.72,5.386,1.029,4.817,.012,.004,m.bronze)
    m.box(1.72,5.415,1.029,4.817,.006,.004,m.brass)
    # The folded sample tags and tipped pencils rest on a shallow desk pad.
    base=1.0285
    pad=m.moved(.996,5.753,base,yaw=-5.)
    pad.box(.0,.0,.004,.57,.497,.008,m.woodgrain,cut=.021)
    pad.rim(.0,.0,.008,.531,.457,.006,.021,.002,m.brass)
    for i in range(4):
        q=pad.moved(.013,-.086,.009+i*.012,yaw=-18.+i*6.)
        q.box(.0,.0,.005,.247,.133,.01,m.linen,cut=.011)
        q.box(-.077,.0,.006,.05,.136,.012,m.wine)
        if i==3:
            q.label("LOT 17",.026,.019,.012,.118,.022,m.wood)
            for j in range(2):
                q.box(.013,-.014-j*.021,.012,.089+j*.043,.006,.003,m.wood)
    cup=pad.moved(-.134,.104,.008)
    teaware.turn(cup,((.0,.049),(.111,.059),(.123,.061,m.brass),(.151,.061),
                       (.151,.052),(.053,.045)),m.cobalt,18)
    for j in range(5):
        x,y=.062*math.cos(j),.055*math.sin(j)
        cup.beam((x*.16,y*.16,.042),(x,y,.207+.014*j),.012,m.timber if j<3 else m.wine,n=6)

