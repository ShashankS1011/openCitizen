"""The lantern is the visual landmark shared by the ferry and the skyway."""
from __future__ import annotations

from ..waterfront_mesh import oval
from .hall import ROOF
from .motifs import navigation
from .plan import X


def roof(p):
    # A three-tier coping shadows the windows of the upper bar.
    q=p.moved(X,-6.,ROOF)
    q.box(.0,.0,.0,24.211,36.162,.431,p.hull,True)
    q.taper(.0,.0,.187,27.653,39.548,1.747,[(.0,.719),(.306,.01),(.948,.01),(1.134,.366)],p.slate,True,3)
    q.rim(.0,.0,.735,27.751,39.659,.309,1.763,.117,p.brass,4)
    q.rim(.0,.0,.982,27.792,39.688,.382,1.831,.118,p.white,4)
    q.rim(.0,.0,1.293,26.497,38.398,.461,2.23,.337,p.bronze,4)
    for i in (-1.,1.):
        for j in (-1.,1.):
            x=i*10.532
            y=j*16.533
            q.drum(x,y,1.529,1.912,1.912,.822,p.graphite,16)
            q.drum(x,y,2.046,1.463,1.463,.29,p.steel,16)
            q.drum(x,y,2.296,1.146,1.146,.383,p.cobalt,16)
            q.drum(x,y,6.817,.112,.112,8.883,p.slate,12)
            for h in (3.283,7.827,10.89):
                q.drum(x,y,h,.214,.214,.238,p.brass,12)
            q.drum(x,y,11.418,.171,.171,.516,p.beacon,12)
            q.drum(x,y,11.706,.231,.231,.091,p.steel,12)
            q.beam((x,y,7.739),(x-i*4.,y,1.504),.049,p.graphite,n=6)
            q.beam((x,y,7.739),(x,y-j*4.1,1.504),.049,p.graphite,n=6)
            for k in range(6):
                q.box(i*9.187,j*(2.087+k*1.772),1.801,3.071,1.66,1.017,p.armour,cut=.26)
                q.box(i*9.187,j*(2.087+k*1.772),2.34,2.67,1.46,.151,p.graphite,cut=.123)
                for n in range(6):
                    q.box(i*9.187,j*(1.539+k*1.772+n*.223),2.431,2.652,.112,.097,p.steel,cut=.036)
    for side in (-1.,1.):
        for i in range(11):
            x=(i-5)*1.212
            q.beam((x,side*13.47,1.405),(x,side*17.904,2.753),1.146,p.indigo,.196)
            q.box(x,side*17.674,1.976,.133,.346,1.529,p.steel)
            q.beam((x-.571,side*13.47,1.483),(x-.571,side*17.904,2.84),.08,p.bronze,.078)
    # Octagonal observation lantern. A two-layer barrel rather than a
    # solid emissive volume leaves an open ribbed silhouette seen at sea.
    q.drum(.0,.0,1.962,7.467,7.467,1.319,p.graphite,24,True)
    q.drum(.0,.0,2.727,7.812,7.812,.287,p.bronze,24)
    q.drum(.0,.0,3.023,7.386,7.386,.306,p.steel,24)
    q.loft([oval(.0,.0,z,r,r,24) for z,r in ((3.094,6.851),(4.193,6.574),(6.447,5.973),
            (6.711,6.281),(8.883,6.121))],p.cobalt,True)
    q.ring(.0,.0,7.263,6.418,6.418,.671,.142,p.warm,32)
    q.ring(.0,.0,8.709,6.567,6.567,.811,.479,p.steel,32)
    for i in range(24):
        t=q.moved(yaw=15.*i)
        t.beam((.0,-6.876,3.116),(.0,-6.134,7.817),.267,p.bronze,.305)
        if i%3==0:
            navigation(t.moved(y=-6.719,z=5.258),"CQ",1.231)
        t.beam((.0,-5.939,8.822),(.0,-4.812,15.346),.236,p.hull,.346)
        t.beam((.0,-5.764,8.82),(.0,-4.61,15.346),.208,p.brass)
        t.beam((.0,-5.933,8.887),(1.234,-4.701,12.813),.082,p.bronze)
        if i%3==0:
            t.beam((.0,-5.371,15.239),(.0,-1.083,21.913),.339,p.steel)
            t.beam((.0,-5.306,15.391),(.0,-1.05,22.119),.068,p.warm)
    q.drum(.0,.0,11.99,2.01,2.01,6.281,p.slate,24)
    for j in range(6):
        q.drum(.0,.0,9.671+j*.882,2.81,2.81,.534,p.warm,24)
        q.drum(.0,.0,9.25+j*.882,3.447,3.447,.184,p.brass,24)
    q.drum(.0,.0,15.367,5.589,5.589,.576,p.slate,24)
    q.drum(.0,.0,15.677,5.615,5.615,.122,p.cyan,24)
    q.loft([oval(.0,.0,z,r,r,24) for z,r in ((15.805,4.944),(16.197,4.761),(18.971,2.454),
            (21.897,1.),(22.283,.767))],p.cobalt,True)
    q.drum(.0,.0,22.347,1.441,1.441,.485,p.steel,24)
    q.drum(.0,.0,22.947,1.087,1.087,.937,p.amber,24)
    q.drum(.0,.0,23.472,1.259,1.259,.186,p.graphite,24)
    q.drum(.0,.0,25.618,.18,.18,4.311,p.steel,16)
    q.drum(.0,.0,28.03,.244,.244,.531,p.beacon,12)

