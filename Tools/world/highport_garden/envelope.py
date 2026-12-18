"""A sixteen-lobe gas-tight conservatory and the basalt rim beneath it.

The bell and the promenade use the same chord, so every translucent roof
panel meets a pressure rib. The floating horticulture lamps at the crown
are a separate rotating assembly under the sealed oculus.
"""
from __future__ import annotations

import math
from . import plan as a
from .motifs import brace,guard,plaque,sprig
from ...sites.city_gen_v2.waterfront_mesh import oval


def chord(p,k,offset=0.,z=.0):
    return p.moved(yaw=k*360./a.N).moved(y=a.WALL+offset,z=z)


def masonry(p,z,h,add,mat,solid=False):
    # Perimeter plates use the same radial seam as the glazing, even in collision.
    points=lambda r,h:oval(.0,.0,h,r,r,a.N,math.pi/a.N)
    p.loft([points(a.R+add,z-h),points(a.R+add,z)],mat,solid)


def floor(p):
    # Load-bearing lower skin. Deep water ballast tanks are visible in orbit.
    masonry(p,.0,.54,.032,p.graphite,True)
    masonry(p,-.49,.94,-.096,p.slate)
    masonry(p,-1.41,.51,-.276,p.cobalt)
    masonry(p,-1.892,.436,-1.28,p.tire)
    masonry(p,-2.314,.632,-3.13,p.slate)
    p.drum(.0,.0,-3.136,7.931,7.931,.671,p.hull,32)
    p.ring(.0,.0,-3.517,7.31,7.31,.432,.194,p.brass,32)
    p.drum(.0,.0,-3.559,5.831,5.831,.414,p.graphite,24)
    p.ring(.0,.0,-3.759,5.627,5.627,.057,.069,p.cyan,24)
    for i in range(12):
        q=p.moved(yaw=i*30.)
        q.box(.0,3.97,-3.79,1.677,2.445,.166,p.slate,cut=.157)
        q.box(.0,3.97,-3.884,1.391,2.202,.118,p.trim,cut=.113)
        for k in range(4):
            q.box(.0,4.577-k*.324,-3.96,.974,.139,.128,p.black)
    # The walking surface is a flat continuous disk. Slender inset tilework
    # and labels remain purely visual and never enter the collision proxy.
    masonry(p,.009,.019,-.02,p.stone)
    for i in range(a.N):
        q=p.moved(yaw=i*360./a.N)
        q.box(.0,9.98,.015,.067,10.565,.014,p.bronze)
        for k in (-.101,.101):
            q.box(k,9.98,.014,.022,10.56,.014,p.slate)
        for j in range(2,7):
            s=j*2.279
            q.box(.0,s,.021,.281,.282,.012,p.brass,cut=.131)
            q.box(.0,s,.029,.162,.16,.014,p.graphite,cut=.077)
    for r in (4.67,5.447,7.12,9.438,11.7,13.37,14.897):
        p.ring(.0,.0,.022,r,r,.064,.021,p.bronze if r!=4.67 else p.amber,96)
        p.ring(.0,.0,.022,r-.114,r-.114,.027,.021,p.slate,96)
    for i in range(a.N):
        q=chord(p,i)
        # Outer plating and a lower cable trough. Two fins at each radial seam.
        q.box(.0,.088,-.709,a.HALF*2+.034,.31,1.296,p.hull,cut=.09)
        q.box(.0,.284,-.686,a.HALF*2-.388,.164,.766,p.steel,cut=.067)
        q.box(.0,.394,-.693,4.731,.108,.352,p.tire)
        q.box(.0,.462,-.693,4.571,.092,.058,p.cyan if i%4 else p.amber)
        q.box(.0,-.247,-1.846,4.147,.831,.327,p.bronze,cut=.273)
        for s in (-1,1):
            x=s*(a.HALF-.27)
            q.beam((x,.103,.35),(x,-1.78,-2.252),.418,p.slate,.636)
            q.beam((x,-1.78,-2.249),(x*.607,-7.558,-3.217),.427,p.trim,.423)
            q.beam((x,-1.78,-2.479),(x*.607,-7.297,-3.462),.097,p.brass,n=6)
            q.box(s*2.658,.331,-.672,.126,.117,.811,p.orange)
        if i==0:
            continue
        # Alternating clear view and window seats at the lower gallery.
        q.box(.0,.0,.313,2*a.HALF+.067,.245,.626,p.slate,True)
        q.box(.0,-.125,.322,2*a.HALF+.01,.168,.497,p.wood)
        q.box(.0,-.112,.64,2*a.HALF,.468,.098,p.timber,True,cut=.062)
        q.box(.0,-.178,.127,2*a.HALF,.193,.081,p.graphite)
        q.box(.0,-.227,.165,2*a.HALF,.032,.025,p.warm)
        q.window(.0,.0,4.017,2*a.HALF+.061,6.961)
        q.box(.0,.0,3.921,.082,.183,6.642,p.steel)
        q.box(.0,-.017,3.554,2*a.HALF,.184,.157,p.bronze)
        q.box(.0,.052,3.631,2*a.HALF,.221,.033,p.steel)
        q.box(.0,-.211,1.212,2*a.HALF,.073,.054,p.brass)
        q.box(.0,.0,7.157,2*a.HALF+.053,.281,.742,p.hull,True)
        q.box(.0,-.163,7.121,2*a.HALF-.214,.272,.351,p.bronze)
        q.box(.0,-.266,7.042,2*a.HALF-.366,.112,.063,p.warm)
        if i in (1,4,8,11,14):
            sign=q.moved(y=.164,z=3.533,yaw=180.)
            plaque(sign,"H I G H P O R T",3.87,.677,p.cobalt,True)
    # Frame uprights sit on the seams, including beside the throat.
    for i in range(a.N):
        q=p.moved(yaw=(i+.5)*360./a.N).moved(y=a.R)
        q.box(.0,.0,3.71,.421,.483,7.55,p.graphite,True,cut=.076)
        q.box(.0,-.244,3.537,.234,.17,6.943,p.brass)
        q.box(.0,-.327,3.311,.082,.045,5.831,p.wood)
        q.box(.0,-.328,2.293,.031,.053,3.224,p.warm)
        q.box(.0,.296,3.536,.336,.276,7.331,p.hull,cut=.05)
        q.box(.0,.463,3.559,.087,.092,6.832,p.cobalt)
        for s in (-1.,1.):
            q.beam((s*.106,-.079,5.471),(s*1.923,-.511,7.211),.144,p.trim)
            q.beam((s*.092,-.241,5.473),(s*1.576,-.528,7.204),.061,p.brass)
        for h in (1.072,3.568,6.919):
            q.box(.0,.012,h,.537,.961,.281,p.slate,cut=.112)
            q.box(.0,.022,h,.581,.972,.044,p.brass,cut=.12)
        # Radial service booms outside the main panes. Leave the entrance clear.
        if i not in (0,a.N-1) and i%2:
            q.beam((.0,.0,-1.638),(.0,2.003,.384),.583,p.steel,.746)
            q.beam((.0,1.848,.324),(.0,.361,6.267),.471,p.slate,.618)
            q.beam((.0,1.886,.374),(.0,.471,4.75),.266,p.cobalt)
            q.box(.0,1.731,.384,.752,.836,.822,p.hull,cut=.093)
            q.box(.0,2.076,.415,.264,.193,.364,p.orange)


