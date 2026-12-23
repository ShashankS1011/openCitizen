"""Inhabited ends on the seven-storey concrete slab above the three shops.

The existing porch, front and rear balconies, and both escape stairs
remain. The east step landings interrupt the end wall, so there are two
narrow stacks on that side and four on the quieter western wall.
"""
from .courts import cassette, eave

HOST = "cdi_brutalist_concrete_tenement_32m"
SHOP_CROWN = 4.6
PITCH = 3.6


def exhaust(panel, side):
    """Soffit condenser in an open steel cage, on two cantilevered shoes."""
    box=panel.moved(x=side*.014, y=-.22, z=.54)
    box.box(0.,.065,0.,1.02,.352,.533,box.slate,cut=.034)
    box.box(0.,-.122,0.,.878,.063,.426,box.graphite)
    for i in range(5):
        box.box(0.,-.167,(i-2)*.077,.884,.079,.022,box.steel)
    for direction in (-1,1):
        box.box(.376*direction,.018,-.293,.083,.61,.08,box.bronze)
        box.beam((.376*direction,.222,-.474),(.376*direction,-.121,-.311),.055,box.steel)


def screen(q, width, height, side):
    """Privacy blades overlooking the fire escape and adjacent galleries."""
    shutter=q.moved(x=(width*.5-.642)*side)
    for end in (-1,1):
        shutter.box(0.,-.221,end*(height*.5-.052),1.25,.456,.088,q.steel)
    for i in range(5):
        shutter.moved(x=(i-2)*.235,y=-.309,yaw=side*26.).box(
            0.,0.,0.,.063,.387,height+.006,q.bronze if i==0 else q.slate)


def build(p, *, high=False):
    # Each frame looks along local -Y. The west wall is aligned with the
    # half-bay fins that wrap from the balcony elevation. Leave the middle
    # six metres of the opposite face to the original caged fire escape.
    # The lived-in shell variant already carries an occupied two-floor
    # return with a metal roof at +11.72 m. Begin on its first clear slab.
    first = 4 if high else 2
    for side in (-1,1):
        end=p.moved(x=15.3*side,y=.45,yaw=side*90.)
        columns=(-6.30,-2.12,2.12,6.30) if side<0 else (-6.26,5.49)
        for index,x in enumerate(columns):
            width = 3.66 if side<0 else 3.79
            frame=end.moved(x=x)
            for floor in range(first,7):
                z=SHOP_CROWN+floor*PITCH
                house=frame.moved(z=z)
                seed=(11*floor+17*index+7*side+82)
                high_sill=(seed%5 in (0,1))
                height=1.841 if high_sill else 2.278
                middle=2.901-height*.5
                window=house.moved(z=middle)
                cassette(window,width,height,seed,house.steel,bar=.196 if seed%3 else -.154)
                house.box(0.,-.112,.137,width+.31,.417,.214,house.slate)
                house.box(0.,-.346,.167,width+.233,.107,.133,house.bronze)
                if seed%4==3 or side>0:
                    screen(window,width,height,-1 if x<0 else 1)
                if high_sill:
                    exhaust(house.moved(x=.97 if seed%2 else -.97),side)
                if floor==6 or seed%4==0:
                    eave(house.moved(z=3.136),width+.14,.63,house.slate)
                else:
                    house.box(0.,-.169,3.113,width+.16,.432,.132,house.slate)
        # A continuous recessed riser sits between the stacked west bays.
        # The east risers are alongside the return flights instead.
        for x in ((-4.19,0.,4.19) if side<0 else (-3.997,3.237)):
            spine=end.moved(x=x,z=SHOP_CROWN+first*PITCH)
            rise=(7-first)*PITCH
            spine.box(0.,-.084,.5*rise,.244,.213,rise,spine.graphite)
            spine.drum(0.,-.227,rise*.5,.078,.078,rise-.08,spine.bronze,9)
            for level in range(7-first):
                spine.box(0.,-.126,.378+level*PITCH,.296,.408,.129,spine.steel)

