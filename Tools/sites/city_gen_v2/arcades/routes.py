"""Measured public routes in the city frame, from the boarding gates to each lobby.
The two lift/Ferry crossings are transfers. Walkers never route through a shaft.
"""
from . import plan as a,keepsakes


LANTERN=(
    (-769.36073,-110.75502,18.672),
    (-762.15698,-109.0189,18.672),
    (-755.32053,-112.89505,18.672),
    (-751.72255,-112.02793,18.672),
    (-746.58757,-110.79039,18.672),
    (-743.41053,-110.02472,18.672),
    (-744.17737,-106.84282,18.672),
    (-738.34049,-105.43612,18.672),
    (-739.68229,-99.86853,18.672),
    (-740.90916,-100.16421,18.672),
)

SPICE=(
    (-740.9092,-100.1642,2.832),
    (-736.8902,-99.1957,2.832),
    (-731.2264,-97.8307,2.832),
    (-724.8879,-96.3031,2.832),
    (-705.1908,-91.556,2.832),
    (-701.8573,-90.7526,1.392),
    (-698.8244,-90.0629,1.392),
    (-682.307,-86.041,1.392),
    (-672.077,-86.959,1.392),
)

FERRY=(
    (219.708,154.848,1.706),
    (206.787,153.414,1.706),
    (189.706,151.57,1.706),
    (189.138,156.835,1.706),
    (189.096,157.225,1.866),
    (189.054,157.615,2.027),
    (189.012,158.005,2.187),
    (188.97,158.394,2.348),
    (188.928,158.784,2.508),
    (188.886,159.174,2.669),
    (188.844,159.564,2.829),
    (188.802,159.953,2.99),
    (188.76,160.343,3.15),
    (188.718,160.733,3.311),
    (188.675,161.123,3.471),
    (188.633,161.512,3.632),
    (188.591,161.902,3.792),
    (188.467,163.057,3.953),
    (188.342,164.213,4.113),
    (188.3,164.602,4.274),
    (188.258,164.992,4.434),
    (188.216,165.382,4.595),
    (188.174,165.772,4.755),
    (188.132,166.161,4.916),
    (188.09,166.551,5.076),
    (188.047,166.941,5.237),
    (188.005,167.33,5.397),
    (187.963,167.72,5.558),
    (187.921,168.11,5.718),
    (187.879,168.5,5.879),
    (187.837,168.889,6.039),
    (187.795,169.279,6.2),
    (187.452,172.457,6.36),
)

CROWN=(
    (187.452,172.457,6.36),
    (186.8931,177.63664,6.36),
    (182.82378,177.31814,6.36),
    (181.48592,188.03647,6.36),
    (176.787,235.677,6.36),
    (170.821,235.033,6.36),
    (166.844,234.604,6.46),
    (152.925,233.102,6.46),
    (137.096,233.003,6.44),
    (136.052,242.68,6.476),
    (135.32344,249.42581,6.476),
)

METRO=(
    (495.765,1717.312,34.05),
    (495.651,1718.532,34.04),
    (495.175,1722.358,34.016),
    (494.86,1725.14,34.32933),
    (488.732,1724.71,34.50536),
    (467.0,1715.07,34.94625),
    (433.94,1714.318,35.65463),
    (433.917,1713.039,35.81513),
    (433.894,1711.76,35.81563),
    (433.894,1707.98,34.14),
    (433.894,1707.34,34.14),
    (435.4,1705.155,34.14),
    (435.4,1703.57,34.17),
)

TERN=(
    (435.4,1703.57,34.17),
    (435.4,1705.155,34.14),
    (433.894,1707.34,34.14),
    (433.894,1707.98,34.14),
    (433.894,1711.76,35.81563),
    (433.082,1713.4995,35.83322),
    (432.27,1715.239,35.69082),
    (415.264,1716.216,36.07708),
    (408.113,1722.4,36.294),
    (408.194,1736.763,36.73156),
    (408.275,1751.126,37.14627),
    (408.356,1765.489,37.48141),
    (410.05067,1765.632,37.64475),
    (413.44,1765.918,37.65142),
    (415.066,1765.918,37.14),
    (415.706,1765.918,37.14),
    (428.54,1768.495,37.14),
    (428.54,1773.02,37.17),
    (428.54,1779.805,37.17),
)

FREIGHT=(TERN[6],(430.473,1725.684,35.7298),(436.,1725.684,35.61))

# The reverse departure at Uptown East is pre-existing. Use the same
# platforms and ordinary fare-reader flow in both directions.
EXPRESS=(
    CROWN[-1], CROWN[-2], CROWN[-3],
    (149.731,233.35,6.44),
    (149.731,232.032,6.44),
)
HOME=(
    (191.729,246.342,6.36),
    (181.13,238.414,6.36),
    *CROWN[4:],
)
KIOSK=(149.731,230.418,6.44,180.)
READER=(149.731,230.678,7.817)
PUBLIC=dict(lantern=LANTERN,spice=SPICE,ferry=FERRY,crown=CROWN,metro=METRO,tern=TERN,
            express=EXPRESS,home=HOME,freight=FREIGHT)


def ticket(city):
    service=city["high_line"]["transfers"]
    outward=next(i for i in service if i["to"]=="uptown_east")
    back=next(i for i in service if i["from"]=="uptown_east" and i["to"]=="crown_quay")
    if (tuple(outward["arrival"])!=METRO[0] or tuple(back["arrival"])!=HOME[0] or
            tuple(back["reader"])!=(495.923,1716.041,35.06)):
        raise ValueError("The express platforms have moved")
    return {"from":"crown_quay","to":"uptown_east","reader":list(READER),
            "arrival":list(METRO[0]),"heading":outward["heading"],"reader_normal":[.0,1.,.0],
            "label":"Arcade Express to Uptown East  /  fast travel"}
