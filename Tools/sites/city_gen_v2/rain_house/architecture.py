"""Two opposing parcels joined by a lantern gallery and open terrace.

The only grade change across the lane is 10 cm, at the original
upstreet doorway. Circulation through both stairs stays inside the shell
over the wash house. Both ends remain accessible without a key.
"""
from __future__ import annotations

import math

from . import plan as a
from .craft import (arrow, block, courses, grille, lantern, portal, prism, quatrefoil, rug,
                    sign, tile_band)


def register(p):
    """Opening in the back of the upstairs exchange."""
    wall=p.moved(-1.995,2.01)
    portal(wall,4.012,3.601,2.22,.668,2.277,.461,offset=.27)
    sign(p,a.GATE,1.666,3.242,1.75,.351,"WATER CLOCK",p.lit,p.cobalt)
    q=wall.moved(yaw=180.)
    sign(q,-.27,-.332,3.24,1.89,.346,"MARKET",p.lit,p.indigo)
    # Turn up the edge of the lead flashing against the original parapet.
    block(p,-3.649,1.767,-.139,-.034,2.295,.079,p.stone,True)
    tile_band(p,-1.72,1.756,.028,2.03,.088,p.cobalt,p.lit,23)
    p.box(-1.72,2.206,.095,2.08,.092,.02,p.brass)
    for x in (-3.504,-.145):
        for k in range(2):
            p.box(x,1.732,1.72-.836*k,.15,.16,.22,p.hull,cut=.018)
        p.box(x,1.785,1.313,.094,.121,2.578,p.timber,cut=.022)
    rug(p,-1.996,-.012,.004,2.047,3.218)
    block(p,-3.826,-1.861,3.263,3.819,1.839,3.551,p.adobe,True)
    # Hanging tablet and angled fin both face the public walk.
    for x in (-2.604,-1.391):
        p.beam((x,-2.08,3.72),(x,-2.769,3.72),.069,p.woodgrain,.086)
        p.beam((x,-2.732,3.72),(x,-2.732,3.49),.022,p.brass,n=7)
    sign(p,-1.991,-2.732,3.484,2.893,.486,"RAIN HOUSE",p.warm,p.cobalt,"WATER GUILD")
    sign(p.moved(-.064,-2.829,2.935,yaw=-90.),.0,.0,.0,1.221,.471,"GUILD",p.lit,p.cobalt)
    sign(p.moved(-.064,-2.829,2.935,yaw=90.),.0,-.02,.0,1.221,.471,"GUILD",p.lit,p.cobalt)
    p.beam((-.067,-2.131,3.217),(-.067,-3.552,3.217),.067,p.timber)
    p.beam((-.067,-2.122,3.512),(-.067,-2.888,3.216),.048,p.brass)
    lantern(p,1.303,-2.654,2.527,.218,.523,stem=.574)
    p.box(1.303,-2.391,3.339,.102,.689,.087,p.woodgrain)
    for x in (.638,3.254):
        courses(p,x,-2.202,.044,.458,.707,round(x*35.))
        tile_band(p,x,-2.261,.764,.434,.132,p.cobalt,p.stone,3)


def ink(p):
    """Door between the bell room and the pigment workshop."""
    q=p.moved(-1.291,14.35,a.UPPER)
    portal(q,4.,3.6,1.947,.741,2.15,.476,offset=-.255,tile=p.fabric)
    sign(q,-.255,-.346,3.167,1.957,.42,"DYE LOFT",p.lit,p.fabric)
    sign(q.moved(yaw=180.),.255,-.337,3.168,2.489,.412,"CLOCK   AND   BRIDGE",p.lit,p.cobalt)