def point(t,u,pad=.0):
    r=(a.R+pad)*math.cos(t)
    return math.sin(u)*r,math.cos(u)*r,a.LINTEL+(a.CAP-a.LINTEL+pad)*math.sin(t)


def canopy(p):
    """Envelope of 112 panes. Every clear facet has a matching physical face."""
    angles=(.0,.197,.408,.605,.791,.981,1.153,1.358)
    for i in range(a.N):
        u=(i-.5)*math.tau/a.N
        v=(i+.5)*math.tau/a.N
        q=chord(p,i,z=a.LINTEL)
        q.box(.0,.0,.0,a.HALF*2+.133,.821,.488,p.graphite,True,cut=.103)
        q.box(.0,.389,.046,a.HALF*2+.123,.416,.311,p.hull)
        q.box(.0,.61,.06,a.HALF*2+.225,.114,.046,p.cyan)
        for k,(t,b) in enumerate(zip(angles,angles[1:])):
            shape=[point(t,u),point(b,u),point(b,v),point(t,v)]
            p.face(shape,p.glass,True)
            p.face(shape[::-1],-1,True)
            a0,a1=shape[:2]
            mid0,mid1=(point(w,(u+v)*.5) for w in (t,b))
            p.beam(a0,a1,.312,p.hull,.409)
            p.beam(point(t,u,-.236),point(b,u,-.236),.197,p.graphite,.182)
            p.beam(point(t,u,-.336),point(b,u,-.336),.085,p.brass)
            p.beam(point(t,u,.173),point(b,u,.173),.114,p.cobalt)
            p.beam(point(b,u),point(b,v),.131,p.bronze,.221)
            p.beam(point(b,u,-.115),point(b,v,-.115),.047,p.brass)
            if k<5:
                # Follow the actual chord, not the circumcircle.
                mix=lambda t:tuple((x+y)*.5 for x,y in zip(point(t,u),point(t,v)))
                p.beam(mix(t),mix(b),.079,p.steel)
            if (i+k)%8==0:
                p.beam(point(t,u,-.352),point(b,u,-.352),.047,p.warm)
            # A sunshade encloses each alternate long rib. The inset carbon
            # tiles are staggered vanes, never a continuous opaque roof.
            if i%2==0 and k<6:
                mid=(angles[k]*.924+angles[k+1]*.076,angles[k]*.08+angles[k+1]*.92)
                left=u-.037-.043*math.sin(math.pi*k/6)
                right=u+.037+.043*math.sin(math.pi*k/6)
                def fin(h):
                    return [point(mid[0],left,h),point(mid[1],left,h),point(mid[1],right,h),point(mid[0],right,h)]
                p.loft([fin(.239),fin(.384)],p.hull)
                p.beam(point(mid[0],u,.399),point(mid[1],u,.399),.25,p.cobalt,.098)
                p.beam(point(mid[0],left,.365),point(mid[1],left,.365),.057,p.steel)
                if k==3:
                    p.beam(point(mid[0],u,.456),point(mid[1],u,.456),.117,p.amber)
    z=point(angles[-1],.0)[2]
    r=point(angles[-1],.0)[1]
    p.ring(.0,.0,z,r+.231,r+.231,.511,.519,p.hull,32,True)
    p.ring(.0,.0,z+.198,r+.256,r+.256,.213,.112,p.cobalt,32)
    p.ring(.0,.0,z-.233,r+.189,r+.189,.278,.169,p.brass,32)
    p.drum(.0,.0,z,r-.218,r-.218,.059,-1,32,True)
    p.face(oval(.0,.0,z,r-.201,r-.201,32),p.glass)
    for i in range(8):
        q=p.moved(z=z,yaw=45.*i)
        q.beam((.0,.0,.607),(.0,r,.0),.146,p.steel,.187)
        q.beam((.0,.0,-.148),(.0,r,-.122),.084,p.bronze)
        q.box(.0,r,.247,.606,.637,.226,p.trim,cut=.136)
        q.box(.0,r,.389,.493,.53,.071,p.white if i%4 else p.cyan,cut=.089)
    p.drum(.0,.0,z+.111,.536,.536,1.134,p.hull,24)
    p.drum(.0,.0,z+.773,.403,.403,.26,p.slate,24)
    p.drum(.0,.0,z+1.194,.144,.144,.637,p.brass,12)
    p.drum(.0,.0,z+1.512,.167,.167,.172,p.beacon,12)
    p.drum(.0,.0,z-.904,.198,.198,.968,p.steel,12)