ENTRANCE=(.0,-9.8,.0)
METRO_ARCADE=(.0,-8.861,.0)
BRIDGE=(9.541,5.151,a.TOP)
STUDIO=(-10.799,-2.93,a.FLOOR)


def wings():
    for side,name in ((-1.,"west"),(1.,"east")):
        def q(x,y,z=.0):
            return side*x,y,z
        yield name+"_escalator",[ENTRANCE,q(1.35,-6.225),q(1.35,-4.2),q(1.35,1.8,a.FLOOR),q(1.35,3.17,a.FLOOR)]
        window=[METRO_ARCADE,q(8.041,-9.106),q(8.041,-4.761),q(8.041,2.651),
                q(4.044,2.651),q(4.044,-6.716),q(.0,-8.747)]
        yield name+"_window",window
        yield name+"_checkout",[q(8.041,-3.338),q(*a.CUSTOMER),q(*a.COLLECT)]
        yield name+"_workroom",[q(8.041,2.651),q(8.041,7.113)]
        yield name+"_balcony",[q(1.35,3.17,a.FLOOR),q(4.348,3.362,a.FLOOR),
                          q(8.042,3.362,a.FLOOR),q(8.042,-6.344,a.FLOOR),
                          q(4.211,-6.514,a.FLOOR),q(4.348,3.362,a.FLOOR)]
        yield name+"_letterpress",[q(8.042,3.362,a.FLOOR),q(11.664,3.362,a.FLOOR),q(*keepsakes.EYE)]
    yield "clock",[(-8.042,-2.93,a.FLOOR),STUDIO]
    yield "upper",[(-1.35,3.17,a.FLOOR),(-4.51,3.14,a.FLOOR),(-4.549,a.AXIS,a.FLOOR),
                   (-a.RUN*.5,a.AXIS,a.FLOOR),(a.RUN*.5,a.AXIS,a.TOP),
                   (4.605,a.AXIS,a.TOP),(4.605,1.113,a.TOP),(4.605,-.41,a.TOP),
                   (-12.441,-.41,a.TOP),(12.441,-.41,a.TOP)]
    yield "model",[(4.605,a.AXIS,a.TOP),(4.605,4.484,a.TOP),(9.541,4.484,a.TOP),BRIDGE]
    yield "armchair",[(8.042,3.362,a.FLOOR),(11.566,3.362,a.FLOOR),(11.566,6.374,a.FLOOR)]


def links(showcase):
    # The full graph is for the occupied branches. Other venues still
    # expose both shopfronts and their tills, via the resident passages.
    yield "entry",[ENTRANCE,METRO_ARCADE]
    for name,points in wings():
        if name.endswith("_window"):
            yield name,[*points[:3],(points[2][0],a.CUSTOMER[1],.0),*(points[3:] if showcase else ())]
        elif name.endswith("_checkout"):
            yield name,points
        elif showcase:
            yield name,points
    if showcase:
        yield "landing",[(-4.348,3.362,a.FLOOR),(4.348,3.362,a.FLOOR)]
        yield "tool",[(-8.042,3.362,a.FLOOR),(-8.042,-2.93,a.FLOOR)]


def marks():
    yield "entry",METRO_ARCADE,90.,"Uptown High Line exchange"
    yield "counter",(-a.CUSTOMER[0],a.CUSTOMER[1],.0),180.,"Tempo instruments"
    yield "studio",STUDIO,90.,"Set the house clock"
    yield "model",BRIDGE,90.,"View over the Ridge Line"


def posts(district):
    # A quiet conversation out on the bridge and a maker moving between
    # their personal tools and the stores. No duplicated till operators.
    if district in (0,1,2):
        yield ("Roof garden","traveller",(-10.584,2.019,a.TOP),10.,"social",[])
        yield ("Ridge line","pilot",(-8.751,2.128,a.TOP),161.,"social",[])
    x=1. if district in (0,2,4) else -1.
    role=("merchant","engineer","trader","engineer","trader")[district]
    yield ("Workroom",role,(x*10.782,7.163,.0),-90.,"stand",[
        ((x*11.804,7.331,.0),90.,13.+district),
        ((x*11.847,7.007,.0),-90.,9.7+district),
        ((x*10.095,7.024,.0),-90.,14.1-district)])


def lamps():
    ivory=[1.,.829,.629]
    honey=[1.,.657,.372]
    sky=[.634,.812,1.]
    for sign in (-1.,1.):
        yield (sign*10.552,-3.47,3.065),2860.,3.654,ivory,.418
        yield (sign*8.139,-6.199,2.672),1230.,3.143,honey,.221
        yield (sign*10.272,5.347,2.557),2310.,3.588,ivory,.363
        yield (sign*4.229,-3.099,3.143),2160.,4.666,honey,.388
        yield (sign*9.888,-2.871,6.956),2240.,3.936,ivory,.353
        yield (sign*10.774,6.338,6.904),1960.,3.561,honey,.349
        yield (sign*6.851,1.713,7.119),1830.,4.312,honey,.36
        yield (sign*8.817,1.905,11.441),2240.,5.992,sky,.507
    yield (.0,1.639,7.311),2820.,5.674,ivory,.583
    yield (-2.44,6.963,7.523),1910.,3.82,honey,.342
    yield (3.792,6.347,11.039),1760.,4.669,honey,.386
    yield (.0,-.318,11.865),2760.,6.173,honey,.611