def clock(p):
    """West entrance to the wind clock, still under the original dome."""
    wall=p.moved(-1.291,10.349,a.UPPER)
    portal(wall,4.,3.603,2.097,.712,2.191,.449,offset=a.GATE+1.291)
    sign(wall,-.429,-.317,3.219,2.084,.402,"BELL   ROOM")
    sign(wall.moved(yaw=180.),.429,-.317,3.22,2.65,.402,"UPPER   MARKET")
    # The legacy dome only spans the central masonry. Add the missing
    # soffit above the ribs but keep the high central vault open.
    block(p,-3.483,10.188,3.418,-1.013,14.463,a.SKY,p.adobe,True)
    block(p,2.386,10.188,3.418,4.718,14.463,a.SKY,p.adobe,True)
    block(p,-1.013,10.188,3.418,2.386,10.831,a.SKY,p.adobe,True)
    block(p,-1.013,13.915,3.418,2.386,14.463,a.SKY,p.adobe,True)
    for y in (10.882,13.849):
        p.box(.652,y,3.366,7.763,.217,.249,p.woodgrain,cut=.037)
        for i in range(9):
            p.box(-2.526+i*.781,y,3.32,.201,.26,.249,p.bronze)
    for x in (-1.086,2.469):
        p.box(x,12.35,3.43,.22,2.833,.207,p.woodgrain)
    # Cove between the dial wall and the original window.
    block(p,-3.319,10.351,-.171,4.706,14.351,a.UPPER,p.stone,True)
    for y in (10.78,14.03):
        p.box(.61,y,.111,7.186,.069,.022,p.hull)
    for x in (-2.874,4.203):
        p.box(x,12.44,.11,.09,3.266,.02,p.hull)


def span(p):
    """Three cross-vaults over an uninterrupted 3.27 metre service lane."""
    cx=a.GATE
    block(p,-3.434,2.247,-.142,-.012,10.358,a.UPPER,p.stone,True)
    block(p,-3.548,2.061,3.411,.098,10.415,a.SKY,p.adobe,True)
    for y in (2.432,4.917,7.397,9.943):
        # Cross ties bear on carved corbels under the main timbers.
        p.box(cx,y,3.237,3.316,.167,.278,p.woodgrain,True)
        p.box(cx,y,-.358,4.761,.217,.248,p.woodgrain)
        for side in (-1.,1.):
            x=cx+side*1.408
            p.beam((x,y,2.586),(x-side*.516,y,3.129),.156,p.woodgrain,.178)
            p.box(x,y,2.638,.162,.212,.339,p.timber,cut=.024)
            p.box(x,y,-.219,.284,.393,.234,p.timber)
    for side in (-1.,1.):
        x=cx+side*1.566
        q=p.moved(x,6.211,a.UPPER,90.*side)
        q.box(.0,.0,.329,7.958,.263,.659,p.hull,True)
        q.box(.0,.004,.674,8.103,.366,.118,p.sand,True,cut=.033)
        q.box(.0,.01,-.296,8.723,.242,.287,p.woodgrain,True)
        for j in (-1,0,1):
            u=q.moved(j*2.628,.0,.704)
            portal(u,2.628,2.618,2.007,.499,1.613,.235,tile=p.cobalt,ornate=False)
            u.window(.0,.0,.984,2.115,2.083)
            for k in (-1.,1.):
                # Broken lower lattice leaves room to see both directions.
                u.box(k*.849,-.035,.93,.03,.064,1.819,p.bronze)
                u.box(k*.78,-.039,.256,.277,.061,.04,p.bronze)
            grille(u.moved(z=1.861),1.649,.356,7,1,p.timber)
            tile_band(q,j*2.628,-.144,.441,2.395,.236,p.blue,p.wall,11)
            tile_band(q.moved(yaw=180.),j*2.628,-.149,.447,2.413,.276,p.blue,p.wall,11)
        for i in range(19):
            u=(i-9)*.411
            q.box(u,-.121,3.277,.129,.453,.174,p.woodgrain)
    for i in range(13):
        p.box(cx,2.527+.605*i,3.392,2.922,.171,.112,p.timber)
    for i in (-1,0,1):
        lantern(p,cx,6.21+2.59*i,2.732,.173,.371,stem=.448)
    # Stitched, worn runner kept out of both door thresholds.
    rug(p,cx,6.195,.104,1.727,6.944,2)
    # A triangular patch taken for the weaver's toy sail.
    for side in (-1,1):
        p.moved(cx,3.693,.134,45.*side).box(.0,.0,.0,.317,.017,.007,p.indigo)
    prism(p,[(cx-.163,3.596),(cx+.167,3.593),(cx,3.829)],.139,.004,p.indigo)
    for j in range(7):
        p.box(cx+(j-3)*.044,3.61,.144,.011,.061,.006,p.wine)
    for x in (cx-1.16,cx+1.16):
        p.box(x,6.221,.105,.041,7.843,.01,p.bronze)
        for j in range(11):
            p.moved(x,2.634+j*.713,.113,45.).box(.0,.0,.0,.137,.137,.012,p.blue if j%3 else p.brass)
    # Paired springers brace the abutments. All lie over solid walls.
    for end in (0.,180.):
        q=p.moved(cx,2.21 if not end else 10.145,-.02,end)
        for s in (-1.,1.):
            q.beam((s*1.364,-.102,-1.267),(s*1.364,1.54,-.213),.213,p.timber,.197,True)
            q.box(s*1.364,.066,-1.149,.375,.316,.597,p.stone,True,.047)
            q.box(s*1.364,.128,-.923,.397,.416,.104,p.sand)
        tile_band(q.moved(yaw=180.),.0,-.032,-.844,2.291,.191,p.cobalt,p.wall,9)


