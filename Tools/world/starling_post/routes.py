"""All walking legs use the same local frame as the port's approach cut."""
from __future__ import annotations

from . import plan as a


def path(*xy):
    return [tuple(v) if len(v)==3 else (*v,.0) for v in xy]


def entry(city):
    if city:
        # Step out of the Lantern Express. The route rounds the original
        # service desk and astrolabe before joining the newly opened bay.
        return path((-9.,6.561),(-9.,7.823),(-3.273,7.823),(-3.273,1.819),
                    (.0,1.819),(.0,-1.449))
    # Existing east end of the gallery. The personnel scanner is to one
    # side. The lockers and planter to its left stay exactly in place.
    return path((-8.956,12.144),(.0,11.842),(.0,1.831),(.0,-1.449))


def walk(city):
    start=entry(city)
    apron=start[-1]
    corner=(.0,-10.432)
    hold=a.HOLD
    desk=a.CUSTOMER
    spine=(a.X,-16.17)
    yield "entry",start
    yield "post",path(apron,(.0,-6.731),corner,desk)
    yield "ship",path(corner,spine,hold,(a.X,-27.537),(a.X,-32.663),
                      (a.X+a.STAND[0],a.HATCH+a.STAND[1]))
    yield "aim",path((a.X,-32.663),(a.X+1.008,-34.347),
                     (a.X+a.AISLE[0],a.HATCH+a.AISLE[1]))
    yield "ticket",path(hold,(a.BADGE[0],-23.744))
    yield "cover",path((.0,-6.731),(-3.62,-6.731))
    yield "workshop",path((-3.62,-6.731),(-3.62,-5.336),(-6.049,-5.336),
                         (-7.771,-7.626),(-12.877,-7.626),(-12.877,-8.41))
    yield "overlook",path((-12.877,-8.41),(-12.877,-12.663),(-14.116,-14.886),
                          (-14.56,-17.862),(-13.099,-21.052),(-8.139,-21.052),hold)
    yield "wait",path(desk,(1.073,-12.733),(-.217,-14.421),(-.022,-16.733),(-.109,-21.623),hold)
    yield "stamp",path(corner,(-.467,-12.658),(-6.487,-12.844),(-8.721,-15.132),spine)
    if not city:
        yield "berth",path((.0,11.842),(11.838,11.842),(17.246,11.842))


def actors(city):
    # Match the two stationary service posts to the front edges of their
    # own furniture. A guest pair faces each other by the windows.
    for tag,role,pose,at,yaw in (
        ("postal_agent","trader","serve_side",a.CLERK,180.),
        ("printer","merchant","serve_side",(-12.877,-5.298,.0),-90.),
        ("observer","worker","stand",(-16.877,-15.554,.0),-22.),
        ("regular","pilot","stand",(-15.226,-16.143,.0),152.),
        ("sorter","engineer","stand",(5.142,-14.324,.0),132.)):
        yield tag,role,pose,at,yaw


def lights(city):
    """Emit from practical fixtures. Short, shadowless pools stay on the deck."""
    warm=[1.,.789,.623]
    soft=[1.,.873,.746]
    cold=[.736,.874,1.]
    for n,xyz,watts,r,c in (
        ("counter",(3.782,-10.368,2.758),2639,3.73,soft),
        ("slots",(6.543,-10.672,3.339),1841,3.46,warm),
        ("canopy",(5.311,-15.914,4.9),7473,6.71,warm if city else cold),
        ("cover",(-3.373,-6.672,2.666),1384,3.386,soft),
        ("entrance",(.62,-2.537,3.892),3228,5.67,cold),
        ("lounge",(4.811,-18.781,2.991),2627,4.11,warm),
        ("front",(a.X,-24.546,3.271),3213,5.35,cold if not city else warm),
        ("hall",(a.X,-13.721,4.766),8497,8.46,soft),
        ("room",(-12.877,-7.016,3.328),3892,4.85,soft),
        ("gallery",(-16.794,-8.129,2.949),2272,4.73,warm),
        ("well",(-14.932,-17.162,3.427),4811,6.051,warm if city else cold),
        ("window",(-14.383,-23.163,2.97),2716,4.295,warm),
        ("bridge",(-3.073,1.871,3.165),1937,4.67,warm)):
        yield n,xyz,watts,r,c


def station_panels(label):
    """Position the emitters on the underside of the actual Highport fittings.

    Source widths run along the lamp. Output is in installed lumens after
    diffusion. Keep the older point data for builds without panel lights.
    """
    from math import sqrt
    def panel(at, target, axis, size, lumens, reach, shade=False):
        vec=[v-w for v,w in zip(target,at)]
        length=sqrt(sum(d*d for d in vec))
        return dict(at=at,aim=[round(d/length,8) for d in vec],axis=axis,
                    width_m=size[0],height_m=size[1],lumens=lumens,reach_m=reach,
                    shadow=shade)
    x=(1.,0.,0.)
    y=(0.,1.,0.)
    if label=="counter":
        # office.counter and cases are rotated -90 degrees. A slightly
        # tilted reflector throws light over the letters and the clerk.
        dx,dy=a.DESK
        yield panel((dx-.18,dy,2.862),(dx+.38,dy,1.),y,(3.04,.157),4160,3.99,True)
    elif label=="slots":
        for k in (-1,0,1):
            px,py=a.DESK[0]+3.717,a.DESK[1]+k*1.951
            yield panel((px-.55,py,2.689),(px-.36,py,1.55),y,(1.781,.148),965,2.332)
    elif label in ("room","gallery"):
        # Three hanging strips over the letterpress. Their ceiling is
        # lower than the rest of the terminal, with no skylight above.
        for i in ((4,7) if label=="room" else (1,)):
            px=a.WEST+.368+1.407*i
            yield panel((px,-6.969,3.458),(px,-6.969,1.),y,(6.76,.211),
                        6700 if i==4 else 4980,4.947,i==4)
    elif label in ("well","canopy"):
        # Group the rib lights in each bay. Leave the glazed axis clear.
        east=label=="canopy"
        x0,x1=(a.X+3.88,a.EAST) if east else (a.WEST,a.X-3.88)
        cx=(x0+x1)*.5
        for cy in ((-4.,-8.,-12.,-16.,-20.,-24.) if east else (-16.,-20.,-24.)):
            yield panel((cx,cy,a.AIR-.569),(cx,cy,.0),x,(x1-x0-2.046,.157),
                        13100 if cy<=-16. else 10400,7.625)
    elif label=="hall":
        # Paired strips at the rim of the curved skylight wash the gate
        # approaches. Keep the window itself clear of a false luminous roof.
        for side in (-1.,1.):
            cx=a.X+side*3.737
            for cy in (-6.,-14.,-22.):
                yield panel((cx,cy,a.AIR-.814),(a.X+side*1.258,cy,.18),y,
                            (4.12,.257),10300,7.73)

