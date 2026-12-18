"""Open electric utility tugs used by the harbour and civic grounds crews."""
from __future__ import annotations

import math

if __package__:
    from .wayfinding import lettering
else:
    from wayfinding import lettering


def tug(m,service=False):
    # Local +X is forward. Tyre radius and axle height agree exactly.
    paint = m.orange if service else m.teal
    m.box(0.,0.,.49,4.44,1.63,.41,m.dark,True,.31,3)
    m.box(0.,0.,.71,4.49,1.83,.294,paint,True,.361,3)
    m.box(.16,0.,.89,3.88,1.68,.178,m.titanium,True,.24,2)
    for side in (-1.,1.):
        m.box(.17,side*.99,.483,1.84,.41,.108,m.steel,True,.088)
        m.box(.16,side*1.18,.519,1.63,.049,.032,m.gold)
        m.box(-1.493,side*.889,.858,1.25,.13,.124,m.slate)
        for x in (-1.526,1.447):
            def disk(u,v,r,mat,n=16):
                m.beam((x,side*u,.387),(x,side*v,.387),2*r,mat,n=n)
            disk(.714,1.118,.387,m.dark,20)
            disk(1.116,1.144,.342,m.steel,20)
            disk(1.144,1.151,.255,m.titanium,16)
            disk(1.15,1.164,.207,m.slate,12)
            disk(1.164,1.191,.091,paint,10)
            for j in range(6):
                a = math.tau*j/6
                m.beam((x,side*1.171,.387),
                       (x+.254*math.cos(a),side*1.171,.387+.254*math.sin(a)),.044,m.titanium)
            m.box(x,side*.986,.858,1.099,.441,.148,paint,True,.081,2)
            m.box(x-.428,side*1.08,.742,.17,.192,.23,m.slate,True,.054)
        m.box(.06,side*.439,1.137,.629,.692,.33,m.slate,True,.13,2)
        m.box(-.228,side*.439,1.502,.146,.696,.831,m.slate,True,.071)
        m.box(-.23,side*.439,1.924,.167,.52,.25,m.wood,True,.081)
        m.box(-.419,side*.439,1.391,.186,.474,.914,m.titanium,True,.09)
        m.beam((-.567,side*.752,.73),(-.645,side*.731,2.601),.107,m.steel,solid=True,n=8)
        m.beam((1.489,side*.812,.884),(.963,side*.744,2.63),.123,m.steel,solid=True,n=8)
        m.box(1.63,side*.81,1.25,.416,.126,.296,m.slate,cut=.063)
        m.box(1.773,side*.81,1.31,.118,.141,.066,m.amber)
        m.box(-1.37,side*.802,1.19,1.512,.13,.48,paint,True,.062)
        m.box(-1.374,side*.878,1.19,1.141,.041,.318,m.slate)
        lettering(m.mesh,lambda u,v:m.pt(-1.374-side*u,side*.917,1.19+v),
                  "PIER" if service else "CIVIC",.956,.201,m.ivory)
    # Dashboard, open canopy, wing mirrors and driver controls.
    m.box(.151,0.,2.622,2.173,1.978,.173,m.pearl,True,.216,3)
    m.box(.151,0.,2.74,2.019,1.84,.097,paint,cut=.184,segments=2)
    m.box(.12,0.,2.79,1.426,1.376,.048,m.ink,cut=.104)
    m.box(.842,0.,2.856,.169,1.012,.098,m.slate)
    m.box(.842,0.,2.97,.193,.851,.139,m.amber,cut=.063)
    m.box(1.41,0.,1.157,1.375,1.62,.498,paint,True,.211,2)
    m.box(1.79,0.,1.386,.521,1.489,.142,m.titanium,cut=.126)
    m.box(.668,0.,1.409,.205,1.401,.287,m.dark,cut=.089)
    m.box(.561,0.,1.413,.031,.549,.163,m.cyan)
    for s in (-1.,1.):
        m.beam((1.156,s*.78,1.586),(1.09,s*1.089,1.771),.061,m.titanium)
        m.box(1.088,s*1.11,1.817,.107,.23,.238,m.steel,cut=.046)
        m.box(2.124,s*.522,1.127,.096,.312,.16,m.amber,cut=.041)
        m.box(-2.189,s*.526,.817,.106,.326,.138,m.beacon,cut=.042)
    for k in range(5):
        m.box(2.13,0.,.955+k*.071,.112,.669,.036,m.steel)
    m.box(-1.376,0.,1.126,1.178,1.366,.41,m.slate,True,.077)
    for i in range(3):
        a = -1.797+i*.428
        m.box(a,0.,1.567,.375,1.322,.511,m.wood if i==1 else m.steel,True,.074,2)
        for s in (-1.,1.):
            m.box(a,s*.489,1.842,.388,.073,.091,m.gold)