def stair(p):
    """Shaft built into the east bay. Two turns and generous landings."""
    # East wall of the old clock room is now a passage.
    portal(p.moved(4.704,12.359,a.UPPER,90.),4.,3.607,2.063,.679,2.223,.353,tile=p.cobalt)
    # West edging of the open well and stair-to-terrace dividing wall.
    block(p,6.947,14.179,.069,12.633,14.461,a.SKY,p.adobe,True)
    # Terrace balusters face the inside of the staircase.
    block(p,4.671,10.19,-.153,12.72,14.367,a.UPPER,p.sand,True)
    block(p,4.671,14.367,-.153,a.START,18.394,a.UPPER,p.sand,True)
    block(p,4.626,14.349,3.423,12.745,18.467,a.SKY,p.adobe,True)
    block(p,4.464,10.416,3.427,a.START,14.349,a.SKY,p.hull,True)
    # Walled outer perimeter, with latticed slots.
    for q,length,panels in (
        (p.moved(9.702,10.255,a.UPPER),6.052,3),
        (p.moved(12.628,14.36,a.UPPER,90.),8.291,4),
        (p.moved(8.703,18.379,a.UPPER,180.),7.975,4)):
        q.box(.0,.0,.448,length,.292,.901,p.adobe,True)
        q.box(.0,.0,3.354,length,.293,.49,p.adobe,True)
        q.box(.0,.0,.96,length,.356,.18,p.sand,True)
        tile_band(q,.0,-.154,.552,length-.136,.188,p.cobalt,p.blue)
        for i in range(panels):
            w=length/panels
            u=q.moved(x=(i+.5-.5*panels)*w,z=1.046)
            portal(u,w,2.113,w-.575,.471,1.319,.281,tile=p.blue,ornate=False)
            grille(u.moved(z=.714),w-.568,1.439,5,4,solid=True)
            for s in (-1.,1.):
                u.box(s*(w*.5-.273),-.022,1.55,.075,.364,.393,p.woodgrain,cut=.033)
    for y in (a.LOW,a.HIGH):
        lo,hi,signum=a.track(y)
        middle=(lo+hi)*.5
        for i,(x,v,z) in enumerate(a.steps(y)):
            # Actual collision treads. No ramp over the steps.
            p.box(x,v,z-.107,a.GOING,a.HALF*2+.034,.214,p.hull,True)
            s=-1 if i%2==0 else 1
            p.box(x,v,z-.011,a.GOING-.029,1.512,.04,p.stone,cut=.008)
            p.box(x+s*(a.GOING*.5-.026),v,z-.018,.058,1.562,.051,p.bronze)
            if i%4<2:
                p.box(x+s*(a.GOING*.5-.014),v,z-.042,.033,.436,.02,p.lit)
            for end in (-1,1):
                p.box(x,v+end*.672,z+.008,.257,.046,.013,p.blue)
        block(p,a.TOP,y-1.709,middle-.226,12.522,y+1.709,middle,p.hull,True)
        for j in range(5):
            p.box(a.TOP+.207+j*.36,y,middle-.024,.337,3.212,.054,p.stone)
        # Enclose the space below the turn landing, with a store alcove
        # reached from the dye bath on the ground floor.
        x=(a.START+a.TOP)*.5
        for k in (0,1):
            v=y+signum*a.LANE*(1.-k*2.)
            foot=lo if not k else hi
            edge=v+signum*.781*(1.-k*2.)
            p.beam((a.START,v,foot-.163),(a.TOP,v,middle-.163),1.681,p.adobe,.196,True)
            for u in (edge,v-signum*.788*(1.-k*2.)):
                p.beam((a.START,u,foot+.942),(a.TOP,u,middle+.942),.091,p.woodgrain,n=8)
                p.beam((a.START,u,foot+.296),(a.TOP,u,middle+.296),.054,p.bronze,n=7)
                for i in range(6):
                    t=(i+.284)/5.551
                    xx=a.START+t*(a.TOP-a.START)
                    z=foot+(middle-foot)*t
                    p.box(xx,u,z+.452,.046,.049,.926,p.bronze,cut=.013)
                    p.box(xx,u,z+.779,.077,.077,.157,p.brass,cut=.021)
            # A solid outside stand-off prevents a fall through the rail.
            start,end=(a.START,foot),(a.TOP,middle)
            p.beam((start[0],edge,start[1]+.38),(end[0],edge,end[1]+.38),.091,-1,1.027,True)
        # Central stone spine, with alternating vents and painted rosettes.
        block(p,a.START,y-.079,lo-.057,a.TOP+.053,y+.079,hi+.83,p.adobe,True)
        p.box(x,y,hi+.876,a.TOP-a.START+.126,.231,.098,p.woodgrain,cut=.031)
        for i in range(6):
            q=p.moved(a.START+.308+i*.555,y-.112,hi+.017)
            for side in (0,180):
                u=q.moved(y=.224 if side else .0,yaw=side)
                u.elevation().box(.0,.0,.0,.357,.78,.069,p.sand,cut=.11)
                quatrefoil(u,.0,-.043,.0,.137,p.brass,p.blue)
        # Shelter the open-air return from the ornamental sill.
        if y==a.HIGH:
            for v in (y-1.721,y+1.721):
                block(p,a.START-.081,v-.085,hi-.016,12.696,v+.085,hi+.977,p.hull,True)
                p.box(9.957,v,hi+1.002,5.651,.241,.093,p.sand,True,.024)
            block(p,12.476,y-1.721,hi-.026,12.697,y+1.721,hi+1.,p.hull,True)
            block(p,a.START-.083,y-1.718,hi-.071,a.START+.091,y+.081,hi+1.,p.hull,True)
            for i in range(5):
                p.box(8.063+i*.963,y,.104+6.061,.148,4.399,.139,p.timber,cut=.017)
            for x in (7.816,10.51,11.946):
                for s in (-1.,1.):
                    p.box(x,y+1.711*s,5.423,.152,.177,1.63,p.woodgrain,True,cut=.018)
        else:
            # Wall below each rising tread, including the service plinth.
            block(p,a.TOP,y-1.683,lo-.037,12.552,y+1.679,middle-.16,p.sand,True)
            block(p,a.START,y-1.697,lo-.038,a.TOP,y-.001,lo+1.55,p.hull,True)
            for j in range(a.COUNT):
                z=lo+(middle-lo)*(j+1)/a.COUNT
                p.box(a.START+(j+.5)*a.GOING,y+a.LANE,.5*(z+lo)-.043,
                      a.GOING,.213,z-lo+.03,p.adobe,True)
        # The handrail ends at the turn rather than crossing the walking line.
        for k,sense in enumerate((signum,-signum)):
            q=p.moved(12.439,y+sense*.835,middle+1.211,-90.)
            tag=(("TEA","CLOCK") if y==a.HIGH else ("CLOCK","BASINS"))[k]
            q.box(.0,.043,.0,1.102,.087,.098,p.woodgrain)
            sign(q,.0,-.036,.0,1.207,.387,tag,p.lit,p.cobalt if y==a.HIGH else p.fabric)
            arrow(q,.0,-.037,-.382,0. if sense>0. else 180.,.21,p.brass)
        lantern(p,11.492,y,middle+2.627,.137,.343,stem=.656 if y==a.LOW else 1.499)


