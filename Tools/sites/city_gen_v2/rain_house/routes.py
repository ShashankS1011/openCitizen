"""Feet and eye marks for a normal shift, and the public routes through it."""
from . import plan as a

MARKET=(-1.997,-3.967,.0)
INNER=(-2.026,-.424,.004)
QUEUE=(-.042,-.569,.004)
BRIDGE=(a.GATE,.291,.004)
NEAR=(a.GATE,1.717,.004)
FAR=(a.GATE,2.451,a.UPPER)
LANTERN=(a.GATE,6.45,a.UPPER)
BELLS=(a.GATE,11.934,a.UPPER)
DIAL=(2.097,12.527,a.UPPER)
PIVOT=(a.LAND,12.457,a.UPPER)
ART=(-1.566,15.874,a.UPPER)
MAKER=(1.303,16.117,a.UPPER)
LANDING=(a.LAND,16.052,a.UPPER)
STREET=(7.097,21.384,-3.38)
SILL=(6.701,19.891,-3.38)
GROUND=(6.691,17.203,a.STREET)
STEP=(a.LAND,17.097,a.STREET)
FILL=(5.492,15.835,a.STREET)
WASH=(5.489,12.49,a.STREET)
TAPS=tuple((v,12.49,a.STREET) for v in (7.,8.963,10.929))
WEST=(-.016,15.021,a.STREET)
DARK=(-.014,12.58,a.STREET)
UPPER=(a.LAND,13.302,a.SKY)
YARD=(6.341,16.467,a.SKY)
PATH=(a.LAND,8.899,a.SKY)
CREST=(a.GATE,8.899,a.SKY)
TABLE=(a.GATE,5.113,a.SKY)
DRINK=(1.961,5.149,a.SKY)
BAY=(5.931,5.055,a.SKY)
CUSHION=(5.942,1.889,a.SKY+.019)

SHOP_WINDOW=(5.921,-3.998,.05)
CLAY=(5.831,-1.633,.05)
THROW=(5.733,-.284,.05)
WALKS={
    "street_link":[(3.881,21.555,-3.4),STREET,(9.889,21.555,-3.38)],
    "potter":[MARKET,(1.924,-4.019,.0),SHOP_WINDOW,CLAY,THROW],
    "shop":[MARKET,INNER,QUEUE],
    "lane":[QUEUE,BRIDGE,NEAR,FAR,LANTERN,BELLS,DIAL,PIVOT],
    "workshop":[BELLS,ART,MAKER,LANDING,PIVOT],
    "stairs":[PIVOT,LANDING,*a.ascend(a.LOW)[::-1]],
    "wells":[STEP,FILL,WASH,*TAPS],
    "house":[STREET,SILL,GROUND,STEP],
    "store":[FILL,(3.978,15.074,a.STREET),WEST,DARK],
    "roof":[a.ascend(a.HIGH)[0],PIVOT],
    "upper":[*a.ascend(a.HIGH),YARD],
    "terrace":[UPPER,PATH,CREST,TABLE,DRINK,BAY,CUSHION],
    "service":[DRINK,a.GUEST],
}



BOARD=(-2.052,.026,.004)
RED=(4.788,15.873,a.STREET)
WHEEL=(.154,12.598,a.STREET)
SPOUT=(-1.721,13.272,a.UPPER)
DRY=(-.934,16.079,a.UPPER)
WALKS.update(
    orders=[INNER,BOARD,BRIDGE],
    scales=[FILL,RED],
    wheel=[DARK,WHEEL],
    cloth=[ART,DRY,MAKER],
    loft=[BELLS,SPOUT,ART],
)


def eyes():
    """Targets as seen from a real standing visitor. Item picks are
    separate from a person behind a fixed counter or above an apron."""
    yield "board",BOARD,a.FLAG
    yield "ledger",BOARD,(-3.181,-.505,.966)
    yield "tray",DRINK,(1.943,4.414,4.861)
    yield "order",QUEUE,(*a.HOST[:2],a.HOST[2]+1.591)
    yield "selector",DIAL,(a.ROTOR[0],a.ROTOR[1]+.225,a.ROTOR[2])
    yield "weaver",MAKER,(*a.ARTISAN[:2],a.ARTISAN[2]+1.572)
    yield "book",MAKER,a.BOOK
    yield "loom",DRY,a.BOAT
    yield "wheel",THROW,(a.URN[0]-.344,a.URN[1],a.URN[2]+.352)
    yield "press",WHEEL,a.SCALE
    yield "kiln",RED,(*a.KILNER[:2],a.KILNER[2]+1.571)
    yield "kiln_post",RED,a.KILN_MARK
    yield "tea",DRINK,(*a.SERVER[:2],a.SERVER[2]+1.575)
    yield "cup",a.GUEST,a.RIM
    yield "mint",YARD,(5.966,17.154,a.SKY+.621)
    for j,pt in enumerate(TAPS):
        yield "lever_"+str(j),pt,(pt[0]-.508,a.FLOW_Y+.332,a.ARM+.246)
        yield "glass_"+str(j),pt,(pt[0],a.FLOW_Y+.173,-2.077)

