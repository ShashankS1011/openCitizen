"""Small goods between the original pots at the six market bays.

The existing shelf front sits 9.64 m out from the hall centre. Its backing
starts at 9.81 m. New pieces stay within this 17 cm recess and in the open
gaps midway between the measured pottery centres on all three shelves.
"""

from __future__ import annotations


def goods(p,kind,variation,fill,foil):
    h=.194+.058*(variation%4)
    if kind==0:
        # Stacks of folded paper and dyed cloth tied down with brass clasps.
        for i in range(3+variation%2):
            p.moved(yaw=((variation+i)%3-1)*4.).box(.0,.0,.036+i*.074,.271,.118,.074,
                (fill,p.linen,p.red,foil)[i],cut=.017)
        p.box(-.058,-.069,.107,.033,.019,.209,foil)
    elif kind==1:
        # Pair of lacquered dispensers.
        for i in (-1.,1.):
            q=p.moved(.076*i)
            length=h*(1. if i>0. else .69)
            q.drum(.0,.0,length*.5,.063,.063,length,fill if i>0. else p.linen,8)
            q.drum(.0,.0,length-.041,.066,.066,.044,foil,8)
            q.drum(.0,.0,length+.029,.041,.041,.058,p.graphite,8)
    elif kind==2:
        # Small living herbs, deliberately asymmetric.
        p.box(.0,.0,.063,.239,.124,.126,fill,cut=.031)
        for j in range(4):
            x=(j-1.5)*.056
            p.beam((x*.39,.0,.103),(1.37*x,.0,h+.048*(j%2)),.044,p.leaf,depth=.035)
    else:
        # High-shouldered seasonal tins. Front window and stamped base.
        p.box(.0,.0,.5*h,.243,.13,h,fill,cut=.033)
        p.box(.0,-.069,.51*h,.176,.013,.42*h,foil)
        p.box(.0,-.077,.51*h,.121,.009,.23*h,p.linen)
        p.box(.0,.0,h+.012,.209,.135,.024,p.brass,cut=.025)


def stall(q,style,index,fill,foil):
    """Local -Y faces the public walk. All dimensions match the original fixtures."""
    # A scalloped cloth binding and a cast apron on the existing counter.
    q.box(.0,8.187,.523,3.542,.071,.569,panel(q,style),cut=.025)
    q.box(.0,8.142,.238,3.571,.039,.033,foil)
    q.box(.0,8.149,.797,3.569,.041,.026,foil)
    for k in range(4):
        b=q.moved((k-1.5)*.873)
        b.box(.0,8.132,.523,.813,.039,.474,fill,cut=.017)
        b.box(.0,8.107,.507,.669,.018,.334,panel(q,style))
        b.box(.0,8.093,.674,.624,.017,.016,foil)
        b.box(.0,8.092,.608,.138,.018,.066,q.bronze)
        b.box(.0,8.065,.589,.164,.052,.038,foil,cut=.012)
        b.box(.0,7.637,2.474,.736,.048,.079,fill,cut=.022)
        for sign in (-1.,1.):
            b.box(sign*.349,7.63,2.513,.021,.048,.129,foil)
    q.box(.0,7.635,2.614,4.19,.034,.018,foil)
    for row in range(3):
        z=.98+row*.60
        q.box(.0,9.629,z-.027,3.645,.034,.042,foil)
        for j,x in enumerate((-1.1,-.5,.10,.70)):
            # Sparse gaps are as significant as the coloured stock.
            v=style*5+index*7+row*3+j
            if v%4==0:
                continue
            goods(q.moved(x,9.727,z),(style+index+row+j*3)%4,
                  v,(fill,q.timber,q.bronze,q.cobalt,q.fabric)[v%5],foil)


def panel(p,style):
    return (p.timber,p.slate,p.wood,p.darkport)[style]