def wash(p):
    """South door, linen store and public fill station, at street level."""
    # Both bays have the exact datum of the earlier flush threshold.
    # Bed the flooring into the street edge for a tight meeting with
    # the relief cast into the original arch.
    z=a.STREET
    block(p,-3.296,10.341,z-.366,12.706,18.36,z,p.stone,True)
    block(p,5.514,18.36,z-.287,7.903,18.753,z,p.stone,True)
    p.box(6.704,18.55,z+.006,2.089,.085,.019,p.brass)
    for x in (-.974,1.432,3.841,6.248,8.752,11.131):
        end=18.292 if x<7. else 14.288
        p.box(x,(10.47+end)*.5,-.142,.147,end-10.47,.166,p.woodgrain)
        for v in (10.781,end-.279):
            p.box(x,v,-.301,.153,.505,.221,p.timber)
    # West store, basin arcade, passage to the working room.
    q=p.moved(2.601,14.004,z,90.)
    portal(q,7.89,3.234,2.218,.464,2.224,.275,offset=.924,frame=p.hull,tile=p.blue)
    block(p,2.609,14.186,z,4.371,14.396,-.112,p.adobe,True)
    block(p,6.613,14.186,z,12.544,14.396,-.086,p.adobe,True)
    block(p,4.371,14.186,-.971,6.613,14.396,-.086,p.timber,True)
    sign(p.moved(5.504,14.437,-.574,180.),.0,-.025,.0,1.932,.398,"BASINS",p.lit,p.fabric)
    for x in (4.37,6.619):
        p.box(x,14.33,-2.163,.158,.386,2.398,p.woodgrain,True,cut=.023)
        for k in range(6):
            p.box(x,14.331,-2.994+k*.368,.184,.397,.06,p.brass)
    # Paved entrance and drain.
    q=p.moved(6.721,18.435,z,180.)
    sign(q,.0,-.746,3.175,3.069,.517,"RAIN HOUSE",p.warm,p.cobalt,"LOWER WELLS")
    for s in (-1.,1.):
        q.beam((s*1.38,-.171,3.306),(s*1.38,-.691,3.307),.075,p.timber)
        q.box(1.732*s,-.168,1.531,.081,.085,1.944,p.fabric)
    for x in (-1.489,1.488):
        q.beam((x,-.01,3.05),(x,-.648,3.051),.094,p.woodgrain)
        lantern(q,x,-.584,2.449,.157,.387,stem=.441)
    for j in range(11):
        q.box((j-5)*.151,-.21,.007,.091,.132,.019,p.bronze)
    # Vertical finish wraps round the south and east walls.
    for x in (-2.623,-.33,2.119,4.647):
        p.box(x,18.088,-1.752,.097,.189,3.095,p.woodgrain,cut=.032)
    for x0,x1 in ((-2.913,2.39),(2.81,4.457),(7.94,12.169)):
        q=p.moved((x1+x0)*.5,18.062,z)
        courses(q,.0,.0,.0,x1-x0,.758,11,p.stone)