def sun(p):
    # Children of a single movable rotor. Upper translucent dome is stationary.
    p.drum(.0,.0,.0,.426,.426,.487,p.bronze,16)
    p.drum(.0,.0,-.232,.282,.282,.314,p.warm,16)
    for r in (.697,2.767,4.136):
        p.ring(.0,.0,.0,r,r,.11,.112,p.brass,48)
    for j in range(12):
        q=p.moved(yaw=j*30.)
        q.beam((.0,.0,.0),(.0,4.121,.0),.081,p.bronze,.096)
        q.beam((.0,2.787,.0),(.0,3.934,-.613),.086,p.brass)
        if j%2==0:
            q.drum(.0,3.928,-.412,.089,.089,.708,p.steel,10)
            q.drum(.0,3.928,-.736,.412,.412,.197,p.bronze,16)
            q.drum(.0,3.928,-.829,.387,.387,.109,p.warm if j!=0 else p.cyan,16)
        q=q.moved(yaw=15.)
        # Copper light baffles cut to the plan of a leaf.
        leaf=[(-.736,2.376,-.178),(-.629,1.631,-.181),(.0,.437,-.244),
              (.645,1.723,-.178),(.769,2.419,-.173),(.0,3.87,-.311)]
        q.loft([leaf,[(x,y,z+.061) for x,y,z in leaf]],p.brass if j%3 else p.steel)
        q.beam((.0,.557,-.293),(.0,3.75,-.358),.067,p.cyan if j==0 else p.warm)