def shop(p):
    """Top-floor pigment room, its covered stair landing and tiled eaves."""
    block(p,-3.322,14.351,-.172,4.686,18.374,a.UPPER,p.woodgrain,True)
    block(p,-3.311,14.301,3.438,4.718,18.477,a.SKY,p.hull,True)
    # Existing west window and exterior span.
    block(p,-3.391,14.295,.076,-3.097,18.464,a.SKY,p.adobe,True)
    block(p,-3.383,18.21,.071,4.873,18.477,1.176,p.adobe,True)
    block(p,-3.373,18.21,3.133,4.872,18.477,a.SKY,p.hull,True)
    for i in (-1.,0.,1.):
        q=p.moved(.719+2.683*i,18.339,1.163,180.)
        portal(q,2.683,2.145,2.20,.484,1.388,.26,frame=p.hull,tile=p.blue)
        q.window(.0,.0,.904,2.219,1.878)
        for s in (-1.,1.):
            q.box(s*.807,-.134,.849,.043,.065,1.645,p.timber)
    for x in (-3.013,4.274):
        for z in ((.478,2.942) if x<0. else (3.14,)):
            p.box(x,16.337,z,.211,3.777,.14,p.timber)
        p.box(x,18.051,1.765,.271,.342,3.212,p.woodgrain,True,cut=.053)
    # Open the inner wall to a sheltered landing and both staircases.
    q=p.moved(4.712,16.367,a.UPPER,-90.)
    portal(q,4.041,3.587,2.289,.683,2.214,.304,offset=.241,tile=p.blue)
    sign(q,.24,-.359,3.208,2.486,.339,"WELLS   AND   TERRACE",p.lit,p.fabric)
    sign(q.moved(yaw=180.),-.24,-.346,3.19,2.184,.375,"DYE LOFT",p.lit,p.fabric)
    q=p.moved(.689,18.532,1.056,180.)
    tile_band(q,.0,-.024,.0,7.717,.198,p.cobalt,p.wall,27)
    for j in range(12):
        q.box((j-5.5)*.632,-.13,2.491,.177,.613,.198,p.woodgrain)

